# Warum die Routine Lücken produziert — Ursachen und Reparatur

Auftrag von Jeannine am 2026-12-30: herausfinden, warum Ad-Copies fehlen, warum
Tabellen fehlen, warum Bilder doppelt sind, warum Ads falsch zugeordnet sind und
warum die Routine teils tagelang nicht greift — und es **so** reparieren, dass es
in jeder künftigen Session gilt.

Alle fünf Ursachen stehen im Code. Keine davon war Zufall.

---

## Ursache 1 — Die Routine sucht Arbeit am falschen Ort

`docs/workflow.md` Schritt 2 Punkt 2, bis heute:

> „Nur Zeilen mit einem **neuen oder geänderten** Fingerprint gegenüber dem letzten
> Lauf weiterverarbeiten. Ist nichts neu: Lauf beenden, keine weiteren Schritte."

Die Auswahl war **ereignisbasiert**: sie fragt „hat sich ein Kommentar geändert?",
nicht „fehlt noch etwas?". Drei Wege, auf denen eine fertig vorbereitete Zeile
dadurch liegen bleibt — alle drei real:

1. **Schritt 2.0 schreibt den Ordner-Link als Zellwert**, nicht als Kommentar
   (`gsheets.write_m()`). Es ändert sich also gar kein Fingerprint.
2. **Der Fingerprint wird in Schritt 8 geschrieben, ohne zu prüfen, ob geliefert
   wurde.** Bricht ein Lauf danach ab, gilt die Zeile für immer als gesehen.
3. **`sheet.import_tabs` ist `["FI","ZA"]`** — FRCA und NLBE kommen in keiner
   Arbeitsliste vor.

**Reparatur:** `scripts/offene_ads.py`. Liest keinen State und keine Kommentare,
sondern vergleicht in Drive: Originale-Ordner gegen Lieferordner gegen Ad-Copy.
Exit 0 = nichts offen, Exit 1 = Arbeit da. `CLAUDE.md` §2f macht es zum ersten
Schritt jedes Laufs und verbietet „nichts Neues" bei Exit 1.

Erster Lauf über ZA: **51 Zeilen geprüft, 22 mit echter Arbeit.**

---

## Ursache 2 — Die Vollständigkeitsprüfung hat die Ad-Copy nie gelesen

`scripts/check_completeness.py`, alte Fassung:

```python
copydoc = [f for f in geliefert if f["name"].upper().startswith("AD-COPY")]
print("  Ad-Copy-Dokument: %s" % ("ja (%s)" % copydoc[0]["name"] ...))
```

Ein reiner Existenztest. Eine Tabelle mit 6 Zeilen für 16 Ads war damit „ja".
Nachgezählt am 2026-12-30:

| Lieferordner | Ads im Ordner | Ads mit Copy |
|---|---|---|
| `2026-12-27 - Quitvanta` | 11 | **5** |
| `2026-12-28 - Florivelle` | 11 | **5** |
| `2026-12-28 - Senselle` | 16 | **6** |
| `2026-12-27 - Viresta` | 10 | 10, eine Zeile ohne Description |

Vier Lieferungen aus drei Tagen, 22 Ads ohne Copy, kein einziger Befund.

**Reparatur:** `scripts/check_ad_copy.py` öffnet die Tabelle bzw. die CSV und zählt
nach: jede Bildnummer genau einmal, keine Dublette, keine leere Zelle, keine Copy
ohne Bild. `AD 1, 2, 3` deckt korrekt drei Nummern ab (§2c). `check_completeness.py
ads` ruft die Prüfung jetzt selbst auf und gibt Exit 1 weiter.

Gegenprobe: Senselle liefert jetzt Exit 1 mit `OHNE COPY: 7 … 18` statt Exit 0.

---

## Ursache 3 — Dubletten wurden nur per MD5 erkannt

`agent/build_quellcopy.py` und `scripts/import_originale.py` verglichen **Bytes**.
Facebook liefert dasselbe Motiv regelmäßig zweimal aus: anderer CDN-Parameter,
andere JPEG-Qualität, anderes Byte-Ergebnis. Gemessen:

| Originale-Ordner | Dateien | verschiedene Motive |
|---|---|---|
| `nicora - Hengivra` | 22 | **15** |
| `prosta vit - Prostavia` | 12 | **10** |

Das kostet doppelt. Die Zählung meldet dauerhaft fehlende Ads, die es nie gab — und
**die Copy-Nummern verrutschen**, weil dasselbe Motiv zwei Nummern bekommt.

**Reparatur:** `agent/bildhash.py` (aHash 16×16, 256 Bit, Schwelle 12). Beide
Nummerierungsstellen benutzen jetzt **dieselbe** Funktion, sonst laufen Bild- und
Copy-Nummer wieder auseinander. Ohne Pillow fällt das Modul auf MD5 zurück und sagt
es — es bricht nie einen Lauf ab.

---

## Ursache 4 — `QUELL-COPY` war eine Zählung, kein Verweis

Die Copy-Nummern entstanden über die Bilder, die **dieser eine Lauf** geladen hat.
Kommt später ein Bild in den Ordner (`_nachtrag_2026-12-29` in
`QUELL-COPY_nicora.json` belegt genau das), passt die Nummerierung nicht mehr — und
niemand merkt es, weil nichts die beiden gegeneinander prüft. Das ist die Ursache
der falsch zugeordneten Airvanta-Tabelle vom 2026-12-27.

**Reparatur:** jede Copy trägt jetzt den Dateinamen (`bild`), zu dem sie gehört, und
`offene_ads.py` meldet `quell_copy_passt_nicht`, wenn `anzahl` nicht zur Zahl der
Motive im Ordner passt. Der Befund trifft heute genau die betroffenen Produkte:
Airvanta, Quitvanta, Senselle, Florivelle, Viresta, Pulmiva, Prostiva, Nightvanta,
Luminelle.

---

## Ursache 5 — Der Dienst-Account darf in Drive nichts anlegen

Deshalb landete die Ad-Copy als CSV statt als Tabelle. Gemessen am 2026-12-30:
`sheets.create` mit dem Service-Account → **HTTP 403 PERMISSION_DENIED**.

**Reparatur:** `apps-script/Code.gs` kennt jetzt `action: "sheet"` und legt die
Tabelle im Lieferordner an — das Skript läuft in Jeannines Konto und darf es.
`agent/ad_copy_sheet.py` ruft das auf, bevor es auf CSV ausweicht, und sagt im
Klartext, wenn die bereitgestellte Version die Aktion noch nicht kennt.

> **Einmalige Handarbeit:** `apps-script/Code.gs` einmal neu bereitstellen. Danach
> legt die Routine jede Ad-Copy-Tabelle selbst an. Bis dahin verhält sie sich wie
> bisher (CSV, Exit 3) — nur mit einer Begründung im Bericht.

---

## Was ab jetzt in jeder Session gilt

`CLAUDE.md` ist die Datei, die jede Session automatisch liest. Dort stehen drei neue
blockierende Regeln:

| | |
|---|---|
| **§2f** | Arbeit findet man durch Zählen. `offene_ads.py` zuerst; Exit 1 = „nichts Neues" ist eine Falschaussage. |
| **§2g** | Ad-Copy muss **jede** gelieferte Ad abdecken. `check_ad_copy.py`; Exit 1 = nicht „fertig" melden. |
| **§2h** | Dubletten erkennt man optisch. `bildhash.py`; `QUELL-COPY` trägt den Dateinamen. |

Dazu angepasst: die Lauf-Checkliste in §0a, `docs/workflow.md` Schritt 2 und 8, und
`automation/trigger-prompt.md` (neuer Schritt 0).

---

## Was offen bleibt und eine Entscheidung braucht

1. **22 ZA-Zeilen haben echte Arbeit** (`offene_ads.py --markt ZA --kurz`). Neun davon
   sind `quell_copy_passt_nicht` — dort muss die QUELL-COPY über die AfterLib-API neu
   aufgebaut werden, bevor die Ad-Copy stimmen kann. Soll die Routine das in den
   nächsten Läufen selbst abarbeiten?
2. **FRCA und NLBE werden nicht importiert** (`sheet.import_tabs` = `["FI","ZA"]`).
   Das ist eine bewusste Einstellung, keine Panne. `offene_ads.py` zeigt sie trotzdem
   an. Sollen sie mit importiert werden?
3. **`apps-script/Code.gs` neu bereitstellen** — einmalig, siehe Ursache 5.
