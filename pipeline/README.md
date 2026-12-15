# pipeline/ — traitements du miroir lex-fr

Ce dossier contient **tout** le code du miroir, versionné avec les données.
La copie de travail du dépôt (`$HERMES_HOME/cache/lexfr/repo`) sert aussi de
checkout d'exécution : le cron nocturne lance directement ces fichiers.

## Fichiers

| fichier | rôle |
|---|---|
| `lexfr_pipeline.py` | import DILA → XML → Markdown, commits par code, push GitHub |
| `lexfr_analysis.py` | analyses LLM des diffs de commits → `Analyses/Changements_<AAAAMMDD>.md` |
| `run-nightly.sh` | passe nocturne (verrou, logs, alertes, digest stdout) |

## Lancement

```sh
# cron (23:55 Europe/Paris) — délégué depuis $HERMES_HOME/scripts/lexfr/run-nightly.sh
bash pipeline/run-nightly.sh

# sous-commandes du pipeline
python3 pipeline/lexfr_pipeline.py status
python3 pipeline/lexfr_pipeline.py update          # passe complète (comme la nuit)
python3 pipeline/lexfr_pipeline.py render --code LEGITEXT000006070721
python3 pipeline/lexfr_pipeline.py bootstrap       # re-seed base globale + replay

# analyses seules
python3 pipeline/lexfr_analysis.py backfill --from a3be737 [--push]
python3 pipeline/lexfr_analysis.py status
```

## Configuration (env ou `$HERMES_HOME/.env`)

- `GITHUB_JPCA_LEXFR_TOKEN` — push GitHub (défaut remote : `jpca/lex-fr`).
- `OPENROUTER_API_KEY` (ou `LEXFR_LLM_API_KEY`) — analyses LLM.
  - `LEXFR_LLM_MODEL` — modèle(s) en liste de repli, défaut `anthropic/claude-haiku-4.5`.
  - `LEXFR_LLM_BASE` — endpoint compatible OpenAI, défaut OpenRouter.
- `LEXFR_DATA` — racine de données, défaut `$HERMES_HOME/cache/lexfr`
  (`tars/`, `live/`, `repo/`, `logs/`, `state.json`, `analysis_cache.json`).

## Cycle nocturne

1. listage DILA → nouvelles archives `LEGI_*.tar.gz` téléchargées et appliquées ;
2. rendu Markdown des codes touchés → **un commit par code** ;
3. `README.md` (index) commité ;
4. **analyses LLM** des commits de code (cache `analysis_cache.json`,
   reprise sur incident) → fichier(s) `Analyses/Changements_<date>.md`
   → commit `analyses:` ;
5. push unique ; digest d'une ligne sur stdout (livré par le cron).

Les commits de service (`index:`, `analyses:`, `pipeline:`…) ne sont pas
analysés — pas de récursion.

## Mise à jour du pipeline

Modifier **les fichiers de ce dossier dans le dépôt** (puis commit `pipeline:`
et push) : c'est cette copie qui tourne chaque nuit. Le script cron
`$HERMES_HOME/scripts/lexfr/run-nightly.sh` n'est qu'un délégué.

## Profils d'analyse et branches (modèle 2026-12)

`main` ne contient QUE le miroir (codes + index). Chaque profil d'analyse
(`profiles.json` + `prompts/<profil>/*.md`) écrit `Analyses/` +
`.analysis_cache.json` sur SA branche orphan `analyses/<profil>` :

- `formelle` — veille juridique factuelle (comportement historique) ;
- `simple` — langage courant, liens `Robert`/`Wikipédia` LIBELLÉS (simple
  lien, jamais de citation du dictionnaire), et **skip** des commits purement
  formels (marqueur FORMEL, pas d'analyse écrite).

```sh
python3 pipeline/lexfr_analysis.py branch --profile formelle [--no-push]
python3 pipeline/lexfr_analysis.py branch --all
python3 pipeline/lexfr_analysis.py branch --all --since 2026-11-12  # ré-analyse forcée (date ou sha)
python3 pipeline/lexfr_analysis.py status
```

Le backfill normal est automatique : chaque branche porte son curseur
(`last_sha` de `.analysis_cache.json`) et rattrape seule les nuits ratées.
`--since` force la ré-analyse depuis une date/sha (écrase les entrées de
cette période ; les anciens fichiers journaliers restent dans l'historique
de la branche, et les jours antérieurs à la date sont laissés intacts).

Le prompt se modifie dans `prompts/<profil>/system*.md` (versionné, relu en
SDK à chaque run) ; modèle/tempérage par profil dans `profiles.json`.

## GitHub Actions (`/.github/workflows/`)

- `nightly.yml` (23h30 UTC ≈ 00h30 Paris été / 23h30 hiver) : `update` du
  miroir via `actions/cache` (tar de `live/`+`tars/`+`state.json`, ~1 Go ;
  cache froid → `bootstrap --push` ~30-45 min), matrice d'analyses par
  profil, digest Telegram optionnel. Secrets : `OPENROUTER_API_KEY`,
  `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` ; vars : `LEXFR_LLM_MODEL`,
  `LEXFR_LLM_BASE`. Push avec le `GITHUB_TOKEN` intégré (`contents: write`).
- `pages.yml` (remplace pages-preview) : construit le site via
  `build_site.py` (agrège les branches de profils) et le DÉPLOIE sur
  `jpca.github.io/lex-fr/` — automatique après chaque `nightly` ou
  `render-only`, plus déclenchement manuel. Réglage unique requis :
  Settings → Pages → Build source = GitHub Actions.
- `render-only.yml` : re-render complet des fichiers journaliers depuis les
  caches de branches, ZÉRO appel LLM (après un changement de format
  d'en-tête par ex.) — CLI équivalent :
  `python3 pipeline/lexfr_analysis.py branch --all --render-only`.
