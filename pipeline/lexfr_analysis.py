#!/usr/bin/env python3
"""lex-fr — analyses LLM des diffs de commits, par profil et par branche.

Chaque profil (pipeline/profiles.json + pipeline/prompts/<profil>/*.md)
analyse les commits de code de main et écrit ses Analyses/<AAAAMMDD>.md sur
SA propre branche orphan (analyses/<profil>) — main ne contient jamais
d'analyses. Le cache d'analyses (anti double-facturation LLM, reprise sur
incident, curseur) vit dans la branche elle-même, en .analysis_cache.json.

Un profil peut déclarer "skip_formel": le LLM refuse alors de produire une
analyse pour les commits purement typographiques/formels (marqueur FORMEL).

Usage :
    python3 lexfr_analysis.py branch --profile formelle [--all] [--no-push]
    python3 lexfr_analysis.py branch --all --since 2026-11-12   # ré-analyse forcée
    python3 lexfr_analysis.py branch --all --render-only         # re-render sans LLM
    python3 lexfr_analysis.py status
    python3 lexfr_analysis.py profiles

Fournisseur LLM (env ou secrets d'exécution) :
    LEXFR_LLM_API_KEY / OPENROUTER_API_KEY ; LEXFR_LLM_BASE (défaut OpenRouter)
    LEXFR_LLM_MODEL (liste séparée par virgules, modèle de repli)
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

# commits de service (tout le reste = commits de codes)
EXCLUDE = re.compile(
    r"^(index|import|reindex|analyses|analysis|pipeline|renommage|bootstrap|"
    r"codage|nettoyage|docs|readme|sync|maintenance|correction)", re.I)

CHUNK = 55_000          # caractères max par appel LLM
MAX_CHUNKS = 6          # extraits max pour un gros diff
MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
          "août", "septembre", "octobre", "novembre", "décembre")


def log(msg):
    print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%SZ}] "
          f"analyse: {msg}", file=sys.stderr)


def load_dotenv():
    if os.environ.get("HERMES_HOME"):
        p = Path(os.environ["HERMES_HOME"]) / ".env"
    else:
        p = Path(os.path.expanduser("~/.hermes/.env"))
    if p.exists():
        for line in p.read_text(encoding="utf8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def profiles():
    return json.loads((HERE / "profiles.json").read_text(encoding="utf8"))


def load_prompts(profile):
    """SYSTEM/SYSTEM_MAP/SYSTEM_REDUCE viennent de fichiers versionnés,
    pas du code : modifier pipeline/prompts/<profil>/*.md et merger."""
    d = HERE / "prompts" / profile
    out = {}
    for key, fname in (("system", "system.md"),
                       ("system_map", "system_map.md"),
                       ("system_reduce", "system_reduce.md")):
        f = d / fname
        if not f.exists():
            raise RuntimeError(f"prompt manquant: {f}")
        out[key] = f.read_text(encoding="utf8").strip()
    return out


def _chat(messages, max_tokens=1500, temperature=0.2):
    load_dotenv()
    key = os.environ.get("LEXFR_LLM_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or ""
    if not key:
        raise RuntimeError("clé LLM absente (LEXFR_LLM_API_KEY / OPENROUTER_API_KEY)")
    base = os.environ.get("LEXFR_LLM_BASE", "https://openrouter.ai/api/v1").rstrip("/")
    models = [m.strip() for m in os.environ.get(
        "LEXFR_LLM_MODEL", "anthropic/claude-haiku-4.5").split(",") if m.strip()]
    last = "aucun modèle essayé"
    for model in models:
        for attempt in (1, 2):
            body = json.dumps({"model": model, "messages": messages,
                               "max_tokens": max_tokens,
                               "temperature": temperature,
                               # modèles « thinking » (qwen3.x, etc.) : sans
                               # cela le raisonnement pompe tout max_tokens et
                               # "content" revient vide
                               "reasoning": {"effort": "none"}}).encode()
            req = urllib.request.Request(
                base + "/chat/completions", data=body,
                headers={"Authorization": f"Bearer {key}",
                         "Content-Type": "application/json",
                         "HTTP-Referer": "https://github.com/jpca/lex-fr",
                         "X-Title": "lex-fr analyses"})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    d = json.loads(r.read().decode("utf8", "replace"))
                txt = (d["choices"][0]["message"]["content"] or "").strip()
                if txt:
                    return txt, model
                last = f"{model}: réponse vide"
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf8", "replace")[:200]
                last = f"{model}: HTTP {e.code} {detail}"
                if e.code in (400, 401, 404):   # modèle/clé inapte → suivant
                    break
                time.sleep(6 * attempt)          # 429/5xx : réessai
            except Exception as e:
                last = f"{model}: {e}"
                time.sleep(6 * attempt)
    raise RuntimeError(f"LLM indisponible — {last}")


def sh(repo, *args):
    r = subprocess.run(("git", "-C", str(repo)) + args,
                       capture_output=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or b"").decode("utf8", "replace")[:200])
    return (r.stdout or b"").decode("utf8", "replace")


def sh_ok(repo, *args):
    r = subprocess.run(("git", "-C", str(repo)) + args,
                       capture_output=True, timeout=180)
    return r.returncode == 0


def _parse_log(out):
    items = []
    for line in out.splitlines():
        if "\x01" not in line:
            continue
        sha, date, subj = line.split("\x01", 2)
        if EXCLUDE.match(subj):
            continue
        items.append({"sha": sha, "date": date, "subject": subj})
    return items


def list_commits(repo, frm, to="HEAD"):
    # pathspec « codes » : seuls les commits TOUCHANT les codes sont retenus
    # (merges et commits de service exclus par construction ; git log saute
    # nativement les commits-merge sous pathspec).
    out = sh(repo, "log", "--reverse", "--format=%H\x01%ad\x01%s",
             "--date=short", f"{frm}..{to}", "--", "codes")
    return _parse_log(out)


def list_commits_since(repo, to, days):
    out = sh(repo, "log", "--reverse", "--format=%H\x01%ad\x01%s",
             "--date=short", f"--since={days} days ago", to, "--", "codes")
    return _parse_log(out)


def list_commits_from_date(repo, to, date):
    out = sh(repo, "log", "--reverse", "--format=%H\x01%ad\x01%s",
             "--date=short", f"--since={date} 00:00:00", to, "--", "codes")
    return _parse_log(out)


def _file_stats(repo, sha):
    out = sh(repo, "show", "--name-status", "--format=", sha, "--", "codes")
    lines = [l for l in out.splitlines() if l.strip()]
    a = sum(1 for l in lines if l.startswith("A"))
    m = sum(1 for l in lines if l.startswith("M"))
    d = sum(1 for l in lines if l.startswith("D"))
    slug = "?"
    mm = re.search(r"codes/([^/]+)/", "\n".join(lines) + "\n")
    if mm:
        slug = mm.group(1)
    return slug, len(lines), a, m, d


def _diff_text(repo, sha):
    d = sh(repo, "show", "--format=", "--unified=2", sha, "--", "codes")
    cap = CHUNK * MAX_CHUNKS + 5_000
    if len(d) > cap:
        d = d[:cap] + "\n[... diff tronqué ...]"
    return d


def _chunks(text):
    parts = text.split("\ndiff --git ")
    packed = []
    for p in parts:
        s = p if parts.index(p) == 0 else "diff --git " + p
        while len(s) > CHUNK:
            packed.append(s[:CHUNK])
            s = s[CHUNK:]
        packed.append(s)
    out, cur = [], ""
    for s in packed:
        if cur and len(cur) + len(s) + 12 > CHUNK:
            out.append(cur)
            cur = s
        else:
            cur = (cur + ("\ndiff --git " if cur and not s.startswith("diff --git") else "")
                   + s) or s
    if cur.strip():
        out.append(cur)
    return out


def _is_formel(body):
    up = body.strip().upper()
    return up.startswith("FORMEL") and len(up) < 40


def analyze_commit(item, repo, prof, logf=log):
    """retourne {"md","model"} ou {"skip":true,"model"}."""
    sha = item["sha"]
    title = re.split(r":\s*version du|^Code \(|:", item["subject"], maxsplit=1)[0].strip()
    if not title or len(title) < 4:
        title = item["subject"][:70]
    slug, nf, na, nm, nd = _file_stats(repo, sha)
    d = _diff_text(repo, sha)
    temp = prof.get("temperature", 0.2)
    note = ""
    if len(d) <= CHUNK:
        body, model = _chat([
            {"role": "system", "content": prof["system"]},
            {"role": "user", "content":
             f"Commit {sha[:8]} du {item['date']} — {item['subject']}\n"
             f"Code: {title} (dossier codes/{slug})\n"
             f"Fichiers : {nf} ({na} ajoutés, {nm} modifiés, {nd} supprimés)\n\n{d}"}],
            temperature=temp)
    else:
        chunks = [c for c in _chunks(d) if c.strip()][:MAX_CHUNKS]
        notes = []
        model = "cartographie"
        for i, c in enumerate(chunks, 1):
            t, _ = _chat([
                {"role": "system", "content": prof["system_map"]},
                {"role": "user", "content":
                 f"Extrait {i}/{len(chunks)} du commit {sha[:8]} — {title}\n\n{c}"}],
                max_tokens=700, temperature=temp)
            notes.append(t)
        if all(_is_formel(t) for t in notes):
            body, model = "FORMEL", "cartographie"
        else:
            body, _ = _chat([
                {"role": "system", "content": prof["system_reduce"]},
                {"role": "user", "content":
                 f"Commit {sha[:8]} du {item['date']} — {item['subject']}\n\n"
                 + "\n---\n".join(notes)}], temperature=temp)
        note = (f"\n> *Diff volumineux ({len(d)} caractères, {nf} fichiers) : "
                f"synthèse établie sur {len(chunks)} extrait(s).*")
    if prof.get("skip_formel") and _is_formel(body):
        logf(f"{sha[:8]} {slug}: formel → ignoré (profil {prof['name']})")
        return {"skip": True, "model": model}
    md = (f"### {title}\n"
          f"`codes/{slug}` · commit `{sha[:8]}` du {item['date']} · "
          f"{nf} fichier(s) ({na} aj., {nm} mod., {nd} sup.)\n\n{body}{note}\n")
    logf(f"{sha[:8]} {slug}: analysé ({len(md)} car.)")
    return {"md": md, "model": model}


def write_daily(adir, items, cache, prof):
    """écrit un Changements_<date>.md par jour avec >=1 analyse non-formelle."""
    days = {}
    for it in items:
        days.setdefault(it["date"], []).append(it)
    adir = Path(adir)
    adir.mkdir(parents=True, exist_ok=True)
    written = []
    for date, its in sorted(days.items()):
        keep = [i for i in its
                if not cache["entries"].get(i["sha"], {}).get("skip")]
        if not keep:
            continue
        y, m, dd = date.split("-")
        models = sorted({cache["entries"][i["sha"]]["model"] for i in keep
                         if i["sha"] in cache["entries"]} - {"?"})
        lines = [f"# Changements du {int(dd)} {MONTHS[int(m) - 1]} {y} "
                 f"· profil « {prof['name']} »\n",
                 ("> Résumé automatique des modifications de codes publiées "
                  "ce jour (flux DILA), analysées par LLM"
                  + (f" ({', '.join(models)})" if models else "") + ".\n")]
        for it in keep:
            if it["sha"] in cache["entries"]:
                md = cache["entries"][it["sha"]]["md"]
                # garde-feu : le LLM produit parfois d'anciennes variantes
                # de titre de section malgré le prompt
                md = re.sub(r"(\*\*)?\s*Les mots importants\s*(\*\*)?", "**Rappels**", md)
                lines.append(md)
        body = "\n".join(lines).rstrip() + "\n"
        f = adir / f"Changements_{y}{m}{dd}.md"
        tmp = Path(str(f) + ".tmp")
        tmp.write_text(body, encoding="utf8")
        os.replace(tmp, f)
        written.append(f.name)
    return written


def _data_dir():
    env = os.environ.get("LEXFR_DATA")
    if env:
        return Path(env)
    hh = os.environ.get("HERMES_HOME")
    if hh:
        return Path(hh) / "cache" / "lexfr"
    return HERE.parent.parent          # <DATA>/repo/pipeline/f.py


def items_from_cache(cache, logf=log):
    """reconstruit la liste des commits depuis les entrées du cache
    (backfill sans LLM) ; la date est relue dans le md généré."""
    items = []
    for sha, e in cache["entries"].items():
        if e.get("skip") or e.get("error") or "md" not in e:
            continue
        m = re.search(r"` du (\d{4}-\d{2}-\d{2})", e["md"])
        if not m:
            logf(f"{sha[:8]}: date illisible dans l'entrée de cache — ignorée")
            continue
        items.append({"sha": sha, "date": m.group(1), "subject": ""})
    return items


def branch_job(profile, mirror, work_root=None, push=True,
               window_days=45, logf=log, since=None, render_only=False):
    """analyse les nouveaux commits de main pour un profil et pousse le
    résultat (Analyses/ + .analysis_cache.json) sur la branche du profil.

    since (AAAA-MM-JJ ou sha) : backfill FORCÉ — ré-analyse depuis ce point
    même si le cache a déjà des entrées (les entrées sont écrasées, les
    anciens fichiers journaliers restent dans l'historique de la branche).

    render_only : zéro appel LLM — reconstruit TOUS les fichiers journaliers
    à partir du cache existant (utile après modification du format d'en-tête).
    """
    cfg = profiles()[profile]
    branch = cfg["branch"]
    if cfg.get("model"):
        os.environ["LEXFR_LLM_MODEL"] = cfg["model"]
    prof = {"name": profile, "description": cfg.get("description", ""),
            "skip_formel": bool(cfg.get("skip_formel")),
            "temperature": cfg.get("temperature", 0.2)}
    prof.update(load_prompts(profile))

    data = _data_dir()
    work_root = Path(work_root or data / "branches")
    work_root.mkdir(parents=True, exist_ok=True)
    wt = work_root / profile
    sh(mirror, "worktree", "prune")
    if wt.exists():
        shutil.rmtree(wt)

    sh_ok(mirror, "fetch", "-q", "origin", "main")
    head = sh(mirror, "rev-parse", "origin/main").strip()

    has_branch = sh_ok(mirror, "fetch", "-q", "origin",
                       f"+{branch}:refs/heads/{branch}")
    if has_branch:
        sh(mirror, "worktree", "add", "-q", str(wt), branch)
    else:
        # locale orpheline (test avorté, branche jamais poussée) → repartir propre
        sh_ok(mirror, "worktree", "prune")
        sh_ok(mirror, "branch", "-D", branch)
        sh(mirror, "worktree", "add", "-q", "--orphan", "-b", branch, str(wt))
        has_branch = False

    cpath = wt / ".analysis_cache.json"
    if cpath.exists():
        cache = json.loads(cpath.read_text(encoding="utf8"))
    else:
        cache = {"meta": {}, "entries": {}}
    cache.setdefault("meta", {})
    cache.setdefault("entries", {})
    # premier run formelle : récupérer le cache historique de l'ancien modèle
    legacy = data / "analysis_cache.json"
    if (not has_branch and not cache["entries"] and profile == "formelle"
            and legacy.exists()):
        old = json.loads(legacy.read_text(encoding="utf8"))
        cache["entries"] = old
        logf(f"cache historique repris : {len(old)} entrée(s)")

    force = bool(since)
    if render_only:
        items = items_from_cache(cache, logf)
        force = False
        logf(f"re-render depuis le cache : {len(items)} entrée(s), sans appel LLM")
    elif since:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", since):
            items = list_commits_from_date(mirror, head, since)
        else:
            items = list_commits(mirror, since, head)
        logf(f"backfill forcé depuis {since} : {len(items)} commit(s) de code")
    else:
        frm = cache["meta"].get("last_sha")
        if frm and not sh_ok(mirror, "merge-base", "--is-ancestor", frm, head):
            frm = None
        if frm:
            items = list_commits(mirror, frm, head)
        else:
            items = list_commits_since(mirror, head, window_days)

    analyzed = skipped = 0
    for it in items:
        e = cache["entries"].get(it["sha"])
        if e and not e.get("error") and not force:
            if e.get("skip"):
                skipped += 1
            continue
        try:
            cache["entries"][it["sha"]] = analyze_commit(it, mirror, prof, logf)
            if cache["entries"][it["sha"]].get("skip"):
                skipped += 1
            else:
                analyzed += 1
        except Exception as ex:
            logf(f"{it['sha'][:8]}: échec ({ex}) — réessaiera la nuit suivante")
            cache["entries"][it["sha"]] = {"error": str(ex)[:300], "model": "?"}
        cpath.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf8")

    written = write_daily(wt / "Analyses", items, cache, prof)
    if not render_only:
        cache["meta"]["last_sha"] = head
    cpath.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf8")

    sh(wt, "add", "-A")
    changed = subprocess.run(("git", "-C", str(wt), "diff", "--cached",
                              "--quiet"), timeout=60).returncode != 0
    result = {"profile": profile, "branch": branch, "analyzed": analyzed,
              "skipped": skipped, "days": written, "pushed": False}
    if changed:
        if render_only:
            msg = f"analyses({profile}): re-render complet depuis le cache ({len(items)} entrée(s))"
        elif force:
            msg = f"analyses({profile}): ré-analyse forcée depuis {since} ({analyzed} commit(s), {skipped} formel(s))"
        else:
            msg = (f"analyses({profile}): {analyzed} commit(s) analysé(s), "
                   f"{skipped} formel(s) ignoré(s)" if analyzed or skipped
                   else f"analyses({profile}): à jour")
        sh(wt, "-c", "user.name=LexFr Pipeline", "-c", "user.email=lexfr@localhost",
           "commit", "-q", "-m", msg,
           "--author=LexFr Pipeline <lexfr@localhost>")
        if push:
            sh(wt, "push", "-q", "--no-verify", "origin",
               f"HEAD:refs/heads/{branch}")
            result["pushed"] = True
            logf(f"branche {branch}: {analyzed} analysé(s), {skipped} ignoré(s), "
                 f"{len(written)} fichier(s) journalier(s)")
        else:
            logf(f"--no-push : commit prêt dans {wt}")
    else:
        logf(f"profil {profile}: rien de nouveau")
    return result


def status(mirror):
    out = {}
    for p, cfg in profiles().items():
        branch = cfg["branch"]
        entry = {"branch": branch, "description": cfg.get("description", "")}
        if sh_ok(mirror, "fetch", "-q", "origin", f"+{branch}:refs/heads/{branch}"):
            raw = sh(mirror, "show", f"{branch}:.analysis_cache.json")
            c = json.loads(raw)
            entry["last_sha"] = c.get("meta", {}).get("last_sha", "")[:8]
            entry["cache"] = len(c.get("entries", {}))
            days = sh(mirror, "ls-tree", "--name-only", branch, "Analyses/")
            entry["jours"] = len([l for l in days.splitlines() if l.strip()])
        else:
            entry["etat"] = "branche non créée"
        out[p] = entry
    return out


def main(argv):
    load_dotenv()
    cmd = argv[1] if len(argv) > 1 else "help"
    mirror = Path(os.environ.get("LEXFR_MIRROR") or _data_dir() / "repo")
    if cmd == "branch":
        names = profiles().keys()
        if "--all" in argv:
            sel = list(names)
        elif "--profile" in argv:
            sel = [argv[argv.index("--profile") + 1]]
        else:
            sel = ["formelle"]
        push = "--no-push" not in argv
        wr = None
        if "--work-root" in argv:
            wr = argv[argv.index("--work-root") + 1]
        since = None
        if "--since" in argv:
            since = argv[argv.index("--since") + 1]
        render = "--render-only" in argv
        results = [branch_job(p, mirror, wr, push, since=since,
                              render_only=render) for p in sel]
        print(json.dumps(results, ensure_ascii=False))
    elif cmd == "status":
        print(json.dumps(status(mirror), ensure_ascii=False, indent=1))
    elif cmd == "profiles":
        print(json.dumps(profiles(), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
