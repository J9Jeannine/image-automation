#!/usr/bin/env python3
"""Quell-Copy aller Ads eines Produkts in EINE Datei, nach Bildnummer sortiert.

    python3 agent/build_quellcopy.py <ergebnis_ordner> <ausgabe.json> <ad_id> [<ad_id> ...]

<ergebnis_ordner> ist der Ordner, in den fetch_ads.sh geschrieben hat (dort liegt pro ID
eine <id>.json und ein Unterordner <id>/ mit <id>_copy.json).
Die Ad-IDs werden in GENAU der Reihenfolge uebergeben, in der sie in J9 Spalte C stehen --
daraus ergibt sich die Nummer, und die ist dieselbe wie beim Bild <n>_<Konkurrent>_comp.jpg.
Hat eine Ad mehrere Bilder (Karussell), bekommt jedes seine eigene Nummer und dieselbe Copy.

Warum diese Datei gebraucht wird: die Ad-Copy steht nur in der Werbebibliothek, und die
Links dorthin verfallen. Die Bild-Routine laeuft spaeter (eigener Trigger, eigener Tag) und
soll die Copy uebersetzen koennen, ohne die Quelle erneut abrufen zu muessen. Deshalb legt
der Import sie neben die Bilder in den Originale-Ordner:

    python3 agent/gdrive.py doc <originale_ordner_id> \\
        "QUELL-COPY_<Konkurrent>.json" <ausgabe.json>

Von dort liest Schritt 7.3 (docs/workflow.md) sie wieder.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bildhash                                                # noqa: E402


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    ergebnis, ausgabe = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    konkurrent = None
    if "--konkurrent" in rest:
        i = rest.index("--konkurrent")
        konkurrent = rest[i + 1]
        rest = rest[:i] + rest[i + 2:]
    ids = rest

    gesehen = []
    for i in ids:                       # J9 enthaelt gelegentlich Dubletten
        if i not in gesehen:
            gesehen.append(i)

    out = {"ad_ids_in_reihenfolge": gesehen, "copies": {}, "ohne_copy": [],
           "dubletten_uebersprungen": []}
    n = 0
    # Dedup ueber ALLE Bilder der Zeile, nicht nur innerhalb einer Ad
    # (CLAUDE.md 3b). Seit dem 2026-12-30 **optisch**, nicht mehr nur per MD5:
    # Facebook liefert dasselbe Motiv in zwei Auslieferungen mit verschiedenen
    # Bytes aus. Belegt an `nicora - Hengivra`: 22 Dateien, 22 verschiedene MD5,
    # aber nur 15 verschiedene Motive. Ohne optischen Vergleich bekaeme dasselbe
    # Bild zwei Nummern -- und ab da zeigt jede Copy-Nummer auf ein anderes Bild.
    # bildhash.gruppen() ist dieselbe Funktion, die scripts/import_originale.py
    # fuer die Dateinamen benutzt. Beide muessen gleich zaehlen, sonst laufen
    # Bildnummer und Copy-Nummer wieder auseinander.
    gesehene_md5 = {}
    for i in gesehen:
        erg = os.path.join(ergebnis, i + ".json")
        if not os.path.exists(erg):
            out["ohne_copy"].append({"ad_id": i, "grund": "kein Ergebnis von fetch_ads.sh"})
            continue
        d = json.load(open(erg))
        copy = d.get("copy")
        bilder = []
        for b in d.get("images", []):
            pfad = b.get("file")
            if not pfad or not os.path.exists(pfad):
                continue
            g = bildhash.gruppen(list(gesehene_md5.keys()) + [pfad])
            dub = [x for x in g["dubletten"] if x["datei"] == pfad]
            if dub:
                out["dubletten_uebersprungen"].append(
                    {"ad_id": i, "datei": pfad,
                     "gleich_wie": gesehene_md5.get(dub[0]["gleich_wie"],
                                                    dub[0]["gleich_wie"]),
                     "art": dub[0]["art"], "abstand": dub[0]["abstand"]})
                continue
            gesehene_md5[pfad] = "%s (%s)" % (pfad, i)
            bilder.append(b)
        if not bilder:
            hatte_bilder = any(b.get("file") for b in d.get("images", []))
            out["ohne_copy"].append({
                "ad_id": i,
                "grund": ("alle Bilder dieser Ad waren Dubletten einer frueheren Ad "
                          "(MD5 gleich) -- kein eigenes Bild, deshalb keine eigene Nummer"
                          if hatte_bilder
                          else (d.get("error") or "kein Bild geladen"))})
            continue
        for _ in bilder:
            n += 1
            out["copies"][str(n)] = {
                "ad_id": i,
                # Der Dateiname, zu dem diese Copy gehoert. Ohne ihn ist die
                # Zuordnung nur eine Zaehlung, und eine Zaehlung verrutscht,
                # sobald jemand spaeter ein Bild in den Ordner legt -- genau so
                # ist die Airvanta-Tabelle am 2026-12-27 falsch geworden.
                "bild": ("%d_%s_comp.jpg" % (n, konkurrent)) if konkurrent else None,
                "primary_text": (copy or {}).get("primary_text"),
                "headline": (copy or {}).get("headline"),
                "description": (copy or {}).get("description"),
                "caption": (copy or {}).get("caption"),
                "cta_text": (copy or {}).get("cta_text"),
                "link_url": (copy or {}).get("link_url"),
                "page_name": (copy or {}).get("page_name"),
            }
    out["anzahl"] = n
    out["konkurrent"] = konkurrent
    out["_pruefe_mich"] = (
        "anzahl muss gleich der Zahl der VERSCHIEDENEN Motive im Originale-Ordner "
        "sein. scripts/offene_ads.py prueft das bei jedem Lauf und meldet "
        "'quell_copy_passt_nicht', wenn nicht.")
    with open(ausgabe, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    fehlt = [k for k, v in out["copies"].items() if not v.get("primary_text")]
    print("%d Bilder, %d mit Copy." % (n, n - len(fehlt)))
    if fehlt:
        print("Ohne Primary Text: Nummern %s -- im Bericht nennen."
              % ", ".join(fehlt))
    for o in out["ohne_copy"]:
        print("Ad %s ohne Bild: %s" % (o["ad_id"], o["grund"][:160]))
    if out["dubletten_uebersprungen"]:
        print("%d Bild(er) als Dublette uebersprungen (MD5 gleich)."
              % len(out["dubletten_uebersprungen"]))
    print("Geschrieben: %s" % ausgabe)


if __name__ == "__main__":
    main()
