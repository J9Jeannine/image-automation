# agent/ — Konkurrenz-Bilder aus der Facebook-Werbebibliothek

Neuer, getrennter Code. **Fasst die bestehende Bild-Routine nicht an** — nichts unter
`docs/`, `scripts/`, `config/` oder `automation/` wird hier verändert.

## Wozu

Die Ad-Library-Links aus dem J9 Success Sheet in Bilder verwandeln, diese in Drive ablegen
und den Ordner-Link ins Funnel Sheet schreiben. Bis dahin hat Jeannine die Bildadressen
von Hand kopiert.

## Die Agenten

Liegen in `.claude/agents/`:

| Agent | Aufgabe | parallelisierbar |
|---|---|---|
| `zeilen-matcher` | J9-Zeile → Funnel-Zeile zuordnen, nie raten | pro Zeile |
| `ad-bild-holer` | ein Ad-Link → Original-Bild auf Disk | **ja, einer pro Link** |
| `bild-pruefer` | ein fertiges Bild Wort für Wort gegen LOCKED STRING | **ja, einer pro Bild** |

`bild-pruefer` gehört nicht zum Import, sondern zur Qualitätsprüfung der Bild-Routine.
Er bekommt bewusst **nie** den Bildprompt zu sehen.

## fetch_ad.js

```
node agent/fetch_ad.js <ad_library_id> <zielordner>
```

Gibt JSON auf stdout: `{ id, ok, images[], videos, link_url, error }`.

**Warum ein Browser und nicht curl:** Facebook antwortet auf `curl` mit HTTP 403 und einer
JavaScript-Challenge (`/__rd_verify_…`), die nur ein echter Browser löst. Das gilt von jeder
IP, auch von einem Privatanschluss. Das Skript benutzt das in der Umgebung vorinstallierte
Playwright-Chromium.

**Warum `original_image_url`:** Die im Browser sichtbaren Bilder sind auf 600 × 600
heruntergerechnete Vorschauen (`stp=dst-jpg_s600x600_tt6` in der URL). Das unverkleinerte
Original steht im Quelltext als `original_image_url` mit eigener Signatur. Die Signatur
deckt den Größen-Parameter mit ab — man kann `stp=` nicht einfach wegstreichen oder
hochsetzen, das gibt 403.

Das Laden schlägt gelegentlich fehl, obwohl die Ad existiert. Zweiter Versuch klappt meist.
Deshalb bis zu drei Versuche, dann melden.

## Upload nach Drive

**Nicht** über den Service-Account: der hat kein Drive-Kontingent und bekommt bei jedem
Datei-Upload `403 Service Accounts do not have storage quota`. Ordner anlegen und Dateien
umbenennen kann er, Dateien hochladen nicht.

Upload läuft deshalb über den Apps-Script-Endpunkt aus
`config/automation.config.json` → `upload_method.endpoint`, wie in `CLAUDE.md` §4b
beschrieben: ein Aufruf pro Bild, nie `-X POST`, `-L` ist Pflicht, Antwort auf `Exception`
prüfen **und** die Datei im Zielordner verifizieren.

## Ablage in Drive

```
Claude Cowork Automation / Originale / <Konkurrent> - <UnserName> /
    1_<Konkurrent>_comp.jpg
    2_<Konkurrent>_comp.jpg
    …
```

Durchnummeriert in der Reihenfolge der Links in J9 Spalte C. Doppelte Links werden
dedupliziert — in J9 steht derselbe Link gelegentlich zweimal.

## Eintrag im Funnel Sheet

Spalte **M**, als ein einziger Link im selben Format wie die Zeilen darüber:

```
=HYPERLINK("https://drive.google.com/drive/folders/<ID>";"<Konkurrent>")
```

Sichtbar steht in der Zelle nur der Konkurrenzname. Die Bild-Routine kann einen
Drive-Ordner als Ganzes verarbeiten — es braucht keinen Link pro Bild.

## Der ZA-Tab hat andere Spalten — erledigt am 2026-12-06

`ZA` hat eine Spalte mehr (`K = SKU/€ Price`), ab `L` ist alles um eins nach rechts
verschoben: Ad-Links in **N** statt M, Ordner-Link der Routine in **P** statt O.
`D`/`G`/`J` stimmen überein.

Die Spalte wird deshalb nirgends mehr fest als `M` angenommen:

- `config/automation.config.json` → `sheet.tabs.<tab>.ad_links_column` und
  `…writeback_columns` — pro Tab, explizit für alle vier
- `agent/gsheets.py` → `ad_links_column(tab)`; fehlt der Eintrag, bricht es ab statt zu raten
- `apps-script/Code.gs` → `COLS` pro Tab

Gefunden hat das keine Vermutung, sondern `A1:Q2` plus die HYPERLINK-Formeln aller vier
Tabs. Folge des Lese-Fehlers: 26 ZA-Zeilen tragen etwas in `N`, davon 21 einen Drive-/
Ad-Hyperlink — alle für die Routine unsichtbar, weil sie in `M` suchte.

### Das Rückschreiben war dagegen nicht kaputt

Die Repo-Datei `apps-script/Code.gs` schrieb für jeden Tab `L`/`N`/`O`/`P`, für `ZA` also
falsch. Die **bereitgestellte** Version im Google-Konto hatte diesen Fehler offenbar
nicht: `claude` steht in `ZA!O`, `in progress` in `ZA!Q` — Signatur-Strings von
`fillFunnelSheet()`, beide in den ZA-richtigen Spalten (Zeilen 17–38). Veraltet war die
Repo-Datei. Sie ist angeglichen, aber **nicht ungeprüft in den Script-Editor kopieren.**

`ZA!N10` enthielt ein einzelnes `claude` unklarer Herkunft in der Quell-Spalte; am
2026-12-06 geleert, sonst nichts verändert. Die Datums-Dubletten in `ZA!L3:L16`
(dasselbe Datum wie in `M`) sind Reste aus einem früheren Zustand und bleiben
unangetastet, weil `L` in `ZA` ohnehin unbenutzt ist.

## In welche Tabs importiert wird — nur die vor „Winning Products"

Vorgabe von Jeannine. Tab-Reihenfolge im Funnel Sheet, am 2026-12-07 ausgelesen:

```
0  FI                 <- Import
1  ZA                 <- Import
2  Winning Products   <- Schnitt
3  NL/BE new
4  FRCA
5  SE
6  UK
7  NLBE
8  Relaunch Jan
9  Black Friday
10 Iterations
```

Importiert wird also **nur in `FI` und `ZA`**. Steht in `config/automation.config.json` →
`sheet.import_tabs`; `agent/gsheets.py` → `funnel()` liefert nur diese, und `write_m()`
weist jeden anderen Tab ab. `SE` und `UK` nie.

Nicht mit `sheet.tabs` verwechseln — das ist die Liste der Bild-Routine (Übersetzen) und
umfasst weiterhin `FI`, `FRCA`, `ZA` und `NL/BE new`.

## fetch_ad.js — was am 2026-12-07 wirklich kaputt war

Drei verschiedene Fehler, alle gemessen, nicht vermutet:

1. **Die Ad-Daten stehen nicht im ersten HTML.** Die Seite holt sie nach. Das alte Skript
   wartete fest (8 s + networkidle + 2 s) und meldete danach „Ad entfernt". Jetzt wird
   gewartet, **bis** `original_image_url` da ist, bis zu 120 s.
2. **`page.content()` wirft**, solange die Seite navigiert („Unable to retrieve content
   because the page is navigating"). Diese Ausnahme riss den ganzen Lauf ab und sah
   ebenfalls wie „Ad entfernt" aus. Wird jetzt pro Runde abgefangen.
3. **`active_status=all` ist Pflicht.** Ohne den Parameter filtert die Werbebibliothek auf
   „nur aktive Anzeigen"; bei einer ausgelaufenen Ad steht dann
   *„Geen van de advertenties voldoen aan je zoekcriteria"* auf der Seite und die
   Bilddaten kommen nicht mit — obwohl die Detail-Karte mit ID, Laufzeit und
   „Niet-actief" sichtbar ist.

Dazu eine **neue Gefahr, die der Parameter mitbringt**: mit `active_status=all` rendert
`?id=<ID>` manchmal die **Trefferliste des ganzen Werbekontos** statt der einen Ad.
Gemessen: ID `1104220775905990` lieferte so **29 Bilder**, die alle als Quell-Ads dieses
einen Produkts in Drive gelandet wären. Deshalb bricht das Skript ab, sobald mehr als
**10** verschiedene Bilder auf der Seite stehen, und lädt nichts herunter.

### Was noch NICHT gelöst ist

Mehrere IDs liefern auch nach 120 s nichts (`1690716285825361`, `2255698348626243`,
`2190983491771299`, `1106374598981037`) — und zwar reproduzierbar, obwohl dieselben IDs
am 2026-12-06 funktioniert haben. Andere IDs liefern sofort nach 2 s das Original in
voller Auflösung (`3413000482422825` → 1528 × 2048 px, besteht `check_image_size.py`).
Woran der Unterschied liegt, ist offen. Die Routine muss damit rechnen, dass ein Teil der
Links nicht geholt werden kann, und das im Bericht nennen statt zu behaupten, es sei
erledigt.

## Was offen ist

- Ob `apps-script/Code.gs` jetzt wirklich dem bereitgestellten Code entspricht, ist
  **nicht** geprüft. Dafür müsste der Code aus dem Script-Editor einmal hierher kopiert
  und verglichen werden. Bis dahin ist die Datei nur die beste bekannte Annäherung.
- Warum ein Teil der Ad-IDs keine Mediendaten liefert (siehe oben).
