# 2026-12-30 — Die Ursache hinter den wiederkehrenden Ad-Copy-Fehlern

Jeannine: *„Es ist ja nicht nur der Fakt, dass es jetzt mit diesen 6 Produkten ist, sondern
es ist ja immer wieder weiter das Problem, dass es immer wieder passiert. Ich will, dass
das Problem grundsätzlich fixt, dass es mit weiteren Produkten nicht mehr der Fall ist und
in jeder Session nicht wieder das Problem immer aufkommt."*

Deshalb sind hier **nicht** die sechs kaputten Lieferungen repariert, sondern die Stellen
im Code, die sie erzeugt haben.

---

## 1. Die gemeinsame Ursache

`agent/build_quellcopy.py` hat jede Ad, deren Abruf scheiterte, in einen Block
`ohne_copy` geschrieben — und danach mit **Exit 0** geendet. **Kein Schritt danach hat
diesen Block je gelesen.** Der Lauf hielt die Datei für fertig, nummerierte die
verbliebenen Copies von 1 an durch und deckte den Rest mit einer Füllzeile ab.

Daraus entstehen **gleichzeitig** drei der von Jeannine genannten Probleme:

| Ihr Satz | Wie es daraus folgt |
|---|---|
| „teilweise fehlen manche Ad-Copies für manche Ads" | Die Tabelle hat 5–8 Zeilen für 10–16 Ads. |
| „teilweise sind die Ads auch nicht richtig" | Die verbliebenen Copies rücken auf die Nummern der fehlenden auf. |
| „oft haben wir Fotos doppelt, die gleich aussehen" | Ein Motiv ohne Copy sieht in der Zählung aus wie ein fehlendes Bild. |

### Beleg — sechs ZA-Lieferungen vom 27./28.12.2026

| Lieferung | Ad-IDs | Copies in der Datei | in `ohne_copy` | Folge in der Tabelle |
|---|---|---|---|---|
| `2026-12-27 - Viresta` | 11 | 6 | 5 | Zeile `AD 7, 8, 9, 10` ohne Description |
| `2026-12-27 - Prostiva` | 11 | 6 | 5 | Zeile `AD 7, 8, 9, 10` ohne Description |
| `2026-12-27 - Pulmiva` | 11 | 7 | 5 | Ads 6, 7, 8, 9 ganz ohne Copy |
| `2026-12-27 - Quitvanta` | 15 | 8 | 7 | Ads 2, 4, 7, 8, 9, 11 ganz ohne Copy |
| `2026-12-28 - Florivelle` | 9 | 5 | 6 | 6 leere Zellen |
| `2026-12-28 - Senselle` | 8 | 8 | 0 | AD 9 und AD 10 ganz leer |

Der Grund stand in jeder dieser Dateien wörtlich drin:
*„Bot-Schutz hat nach 14 Reloads immer noch nicht durchgelassen"*.

**Und genau diese Ads liefert die AfterLib-REST-API klaglos.** Nachgewiesen für
`1118603930412124` — seit dem 27.12. als „keine Mediendaten / Ad entfernt" geführt, am
2026-12-30 mit vollständigem Anzeigentext zurückgekommen.

---

## 2. Was im Code geändert wurde

### `agent/build_quellcopy.py`
- holt **jede Ad ohne Copy** über `agent/afterlib_api.py` nach. Das ist `Bash`, kein
  Konnektor — geht also unbeaufsichtigt und auch in einem Unter-Agenten (§4d).
- **Exit 3**, wenn danach immer noch eine Ad-ID ohne Copy ist. Die offenen IDs stehen in
  `ad_ids_ohne_copy`.
- legt die Copy zusätzlich unter **`copies_nach_ad_id`** ab. `copies` ist nach laufender
  Nummer geschlüsselt, und die verrutscht, sobald jemand später ein Bild in den Ordner
  legt. Eine Ad-ID verrutscht nie.

### `scripts/import_originale.py`
- wertet Exit 3 aus und zählt die Zeile als **Lücke**, statt den Rückgabewert wegzuwerfen.

### `scripts/offene_ads.py`
- meldet **`quell_copy_unvollstaendig`** auch in längst bestehenden Ordnern. `anzahl`
  allein ist kein Nachweis — es zählt nur die Copies, die ankamen, nie die, die fehlen.
- meldet **`ad_copy_nur_csv`**, damit eine Lieferung ohne echte Google-Tabelle nicht
  dauerhaft unsichtbar bleibt („teilweise haben wir gar keine Tabelle mit Ad-Copies").

### `scripts/check_ad_copy.py`
- `AD 1-3` wurde als `[1, 3]` gelesen — **die 2 fiel lautlos weg**.
- `AD 1, AD 1b, AD 2, AD 2b` ergab `[1,1,2,2]` und damit zwei gemeldete Dubletten, die
  keine sind. `1b` ist dieselbe Bildnummer in einer zweiten Variante.

### `scripts/row_lock.py`
- `show` ist abgestürzt, sobald ein Eintrag eine Liste war.
- **`acquire` sah die ältere, von Hand geschriebene Sperrform nicht**
  (`{"locks":[{"key":"ZA-37",…}]}`, liegt bis heute in `State/row_locks.json` für ZA) —
  zwei Sessions konnten dieselbe Zeile nehmen. Genau dieser Schaden ist am 2026-08-28
  schon einmal eingetreten (Dermaflex FI, 12 doppelt gerenderte Bilder). Offene
  Alt-Sperren werden jetzt beim Lesen übersetzt (`ZA-44` → `ZA!44`), freigegebene
  ignoriert.

### Regeln
`CLAUDE.md` **§2i**, **§2j**, **§2k**; die Ablauftabelle in §0a; `docs/workflow.md`
Schritt 4a und Schritt 7.3.

---

## 3. Nachweis, dass es greift

| Prüfung | Ergebnis |
|---|---|
| `build_quellcopy.py` mit den zwei am 27.12. gescheiterten Ads | beide über AfterLib nachgeholt, Nummerierung erhalten, Exit 0 |
| dasselbe mit einer Ad, die AfterLib nicht kennt | **Exit 3**, ID namentlich genannt, Grund protokolliert |
| `check_ad_copy.py` Senselle | Exit 1 — die zwei Schein-Dubletten sind weg, die zwei echten leeren Zeilen bleiben |
| `check_ad_copy.py` Nerviora / Venoria | weiter Exit 0 |
| `check_completeness.py ads` Quitvanta | Exit 1 |
| `row_lock.py show` ZA | läuft, meldet die drei fremden Einträge, ändert nichts |
| `offene_ads.py --markt ZA` | 51 Zeilen, **31 mit echter Arbeit** |

**Die neue Prüfung findet mehr als die alte.** `quell_copy_unvollstaendig` steht auf
**8** ZA-Zeilen:

| Zeile | Produkt | Ad-IDs ohne Copy |
|---|---|---|
| ZA!39 | Viresta | 5 |
| ZA!40 | Airvanta | 7 |
| ZA!41 | Pulmiva | 5 |
| ZA!44 | **Nightvanta** | 2 |
| ZA!45 | Quitvanta | 7 |
| ZA!46 | Prostiva | 5 |
| ZA!47 | Florivelle | 6 |
| ZA!48 | **Luminelle** | 1 |

Nightvanta und Luminelle waren in der Symptom-Prüfung **nicht** aufgefallen — ihre
Tabellen sahen vollständig aus, weil die fehlenden Quell-Copies gar nicht erst zu Zeilen
geworden sind. Genau das ist der Unterschied zwischen „zählen, was da ist" und „zählen,
was fehlt".

---

## 4. Was noch offen ist

1. **Die Fixes liegen auf `claude/adoring-ride-s4f3a2`, die Routine liest
   `claude/adoring-fermat-ikg9pb`** (`CLAUDE.md` §4). Solange **PR #1** nicht
   zusammengeführt ist, gilt in den nächtlichen Läufen weiter der alte Stand. Das ist der
   einzige verbliebene Grund, aus dem das Problem morgen früh wiederkommen könnte.
2. **Die sechs Tabellen selbst sind noch nicht neu geschrieben.** Der Code holt die
   fehlenden Copies ab jetzt selbst nach; die acht betroffenen Zeilen stehen in der
   Arbeitsliste und werden im nächsten Lauf mit vollständiger Quell-Copy bedient.
3. **`apps-script/Code.gs` braucht eine einmalige Neu-Bereitstellung** durch Jeannine,
   damit `action: "sheet"` greift und die Routine fehlende Ad-Copy-Tabellen selbst anlegen
   kann. Bis dahin entsteht eine CSV, und `offene_ads.py` meldet `ad_copy_nur_csv`.
