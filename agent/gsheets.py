#!/usr/bin/env python3
"""Sheet-Helfer fuer den Konkurrenz-Bild-Import.

Zwei Quellen, nie vermischen:
  J9 Success Sheet, Tab Blad1 -- A Konkurrenzname, B Konkurrenz-URL,
                                C Ad-Library-Links, D "In sheet"
  Funnel Sheet, Markt-Tabs    -- C Konkurrenzname, D Konkurrenz-URL,
                                G unser Produktname, M Ad-Link/Drive-Link

CLI:
  python3 agent/gsheets.py j9-new [baseline]   -> neue J9-Zeilen (Standard-Baseline 223)
  python3 agent/gsheets.py funnel              -> alle Funnel-Zeilen der Markt-Tabs
  python3 agent/gsheets.py write-m <tab> <zeile> <ordner_id> <beschriftung>
"""
import json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gauth

J9 = "1WPH4WUGJ8O1GqGOhtydJ4lt2Lind5TqO2TwGF8U2Epo"
FUNNEL = "1SkD7jrC-othtbwTYyz1VCK1HPIkEKHxc_hSAvRp2iL8"

# Rectafix (J9 Zeile 223) wurde am 2026-12-06 von Hand verarbeitet. Alles davor
# wird bewusst NICHT nachgeholt -- Vorgabe von Jeannine: nur neue Produkte.
BASELINE = 223

RO = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
RW = ["https://www.googleapis.com/auth/spreadsheets"]
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tabs():
    with open(os.path.join(REPO, "config", "automation.config.json")) as f:
        return json.load(f)["sheet"]["tabs"]


def norm(u):
    """URLs vergleichbar machen: Schema, www, Query, Fragment und / am Ende weg."""
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    u = u.split("#", 1)[0].split("?", 1)[0]
    return u.rstrip("/")


def a1(tab, span):
    """Tab-Namen immer quoten -- 'NL/BE new' enthaelt einen Schraegstrich."""
    return "'%s'!%s" % (tab.replace("'", "''"), span)


def values(tok, sheet, rng):
    u = ("https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
         % (sheet, urllib.parse.quote(rng, safe="")))
    s, r = gauth.api(tok, u)
    if not isinstance(r, dict):
        raise SystemExit("Sheets-API antwortete %s auf %s: %s" % (s, rng, str(r)[:300]))
    return r.get("values", [])


def j9_new(baseline=BASELINE):
    tok, _ = gauth.get_token(RO)
    rows = values(tok, J9, a1("Blad1", "A1:D1000"))
    out = []
    for i, row in enumerate(rows, start=1):
        if i <= int(baseline):
            continue
        row = row + [""] * (4 - len(row))
        name, urls, links, insheet = row[:4]
        ids = []
        for m in re.finditer(r"[?&]id=(\d+)", links or ""):
            if m.group(1) not in ids:          # J9 enthaelt gelegentlich Dubletten
                ids.append(m.group(1))
        if not (name or "").strip() and not ids:
            continue
        out.append({
            "row": i,
            "competitor": (name or "").strip(),
            "urls": [u.strip() for u in (urls or "").split("\n") if u.strip()],
            "ad_ids": ids,
            "in_sheet": (insheet or "").strip(),
        })
    return out


def funnel():
    tok, _ = gauth.get_token(RO)
    out = []
    for tab in tabs():
        rows = values(tok, FUNNEL, a1(tab, "A1:M1000"))
        for i, row in enumerate(rows, start=1):
            row = row + [""] * (13 - len(row))
            if not (row[2] or "").strip():
                continue
            out.append({
                "tab": tab, "row": i,
                "competitor": (row[2] or "").strip(),
                "competitor_url": (row[3] or "").strip(),
                "our_name": (row[6] or "").strip(),
                "m_filled": bool((row[12] or "").strip()),
            })
    return out


def write_m(tab, row, folder_id, label):
    """Spalte M im Format der Zeilen darueber: ein HYPERLINK, Anzeigetext = Name."""
    tok, _ = gauth.get_token(RW)
    if '"' in label:
        raise SystemExit("Anfuehrungszeichen im Namen -- Formel waere kaputt")
    formula = ('=HYPERLINK("https://drive.google.com/drive/folders/%s";"%s")'
               % (folder_id, label))
    rng = a1(tab, "M%s" % row)
    u = ("https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
         "?valueInputOption=USER_ENTERED"
         % (FUNNEL, urllib.parse.quote(rng, safe="")))
    s, r = gauth.api(tok, u, "PUT", {"values": [[formula]]})
    return {"status": s, "range": r.get("updatedRange"), "formula": formula}


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    out = {"j9-new": j9_new, "funnel": funnel, "write-m": write_m}[cmd](*args)
    print(json.dumps(out, ensure_ascii=False, indent=2))
