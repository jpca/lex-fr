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
