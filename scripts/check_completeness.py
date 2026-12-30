#!/usr/bin/env python3
"""Vollstaendigkeitspruefung -- zaehlt, statt zu hoffen. Exit 1 = etwas fehlt.

Warum es das gibt (belegt am 2026-12-07):
  - J9 Zeile 223 "Rectafix" hatte 10 verschiedene Ad-IDs.
    Im Originale-Ordner "Rectafix - Venosia" lagen 3 Bilder.
  - Im Lieferordner "2026-12-07 - Venosia" lagen 2 gerenderte Ads.
  Beides ist niemandem aufgefallen, weil nirgends gezaehlt wurde: jeder Schritt hat
  nur gemeldet, was er geschafft hat, nie was er schuldig geblieben ist. Jeannine hat
  es von Hand nachgezaehlt. Das ist genau die Arbeit, die die Routine abnehmen soll.

Zwei Pruefungen:

  originale -- Quelle vollstaendig geholt?
      python3 scripts/check_completeness.py originale <ordner_id> <konkurrent> --soll 10
      Zaehlt die Dateien "<n>_<konkurrent>_comp.*" im Originale-Ordner gegen <soll>
      (= Anzahl VERSCHIEDENER Ad-IDs in J9 Spalte C).

  ads -- jede Quell-Ad auch uebersetzt?
      python3 scripts/check_completeness.py ads <quell_ordner_id> <liefer_ordner_id> \
          <produkt> <markt>
      Zaehlt "<n>_<produkt>_<markt>*" im Lieferordner gegen die Quell-Bilder.

Beide nennen die FEHLENDEN NUMMERN, damit der Resume-Schritt (docs/workflow.md 2b)
genau diese nachholen kann und nicht die ganze Zeile neu rendert.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))
import gdrive

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_ad_copy


def nummern(dateien, muster):
    """Fuehrende Nummern der Dateien, die zum Muster passen."""
    rx = re.compile(muster, re.IGNORECASE)
    out = set()
    for f in dateien:
        m = rx.match(f["name"])
        if m:
            out.add(int(m.group(1)))
    return out


def bericht(was, da, soll):
    fehlt = sorted(set(range(1, soll + 1)) - da)
    extra = sorted(n for n in da if n > soll)
    print("%s: %d von %d da" % (was, len(da), soll))
    if da:
        print("  vorhanden: %s" % ", ".join(str(n) for n in sorted(da)))
    if extra:
        print("  ueber die Erwartung hinaus: %s (kein Fehler, nur zur Kenntnis)"
              % ", ".join(str(n) for n in extra))
    if fehlt:
        print("  FEHLT: %s" % ", ".join(str(n) for n in fehlt))
        print("  -> NICHT als erledigt melden. Genau diese Nummern nachholen,")
        print("     die vorhandenen nicht neu erzeugen (CLAUDE.md 3a).")
        return 1
    print("  vollstaendig.")
    return 0


def originale(ordner_id, konkurrent, soll):
    dateien = gdrive.listing(ordner_id)
    da = nummern(dateien, r"(\d+)_%s_comp\." % re.escape(konkurrent))
    if not da:
        # Auch Ordner zulassen, die anders benannt wurden -- dann nur zaehlen.
        bilder = [f for f in dateien if f.get("mimeType", "").startswith("image/")]
        print("Keine Datei im Schema <n>_%s_comp.* -- im Ordner liegen %d Bilddateien."
              % (konkurrent, len(bilder)))
        print("  Namensschema pruefen (agent/README.md) statt die Zahl zu glauben.")
        return 1
    return bericht("Quell-Ads (Originale)", da, int(soll))


def ads(quell_id, liefer_id, produkt, markt):
    quelle = [f for f in gdrive.listing(quell_id)
              if f.get("mimeType", "").startswith("image/")]
    soll = len(quelle)
    if soll == 0:
        print("Im Quellordner liegt kein Bild. Erst die Quelle vollstaendig holen "
              "(Pruefung 'originale'), dann rendern.")
        return 1
    geliefert = gdrive.listing(liefer_id)
    da = nummern(geliefert, r"(\d+)_%s_%s" % (re.escape(produkt), re.escape(markt)))
    rc = bericht("Uebersetzte Ads (%s %s)" % (produkt, markt), da, soll)
    produktbild = [f for f in geliefert if "produktbild" in f["name"].lower()]
    print("  Produktbild im Lieferordner: %s" % ("ja" if produktbild else "NEIN -- fehlt"))
    # Ad-Copy: NICHT nur "liegt eine Datei da", sondern "deckt sie jede Ad ab".
    # Die alte Pruefung war ein reiner Existenztest -- deshalb ist
    # `AD-COPY Airvanta ZA` mit 8 Zeilen fuer 14 Ads am 2026-12-27 als
    # vollstaendig durchgegangen, und Senselle mit 6 Zeilen fuer 16 Ads am
    # 2026-12-28. Gefunden hat es beide Male Jeannine, nicht die Routine.
    copy_erg, copy_rc = check_ad_copy.pruefe(liefer_id, produkt, markt)
    q = copy_erg.get("quelle") or {}
    if copy_rc == 2:
        print("  Ad-Copy-Dokument: NEIN -- fehlt (docs/workflow.md 7.3)")
    else:
        print("  Ad-Copy-Dokument: ja (%s, %s)"
              % (q.get("name"), q.get("art")))
        print("  Ad-Copy deckt ab: %s"
              % ("alle %d Ads" % len(copy_erg.get("abgedeckte_ads") or [])
                 if copy_rc == 0 else "NICHT vollstaendig"))
        if copy_erg.get("fehlende_ads"):
            print("    OHNE COPY: %s"
                  % ", ".join(str(n) for n in copy_erg["fehlende_ads"]))
        if copy_erg.get("doppelt_abgedeckt"):
            print("    DOPPELT: %s"
                  % ", ".join(str(d["nummer"])
                              for d in copy_erg["doppelt_abgedeckt"]))
        if copy_erg.get("leere_zellen"):
            print("    LEERE ZELLEN in Zeile(n): %s"
                  % ", ".join(str(l["zeile"]) for l in copy_erg["leere_zellen"]))
        if q.get("art") == "csv":
            print("    Hinweis: CSV statt Google-Tabelle -- im Bericht nennen.")
    if not produktbild or copy_rc != 0:
        rc = 1
    return rc


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    modus = sys.argv[1]
    if modus == "originale":
        ordner, konkurrent = sys.argv[2], sys.argv[3]
        if "--soll" not in sys.argv:
            raise SystemExit("--soll <anzahl verschiedener Ad-IDs> fehlt")
        soll = sys.argv[sys.argv.index("--soll") + 1]
        sys.exit(originale(ordner, konkurrent, soll))
    if modus == "ads":
        sys.exit(ads(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]))
    raise SystemExit("Unbekannter Modus %r -- 'originale' oder 'ads'." % modus)
