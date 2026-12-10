#!/usr/bin/env python3
"""AfterLib REST-API -- Ads aufloesen und ORIGINALBILDER holen.

Warum es das gibt
-----------------
Bis zum 2026-12-10 kannte die Routine AfterLib nur ueber den MCP-Konnektor. Der
ist an die Session gebunden: steht er auf `enabledInChat: false`, sieht ein
unbeaufsichtigter Lauf keine einzige UUID und die ganze Zeile faellt aus. Genau
das ist an diesem Tag passiert -- J9 231, 232 und 233 (Virelia, Rovelle,
ProteVelle) hatten zusammen 48 AfterLib-Links und keine einzige aufloesbare
Ad-ID.

Die Notloesung war, den Werbetreibenden in der oeffentlichen Werbebibliothek zu
suchen und die Treffer ueber ihre Ziel-URL zu belegen. Das funktioniert, liefert
aber NIE garantiert genau die Ads, die Jeannine verlinkt hat: bei frimod/Rovelle
kamen so 9 von 20 heraus, und zwischen den Treffern lagen vier Ads eines voellig
anderen Produkts (Purixin). Jeannine dazu: "wir wollen keine anderen komischen
Bilder haben sondern sollen die original bilder sein".

Mit der REST-API faellt das alles weg. Eine AfterLib-UUID ist ein direkter
Schluessel auf genau eine Ad, und `media-download` liefert die Originaldatei --
nicht die 600 x 600-Vorschau, die CLAUDE.md 2a verletzt.

Was die API liefert
-------------------
    GET  /v1/account                      Schluessel pruefen, Credits lesen
    GET  /v1/ads/<uuid>                   eine Ad: adLibraryId, media[], Text
    GET  /v1/ads/lookup?link=<link>       dieselbe Ad ueber Ad-Library-Link/ID
    POST /v1/ads/<uuid>/media-download    {"assetId": N} -> downloadUrl (Original)

Alle Aufrufe tragen `Authorization: Bearer <AFTERLIB_API_KEY>`.

Der Schluessel steht NICHT im Repo. Er kommt aus der Umgebungsvariablen
AFTERLIB_API_KEY, die in der Cloud-Umgebung "J9 Images" als Secret hinterlegt
ist. Fehlt sie, bricht dieses Modul mit einer eindeutigen Meldung ab, statt
stillschweigend auf die Notloesung zurueckzufallen -- ein stiller Rueckfall war
der Grund, warum der Ausfall tagelang nicht auffiel.

Grenzen, die die Doku nennt und die hier eingehalten werden
-----------------------------------------------------------
* 120 Anfragen pro Schluessel und 60 Sekunden (600 pro Konto). Der Client
  drosselt selbst auf hoechstens MAX_PRO_FENSTER und wartet bei HTTP 429 die
  Sekunden aus `Retry-After` bzw. `RateLimit-Reset` ab.
* `downloadUrl` ist ein Einmal-Link und laeuft nach zwei Minuten ab. Er wird
  deshalb sofort geladen und nie gespeichert -- dieselbe Disziplin wie bei den
  fbcdn-Links (CLAUDE.md 3b).
* Vorschau-URLs (`primaryMedia.url`, `media[].previewUrl`) sind ausdruecklich
  NICHT die Quelle. Sie laufen ab und sind nicht in Originalaufloesung.
* Die API ist laut Doku "in preview" und kann sich aendern. Deshalb prueft
  `pruefe()` vor jedem Lauf die Verbindung und meldet die API-Version.

Aufruf
------
    python3 agent/afterlib_api.py pruefen
    python3 agent/afterlib_api.py ad <uuid>
    python3 agent/afterlib_api.py aufloesen <uuid> [<uuid> ...]
    python3 agent/afterlib_api.py bilder <uuid> <zielordner>
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import afterlib

BASIS = "https://api.afterlib.com/v1"
UMGEBUNGSVARIABLE = "AFTERLIB_API_KEY"

# Doku: 120 Anfragen pro Schluessel in 60 Sekunden. Wir bleiben bewusst
# darunter -- die Routine hat es nie eilig, und ein 429 kostet mehr Zeit als
# das Warten.
MAX_PRO_FENSTER = 90
FENSTER = 60.0

_zeitpunkte = []


class AfterLibFehler(RuntimeError):
    """Ein Fehler, der im Abschlussbericht stehen muss."""


def schluessel():
    """Der API-Schluessel aus der Umgebung. Fehlt er, ist das ein harter Fehler."""
    k = (os.environ.get(UMGEBUNGSVARIABLE) or "").strip()
    if not k:
        raise AfterLibFehler(
            "%s ist in dieser Session nicht gesetzt. Der Schluessel gehoert als "
            "Secret in die Cloud-Umgebung 'J9 Images', damit JEDER geplante Lauf "
            "ihn hat. Siehe docs/afterlib-api-SOP.md. Solange er fehlt, werden "
            "AfterLib-UUIDs NICHT aufgeloest -- und es wird NICHT ersatzweise in "
            "der Werbebibliothek gesucht, weil das nicht garantiert dieselben "
            "Ads liefert." % UMGEBUNGSVARIABLE)
    return k


def _drossel():
    """Haelt die dokumentierte Rate ein, ohne sich darauf zu verlassen."""
    global _zeitpunkte
    jetzt = time.time()
    _zeitpunkte = [t for t in _zeitpunkte if jetzt - t < FENSTER]
    if len(_zeitpunkte) >= MAX_PRO_FENSTER:
        schlaf = FENSTER - (jetzt - _zeitpunkte[0]) + 0.5
        if schlaf > 0:
            time.sleep(schlaf)
        _zeitpunkte = [t for t in _zeitpunkte if time.time() - t < FENSTER]
    _zeitpunkte.append(time.time())


def ruf(pfad, methode="GET", koerper=None, versuche=3):
    """Ein API-Aufruf. Gibt das geparste JSON zurueck.

    Die Doku nennt als Fehlercodes 400, 401, 402 (Credits leer), 403, 404 und
    429. Nur 429 und Netzfehler werden wiederholt -- bei 401 oder 402 ist
    Wiederholen sinnlos und verschleiert nur die Ursache.
    """
    url = BASIS + pfad
    daten = None
    kopf = {
        "Authorization": "Bearer " + schluessel(),
        "Accept": "application/json",
    }
    if koerper is not None:
        daten = json.dumps(koerper).encode("utf-8")
        kopf["Content-Type"] = "application/json"

    letzter = None
    for versuch in range(1, versuche + 1):
        _drossel()
        req = urllib.request.Request(url, data=daten, headers=kopf, method=methode)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                roh = r.read()
                return json.loads(roh) if roh else {}
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")[:600]
            if e.code == 429:
                warte = e.headers.get("Retry-After") or e.headers.get("RateLimit-Reset") or "5"
                try:
                    warte = float(warte)
                except ValueError:
                    warte = 5.0
                time.sleep(min(warte, 120) + 0.5)
                letzter = "429 nach Versuch %d" % versuch
                continue
            hinweis = {
                401: "Schluessel fehlt oder ist falsch.",
                402: "Credits aufgebraucht (code PAYMENT_REQUIRED).",
                403: "Schluessel hat fuer diesen Aufruf keine Berechtigung.",
                404: "Diese Ad kennt AfterLib nicht.",
            }.get(e.code, "")
            raise AfterLibFehler(
                "HTTP %s bei %s %s. %s Antwort: %s"
                % (e.code, methode, pfad, hinweis, text))
        except urllib.error.URLError as e:
            letzter = str(e.reason)
            time.sleep(2 * versuch)
    raise AfterLibFehler("Keine Antwort von %s nach %d Versuchen (%s)"
                         % (pfad, versuche, letzter))


def pruefe():
    """Verbindung und Schluessel pruefen. Gehoert an den Anfang jedes Laufs."""
    konto = ruf("/account")
    credits = (konto.get("credits") or {})
    return {
        "erreichbar": True,
        "api_version": konto.get("apiVersion"),
        "credits_left": credits.get("left"),
        "konto": konto.get("name") or konto.get("email") or None,
    }


def ad(uuid):
    """Eine Ad per AfterLib-UUID. Die Antwort ist das Ad-Objekt selbst."""
    return ruf("/ads/" + urllib.parse.quote(uuid))


def ad_per_link(link):
    """Eine Ad ueber einen Meta-Ad-Library-Link oder dessen ID."""
    return ruf("/ads/lookup?link=" + urllib.parse.quote(link, safe=""))


def aufloesen(uuids, in_map_schreiben=True):
    """UUIDs -> Meta-Ad-Library-IDs, und die Zuordnung dauerhaft merken.

    Die Map ist danach auch ohne API lesbar. Sie ist aber nur noch ein Cache,
    nicht mehr die einzige Quelle: fehlt ein Eintrag, holt der naechste Lauf ihn
    selbst, statt die Zeile liegen zu lassen.
    """
    ergebnis = {"aufgeloest": {}, "ohne_ad_library_id": [], "fehler": {}}
    for u in uuids:
        u = (u or "").strip().lower()
        if not u:
            continue
        try:
            a = ad(u)
        except AfterLibFehler as e:
            ergebnis["fehler"][u] = str(e)
            continue
        alid = a.get("adLibraryId")
        if not alid:
            # Kommt vor: die Doku fuehrt das Feld ausdruecklich als nullable.
            ergebnis["ohne_ad_library_id"].append(u)
            continue
        ergebnis["aufgeloest"][u] = str(alid)
        if in_map_schreiben:
            try:
                afterlib.add(u, str(alid), "aufgeloest ueber die AfterLib-REST-API")
            except SystemExit as e:
                # add() bricht ab, wenn die UUID schon auf eine ANDERE ID steht.
                # Das ist ein Befund, kein Grund, den Lauf zu stoppen.
                ergebnis["fehler"][u] = str(e)
    return ergebnis


def _lade(url, ziel):
    req = urllib.request.Request(url, headers={"User-Agent": "image-automation/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        daten = r.read()
    with open(ziel, "wb") as f:
        f.write(daten)
    return len(daten)


def bilder(uuid, zielordner):
    """Alle ORIGINAL-Medien einer Ad herunterladen.

    Pro Medium wird ein Einmal-Link erzeugt und SOFORT geladen -- er laeuft nach
    zwei Minuten ab. Die Vorschau-URLs werden bewusst nicht benutzt: sie sind
    kleiner als 600 px und verletzen CLAUDE.md 2a.
    """
    os.makedirs(zielordner, exist_ok=True)
    a = ad(uuid)
    medien = a.get("media") or []
    out = {
        "uuid": uuid,
        "ad_library_id": a.get("adLibraryId"),
        "app_url": a.get("appUrl"),
        "page": (a.get("page") or {}).get("name"),
        "dateien": [],
        "fehler": [],
    }
    for i, m in enumerate(medien, start=1):
        asset = m.get("assetId")
        if asset is None:
            out["fehler"].append("Medium %d hat keine assetId" % i)
            continue
        try:
            d = ruf("/ads/%s/media-download" % urllib.parse.quote(uuid),
                    methode="POST", koerper={"assetId": asset})
            url = d.get("downloadUrl")
            if not url:
                out["fehler"].append("Medium %d: keine downloadUrl in der Antwort" % i)
                continue
            endung = ".mp4" if (m.get("kind") or "").lower() == "video" else ".jpg"
            ziel = os.path.join(zielordner, "%s_%d%s" % (uuid, i, endung))
            groesse = _lade(url, ziel)
            out["dateien"].append({"datei": ziel, "bytes": groesse,
                                   "asset_id": asset, "kind": m.get("kind")})
        except AfterLibFehler as e:
            out["fehler"].append("Medium %d: %s" % (i, e))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    cmd = sys.argv[1]
    try:
        if cmd == "pruefen":
            print(json.dumps(pruefe(), ensure_ascii=False, indent=2))
        elif cmd == "ad":
            print(json.dumps(ad(sys.argv[2]), ensure_ascii=False, indent=2)[:4000])
        elif cmd == "aufloesen":
            print(json.dumps(aufloesen(sys.argv[2:]), ensure_ascii=False, indent=2))
        elif cmd == "bilder":
            print(json.dumps(bilder(sys.argv[2], sys.argv[3]),
                             ensure_ascii=False, indent=2))
        else:
            print(__doc__)
            sys.exit(2)
    except AfterLibFehler as e:
        print(json.dumps({"fehler": str(e)}, ensure_ascii=False, indent=2))
        sys.exit(1)
