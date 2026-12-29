# ZA-Lauf 2026-12-29, Teil 2 — Nerviora, Venoria, Korrektur Airvanta

Fortsetzung von `berichte/2026-12-29_ZA-Lauf.md` (Optivelle, Prostora).
Modell: Opus. Bildmodell: `nano_banana_pro` bei jedem Call.

---

## 0. Das Wichtigste zuerst: die Airvanta-Tabelle war falsch zugeordnet

Jeannine hat auf das Sheet `AD-COPY Airvanta ZA` gezeigt, weil dort Copy fehlte.
Die Luecken waren nur das Symptom. Nachgewiesen wurde:

| Zeile in der alten Tabelle | gehoerte in Wahrheit zu |
|---|---|
| `AD 3` | AD 2 und AD 7 |
| `AD 5` | AD 3 |
| `AD 6` | AD 4 |
| `AD 10` | AD 5 |
| `AD 11` | AD 6 |
| fehlte ganz | AD 8, 9, 10, 11 |

**Wie das belegt wurde**, nicht geraten: die 14 gelieferten Bilder und die 22 Quellbilder
wurden perzeptuell gehasht (16x16-aHash) und einander zugeordnet; zu jeder Quell-Ad wurde
ueber die AfterLib-API (`/v1/ads/lookup` + `/v1/ads/<uuid>`) das Vorschaubild geladen und
ebenfalls gehasht. Damit steht fuer jedes gelieferte Bild fest, aus welcher Meta-Ad-ID es
stammt — und damit, welche Copy dazugehoert.

**Zwei weitere Befunde aus derselben Pruefung:**

1. **AD 1 und AD 12 haben Zeichen fuer Zeichen dieselbe Quell-Copy**
   (Ad-IDs `4770546876500531` und `1179416047797944`, beide 732 Zeichen, beide
   `levenoras.com/nicora/697/nl`). In der Tabelle standen dafuer **zwei verschiedene
   Uebersetzungen**. Genau der Fehler, vor dem CLAUDE.md 2c warnt.
2. **In der AD-12-Zeile hiess der Zeuge `Johan`.** In der Quelle heisst er
   **`Jeroen van den Berg (34)`**. Ein erfundener Eigenname in einer Lieferung.

**Behoben.** Die Tabelle hat jetzt **10 Zeilen statt 8** und deckt alle 14 Ads ab:

    AD 1, 12 | AD 2, 7 | AD 3 | AD 4 | AD 5 | AD 6 | AD 8, 11 | AD 9 | AD 10 | AD 13, 14

Vier Copys wurden neu uebersetzt (AD 1+12, AD 8+11, AD 9, AD 10), die uebrigen sechs aus
der alten Tabelle an die richtige Stelle gesetzt. `agent/ad_copy_sheet.py` meldet
`weg: tabelle`, `verifiziert: true`.
Tabelle: https://docs.google.com/spreadsheets/d/1haksaAsCrJ9RTOxQkFE_TCdeQT44bLKp3P8ZJYuylSo/edit

**Was Jeannine dazu entscheiden sollte:** in der neuen AD-1/12-Copy steht
`an office in Johannesburg` statt `an office in Rotterdam` — der Ort ist nach CLAUDE.md 2c
als Laenderbezug lokalisiert, der niederlaendische Name `Jeroen van den Berg` aber
regelkonform stehen geblieben. Wenn das nicht zusammenpassen soll, ist es eine Stelle.

---

## 1. Nerviora — ZA Zeile 50 — fertig

Lieferordner: `Translated-Ads/ZA/2026-12-29 - Nerviora`
https://drive.google.com/drive/folders/1MsUwA9Xl_Lo36vxZOagzPemBVn0wSOSW
Quelle: `Originale/nervix - Neurovia`, 11 Dateien.

| | |
|---|---|
| gerendert | AD 1, 6, 7, 11 (die vier Quell-Ads mit On-Image-Text) |
| unveraendert uebernommen | AD 2, 3, 4, 5, 8, 9, 10 (textlos, Nachweis `Nerviora_ZA_TEXTLOS.md`, Exit 0) |
| Produktfoto | eins, in jedem Render-Call als Referenz beigelegt |
| `check_locked_string.py ZA` | Exit 0 |
| `check_image_size.py` | alle 12 Dateien bestanden, 2048x2048 bzw. 600–1200 px |
| `bild-pruefer` | 4 von 4 **OK** |
| `copy-zuordnungs-pruefer` | 11 von 11 **ZUORDNUNG OK, COPY OK** |
| `check_completeness.py` | **Exit 0** — 11 von 11, Produktbild ja, Ad-Copy ja |
| Sheet-Rueckschreiben | `ok: ZA!50 Nerviora` |

**Ein Nachrender:** AD 11 schrieb im ersten Versuch `begnn` statt `begin` — erfundenes
Wort, nach CLAUDE.md 1 Punkt 3 abgelehnt. Zweiter Versuch sauber.

**Zwei Tippfehler der Quelle wurden NICHT uebernommen** (vorher in der
`locked_strings.md` festgehalten): das Quell-Etikett schreibt `18-HERBB` und
`Supports Reduced Never Discomfort`. Geliefert wird `18 HERBS, MINERALS & VITAMINS` und
`Supports Reduced Nerve Discomfort` — ein erfundenes Wort auf dem Etikett waere sonst
selbst ein Ablehnungsgrund gewesen.

**Entscheidung fuer Jeannine:** die Quell-Ads **2 und 4** sind Fotos **erkennbarer realer
Personen** in einer Behandlungssituation (Venenkatheter, Infusionsraum), in der Quelle als
Patienten-Testimonial. Nach CLAUDE.md 1 Punkt 3a sind sie **geliefert und hier benannt**,
nicht stillschweigend weggelassen. Ein fremdes Gesicht als Erfahrungsbericht fuer unser
Produkt zu verwenden ist etwas anderes als das Uebersetzen von Anzeigentext — es gibt
dafuer kein Einverstaendnis und keine Lizenz. Willst du die beiden nicht im Set haben,
sind es zwei Dateien zum Loeschen: `2_Nerviora_ZA.jpg` und `4_Nerviora_ZA.jpg`.

---

## 2. Venoria — ZA Zeile 51 — fertig

Lieferordner: `Translated-Ads/ZA/2026-12-29 - Venoria`
https://drive.google.com/drive/folders/1rF_pa3DCMXx5YpqScHpQibqkqoNFLV4o
Quelle: `Originale/swellaway - Circulia`, 11 Dateien. **Der Ordnername nennt Circulia, weil
derselbe Konkurrent FI 190 (Circulia) und ZA 51 (Venoria) bedient.** Das ist genau die
Doppeldeutigkeit, die der Import-Lauf am Morgen schon gemeldet hat.

| | |
|---|---|
| gerendert | AD 1, 3, 4, 5, 7, 8, 9, 10, 11 |
| unveraendert uebernommen | AD 2, 6 (textlos, Nachweis `Venoria_ZA_TEXTLOS.md`, Exit 0) |
| Produktfoto | eins, neu erzeugt (die Quelle zeigt die Konkurrenzmarke) |
| `check_locked_string.py ZA` | Exit 0 |
| `check_image_size.py` | alle 12 Dateien bestanden |
| `bild-pruefer` | 9 von 9 **OK** |
| `copy-zuordnungs-pruefer` | 11 von 11 **ZUORDNUNG OK, COPY OK** |
| `check_completeness.py` | **Exit 0** — 11 von 11, Produktbild ja, Ad-Copy ja |
| Sheet-Rueckschreiben | `ok: ZA!51 Venoria` |

**Ein Nachrender beim Produktfoto:** der erste Versuch setzte auf das Seitenpanel der
Schachtel lesbar aussehenden Unsinn (`INGREDIENTS: Cesss Neser licaod…`). Das waere ein
Verstoss gegen CLAUDE.md 1 Punkt 3 gewesen. Zweiter Versuch: Schachtel frontal wie in der
Quelle, nur `VENORIA`, `Anti-Swelling Oil`, `NET: 50ml`.

**Drei bewusste Lokalisierungen, vor dem Rendern in der `locked_strings.md` festgehalten:**

1. **Datumsangaben.** Die Quelle schreibt sie auf drei Arten. Umgesetzt ohne den Tag zu
   veraendern: `11.04.2025 / 08.05.2025` → `11/04/2025 / 08/05/2025`;
   `12.Mai.2025 / 07.Juni.2025` → `12 May 2025 / 07 June 2025` (deutscher Monatsname);
   `13.02.25 / 24.03.25` → `13/02/25 / 24/03/25`; `13/08/24 / 24/09/24` unveraendert.
2. **AD 9: `aus Deutschland` → `from South Africa`.** Laenderbezug nach CLAUDE.md 2c.
3. **AD 11, Produkt:** Behaelter, Form und Aufbau aus der Quelle, Marke `OUHOE` → `VENORIA`,
   `Anti-Schwellungsöl` → `Anti-Swelling Oil`.

---

## 3. Laxovia — ZA Zeile 54 — kein Material, nichts gemacht

Spalte C (Konkurrent) leer, Spalte N (Ad-Link) leer, Spalte J (Preis) leer. Unter
`Originale` gibt es keinen passenden Ordner (gesucht nach `laxo`, `colo`, `ultryx` in allen
35 Ordnern, kein Treffer). Die Sperre wurde geholt und sofort wieder freigegeben, es wurde
kein Credit verbraucht. **Die Zeile braucht von dir einen Ad-Link oder einen
Konkurrenznamen, sonst kann die Routine dort nichts tun.**

---

## 4. Was von Hand zu tun ist

**Ad-Copy als CSV statt als Tabelle** — in beiden neuen Lieferordnern. `ad_copy_sheet.py`
gibt Exit 3: der Service-Account hat kein Drive-Kontingent und darf keine Datei anlegen,
nur eine bestehende fuellen. Die Daten sind vollstaendig da, aber als
`AD-COPY_Nerviora_ZA.csv` bzw. `AD-COPY_Venoria_ZA.csv`.

**Einmalige Abhilfe, danach nie wieder:** je eine leere Google-Tabelle namens
`AD-COPY Nerviora ZA` bzw. `AD-COPY Venoria ZA` in den Ordner legen. Ab dann fuellt die
Routine sie allein — so wie es bei Airvanta heute funktioniert hat (dort lag die Tabelle
schon, Ergebnis `weg: tabelle`, `verifiziert: true`).

---

## 5. Entscheidungen, die bei dir liegen

1. **Nerviora Ad 2 und 4** — Fotos erkennbarer realer Personen, siehe Abschnitt 1.
2. **Airvanta `Jeroen van den Berg` in `Johannesburg`** — niederlaendischer Name, SA-Stadt.
3. **Deutsche Zeugennamen in ZA-Ads.** `Franziska Blum` steht in fast jeder Venoria-Copy,
   `Dr. Lina Hoffman` ist der Seitenname der Quelle. Erfundene Zeugennamen werden nach
   Regel nicht ersetzt — wenn du sie fuer ZA lokalisiert haben willst, muss das als
   Vorgabe kommen.
3a. **Nerviora, zwei Beinah-Dubletten.** Quell-Ad 2/8 und 5/9 haben dieselbe Headline und
   fast denselben Primary Text (6 489 vs. 6 479 bzw. 6 333 vs. 6 318 Zeichen), aber
   verschiedene URL und Description. Sie bleiben nach CLAUDE.md 2c zu Recht getrennte
   Zeilen. Falls du sie zusammenlegen willst, sag es — es sind zwei Zeilen weniger.
4. **Heikle Claims.** Jeder Uebersetzer-Agent hat sie vollstaendig geliefert und benannt,
   nichts abgeschwaecht (CLAUDE.md 1 Punkt 3a). Die dichtesten Stellen:
   - Nerviora: Absetzen von Gabapentin samt Nebenwirkungsliste, `600mg … clinical studies`,
     `regenerate damaged nerves`, Pflegekraft-Testimonial `Sandra K., Nurse`,
     Seitenname `Dr. Lea Schön`.
   - Venoria: `This drains oedema fluid fast`, `without compression stockings`,
     `Relief in 3 Days`, `The doctors told me to elevate my legs. But that didn't make the
     fluid go away. This oil did.`
   - Airvanta: `93% of users quit within 7 days`, `Stop smoking in 7 days!`,
     `Helps your lungs recover 3x faster`, `100% natural & no side effects`,
     `Clinically tested in the UK`.
   SAHPRA und Advertising Regulatory Board sind nach `docs/language-rules.md` 4.4 (F)
   weiterhin nicht recherchiert. Die Abwaegung vor dem Launch liegt bei dir.
5. **Airvanta `tested in the UK`** blieb stehen (Herkunftsaussage ueber den Pruefort, kein
   Marktbezug). Wenn du das anders willst, ist es eine Zeile.

---

## 6. Technisches

- Higgsfield-Credits am Ende des Laufs: **2989.25** (Plan `ultra`).
- Renders in diesem Teil: 4 Nerviora-Ads (davon 1 Nachrender), 1 Nerviora-Produktfoto,
  9 Venoria-Ads, 2 Venoria-Produktfotos (1 Nachrender) = 16 Bilder.
- Sperren: `ZA!50` und `ZA!51` geholt und nach dem Lauf **freigegeben**. `ZA!54` geholt und
  sofort freigegeben. `ZA!42` gehoert einer anderen Session und wurde nicht angefasst.
- AfterLib: `agent/afterlib_api.py` hat 12 von 15 Airvanta-Quell-Ads aufgeloest; drei
  (`2217427319151246`, `1197842496275117`, `1350353037237263`, die schwedischen Nikoren-Ads)
  kennt AfterLib nicht mehr — ihre Copy lag aber bereits in `QUELL-COPY_nicora.json`.
- Abschliessendes `{"action":"fill"}` an den Apps-Script-Endpunkt: `{"sheet":"ok: nichts Neues"}`
  (beide Zeilen waren beim Upload schon eingetragen worden).
- **Ein bekannter Fehler, nicht behoben:** `scripts/row_lock.py show` bricht mit
  `AttributeError: 'list' object has no attribute 'get'` ab — die neuere
  `row_locks.json` fuehrt `locks` als Liste, das Skript erwartet ein Objekt.
  `acquire` und `release` sind davon nicht betroffen und haben sauber funktioniert.
