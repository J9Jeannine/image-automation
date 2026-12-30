#!/usr/bin/env python3
"""Prueft EINEN Lieferordner auf die drei Luecken, die 2026-12-30 reihenweise
aufgefallen sind, und die keiner der bestehenden Pruefer gefunden hat:

  1. Ad-Copy liegt nur als CSV (oder gar nicht) statt als Google-Tabelle.
     Grund: der Service-Account hat kein Drive-Kontingent und legt deshalb
     ersatzweise eine CSV an (ad_copy_sheet.py Exit 3). Das ist im Bericht
     sichtbar, aber niemand hat es je nachgezogen -- Jeannine sah ueberall
     eine Textwand statt einer Tabelle.
  2. Die Tabelle deckt nicht jede Ad ab: eine Ad-Nummer ohne Zeile oder eine
     Zeile mit leerem Primary Text. So standen Senselle ZA AD 9 und AD 10
     tagelang leer.
  3. Bild-Dubletten im Lieferordner: mehrere Ad-Nummern auf byteweise
     derselben Datei. Belegt bei Prostora ZA -- AD 1, 2 und 6 waren dieselbe
     Datei (MD5 2ea57e83...).

Exit 0 = nichts zu tun. Exit 1 = Befunde (werden einzeln genannt).
Exit 2 = Ordner nicht lesbar.

  python3 scripts/check_lieferordner.py <ordner_id> [<ordner_id> ...]
  python3 scripts/check_lieferordner.py --markt ZA        # alle Lieferordner des Markts
"""
import hashlib, json, os, re, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))
import gdrive, gsheets, gauth

UEBERSPRINGEN = re.compile(r"^(ALT|VERWORFEN|DUBLETTE|TMP|_)", re.I)
NUMMER = re.compile(r"(\d+b?)[_ ]")


def ad_nummer(name):
    m = NUMMER.match(name)
    return m.group(1) if m else None


def inhalt(folder_id):
    bilder, tabelle, csv_datei, produktbild = {}, None, None, False
    for f in gdrive.listing(folder_id):
        name, mime = f["name"], f.get("mimeType", "")
        if UEBERSPRINGEN.match(name):
            continue
        if "produktbild" in name.lower():
            produktbild = True
            continue
        if mime.startswith("image/"):
            nr = ad_nummer(name)
            if nr:
                bilder[nr] = f
        elif mime == "application/vnd.google-apps.spreadsheet" and "AD-COPY" in name.upper():
            tabelle = f
        elif "AD-COPY" in name.upper() and (name.upper().endswith(".CSV")
              or mime.endswith("spreadsheetml.sheet")):
            csv_datei = f
    return bilder, tabelle, csv_datei, produktbild


def pruefe(folder_id, tok, mit_md5=True):
    try:
        bilder, tabelle, csv_datei, produktbild = inhalt(folder_id)
    except BaseException as e:
        return 2, ["Ordner nicht lesbar: %s" % str(e)[:80]], 0
    if not bilder and not tabelle and not csv_datei:
        return 0, [], 0

    befunde = []
    abgedeckt = set()
    if tabelle:
        try:
            werte = gsheets.values(tok, tabelle["id"], "A1:I200")
            for zeile in werte[1:]:
                zeile = list(zeile) + [""] * (9 - len(zeile))
                marken = re.findall(r"\d+b?", zeile[0])
                if not zeile[1].strip():
                    befunde.append("Zeile %r hat keinen Primary Text" % (zeile[0] or "?"))
                else:
                    abgedeckt |= set(marken)
        except BaseException as e:
            befunde.append("Tabelle nicht lesbar: %s" % str(e)[:80])
        fehlt = sorted(set(bilder) - abgedeckt,
                       key=lambda x: (int(re.sub(r"\D", "", x)), x))
        if fehlt:
            befunde.append("Ad-Copy fehlt fuer AD " + ", ".join(fehlt))
    elif csv_datei:
        befunde.append("Ad-Copy liegt nur als CSV (%s), nicht als Google-Tabelle. "
                       "Eine leere Tabelle 'AD-COPY <Produkt> <Markt>' in den Ordner "
                       "legen, dann fuellt ad_copy_sheet.py sie." % csv_datei["name"])
    else:
        befunde.append("Keine Ad-Copy im Ordner")

    if bilder and not produktbild:
        befunde.append("Kein Produktfoto im Ordner")

    if mit_md5 and len(bilder) > 1:
        tmp = tempfile.mkdtemp()
        summen = {}
        for nr, f in bilder.items():
            p = os.path.join(tmp, nr + ".img")
            try:
                gdrive.get(f["id"], p)
                summen.setdefault(hashlib.md5(open(p, "rb").read()).hexdigest(), []).append(nr)
            except BaseException:
                pass
            finally:
                if os.path.exists(p):
                    os.remove(p)
        for md5, nrs in summen.items():
            if len(nrs) > 1:
                befunde.append("Bild-Dublette: AD %s sind dieselbe Datei (MD5 %s)"
                               % (", ".join(sorted(nrs, key=lambda x: int(re.sub(r"\D", "", x)))), md5[:10]))
        os.rmdir(tmp) if not os.listdir(tmp) else None

    return (1 if befunde else 0), befunde, len(bilder)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    tok, _ = gauth.get_token(gsheets.RO)
    ziele = []
    if args[0] == "--markt":
        markt = args[1]
        wurzel = json.load(open(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config", "automation.config.json")))["drive"]["translated_ads_subfolders"][markt]
        for d in sorted(gdrive.children(wurzel), key=lambda x: x["name"]):
            if d["name"].startswith("_"):
                continue
            ziele.append((d["name"], d["id"]))
            for s in sorted(gdrive.children(d["id"]), key=lambda x: x["name"]):
                ziele.append(("%s/%s" % (d["name"], s["name"]), s["id"]))
    else:
        ziele = [(fid, fid) for fid in args]

    schlimmster, alle = 0, []
    for name, fid in ziele:
        code, befunde, anzahl = pruefe(fid, tok)
        schlimmster = max(schlimmster, code)
        if befunde:
            alle.append({"ordner": name, "id": fid, "bilder": anzahl, "befunde": befunde})
            print("%-56s %3d Bilder" % (name[:56], anzahl))
            for b in befunde:
                print("        - " + b)
    if not alle:
        print("OK -- alle %d geprueften Ordner vollstaendig." % len(ziele))
    else:
        print("\n%d von %d Ordnern unvollstaendig." % (len(alle), len(ziele)))
    return schlimmster


if __name__ == "__main__":
    sys.exit(main())
