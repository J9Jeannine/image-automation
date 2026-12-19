#!/usr/bin/env python3
"""Sheet-Helfer fuer den Konkurrenz-Bild-Import.

Zwei Quellen, nie vermischen:
  J9 Success Sheet, Tab Blad1 -- A Konkurrenzname, B Konkurrenz-URL,
                                C Ad-Library-Links, D "In sheet"
  Funnel Sheet, Markt-Tabs    -- C Konkurrenzname, D Konkurrenz-URL,
                                G unser Produktname,
                                Ad-Link/Drive-Link: M -- aber im ZA-Tab N
                                (ZA hat eine Spalte mehr, siehe ad_links_column)

CLI:
  python3 agent/gsheets.py j9-new [baseline]   -> neue J9-Zeilen (Standard-Baseline 223)
  python3 agent/gsheets.py funnel              -> alle Funnel-Zeilen der Markt-Tabs
  python3 agent/gsheets.py write-m <tab> <zeile> <ordner_id> <beschriftung>
"""
import json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gauth
import afterlib

J9 = "1WPH4WUGJ8O1GqGOhtydJ4lt2Lind5TqO2TwGF8U2Epo"
FUNNEL = "1SkD7jrC-othtbwTYyz1VCK1HPIkEKHxc_hSAvRp2iL8"

# Rectafix (J9 Zeile 223) wurde am 2026-12-06 von Hand verarbeitet. Alles davor
# wird bewusst NICHT nachgeholt -- Vorgabe von Jeannine: nur neue Produkte.
BASELINE = 223

RO = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
RW = ["https://www.googleapis.com/auth/spreadsheets"]
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cfg():
    with open(os.path.join(REPO, "config", "automation.config.json")) as f:
        return json.load(f)["sheet"]


def tabs():
    return _cfg()["tabs"]


def zuruf_zeilen():
    """J9-Zeilen UNTER der Baseline, die Jeannine ausdruecklich nachgezogen haben will.

    Vorgabe von Jeannine am 2026-12-19, zu J9 209 "clear glasses": *"hier sind die
    Links fuer clearglasses, die ins Sheet. Muessen, wenn du den naechsten Lauf
    machst, die Agenten muessen die eintragen."*

    Die BASELINE bleibt, wie sie ist -- "Ad-Link-Spalte ist leer" waeren 123 Zeilen
    mit rund 900 Ad-IDs, und genau das hat Jeannine am 2026-12-07 abgelehnt. Eine
    einzelne alte Zeile auf Zuruf ist etwas anderes: sie steht hier namentlich drin,
    wird mit dem Branch ausgecheckt und gilt damit in jeder Trigger-Session. Dasselbe
    Muster wie der Opt-in in CLAUDE.md 4c.

    Eine Zeile bleibt hier stehen, nachdem sie importiert ist. Sie kostet dann nichts
    mehr: `offen()` nimmt sie zwar mit, aber `import_originale.py` laedt nur, was im
    Ordner fehlt, und meldet sonst "vollstaendig -- nichts abgerufen".
    """
    return {int(x) for x in (_cfg().get("import_zusatz_j9_zeilen") or [])}


def import_tabs():
    """Die Tabs, in die der Import schreiben darf -- NICHT alle aus sheet.tabs.

    Vorgabe von Jeannine: importiert wird nur in die Markt-Tabs, die im Funnel Sheet
    VOR dem Tab "Winning Products" stehen. Am 2026-12-07 ausgelesen sind das genau
    FI (Position 0) und ZA (1); "Winning Products" steht auf 2, danach kommen
    "NL/BE new", FRCA, SE, UK, NLBE, "Relaunch Jan", "Black Friday", Iterations.
    SE und UK werden also nie importiert.

    sheet.tabs ist eine andere Liste: die der BILD-Routine (Uebersetzen), die weiterhin
    FI, FRCA, ZA und "NL/BE new" umfasst. Die beiden nicht angleichen.
    """
    c = _cfg()
    it = c.get("import_tabs")
    if not it:
        raise SystemExit("sheet.import_tabs fehlt in config/automation.config.json. "
                         "Nicht auf sheet.tabs ausweichen -- das sind mehr Tabs.")
    fehlt = [t for t in it if t not in c["tabs"]]
    if fehlt:
        raise SystemExit("import_tabs nennt Tabs ohne Eintrag in sheet.tabs: %s" % fehlt)
    return it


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
        # Spalte C enthaelt zwei Linkarten: Facebook-Ad-Library (?id=<ziffern>)
        # und seit Dezember 2026 auch AfterLib (app.afterlib.com/ads/<uuid>).
        # Beide sind richtig. afterlib.ad_ids() loest die AfterLib-Links ueber
        # config/afterlib_map.json in Facebook-IDs auf und behaelt dabei die
        # Reihenfolge der Zelle -- danach ist alles eine gewoehnliche Ad-ID und
        # die bestehende Routine aendert sich nicht. Was die Map nicht kennt,
        # kommt als afterlib_unresolved heraus und wird NICHT verschwiegen.
        ids, unresolved = afterlib.ad_ids(links)
        if not (name or "").strip() and not ids and not unresolved:
            continue
        out.append({
            "row": i,
            "competitor": (name or "").strip(),
            "urls": [u.strip() for u in (urls or "").split("\n") if u.strip()],
            "ad_ids": ids,
            "afterlib_unresolved": unresolved,
            "in_sheet": (insheet or "").strip(),
        })
    return out


def ad_links_column(tab):
    """Spalte der Ad-Links fuer DIESEN Tab.

    Nicht fest "M": der ZA-Tab hat eine Spalte mehr (K = "SKU/ EUR Price") und fuehrt
    die Ad-Links deshalb in N. Wer hier M annimmt, findet in ZA nie einen Link.
    Verbindlich ist sheet.tabs.<tab>.ad_links_column in der Config.
    """
    t = tabs().get(tab, {})
    col = (t.get("ad_links_column") or "").strip().upper()
    if not col:
        raise SystemExit(
            "Tab %r hat kein ad_links_column in config/automation.config.json. "
            "Spalte nicht raten -- Header-Zeile pruefen und eintragen." % tab)
    return col


def funnel():
    """Funnel-Zeilen fuer den IMPORT -- nur die Tabs vor "Winning Products"."""
    tok, _ = gauth.get_token(RO)
    out = []
    for tab in import_tabs():
        col = ad_links_column(tab)
        last = max("M", col)                      # bis mindestens Spalte M lesen
        rows = values(tok, FUNNEL, a1(tab, "A1:%s1000" % last))
        width = ord(last) - 64
        idx = ord(col) - 65
        for i, row in enumerate(rows, start=1):
            row = row + [""] * (width - len(row))
            if not (row[2] or "").strip():
                continue
            out.append({
                "tab": tab, "row": i,
                "competitor": (row[2] or "").strip(),
                "competitor_url": (row[3] or "").strip(),
                "our_name": (row[6] or "").strip(),
                "ad_links_column": col,
                "ad_links_filled": bool((row[idx] or "").strip()),
            })
    return out


def _kandidaten(z, fu):
    """Funnel-Zeilen, die zu dieser J9-Zeile passen koennten.

    Erst ueber die Ziel-URL, die eindeutig ist; findet das nichts, ueber den
    Konkurrenznamen. Gibt die Liste zurueck, NICHT einen Treffer: ob zugeordnet
    werden darf, entscheidet der Aufrufer. Bei 0 oder >1 wird nie geraten.
    """
    kand = [f for f in fu
            if any(norm(u) == norm(f["competitor_url"]) for u in z["urls"])]
    if not kand:
        kand = [f for f in fu
                if f["competitor"].lower() == z["competitor"].lower()]
    return kand


def uebersprungen():
    """Neue J9-Zeilen, die NICHT auf die Arbeitsliste kommen -- mit Grund.

    Vorgabe von Jeannine am 2026-12-08, nachdem drei Produkte spurlos
    verschwunden waren: "dass alles was vor der Routine laufen soll auch davor
    laeuft, und jedes Mal funktioniert und nicht einfach so nicht."

    `offen()` laesst eine Zeile liegen, wenn sie keine Ad-Links hat oder wenn sie
    keiner oder mehreren Funnel-Zeilen entspricht. Beides ist richtig -- raten
    waere schlimmer. Falsch war nur, dass es niemand erfuhr: am 2026-12-08 sind
    J9 224, 225 und 228 so aus der Arbeitsliste gefallen, ohne eine Meldung.

    Diese Funktion aendert an `offen()` nichts. Sie sagt bloss, was dort fehlt
    und warum, damit der Lauf es in den Bericht schreiben kann.

    Gruende:
      keine_ad_links    -- Spalte C hat weder Facebook- noch AfterLib-Link.
      keine_funnel_zeile-- kein Funnel-Eintrag passt (weder URL noch Name).
      mehrere_funnel_zeilen -- mehr als einer passt; welcher, steht in `kandidaten`.
    """
    fu = funnel()
    raus = []
    for z in j9_new():                      # nur Zeilen > BASELINE
        if not z["ad_ids"] and not z["afterlib_unresolved"]:
            raus.append({"j9_row": z["row"], "competitor": z["competitor"],
                         "grund": "keine_ad_links",
                         "hinweis": "J9 Spalte C enthaelt keinen Ad-Link."})
            continue
        kand = _kandidaten(z, fu)
        if len(kand) == 1:
            continue                        # die steht in offen()
        if not kand:
            raus.append({
                "j9_row": z["row"], "competitor": z["competitor"],
                "urls": z["urls"], "grund": "keine_funnel_zeile",
                "hinweis": "Kein Funnel-Eintrag passt -- weder ueber die Ziel-URL "
                           "noch ueber den Konkurrenznamen. Jeannine muss sagen, "
                           "zu welchem Produkt die Zeile gehoert."})
        else:
            raus.append({
                "j9_row": z["row"], "competitor": z["competitor"],
                "urls": z["urls"], "grund": "mehrere_funnel_zeilen",
                "kandidaten": ["%s!%s (%s)" % (k["tab"], k["row"], k["our_name"])
                               for k in kand],
                "hinweis": "Mehr als ein Funnel-Eintrag passt. Nie raten -- "
                           "Jeannine muss sagen, welcher gemeint ist."})
    return raus


def offen(originale_id=None):
    """Was der Import noch zu tun hat -- ohne dass Jeannine es sagen muss.

    Vorgabe von Jeannine am 2026-12-07: "fix es so dass die ads immer da rein gepackt
    werden und ich das nicht jedes Mal sagen muss."

    Eine Zeile kommt auf die Liste, wenn sie Ad-Links hat, eindeutig einer Zeile in
    einem Import-Tab zugeordnet ist, und DANN eins von beidem gilt:

      (a) NEU -- J9-Zeile > BASELINE. Das ist der Normalfall fuer neue Produkte.
      (b) UNVOLLSTAENDIG -- es gibt schon einen Originale-Ordner "<Konkurrent> - <Name>",
          aber er hat weniger Bilder als die Zeile verschiedene Ad-IDs hat. Das ist der
          Fall, wenn Jeannine bei einem Produkt Links NACHTRAEGT.

    Warum nicht einfach "Ad-Link-Spalte ist leer": gemessen am 2026-12-07 waeren das
    123 Zeilen mit rund 900 Ad-IDs -- die ganze Historie. Die hat Jeannine von Hand
    gemacht, und sie hat ausdruecklich gesagt, dass nichts nachgeladen werden soll.
    Mit (b) wird dagegen jedes Produkt, das die Routine einmal angefasst hat, ab dann
    von allein nachgezogen.

    Gibt pro Eintrag alles zurueck, was der Import braucht: Tab, Zeile, Konkurrent,
    unser Name, die Ad-IDs, den Ordnernamen und -- falls vorhanden -- die Ordner-ID und
    was darin schon liegt.
    """
    if originale_id is None:
        with open(os.path.join(REPO, "config", "automation.config.json")) as f:
            originale_id = json.load(f)["drive"].get("originale_folder_id")
    if not originale_id:
        raise SystemExit("drive.originale_folder_id fehlt in der Config.")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gdrive

    fu = funnel()
    out = []
    for z in j9_new(baseline=0):          # alle Zeilen, gefiltert wird unten
        # Eine Zeile mit NUR unaufgeloesten AfterLib-Links faellt hier NICHT
        # heraus. Sonst verschwindet sie lautlos aus der Arbeitsliste -- genau
        # so sind am 2026-12-08 die J9-Zeilen 225 bis 228 unbemerkt liegen
        # geblieben. Sie kommt mit auf die Liste, und der Lauf meldet sie.
        if not z["ad_ids"] and not z["afterlib_unresolved"]:
            continue
        kand = _kandidaten(z, fu)
        if len(kand) != 1:                 # nie raten -- das macht der zeilen-matcher
            continue
        f = kand[0]
        konkurrent = z["competitor"] or f["competitor"]
        # Spalte G (unser Produktname) kann leer sein -- dann ist der Name noch
        # nicht entschieden. Frueher wurde daraus "silvaya - " mit haengendem
        # Trennstrich, und weil der Ordner GENAU ueber diesen Namen gesucht wird,
        # haette der naechste Lauf nach "silvaya - Silvelle" gesucht, ihn nicht
        # gefunden und einen ZWEITEN Ordner angelegt -- derselbe Schaden wie am
        # 2026-08-28 mit Dermaflex/dernaflex2. Deshalb heisst der Ordner bis zur
        # Benennung nur "<Konkurrent>", und sobald Spalte G gefuellt ist, wird er
        # umbenannt statt verdoppelt (scripts/import_originale.py).
        braucht_produktnamen = not (f["our_name"] or "").strip()
        if braucht_produktnamen:
            ordner_name = konkurrent
            vorhanden = gdrive.find(originale_id, ordner_name)
        else:
            ordner_name = "%s - %s" % (konkurrent, f["our_name"])
            vorhanden = gdrive.find(originale_id, ordner_name)
            if not vorhanden:
                # Ein Ordner, der vor der Benennung angelegt wurde, heisst noch
                # "<Konkurrent>". Den uebernehmen und umbenennen, nicht daneben
                # einen zweiten anlegen.
                vorhanden = gdrive.find(originale_id, konkurrent)
        bilder = []
        if vorhanden:
            bilder = [x for x in gdrive.listing(vorhanden["id"])
                      if x.get("mimeType", "").startswith("image/")]
        neu = z["row"] > BASELINE
        zuruf = z["row"] in zuruf_zeilen()
        unvollstaendig = (bool(vorhanden)
                          and len(bilder) < len(z["ad_ids"]) + len(z["afterlib_unresolved"]))
        if not (neu or zuruf or unvollstaendig):
            continue
        out.append({
            "j9_row": z["row"], "competitor": z["competitor"],
            "tab": f["tab"], "funnel_row": f["row"], "our_name": f["our_name"],
            "ad_ids": z["ad_ids"],
            # soll zaehlt die unaufgeloesten mit: sonst meldet
            # check_completeness.py "vollstaendig", obwohl Ads fehlen.
            "soll": len(z["ad_ids"]) + len(z["afterlib_unresolved"]),
            "afterlib_unresolved": z["afterlib_unresolved"],
            "ordner_name": ordner_name,
            "braucht_produktnamen": braucht_produktnamen,
            "ordner_id": vorhanden["id"] if vorhanden else None,
            "bilder_vorhanden": len(bilder),
            "ad_links_column": f["ad_links_column"],
            "ad_links_filled": f["ad_links_filled"],
            "grund": "neu" if neu else ("zuruf" if zuruf else "unvollstaendig"),
        })
    return out


def write_m(tab, row, folder_id, label):
    """Ad-Link-Spalte dieses Tabs im Format der Zeilen darueber: ein HYPERLINK.

    Spalte kommt aus ad_links_column(tab) -- in ZA ist das N, nicht M.
    Geschrieben wird nur in die Import-Tabs; ein anderer Tab wird abgewiesen.
    """
    if tab not in import_tabs():
        raise SystemExit(
            "Tab %r ist kein Import-Tab. Erlaubt sind nur %s -- die Tabs vor "
            "'Winning Products'. Vorgabe von Jeannine; siehe sheet.import_tabs_regel."
            % (tab, import_tabs()))
    tok, _ = gauth.get_token(RW)
    if '"' in label:
        raise SystemExit("Anfuehrungszeichen im Namen -- Formel waere kaputt")
    formula = ('=HYPERLINK("https://drive.google.com/drive/folders/%s";"%s")'
               % (folder_id, label))
    rng = a1(tab, "%s%s" % (ad_links_column(tab), row))
    u = ("https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s"
         "?valueInputOption=USER_ENTERED"
         % (FUNNEL, urllib.parse.quote(rng, safe="")))
    s, r = gauth.api(tok, u, "PUT", {"values": [[formula]]})
    return {"status": s, "range": r.get("updatedRange"), "formula": formula}


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    out = {"j9-new": j9_new, "funnel": funnel, "write-m": write_m,
           "offen": offen, "uebersprungen": uebersprungen}[cmd](*args)
    print(json.dumps(out, ensure_ascii=False, indent=2))
