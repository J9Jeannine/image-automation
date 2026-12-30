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

Nachholen statt aufgeben (seit 2026-12-30, CLAUDE.md 2i)
-------------------------------------------------------
Bis zum 2026-12-30 hat dieses Skript jede Ad, deren Abruf gescheitert ist,
nach `ohne_copy` geschrieben -- und danach mit Exit 0 geendet. Der Lauf hielt
die Datei deshalb fuer fertig und nummerierte die verbliebenen Copies von 1 an
durch. Belegt an sechs ZA-Lieferungen vom 27./28.12.2026:

    Viresta/Prostiva  11 Ad-IDs ->  6 Copies, 5 in ohne_copy
    Pulmiva           11 Ad-IDs ->  7 Copies, 5 in ohne_copy  (Ads 6-9 ohne Copy)
    Quitvanta         15 Ad-IDs ->  8 Copies, 7 in ohne_copy  (Ads 2,4,7,8,9,11 ohne Copy)
    Florivelle         9 Ad-IDs ->  5 Copies, 6 in ohne_copy
    Senselle           8 Ad-IDs ->  8 Copies  (Tabelle trotzdem unvollstaendig)

Der Grund war in allen Faellen derselbe: der Playwright-Weg ueber facebook.com
lief in den Bot-Schutz ("Bot-Schutz hat nach 14 Reloads immer noch nicht
durchgelassen"). Genau diese Ads liefert die AfterLib-REST-API klaglos.
Deshalb fragt dieses Skript jede Ad ohne Copy jetzt noch einmal ueber
`agent/afterlib_api.py` (CLAUDE.md 4d -- Bash, kein Konnektor) und schreibt sie
mit `"quelle": "afterlib"` in die Datei.

Exit-Codes -- der Aufrufer MUSS sie auswerten:

    0   jede Ad-ID hat eine Copy. Nur dann ist die Datei vollstaendig.
    3   mindestens eine Ad-ID hat keine Copy, auch nicht ueber AfterLib.
        Die Datei ist geschrieben und brauchbar, aber sie deckt nicht alle Ads
        ab -- das ist ein BEFUND fuer den Bericht, kein Erfolg. Die betroffenen
        IDs stehen in `ohne_copy` und werden auf stderr genannt.
    1   Aufruffehler.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bildhash                                                # noqa: E402

try:                                                           # noqa: SIM105
    import afterlib_api                                        # noqa: E402
except Exception:                                              # noqa: BLE001
    afterlib_api = None


def _afterlib_copy(ad_id):
    """Copy EINER Ad ueber die AfterLib-REST-API, oder None.

    Das ist der Weg aus CLAUDE.md 4d: ein Bash-Aufruf mit dem Secret
    AFTERLIB_API_KEY, kein Konnektor, deshalb auch in einem unbeaufsichtigten
    Lauf und in einem Unter-Agenten verfuegbar. Es wird NICHT in der
    oeffentlichen Werbebibliothek gesucht -- eine nicht gefundene Ad bleibt ein
    Befund (CLAUDE.md 4d Punkt 3).
    """
    if afterlib_api is None:
        return None, "agent/afterlib_api.py nicht importierbar"
    if not (os.environ.get("AFTERLIB_API_KEY") or "").strip():
        return None, "AFTERLIB_API_KEY fehlt -- Secret der Umgebung J9 Images"
    try:
        d = afterlib_api.ad_per_link(str(ad_id))
    except Exception as e:                                     # noqa: BLE001
        return None, "AfterLib: %s" % str(e)[:160]
    ac = (d or {}).get("advertiserContent") or {}
    text = (ac.get("body") or "").strip()
    if not text:
        return None, "AfterLib kennt die Ad, liefert aber keinen Anzeigentext"
    return {
        "primary_text": text,
        "headline": (ac.get("title") or ac.get("headline") or "").strip() or None,
        "description": (ac.get("description")
                        or ac.get("linkDescription") or "").strip() or None,
        "caption": (ac.get("caption") or "").strip() or None,
        "cta_text": (ac.get("callToAction") or ac.get("cta") or "").strip() or None,
        "link_url": d.get("landingPageUrl"),
        "page_name": ((d.get("page") or {}).get("name")
                      if isinstance(d.get("page"), dict) else None),
        "quelle": "afterlib",
        "afterlib_uuid": d.get("id"),
    }, None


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
    # ------------------------------------------------------------------
    # Nachholen, was der Playwright-Weg nicht bekommen hat (CLAUDE.md 2i).
    #
    # Bis zum 2026-12-30 endete die Arbeit hier und `ohne_copy` blieb als
    # Notiz stehen, die niemand ausgewertet hat. Genau daran sind die sechs
    # ZA-Lieferungen vom 27./28.12. gescheitert. Jede Ad ohne Copy bekommt
    # jetzt einen zweiten Versuch ueber die AfterLib-REST-API -- der Weg, der
    # in CLAUDE.md 4d ohnehin fuer die Bilder vorgeschrieben ist.
    # ------------------------------------------------------------------
    out["nachgeholt"] = []
    hat_copy = set()
    for v in out["copies"].values():
        if (v.get("primary_text") or "").strip():
            hat_copy.add(v.get("ad_id"))

    for ad_id in gesehen:
        if ad_id in hat_copy:
            continue
        c, grund = _afterlib_copy(ad_id)
        if not c:
            for o in out["ohne_copy"]:
                if o["ad_id"] == ad_id:
                    o["afterlib"] = grund
                    break
            else:
                out["ohne_copy"].append({"ad_id": ad_id,
                                         "grund": "keine Copy geladen",
                                         "afterlib": grund})
            continue
        # Die Nummern-Eintraege dieser Ad nachtraeglich fuellen -- so behalten
        # Bildnummer und Copy-Nummer ihre Zuordnung.
        getroffen = False
        for k, v in out["copies"].items():
            if v.get("ad_id") == ad_id:
                v.update({x: y for x, y in c.items() if y is not None})
                getroffen = True
        out["nachgeholt"].append({"ad_id": ad_id, "nummern_gefuellt": getroffen})
        hat_copy.add(ad_id)
        out["ohne_copy"] = [o for o in out["ohne_copy"] if o["ad_id"] != ad_id
                            or not getroffen]
        if not getroffen:
            # Die Ad hat in diesem Lauf kein eigenes Bild bekommen (Abruf
            # gescheitert oder Bild schon aus einem frueheren Lauf im Ordner).
            # Die Copy wird trotzdem festgehalten, damit Schritt 7.3 sie per
            # Ad-ID findet, statt sie gar nicht zu haben.
            out.setdefault("copies_ohne_nummer", {})[ad_id] = c

    # ------------------------------------------------------------------
    # Verschiebungssichere Zweitansicht: Copy je Ad-ID.
    #
    # `copies` ist nach laufender Nummer geschluesselt, und eine laufende
    # Nummer verrutscht, sobald jemand spaeter ein Bild in den Ordner legt oder
    # eine Ad in diesem Lauf kein Bild bekommt. Die Ad-ID verrutscht nie.
    # Schritt 7.3 und der copy-zuordnungs-pruefer lesen bevorzugt hier.
    # ------------------------------------------------------------------
    nach_id = {}
    for k, v in sorted(out["copies"].items(), key=lambda x: int(x[0])):
        e = nach_id.setdefault(v.get("ad_id"), dict(v))
        e.setdefault("nummern", [])
        e["nummern"].append(int(k))
        e.setdefault("bilder", [])
        if v.get("bild"):
            e["bilder"].append(v["bild"])
    for ad_id, c in (out.get("copies_ohne_nummer") or {}).items():
        nach_id.setdefault(ad_id, dict(c, nummern=[], bilder=[]))
    for e in nach_id.values():
        e.pop("bild", None)
    out["copies_nach_ad_id"] = nach_id

    out["anzahl"] = n
    out["konkurrent"] = konkurrent
    # Vollstaendig heisst: JEDE Ad-ID dieser Zeile hat einen Anzeigentext.
    # Nicht "die Datei wurde geschrieben" -- daran ist es bisher vorbeigelaufen.
    ohne = sorted(set(gesehen) - set(hat_copy))
    out["vollstaendig"] = not ohne
    out["ad_ids_ohne_copy"] = ohne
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
        print("Ad %s ohne Bild: %s%s"
              % (o["ad_id"], o["grund"][:160],
                 (" | AfterLib: " + o["afterlib"]) if o.get("afterlib") else ""))
    if out["dubletten_uebersprungen"]:
        print("%d Bild(er) als Dublette uebersprungen (optisch gleich)."
              % len(out["dubletten_uebersprungen"]))
    if out["nachgeholt"]:
        print("%d Ad(s) ueber die AfterLib-API nachgeholt: %s"
              % (len(out["nachgeholt"]),
                 ", ".join(x["ad_id"] for x in out["nachgeholt"])))
    print("Geschrieben: %s" % ausgabe)

    if ohne:
        # Exit 3, nicht 0. Der Aufrufer darf diese Zeile nicht als fertig
        # verbuchen: die Ad-Copy deckt sonst weniger Ads ab, als geliefert
        # werden, und die uebrigen Copies ruecken auf die falschen Nummern.
        print("UNVOLLSTAENDIG: %d von %d Ad-ID(s) ohne Copy -- %s. "
              "Das ist ein Befund fuer den Bericht, kein Erfolg "
              "(CLAUDE.md 2i)."
              % (len(ohne), len(gesehen), ", ".join(ohne)), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
