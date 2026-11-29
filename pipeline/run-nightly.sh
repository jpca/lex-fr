#!/usr/bin/env bash
# lex-fr — passe nocturne (cron no_agent 23:55 Europe/Paris, flux DILA ~23h45).
# CE SCRIPT VIT DANS LE DEPOT (pipeline/run-nightly.sh) ; le point d'entrée
# cron $HERMES_HOME/scripts/lexfr/run-nightly.sh ne fait que déléguer ici.
# Applique les flux DILA non appliqués, rend les codes modifiés, commit un
# commit par code, fait analyser les diffs par LLM (Analyses/), push.
#
# Convention no_agent : stdout = message livré au channel.
#   - vide            -> nuit sans nouveauté (ou passe déjà en cours)
#   - 1 ligne digest  -> codes mis à jour / analyses
#   - ligne ALERTE    -> échec ; le script sort toujours 0, l'alerte est dans stdout
# Portabilité : chemins dérivés de la position du script, aucun chemin dur.
set -uo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
HH="${HERMES_HOME:?HERMES_HOME non défini}"
PIPE_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(dirname "$PIPE_DIR")"
DATA="${LEXFR_DATA:-$(dirname "$REPO")}"
mkdir -p "$DATA/logs"
LOCK="$DATA/.nightly.lock"
STAMP="$(date -u +%Y%m%d-%H%M%S)"
ERRLOG="$DATA/logs/update-$STAMP.err"
OUTLOG="$DATA/logs/update-$STAMP.out"

# anti-chevauchement : bootstrap/replay/passes tiennent le même verrou
if command -v flock >/dev/null 2>&1; then
  exec 9>"$LOCK"
  flock -n 9 || exit 0   # une passe tourne déjà — silencieux
fi

python3 "$PIPE_DIR/lexfr_pipeline.py" update >"$OUTLOG" 2>"$ERRLOG"
RC=$?
find "$DATA/logs" -name 'update-*.o?t?' -mtime +40 -delete 2>/dev/null || true

if [ $RC -ne 0 ]; then
  {
    echo "ALERTE lex-fr: la passe nocturne a échoué (exit $RC)."
    tail -5 "$ERRLOG" 2>/dev/null | sed "s/^/  /"
    echo "  log: \$HERMES_HOME/cache/lexfr/logs/"
  } | tr "\n" " "
  echo
  exit 0
fi

if [ -s "$OUTLOG" ]; then
  cat "$OUTLOG"
  exit 0
fi

# python a fini proprement mais n'a rien écrit : ni digest, ni trace de
# travail dans le log stderr -> suspicion d'échec silencieux (lock, etc.)
if ! grep -qE '(aucune nouvelle archive|aucun changement|mis à jour|pouss|terminée)' "$ERRLOG" 2>/dev/null; then
  echo "ALERTE lex-fr: passe nocturne sans résultat — voir \$HERMES_HOME/cache/lexfr/logs/update-$STAMP.err ($(tail -1 "$ERRLOG" 2>/dev/null || echo vide))"
fi
exit 0
