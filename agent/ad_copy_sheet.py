#!/usr/bin/env python3
"""Ad-Copy als TABELLE in den Lieferordner -- docs/workflow.md Schritt 7.3.

    python3 agent/ad_copy_sheet.py <liefer_ordner_id> <produkt> <markt> <zeilen.json>

<zeilen.json> ist eine Liste von Listen, OHNE Kopfzeile, eine je Ad, in der
Reihenfolge der Bilder im Lieferordner:

    [["AD 1", "<Primary Text>", "<Headline>", "<Description>"], ...]

Vorgabe von Jeannine am 2026-12-07: "ich will ein Google-Drive-Sheet, wo
bezeichnet steht Ad 1, 2, 3, 4 usw. und dann Text, Headline und Description in
der richtigen Sprache lokalisiert, das wars, sonst kein Text." Also genau vier
Spalten, keine Anmerkungen, keine Lokalisierungsliste, kein Vorspann.

Die Ad-Nummer ist die des BILDES im Lieferordner, nicht die der Quell-Ad. Die
beiden gehen auseinander, sobald in der Quelle Nummern fehlen: am 2026-12-07
hatte Rectafix die Quell-Bilder 1-6 und 9-12, die Routine hat daraus
fortlaufend 1-10 gerendert. "AD 7" im Lieferordner ist dort Quell-Ad 9.

## Warum das Skript zwei Wege kennt

Der Service-Account kann in Drive KEINE Datei anlegen -- kein Speicher-
Kontingent, 403 "Service Accounts do not have storage quota" (siehe
agent/gdrive.py). Eine native Google-Tabelle kann er also nicht erzeugen,
nur eine bestehende befuellen.

  Weg 1 -- es liegt schon eine Tabelle "AD-COPY ..." im Lieferordner:
           Sie wird befuellt, formatiert und zurueckgelesen. Normalfall, sobald
           sie einmal existiert.
  Weg 2 -- es liegt keine: dann wird "AD-COPY_<Produkt>_<Markt>.csv" angelegt
           (ueber den Apps-Script-Endpunkt wie jede andere Textdatei) und das
           Skript sagt im Klartext, dass die native Tabelle NICHT entstanden ist
           und wie sie mit einem Klick daraus wird.

Weg 2 ist kein stiller Fehlschlag: Exit-Code 3, und der Lauf muss es in den
Bericht schreiben. Die Daten sind in beiden Faellen vollstaendig da.
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gauth
import gdrive

KOPF = ["Ad", "Primary Text", "Headline", "Description"]
SHEETS_RW = ["https://www.googleapis.com/auth/spreadsheets"]
TABELLE = "application/vnd.google-apps.spreadsheet"
MAX_ZELLE = 50000          # Grenze von Google Sheets


def pruefe(zeilen):
    if not isinstance(zeilen, list) or not zeilen:
        raise SystemExit("zeilen.json ist leer oder keine Liste.")
    for i, z in enumerate(zeilen, start=1):
        if not isinstance(z, list) or len(z) != 4:
            raise SystemExit("Zeile %d hat %s statt 4 Spalten (Ad, Primary Text, "
                             "Headline, Description)." % (i, len(z) if isinstance(z, list) else "?"))
        for j, c in enumerate(z):
            if not isinstance(c, str):
                raise SystemExit("Zeile %d Spalte %d ist kein Text." % (i, j + 1))
            if len(c) > MAX_ZELLE:
                raise SystemExit("Zeile %d Spalte %d hat %d Zeichen, Google Sheets "
                                 "nimmt hoechstens %d. Nicht kuerzen -- melden."
                                 % (i, j + 1, len(c), MAX_ZELLE))
        if not z[1].strip():
            print("WARNUNG: %s hat keinen Primary Text." % z[0], file=sys.stderr)


def finde_tabelle(folder_id, produkt, markt):
    for f in gdrive.listing(folder_id):
        if f.get("mimeType") == TABELLE and f["name"].upper().startswith("AD-COPY"):
            return f
    return None


def schreibe_tabelle(sid, zeilen):
    tok, _ = gauth.get_token(SHEETS_RW)
    alles = [KOPF] + zeilen

    s, meta = gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s" % sid)
    if s != 200:
        raise SystemExit("Tabelle %s nicht lesbar: %s %s" % (sid, s, str(meta)[:200]))
    blatt = meta["sheets"][0]["properties"]
    name, blatt_id = blatt["title"], blatt["sheetId"]

    # Erst leeren: eine kuerzere Lieferung darf keine alten Zeilen stehen lassen.
    rng = "'%s'!A1:D1000" % name.replace("'", "''")
    gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s:clear"
              % (sid, urllib.parse.quote(rng, safe="")), "POST", {})

    rng = "'%s'!A1:D%d" % (name.replace("'", "''"), len(alles))
    s, r = gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
                     "?valueInputOption=RAW" % (sid, urllib.parse.quote(rng, safe="")),
                     "PUT", {"values": alles})
    if s != 200:
        raise SystemExit("Schreiben fehlgeschlagen: %s %s" % (s, str(r)[:300]))

    # Lesbar machen. Ohne CLIP ist eine Zeile mit 13000 Zeichen so hoch wie der Bildschirm.
    req = [
        {"updateSheetProperties": {"properties": {"sheetId": blatt_id,
            "gridProperties": {"frozenRowCount": 1}}, "fields": "gridProperties.frozenRowCount"}},
        {"repeatCell": {"range": {"sheetId": blatt_id, "startRowIndex": 0, "endRowIndex": 1},
            "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}},
            "fields": "userEnteredFormat.textFormat.bold"}},
        {"repeatCell": {"range": {"sheetId": blatt_id, "startRowIndex": 0,
            "endRowIndex": len(alles), "startColumnIndex": 0, "endColumnIndex": 4},
            "cell": {"userEnteredFormat": {"wrapStrategy": "CLIP", "verticalAlignment": "TOP"}},
            "fields": "userEnteredFormat.wrapStrategy,userEnteredFormat.verticalAlignment"}},
    ]
    for i, breite in enumerate((70, 620, 330, 420)):
        req.append({"updateDimensionProperties": {
            "range": {"sheetId": blatt_id, "dimension": "COLUMNS",
                      "startIndex": i, "endIndex": i + 1},
            "properties": {"pixelSize": breite}, "fields": "pixelSize"}})
    gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s:batchUpdate" % sid,
              "POST", {"requests": req})

    # Zurueckgelesen -- sonst ist nicht belegt, dass es drinsteht.
    s, r = gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
                     % (sid, urllib.parse.quote(rng, safe="")))
    ist = r.get("values", [])
    if ist != alles:
        abweich = [i for i, (a, b) in enumerate(zip(alles, ist)) if a != b]
        raise SystemExit("Tabelle stimmt nach dem Schreiben nicht: %d Zeilen gesendet, "
                         "%d gelesen, Abweichung in Zeile(n) %s. Nicht als erledigt melden."
                         % (len(alles), len(ist), abweich or "Laenge"))
    return {"zeilen": len(zeilen), "blatt": name}


def als_csv(folder_id, produkt, markt, zeilen):
    import csv
    import io
    name = "AD-COPY_%s_%s.csv" % (produkt, markt)
    puffer = io.StringIO()
    w = csv.writer(puffer, lineterminator="\n")
    w.writerow(KOPF)
    w.writerows(zeilen)
    pfad = os.path.join("/tmp", name)
    with open(pfad, "w", encoding="utf-8") as f:
        f.write("﻿" + puffer.getvalue())     # BOM, sonst zerlegt Sheets die Umlaute
    erg = gdrive.doc(folder_id, name, pfad)
    return {"name": name, "id": erg["id"], "link": erg["link"], "bytes": erg["bytes"]}


def main():
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    folder_id, produkt, markt, quelle = sys.argv[1:5]
    with open(quelle, encoding="utf-8") as f:
        zeilen = json.load(f)
    if zeilen and zeilen[0][:1] == [KOPF[0]]:
        zeilen = zeilen[1:]                        # Kopfzeile mitgeliefert: wegnehmen
    pruefe(zeilen)

    tab = finde_tabelle(folder_id, produkt, markt)
    if tab:
        erg = schreibe_tabelle(tab["id"], zeilen)
        print(json.dumps({"weg": "tabelle", "ok": True, "name": tab["name"],
                          "id": tab["id"], "blatt": erg["blatt"], "zeilen": erg["zeilen"],
                          "link": "https://docs.google.com/spreadsheets/d/%s/edit" % tab["id"],
                          "verifiziert": True}, ensure_ascii=False, indent=2))
        return 0

    erg = als_csv(folder_id, produkt, markt, zeilen)
    print(json.dumps({
        "weg": "csv", "ok": True, "zeilen": len(zeilen), **erg,
        "warum": "Im Lieferordner lag keine Tabelle. Der Service-Account darf in Drive "
                 "keine Datei anlegen (kein Speicher-Kontingent), also auch keine "
                 "Tabelle -- nur eine bestehende befuellen.",
        "was_jetzt": "Die CSV in Drive oeffnen und 'Mit Google Sheets oeffnen' waehlen, "
                     "oder einmalig eine leere Tabelle 'AD-COPY <Produkt> <Markt>' in "
                     "den Ordner legen. Ab dann befuellt die Routine sie von allein.",
        "bericht": "Ad-Copy liegt als CSV im Lieferordner, nicht als Tabelle -- "
                   "einmalige Handarbeit noetig.",
    }, ensure_ascii=False, indent=2))
    return 3


if __name__ == "__main__":
    sys.exit(main())
