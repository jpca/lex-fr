#!/usr/bin/env python3
"""lex-fr — construit le site statique des analyses (pour GitHub Pages).

Entrées : un ou plusieurs dossiers de profil contenant des
Analyses/Changements_<date>.md. Sortie : site HTML statique autonome
(index, un onglet par profil, pages par jour et par code).

Usage :
    python3 build_site.py --out site/ \
        formelle=chemin/vers/Analyses simple=autre/chemin/Analyses
"""
import argparse
import collections
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

MONTHS = ("janvier", "février", "mars", "avril", "mai", "jun" if False else "juin",
          "juillet", "août", "septembre", "octobre", "novembre", "décembre")

CSS = """
:root{--bg:#fff;--fg:#1f2328;--mut:#59636e;--acc:#0969da;--bord:#d1d9e0;
--card:#f6f8fa;--onglet:#0969da}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:0 20px}
header.top{border-bottom:1px solid var(--bord);background:var(--card)}
.topbar{display:flex;align-items:baseline;gap:14px;padding:10px 0;font-size:14px}
.topbar .brand{font-weight:700;color:var(--fg);text-decoration:none}
.topbar a{color:var(--acc);text-decoration:none}
h1{font-size:26px;margin:26px 0 4px}
.sub{color:var(--mut);margin:0 0 18px}
nav.tabs{display:flex;gap:8px;border-bottom:1px solid var(--bord);margin-bottom:18px;flex-wrap:wrap}
nav.tabs a{padding:8px 14px;border-radius:6px 6px 0 0;color:var(--mut);text-decoration:none;font-weight:500}
nav.tabs a.on{background:var(--onglet);color:#fff}
.day{border:1px solid var(--bord);border-radius:8px;margin:0 0 14px;overflow:hidden}
.day>summary{cursor:pointer;padding:12px 16px;background:var(--card);list-style:none;
display:flex;justify-content:space-between;gap:12px;align-items:center}
.day>summary::-webkit-details-marker{display:none}
.day h2{font-size:17px;margin:0}
.day .n{color:var(--mut);font-size:13px;white-space:nowrap}
.day .body{padding:4px 20px 16px}
.sec{margin:20px 0;padding-top:4px;border-top:1px dashed var(--bord)}
.sec:first-child{border-top:none}
.sec h3{font-size:16px;margin:10px 0 2px}
.sec .meta{color:var(--mut);font-size:12.5px;margin:0 0 8px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.sec .meta a{color:var(--acc);text-decoration:none}
blockquote{margin:10px 0;padding:6px 14px;border-left:3px solid var(--bord);color:var(--mut);font-size:14.5px}
strong{font-weight:600}
ul{padding-left:22px}
li{margin:4px 0}
code{background:var(--card);border:1px solid var(--bord);border-radius:4px;padding:1px 5px;
font:13px ui-monospace,SFMono-Regular,Menlo,monospace}
a{color:var(--acc)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px;margin:14px 0}
.card{border:1px solid var(--bord);border-radius:8px;padding:12px 14px;background:#fff;text-decoration:none;color:inherit;display:block}
.card:hover{border-color:var(--acc)}
.card .t{font-weight:600}
.card .d{color:var(--mut);font-size:13px}
footer{color:var(--mut);font-size:13px;padding:26px 0 40px;border-top:1px solid var(--bord);margin-top:30px}
"""

MD_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ICODE = re.compile(r"`([^`]+)`")


def fr_date(yyyymmdd):
    y, m, d = int(yyyymmdd[:4]), int(yyyymmdd[4:6]), int(yyyymmdd[6:8])
    return f"{d} {MONTHS[m - 1]} {y}"


def inline(s):
    s = html.escape(s, quote=False)
    s = MD_LINK.sub(lambda mm: f'<a href="{mm.group(2)}" rel="nofollow">'
                    f'{mm.group(1)}</a>', s)
    s = BOLD.sub(r"<strong>\1</strong>", s)
    return ICODE.sub(r"<code>\1</code>", s)


def md_to_html(md):
    """sous-ensemble Markdown suffisant pour nos fichiers générés."""
    out, ul = [], False
    for line in md.splitlines():
        if re.match(r"^[-*] ", line):
            if not ul:
                out.append("<ul>")
                ul = True
            out.append(f"<li>{inline(line[2:])}</li>")
            continue
        if ul:
            out.append("</ul>")
            ul = False
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            lvl = min(len(m.group(1)) + 1, 5)
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if ul:
        out.append("</ul>")
    return "\n".join(out)


SECH = re.compile(r"^### (.+)$", re.M)


def parse_day(md):
    """retourne (en_tete_html, [(titre, meta, html)])."""
    parts = SECH.split(md)
    head = parts[0].strip()
    secs = []
    for i in range(1, len(parts), 2):
        title = parts[i].strip()
        body = parts[i + 1] if i + 1 < len(parts) else ""
        meta = ""
        mm = re.match(r"^`codes/([^`]+)`\s*·\s*commit\s+`([0-9a-f]+)`.*",
                      body.strip().splitlines()[0] if body.strip() else "")
        if mm:
            slug, sha = mm.group(1), mm.group(2)
            first, *rest = body.strip().splitlines()
            meta = (" ".join(re.findall(r"·.*", first))).strip("· ")
            body = "\n".join(rest)
            secs.append((title,
                         f'codes/<wbr>{html.escape(slug)} · '
                         f'<a href="https://github.com/jpca/lex-fr/commit/{sha}">'
                         f'{sha[:8]}</a> {meta}',
                         md_to_html(body), slug, sha))
        else:
            secs.append((title, "", md_to_html(body), "", ""))
    return head, secs


def page(title, sub, tabs, body, depth=0):
    up = "../" * depth
    tabs_html = ""
    if tabs:
        items = "".join(
            f'<a class="{"on" if t == tabs.get("_on") else ""}" '
            f'href="{up}profil/{t}/">{labels[t]}</a>'
            for t in tabs["profiles"]) if False else ""
    nav = ""
    if tabs:
        nav = ('<nav class="tabs">'
               + f'<a class="{"on" if tabs["_on"] == "__accueil" else ""}" href="{up}">Analyses</a>'
               + "".join(f'<a class="{"on" if p == tabs["_on"] else ""}" '
                         f'href="{up}profil/{p}/">{tabs["labels"][p]}</a>'
                         for p in tabs["profiles"])
               + "</nav>")
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} — lex-fr</title>
<link rel="stylesheet" href="{up}lexfr.css"></head>
<body>
<header class="top"><div class="wrap topbar">
  <a class="brand" href="{up}">lex-fr</a>
  <span>Miroir des codes législatifs et réglementaires français en vigueur avec analyses des changements</span>
  <span style="margin-left:auto"><a href="https://github.com/jpca/lex-fr">dépôt git</a></span>
</div></header>
<div class="wrap">
{nav}
<h1>{html.escape(title)}</h1>
<p class="sub">{sub}</p>
{body}
<footer>
Analyses générées automatiquement par LLM à partir des diffs git du flux
open data DILA — source faisant foi : <a href="https://www.legifrance.gouv.fr">legifrance.gouv.fr</a>
sous Licence Ouverte / Open Licence 2.0 (Etalab).
<br/>

Analyses sous <a href="https://creativecommons.org/licenses/by-nd/4.0/">Licence Creative Common Attribution-NoDerivatives 4.0 International</a>

Ce ne sont pas des avis juridique; il est possible que le contenu généré soit incorrect.
</footer>
</div></body></html>
"""


def build(sources, out):
    out = Path(out)
    (out / "profil").mkdir(parents=True, exist_ok=True)
    (out / "lexfr.css").write_text(CSS, encoding="utf8")
    labels = {}
    all_data = {}
    for prof, src in sources.items():
        src = Path(src)
        files = sorted(src.glob("Changements_*.md"))
        days = {}
        for f in files:
            date = f.stem.split("_", 1)[1]
            days[date] = f.read_text(encoding="utf8")
        all_data[prof] = days
        labels[prof] = {"formelle": "Formelle", "simple": "Simple"}.get(
            prof, prof.capitalize())

    pdir = out / "profil"
    # une page par profil, et pages par jour
    for prof, days in all_data.items():
        d = pdir / prof
        d.mkdir(exist_ok=True)
        tabs = {"profiles": list(all_data), "labels": labels, "_on": prof}
        # index du profil : accordéons par jour
        blocks = []
        codes_index = collections.Counter()
        for date in sorted(days, reverse=True):
            head, secs = parse_day(days[date])
            inner = []
            for title, meta, body_html, slug, sha in secs:
                if slug:
                    codes_index[slug] += 1
                    cd = (f'<a href="code/{slug}.html">{html.escape(title)}</a>')
                else:
                    cd = html.escape(title)
                inner.append(
                    f'<section class="sec"><h3>{cd}</h3>'
                    + (f'<p class="meta">{meta}</p>' if meta else "")
                    + body_html + "</section>")
            blocks.append(
                f'<details class="day"><summary><h2>{fr_date(date)}</h2>'
                f'<span class="n">{len(secs)} analyse(s) → '
                f'<a href="jour/{date}.html">page seule</a></span></summary>'
                f'<div class="body">{"".join(inner)}</div></details>')
        (d / "index.html").write_text(
            page(f"Analyses · profil « {labels[prof]} »",
                 "Un jour par bloc dépliable ; cliquer sur la date.",
                 tabs, "".join(blocks), depth=2), encoding="utf8")
        for date in days:
            head, secs = parse_day(days[date])
            jour = []
            for title, meta, body_html, slug, sha in secs:
                jour.append(f'<section class="sec"><h3>{html.escape(title)}</h3>'
                            + (f'<p class="meta">{meta}</p>' if meta else "")
                            + body_html + "</section>")
            (d / "jour").mkdir(exist_ok=True)
            (d / "jour" / f"{date}.html").write_text(
                page(fr_date(date), f"Profil « {labels[prof]} » — "
                     f'<a href="../">tous les jours</a>',
                     tabs, "".join(jour), depth=3), encoding="utf8")
        # index par code
        codes = d / "code"
        codes.mkdir(exist_ok=True)
        for slug, n in codes_index.items():
            secs2 = []
            for date in sorted(days, reverse=True):
                _, ss = parse_day(days[date])
                for title, meta, body_html, sl, sha in ss:
                    if sl == slug:
                        secs2.append(
                            f'<section class="sec"><h3>{html.escape(title)} — '
                            f'{fr_date(date)}</h3>'
                            + (f'<p class="meta">{meta}</p>' if meta else "")
                            + body_html + "</section>")
            (codes / f"{slug}.html").write_text(
                page(slug.replace("-", " "),
                     f'<br/>{n} jour(s) de changement <br/> profil « {labels[prof]} »',
                     tabs, "".join(secs2), depth=3), encoding="utf8")

    # accueil global : dernières dates par profil + choix profil
    cards = []
    for prof, days in all_data.items():
        last = max(days) if days else "—"
        cards.append(
            f'<a class="card" href="profil/{prof}/"><span class="t">{labels[prof]}</span>'
            f'<span class="d"><br/>{len(days)} jour(s) analysés<br/>dernier : '
            f'{fr_date(last) if last != "—" else "—"}</span></a>')
    body = ('<p>Les analyses de changements des codes sont publiées sur des '
            'branches distinctes du dépôt git, avec des styles différents.</p>'
            f'<div class="grid">{"".join(cards)}</div>')
    (out / "index.html").write_text(
        page("Analyses des changements", "Veille automatique du miroir lex-fr",
             {"profiles": list(all_data), "labels": labels, "_on": "__accueil"},
             body, depth=0), encoding="utf8")
    return sum(len(v) for v in all_data.values())


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("sources", nargs="+", help="profil=chemin/Analyses")
    a = ap.parse_args(argv[1:])
    srcs = dict(s.split("=", 1) for s in a.sources)
    n = build(srcs, a.out)
    print(f"site écrit dans {a.out} ({n} jour(s) agrégés)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
