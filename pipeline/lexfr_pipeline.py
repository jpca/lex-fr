#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pipeline Légifrance -> dépôt GitHub jpca/lex-fr.

Source : export open data DILA « LEGI » (echanges.dila.gouv.fr/OPENDATA/LEGI/),
consolidation officielle des codes en vigueur — mêmes contenus que les PDF
« dernière version » de legifrance.gouv.fr (le site bloque les IPs datacenter
derrière un challenge Cloudflare ; l'open data DILA est le canal automatisable).

- base complète : Freemium_legi_global_*.tar.gz (snapshot)
- diffs quotidiens : LEGI_YYYYMMDD-HHMMSS.tar.gz (vers 21h45 UTC / 23h45 Paris)

Structure du dépôt :
  codes/<slug-du-code>/
      _meta.json
      *.md                  un fichier par TITRE du code (+ annexes, préambules)
  README.md  index généré,  LICENCE.txt

Sous-commandes : bootstrap | update | render | status | reindex
Portabilité : chemins via $HERMES_HOME (surcharges : LEXFR_DATA, LEXFR_REPO).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

BASE_URL = "https://echanges.dila.gouv.fr/OPENDATA/LEGI/"
GLOBAL_PREFIX = "Freemium_legi_global_"
DAILY_RE = re.compile(r"^LEGI_\d{8}-\d{6}\.tar\.gz$")
USER_AGENT = "hermes-lexfr-sync (open data reuse)"
CATEGORY_MARKER = "/code_en_vigueur/"
SITE = "https://www.legifrance.gouv.fr"


def HH() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes")))


def data_root() -> Path:
    p = Path(os.environ.get("LEXFR_DATA", str(HH() / "cache" / "lexfr")))
    for sub in ("tars", "live", "logs"):
        (p / sub).mkdir(parents=True, exist_ok=True)
    return p


def repo_root() -> Path:
    p = Path(os.environ.get("LEXFR_REPO", str(data_root() / "repo")))
    p.mkdir(parents=True, exist_ok=True)
    return p


def state_path() -> Path:
    return data_root() / "state.json"


def env_file_var(name: str) -> str:
    """Lit une variable dans $HERMES_HOME/.env (sans jamais l'afficher)."""
    f = HH() / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get(name, "")


def log(msg: str) -> None:
    # logs de progression -> stderr : stdout est réservé au digest livré par cron
    print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%SZ')}] {msg}",
          file=sys.stderr, flush=True)


# --------------------------------------------------------------------------- HTTP

def http_get(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def http_download(url: str, dest: Path, timeout: int = 900) -> Path:
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 256 * 1024)
            tmp.rename(dest)
            return dest
        except Exception as e:  # noqa: BLE001
            log(f"download {os.path.basename(url)} tentative {attempt}/3 échoue: {e}")
            time.sleep(5 * attempt)
    raise RuntimeError(f"download impossible après 3 tentatives: {url}")


def listing_archives():
    """(global_name, {archive: url triées chronologiquement})"""
    html = http_get(BASE_URL).decode("utf-8", errors="replace")
    hrefs = re.findall(r'<a href="([^"?][^"]*)"', html)
    g = sorted(h for h in hrefs if h.startswith(GLOBAL_PREFIX) and h.endswith(".tar.gz"))
    d = sorted(h for h in hrefs if DAILY_RE.match(h))
    if not g:
        raise RuntimeError("archive globale introuvable chez DILA")
    return g[-1], {n: BASE_URL + n for n in (g + d)}


# --------------------------------------------------------------------------- état

def load_state() -> dict:
    p = state_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_state(st: dict) -> None:
    st["updated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tmp = state_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.rename(state_path())


# --------------------------------------------------------------------------- archives -> live/

def apply_archive(path: Path):
    """Écoule le sous-arbre code_en_vigueur d'un tar dans live/<cid>/...
    Retourne (cid_touchés, cid_suppressions_non_gérés_ici)."""
    live = data_root() / "live"
    touched = set()
    with tarfile.open(path, "r:gz") as t:
        while True:
            m = t.next()  # streaming : evite getmembers() sur 5M+ d'entrées
            if m is None:
                break
            if not m.isfile():
                continue
            idx = m.name.find(CATEGORY_MARKER)
            if idx < 0:
                continue
            rest = m.name[idx + len(CATEGORY_MARKER):]
            mm = re.match(r"LEGI/TEXT/\d\d/\d\d/\d\d/\d\d/\d\d/(LEGITEXT\d+)/", rest)
            if not mm:
                continue
            cid = mm.group(1)
            tail = rest[mm.end():]  # après 'LEGITEXTxxx/' -> 'texte|article|section_ta/...'
            if tail.startswith("/"):
                tail = tail[1:]
            if not tail:
                continue
            dest = live / cid / tail
            if dest.exists() and dest.stat().st_size == m.size:
                touched.add(cid)
                continue
            f = t.extractfile(m)
            if f is None:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmpf = dest.with_name(dest.name + ".tmp")
            with open(tmpf, "wb") as out:
                shutil.copyfileobj(f, out)
            tmpf.rename(dest)
            touched.add(cid)
    return touched


def apply_suppressions(path: Path):
    """liste_suppression_legi_dossier.dat -> dossiers code retirés de live/.

    Ne matcher QUE le segment exact '/code_en_vigueur/' suivi d'un segment
    '/LEGITEXTxxx/' : le nom de catégorie parent 'code_et_TNC_en_vigueur'
    contient la sous-chaîne 'code_en_vigueur' et les dossiers TNC portent des
    ids LEGITEXT de lois — un match lâche détruit des codes en vigueur (vu)."""
    removed = set()
    with tarfile.open(path, "r:gz") as t:
        while True:
            m = t.next()
            if m is None:
                break
            if not m.name.endswith("liste_suppression_legi_dossier.dat"):
                continue
            f = t.extractfile(m)
            if f is None:
                continue
            for line in io_text(f):
                pathcol = line.split()[0] if line.split() else ""
                if "/code_en_vigueur/" not in pathcol:
                    continue
                mm = re.search(r"/(LEGITEXT\d+)(?:/|$)", pathcol)
                if mm:
                    removed.add(mm.group(1))
    for cid in removed:
        d = data_root() / "live" / cid
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
    return removed


def io_text(fobj):
    import io as _io
    return _io.TextIOWrapper(fobj, encoding="utf-8", errors="replace")


def ensure_archive(name: str, url: str) -> Path:
    dest = data_root() / "tars" / name
    ok = dest.with_suffix(".ok")
    if dest.exists() and ok.exists() and ok.read_text().strip() == str(dest.stat().st_size):
        return dest
    http_download(url, dest)
    ok.write_text(str(dest.stat().st_size))
    return dest


# --------------------------------------------------------------------------- XML

def xml_root(path: Path):
    try:
        return ET.parse(path).getroot()
    except Exception as e:  # noqa: BLE001
        log(f"XML illisible {path.name}: {e}")
        return None


def find_one(cid: str, sub: str) -> Path:
    """Dossier 'struct' ou 'version' du code. Certains dossiers portent l'ancien
    cid en nom de dossier et le nouveau dans le fichier; s'il y a plusieurs
    fichiers, on garde le plus récent (DERNIERE_MODIFICATION) puis le plus gros."""
    d = data_root() / "live" / cid / "texte" / sub
    if not d.exists():
        return Path()
    hits = sorted(d.glob("LEGITEXT*.xml"))
    if len(hits) <= 1:
        return hits[0] if hits else Path()

    def rank(p: Path):
        dm = ""
        r = xml_root(p)
        if r is not None:
            dm = (r.findtext(".//DERNIERE_MODIFICATION") or
                  r.findtext(".//DATE_FIN") or "")
        return (dm, p.stat().st_size)
    return max(hits, key=rank)


def article_path(cid: str, art_id: str) -> Path:
    num = art_id[len("LEGIARTI"):] if art_id.startswith("LEGIARTI") else ""
    if len(num) != 12 or not num.isdigit():
        return Path()
    parts = [num[i:i + 2] for i in range(0, 10, 2)]
    p = data_root() / "live" / cid / "article" / "LEGI" / "ARTI"
    for x in parts:
        p = p / x
    return p / (art_id + ".xml")


def section_path(cid: str, url: str, sct_id: str) -> Path:
    if url:
        return data_root() / "live" / cid / "section_ta" / url.lstrip("/")
    num = sct_id[len("LEGISCTA"):] if sct_id.startswith("LEGISCTA") else ""
    if len(num) != 12 or not num.isdigit():
        return Path()
    parts = [num[i:i + 2] for i in range(0, 10, 2)]
    p = data_root() / "live" / cid / "section_ta" / "LEGI" / "SCTA"
    for x in parts:
        p = p / x
    return p / (sct_id + ".xml")


KIND_PREFIXES = [
    ("PARTIE", ("partie",)),
    ("LIVRE", ("livre",)),
    ("TITRE", ("titre",)),
    ("CHAPITRE", ("chapitre",)),
    ("SOUS_SECTION", ("sous-section", "sous section", "sous_section")),
    ("SECTION", ("section",)),
    ("PARAGRAPHE", ("paragraphe",)),
    ("ANNEXE", ("annexe",)),
]


def classify(title: str) -> str:
    t = re.sub(r"\s+", " ", (title or "").strip()).lower()
    for kind, prefixes in KIND_PREFIXES:
        for p in prefixes:
            if t.startswith(p):
                return kind
    return "AUTRE"


def clean_title(t) -> str:
    return re.sub(r"\s+", " ", (t or "")).strip().rstrip(" .")


ROMAN = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
         "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx",
         "xxi", "xxii", "xxiii", "xxiv", "xxv", "xxvi", "xxvii", "xxviii",
         "xxix", "xxx", "xxxi", "xl", "lii"}


def slugify(s: str, maxlen: int = 64) -> str:
    import unicodedata
    s = clean_title(s).lower().replace(":", "-")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    out = []
    for p in s.split("-"):
        if p in ROMAN:
            out.append(p.upper())
        elif p == "ier":
            out.append("Ier")
        elif p in ("iere", "ieres"):
            out.append("Iere")
        else:
            out.append(p)
    return ("-".join(out))[:maxlen].rstrip("-") or "x"


# --------------------------------------------------------------------------- HTML -> MD

class Html2Md(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.stack = []
        self.lists = []
        self.skip = 0
        self.href = ""

    def _e(self, s):
        self.out.append(s)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        tag = tag.lower()
        self.stack.append(tag)
        if tag == "span":
            if "logolegi" in (a.get("class") or ""):
                self.skip += 1
            return
        if tag == "a":
            self.href = a.get("href") or ""
            self._e("[")
        elif tag == "br":
            self._e("  \n")
        elif tag == "p":
            self._e("\n\n")
        elif tag in ("div", "fieldset"):
            self._e("\n\n")
        elif tag == "ul":
            self.lists.append("ul")
            self._e("\n")
        elif tag == "ol":
            self.lists.append(["ol", int(a.get("start", "1") or 1)])
            self._e("\n")
        elif tag == "li":
            if self.lists:
                top = self.lists[-1]
                if isinstance(top, list):
                    n = top[1]
                    top[1] += 1
                    self._e(f"\n{'  ' * (len(self.lists) - 1)}{n}. ")
                else:
                    self._e(f"\n{'  ' * (len(self.lists) - 1)}- ")
        elif tag in ("b", "strong"):
            self._e("**")
        elif tag in ("i", "em"):
            self._e("*")
        elif tag == "u":
            self._e("__")
        elif tag == "table":
            self._e("\n")
        elif tag == "tr":
            self._e("\n")
        elif tag in ("td", "th"):
            self._e(" | ")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._e("\n\n**")

    def handle_endtag(self, tag):
        tag = tag.lower()
        while self.stack and self.stack[-1] != tag:
            self.stack.pop()
        if self.stack:
            self.stack.pop()
        if tag == "span":
            self.skip = max(0, self.skip - 1)
        elif tag == "a":
            href = self.href
            self.href = ""
            if href.startswith("/"):
                href = SITE + href
            self._e(f"]({href})" if href else "]")
        elif tag in ("b", "strong"):
            self._e("**")
        elif tag in ("i", "em"):
            self._e("*")
        elif tag == "u":
            self._e("__")
        elif tag in ("ul", "ol"):
            if self.lists:
                self.lists.pop()
            self._e("\n")
        elif tag in ("div", "fieldset", "p", "tr"):
            self._e("\n")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._e("**\n")

    def handle_data(self, data):
        if self.skip:
            return
        self._e(re.sub(r"[ \t\r\f\v]+", " ", data))


def html_to_md(fragment: str) -> str:
    if not fragment:
        return ""
    p = Html2Md()
    try:
        p.feed(fragment)
        p.close()
    except Exception:  # noqa: BLE001
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()
    text = "".join(p.out)
    text = re.sub(r"\[([^\]]*)\]\(\)", r"\1", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def contenu_md(node) -> str:
    if node is None:
        return ""
    inner = "".join(ET.tostring(c, encoding="unicode") for c in node)
    if not inner.strip():
        return clean_title(node.text)
    return html_to_md(inner)


# --------------------------------------------------------------------------- rendu d'un code

class CodeRenderer:
    def __init__(self, cid: str):
        self.cid = cid
        self.missing = 0
        self.total_articles = 0

    def meta(self) -> dict:
        meta = {"cid": self.cid, "titre": "", "titrefull": "", "nature": "CODE",
                "version_du": "", "versions_a_venir": [],
                "lien_site": f"{SITE}/codes/id/{self.cid}/"}
        sf = find_one(self.cid, "struct")
        vf = find_one(self.cid, "version")
        if sf.exists():
            r = xml_root(sf)
            if r is not None:
                dm = r.find(".//DERNIERE_MODIFICATION")
                if dm is not None and (dm.text or "").strip():
                    meta["version_du"] = dm.text.strip()
                vv = r.find(".//VERSIONS_A_VENIR")
                if vv is not None:
                    meta["versions_a_venir"] = sorted(
                        {(c.text or "").strip() for c in vv if (c.text or "").strip()})
        if vf.exists():
            r = xml_root(vf)
            if r is not None:
                meta["titre"] = clean_title(r.findtext(".//META_TEXTE_VERSION/TITRE"))
                meta["titrefull"] = clean_title(r.findtext(".//META_TEXTE_VERSION/TITREFULL"))
                meta["etat"] = clean_title(r.findtext(".//META_TEXTE_VERSION/ETAT"))
        if not meta["titre"]:
            ap = next((data_root() / "live" / self.cid / "article").rglob("*.xml"), None) \
                if (data_root() / "live" / self.cid / "article").exists() else None
            if ap is not None:
                r = xml_root(ap)
                if r is not None:
                    meta["titre"] = clean_title(r.findtext(".//TITRE_TXT"))
        if not meta["titre"]:
            meta["titre"] = f"Code {self.cid}"
        if not meta["titrefull"]:
            meta["titrefull"] = meta["titre"]
        return meta

    # -- arbre de structure --------------------------------------------------
    def build_tree(self):
        sf = find_one(self.cid, "struct")
        if not sf.exists():
            return []
        r = xml_root(sf)
        struct = r.find("STRUCT") if r is not None else None
        if struct is None:
            return []
        return self._children(struct, set())

    def _children(self, parent_el, seen):
        kids = []
        for ch in parent_el:
            if ch.tag == "LIEN_SECTION_TA":
                sid = ch.get("id", "")
                etat = (ch.get("etat") or "").upper()
                if etat and etat not in ("VIGUEUR",):
                    continue  # divisions abrogées/modifiées: hors de la version consolidée
                if not sid or sid in seen:
                    continue
                sp = section_path(self.cid, ch.get("url", ""), sid)
                rr = xml_root(sp) if sp.exists() else None
                if rr is None:
                    self.missing += 1
                    continue
                title = clean_title(rr.findtext("TITRE_TA")) or sid
                st = rr.find("STRUCTURE_TA")
                kids.append({"kind": classify(title), "title": title, "sid": sid,
                             "children": self._children(st, seen | {sid}) if st is not None else []})
            elif ch.tag == "LIEN_ART":
                if (ch.get("etat") or "").upper() != "VIGUEUR":
                    continue
                kids.append({"kind": "ARTICLE", "num": (ch.get("num") or "").strip(),
                             "aid": ch.get("id", "")})
        return kids

    # -- découpage : un fichier par TITRE (et ANNEXE), préambules à part ------
    def units(self, tree):
        units = []

        def open_unit(name):
            u = {"name": name, "lines": [], "arts": 0}
            units.append(u)
            return u

        def article_md(u, node, depth):
            lvl = min(depth + 1, 6)
            u["lines"].append("")
            u["lines"].append("#" * lvl + f" Article {node['num']}")
            ap = article_path(self.cid, node["aid"])
            if not ap.exists():
                self.missing += 1
                u["lines"].append("")
                u["lines"].append("*[contenu absent du flux open data à ce stade — cf. version en ligne]*")
                u["arts"] += 1
                return
            r = xml_root(ap)
            if r is None:
                self.missing += 1
                u["arts"] += 1
                return
            body = contenu_md(r.find("BLOC_TEXTUEL/CONTENU"))
            u["lines"].append("")
            u["lines"].append(body if body else "*(article sans texte consolidé)*")
            nota = contenu_md(r.find("NOTA/CONTENU"))
            if nota:
                u["lines"].append("")
                q = re.sub(r"\n+", "\n>\n> ", nota)
                u["lines"].append(f"**Notes :**\n\n> {q}\n>")
            refs = []
            for lien in r.findall("LIENS/LIEN"):
                typ = (lien.get("typelien") or "").upper()
                if typ in ("CITATION", "OPTIONAL_CITATION", "DOMVIS", "PIC", "REFERENCE",
                           "TEXUAL_SOURCE", "TEXTUAL_SOURCE"):
                    continue
                txt = clean_title(lien.text)
                if txt and txt not in refs:
                    refs.append(txt)
            if refs:
                u["lines"].append("")
                u["lines"].append("> " + " · ".join(refs[:6]))
            u["arts"] += 1

        def walk(node, pathchain, depth):
            nonlocal cur
            kind = node["kind"]
            if kind == "ARTICLE":
                article_md(cur, node, depth)
                return
            if kind in ("TITRE", "ANNEXE"):
                own = slugify(node["title"], 60)
                name = "--".join(pathchain[-2:] + [own]) if pathchain else own
                cur = open_unit(name)
                cur["lines"].append(f"# {node['title']}")
                cur["lines"].append("")
                for c in node["children"]:
                    walk(c, pathchain + [own], 1)
                return
            lvl = min(depth + 1, 6)
            cur["lines"].append("")
            cur["lines"].append("#" * lvl + " " + node["title"])
            cur["lines"].append("")
            next_path = pathchain + [slugify(node["title"], 40)] if kind in ("PARTIE", "LIVRE") else pathchain
            for c in node["children"]:
                walk(c, next_path, depth + 1)

        cur = open_unit("00-preambule")
        for n in tree:
            walk(n, [], 0)
        if not cur["lines"]:
            units.pop()
        out = []
        for u in units:
            body = "\n".join(u["lines"]).strip("\n").strip()
            if not body:
                continue
            out.append(u)
        self.total_articles = sum(u["arts"] for u in out)
        return out

    def render(self):
        meta = self.meta()
        tree = self.build_tree()
        if not tree:
            return meta, []
        files = []
        seen_names = {}
        for u in self.units(tree):
            name = u["name"][:150] or "x"
            if name in seen_names:
                seen_names[name] += 1
                name = f"{name}-{seen_names[name]}"
            else:
                seen_names[name] = 1
            fm = ["---",
                  f"code: {json.dumps(meta['titrefull'], ensure_ascii=False)}",
                  f"cid_texte: {meta['cid']}",
                  f"section: {json.dumps(clean_title(name.replace('--', ' — ')), ensure_ascii=False)}",
                  f"version_du: {meta['version_du'] or 'n/a'}",
                  f"articles: {u['arts']}",
                  f"source: {meta['lien_site']}",
                  "licence: Licence Ouverte 2.0 (Etalab) — données DILA/Légifrance",
                  "---", "", ""]
            files.append((name + ".md", "\n".join(fm) + body_join(u)))
        meta["articles"] = self.total_articles
        meta["fichiers"] = len(files)
        meta["introuvables"] = self.missing
        return meta, files


def body_join(u) -> str:
    return "\n".join(u["lines"]).strip("\n").strip() + "\n"


# --------------------------------------------------------------------------- dépôt / git

def write_code_files(slug: str, meta: dict, files) -> bool:
    d = repo_root() / "codes" / slug
    d.mkdir(parents=True, exist_ok=True)
    changed = False
    existing = {p.name for p in d.glob("*")} if d.exists() else set()
    keep = {n for n, _ in files} | {"_meta.json"}
    mj = json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    mf = d / "_meta.json"
    if not mf.exists() or mf.read_text(encoding="utf-8") != mj:
        mf.write_text(mj, encoding="utf-8")
        changed = True
    for name, content in files:
        f = d / name
        if not f.exists() or f.read_text(encoding="utf-8") != content:
            f.write_text(content, encoding="utf-8")
            changed = True
    for stale in existing - keep:
        (d / stale).unlink()
        changed = True
    return changed


def git(repo: Path, *args, check: bool = True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} -> {r.stderr.strip()[:300]}")
    return r


def gh_account() -> str:
    return env_file_var("LEXFR_GH_ACCOUNT") or "jpca"


def gh_token() -> str:
    return (env_file_var("GITHUB_JPCA_LEXFR_TOKEN")
            or env_file_var("GITHUB_JPCA_LEGIFRANCE_TOKEN")
            or env_file_var("GITHUB_TOKEN") or env_file_var("GIT_GITHUB_TOKEN") or "")


def git_ready() -> Path:
    repo = repo_root()
    if not (repo / ".git").exists():
        git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Hermes (sync lex-fr)", check=False)
    git(repo, "config", "user.email", "hermes-lexfr@localhost", check=False)
    url = f"https://github.com/{gh_account()}/lex-fr.git"
    if (repo / ".git").exists():
        cur = git(repo, "remote", "get-url", "origin", check=False)
        if cur.returncode != 0:
            git(repo, "remote", "add", "origin", url)
    token = gh_token()
    cred = repo / ".git" / "git-credentials"
    if token:
        wanted = f"https://x-access-token:{token}@github.com\n"
        if not cred.exists() or cred.read_text() != wanted:
            cred.write_text(wanted, encoding="utf-8")
            os.chmod(cred, 0o600)
        git(repo, "config", "credential.helper", f"store --file={cred}", check=False)
    return repo


def ensure_remote_repo() -> str:
    """Crée jpca/lex-fr via l'API GitHub si absent. Retourne 'ok'/'existant'/'sans token'/'erreur…'."""
    token = gh_token()
    if not token:
        return "sans token"
    acct = gh_account()
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{acct}/lex-fr",
                                     headers={"User-Agent": USER_AGENT,
                                              "Authorization": f"Bearer {token}"})
        urllib.request.urlopen(req, timeout=30)
        return "existant"
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return f"erreur {e.code}"
    except Exception as e:  # noqa: BLE001
        return f"erreur {e}"
    try:
        body = json.dumps({"name": "lex-fr",
                           "description": "Miroir textuel Markdown des codes en vigueur (open data DILA/Légifrance)",
                           "homepage": "https://www.legifrance.gouv.fr/liste/code?etatTexte=VIGUEUR&etatTexte=VIGUEUR_DIFF",
                           "has_issues": False, "has_wiki": False, "auto_init": False}).encode()
        req = urllib.request.Request("https://api.github.com/user/repos", data=body, method="POST",
                                     headers={"User-Agent": USER_AGENT,
                                              "Authorization": f"Bearer {token}",
                                              "Content-Type": "application/json",
                                              "Accept": "application/vnd.github+json"})
        urllib.request.urlopen(req, timeout=30)
        return "créé"
    except Exception as e:  # noqa: BLE001
        return f"création échouée: {e}"


def commit_paths(repo: Path, paths, message: str) -> bool:
    git(repo, "add", "-A", "--", *[str(p) for p in paths])
    if git(repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        return False
    git(repo, "commit", "-q", "-m", message)
    return True


def push(repo: Path) -> str:
    if not gh_token():
        return "skippé: GITHUB_JPCA_LEXFR_TOKEN absent de .env"
    ensure_remote_repo()
    r = git(repo, "push", "-q", "origin", "HEAD:refs/heads/main", check=False)
    return "ok" if r.returncode == 0 else f"échec: {r.stderr.strip()[:200]}"


def generate_index(st: dict) -> None:
    repo = repo_root()
    metas = {}
    d = repo / "codes"
    if d.exists():
        for sub in sorted(d.iterdir()):
            mf = sub / "_meta.json"
            if mf.exists():
                try:
                    metas[sub.name] = json.loads(mf.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    continue
    n = len(metas)
    arts = sum(m.get("articles", 0) for m in metas.values())
    arts_s = f"{arts:,}".replace(",", " ")
    stamp = st.get("last_render_utc", "-")
    lines = [
        "# Codes en vigueur — miroir textuel de Légifrance",
        "",
        f"{n} codes législatifs et réglementaires français en vigueur, en Markdown structuré "
        "(données consolidées identiques aux PDF « dernière version » du site), synchronisé "
        "chaque soir automatiquement depuis l'open data DILA.",
        "",
        "- **Structure** : un dossier par code, **un fichier `.md` par Titre** du code "
        "(+ fichiers séparés pour les préambules et annexes).",
        f"- **Volume** : {n} codes, ~{arts_s} articles en vigueur.",
        f"- **Dernière synchronisation** : {stamp}",
        f"- **Source** : <{BASE_URL}> (dataset LEGI, licence ouverte) — "
        "<https://www.data.gouv.fr/fr/datasets/53ae8af9a3a729709f56d50c/>",
        f"- **Site officiel** : <{SITE}/liste/code?etatTexte=VIGUEUR&etatTexte=VIGUEUR_DIFF>",
        "- **Licence des contenus** : [Licence Ouverte 2.0 / Etalab](LICENCE.txt).",
        "",
        "## VIGUEUR / VIGUEUR_DIFF",
        "",
        "La liste du site fusionne les codes *en vigueur* (VIGUEUR) et leurs *versions à venir* "
        "(VIGUEUR_DIFF, dispositions entrant plus tard en application). Ce miroir rend la version "
        "actuellement en vigueur ; les dates des versions à venir de chaque code figurent dans la "
        "colonne ci-dessous et dans chaque `_meta.json`. Quand DILA consolide une version à venir, "
        "la bascule apparaît ici la nuit suivante.",
        "",
        "## Index",
        "",
        "| Code | Version du | À venir | Articles | Dossier |",
        "|---|---|---|---|---|",
    ]
    for slug, m in sorted(metas.items(), key=lambda kv: (kv[1].get("titrefull") or "").lower()):
        vav = ", ".join(m.get("versions_a_venir") or []) or "—"
        titre = m.get("titrefull") or m.get("titre") or slug
        lien = m.get("lien_site", "")
        lines.append(f"| [{titre}]({lien}) | {m.get('version_du') or '—'} | {vav} "
                     f"| {m.get('articles', 0)} | [`{slug}`](codes/{slug}/) |")
    (repo / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    lic = repo / "LICENCE.txt"
    if not lic.exists():
        lic.write_text(
            "Contenus juridiques : Licence Ouverte / Open Licence version 2.0 (Etalab).\n"
            "Producteur / source : DILA — diffusion open data du contenu de Légifrance\n"
            f"{BASE_URL}\n\n"
            "Pipeline de synchronisation (scripts) : MIT.\n", encoding="utf-8")


# --------------------------------------------------------------------------- rendu lot

def codes_dirs():
    live = data_root() / "live"
    return [d.name for d in sorted(live.iterdir())
            if d.is_dir() and re.match(r"^LEGITEXT\d+$", d.name) and (d / "texte" / "struct").exists()]


def render_codes(st: dict, only_cids=None):
    """Re-rend la liste (ou tous). Retourne (changed_slugs, {slug: meta}, deleted_slugs)."""
    repo = git_ready()
    st_codes = st.setdefault("codes", {})
    used = {info["slug"]: cid for cid, info in st_codes.items() if info.get("slug")}
    now = set(codes_dirs())
    changed, deleted, metas = [], [], {}
    todo = sorted(only_cids) if only_cids else sorted(now)
    for cid in todo:
        if cid not in now:
            info = st_codes.pop(cid, None)
            if info and info.get("slug") and (repo / "codes" / info["slug"]).exists():
                shutil.rmtree(repo / "codes" / info["slug"])
                deleted.append(info["slug"])
            continue
        rend = CodeRenderer(cid)
        meta, files = rend.render()
        if not files:
            continue
        prev = st_codes.get(cid, {})
        # le slug découle du titre courant, jamais du slug mémorisé sinon
        # un renommage merge (branche fix/renommage) recréerait l'ancien dossier
        slug = slugify(meta["titrefull"], 70)
        owner = used.get(slug)
        if owner and owner != cid:
            base, i = slug, 2
            while used.get(f"{base}-{i}") not in (None, cid):
                i += 1
            slug = f"{base}-{i}"
        used[slug] = cid
        old = prev.get("slug")
        if old and old != slug:
            stale = repo / "codes" / old
            if stale.exists():
                shutil.rmtree(stale)
                deleted.append(old)
        st_codes[cid] = {"slug": slug, "titre": meta["titrefull"], "version_du": meta["version_du"]}
        if write_code_files(slug, meta, files):
            changed.append(slug)
        metas[slug] = meta
    return changed, metas, deleted


# --------------------------------------------------------------------------- commandes

def stage_seed(args) -> int:
    """Applique la base globale DILA dans live/ (idempotent, resumable au grain de l'archive)."""
    st = load_state()
    gname, urls = listing_archives()
    if st.get("global_archive") == gname and (data_root() / "global.done").exists():
        log(f"base globale {gname} déjà appliquée — rien à faire")
        return 0
    log(f"seed — base globale: {gname}")
    gpath = ensure_archive(gname, urls[gname])
    touched = apply_archive(gpath)
    (data_root() / "global.done").write_text(gname)
    gstamp = gname[len(GLOBAL_PREFIX):].replace("-", "")[:14]
    st["global_archive"] = gname
    st["global_stamp"] = gstamp
    st["applied"] = []          # nouveau global -> replay complet
    st.setdefault("codes", {})
    save_state(st)
    log(f"seed terminé: {len(touched)} dossiers de codes extraits")
    return 0


def stage_replay(args) -> int:
    """Applique les flux quotidiens manquants; s'arrête proprement au bout de --budget secondes."""
    st = load_state()
    if not st.get("global_archive"):
        raise SystemExit("seed requis d'abord")
    gname, urls = listing_archives()
    applied = set(st.get("applied") or [])
    pending = [n for n in sorted(urls) if DAILY_RE.match(n) and n not in applied
               and n[5:19].replace("-", "") > st["global_stamp"]]
    t0 = time.time()
    log(f"replay — {len(pending)} archives en attente")
    done = 0
    for n in pending:
        p = ensure_archive(n, urls[n])
        apply_archive(p)
        apply_suppressions(p)
        st["applied"].append(n)
        done += 1
        if done % 10 == 0 or done == len(pending):
            save_state(st)
            log(f"  {done}/{len(pending)} ({n})")
        if args.budget and time.time() - t0 > args.budget:
            save_state(st)
            log(f"budget atteint — reprise ultérieure ({done}/{len(pending)} faits)")
            return 0
    save_state(st)
    log(f"replay complet: {done} archives appliquées")
    return 0


def stage_finish(args) -> int:
    st = load_state()
    gname, urls = listing_archives()
    pending = [n for n in sorted(urls) if DAILY_RE.match(n) and n not in set(st.get("applied") or [])
               and n[5:19].replace("-", "") > st["global_stamp"]]
    if pending and not args.force:
        log(f"finish refusé: {len(pending)} flux encore en attente (lancer replay)")
        return 1
    log("rendu Markdown complet…")
    t0 = time.time()
    changed, metas, deleted = render_codes(st)
    st["last_render_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save_state(st)
    generate_index(st)
    repo = git_ready()
    git(repo, "add", "-A")
    if git(repo, "diff", "--cached", "--quiet", check=False).returncode != 0:
        git(repo, "commit", "-q", "-m",
            f"Import initial: {len(metas)} codes en vigueur "
            f"(open data DILA LEGI, {datetime.now(timezone.utc).strftime('%Y-%m-%d')})")
    log(f"  rendu: {len(metas)} codes, {int(time.time()-t0)}s")
    if args.push:
        log(f"push: {push(repo)}")
    log("bootstrap terminé")
    return 0


def cmd_bootstrap(args) -> int:
    stage_seed(argparse.Namespace())
    stage_replay(argparse.Namespace(budget=0))
    return stage_finish(args)


def cmd_update(args) -> int:
    st = load_state()
    if not st.get("global_archive"):
        raise SystemExit("bootstrap requis d'abord")
    repo = git_ready()
    gname, urls = listing_archives()
    if gname != st.get("global_archive"):
        log(f"nouvelle base globale chez DILA ({gname}) — re-bootstrap complet nécessaire")
        st = {"global_archive": gname, "applied": [], "codes": st.get("codes", {})}
        save_state(st)
        return cmd_bootstrap(argparse.Namespace(push=True, force=True))
    gstamp = gname[len(GLOBAL_PREFIX):].replace("-", "")[:14]
    applied = set(st.get("applied") or [])
    pending = [n for n in sorted(urls) if DAILY_RE.match(n) and n not in applied
               and n[5:19].replace("-", "") > gstamp]
    full = bool(getattr(args, "full", False))
    if not pending and not full:
        log("aucune nouvelle archive DILA")
        return 0
    touched = set()
    for n in pending:
        p = ensure_archive(n, urls[n])
        touched |= apply_archive(p)
        touched |= apply_suppressions(p)
        st["applied"].append(n)
        log(f"appliqué {n}")
    save_state(st)
    if full:
        log("mode --full : rendu complet de tous les codes")
        changed, metas, deleted = render_codes(st)
    else:
        changed, metas, deleted = render_codes(st, only_cids=touched)
    st["last_render_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save_state(st)
    commits = []
    for slug in changed:
        m = metas.get(slug, {})
        title = m.get("titrefull") or m.get("titre") or slug
        ver = m.get("version_du") or "?"
        if commit_paths(repo, [repo / "codes" / slug],
                        f"{title}: version du {ver} (maison des codes en vigueur — source DILA LEGI)"):
            commits.append(slug)
    for slug in deleted:
        commit_paths(repo, [repo / "codes" / slug], f"Code retiré de l'open data (non en vigueur): {slug}")
    if commits or deleted:
        generate_index(st)
        commit_paths(repo, [repo / "README.md", repo / "LICENCE.txt"],
                     f"index: {len(commits)} code(s) mis à jour")
        msg = push(repo)
        summary = f"lex-fr: {len(commits)} code(s) mis à jour et poussés ({msg})"
        log(summary)
        if commits:
            print(summary)
        if not msg.startswith("ok"):
            # un push raté n'est PAS un succès silencieux
            log(f"FATAL push: {msg}")
            return 3
    else:
        log("flux appliqués mais aucun contenu de code modifié")
    return 0


def cmd_render(args) -> int:
    st = load_state()
    changed, metas, deleted = render_codes(st, only_cids=[args.code] if args.code else None)
    save_state(st)
    print(json.dumps({"changed": changed, "deleted": deleted, "codes": len(metas)},
                     ensure_ascii=False, indent=1))
    return 0


def cmd_reindex(args) -> int:
    st = load_state()
    generate_index(st)
    repo = git_ready()
    if commit_paths(repo, [repo / "README.md", repo / "LICENCE.txt"], "index: régénéré"):
        print(f"lex-fr: index régénéré, push {push(repo)}")
    return 0


def cmd_status(args) -> int:
    st = load_state()
    print(json.dumps({"global": st.get("global_archive"),
                      "applied_count": len(st.get("applied") or []),
                      "last_archives": (st.get("applied") or [])[-3:],
                      "codes": len(st.get("codes") or {}),
                      "updated_utc": st.get("updated_utc"),
                      "last_render_utc": st.get("last_render_utc"),
                      "github_token_present": bool(gh_token())},
                     ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Pipeline lex-fr : codes en vigueur Légifrance vers GitHub jpca/lex-fr (open data DILA LEGI)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bootstrap")
    b.add_argument("--push", action="store_true")
    b.add_argument("--force", action="store_true")
    b.set_defaults(func=cmd_bootstrap)
    sub.add_parser("seed").set_defaults(func=stage_seed)
    rp = sub.add_parser("replay")
    rp.add_argument("--budget", type=int, default=480, help=" secondes max, puis exit propre (0 = sans limite)")
    rp.set_defaults(func=stage_replay)
    fi = sub.add_parser("finish")
    fi.add_argument("--push", action="store_true")
    fi.add_argument("--force", action="store_true")
    fi.set_defaults(func=stage_finish)
    up = sub.add_parser("update")
    up.add_argument("--full", action="store_true",
                    help="re-rend TOUS les codes et commit chaque différence (rattrapage)")
    up.set_defaults(func=cmd_update)
    r = sub.add_parser("render")
    r.add_argument("--code")
    r.set_defaults(func=cmd_render)
    sub.add_parser("reindex").set_defaults(func=cmd_reindex)
    sub.add_parser("status").set_defaults(func=cmd_status)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
