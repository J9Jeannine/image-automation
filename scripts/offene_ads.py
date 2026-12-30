#!/usr/bin/env python3
"""Was ist WIRKLICH noch offen? Vergleicht Quelle gegen Lieferung, nicht Kommentare.

    python3 scripts/offene_ads.py                 # alle Markt-Tabs
    python3 scripts/offene_ads.py --markt ZA      # nur ein Markt
    python3 scripts/offene_ads.py --kurz          # nur die Zeilen, die Arbeit haben

Warum es diese Datei gibt
-------------------------
Vorgabe von Jeannine am 2026-12-30, woertlich:

    "warum auch teilweise die Routine nicht einfach greift und die Bilder
    erstellt, weil teilweise die Ads nicht erstellt werden fuer mehrere Tage,
    obwohl ja alles da drin ist"

Der Grund steht in `docs/workflow.md` Schritt 2 Punkt 2:

    "Nur Zeilen mit einem **neuen oder geaenderten** Fingerprint gegenueber dem
     letzten Lauf weiterverarbeiten. Ist nichts neu: Lauf beenden, keine
     weiteren Schritte."

Die Auswahl war also **ereignisbasiert**: sie fragt "hat sich der Kommentar
geaendert?", nicht "fehlt noch etwas?". Der Fingerprint wird in Schritt 8
geschrieben -- und zwar unabhaengig davon, ob am Ende wirklich Ads im
Lieferordner liegen. Bricht ein Lauf nach Schritt 8 ab, wird er von Credits
gestoppt, oder legt Schritt 2.0 den Ordner-Link als ZELLWERT in die Ad-Link-
Spalte (dann aendert sich gar kein Kommentar), dann gilt die Zeile ab da als
"gesehen" -- fuer immer. Der naechste Lauf meldet "nichts Neues" und hoert auf,
obwohl im Originale-Ordner elf Quellbilder liegen und im Lieferordner keins.
Genau das sind Jeannines "mehrere Tage".

Diese Datei dreht die Frage um. Sie liest keinen State und keine Kommentare,
sondern zaehlt in Drive nach:

    Quelle  : Bilder im Originale-Ordner "<Konkurrent> - <Produkt>"
    Lieferung: Dateien "<n>_<Produkt>_<Markt>" im juengsten Lieferordner
               "<YYYY-MM-DD> - <Produkt>" unter Translated-Ads/<Markt>/
    Dazu    : Produktbild vorhanden? Ad-Copy deckt jede gelieferte Ad ab?
              (scripts/check_ad_copy.py, dieselbe Pruefung wie Schritt 7.3a)

Eine Zeile hat Arbeit, wenn eins davon fehlt. Fertig ist fertig -- egal was in
`processed_comments.json` steht. Gesperrte Produkte aus
`config/automation.config.json` -> `gesperrte_produkte.liste` kommen nie auf die
Liste (CLAUDE.md 3d).

Ausgabe: JSON auf stdout, Klartext auf stderr.
Exit 0 = nichts offen. Exit 1 = mindestens eine Zeile hat Arbeit.
"""
import argparse
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "agent"))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import gauth                                                   # noqa: E402
import gdrive                                                  # noqa: E402
import gsheets                                                 # noqa: E402
import bildhash                                                # noqa: E402
import check_ad_copy                                           # noqa: E402

RO = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
ORDNER = "application/vnd.google-apps.folder"


def cfg():
    with open(os.path.join(REPO, "config", "automation.config.json")) as f:
        return json.load(f)


def gesperrt(c):
    return {p.strip().lower()
            for p in (c.get("gesperrte_produkte") or {}).get("liste", [])
            if p and p.strip()}


def werte_formeln(tok, sheet, rng):
    """Zellen als FORMEL lesen -- sonst geht die Ordner-ID im Label verloren."""
    import urllib.parse
    u = ("https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
         "?valueRenderOption=FORMULA"
         % (sheet, urllib.parse.quote(rng, safe="")))
    s, r = gauth.api(tok, u)
    if not isinstance(r, dict):
        raise SystemExit("Sheets-API antwortete %s auf %s: %s"
                         % (s, rng, str(r)[:300]))
    return r.get("values", [])


ORDNER_ID = re.compile(r"drive\.google\.com/drive/folders/([A-Za-z0-9_-]{20,})")


def ordner_id_aus_zelle(wert):
    """Drive-Ordner-ID aus =HYPERLINK(...) oder aus einem nackten Link."""
    m = ORDNER_ID.search(wert or "")
    return m.group(1) if m else None


def funnel_zeilen(c, nur_markt=None):
    """Alle Markt-Tab-Zeilen mit Produktname -- nicht nur die Import-Tabs.

    `gsheets.funnel()` liest bewusst nur `sheet.import_tabs` (FI, ZA), weil der
    Import nur dort neue Links holen soll. Fuer die Frage "ist diese Zeile
    geliefert?" ist das zu eng: FRCA- und NLBE-Zeilen fallen sonst komplett aus
    der Sicht und koennen beliebig lange unbearbeitet liegen, ohne dass es
    jemandem auffaellt. Deshalb hier ALLE Tabs aus `sheet.tabs`.
    """
    tok, _ = gauth.get_token(RO)
    sheet = c["sheet"]["id"]
    out = []
    for tab, t in c["sheet"]["tabs"].items():
        markt = t.get("market_code") or tab
        if nur_markt and markt.upper() != nur_markt.upper():
            continue
        col = (t.get("ad_links_column") or "M").strip().upper()
        last = max("O", col)
        # FORMULA, nicht der angezeigte Wert: in der Ad-Link-Spalte steht
        # =HYPERLINK("https://drive.google.com/drive/folders/<ID>";"<Label>").
        # Der angezeigte Wert ist nur das Label -- und die Labels passen NICHT
        # zu Spalte G (ZA 45 "Quitvanta" zeigt "nicora - Hengivra"). Wer ueber
        # den Namen sucht, findet deshalb bei 50 von 51 ZA-Zeilen nichts.
        rows = werte_formeln(tok, sheet, gsheets.a1(tab, "A1:%s1000" % last))
        breite = ord(last) - 64
        idx = ord(col) - 65
        start = int(t.get("start_row") or 1)
        for i, row in enumerate(rows, start=1):
            if i < start:
                continue
            row = list(row) + [""] * (breite - len(row))
            produkt = (row[6] or "").strip()           # Spalte G
            if not produkt:
                continue
            out.append({
                "tab": tab, "markt": markt, "zeile": i,
                "produkt": produkt,
                "konkurrent": (row[2] or "").strip(),  # Spalte C
                "ad_links_zelle": (row[idx] or "").strip(),
                "ad_links_spalte": col,
                "quell_ordner_id": ordner_id_aus_zelle(row[idx]),
            })
    return out


def _ordner_index(parent):
    return [f for f in gdrive.listing(parent) if f.get("mimeType") == ORDNER]


def quelle_finden(z, originale):
    """Originale-Ordner dieser Zeile.

    Reihenfolge der Belege, vom harten zum weichen:
      1. die Ordner-ID aus der Ad-Link-Spalte -- die hat `gsheets.write_m()`
         selbst geschrieben, sie ist eindeutig;
      2. der Ordnername "<Konkurrent> - <Produkt>";
      3. ein Ordner, der auf " - <Produkt>" endet, falls es genau einen gibt.
    Bei 0 oder mehreren Treffern wird nicht geraten (CLAUDE.md: nie raten).
    """
    if z.get("quell_ordner_id"):
        for f in originale:
            if f["id"] == z["quell_ordner_id"]:
                return f
        # Der Link zeigt auf einen Ordner, der nicht unter Originale/ liegt --
        # trotzdem gueltig (Jeannine verlinkt gelegentlich direkt).
        return {"id": z["quell_ordner_id"], "name": "(per Link, ausserhalb Originale)"}
    produkt, konkurrent = z["produkt"], z.get("konkurrent")
    p = produkt.strip().lower()
    k = (konkurrent or "").strip().lower()
    treffer = []
    for f in originale:
        n = f["name"].strip().lower()
        if k and n == "%s - %s" % (k, p):
            return f
        if n.endswith(" - " + p) or n == p:
            treffer.append(f)
    if len(treffer) == 1:
        return treffer[0]
    return None                                   # 0 oder mehrdeutig -> nie raten


def lieferung_finden(produkt, tagesordner):
    """Juengster Lieferordner '<YYYY-MM-DD> - <Produkt>' dieses Produkts."""
    p = produkt.strip().lower()
    rx = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*-\s*(.+)$")
    treffer = []
    for f in tagesordner:
        m = rx.match(f["name"].strip())
        if m and m.group(2).strip().lower() == p:
            treffer.append((m.group(1), f))
    if not treffer:
        return None
    treffer.sort(key=lambda x: x[0])
    return treffer[-1][1]


AD_COPY_REGEL_AB = "2026-12-07"      # seit diesem Tag ist die Ad-Copy Pflicht


def motive(ordner_id, dateien, ohne_hash):
    """Verschiedene MOTIVE im Quellordner -- nicht Dateien.

    Zwei Dateien koennen dasselbe Bild sein (verschiedene Auslieferung, andere
    Bytes). Wer Dateien zaehlt, meldet dauerhaft fehlende Ads, die es nie gab:
    `nicora - Hengivra` hat 22 Dateien und 15 Motive, und die Zaehlung sagte
    acht Jahre lang "8 fehlen".
    """
    if ohne_hash:
        return len(dateien), []
    try:
        erg = bildhash._drive(ordner_id)
        return erg["einzigartige_motive"], erg["dubletten"]
    except Exception:                                          # noqa: BLE001
        return len(dateien), []


def quellcopy_lesen(ordner_id, dateien):
    """QUELL-COPY_<Konkurrent>.json aus dem Originale-Ordner, falls vorhanden."""
    import urllib.request
    treffer = [f for f in dateien if f["name"].upper().startswith("QUELL-COPY")]
    if not treffer:
        return None
    tok, _ = gauth.get_token(["https://www.googleapis.com/auth/drive.readonly"])
    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files/%s?alt=media"
        "&supportsAllDrives=true" % treffer[0]["id"],
        headers={"Authorization": "Bearer " + tok})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=120).read())
    except Exception:                                          # noqa: BLE001
        return {}


def eine_zeile(z, originale, tagesordner_je_markt, ohne_hash=False):
    b = dict(z)
    b["arbeit"] = []
    quelle = quelle_finden(z, originale)
    quell_bilder = []
    if quelle:
        quell_dateien = gdrive.listing(quelle["id"])
        quell_bilder = [f for f in quell_dateien
                        if f.get("mimeType", "").startswith("image/")]
        b["quelle"] = {"name": quelle["name"], "id": quelle["id"],
                       "bilder": len(quell_bilder)}
        b["quell_copy_datei"] = any(f["name"].upper().startswith("QUELL-COPY")
                                    for f in quell_dateien)
        b["quell_bilder_dateien"] = len(quell_bilder)
        if not b["quell_copy_datei"]:
            # Ohne QUELL-COPY_<Konkurrent>.json hat Schritt 7.3 nichts zu
            # uebersetzen -- das ist der haeufigste Grund fuer eine Lieferung
            # ohne Ad-Copy.
            b["arbeit"].append("quell_copy_fehlt")
    else:
        b["quelle"] = None

    lief = lieferung_finden(z["produkt"], tagesordner_je_markt.get(z["markt"], []))
    if not lief:
        b["lieferung"] = None
        if quell_bilder:
            b["ergebnis"] = ("NOCH NIE GELIEFERT -- %d Quellbilder liegen bereit"
                             % len(quell_bilder))
            b["arbeit"].append("alle_ads_rendern")
            b["fehlende_ads"] = list(range(1, len(quell_bilder) + 1))
        else:
            b["ergebnis"] = ("keine Lieferung und keine Quelle -- erst Schritt 2.0"
                             if quelle is not None else
                             "weder Quelle noch Lieferung -- nichts zu tun")
            if quelle is not None:
                b["arbeit"].append("originale_holen")
        return b

    b["lieferung"] = {"name": lief["name"], "id": lief["id"]}
    geliefert = check_ad_copy.gelieferte_nummern(lief["id"], z["produkt"], z["markt"])
    b["gelieferte_ads"] = sorted(geliefert)
    if quell_bilder:
        soll = len(quell_bilder)
        if len(geliefert) < soll:
            # Erst zaehlen, was wirklich verschiedene Motive sind -- sonst meldet
            # jede Zeile mit optischen Dubletten ewig fehlende Ads.
            soll, dubl = motive(quelle["id"], quell_bilder, ohne_hash)
            b["quell_motive"] = soll
            if dubl:
                b["quell_dubletten"] = dubl
        fehlt = sorted(set(range(1, soll + 1)) - geliefert)
        b["fehlende_ads"] = fehlt
        if fehlt:
            b["arbeit"].append("ads_nachrendern")
        qc = quellcopy_lesen(quelle["id"], quell_dateien)
        if qc and qc.get("anzahl") is not None and qc["anzahl"] != soll:
            b["quell_copy_anzahl"] = qc["anzahl"]
            b["arbeit"].append("quell_copy_passt_nicht")
        # Eine QUELL-COPY-Datei kann die richtige ANZAHL haben und trotzdem
        # Ads schulden: `ohne_copy` nennt die Ads, deren Abruf gescheitert ist.
        # Bis zum 2026-12-30 hat das niemand ausgewertet -- und genau das ist
        # die Ursache der sechs kaputten ZA-Lieferungen vom 27./28.12.2026
        # (CLAUDE.md 2i). Die Zahl in `anzahl` zaehlt nur die Copies, die
        # ankamen, nie die, die fehlen.
        if qc:
            offen = list(qc.get("ad_ids_ohne_copy")
                         or [o.get("ad_id") for o in (qc.get("ohne_copy") or [])
                             if o.get("ad_id")])
            # Eine Ad, deren Bild nur als optische Dublette uebersprungen wurde,
            # schuldet keine Copy -- sie hat keine eigene Nummer.
            dub_ids = {d.get("ad_id") for d in (qc.get("dubletten_uebersprungen") or [])}
            mit = set()
            for v in (qc.get("copies") or {}).values():
                if isinstance(v, dict) and (v.get("primary_text") or "").strip():
                    mit.add(v.get("ad_id"))
            offen = [i for i in offen if i not in mit and i not in dub_ids]
            if offen:
                b["quell_copy_ohne_copy"] = offen
                b["arbeit"].append("quell_copy_unvollstaendig")

    dateien = gdrive.listing(lief["id"])
    if not any("produktbild" in f["name"].lower() for f in dateien):
        b["arbeit"].append("produktbild_fehlt")

    try:
        copy_erg, copy_rc = check_ad_copy.pruefe(lief["id"], z["produkt"], z["markt"])
        b["ad_copy"] = {
            "ok": copy_erg.get("ok"),
            "art": (copy_erg.get("quelle") or {}).get("art"),
            "fehlende_ads": copy_erg.get("fehlende_ads"),
            "doppelt": [d["nummer"] for d in copy_erg.get("doppelt_abgedeckt", [])],
            "leere_zellen": len(copy_erg.get("leere_zellen") or []),
        }
        alt = lief["name"][:10] < AD_COPY_REGEL_AB
        if copy_rc == 2:
            b["arbeit"].append("ad_copy_alt_fehlt" if alt else "ad_copy_fehlt_ganz")
        elif copy_rc != 0:
            b["arbeit"].append("ad_copy_alt_luecke" if alt
                               else "ad_copy_unvollstaendig")
        # Eine CSV ist KEINE Tabelle. CLAUDE.md 2c verlangt eine Google-Tabelle
        # im Lieferordner; die CSV ist nur der Notausgang, weil der
        # Service-Account kein Drive-Kontingent hat und selbst keine Datei
        # anlegen kann. Bis zum 2026-12-30 ging eine CSV-Lieferung mit Exit 0
        # durch und fiel nie wieder auf -- das ist Jeannines Punkt "teilweise
        # haben wir gar keine Tabelle mit Ad-Copies". Sie zaehlt nicht als
        # fehlende Copy (die Daten sind ja da), aber sie bleibt sichtbar.
        if (copy_erg.get("quelle") or {}).get("art") == "csv" and not alt:
            b["arbeit"].append("ad_copy_nur_csv")
    except SystemExit as e:                                      # noqa: BLE001
        b["ad_copy"] = {"fehler": str(e)[:200]}
        b["arbeit"].append("ad_copy_nicht_pruefbar")

    b["ergebnis"] = "vollstaendig" if not b["arbeit"] else ", ".join(b["arbeit"])
    return b


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--markt")
    ap.add_argument("--kurz", action="store_true")
    ap.add_argument("--ohne-hash", action="store_true",
                    help="optische Dublettenpruefung ueberspringen (schneller, ungenauer)")
    ap.add_argument("-h", "--help", action="store_true")
    a = ap.parse_args()
    if a.help:
        raise SystemExit(__doc__)

    c = cfg()
    sperre = gesperrt(c)
    originale = _ordner_index(c["drive"]["originale_folder_id"])
    tagesordner = {}
    for markt, fid in (c["drive"].get("translated_ads_subfolders") or {}).items():
        if a.markt and markt.upper() != a.markt.upper():
            continue
        tagesordner[markt] = _ordner_index(fid)

    zeilen = funnel_zeilen(c, a.markt)
    raus, offen = [], 0
    for z in zeilen:
        if z["produkt"].strip().lower() in sperre:
            continue
        if z["markt"] not in tagesordner:
            continue
        b = eine_zeile(z, originale, tagesordner, a.ohne_hash)
        echt = [x for x in b.get("arbeit", [])
                if not x.startswith("ad_copy_alt") and x != "ad_copy_nur_csv"]
        b["arbeit_echt"] = echt
        if echt:
            offen += 1
        if a.kurz and not echt:
            continue
        raus.append(b)

    print(json.dumps({"geprueft": len(zeilen), "mit_arbeit": offen,
                      "zeilen": raus}, ensure_ascii=False, indent=1))
    print("offene_ads: %d Zeile(n) geprueft, %d mit Arbeit." % (len(zeilen), offen),
          file=sys.stderr)
    for b in raus:
        if b.get("arbeit_echt"):
            print("  %s!%s %-14s %s" % (b["markt"], b["zeile"], b["produkt"],
                                        b["ergebnis"]), file=sys.stderr)
    sys.exit(1 if offen else 0)


if __name__ == "__main__":
    main()
