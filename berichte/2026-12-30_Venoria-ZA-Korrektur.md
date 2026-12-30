# 2026-12-30 — Venoria ZA korrigiert (Funnel Sheet ZA Zeile 51)

Lieferordner: `2026-12-29 - Venoria`
<https://drive.google.com/drive/folders/1rF_pa3DCMXx5YpqScHpQibqkqoNFLV4o>

---

## 1. Das Produkt war das falsche

Der Lieferordner zeigte eine **braune Tropfflasche „VENORIA Anti-Swelling Oil"** mit
Schachtel. Der Funnel <https://www.valltrexo.com/venoria-za/Adv> verkauft aber einen
**dunkelblauen Roll-on**: „Venoria™ REFRESHING BODY CARE ROLL-ON / NATURAL COOLING
ROLL-ON". Das Bildmodell hatte die Flasche aus der Quell-Anzeige des Konkurrenten
übernommen und nie mit dem echten Produkt abgeglichen.

- **Produktbild**: kommt jetzt direkt aus dem Funnel (`img.funnelish.com`, 1000 × 1000),
  nicht mehr nachgerendert. Das echte Produkt ist immer besser als ein erfundenes.
- **Ad 11** (die einzige Ad, die das Produkt zeigt) wurde mit diesem Bild als Referenz
  neu gerendert.
- Die Quelle zeigt neben der Flasche eine **Schachtel**. Das echte Produkt hat keine. Eine
  zu rendern hieße, eine Verpackung zu erfinden — deshalb steht dort jetzt der Roll-on mit
  seiner abgenommenen Kappe, in derselben Größe und an derselben Stelle.

## 2. Die Datumsangaben stehen jetzt in Dezember 2026

Der Abstand zwischen Vorher und Nachher ist überall **exakt erhalten**, nur die Lage im
Kalender wandert. Das Format jeder Ad bleibt ihr eigenes.

| Ad | vorher | jetzt | Abstand |
|---|---|---|---|
| 5 | 11/04/2025 → 08/05/2025 | **13/11/2026 → 10/12/2026** | 27 Tage |
| 7 | 12 May 2025 → 07 June 2025 | **14 November 2026 → 10 December 2026** | 26 Tage |
| 8 | 13/02/25 → 24/03/25 | **06/11/26 → 15/12/26** | 39 Tage |
| 10 | 13/08/24 → 24/09/24 | **26/10/26 → 07/12/26** | 42 Tage |

## 3. Die Ad-Copy

- **Das Produkt war auch im Text falsch.** AD 4 sprach von „oil", „massage" und „rub it
  in" — gemeint ist ein Roll-on. Geändert zu „roll-on", „a 30-second roll-on application"
  und „Roll it on before dinner". Sonst wurde an AD 4 **nichts** angefasst.
- **Die Namen waren nicht südafrikanisch.** Im Text standen `Ewa Tomaszewska` (polnisch)
  und `Franziska Blum` (deutsch) — Reste der Quell-Anzeige. Für einen ZA-Markt ist das ein
  Lokalisierungsfehler (der Funnel selbst zeichnet mit „Sarah van der Merwe"). Geändert zu
  **`Hester van Zyl`** und **`Annelize Bloem`**. Sonst kein Wort verändert.
- **Aus der CSV ist eine echte Google-Tabelle geworden**: `AD-COPY Venoria ZA`,
  `verifiziert: true`, 10 Zeilen für 11 Ads, Spalten A–I wie in CLAUDE.md §2c.

## 4. Prüfungen — alle bestanden

| Prüfung | Ergebnis |
|---|---|
| `check_locked_string.py ZA` | **Exit 0** |
| `check_image_size.py` (6 Dateien) | **Exit 0** — 5 × 2048 × 2048, Produktbild 1000 × 1000 |
| `bild-pruefer`, einer je Bild | **5 × OK** |
| `bild-pruefer` Ad 11 gegen das echte Produktfoto | **OK** — Behälter, Kappe, Etikettaufbau, alle vier Etikettzeilen, null Siegel: identisch |
| `check_ad_copy.py` | **Exit 0** — alle 11 Ads abgedeckt, keine Lücke, keine Dublette, keine leere Zelle |
| `check_completeness.py ads` | **Exit 0** — 11 von 11, Produktbild ja, Ad-Copy ja |
| `copy-zuordnungs-pruefer` | 5, 7, 11 **OK**; 8 und 10 **unsicher**, siehe unten |
| Sheet-Eintrag | `sheet: ok: nichts Neues` (Zeile war am 29.12. schon eingetragen) |
| Zeilensperre `ZA!51` | geholt und wieder freigegeben |
| Higgsfield | 6 Renders, 12 Credits, Stand danach 2941.25 |

Ad 7 brauchte zwei Versuche: der erste hat die Daten doppelt gesetzt und das Foto in eine
Zeichnung verwandelt. Der zweite ist sauber.

LOCKED-STRING-Nachweis: `Venoria_ZA_locked_strings_korrektur_2026-12-30.md` im State-Ordner.

---

## 5. Drei Dinge, die eine Entscheidung brauchen

### a) Sechs alte Dateien müssen noch weg

Der Apps-Script-Endpunkt kann nur **anlegen**, nicht ersetzen, und weder der
Service-Account noch der Drive-Konnektor dürfen Jeannines Dateien in den Papierkorb legen
(`canTrash: false`). Im Ordner liegen deshalb von sechs Bildern **zwei Fassungen**. Die
alten:

| Datei | alte ID (löschen) |
|---|---|
| 5_Venoria_ZA.jpg | `12P2B9_9IUdAQum85MAVfZUJEvjkTCDUM` |
| 7_Venoria_ZA.jpg | `1XVkKm7S3xnXlrxSI5TGgFbazdQEvORIk` |
| 8_Venoria_ZA.jpg | `1QNCR06Td8DHXP3Mt8bOxi__3OOMTH3b-` |
| 10_Venoria_ZA.jpg | `1aWVazitysH8NHdNv4VBuy2BWx9FGWjby` |
| 11_Venoria_ZA.jpg | `1hojLBMXJLetOMtjGzrC-NSaqWRLN5961` |
| Venoria_ZA_produktbild.jpg | `1oscjdRsM17vNMgZg8Fe_l--4MofMAqri` |

Die alten sind die mit der braunen Flasche und den Daten aus 2024/2025 — in Drive nach
Änderungsdatum sortiert stehen sie unten.

### b) Quell-Ad 8 und Quell-Ad 10 sind dasselbe Foto

Der Prüf-Agent hat es gemessen: aHash-Abstand **0 Bit**, mittlere Pixelabweichung
unterhalb der Datumskästen 1,18 von 255 — reines JPEG-Rauschen. Die beiden Quell-Bilder
unterscheiden sich **nur** in der Datumsbeschriftung (`13.02.25` gegen `13/08/24`).

Nach CLAUDE.md §2h hätten sie zu **einem** Motiv zusammenfallen müssen. Stattdessen haben
beide eine eigene Nummer bekommen, beide wurden gerendert und beide haben **verschiedene**
Ad-Copy. Das ist genau der Mechanismus, durch den Copy-Nummern verrutschen.

**Die Frage ist, ob das gewollt ist**: zwei echte Facebook-Ads mit demselben Bild und
anderem Datum sind beim Werbetreibenden durchaus üblich. Dann ist es kein Fehler. Wenn
nicht, gehört eine der beiden Ads raus.

### c) Für diese Zeile fehlt die Quell-Copy

Im Originale-Ordner `swellaway - Circulia` liegen 11 Bilder und **keine**
`QUELL-COPY_swellaway.json`. Dadurch lässt sich nicht nachprüfen, ob die übersetzte Copy
dem Original treu ist — geprüft ist nur, dass sie zum Bild passt.

Zwei Stellen, an denen das auffällt:

- **AD 5 und AD 8 haben fast dieselbe Headline**: „This drains oedema fluid fast –
  completely without tablets." gegen „… – with no tablets at all." Das ist der
  Fingerabdruck zweier unabhängiger Übersetzungen desselben Quelltexts (CLAUDE.md §2c).
  Wäre die Quell-Copy da, müssten die beiden nach §2c zu einer Zeile `AD 5, 8`
  zusammengelegt werden.
- **AD 8 fehlt der CTA-Schlusssatz und die URL**, die AD 7, AD 10 und AD 11 haben.

Das ist genau der Fall, den der heutige Code-Fix (CLAUDE.md §2i) künftig verhindert: eine
fehlende Quell-Copy ist ab jetzt ein blockierender Befund und wird über die AfterLib-API
nachgeholt. Für diese Zeile lässt sie sich nachholen, sobald die AfterLib-Links des
Konkurrenten `swellaway` vorliegen.
