#!/usr/bin/env python3
"""Ad-Copy als TABELLE in den Lieferordner -- docs/workflow.md Schritt 7.3.

    python3 agent/ad_copy_sheet.py <liefer_ordner_id> <produkt> <markt> <zeilen.json>

<zeilen.json> ist eine Liste von Listen, OHNE Kopfzeile, eine je Ad, in der
Reihenfolge der Bilder im Lieferordner. Zwei Formen sind erlaubt:

    4 Spalten  [["AD 1", "<Primary Text>", "<Headline>", "<Description>"], ...]
    7 Spalten  [["AD 1", "<PT>", "<HL>", "<DESC>",
                 "<PT englisch>", "<HL englisch>", "<DESC englisch>"], ...]

Vorgabe von Jeannine am 2026-12-07: "ich will ein Google-Drive-Sheet, wo
bezeichnet steht Ad 1, 2, 3, 4 usw. und dann Text, Headline und Description in
der richtigen Sprache lokalisiert, das wars, sonst kein Text." Also keine
Anmerkungen, keine Lokalisierungsliste, kein Vorspann.

## Zwei Erweiterungen, Vorgabe von Jeannine am 2026-12-07 (nach der ersten Fassung)

1. **Gleiche Copy = EINE Zeile.** "wenn mehrere Ads die gleiche Ad-Copy haben,
   dass du das zusammen reinmachst, also dass du dann links reinschreibst
   Ad XYZ und dann die Ad-Copy, wenn das die gleiche ist." Zeilen mit
   identischem Primary Text, Headline und Description werden zu einer Zeile
   zusammengefasst, und links steht "AD 1, 2, 3". Reihenfolge: die der ersten
   Ad der Gruppe. Das betrifft vor allem den Modus `eine_fuer_alle`
   (config/automation.config.json -> ad_copy), wo alle Ads dieselbe Copy haben.

2. **Englische Fassung rechts, nach zwei leeren Spalten.** "kannst du bitte
   rechts an die Seite, also erstmal so 2 Spalten freilassen oder so und dann
   an die Seite ... die englische Uebersetzung anschreiben." Also:

       A: Ad | B: Primary Text | C: Headline | D: Description
       E, F: leer
       G: Primary Text (EN) | H: Headline (EN) | I: Description (EN)

   Fehlt die englische Fassung in <zeilen.json> (4-Spalten-Form), bleiben G-I
   leer -- die Tabelle hat trotzdem dieselbe Form, damit sie nie zweierlei
   Aufbau hat.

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
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gauth
import gdrive

# A-D Zielsprache, E+F leer, G-I Englisch. Die zwei leeren Spalten sind
# Absicht und keine Nachlaessigkeit -- Vorgabe von Jeannine am 2026-12-07.
KOPF = ["Ad", "Primary Text", "Headline", "Description",
        "", "",
        "Primary Text (EN)", "Headline (EN)", "Description (EN)"]
SPALTEN = len(KOPF)                 # 9
LETZTE = "I"
BREITEN = (90, 620, 330, 420, 30, 30, 620, 330, 420)
SHEETS_RW = ["https://www.googleapis.com/auth/spreadsheets"]
TABELLE = "application/vnd.google-apps.spreadsheet"
MAX_ZELLE = 50000          # Grenze von Google Sheets


def pruefe(zeilen):
    """Nimmt die 4- oder die 7-Spalten-Form an und gibt immer 7 Felder zurueck."""
    if not isinstance(zeilen, list) or not zeilen:
        raise SystemExit("zeilen.json ist leer oder keine Liste.")
    raus = []
    for i, z in enumerate(zeilen, start=1):
        if not isinstance(z, list) or len(z) not in (4, 7):
            raise SystemExit(
                "Zeile %d hat %s statt 4 oder 7 Spalten. Erlaubt ist "
                "[Ad, Primary Text, Headline, Description] oder dasselbe plus "
                "[Primary Text EN, Headline EN, Description EN]."
                % (i, len(z) if isinstance(z, list) else "?"))
        for j, c in enumerate(z):
            if not isinstance(c, str):
                raise SystemExit("Zeile %d Spalte %d ist kein Text." % (i, j + 1))
            if len(c) > MAX_ZELLE:
                raise SystemExit("Zeile %d Spalte %d hat %d Zeichen, Google Sheets "
                                 "nimmt hoechstens %d. Nicht kuerzen -- melden."
                                 % (i, j + 1, len(c), MAX_ZELLE))
        if not z[1].strip():
            print("WARNUNG: %s hat keinen Primary Text." % z[0], file=sys.stderr)
        raus.append(list(z) + [""] * (7 - len(z)))
    return raus


def nummer(label):
    """"AD 7" -> "7". Was nicht so aussieht, bleibt wie es ist."""
    m = re.match(r"^\s*ad\s*0*(\d+)\s*$", label, re.I)
    return m.group(1) if m else label.strip()


def etikett(labels):
    """Mehrere Ads, eine Copy: "AD 1, 2, 3". Vorgabe von Jeannine 2026-12-07."""
    if len(labels) == 1:
        return labels[0]
    nummern = [nummer(l) for l in labels]
    if all(n.isdigit() for n in nummern):
        return "AD " + ", ".join(nummern)
    return ", ".join(labels)       # unerwartete Beschriftung: nichts erfinden


# Unsichtbare Zeichen, die Meta/Facebook in Ad-Texte streut: Zero-Width-Space
# und Verwandte, dazu das geschuetzte Leerzeichen. Sie sind im Bild und in der
# Tabelle nicht zu sehen, machen aber zwei sonst gleiche Texte ungleich.
UNSICHTBAR = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")


def normal(text):
    """Vergleichsform eines Copy-Felds: ohne unsichtbare Zeichen, ohne
    Mehrfach-Leerraum, ohne Rand.

    Grund, belegt am 2026-12-11 an Rovelle FI: die Quell-Copys der Ads 1 und 5
    waren Wort fuer Wort gleich und unterschieden sich NUR durch 22 eingestreute
    U+200B. Der exakte Vergleich hat sie fuer zwei verschiedene Copys gehalten,
    sie gingen an zwei Uebersetzer-Agenten, und in der Tabelle standen zwei
    Zeilen mit zwei verschiedenen englischen Fassungen desselben Textes.
    Genau das verbietet CLAUDE.md 2c ("Vorher gruppieren, nicht hinterher").
    """
    return re.sub(r"\s+", " ", UNSICHTBAR.sub("", text or "")).strip()


def falte(zeilen):
    """Zeilen mit identischer Copy zu einer zusammenlegen.

    Verglichen wird der ganze Text (Zielsprache UND Englisch), nicht nur der
    Primary Text -- zwei Ads mit gleichem Primary Text aber verschiedener
    Headline sind NICHT dieselbe Copy. Verglichen wird in der Form aus
    `normal()`, damit unsichtbare Zeichen keine Gruppe sprengen. Reihenfolge:
    die der ersten Ad der Gruppe. Eine Gruppe ohne jeden Text wird nicht
    gefaltet, sonst verschwinden leere Ads stillschweigend zu einer Zeile.

    Zweiter Rueckgabewert: Gruppen, deren ZIELSPRACHE gleich ist, deren
    englische Spalten aber auseinandergehen. Das ist kein Formatproblem,
    sondern der Beweis, dass derselbe Quelltext zweimal uebersetzt wurde.
    Sie werden NICHT stillschweigend zusammengelegt, sondern gemeldet.
    """
    ordnung, gruppen = [], {}
    for z in zeilen:
        schluessel = tuple(normal(c) for c in z[1:7])
        if not any(c for c in schluessel):
            schluessel = ("__leer__", z[0])          # leere Ads bleiben einzeln
        if schluessel not in gruppen:
            gruppen[schluessel] = []
            ordnung.append(schluessel)
        gruppen[schluessel].append(z)
    raus = []
    for s in ordnung:
        g = gruppen[s]
        erste = g[0]
        raus.append([etikett([z[0] for z in g])] + list(erste[1:7]))

    # Zielsprache gleich, Englisch verschieden -> getrennte Zeilen, aber Befund.
    nach_ziel = {}
    for z in raus:
        ziel = tuple(normal(c) for c in z[1:4])
        if not any(ziel):
            continue
        nach_ziel.setdefault(ziel, []).append(z[0])
    warnungen = [{"zeilen": labels,
                  "befund": "Gleiche Copy in der Zielsprache, aber verschiedene "
                            "englische Fassung. Dieselbe Quell-Copy wurde zweimal "
                            "uebersetzt (CLAUDE.md 2c). Eine Fassung waehlen und "
                            "die Zeilen zu einer zusammenlegen."}
                 for labels in nach_ziel.values() if len(labels) > 1]
    return raus, warnungen


def breit(zeilen7):
    """7 Felder -> 9 Zellen: A-D, zwei leere, G-I."""
    return [[z[0], z[1], z[2], z[3], "", "", z[4], z[5], z[6]] for z in zeilen7]


def gleich(gesendet, gelesen):
    """Sheets schneidet leere Zellen am Zeilenende ab -- vorher auffuellen."""
    def norm(t):
        return [list(r) + [""] * (SPALTEN - len(r)) for r in t]
    return norm(gesendet) == norm(gelesen)


def finde_tabelle(folder_id, produkt, markt):
    for f in gdrive.listing(folder_id):
        if f.get("mimeType") == TABELLE and f["name"].upper().startswith("AD-COPY"):
            return f
    return None


def schreibe_tabelle(sid, zeilen9):
    tok, _ = gauth.get_token(SHEETS_RW)
    alles = [KOPF] + zeilen9

    s, meta = gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s" % sid)
    if s != 200:
        raise SystemExit("Tabelle %s nicht lesbar: %s %s" % (sid, s, str(meta)[:200]))
    blatt = meta["sheets"][0]["properties"]
    name, blatt_id = blatt["title"], blatt["sheetId"]
    q = name.replace("'", "''")

    # Erst leeren: eine kuerzere Lieferung darf keine alten Zeilen stehen lassen.
    # Bis I, sonst bleiben alte englische Spalten stehen.
    rng = "'%s'!A1:%s1000" % (q, LETZTE)
    gauth.api(tok, "https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s:clear"
              % (sid, urllib.parse.quote(rng, safe="")), "POST", {})

    rng = "'%s'!A1:%s%d" % (q, LETZTE, len(alles))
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
            "endRowIndex": len(alles), "startColumnIndex": 0, "endColumnIndex": SPALTEN},
            "cell": {"userEnteredFormat": {"wrapStrategy": "CLIP", "verticalAlignment": "TOP"}},
            "fields": "userEnteredFormat.wrapStrategy,userEnteredFormat.verticalAlignment"}},
    ]
    for i, breite in enumerate(BREITEN):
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
    if not gleich(alles, ist):
        voll = [list(x) + [""] * (SPALTEN - len(x)) for x in ist]
        abweich = [i for i, (a, b) in enumerate(zip(alles, voll)) if a != b]
        raise SystemExit("Tabelle stimmt nach dem Schreiben nicht: %d Zeilen gesendet, "
                         "%d gelesen, Abweichung in Zeile(n) %s. Nicht als erledigt melden."
                         % (len(alles), len(ist), abweich or "Laenge"))
    return {"zeilen": len(zeilen9), "blatt": name}


def als_csv(folder_id, produkt, markt, zeilen9):
    import csv
    import io
    name = "AD-COPY_%s_%s.csv" % (produkt, markt)
    puffer = io.StringIO()
    w = csv.writer(puffer, lineterminator="\n")
    w.writerow(KOPF)
    w.writerows(zeilen9)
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
    zeilen7 = pruefe(zeilen)
    gefaltet, warnungen = falte(zeilen7)
    zeilen9 = breit(gefaltet)
    zusammengelegt = len(zeilen7) - len(gefaltet)
    englisch = any(z[4].strip() or z[5].strip() or z[6].strip() for z in zeilen7)

    tab = finde_tabelle(folder_id, produkt, markt)
    if tab:
        erg = schreibe_tabelle(tab["id"], zeilen9)
        print(json.dumps({"weg": "tabelle", "ok": True, "name": tab["name"],
                          "id": tab["id"], "blatt": erg["blatt"],
                          "ads": len(zeilen7), "zeilen": erg["zeilen"],
                          "zusammengelegt": zusammengelegt,
                          "copy_warnungen": warnungen,
                          "englisch_spalten": englisch,
                          "link": "https://docs.google.com/spreadsheets/d/%s/edit" % tab["id"],
                          "verifiziert": True}, ensure_ascii=False, indent=2))
        return 0

    erg = als_csv(folder_id, produkt, markt, zeilen9)
    print(json.dumps({
        "weg": "csv", "ok": True, "ads": len(zeilen7), "zeilen": len(zeilen9),
        "zusammengelegt": zusammengelegt, "englisch_spalten": englisch,
        "copy_warnungen": warnungen, **erg,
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
