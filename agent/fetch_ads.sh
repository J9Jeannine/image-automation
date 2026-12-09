#!/bin/bash
# fetch_ads.sh <zielordner> <ad_id> [<ad_id> ...]
#
# Holt mehrere Ads, aber GEDROSSELT -- und wiederholt Fehlschlaege einzeln.
#
# WARUM GEDROSSELT (gemessen am 2026-12-07):
#   8 Abrufe gleichzeitig  -> 6 blieben im Bot-Schutz haengen (14 Reloads, nichts).
#   4-6 gleichzeitig       -> alle durch.
#   dieselben 6 einzeln    -> durch.
# Facebook prueft haerter, je mehr Abrufe gleichzeitig von einer Adresse kommen. Wer
# "einen Agenten pro Link, alle parallel" startet, erzeugt also selbst die Fehlschlaege,
# die danach als "Ad nicht verfuegbar" gemeldet werden. Deshalb diese Datei: sie nimmt
# dem Agenten die Entscheidung ab.
#
# Ausgabe: pro ID eine Datei <zielordner>/<id>.json (wie fetch_ad.js) und am Ende eine
# Zusammenfassung auf stdout. Exit 1, wenn am Ende noch eine ID fehlt.
set -u

PARALLEL=3        # nie hoeher setzen, siehe oben
PAUSE=6           # Sekunden zwischen den Wellen
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

ZIEL="${1:?Zielordner fehlt}"; shift
IDS=("$@")
[ ${#IDS[@]} -gt 0 ] || { echo "Keine Ad-ID uebergeben."; exit 1; }
mkdir -p "$ZIEL"

hole() {  # hole <id>
  timeout 300 node "$REPO/agent/fetch_ad.js" "$1" "$ZIEL/$1" > "$ZIEL/$1.json" 2>"$ZIEL/$1.err"
}

geklappt() {  # geklappt <id>
  python3 -I -c "
import json,sys
try: sys.exit(0 if json.load(open('$ZIEL/$1.json'))['ok'] else 1)
except Exception: sys.exit(1)"
}

# Was schon da ist, wird nicht erneut geholt -- dieselbe Resume-Logik wie
# CLAUDE.md 3a, nur eine Ebene tiefer. Ohne das holt ein zweiter Aufruf im selben
# Zielordner alles noch einmal: jeder Abruf ist eine Gelegenheit, in den Bot-Schutz
# zu laufen, und bei einem Wiederholungslauf sind das ausgerechnet die IDs, die
# beim ersten Mal schon geklappt haben.
TUN=()
UEBERSPRUNGEN=0
for id in "${IDS[@]}"; do
  if geklappt "$id"; then UEBERSPRUNGEN=$((UEBERSPRUNGEN+1)); else TUN+=("$id"); fi
done
if [ "$UEBERSPRUNGEN" -gt 0 ]; then
  echo "$UEBERSPRUNGEN von ${#IDS[@]} IDs liegen schon als Ergebnis vor -- nicht erneut geholt."
fi

# Erste Runde: in Wellen von PARALLEL.
i=0
for id in ${TUN[@]+"${TUN[@]}"}; do
  hole "$id" &
  i=$((i+1))
  if [ $((i % PARALLEL)) -eq 0 ]; then wait; sleep "$PAUSE"; fi
done
wait

# Zweite Runde: was fehlt, einzeln und mit Pause. Das holt den Bot-Schutz auf.
FEHLT=()
for id in "${IDS[@]}"; do geklappt "$id" || FEHLT+=("$id"); done
if [ ${#FEHLT[@]} -gt 0 ]; then
  echo "Zweite Runde, einzeln: ${FEHLT[*]}"
  for id in "${FEHLT[@]}"; do sleep "$PAUSE"; hole "$id"; done
fi

# Dritte Runde: derselbe Weg noch einmal. Danach ist Schluss, dann ist es ein Befund.
FEHLT=()
for id in "${IDS[@]}"; do geklappt "$id" || FEHLT+=("$id"); done
if [ ${#FEHLT[@]} -gt 0 ]; then
  echo "Dritte Runde, einzeln: ${FEHLT[*]}"
  for id in "${FEHLT[@]}"; do sleep $((PAUSE * 2)); hole "$id"; done
fi

echo "--- Ergebnis ---"
OFFEN=0
for id in "${IDS[@]}"; do
  python3 -I -c "
import json
try: d=json.load(open('$ZIEL/$id.json'))
except Exception as e: print('$id  KEIN ERGEBNIS (%s)' % e); raise SystemExit
c=d.get('copy') or {}
if d['ok']:
    print('$id  OK  %d Bild(er), Copy: %s' % (len(d['images']), 'ja' if c.get('primary_text') else 'FEHLT'))
else:
    print('$id  FEHLGESCHLAGEN: %s' % (d.get('error') or 'unbekannt')[:150])"
  geklappt "$id" || OFFEN=$((OFFEN+1))
done
if [ "$OFFEN" -gt 0 ]; then
  echo "$OFFEN von ${#IDS[@]} IDs ohne Bild. Im Bericht nennen, nicht still uebergehen."
  exit 1
fi
echo "Alle ${#IDS[@]} IDs geholt."
