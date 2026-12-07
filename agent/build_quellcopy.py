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


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    ergebnis, ausgabe, ids = sys.argv[1], sys.argv[2], sys.argv[3:]

    gesehen = []
    for i in ids:                       # J9 enthaelt gelegentlich Dubletten
        if i not in gesehen:
            gesehen.append(i)

    out = {"ad_ids_in_reihenfolge": gesehen, "copies": {}, "ohne_copy": []}
    n = 0
    for i in gesehen:
        erg = os.path.join(ergebnis, i + ".json")
        if not os.path.exists(erg):
            out["ohne_copy"].append({"ad_id": i, "grund": "kein Ergebnis von fetch_ads.sh"})
            continue
        d = json.load(open(erg))
        copy = d.get("copy")
        bilder = [b for b in d.get("images", []) if b.get("file")]
        if not bilder:
            out["ohne_copy"].append({"ad_id": i,
                                     "grund": d.get("error") or "kein Bild geladen"})
            continue
        for _ in bilder:
            n += 1
            out["copies"][str(n)] = {
                "ad_id": i,
                "primary_text": (copy or {}).get("primary_text"),
                "headline": (copy or {}).get("headline"),
                "description": (copy or {}).get("description"),
                "caption": (copy or {}).get("caption"),
                "cta_text": (copy or {}).get("cta_text"),
                "link_url": (copy or {}).get("link_url"),
                "page_name": (copy or {}).get("page_name"),
            }
    out["anzahl"] = n
    with open(ausgabe, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    fehlt = [k for k, v in out["copies"].items() if not v.get("primary_text")]
    print("%d Bilder, %d mit Copy." % (n, n - len(fehlt)))
    if fehlt:
        print("Ohne Primary Text: Nummern %s -- im Bericht nennen."
              % ", ".join(fehlt))
    for o in out["ohne_copy"]:
        print("Ad %s ohne Bild: %s" % (o["ad_id"], o["grund"][:120]))
    print("Geschrieben: %s" % ausgabe)


if __name__ == "__main__":
    main()
