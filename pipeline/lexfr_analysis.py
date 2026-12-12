#!/usr/bin/env python3
"""lex-fr — analyses LLM des commits de codes.

Après chaque commit modifiant un code (hors index/analyses/pipeline…),
un résumé factuel du diff est produit par un LLM et consigné dans
`Analyses/Changements_<YYYYMMDD>.md` (un fichier par jour de commits).

Fournisseur : endpoint compatible OpenAI (défaut : OpenRouter).
Variables d'environnement (optionnelles, via $HERMES_HOME/.env) :
  LEXFR_LLM_API_KEY   clé, défaut OPENROUTER_API_KEY
  LEXFR_LLM_BASE      défaut https://openrouter.ai/api/v1
  LEXFR_LLM_MODEL     liste séparée par virgules, défaut anthropic/claude-haiku-4.5

Usage autonome (backfill) :
  python3 lexfr_analysis.py backfill [--from SHA] [--push]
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

# commits de service (tout le reste = commits de codes)
EXCLUDE = re.compile(
    r"^(index|import|reindex|analyses|analysis|pipeline|renommage|bootstrap|"
    r"codage|nettoyage|docs|readme|sync|maintenance|correction)", re.I)

CHUNK = 55_000          # caractères max par appel LLM
MAX_CHUNKS = 6          # extraits max pour un gros diff
MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
          "août", "septembre", "octobre", "novembre", "décembre")

SYSTEM = (
    "Tu es analyste juridique pour la veille du miroir git des codes "
    "législatifs et réglementaires français en vigueur (source DILA/Légifrance).\n"
    "On te donne un diff git de fichiers Markdown contenant des articles d'un "
    "code. Rédige en français un compte-rendu factuel et concis (150 à 300 "
    "mots) en Markdown :\n"
    "- **Nature** : créations / modifications / suppressions / renumérotation "
    "d'articles, nouvelles dispositions.\n"
    "- **Articles concernés** : cite les numéros exacts visibles dans le diff "
    "— ne mentionne JAMAIS un article qui n'apparaît pas dans le diff.\n"
    "- **Contenu** : ce qui change concrètement (valeurs, délais, nouvelles "
    "obligations), en 2-4 phrases.\n"
    "- **Références** : lois, décrets, ordonnances, avis cités dans le diff "
    "(numéros, dates, NOR) — uniquement s'ils y figurent.\n"
    "Si le changement est purement formel (mise en page, en-têtes, "
    "métadonnées), dis-le en une phrase.\n"
    "Pas de titre de niveau 1 ou 2 : commence directement par le contenu.")

SYSTEM_MAP = (
    "Tu analyses un EXTRAIT de diff git de fichiers Markdown de codes "
    "juridiques français. Liste en 3 à 10 puces factuelles en français ce que "
    "cet extrait modifie : numéros d'articles exacts visibles dans le diff et "
    "nature du changement. Aucune invention, aucun commentaire général. "
    "Réponds seulement par les puces.")

SYSTEM_REDUCE = (
    "Tu fusionnes des notes partielles sur les changements apportés par un "
    "même commit à un code juridique français. Produis en français un compte-"
    "rendu Markdown final cohérent (200-350 mots), sans répéter les puces "
    "identiques, en gardant tous les numéros d'articles et références cités. "
    "Pas de titre de niveau 1 ou 2.")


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


def list_commits(repo, frm, to="HEAD"):
    out = sh(repo, "rev-list", "--reverse", "--format=%H\x01%ad\x01%s",
             "--date=short", f"{frm}..{to}")
    items = []
    for line in out.splitlines():
        if "\x01" not in line:
            continue
        sha, date, subj = line.split("\x01", 2)
        if EXCLUDE.match(subj):
            continue
        items.append({"sha": sha, "date": date, "subject": subj})
    return items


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
    segs = [parts[0]] + ["diff --git " + p for p in parts[1:]]
    packed = []
    for s in segs:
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
            cur = cur + ("\ndiff --git " if cur and not s.startswith("diff --git") else "") + s
    if cur.strip():
        out.append(cur)
    return out


def analyze_commit(item, repo, logf=log):
    sha = item["sha"]
    title = re.split(r":\s*version du|^Code \(|:", item["subject"], maxsplit=1)[0].strip()
    if not title or len(title) < 4:
        title = item["subject"][:70]
    slug, nf, na, nm, nd = _file_stats(repo, sha)
    d = _diff_text(repo, sha)
    note = ""
    if len(d) <= CHUNK:
        body, model = _chat([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content":
             f"Commit {sha[:8]} du {item['date']} — {item['subject']}\n"
             f"Code: {title} (dossier codes/{slug})\n"
             f"Fichiers : {nf} ({na} ajoutés, {nm} modifiés, {nd} supprimés)\n\n{d}"}])
    else:
        chunks = [c for c in _chunks(d) if c.strip()][:MAX_CHUNKS]
        notes = []
        model = "cartographie"
        for i, c in enumerate(chunks, 1):
            t, _ = _chat([
                {"role": "system", "content": SYSTEM_MAP},
                {"role": "user", "content":
                 f"Extrait {i}/{len(chunks)} du commit {sha[:8]} — {title}\n\n{c}"}],
                max_tokens=700)
            notes.append(t)
        body, _ = _chat([
            {"role": "system", "content": SYSTEM_REDUCE},
            {"role": "user", "content":
             f"Commit {sha[:8]} du {item['date']} — {item['subject']}\n\n"
             + "\n---\n".join(notes)}])
        note = (f"\n> *Diff volumineux ({len(d)} caractères, {nf} fichiers) : "
                f"synthèse établie sur {len(chunks)} extrait(s).*")
    md = (f"### {title}\n"
          f"`codes/{slug}` · commit `{sha[:8]}` du {item['date']} · "
          f"{nf} fichier(s) ({na} aj., {nm} mod., {nd} sup.)\n\n{body}{note}\n")
    logf(f"{sha[:8]} {slug}: analysé ({len(md)} car.)")
    return {"md": md, "model": model}


def _cache_path(repo):
    return Path(repo).resolve().parent / "analysis_cache.json"


def load_cache(repo):
    p = _cache_path(repo)
    try:
        return json.loads(p.read_text(encoding="utf8"))
    except Exception:
        return {}


def save_cache(repo, cache):
    p = _cache_path(repo)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf8")
    os.replace(tmp, p)


def process(repo, items, logf=log):
    """analyse les commits non encore en cache, met à jour le cache (reprise)."""
    cache = load_cache(repo)
    for it in items:
        if it["sha"] in cache:
            continue
        try:
            cache[it["sha"]] = analyze_commit(it, repo, logf)
        except Exception as e:
            logf(f"{it['sha'][:8]}: échec analyse ({e})")
            cache[it["sha"]] = {"md": (f"### {it['subject'][:70]}\n"
                                        f"`commit {it['sha'][:8]}` du {it['date']}\n\n"
                                        f"⚠️ Analyse indisponible : {e}\n"),
                                 "model": "?"}
        save_cache(repo, cache)
    return cache


def write_daily(repo, items, cache):
    days = {}
    for it in items:
        days.setdefault(it["date"], []).append(it)
    adir = Path(repo) / "Analyses"
    adir.mkdir(exist_ok=True)
    written = []
    for date, its in sorted(days.items()):
        y, m, dd = date.split("-")
        models = sorted({cache[i["sha"]]["model"] for i in its if i["sha"] in cache} - {"?"})
        lines = [f"# Changements du {int(dd)} {MONTHS[int(m) - 1]} {y} — miroir lex-fr\n",
                 ("> Résumé automatique des modifications de codes publiées ce "
                  "jour (flux DILA), analysées par LLM"
                  + (f" ({', '.join(models)})" if models else "") + ".\n")]
        for it in its:
            if it["sha"] in cache:
                lines.append(cache[it["sha"]]["md"])
        body = "\n".join(lines).rstrip() + "\n"
        f = adir / f"Changements_{y}{m}{dd}.md"
        tmp = Path(str(f) + ".tmp")
        tmp.write_text(body, encoding="utf8")
        os.replace(tmp, f)
        written.append(f.name)
    return written


def nightly(st, repo, logf=log):
    """appelé par lexfr_pipeline.update() après les commits de codes."""
    cfg = st.setdefault("analysis", {})
    head = sh(repo, "rev-parse", "HEAD").strip()
    frm = cfg.get("last_sha")
    if not frm:
        cfg["last_sha"] = head
        logf("premier lancement: analyses à partir du prochain flux")
        return []
    items = list_commits(repo, frm)
    if not items:
        cfg["last_sha"] = head
        return []
    cache = process(repo, items, logf)
    written = write_daily(repo, items, cache)
    sh(repo, "add", "Analyses")
    try:
        staged = subprocess.run(("git", "-C", str(repo), "diff", "--cached",
                                 "--quiet", "--", "Analyses"), timeout=60).returncode
    except Exception:
        staged = 0
    if staged != 0:
        sh(repo, "commit", "-q", "-m",
           f"analyses: {len(items)} commit(s) de code analysé(s)",
           "--author=LexFr Pipeline <lexfr@localhost>")
        logf(f"commit analyses: {len(written)} fichier(s) journalier(s)")
    else:
        sh(repo, "reset", "-q")
        cfg["last_sha"] = head
        return []
    cfg["last_sha"] = sh(repo, "rev-parse", "HEAD").strip()
    return [f"Analyses LLM : {len(items)} commit(s) → Analyses/{written[-1]}"
            if len(written) == 1 else
            f"Analyses LLM : {len(items)} commit(s) → {len(written)} fichier(s) "
            f"dans Analyses/"]


def main(argv):
    load_dotenv()
    data = Path(os.environ.get("LEXFR_DATA")
                or Path(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")))
                / "cache" / "lexfr")
    repo = data / "repo"
    cmd = argv[1] if len(argv) > 1 else "help"
    if cmd == "backfill":
        frm = "a3be737"
        push = "--push" in argv
        if "--from" in argv:
            frm = argv[argv.index("--from") + 1]
        items = list_commits(repo, frm)
        log(f"backfill: {len(items)} commit(s) de code depuis {frm[:7]}")
        cache = process(repo, items)
        written = write_daily(repo, items, cache)
        log(f"fichiers écrits: {len(written)}")
        if push:
            sh(repo, "add", "Analyses")
            if subprocess.run(("git", "-C", str(repo), "diff", "--cached",
                               "--quiet", "--", "Analyses"), timeout=60).returncode != 0:
                sh(repo, "commit", "-q", "-m",
                   f"analyses: retour sur {len(items)} commit(s) de code",
                   "--author=LexFr Pipeline <lexfr@localhost>")
                sh(repo, "push", "-q", "origin", "HEAD:main")
                log("poussé")
    elif cmd == "status":
        cache = load_cache(repo)
        print(json.dumps({"cache_commits": len(cache),
                          "fichiers": sorted(p.name for p in
                                             (repo / "Analyses").glob("*.md"))},
                         ensure_ascii=False, indent=1))
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
