#!/usr/bin/env python3
"""Schritt 2.0 als EIN Kommando: Links aus dem J9 Success Sheet -> comp-Bilder in Drive.

    python3 scripts/import_originale.py                 # alles, was offen ist
    python3 scripts/import_originale.py --j9 229         # nur diese J9-Zeile(n)
    python3 scripts/import_originale.py --trocken        # nur zeigen, nichts schreiben

Warum es diese Datei gibt
-------------------------
Vorgabe von Jeannine am 2026-12-09, woertlich:

    "siehst du dass wenn die routine startet dass dann davor die agenten laufen
    sollen die die links aus dem j9 success sheet nehmen sollen und die bilder im
    drive ordner speichern sollen als comp bilder? wieso wurde das nicht gemacht,
    wo ist der haken"

Der Haken war: **Schritt 2.0 stand nur als Prosa in docs/workflow.md.** Acht
Einzelschritte -- Arbeitsliste holen, gegenpruefen, Bilder holen, Ordner anlegen,
hochladen, Quell-Copy schreiben, nachzaehlen, Ad-Link-Spalte fuellen -- die jeder
Lauf selbst in der richtigen Reihenfolge zusammensetzen musste. Genau dieselbe Lage
wie bei der Zeilen-Sperre (CLAUDE.md 3) und der Vollstaendigkeitspruefung
(CLAUDE.md 2b), bevor es dafuer Skripte gab: eine Regel, die jeder Lauf von Hand
befolgen soll, befolgt irgendwann keiner -- oder bricht beim ersten Sonderfall ab.

Ab jetzt ist es ein Aufruf. Was dieses Skript selbst absichert:

* **Leere Spalte G blockiert nicht mehr.** Ist unser Produktname noch nicht
  entschieden, heisst der Ordner nur "<Konkurrent>" und die Bilder landen trotzdem
  darin. Sobald Spalte G gefuellt ist, wird der Ordner **umbenannt** auf
  "<Konkurrent> - <Produktname>", nicht ein zweiter angelegt. Vorher entstand aus
  leerem G der Name "silvaya - " mit haengendem Trennstrich, und weil
  gsheets.offen() den Ordner GENAU ueber diesen Namen sucht, haette der naechste
  Lauf einen zweiten Ordner angelegt und alles erneut hochgeladen -- derselbe
  Schaden wie am 2026-08-28 mit Dermaflex/dernaflex2.
* **Es laedt nichts zweimal hoch.** Liegt "<n>_<Konkurrent>_comp.jpg" schon im
  Ordner, wird die Nummer uebersprungen. Von Jeannine geloeschte Quellbilder
  bleiben geloescht, die Luecke in der Nummerierung ist kein Fehler.
* **MD5-Dedup ueber die ganze Zeile** (CLAUDE.md 3b). Zwei verschiedene fbcdn-URLs
  koennen dasselbe Bild sein -- gemessen am 2026-12-09 an der silvaya-Ad
  2206726813245056.
* **Unaufgeloeste AfterLib-UUIDs sind ein Befund, kein Abbruch.** Die Zeile wird mit
  den bekannten IDs abgearbeitet und die offenen UUIDs stehen im Bericht.
* **Nichts wird geraten.** Eine Zeile ohne eindeutige Funnel-Zuordnung kommt gar
  nicht aus gsheets.offen() heraus.

Keine Higgsfield-Credits, kein Bild wird gerendert. Reines Holen und Ablegen.

Ausgabe: JSON auf stdout. Exit 0 = alle Zeilen vollstaendig, Exit 1 = mindestens
eine Luecke (die Nummern stehen im Bericht), Exit 2 = nichts zu tun.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "agent"))
import bildhash                                                # noqa: E402
import gdrive                                                  # noqa: E402
import gsheets                                                 # noqa: E402

ARBEIT = "/tmp/import_originale"


def config():
    with open(os.path.join(REPO, "config", "automation.config.json")) as f:
        return json.load(f)


def md5(pfad):
    h = hashlib.md5()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def hole_bilder(zielordner, ad_ids):
    """fetch_ads.sh laufen lassen. Exit 1 heisst 'eine ID fehlt', nicht 'kaputt'."""
    os.makedirs(zielordner, exist_ok=True)
    p = subprocess.run(["bash", os.path.join(REPO, "agent", "fetch_ads.sh"),
                        zielordner] + list(ad_ids),
                       capture_output=True, text=True, timeout=3600)
    return {"exit": p.returncode, "ausgabe": (p.stdout or "")[-1500:],
            "fehler": (p.stderr or "")[-600:]}


def bilder_in_reihenfolge(zielordner, ad_ids):
    """Alle geholten Bilder in J9-Reihenfolge, MD5-dedupliziert.

    Gibt eine Liste [{nummer, ad_id, datei, url}] zurueck. Die Nummer ist dieselbe,
    die build_quellcopy.py vergibt -- beide deduplizieren ueber dieselbe Funktion
    `bildhash.gruppen()`, sonst laufen Bildnummer und Copy-Nummer auseinander.

    Seit dem 2026-12-30 wird **optisch** verglichen, nicht nur per MD5: dasselbe
    Motiv kommt von Facebook regelmaessig mit verschiedenen Bytes. In
    `nicora - Hengivra` liegen deshalb 22 Dateien fuer 15 Motive -- und die
    Zaehlung meldete dauerhaft "8 Ads fehlen", die es nie gab.
    """
    gesehen, out, bisher, n = [], [], [], 0
    for i in ad_ids:
        if i not in gesehen:
            gesehen.append(i)
    for i in gesehen:
        erg = os.path.join(zielordner, i + ".json")
        if not os.path.exists(erg):
            continue
        try:
            d = json.load(open(erg))
        except ValueError:
            continue
        for b in d.get("images", []):
            pfad = b.get("file")
            if not pfad or not os.path.exists(pfad):
                continue
            g = bildhash.gruppen(bisher + [pfad])
            if any(x["datei"] == pfad for x in g["dubletten"]):
                continue
            bisher.append(pfad)
            n += 1
            out.append({"nummer": n, "ad_id": i, "datei": pfad, "url": b.get("url")})
    return out


def ordner_sicherstellen(eintrag, originale_id, trocken):
    """Ordner holen, anlegen oder umbenennen -- aber nie einen zweiten anlegen."""
    konkurrent = eintrag["competitor"]
    ziel_name = eintrag["ordner_name"]
    vorhanden_id = eintrag.get("ordner_id")

    if vorhanden_id:
        # gsheets.offen() hat ihn gefunden -- entweder unter dem Zielnamen oder,
        # wenn Spalte G erst jetzt gefuellt ist, noch unter "<Konkurrent>".
        ist = gdrive.find_child(originale_id, ziel_name)
        if ist and ist["id"] == vorhanden_id:
            return {"id": vorhanden_id, "aktion": "vorhanden", "name": ziel_name}
        if trocken:
            return {"id": vorhanden_id, "aktion": "wuerde_umbenennen",
                    "von": konkurrent, "name": ziel_name}
        gdrive.rename(vorhanden_id, ziel_name)
        return {"id": vorhanden_id, "aktion": "umbenannt",
                "von": konkurrent, "name": ziel_name}

    if trocken:
        return {"id": None, "aktion": "wuerde_anlegen", "name": ziel_name}
    r = gdrive.folder(originale_id, ziel_name)
    return {"id": r["id"], "aktion": "angelegt" if r["created"] else "vorhanden",
            "name": ziel_name}


def eine_zeile(eintrag, originale_id, trocken):
    bericht = {
        "j9_row": eintrag["j9_row"], "tab": eintrag["tab"],
        "funnel_row": eintrag["funnel_row"], "competitor": eintrag["competitor"],
        "our_name": eintrag["our_name"] or None,
        "braucht_produktnamen": eintrag.get("braucht_produktnamen", False),
        "soll": eintrag["soll"],
        "soll_laut_sheet": eintrag.get("soll_laut_sheet", eintrag["soll"]),
        "afterlib_unresolved": eintrag["afterlib_unresolved"],
        "nachgereichte_ids": eintrag.get("nachgereichte_ids") or [],
        "hochgeladen": [], "schon_da": [], "fehlgeschlagen": [],
    }
    if eintrag.get("braucht_produktnamen"):
        bericht["hinweis_produktname"] = (
            "Spalte G der Funnel-Zeile ist leer. Der Ordner heisst deshalb nur %r; "
            "sobald der Produktname eingetragen ist, benennt der naechste Lauf ihn "
            "auf '%s - <Produktname>' um und laedt nichts erneut."
            % (eintrag["competitor"], eintrag["competitor"]))
    if eintrag["afterlib_unresolved"]:
        bericht["hinweis_afterlib"] = (
            "%d AfterLib-UUID(s) stehen nicht in config/afterlib_map.json. Die "
            "HAUPT-SESSION loest sie mit mcp__AfterLib__get_ad auf und schreibt sie mit "
            "'python3 agent/afterlib.py add <uuid> <ad_id>' in die Map -- genau so sind "
            "J9 226 und 227 am 2026-12-08 durchgelaufen. Fehlt mcp__AfterLib__* in der "
            "Session: mit ListConnectors nachsehen, NICHT raten. Am 2026-12-09 stand dort "
            "'AfterLib  connected: true  enabledInChat: FALSE' -- der Konnektor ist also "
            "eingerichtet und nur in der Session nicht aktiv, was Jeannine in ihren "
            "claude.ai-Konnektor-Einstellungen umlegt. Die oeffentliche Shared-Ad-Seite "
            "verlangt einen Login und ist kein Ersatz. Bis dahin ist die Zeile mit den "
            "bekannten IDs abgearbeitet."
            % len(eintrag["afterlib_unresolved"]))

    if not eintrag["ad_ids"]:
        bericht["ergebnis"] = "keine aufloesbare Ad-ID -- nichts zu holen"
        return bericht, False

    # Abkuerzung: liegt schon alles da und stimmt der Ordnername, nichts abrufen.
    # Ohne sie wuerde jede als "neu" gefuehrte Zeile bei JEDEM Lauf erneut aus der
    # Werbebibliothek geholt -- fuer J9 226/227 waeren das 12 Abrufe taeglich fuer
    # nichts, und jeder Abruf ist eine Gelegenheit, in den Bot-Schutz zu laufen.
    if (not eintrag.get("nachgereichte_ids")
            and eintrag.get("ordner_id")
            and eintrag["bilder_vorhanden"] >= eintrag["soll"]):
        ord_info = ordner_sicherstellen(eintrag, originale_id, trocken)
        bericht["ordner"] = ord_info
        bericht["schon_da"] = ["%d Bild(er) im Ordner" % eintrag["bilder_vorhanden"]]
        bericht["ergebnis"] = "vollstaendig -- nichts abgerufen"
        if not eintrag["ad_links_filled"] and not trocken and ord_info["id"]:
            try:
                bericht["ad_link_spalte"] = gsheets.write_m(
                    eintrag["tab"], eintrag["funnel_row"], ord_info["id"],
                    eintrag["competitor"])
            except Exception as e:                                 # noqa: BLE001
                bericht["ad_link_spalte"] = {"fehler": str(e)[:300]}
        else:
            bericht["ad_link_spalte"] = "war schon gefuellt oder trocken"
        return bericht, True

    # 1. Bilder holen (gedrosselt, drei Runden -- macht fetch_ads.sh selbst).
    arbeit = os.path.join(ARBEIT, str(eintrag["j9_row"]))
    if trocken:
        bericht["ergebnis"] = "trocken -- nicht geholt"
    else:
        bericht["abruf"] = hole_bilder(arbeit, eintrag["ad_ids"])
    bilder = bilder_in_reihenfolge(arbeit, eintrag["ad_ids"])
    bericht["bilder_geholt"] = len(bilder)

    # 2. Ordner -- anlegen oder umbenennen, nie verdoppeln.
    ord_info = ordner_sicherstellen(eintrag, originale_id, trocken)
    bericht["ordner"] = ord_info
    if not ord_info["id"]:
        bericht["ergebnis"] = "trocken -- kein Ordner angelegt"
        return bericht, False

    # 3. Hochladen, was fehlt. Vorhandenes bleibt unangetastet.
    da = {x["name"] for x in gdrive.listing(ord_info["id"])}
    for b in bilder:
        name = "%d_%s_comp.jpg" % (b["nummer"], eintrag["competitor"])
        if name in da:
            bericht["schon_da"].append(name)
            continue
        if trocken:
            bericht["hochgeladen"].append({"name": name, "trocken": True})
            continue
        try:
            r = gdrive.upload(ord_info["id"], name, b["url"])
            eintrag_up = {"name": name, "id": r.get("id"), "ad_id": b["ad_id"]}
            if r.get("sheet_fehler"):
                eintrag_up["sheet_fehler"] = r["sheet_fehler"]
            bericht["hochgeladen"].append(eintrag_up)
        except SystemExit as e:
            # Haeufigste Ursache: die fbcdn-URL ist abgelaufen (CLAUDE.md 3b, ca.
            # 8 Minuten). Dann hilft nur erneut holen -- nicht still weglassen.
            bericht["fehlgeschlagen"].append({"name": name, "ad_id": b["ad_id"],
                                              "grund": str(e)[:300]})

    # 4. Quell-Copy daneben legen -- Schritt 7.3 braucht sie spaeter.
    if not trocken and bilder:
        qc = os.path.join(arbeit, "quellcopy.json")
        p = subprocess.run([sys.executable, os.path.join(REPO, "agent", "build_quellcopy.py"),
                            arbeit, qc] + list(eintrag["ad_ids"])
                           + ["--konkurrent", eintrag["competitor"]],
                           capture_output=True, text=True, timeout=600)
        bericht["quellcopy_bau"] = (p.stdout or p.stderr or "")[-400:].strip()
        # Exit 3 von build_quellcopy.py heisst: mindestens eine Ad dieser Zeile
        # hat KEINE Copy -- auch nicht ueber die AfterLib-API. Bis zum
        # 2026-12-30 wurde dieser Rueckgabewert hier weggeworfen und die Zeile
        # galt als erledigt; die Ad-Copy-Tabelle deckte danach weniger Ads ab
        # als geliefert wurden (CLAUDE.md 2i). Jetzt ist es ein Befund, der die
        # Zeile als unvollstaendig markiert.
        if p.returncode == 3:
            fehlende = []
            try:
                fehlende = json.load(open(qc)).get("ad_ids_ohne_copy") or []
            except Exception:                                      # noqa: BLE001
                pass
            bericht["quellcopy_unvollstaendig"] = {
                "ad_ids_ohne_copy": fehlende,
                "bericht": ("Die Quell-Copy fehlt fuer %d Ad-ID(s): %s. Die "
                            "Ad-Copy-Tabelle kann diese Ads nicht abdecken. "
                            "Nicht als erledigt melden (CLAUDE.md 2i)."
                            % (len(fehlende), ", ".join(map(str, fehlende)))),
            }
            bericht.setdefault("luecken", []).append("quellcopy_unvollstaendig")
        # Kamen IDs nicht aus dem Sheet, muss das IM ORDNER stehen -- nicht nur im
        # State. Wer spaeter den Ordner oeffnet, sieht sonst 13 Bilder und haelt
        # alle fuer verlinkt. Die Datei reist mit den Bildern, der State nicht.
        if os.path.exists(qc) and eintrag.get("nachgereichte_ids"):
            try:
                qd = json.load(open(qc))
                qd["_herkunft"] = {
                    "aus_dem_sheet": [i for i in eintrag["ad_ids"]
                                      if i not in eintrag["nachgereichte_ids"]],
                    "nachgereicht": eintrag["nachgereichte_ids"],
                    "hinweis": (
                        "Die unter 'nachgereicht' genannten Ad-IDs standen NICHT als "
                        "aufloesbarer Link im J9 Success Sheet. Sie wurden ueber "
                        "--ids hinzugefuegt. Wer diesen Ordner als Quell-Satz "
                        "benutzt, prueft vorher, ob er wirklich gewollt ist."),
                    "soll_laut_sheet": eintrag.get("soll_laut_sheet", eintrag["soll"]),
                }
                json.dump(qd, open(qc, "w"), ensure_ascii=False, indent=2)
            except Exception as e:                                 # noqa: BLE001
                bericht["quellcopy_herkunft_fehler"] = str(e)[:200]
        if os.path.exists(qc):
            try:
                r = gdrive.doc(ord_info["id"],
                               "QUELL-COPY_%s.json" % eintrag["competitor"], qc)
                bericht["quellcopy"] = {"name": r["name"], "bytes": r["bytes"],
                                        "verifiziert": r["verifiziert"]}
            except SystemExit as e:
                bericht["quellcopy"] = {"fehler": str(e)[:300]}

    # 5. Nachzaehlen -- blockierend, nie "erledigt" bei Exit 1.
    if not trocken:
        p = subprocess.run([sys.executable,
                            os.path.join(REPO, "scripts", "check_completeness.py"),
                            "originale", ord_info["id"], eintrag["competitor"],
                            "--soll", str(eintrag["soll"])],
                           capture_output=True, text=True, timeout=600)
        bericht["vollstaendigkeit"] = {"exit": p.returncode,
                                       "ausgabe": (p.stdout or p.stderr or "").strip()[-700:]}
        vollstaendig = p.returncode == 0
    else:
        vollstaendig = False

    # 6. Ad-Link-Spalte fuellen -- nur wenn etwas hochgeladen wurde und sie leer ist.
    #    Die Spalte ist nicht ueberall M (ZA = N); write_m waehlt sie selbst.
    hat_bilder = bool(bericht["hochgeladen"] or bericht["schon_da"])
    if eintrag["ad_links_filled"]:
        bericht["ad_link_spalte"] = "war schon gefuellt -- nicht ueberschrieben"
    elif not hat_bilder:
        bericht["ad_link_spalte"] = "nicht geschrieben -- kein Bild im Ordner"
    elif trocken:
        bericht["ad_link_spalte"] = "trocken -- nicht geschrieben"
    else:
        try:
            r = gsheets.write_m(eintrag["tab"], eintrag["funnel_row"],
                                ord_info["id"], eintrag["competitor"])
            bericht["ad_link_spalte"] = r
        except Exception as e:                                  # noqa: BLE001
            bericht["ad_link_spalte"] = {"fehler": str(e)[:300]}

    bericht["ergebnis"] = "vollstaendig" if vollstaendig else "unvollstaendig"
    return bericht, vollstaendig


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--j9", type=int, action="append",
                    help="nur diese J9-Zeile(n); mehrfach angebbar")
    ap.add_argument("--ids", action="append", default=[],
                    help="zusaetzliche Ad-Library-IDs oder facebook.com/ads/library-Links "
                         "fuer die mit --j9 gewaehlte Zeile. Dafuer gedacht, dass Jeannine "
                         "die Links zu unaufloesbaren AfterLib-UUIDs nachreicht: sie werden "
                         "HINTEN angehaengt, damit die Nummern der schon abgelegten Bilder "
                         "gleich bleiben. Mehrfach angebbar, Komma getrennt erlaubt.")
    ap.add_argument("--trocken", action="store_true",
                    help="nur zeigen, was passieren wuerde")
    a = ap.parse_args()

    # Nachgereichte IDs einsammeln -- Links wie Zahlen sind erlaubt.
    extra = []
    for roh in a.ids:
        for stueck in str(roh).replace(" ", ",").split(","):
            if not stueck:
                continue
            m = re.search(r"[?&]id=(\d+)", stueck) or re.fullmatch(r"(\d{10,20})", stueck)
            if m:
                if m.group(1) not in extra:
                    extra.append(m.group(1))
            else:
                print("Uebergangen, keine Ad-ID erkennbar: %r" % stueck, file=sys.stderr)
    if extra and not a.j9:
        raise SystemExit("--ids braucht --j9 <zeile>: sonst ist nicht klar, zu welchem "
                         "Produkt die nachgereichten Links gehoeren.")

    originale_id = config()["drive"].get("originale_folder_id")
    if not originale_id:
        raise SystemExit("drive.originale_folder_id fehlt in der Config.")

    eintraege = gsheets.offen(originale_id)
    if a.j9:
        eintraege = [e for e in eintraege if e["j9_row"] in a.j9]
    if extra:
        for e in eintraege:
            neu = [i for i in extra if i not in e["ad_ids"]]
            e["ad_ids"] = e["ad_ids"] + neu
            # soll bleibt, was das Sheet sagt: die nachgereichten Links ERSETZEN die
            # unaufgeloesten UUIDs, sie kommen nicht zusaetzlich dazu. Nur wenn mehr
            # nachgereicht wird als offen war, waechst das Soll.
            e["soll_laut_sheet"] = e["soll"]
            e["soll"] = max(e["soll"], len(e["ad_ids"]))
            e["nachgereichte_ids"] = neu

    bericht = {"originale_folder_id": originale_id, "trocken": a.trocken,
               "zeilen": [], "uebersprungen": gsheets.uebersprungen()}
    if not eintraege:
        bericht["ergebnis"] = "nichts offen"
        print(json.dumps(bericht, ensure_ascii=False, indent=2))
        return 2

    luecken = []
    for e in eintraege:
        b, ok = eine_zeile(e, originale_id, a.trocken)
        bericht["zeilen"].append(b)
        # Eine Zeile ist auch dann nicht vollstaendig, wenn zwar alle BILDER
        # liegen, aber die Quell-COPY einzelner Ads fehlt. Beides zaehlt, sonst
        # meldet der Import "vollstaendig" und die Ad-Copy-Tabelle hat
        # anschliessend zu wenige Zeilen (CLAUDE.md 2i).
        if not ok or b.get("quellcopy_unvollstaendig"):
            luecken.append(e["j9_row"])

    bericht["luecken_bei_j9_zeilen"] = luecken
    bericht["ergebnis"] = ("alle Zeilen vollstaendig" if not luecken
                           else "Luecken -- im Abschlussbericht nennen")
    print(json.dumps(bericht, ensure_ascii=False, indent=2))
    return 1 if luecken else 0


if __name__ == "__main__":
    sys.exit(main())
