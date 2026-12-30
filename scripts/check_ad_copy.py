#!/usr/bin/env python3
"""Deckt die Ad-Copy WIRKLICH jede gelieferte Ad ab? Exit 1 = nein.

    python3 scripts/check_ad_copy.py <liefer_ordner_id> <produkt> <markt>

Warum es diese Datei gibt
-------------------------
Vorgabe von Jeannine am 2026-12-30, woertlich:

    "Teilweise passiert es, dass die Add-Copies nicht fuer alles geschrieben
    werden. Teilweise haben wir gar keine Tabelle mit Add-Copies. Teilweise
    fehlen manche Add-Copies fuer manche Ads."

Das konnte monatelang passieren, weil `scripts/check_completeness.py ads` nur
geprueft hat, ob im Lieferordner **irgendeine** Datei existiert, deren Name mit
"AD-COPY" beginnt:

    copydoc = [f for f in geliefert if f["name"].upper().startswith("AD-COPY")]
    print("  Ad-Copy-Dokument: %s" % ("ja (%s)" % copydoc[0]["name"] ...))

Eine Tabelle mit 8 Zeilen fuer 14 Ads ist damit "ja". Genau so ist
`AD-COPY Airvanta ZA` am 2026-12-27 mit fuenf fehlenden und fuenf verschobenen
Zeilen als vollstaendig durchgegangen und erst am 2026-12-29 aufgefallen, weil
Jeannine selbst ins Sheet geschaut hat.

Diese Pruefung oeffnet die Tabelle (oder die CSV) und zaehlt nach:

  * Jede Bildnummer im Lieferordner kommt in Spalte A **genau einmal** vor.
    "AD 1, 2, 3" deckt drei Nummern ab -- das ist die von Jeannine gewollte
    Zusammenlegung (CLAUDE.md 2c) und kein Fehler.
  * Keine Nummer doppelt. Zwei Zeilen fuer dieselbe Ad heisst, dass zwei
    Uebersetzer-Agenten denselben Quelltext unabhaengig bearbeitet haben --
    der Venosia-FI-Fehler vom 2026-12-07.
  * Keine Nummer, die es im Ordner gar nicht gibt.
  * Primary Text, Headline und Description sind in jeder Zeile gefuellt. Eine
    leere Zelle ist dasselbe wie eine fehlende Zeile, nur schwerer zu sehen.

Ausgabe: JSON auf stdout, plus Klartext auf stderr.
Exit 0 = jede gelieferte Ad hat Copy. Exit 1 = Luecke, Dublette oder leere Zelle.
Exit 2 = es liegt ueberhaupt keine Ad-Copy im Ordner.
"""
import csv
import io
import json
import os
import re
import sys
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "agent"))
import gauth                                                   # noqa: E402
import gdrive                                                  # noqa: E402

TABELLE = "application/vnd.google-apps.spreadsheet"
RO = ["https://www.googleapis.com/auth/drive.readonly",
      "https://www.googleapis.com/auth/spreadsheets.readonly"]


def nummern_aus_label(label):
    r"""Die Bildnummern, die eine Copy-Zeile abdeckt.

        "AD 1, 2, 3"            -> [1, 2, 3]
        "AD 7"                  -> [7]
        "AD 1-3"                -> [1, 2, 3]     (Bereich, seit 2026-12-30)
        "AD 1, AD 1b, AD 2"     -> [1, 2]        (Variante zaehlt einmal)
        alles andere            -> []

    Zwei Faelle, die bis zum 2026-12-30 falsch gelesen wurden:

    * **Bereiche.** `re.findall(r"\d+")` machte aus "AD 1-3" die Liste [1, 3];
      die 2 fiel lautlos weg. Je nachdem, wie die Tabelle geschrieben war,
      meldete die Pruefung dann eine Luecke, die es nicht gab, oder uebersah
      eine, die es gab.
    * **Buchstaben-Varianten.** "AD 1, AD 1b, AD 2, AD 2b" (so steht es in der
      Senselle-Tabelle vom 28.12.2026) ergab [1, 1, 2, 2] und damit zwei
      gemeldete Dubletten, die keine sind -- `1b` ist dieselbe Bildnummer in
      einer zweiten Variante, keine zweite Abdeckung von Bild 1.

    Die Reihenfolge bleibt die der Nennung, damit die Zeilenfolge der Tabelle
    nachvollziehbar bleibt (CLAUDE.md 2c: Reihenfolge = die der ersten Ad).
    """
    if not label:
        return []
    rest = re.sub(r"^\s*ads?\b", "", label.strip(), flags=re.I)
    out = []
    for stueck in re.split(r"[,;/]|\bund\b|\band\b", rest, flags=re.I):
        stueck = re.sub(r"\bads?\b", " ", stueck, flags=re.I).strip()
        if not stueck:
            continue
        m = re.match(r"^\s*(\d+)\s*[-\u2013\u2014]\s*(\d+)\s*$", stueck)
        if m:                                   # "1-3" -> 1, 2, 3
            a, b = int(m.group(1)), int(m.group(2))
            if a <= b and b - a <= 200:
                out.extend(range(a, b + 1))
                continue
        for n in re.findall(r"\d+", stueck):   # "1b" -> 1
            out.append(int(n))
    gesehen, eindeutig = set(), []
    for n in out:
        if n not in gesehen:
            gesehen.add(n)
            eindeutig.append(n)
    return eindeutig


def gelieferte_nummern(liefer_id, produkt, markt):
    """Bildnummern im Lieferordner -- ohne Produktbild und ohne Ad-Copy-Datei."""
    rx = re.compile(r"^(\d+)_%s_%s" % (re.escape(produkt), re.escape(markt)), re.I)
    out = set()
    for f in gdrive.listing(liefer_id):
        m = rx.match(f["name"])
        if m:
            out.add(int(m.group(1)))
    return out


def lies_tabelle(sid):
    tok, _ = gauth.get_token(RO)
    s, meta = gauth.api(
        tok, "https://sheets.googleapis.com/v4/spreadsheets/%s" % sid)
    if s != 200:
        raise SystemExit("Tabelle %s nicht lesbar: %s" % (sid, str(meta)[:200]))
    blatt = meta["sheets"][0]["properties"]["title"]
    s, d = gauth.api(
        tok, "https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
        % (sid, urllib.request.quote("'%s'!A1:I2000" % blatt)))
    if s != 200:
        raise SystemExit("Werte nicht lesbar: %s" % str(d)[:200])
    return d.get("values", [])


def lies_csv(fid):
    tok, _ = gauth.get_token(RO)
    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files/%s?alt=media"
        "&supportsAllDrives=true" % fid,
        headers={"Authorization": "Bearer " + tok})
    roh = urllib.request.urlopen(req, timeout=120).read().decode("utf-8", "replace")
    return [r for r in csv.reader(io.StringIO(roh))]


def finde(liefer_id):
    """Die Ad-Copy im Lieferordner. Tabelle hat Vorrang vor CSV."""
    tabelle = csvdatei = None
    for f in gdrive.listing(liefer_id):
        if not f["name"].upper().startswith("AD-COPY"):
            continue
        if f.get("mimeType") == TABELLE:
            tabelle = f
        elif f["name"].lower().endswith(".csv"):
            csvdatei = f
    return tabelle, csvdatei


def pruefe(liefer_id, produkt, markt):
    erg = {"produkt": produkt, "markt": markt, "liefer_ordner": liefer_id}
    soll = gelieferte_nummern(liefer_id, produkt, markt)
    erg["gelieferte_ads"] = sorted(soll)
    if not soll:
        erg["ergebnis"] = "keine gelieferte Ad im Ordner -- nichts zu pruefen"
        erg["ok"] = False
        return erg, 1

    tabelle, csvdatei = finde(liefer_id)
    if tabelle:
        zeilen = lies_tabelle(tabelle["id"])
        erg["quelle"] = {"art": "tabelle", "name": tabelle["name"], "id": tabelle["id"]}
    elif csvdatei:
        zeilen = lies_csv(csvdatei["id"])
        erg["quelle"] = {"art": "csv", "name": csvdatei["name"], "id": csvdatei["id"]}
        erg["hinweis_csv"] = (
            "Die Ad-Copy liegt als CSV, nicht als Google-Tabelle. Inhaltlich "
            "vollstaendig, aber einmal von Hand zu konvertieren -- oder einmal eine "
            "leere Tabelle 'AD-COPY %s %s' in den Ordner legen, dann fuellt die "
            "Routine sie ab dann selbst." % (produkt, markt))
    else:
        erg["quelle"] = None
        erg["ergebnis"] = ("Im Lieferordner liegt KEINE Ad-Copy -- weder Tabelle "
                           "noch CSV (docs/workflow.md Schritt 7.3).")
        erg["ok"] = False
        return erg, 2

    # Kopfzeile wegwerfen, falls vorhanden. Das \ufeff ist kein Schmutz, sondern
    # das BOM, das Google beim CSV-Export voranstellt -- ohne lstrip faellt die
    # Kopfzeile durch und landet als "unbekanntes Label" im Befund.
    if zeilen and (zeilen[0][:1] or [""])[0].lstrip("\ufeff").strip().lower() == "ad":
        zeilen = zeilen[1:]

    abgedeckt, doppelt, leer, unbekannt = {}, [], [], []
    for i, z in enumerate(zeilen, start=2):
        z = list(z) + [""] * (9 - len(z))
        label = (z[0] or "").strip()
        if not label:
            continue
        nrs = nummern_aus_label(label)
        if not nrs:
            unbekannt.append({"zeile": i, "label": label,
                              "grund": "keine Ad-Nummer erkennbar"})
            continue
        if not all((z[1] or "").strip() and (z[2] or "").strip()
                   and (z[3] or "").strip() for _ in [0]):
            fehlende = [n for n, c in (("Primary Text", z[1]), ("Headline", z[2]),
                                       ("Description", z[3])) if not (c or "").strip()]
            leer.append({"zeile": i, "label": label, "leer": fehlende})
        for n in nrs:
            if n in abgedeckt:
                doppelt.append({"nummer": n, "zeilen": [abgedeckt[n], i]})
            else:
                abgedeckt[n] = i

    fehlt = sorted(soll - set(abgedeckt))
    zuviel = sorted(set(abgedeckt) - soll)
    erg["copy_zeilen"] = len(zeilen)
    erg["abgedeckte_ads"] = sorted(abgedeckt)
    erg["fehlende_ads"] = fehlt
    erg["ads_ohne_bild"] = zuviel
    erg["doppelt_abgedeckt"] = doppelt
    erg["leere_zellen"] = leer
    erg["unbekannte_labels"] = unbekannt

    ok = not (fehlt or doppelt or leer or unbekannt or zuviel)
    erg["ok"] = ok
    erg["ergebnis"] = ("jede gelieferte Ad hat Copy" if ok
                       else "Ad-Copy deckt den Lieferordner NICHT ab")
    return erg, 0 if ok else 1


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    erg, rc = pruefe(sys.argv[1], sys.argv[2], sys.argv[3])
    print(json.dumps(erg, ensure_ascii=False, indent=1))
    q = erg.get("quelle") or {}
    print("Ad-Copy %s %s: %s (%s)"
          % (erg["produkt"], erg["markt"], erg["ergebnis"], q.get("art", "fehlt")),
          file=sys.stderr)
    if erg.get("fehlende_ads"):
        print("  OHNE COPY: %s -- genau diese nachuebersetzen, die vorhandenen "
              "nicht neu schreiben." % ", ".join(str(n) for n in erg["fehlende_ads"]),
              file=sys.stderr)
    if erg.get("doppelt_abgedeckt"):
        print("  DOPPELT: %s -- zwei Zeilen fuer dieselbe Ad (CLAUDE.md 2c)."
              % ", ".join(str(d["nummer"]) for d in erg["doppelt_abgedeckt"]),
              file=sys.stderr)
    if erg.get("ads_ohne_bild"):
        print("  COPY OHNE BILD: %s -- die Nummer gibt es im Ordner nicht."
              % ", ".join(str(n) for n in erg["ads_ohne_bild"]), file=sys.stderr)
    if erg.get("leere_zellen"):
        print("  LEERE ZELLEN in Zeile(n): %s"
              % ", ".join(str(l["zeile"]) for l in erg["leere_zellen"]), file=sys.stderr)
    sys.exit(rc)


if __name__ == "__main__":
    main()
