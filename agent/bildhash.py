#!/usr/bin/env python3
"""Optisch gleiche Bilder erkennen -- nicht nur byte-gleiche.

    python3 agent/bildhash.py <ordner_id>          # Drive-Ordner pruefen
    python3 agent/bildhash.py --lokal <pfad> ...   # lokale Dateien pruefen

Warum es diese Datei gibt
-------------------------
Vorgabe von Jeannine am 2026-12-30, woertlich:

    "Oft passiert es aber, dass wir Fotos doppelt haben, die gleich aussehen."

Die Routine hat bis heute **nur per MD5** dedupliziert -- in
`agent/build_quellcopy.py` und in `scripts/import_originale.py` jeweils
`md5(pfad)`. MD5 findet nur Dateien, die Byte fuer Byte gleich sind. Facebook
liefert dasselbe Motiv aber regelmaessig in zwei Auslieferungen aus: anderer
CDN-Parameter, andere JPEG-Qualitaet, anderes Byte-Ergebnis, identisches Bild.
Belegt am 2026-12-29:

  * `nicora - Hengivra` (Quelle fuer ZA 40 Airvanta und ZA 45 Quitvanta):
    22 Dateien, davon 22 verschiedene MD5 -- aber nur **14 verschiedene Motive**.
    Q2/Q8/Q10, Q3/Q12, Q4/Q13, Q5/Q17, Q6/Q18 und Q7/Q9 sind je dasselbe Bild.
  * `prosta vit - Prostavia`: die Bilder 1, 2 und 6 sind dasselbe Motiv.

Zwei Folgen, beide teuer:

1. **Die Zaehlung luegt.** `check_completeness.py` vergleicht gelieferte Ads
   gegen Quelldateien. 22 Quelldateien gegen 14 sinnvolle Ads heisst dauerhaft
   "8 fehlen" -- ein Befund, der nie zugeht und bei dem irgendwann niemand mehr
   hinsieht.
2. **Die Nummern verrutschen.** `build_quellcopy.py` vergibt die Copy-Nummern
   ueber die Bilder, die es selbst geladen hat. Kommt dasselbe Motiv zweimal
   durch, bekommt es zwei Nummern -- und ab da zeigt jede Copy-Nummer auf ein
   anderes Bild. Das ist die Ursache der falsch zugeordneten Ad-Copy, die
   Jeannine am 2026-12-29 im Airvanta-Sheet gefunden hat.

Verfahren: aHash ueber 16x16 Graustufen (256 Bit). Zwei Bilder gelten als
dasselbe Motiv, wenn sich hoechstens `SCHWELLE` Bit unterscheiden. Der Wert ist
bewusst streng -- gemessen an den echten Faellen oben lagen Dubletten bei 0 bis 2
Bit, verschiedene Motive derselben Kampagne bei ueber 60.

Pillow fehlt? Dann faellt das Modul auf MD5 zurueck und sagt es. Es bricht nie
ab: eine fehlende Bibliothek darf keinen Lauf stoppen.
"""
import hashlib
import json
import os
import sys

SCHWELLE = 12          # von 256 Bit
KANTE = 16

try:
    from PIL import Image                                      # noqa: F401
    PILLOW = True
except Exception:                                              # noqa: BLE001
    PILLOW = False


def md5(pfad):
    h = hashlib.md5()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def ahash(pfad):
    """256-Bit aHash als Tupel. None, wenn das Bild nicht lesbar ist."""
    if not PILLOW:
        return None
    try:
        from PIL import Image as I
        im = I.open(pfad).convert("L").resize((KANTE, KANTE))
        px = list(im.tobytes())        # tobytes() statt getdata(): gleiche Werte,
                                       # aber ohne die Pillow-14-Warnung
    except Exception:                                          # noqa: BLE001
        return None
    schnitt = sum(px) / float(len(px))
    return tuple(1 if v > schnitt else 0 for v in px)


def abstand(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def gruppen(dateien):
    """[(pfad, ...)] -> {'einzigartig': [...], 'dubletten': [{...}]}

    `dateien` ist eine Liste von Pfaden in der Reihenfolge, in der sie zaehlen
    sollen. Das erste Vorkommen eines Motivs gewinnt; jedes weitere wird als
    Dublette gemeldet, mit dem Pfad des Originals und dem gemessenen Abstand.
    """
    einzig, dubletten = [], []
    gesehen_md5 = {}
    gesehen_hash = []                      # [(hash, pfad)]
    for p in dateien:
        if not os.path.exists(p):
            continue
        h = md5(p)
        if h in gesehen_md5:
            dubletten.append({"datei": p, "gleich_wie": gesehen_md5[h],
                              "art": "md5", "abstand": 0})
            continue
        gesehen_md5[h] = p
        a = ahash(p)
        if a is not None:
            treffer = None
            for ha, pa in gesehen_hash:
                d = abstand(a, ha)
                if d <= SCHWELLE:
                    treffer = (pa, d)
                    break
            if treffer:
                dubletten.append({"datei": p, "gleich_wie": treffer[0],
                                  "art": "optisch", "abstand": treffer[1]})
                continue
            gesehen_hash.append((a, p))
        einzig.append(p)
    return {"einzigartig": einzig, "dubletten": dubletten,
            "verfahren": "md5+ahash" if PILLOW else "nur md5 (Pillow fehlt)"}


def _drive(ordner_id):
    """Bilder eines Drive-Ordners laden und pruefen. Nur zum Nachsehen."""
    import tempfile
    import urllib.request
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gauth
    import gdrive
    tok, _ = gauth.get_token(["https://www.googleapis.com/auth/drive.readonly"])
    ziel = tempfile.mkdtemp(prefix="bildhash_")
    pfade, name_zu_pfad = [], {}
    bilder = [f for f in gdrive.listing(ordner_id)
              if f.get("mimeType", "").startswith("image/")]

    def nr(f):
        import re
        m = re.match(r"^(\d+)", f["name"])
        return int(m.group(1)) if m else 10 ** 6
    for f in sorted(bilder, key=nr):
        p = os.path.join(ziel, f["name"].replace("/", "_"))
        req = urllib.request.Request(
            "https://www.googleapis.com/drive/v3/files/%s?alt=media"
            "&supportsAllDrives=true" % f["id"],
            headers={"Authorization": "Bearer " + tok})
        with open(p, "wb") as fh:
            fh.write(urllib.request.urlopen(req, timeout=180).read())
        pfade.append(p)
        name_zu_pfad[p] = f["name"]
    g = gruppen(pfade)
    return {
        "ordner": ordner_id,
        "dateien": len(pfade),
        "einzigartige_motive": len(g["einzigartig"]),
        "verfahren": g["verfahren"],
        "dubletten": [{"datei": name_zu_pfad.get(d["datei"], d["datei"]),
                       "gleich_wie": name_zu_pfad.get(d["gleich_wie"],
                                                      d["gleich_wie"]),
                       "art": d["art"], "abstand": d["abstand"]}
                      for d in g["dubletten"]],
    }


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--lokal":
        g = gruppen(sys.argv[2:])
        print(json.dumps({"einzigartige_motive": len(g["einzigartig"]),
                          "dubletten": g["dubletten"],
                          "verfahren": g["verfahren"]},
                         ensure_ascii=False, indent=1))
        return
    erg = _drive(sys.argv[1])
    print(json.dumps(erg, ensure_ascii=False, indent=1))
    print("%d Datei(en), %d verschiedene Motive, %d Dublette(n) [%s]"
          % (erg["dateien"], erg["einzigartige_motive"],
             len(erg["dubletten"]), erg["verfahren"]), file=sys.stderr)


if __name__ == "__main__":
    main()
