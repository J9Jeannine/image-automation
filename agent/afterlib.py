#!/usr/bin/env python3
"""AfterLib-Links in Meta-Ad-Library-IDs uebersetzen.

Warum es das gibt
-----------------
Jeannine traegt die Konkurrenz-Ads in J9 Spalte C ein. Lange waren das immer
Facebook-Links der Form

    https://www.facebook.com/ads/library/?id=1690716285825361

Seit Dezember 2026 stehen dort teilweise AfterLib-Links:

    https://app.afterlib.com/ads/019d1566-589f-7a85-b1c0-7165daf4270b

Beides ist richtig und beides muss gehen -- Vorgabe von Jeannine am 2026-12-08:
"das sind halt jetzt einfach die Links von Afterlib teilweise, aber auch Ad-IDs
... bei sensoria sind es Facebook-Links wie bei Rectafix, was du auf jeden Fall
kannst, und die AfterLib-Links sollten auch gehen".

Der Parser in gsheets.j9_new() suchte nur nach "?id=<ziffern>". AfterLib-Links
haben dieses Muster nicht, also fand er dort NULL Ad-IDs -- und weil offen()
Zeilen ohne Ad-IDs ueberspringt, sind vier neue Produkte (J9 225-228) still aus
der Arbeitsliste gefallen. Kein Fehler, keine Meldung, sie waren einfach weg.
Genau das ist am 2026-12-08 aufgefallen.

Wie es geloest ist
------------------
Die AfterLib-API kennt zu jeder Ad ihre `adLibraryId` -- das ist dieselbe
Facebook-Ad-ID, die die bestehende Routine schon verarbeitet. Damit muss an der
Bildbeschaffung nichts geaendert werden: der AfterLib-Link wird VOR der Routine
in eine Facebook-ID uebersetzt, danach laeuft alles wie bisher mit
`agent/fetch_ad.js`.

Das Vorschaubild der AfterLib-API ist absichtlich NICHT die Quelle: es misst
600 x 600 px und verletzt damit CLAUDE.md 2a. Gebraucht wird nur die ID.

Die Zuordnung steht in config/afterlib_map.json, damit ein unbeaufsichtigter
Lauf sie ohne AfterLib-Verbindung lesen kann. Eine UUID, die dort fehlt, wird
NICHT verschwiegen: sie kommt als `afterlib_unresolved` in die Arbeitsliste,
damit der Lauf sie meldet, statt die Zeile stumm zu ueberspringen.

Seit dem 2026-12-10 bleibt es nicht beim Melden: steht AFTERLIB_API_KEY in der
Umgebung, loest `ad_ids()` offene UUIDs selbst ueber die REST-API auf und
schreibt sie in die Map. Die Map ist damit nur noch ein Cache. Grund: am
2026-12-10 war der MCP-Konnektor in der Session nicht geladen, 48 Links aus J9
231-233 blieben offen, und die Ersatzsuche in der Werbebibliothek lieferte 9 von
20 Ads plus vier Bilder eines fremden Produkts. Jeannine dazu: "wir wollen keine
anderen komischen Bilder haben sondern sollen die original bilder sein".
Vollstaendig: docs/afterlib-api-SOP.md.

Aufruf
------
    python3 agent/afterlib.py ids "<text mit links>"   # IDs + offene UUIDs
    python3 agent/afterlib.py map                      # zeigt die Zuordnung
    python3 agent/afterlib.py add <uuid> <ad_library_id> [notiz]
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(REPO, "config", "afterlib_map.json")

# https://app.afterlib.com/ads/<uuid>  -- auch ohne Schema, mit www, mit Query.
AFTERLIB = re.compile(
    r"(?:https?://)?(?:www\.)?app\.afterlib\.com/ads/"
    r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",
    re.I)

# Facebook-Ad-Library: ?id=<ziffern> oder &id=<ziffern>
FACEBOOK = re.compile(r"[?&]id=(\d+)")


def lade_map():
    """Die gespeicherte Zuordnung UUID -> Ad-Library-ID."""
    if not os.path.exists(MAP):
        return {}
    with open(MAP, encoding="utf-8") as f:
        d = json.load(f)
    return {k.lower(): v for k, v in d.get("ads", {}).items()}


def ad_ids(text):
    """Alle Ad-Library-IDs aus einem Zellinhalt, plus was offen blieb.

    Gibt (ids, unresolved) zurueck:
      ids         -- Facebook-IDs in der Reihenfolge des Texts, ohne Dubletten.
                     AfterLib-Links stehen an der Stelle, an der ihr Link stand.
      unresolved  -- AfterLib-UUIDs, zu denen die Map keine ID kennt.

    Die Reihenfolge ist wichtig: die Bilder werden nach ihr durchnummeriert
    (docs/workflow.md Schritt 5).
    """
    text = text or ""
    m = lade_map()
    ids, unresolved = [], []
    # Beide Mustertypen in EINEM Durchgang, damit die Reihenfolge der Zelle
    # erhalten bleibt -- sonst wandern alle AfterLib-Ads ans Ende.
    muster = re.compile("%s|%s" % (AFTERLIB.pattern, FACEBOOK.pattern), re.I)
    for tr in muster.finditer(text):
        uuid, fb = tr.group(1), tr.group(2)
        if fb:
            if fb not in ids:
                ids.append(fb)
            continue
        key = (uuid or "").lower()
        ziel = m.get(key)
        if ziel:
            ziel = str(ziel)
            if ziel not in ids:
                ids.append(ziel)
        elif key not in unresolved:
            unresolved.append(key)

    if unresolved:
        # Seit 2026-12-10: was die Map nicht kennt, holt die REST-API selbst --
        # sofern AFTERLIB_API_KEY in der Umgebung steht. Vorher fiel die ganze
        # Zeile aus der Arbeitsliste, weil niemand die UUID aufloesen konnte und
        # der MCP-Konnektor in einem unbeaufsichtigten Lauf nicht verfuegbar ist.
        # Siehe docs/afterlib-api-SOP.md.
        nachgezogen = api_nachziehen(unresolved)
        if nachgezogen:
            # Reihenfolge der Zelle wiederherstellen: die nachgezogenen IDs
            # gehoeren an die Stelle ihres Links, nicht ans Ende. Dafuer wird der
            # Text ein zweites Mal gelesen, jetzt mit vollstaendiger Map.
            ids, unresolved = [], []
            for tr in muster.finditer(text):
                uuid, fb = tr.group(1), tr.group(2)
                treffer = fb or nachgezogen.get((uuid or "").lower()) \
                    or m.get((uuid or "").lower())
                if treffer:
                    treffer = str(treffer)
                    if treffer not in ids:
                        ids.append(treffer)
                elif uuid and uuid.lower() not in unresolved:
                    unresolved.append(uuid.lower())
    return ids, unresolved


def api_nachziehen(uuids):
    """Offene UUIDs ueber die AfterLib-REST-API aufloesen.

    Gibt {uuid: ad_library_id} der neu aufgeloesten zurueck, oder {} wenn das
    nicht geht. Wirft NIE -- `ad_ids()` ist der Parser und darf an einer fehlenden
    Verbindung nicht scheitern. Der Befund entsteht ohnehin dadurch, dass die UUID
    in `unresolved` stehen bleibt und so in den Abschlussbericht kommt.
    """
    if not uuids:
        return {}
    if not (os.environ.get("AFTERLIB_API_KEY") or "").strip():
        return {}
    try:
        import afterlib_api
        erg = afterlib_api.aufloesen(uuids)
    except Exception:
        return {}
    return erg.get("aufgeloest") or {}


def add(uuid, ad_library_id, notiz=""):
    """Eine Zuordnung speichern. Ueberschreibt eine vorhandene nicht stillschweigend."""
    uuid = uuid.lower().strip()
    ad_library_id = str(ad_library_id).strip()
    if not re.fullmatch(r"[0-9a-f-]{36}", uuid):
        raise SystemExit("Keine AfterLib-UUID: %r" % uuid)
    if not ad_library_id.isdigit():
        raise SystemExit("Keine Meta-Ad-Library-ID (nur Ziffern): %r" % ad_library_id)
    if os.path.exists(MAP):
        with open(MAP, encoding="utf-8") as f:
            d = json.load(f)
    else:
        d = {"_comment": "AfterLib-UUID -> Meta-Ad-Library-ID. Siehe agent/afterlib.py.",
             "ads": {}}
    alt = d["ads"].get(uuid)
    if alt and str(alt.get("ad_library_id") if isinstance(alt, dict) else alt) != ad_library_id:
        raise SystemExit(
            "UUID %s steht schon auf %s, nicht auf %s. Nicht ueberschrieben -- "
            "erst klaeren, welche stimmt." % (uuid, alt, ad_library_id))
    d["ads"][uuid] = ad_library_id
    if notiz:
        d.setdefault("notizen", {})[uuid] = notiz
    with open(MAP, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    return {"uuid": uuid, "ad_library_id": ad_library_id, "gespeichert": True}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    cmd = sys.argv[1]
    if cmd == "ids":
        i, u = ad_ids(sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read())
        print(json.dumps({"ad_ids": i, "afterlib_unresolved": u},
                         ensure_ascii=False, indent=2))
    elif cmd == "map":
        print(json.dumps(lade_map(), ensure_ascii=False, indent=2, sort_keys=True))
    elif cmd == "add":
        print(json.dumps(add(*sys.argv[2:5]), ensure_ascii=False, indent=2))
    else:
        print(__doc__); sys.exit(2)
