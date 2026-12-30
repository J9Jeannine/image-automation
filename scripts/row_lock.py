#!/usr/bin/env python3
"""Zeilen-Sperre -- der Code zu CLAUDE.md 3 und docs/workflow.md Schritt 2a.

    python3 scripts/row_lock.py acquire <state_ordner_id> <schluessel>
    python3 scripts/row_lock.py release <state_ordner_id> <schluessel>
    python3 scripts/row_lock.py show    <state_ordner_id>

Exit-Codes von `acquire` -- der Aufrufer MUSS sie auswerten:
    0  Sperre gehoert jetzt dir. Weiter mit Schritt 3.
    2  Zeile ist von einer ANDEREN Session gesperrt. Diese Zeile im Lauf
       UEBERSPRINGEN, nichts generieren, im Abschlussbericht vermerken.
    1  Fehler (Drive nicht erreichbar, kaputte Datei). Nicht generieren.

`release` gibt auch Exit 0, wenn gar keine Sperre da war -- Aufraeumen soll nie
ein Lauf-Ende verhindern.

Warum es diese Datei gibt: die Regel stand seit Monaten in docs/workflow.md
Schritt 2a, aber es gab nirgends Code dafuer -- gemessen am 2026-12-07 mit
`grep -rn row_locks` ueber alle .py/.js/.sh: nur Prosa. Eine Regel, die jeder
Lauf von Hand befolgen soll, befolgt irgendwann keiner. Belegter Schaden
(config -> concurrency_lock.why): am 2026-08-28 liefen zwei Sessions auf
derselben Zeile (Dermaflex FI), die Ordner "Dermaflex" und "dernaflex2" wurden
gleichzeitig angelegt, 12 Bilder doppelt gerendert und wieder verworfen.

Schluesselform (docs/workflow.md 2a, config -> sheet.winning_products_tab):
    <market_code>!<zeile>          z. B. FI!164, FRCA!56
    WP-<market_code>!<zeile>       fuer Zeilen aus dem Tab "Winning Products"
Die Zeilennummern beider Quellen ueberschneiden sich -- ohne das Praefix WP-
sperrt eine Winning-Products-Zeile die gleichnamige Markt-Zeile mit.

Die Datei liegt in Drive, nicht lokal: <markt>/State/row_locks.json. Nur so
sehen zwei verschiedene Container einander ueberhaupt.
"""
import datetime
import json
import re
import os
import socket
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))
import gdrive  # noqa: E402

DATEI = "row_locks.json"
TTL_MINUTEN = 30

# Die Datei in Drive fuehrt neben den Sperren Metazeilen mit Unterstrich-Praefix
# ("_comment", "_last_release"). Die sind Prosa, keine Sperren: sie werden beim
# Schreiben unangetastet mitgenommen und nie als Zeile gelesen.
def ist_meta(k):
    return str(k).startswith("_")


def jetzt():
    return datetime.datetime.now(datetime.timezone.utc)


KENNUNG_DATEI = os.path.join(tempfile.gettempdir(), ".row_lock_session_id")


def wer():
    """Session-Kennung -- muss zwischen zwei Containern VERSCHIEDEN sein.

    Nicht der Hostname: der ist in dieser Umgebung in jedem Container "vm"
    (gemessen am 2026-12-07). Mit dem Hostname als Kennung haetten zwei
    gleichzeitige Sessions dieselbe und wuerden sich gegenseitig durchlassen --
    genau der Fall, den die Sperre verhindern soll.

    Stattdessen eine Zufallskennung, die beim ersten Aufruf in /tmp abgelegt
    wird: innerhalb eines Containers ueber alle Aufrufe eines Laufs stabil
    (sonst koennte derselbe Lauf sich selbst blockieren), zwischen Containern
    verschieden, weil jeder sein eigenes /tmp hat.
    """
    fuer_hand = os.environ.get("CLAUDE_SESSION_ID") or os.environ.get("CCR_SESSION_ID")
    if fuer_hand:
        return fuer_hand
    try:
        with open(KENNUNG_DATEI, encoding="utf-8") as f:
            vorhanden = f.read().strip()
        if vorhanden:
            return vorhanden
    except OSError:
        pass
    neu = "%s-%s" % (socket.gethostname(), os.urandom(5).hex())
    try:
        with open(KENNUNG_DATEI, "w", encoding="utf-8") as f:
            f.write(neu + "\n")
    except OSError:
        pass
    return neu


def lesen(state_id):
    """(locks, datei_id) -- datei_id ist None, wenn es die Datei noch nicht gibt."""
    ex = gdrive.find_child(state_id, DATEI, folder=False)
    if not ex:
        return {}, None
    pfad = os.path.join(tempfile.gettempdir(), "row_locks_%s.json" % state_id[:12])
    gdrive.get(ex["id"], pfad)
    with open(pfad, encoding="utf-8") as f:
        roh = f.read().strip()
    if not roh:
        return {}, ex["id"]
    try:
        d = json.loads(roh)
    except ValueError as e:
        raise SystemExit("row_locks.json in Drive ist kein gueltiges JSON (%s). "
                         "Nicht ueberschreiben, nicht generieren -- von Hand ansehen: "
                         "Datei-ID %s" % (e, ex["id"]))
    if not isinstance(d, dict):
        raise SystemExit("row_locks.json enthaelt %s statt eines Objekts. Nicht "
                         "ueberschreiben, nicht generieren. Datei-ID %s"
                         % (type(d).__name__, ex["id"]))
    return _alte_form_mitlesen(d), ex["id"]


def _alte_form_mitlesen(d):
    """Sperren aus der alten, von Hand geschriebenen Form mit aufnehmen.

    Bis dieses Skript existierte, stand die Sperrregel nur als Prosa in
    docs/workflow.md (CLAUDE.md 3). Sessions haben sie deshalb von Hand gesetzt
    und dabei eine andere Form benutzt -- in State/row_locks.json des Marktes ZA
    liegt sie bis heute:

        {"locks": [{"key": "ZA-37", "row": 37, "tab": "ZA",
                    "status": "released", ...}], "open_locks": [], ...}

    `acquire` liest Sperren als Schluessel der obersten Ebene ("ZA!37"). Eine
    Sperre in der alten Form ist dort unsichtbar -- zwei Sessions koennen
    dieselbe Zeile nehmen, und genau dieser Schaden ist am 2026-08-28 schon
    einmal eingetreten (Dermaflex FI, 12 doppelt gerenderte Bilder).

    Deshalb werden offene Alt-Sperren beim Lesen in die heutige Form uebersetzt.
    Geschrieben wird weiter nur die heutige Form; die alten Listen bleiben
    unangetastet in der Datei stehen.
    """
    for feld in ("locks", "open_locks"):
        for e in (d.get(feld) or []):
            if not isinstance(e, dict):
                continue
            if e.get("status") == "released" or e.get("released_at"):
                continue                      # schon freigegeben, sperrt nichts
            key = e.get("key") or ""
            if "!" not in key:
                tab, row = e.get("tab"), e.get("row")
                if tab and row:
                    key = "%s!%s" % (tab, row)
                else:                          # "ZA-37" -> "ZA!37"
                    key = re.sub(r"^([A-Za-z-]+)-(\d+)$", r"\1!\2", key)
            if not key or "!" not in key or key in d:
                continue
            d[key] = {"locked_at": e.get("locked_at"),
                      "session": e.get("session"),
                      "_aus_alter_form": feld}
    return d


def schreiben(state_id, datei_id, locks):
    pfad = os.path.join(tempfile.gettempdir(), "row_locks_out_%s.json" % state_id[:12])
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(locks, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    if datei_id:
        gdrive.put(datei_id, pfad, content_type="application/json")
        return datei_id
    # Gibt es die Datei noch nicht: doc() legt sie an und liest sie zurueck.
    return gdrive.doc(state_id, DATEI, pfad)["id"]


def alter_minuten(eintrag):
    roh = (eintrag or {}).get("locked_at")
    if not roh:
        return None
    try:
        t = datetime.datetime.fromisoformat(str(roh).replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=datetime.timezone.utc)
    return (jetzt() - t).total_seconds() / 60.0


def acquire(state_id, key, ttl=TTL_MINUTEN):
    ttl = float(ttl)
    if ist_meta(key):
        raise SystemExit("Schluessel %r beginnt mit Unterstrich -- das ist in "
                         "row_locks.json fuer Metazeilen reserviert. Form: "
                         "<market_code>!<zeile>, z. B. FI!164." % key)
    if "!" not in key:
        raise SystemExit("Schluessel %r hat kein '!'. Form: <market_code>!<zeile>, "
                         "z. B. FI!164 oder WP-FI!87 (docs/workflow.md 2a)." % key)
    ich = wer()
    locks, datei_id = lesen(state_id)
    alt = locks.get(key)
    if alt is not None and not isinstance(alt, dict):
        raise SystemExit("Eintrag %r in row_locks.json ist %s statt eines Objekts "
                         "(%r). Nicht ueberschreiben, nicht generieren -- von Hand "
                         "ansehen." % (key, type(alt).__name__, alt))
    if alt:
        alter = alter_minuten(alt)
        eigen = alt.get("session") == ich
        if alter is None:
            # Kaputter Zeitstempel: nicht einfach uebernehmen, sonst hebelt ein
            # Schreibfehler die ganze Sperre aus.
            print(json.dumps({"ok": False, "grund": "locked_at unlesbar",
                              "eintrag": alt, "schluessel": key}, ensure_ascii=False))
            return 2
        if alter < ttl and not eigen:
            print(json.dumps({
                "ok": False, "grund": "von anderer Session gesperrt",
                "schluessel": key, "halter": alt.get("session"),
                "seit": alt.get("locked_at"), "alter_minuten": round(alter, 1),
                "ttl_minuten": ttl,
                "bericht": "Zeile %s uebersprungen -- durch andere Session gesperrt "
                           "seit %s" % (key, alt.get("locked_at")),
            }, ensure_ascii=False))
            return 2
        uebernommen = "abgelaufen" if alter >= ttl else "eigene"
    else:
        uebernommen = None

    locks[key] = {"locked_at": jetzt().isoformat(timespec="seconds").replace("+00:00", "Z"),
                  "session": ich}
    datei_id = schreiben(state_id, datei_id, locks)

    # Zurueckgelesen: wer gleichzeitig geschrieben hat, merkt es hier. Ohne diese
    # Probe gewinnt der letzte Schreiber still und beide rendern.
    nach, _ = lesen(state_id)
    hat = (nach.get(key) or {}).get("session")
    if hat != ich:
        print(json.dumps({"ok": False, "grund": "Wettlauf verloren",
                          "schluessel": key, "halter": hat,
                          "bericht": "Zeile %s uebersprungen -- andere Session war "
                                     "gleichzeitig dran" % key}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "schluessel": key, "session": ich,
                      "locked_at": locks[key]["locked_at"],
                      "vorheriger_eintrag": uebernommen,
                      "datei_id": datei_id}, ensure_ascii=False))
    return 0


def release(state_id, key):
    if ist_meta(key):
        raise SystemExit("Schluessel %r beginnt mit Unterstrich -- Metazeilen werden "
                         "nicht entfernt." % key)
    locks, datei_id = lesen(state_id)
    if datei_id is None or key not in locks:
        print(json.dumps({"ok": True, "schluessel": key, "entfernt": False,
                          "hinweis": "kein Eintrag vorhanden"}, ensure_ascii=False))
        return 0

    # Nur die EIGENE Sperre freigeben. Gaebe jede Session jede Sperre frei, waere
    # die Sperre wertlos: Session A beendet ihre Zeile, raeumt dabei die Sperre von
    # Session B weg, und B rendert ab dann ohne Schutz. Eine abgelaufene Sperre
    # (aelter als die TTL, also vermutlich abgestuerzte Session) darf jeder
    # aufraeumen -- genau dafuer ist die TTL da.
    eintrag = locks[key]
    if isinstance(eintrag, dict):
        ich = wer()
        alter = alter_minuten(eintrag)
        fremd = eintrag.get("session") != ich
        if fremd and alter is not None and alter < TTL_MINUTEN:
            print(json.dumps({
                "ok": False, "schluessel": key, "entfernt": False,
                "grund": "Sperre gehoert einer anderen Session",
                "halter": eintrag.get("session"), "seit": eintrag.get("locked_at"),
                "alter_minuten": round(alter, 1),
                "hinweis": "Nicht entfernt. Eine fremde, frische Sperre wird nie "
                           "freigegeben -- sonst rendert die andere Session "
                           "ungeschuetzt weiter. Nach %d Minuten verfaellt sie "
                           "von allein." % TTL_MINUTEN}, ensure_ascii=False))
            return 2
    weg = locks.pop(key)
    schreiben(state_id, datei_id, locks)
    print(json.dumps({"ok": True, "schluessel": key, "entfernt": True,
                      "war": weg, "offen": sorted(locks)}, ensure_ascii=False))
    return 0


def show(state_id, ttl=TTL_MINUTEN):
    ttl = float(ttl)
    locks, datei_id = lesen(state_id)
    out, fremd = [], {}
    meta = {k: locks[k] for k in sorted(locks) if ist_meta(k)}
    for k in sorted(k for k in locks if not ist_meta(k)):
        e = locks[k]
        if not isinstance(e, dict):
            # `show` ist stuerzte hier ab, sobald ein Eintrag eine Liste war
            # (AttributeError: 'list' object has no attribute 'get'). Eine
            # aeltere Fassung hat `locks` als Liste abgelegt. Ein Absturz beim
            # blossen Nachsehen ist der falsche Umgang damit: die Sperrdatei
            # wird nicht ueberschrieben, der fremde Eintrag wird nur gemeldet.
            fremd[k] = type(e).__name__
            continue
        a = alter_minuten(e)
        out.append({"schluessel": k, "session": e.get("session"),
                    "locked_at": e.get("locked_at"),
                    "alter_minuten": None if a is None else round(a, 1),
                    "aktiv": bool(a is not None and a < ttl)})
    erg = {"datei_id": datei_id, "anzahl": len(out),
           "ttl_minuten": ttl, "sperren": out, "meta": meta}
    if fremd:
        erg["nicht_lesbare_eintraege"] = fremd
        erg["bericht"] = ("%d Eintrag/Eintraege in row_locks.json haben nicht die "
                          "Form eines Sperreintrags (%s). Sie wurden beim Anzeigen "
                          "uebersprungen und NICHT veraendert."
                          % (len(fremd), ", ".join("%s=%s" % x for x in sorted(fremd.items()))))
    print(json.dumps(erg, ensure_ascii=False, indent=2))
    return 0


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd = sys.argv[1]
    if cmd not in ("acquire", "release", "show"):
        raise SystemExit("Unbekannter Befehl %r. Erlaubt: acquire, release, show" % cmd)
    if cmd == "show":
        return show(*sys.argv[2:])
    if len(sys.argv) < 4:
        raise SystemExit("%s braucht <state_ordner_id> und <schluessel>." % cmd)
    return {"acquire": acquire, "release": release}[cmd](*sys.argv[2:])


if __name__ == "__main__":
    sys.exit(main())
