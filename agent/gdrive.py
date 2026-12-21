#!/usr/bin/env python3
"""Drive-Helfer fuer den Konkurrenz-Bild-Import.

Wichtig: Der Service-Account kann Ordner anlegen, Dateien umbenennen und auflisten,
aber KEINE Dateien hochladen -- er hat kein Drive-Kontingent und antwortet mit
403 "Service Accounts do not have storage quota". Der Upload laeuft deshalb ueber
den Apps-Script-Endpunkt aus config/automation.config.json (CLAUDE.md 4b).

CLI:
  python3 agent/gdrive.py folder <parent_id> <name>        -> {"id": ...} (idempotent)
  python3 agent/gdrive.py upload <folder_id> <name> <url>   -> {"id": ..., "link": ...}
  python3 agent/gdrive.py rename <file_id> <neuer_name>     -> {"id": ..., "name": ...}
  python3 agent/gdrive.py list <folder_id>                  -> [{"id","name","size"}, ...]
"""
import json, os, sys, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gauth

SCOPES = ["https://www.googleapis.com/auth/drive"]
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_tok = None


def tok():
    global _tok
    if _tok is None:
        _tok, _ = gauth.get_token(SCOPES)
    return _tok


def api(url, method="GET", body=None):
    return gauth.api(tok(), url, method, body)


def endpoint():
    with open(os.path.join(REPO, "config", "automation.config.json")) as f:
        return json.load(f)["upload_method"]["endpoint"]


def seiten(q, felder):
    """Alle Treffer einer Drive-Abfrage, ueber ALLE Seiten.

    Drive liefert ohne pageSize nur die erste Seite (100 Eintraege) und sagt das
    nicht -- es fehlt einfach der Rest. Gemessen am 2026-12-07: ein State-Ordner
    war fuer die Routine unsichtbar, weil er hinter der ersten Seite lag. Eine
    Zaehlung auf halben Daten ist schlimmer als keine, weil sie wie ein Ergebnis
    aussieht. Deshalb geht jede Auflistung durch diese Funktion.
    """
    out, seite = [], None
    while True:
        u = ("https://www.googleapis.com/drive/v3/files?q=" + urllib.parse.quote(q)
             + "&fields=nextPageToken,files(" + felder + ")"
             + "&pageSize=1000&supportsAllDrives=true&includeItemsFromAllDrives=true")
        if seite:
            u += "&pageToken=" + urllib.parse.quote(seite)
        _, r = api(u)
        if not isinstance(r, dict):
            raise SystemExit("Drive antwortete unerwartet auf die Abfrage %r: %s"
                             % (q, str(r)[:300]))
        out += r.get("files", [])
        seite = r.get("nextPageToken")
        if not seite:
            return out


def find_child(parent, name, folder=True):
    """Das Kind mit diesem Namen -- bei mehreren das ZULETZT geaenderte.

    Warum die Auswahlregel noetig ist: Drive laesst mehrere Dateien gleichen
    Namens im selben Ordner zu, und in Translated-Ads/FI/State liegen aus der
    Zeit vor dem Paginierungs-Fix (seiten()) ueber 100 Dateien 'row_locks.json'
    und elf 'flagged_for_regeneration.json' nebeneinander. Die alte Suche las
    nur die erste Antwortseite, fand in einem Ordner mit >100 Dateien nichts
    und legte deshalb bei JEDEM Lauf eine weitere an -- weshalb die Zeilensperre
    aus CLAUDE.md 3 in der Praxis nie gegriffen hat: jede Session schrieb ihre
    eigene Kopie und sah die der anderen nie.

    Ohne feste Auswahlregel haengt es von der Antwortreihenfolge ab, welche
    Kopie zwei gleichzeitige Sessions erwischen -- sie koennten verschiedene
    nehmen und sich wieder nicht sehen. Deshalb: immer die zuletzt geaenderte.
    Das ist die, in der die letzte Session geschrieben hat.
    """
    esc = name.replace("'", "\\'")
    q = f"'{parent}' in parents and name = '{esc}' and trashed = false"
    if folder:
        q += " and mimeType = 'application/vnd.google-apps.folder'"
    f = seiten(q, "id,name,modifiedTime")
    if not f:
        return None
    return max(f, key=lambda x: x.get("modifiedTime") or "")


def folder(parent, name):
    """Legt den Ordner an, falls er fehlt. Gibt in jedem Fall die ID zurueck."""
    ex = find_child(parent, name)
    if ex:
        return {"id": ex["id"], "created": False}
    _, r = api("https://www.googleapis.com/drive/v3/files"
               "?fields=id&supportsAllDrives=true", "POST",
               {"name": name, "mimeType": "application/vnd.google-apps.folder",
                "parents": [parent]})
    return {"id": r["id"], "created": True}


def upload(folder_id, name, url):
    """Ein Aufruf pro Bild gegen den Apps-Script-Endpunkt.

    Der Endpunkt antwortet auch im Fehlerfall mit HTTP 200 und HTML, das
    "Exception" enthaelt -- deshalb wird die Antwort geprueft und der Aufrufer
    muss die Datei zusaetzlich im Zielordner verifizieren (list).
    """
    body = json.dumps({"folderId": folder_id, "name": name, "url": url}).encode()
    req = urllib.request.Request(endpoint(), data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        raw = r.read().decode("utf-8", "replace")
    try:
        antwort = json.loads(raw)
    except ValueError:
        # Kein JSON heisst: der Endpunkt ist gar nicht bis zum Anlegen gekommen. Er
        # antwortet auch im Fehlerfall mit HTTP 200 und HTML, das "Exception" enthaelt.
        raise SystemExit("Upload fehlgeschlagen (keine JSON-Antwort): " + raw[:300])

    # ZWEI UNABHAENGIGE DINGE IN EINER ANTWORT, nicht verwechseln:
    #   "id"    -> die Datei ist angelegt. Das ist der Upload.
    #   "sheet" -> fillFunnelSheet() hinterher. Scheitert das, ist die DATEI TROTZDEM da.
    # Vorher wurde bei jedem "Exception" irgendwo im Text abgebrochen. Gemessen am
    # 2026-12-07 beim Nachladen von 4_/5_Rectafix_comp.jpg: der Sheet-Teil warf
    # "Service Spreadsheets failed while accessing document", beide Dateien lagen
    # danach im Ordner -- gemeldet wurde "Upload fehlgeschlagen". Genau so verliert
    # ein Lauf Bilder, die er in Wahrheit hat, und laedt sie beim naechsten Mal erneut.
    if not antwort.get("id"):
        raise SystemExit("Upload fehlgeschlagen (keine Datei-ID): " + raw[:300])
    sheet = str(antwort.get("sheet") or "")
    if "ERROR" in sheet or "Exception" in sheet:
        # Nicht toedlich, aber es muss im Bericht stehen -- siehe docs/sheet-writeback-SOP.md.
        antwort["sheet_fehler"] = sheet[:300]
    bild_oder_kaputt(antwort["id"], name)
    return antwort


# Magic Bytes der Formate, die als Quell-Ad oder Render im Drive landen duerfen.
BILD_MAGIC = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a", b"RIFF", b"BM")
BILD_ENDUNGEN = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp")


def bild_oder_kaputt(file_id, name):
    """Nach dem Upload pruefen, ob in Drive wirklich ein BILD liegt.

    Der Endpunkt holt die URL selbst und legt die Datei auch dann an, wenn er
    statt des Bildes eine Fehler-, Redirect- oder Challenge-Seite bekommen hat.
    Die Antwort enthaelt trotzdem eine "id", und der Lauf haelt das Bild fuer da.

    Belegt am 2026-12-21 im Ordner "warm creme - Lampivia": dort lagen
    "5_warm creme_comp.jpg" und "6_warm creme_comp.jpg" als 12526 Byte ASCII --
    der Inhalt von https://www.google.com/robots.txt (PLATZHALTER_URL). Beide
    sind monatelang unbemerkt mitgelaufen; erst der copy-zuordnungs-pruefer ist
    darueber gestolpert und konnte zwei Ads nicht pruefen.

    Ist es kein Bild, wird die Datei umbenannt (sie bleibt sichtbar, nichts wird
    still geloescht) und der Aufrufer bekommt einen Fehlschlag, der nach
    scripts/import_originale.py in "fehlgeschlagen" landet und damit in den
    Bericht.
    """
    if not name.lower().endswith(BILD_ENDUNGEN):
        return
    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files/%s?alt=media&supportsAllDrives=true"
        % file_id, headers={"Authorization": "Bearer " + tok(), "Range": "bytes=0-15"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            kopf = r.read(16)
    except Exception as e:                      # Pruefung selbst gescheitert
        return                                  # -> nicht faelschlich als kaputt melden
    if any(kopf.startswith(m) for m in BILD_MAGIC):
        return
    try:
        rename(file_id, "KAPUTT-KEIN-BILD-BITTE-LOESCHEN_" + name)
    except Exception:
        pass
    raise SystemExit(
        "Upload hat kein Bild erzeugt: %r beginnt mit %r. Der Endpunkt hat statt "
        "des Bildes eine Text-/Fehlerseite gespeichert. Datei umbenannt, Ad erneut "
        "holen." % (name, kopf[:16]))


def rename(file_id, new_name):
    _, r = api("https://www.googleapis.com/drive/v3/files/%s"
               "?fields=id,name&supportsAllDrives=true" % file_id,
               "PATCH", {"name": new_name})
    return r


def find(parent, name):
    """Unterordner suchen, ohne ihn anzulegen. Gibt None zurueck, wenn er fehlt."""
    ex = find_child(parent, name)
    return {"id": ex["id"]} if ex else None


def children(folder_id):
    """Alle Unterordner eines Ordners, neueste zuerst (Tagesordner heissen YYYY-MM-DD ...)."""
    q = (f"'{folder_id}' in parents and trashed = false "
         "and mimeType = 'application/vnd.google-apps.folder'")
    return sorted(seiten(q, "id,name"), key=lambda x: x["name"], reverse=True)


def get(file_id, dest):
    """Datei herunterladen. Fuer Bilder und fuer locked_strings.md."""
    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files/%s?alt=media&supportsAllDrives=true"
        % file_id, headers={"Authorization": "Bearer " + tok()})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    with open(dest, "wb") as f:
        f.write(data)
    return {"file": dest, "bytes": len(data)}


def put(file_id, src, content_type="application/json"):
    """Inhalt einer BESTEHENDEN Drive-Datei ersetzen (z. B. flagged_for_regeneration.json).

    Geht mit dem Service-Account, weil keine neue Datei entsteht und damit kein
    Kontingent gebraucht wird -- anders als beim Anlegen (siehe upload).
    """
    with open(src, "rb") as f:
        data = f.read()
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/drive/v3/files/%s"
        "?uploadType=media&fields=id,name&supportsAllDrives=true" % file_id,
        data=data, method="PATCH",
        headers={"Authorization": "Bearer " + tok(),
                 "Content-Type": content_type})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


# Fuer doc(): irgendeine oeffentliche, von Google selbst erreichbare Datei. Der Endpunkt
# braucht zum ANLEGEN zwingend eine URL (doPost: UrlFetchApp.fetch(req.url)), und der
# Service-Account darf nicht anlegen ("Service Accounts do not have storage quota",
# gemessen am 2026-12-07 im Ordner "2026-12-07 - Venosia"). Deshalb wird die Datei mit
# diesem harmlosen Platzhalter erzeugt und ihr Inhalt direkt danach per put() ersetzt.
# Es verlaesst dabei KEIN Text von Jeannine die Umgebung: der Platzhalter geht hin,
# nicht der Inhalt.
PLATZHALTER_URL = "https://www.google.com/robots.txt"


def doc(folder_id, name, src):
    """Textdatei in einen Drive-Ordner schreiben -- anlegen oder ueberschreiben.

    Gedacht fuer das Ad-Copy-Dokument, das neben den gerenderten Ads im Lieferordner
    liegt (docs/workflow.md Schritt 7.3). Mehrfach aufrufbar: existiert die Datei
    schon, wird nur ihr Inhalt ersetzt, es entsteht keine zweite.

    Prueft am Ende, ob in Drive wirklich steht, was geschrieben werden sollte. Was
    dieser Aufruf zurueckgibt, ist damit belegt und nicht geraten.
    """
    with open(src, "rb") as f:
        soll = f.read()
    ex = find_child(folder_id, name, folder=False)
    if ex:
        fid, angelegt = ex["id"], False
    else:
        fid, angelegt = upload(folder_id, name, PLATZHALTER_URL)["id"], True
    put(fid, src, content_type="text/plain; charset=utf-8")

    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files/%s?alt=media&supportsAllDrives=true"
        % fid, headers={"Authorization": "Bearer " + tok()})
    with urllib.request.urlopen(req, timeout=120) as r:
        ist = r.read()
    if ist != soll:
        raise SystemExit(
            "Ad-Copy-Dokument %r stimmt nach dem Schreiben nicht: %d Bytes gesendet, "
            "%d Bytes in Drive. Nicht als erledigt melden." % (name, len(soll), len(ist)))
    return {"id": fid, "name": name, "bytes": len(ist), "angelegt": angelegt,
            "link": "https://drive.google.com/file/d/%s/view" % fid, "verifiziert": True}


def listing(folder_id):
    q = f"'{folder_id}' in parents and trashed = false"
    return sorted(seiten(q, "id,name,size,mimeType,modifiedTime"),
                  key=lambda x: x["name"])


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    out = {"folder": folder, "upload": upload, "rename": rename,
           "list": listing, "find": find, "children": children,
           "get": get, "put": put, "doc": doc}[cmd](*args)
    print(json.dumps(out, ensure_ascii=False, indent=2))
