#!/usr/bin/env python3
"""Ad-Copy-Modus umstellen -- ein Befehl, damit ein Satz im Chat reicht.

    python3 scripts/set_ad_copy_mode.py                      # zeigt, was gilt
    python3 scripts/set_ad_copy_mode.py eine_fuer_alle       # Standard fuer alles
    python3 scripts/set_ad_copy_mode.py pro_ad --markt FI    # nur fuer FI
    python3 scripts/set_ad_copy_mode.py pro_ad --produkt Venosia
    python3 scripts/set_ad_copy_mode.py --loeschen --markt FI

Warum dieses Skript es gibt: Jeannine sagt den Wunsch im Chat ("fuer Venosia
bitte eine Copy fuer alle Ads"). Die Routine laeuft aber unbeaufsichtigt und
liest nur das Repo -- ein Chat allein wirkt nicht (CLAUDE.md 2c). Also muss der
Wunsch in config/automation.config.json landen und gepusht werden. Das von Hand
zu machen ist drei Schritte und man vergisst den Push; hier ist es einer.

Nach dem Lauf steht in der Ausgabe der Befehl zum Committen und Pushen.
Das Skript committet NICHT selbst -- es aendert nur die Config, damit nie
ungeprueft etwas auf dem Branch landet, von dem die Routine liest.

Vorrang bleibt wie in CLAUDE.md 2c: modus_pro_produkt > modus_pro_markt >
modus_default. Dieses Skript aendert nur die Werte, nie die Regel.
"""
import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(REPO, "config", "automation.config.json")


def laden():
    with open(CFG, encoding="utf-8") as f:
        return json.load(f)


def zeigen(ac):
    print("modus_default:      %s" % ac.get("modus_default"))
    for feld in ("modus_pro_markt", "modus_pro_produkt"):
        d = ac.get(feld) or {}
        print("%-19s %s" % (feld + ":", d if d else "(leer)"))
    print()
    print("Gueltige Werte: %s" % ", ".join(ac.get("modus_werte") or []))
    print("Vorrang: modus_pro_produkt > modus_pro_markt > modus_default")


def main():
    p = argparse.ArgumentParser(add_help=True, description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("modus", nargs="?", help="pro_ad oder eine_fuer_alle")
    p.add_argument("--markt", help="nur fuer diesen Markt (FI, FRCA, ZA, NLBE)")
    p.add_argument("--produkt", help="nur fuer dieses Produkt (unser Produktname)")
    p.add_argument("--loeschen", action="store_true",
                   help="den Eintrag fuer --markt/--produkt entfernen, damit wieder "
                        "die naechsthoehere Stufe gilt")
    a = p.parse_args()

    cfg = laden()
    ac = cfg.get("ad_copy")
    if not ac:
        raise SystemExit("config/automation.config.json hat keinen ad_copy-Block. "
                         "Nicht raten -- erst den Block anlegen (CLAUDE.md 2c).")

    if not a.modus and not a.loeschen:
        zeigen(ac)
        return

    if a.markt and a.produkt:
        raise SystemExit("Entweder --markt oder --produkt, nicht beides. Ein Produkt "
                         "laeuft in genau einem Markt; der Produkt-Eintrag sticht "
                         "ohnehin den Markt-Eintrag.")

    if a.loeschen:
        if not (a.markt or a.produkt):
            raise SystemExit("--loeschen braucht --markt oder --produkt. Der "
                             "modus_default wird nicht geloescht, nur ueberschrieben.")
        feld = "modus_pro_markt" if a.markt else "modus_pro_produkt"
        key = a.markt or a.produkt
        d = ac.setdefault(feld, {})
        if key not in d:
            print("%s hat in %s keinen Eintrag -- nichts zu loeschen." % (key, feld))
            return
        alt = d.pop(key)
        wohin = feld
    else:
        erlaubt = ac.get("modus_werte") or []
        if a.modus not in erlaubt:
            raise SystemExit("Unbekannter Modus %r. Erlaubt: %s"
                             % (a.modus, ", ".join(erlaubt)))
        if a.produkt:
            feld, key = "modus_pro_produkt", a.produkt
        elif a.markt:
            feld, key = "modus_pro_markt", a.markt
        else:
            feld, key = None, None
        if feld:
            d = ac.setdefault(feld, {})
            alt = d.get(key)
            d[key] = a.modus
            wohin = "%s[%s]" % (feld, key)
        else:
            alt = ac.get("modus_default")
            ac["modus_default"] = a.modus
            wohin = "modus_default"

    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Zurueckgelesen -- eine kaputte Config wuerde die ganze Routine anhalten.
    neu = laden()["ad_copy"]
    print("%s: %r -> %r" % (wohin, alt, a.modus if not a.loeschen else None))
    print()
    zeigen(neu)
    print()
    print("Wirkt erst, wenn es auf dem Branch liegt, von dem die Routine liest:")
    print("  git -C %s add config/automation.config.json" % REPO)
    print("  git -C %s commit -m 'Ad-Copy-Modus: %s'" % (REPO, wohin))
    print("  git -C %s push origin HEAD:claude/adoring-fermat-ikg9pb" % REPO)


if __name__ == "__main__":
    sys.exit(main())
