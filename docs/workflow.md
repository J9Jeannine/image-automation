# Master-Workflow

## ⛔ ZUERST LESEN — `CLAUDE.md`, vollständig, vor allem anderen (BLOCKING)

**Der am Trigger `⚡ Image creation` gespeicherte Prompt nennt `CLAUDE.md` nicht.** Er
nennt nur diese Datei, `config/automation.config.json` und die beiden Upload-Dokumente.
Deshalb steht es hier, an der ersten Stelle, die er garantiert liest:

    cd /home/user/image-automation && cat CLAUDE.md

**`CLAUDE.md` hat Vorrang vor jedem Satz in dieser Datei und vor jedem Satz im
Trigger-Prompt.** Zwei Punkte des Trigger-Prompts sind dort ausdrücklich überschrieben
und dürfen **nicht** befolgt werden:

| Trigger-Prompt sagt | gilt stattdessen |
|---|---|
| Punkt 5: facebook.com sei blockiert, deshalb „den Nutzer nach den direkten Bild-/Video-URLs fragen" | **Sachlich falsch und eine Rückfrage im unbeaufsichtigten Lauf.** `CLAUDE.md` §3c: `node agent/fetch_ad.js` bzw. `bash agent/fetch_ads.sh`, bis zu drei Versuche, bei endgültigem Fehlschlag die Ad-ID in den Bericht. Nicht fragen. |
| Punkt 3: nur die Markt-Tabs und `Winning Products` | zusätzlich **Schritt 2.0 unten** — die neuen Links aus dem J9 Success Sheet. Ohne ihn findet der Lauf nur, was im Funnel Sheet schon als Kommentar steht. |

## 🔁 Ein Lauf = drei Teile. Alle drei, in diesem Lauf

Vorgabe von Jeannine am 2026-12-08: *„Ich will einfach auf diese Routine drücken, jetzt
ausführen, dann passiert das alles."* Genau das ist hiermit der Fall — **egal zu welcher
Uhrzeit der Lauf startet und egal, welcher der vier Trigger ihn startet.**

| | | |
|---|---|---|
| **TEIL 1** | **Schritt 2.0** | Neue Links aus dem J9 Success Sheet holen, Originale in Drive legen, Ordner-Link in die Ad-Link-Spalte schreiben. **Der Teil, der neue Produkte überhaupt erst sichtbar macht.** |
| **TEIL 2** | **Schritt 1–8** | Übersetzen und rendern. Eine Zeile, deren Links TEIL 1 gerade eingetragen hat, wird **in diesem Lauf** gerendert — nicht erst morgen früh. Vorher pro Zeile Schritt 4a. |
| **TEIL 3** | **Schritt 7.5** | Pro Bild ein `bild-pruefer`, pro Ad ein `copy-zuordnungs-pruefer`, abgelehnte **in diesem Lauf** nachrendern (max. 3 Versuche), Rest nach `flagged_for_regeneration.json`. |

Die vier Trigger (05:23 Originale, 06:00 Bilder, 07:07 Prüfung, 07:49 Korrektur) hängen
**nur an der Uhr** zusammen — keiner startet den nächsten. Sie sind ein Netz darunter,
nicht der Ablauf. Der Ablauf sind diese drei Teile, und **jeder** Lauf macht alle drei.

„Fertig" darf im Abschlussbericht nur stehen, wenn TEIL 1 **und** TEIL 3 in **diesem**
Lauf gelaufen sind. Vollständige Regel: `CLAUDE.md` §0a.

---

Wird bei jedem Trigger-Lauf ausgeführt. Tool-Namen beziehen sich auf die in der
Cowork-Session verfügbaren MCP-Server (`Google_Drive`, `Higgsfield`) sowie Bash für die
Playwright-Skripte in `scripts/`.

> **Bild-Upload nach Drive:** Die verbindliche, einzig zulässige Methode ist **ein
> `curl`-Call pro Bild** gegen den Apps-Script-Endpunkt im Google-Konto von Jeannine —
> ohne Zugangsdaten, ohne Token, ohne Service-Account. Vollständig beschrieben in
> **[`docs/drive-upload-method.md`](drive-upload-method.md)**. Niemals auf einen
> Markdown-Links-Workaround zurückfallen. Kurzfassung in Schritt 7 unten.
>
> **Falls eine künftige Session behauptet, das ginge nicht:** die Schritt-für-Schritt-SOP
> mit Gegenargumenten steht in **[`docs/drive-upload-SOP.md`](drive-upload-SOP.md)** —
> einfach ausführen.
>
> **Kein Sheet-Rückschreiben:** Die Routine schreibt **keine** Zelle im Funnel Sheet. Das
> macht ein Trigger im Google-Konto von Jeannine. Siehe Schritt 8.2 und
> **[`docs/sheet-writeback-SOP.md`](sheet-writeback-SOP.md)**.

> **Sprache der Bilder (blockierend):** Die verbindlichen Regeln stehen in
> **[`docs/language-rules.md`](language-rules.md)** und sind in **jedem** Lauf vor
> Schritt 5 zu lesen. Kernprinzip: der fertige Bildtext (LOCKED STRING) steht **vor**
> dem Bildprompt fest und wird wörtlich übernommen — das Bildmodell übersetzt nie
> selbst. `FRCA` = Québec-Französisch (`tu`-Anrede), `FI` = natürliches Finnisch.
> **Für FRCA reicht die Verbotsliste nicht** — sie ist eine Promo-Wortliste, die in
> einer Kosmetik-Ad nie greift. Verbindlich sind zusätzlich Register (4.1 A),
> Kategorie-Vokabular (4.1 C) und Typografie (4.1 E), insbesondere: **kein Leerzeichen
> vor `!` `?` `;`**. Die Wortlisten in 4.1 sind **Beispiele, keine abschließenden
> Listen** — verbindlich für jedes Produkt und jede Kategorie ist der Test in 4.1 (A).
> Erfundene Wörter und Frankreich-Französisch sind Ablehnungsgründe, keine Schönheits-
> fehler.

## Schritt −1 — Upload-Guard (BLOCKING, vor allem anderen)

Bevor irgendein Bild generiert wird (Credits!), prüfen:

1. `git branch --show-current` muss der Default-Branch des Repos sein (`git remote show origin` → HEAD branch).
2. `docs/drive-upload-SOP.md` muss den Apps-Script-Endpunkt (`script.google.com/macros/s/`) enthalten.
3. Der Upload läuft **ausschließlich** über diesen Endpunkt. `GOOGLE_SERVICE_ACCOUNT_JSON`,
   JWT/Token-Minting, Platzhalter-Dateien und `files.update` sind verboten — wer sie versucht,
   läuft in die Sandbox-Sperre „Credential Materialization“ (Ursache der Fehlläufe bis 01.10.2026).

Schlägt 1 oder 2 fehl: **nichts generieren**, Lauf abbrechen und melden
„Upload-Guard: Fix nicht im Default-Branch“.

**Regel für jede Fix-Session:** Änderungen an Workflow/SOP immer in den Default-Branch
(`claude/adoring-fermat-ikg9pb`) mergen. Ein Fix, der nur auf einem Nebenbranch liegt, ist für die
Routine nicht vorhanden.

## Schritt 0 — Config-Guard

1. `config/automation.config.json` aus diesem Repo lesen.
2. Bleibt ein Pflichtfeld unklar (z. B. `foundation_documents.*` fehlt, obwohl
   `foundation_phase.mode` das braucht) → Lauf für die betroffene Teil-Phase überspringen
   und das im Abschlussbericht (Schritt 8) vermerken, statt hart abzubrechen — die
   Kernübersetzung (Schritte 1-5) ist unabhängig von der Foundation-Phase lauffähig.
3. Sonst weiter mit Schritt 1.

## Schritt 1 — Trigger

Erfolgt automatisch durch die Routine (siehe `automation/trigger-prompt.md`), Cadence
laut `config/automation.config.json` → `cadence` (Default: täglich).

## Schritt 2 — Sheet lesen & neue Ad-Links finden

### Schritt 2.0 — ZUERST: neue Links aus dem J9 Success Sheet holen (BLOCKING, vor allem anderen in Schritt 2)

**Neu am 2026-12-08. Vorgabe von Jeannine, wörtlich:**

> *„Wenn ich die Routine starte, sollen auch die Links geguckt werden. Welche neuen Links
> haben wir denn in diesem General Success Sheet, die jetzt gepackt werden müssen in
> diesen Folder, damit die dann eben übersetzt werden können. Und das passiert eben
> nicht. … Die Agenten sollen noch an die Routine angeknüpft werden: wenn die Routine
> startet, laufen die Agenten erstmal zuerst. Die gucken, okay, welche neuen Links müssen
> reingetan werden."*

**Das lief vorher nur im Trigger `COMPETITOR ADS` (05:23) und sonst nirgends.** Startet
jemand die Routine selbst, findet dieser Lauf nur, was im Funnel Sheet schon als
Kommentar-Thread steht — neue Produkte aus dem J9 Success Sheet sieht er nicht, ihre
Original-Bilder liegen in keinem Ordner, und es gibt nichts zu übersetzen. Deshalb ist
das jetzt **Teil der Haupt-Routine** und läuft vor allem anderen in Schritt 2.

**Es wird dafür kein einziges Bild gerendert und kein Higgsfield-Credit verbraucht.**

### Dafür gibt es ein Kommando — nicht mehr von Hand (seit 2026-12-09)

```bash
python3 scripts/import_originale.py              # alles, was offen ist
python3 scripts/import_originale.py --trocken    # erst zeigen, nichts schreiben
python3 scripts/import_originale.py --j9 229     # nur eine J9-Zeile
```

Das Skript macht die Punkte 1 und 4 bis 8 unten in einem Durchgang: Arbeitsliste holen,
Bilder gedrosselt abrufen, MD5-deduplizieren, Ordner anlegen **oder umbenennen**,
nur Fehlendes hochladen, `QUELL-COPY_<Konkurrent>.json` daneben legen, nachzählen und
die Ad-Link-Spalte füllen. **Exit 0** = alle Zeilen vollständig, **Exit 1** = Lücke (die
Nummern stehen im Bericht), **Exit 2** = nichts offen. Punkt 2 (`zeilen-matcher`) bleibt
Sache des Laufs — das Skript ordnet nichts zu, was `gsheets.offen()` nicht eindeutig
zugeordnet hat.

**Warum es das gibt.** Vorgabe von Jeannine am 2026-12-09: *„siehst du dass wenn die
routine startet dass dann davor die agenten laufen sollen die die links aus dem j9
success sheet nehmen sollen und die bilder im drive ordner speichern sollen als comp
bilder? wieso wurde das nicht gemacht, wo ist der haken"* — der Haken war, dass dieser
Schritt **nur als Prosa hier stand**. Acht Einzelschritte, die jeder Lauf selbst in der
richtigen Reihenfolge zusammensetzen musste, und beim ersten Sonderfall (leere Spalte G)
brach er ab. Dieselbe Lage wie bei der Zeilen-Sperre (Schritt 2a) und der
Vollständigkeitsprüfung (Schritt 7.2), bevor es dafür Skripte gab.

**Zwei Dinge, die das Skript selbst absichert:**

- **Leere Spalte G blockiert nicht mehr.** Ist unser Produktname noch nicht entschieden,
  heißt der Ordner nur `<Konkurrent>` und die Bilder landen trotzdem darin. Sobald
  Spalte G gefüllt ist, wird er **umbenannt** auf `<Konkurrent> - <Produktname>`, nicht
  ein zweiter angelegt. Vorher entstand aus leerem G der Name `silvaya - ` mit hängendem
  Trennstrich — und weil `gsheets.offen()` den Ordner **genau über diesen Namen** sucht,
  hätte der nächste Lauf einen zweiten Ordner angelegt und alles erneut hochgeladen:
  derselbe Schaden wie am 2026-08-28 mit `Dermaflex`/`dernaflex2`.
- **Nachgereichte Links sind ein Einzeiler.** Kann eine AfterLib-UUID nicht aufgelöst
  werden, schickt Jeannine die Facebook-Links, und sie werden **hinten angehängt**, damit
  die Nummern der schon abgelegten Bilder gleich bleiben:

  ```bash
  python3 scripts/import_originale.py --j9 229 \
      --ids "https://www.facebook.com/ads/library/?id=123, 456"
  ```

### Unaufgelöste AfterLib-UUIDs: die REST-API löst sie auf — in jedem Lauf

**Seit Dezember 2026 stehen in J9 Spalte C ausschließlich AfterLib-Links** — gemessen am
2026-12-09 an den Zeilen 225 bis 229: kein einziger Facebook-Link mehr. Ohne einen Weg,
eine UUID aufzulösen, fällt damit **jede neue Zeile** aus der Arbeitsliste.

**Seit dem 2026-12-10 ist dieser Weg die REST-API, nicht mehr der MCP-Konnektor.**
Der Konnektor ist an die Session gebunden: am 2026-12-10 stand er auf `connected: true`
bei `enabledInChat: false`, und kein `mcp__AfterLib__*` war geladen. Ein unbeaufsichtigter
Lauf kann daran nichts ändern — er kann keinen Konnektor einschalten und niemanden fragen
(CLAUDE.md §0). Ein **API-Schlüssel** ist nicht an die Session gebunden: er steht als
Secret `AFTERLIB_API_KEY` in der Cloud-Umgebung `J9 Images` und ist in jedem geplanten
Lauf da.

Vollständige SOP: **`docs/afterlib-api-SOP.md`**. Client: `agent/afterlib_api.py`.

```bash
# einmal pro Lauf: Verbindung, API-Version und Credits pruefen
python3 agent/afterlib_api.py pruefen

# offene UUIDs aufloesen -- schreibt sie zugleich in config/afterlib_map.json
python3 agent/afterlib_api.py aufloesen <uuid> <uuid> ...

# danach laeuft die Zeile normal durch
python3 scripts/import_originale.py --j9 <zeile>
```

`agent/afterlib.py` → `ad_ids()` macht Schritt zwei inzwischen **von selbst**: findet der
Parser eine UUID, die die Map nicht kennt, und steht `AFTERLIB_API_KEY` in der Umgebung,
holt er die `adLibraryId` über die API nach und schreibt sie in die Map. Die Map ist damit
nur noch ein Cache, keine Voraussetzung mehr. Der Commit der Map ist weiter sinnvoll
(spart Aufrufe), aber kein Blocker: eine nicht gepushte Map kostet ab jetzt nur noch
Credits, nicht die ganze Zeile.

#### Die Bilder kommen aus `media-download`, nicht aus einer Vorschau

Der eigentliche Gewinn der API ist nicht die ID, sondern die Datei:

```bash
python3 agent/afterlib_api.py bilder <uuid> <lokaler_zielordner>
```

`POST /v1/ads/<uuid>/media-download` mit `{"assetId": N}` liefert eine `downloadUrl` auf
die **Originaldatei**, die der Werbetreibende hochgeladen hat. Damit entfällt für
AfterLib-Links der ganze Playwright-Umweg über facebook.com und dessen Bot-Schutz.

- Der Link ist ein **Einmal-Link mit 2 Minuten Gültigkeit**. Sofort laden, nie speichern,
  nie weitergeben — dieselbe Disziplin wie bei den fbcdn-Links (CLAUDE.md §3b).
- `primaryMedia.url` und `media[].previewUrl` sind **Vorschauen** unter 600 px und
  verletzen §2a. Nie herunterladen.
- Rate Limit 120 pro Schlüssel / 600 pro Konto je 60 s; der Client drosselt auf 90 und
  wartet bei 429 die Sekunden aus `Retry-After` ab.

**Das dürfen die Unter-Agenten selbst.** `python3 agent/afterlib_api.py` ist `Bash`, kein
Konnektor — CLAUDE.md §0 Punkt 2 greift nicht. Der Agent `ad-bild-holer` nimmt bei einem
AfterLib-Link deshalb die API und bei einem Facebook-Link weiter `agent/fetch_ad.js`.

#### Fehlt der Schlüssel, wird nicht gesucht

```bash
test -n "${AFTERLIB_API_KEY:-}" && echo vorhanden || echo FEHLT
```

Fehlt er, oder antwortet die API mit `402 PAYMENT_REQUIRED` (Credits leer), gehört das
als Befund in den Bericht — mit diesem Satz:

> `AFTERLIB_API_KEY` fehlt in der Umgebung `J9 Images`. Deshalb konnten die UUIDs
> <…> nicht aufgelöst werden. Bitte den Schlüssel als Secret hinterlegen; der nächste
> Lauf holt die Ads dann selbst.

**Und dann wird nichts ersetzt.** Kein `agent/search_ads.js`, keine Suche in der
öffentlichen Werbebibliothek, kein „ähnliches" Bild. Am 2026-12-10 hat genau dieser
Rückfall für `frimod`/Rovelle **9 von 20** Ads geliefert und vier Bilder eines fremden
Produkts (Purixin, Gicht) in den Originale-Ordner gebracht. Jeannine dazu: *„wir wollen
keine anderen komischen Bilder haben sondern sollen die original bilder sein"*. Eine
fehlende Ad ist ein Befund; ein fremdes Bild im Ordner ist ein Schaden, der sich durch
die ganze Zeile zieht — er landet im LOCKED STRING, im Render und in der Ad-Copy.

`agent/search_ads.js` bleibt ausschließlich für Zeilen, die **gar keinen** AfterLib-Link
haben.

**Was nicht funktioniert und nicht weiter probiert werden soll:** die öffentliche Seite
`https://app.afterlib.com/ads/<uuid>` antwortet mit HTTP 200 und dem Titel „Shared ad",
zeigt aber *„This ad didn't load — Sign in"* und fragt die Ad-Daten gar nicht ab, solange
keine Clerk-Sitzung besteht. Ein echter Browser hilft hier also **nicht** — anders als bei
facebook.com (§3c). Der Weg ist die dokumentierte API mit Schlüssel, nicht das Umgehen
der Anmeldung.

### Notlösung, wenn der Konnektor fehlt und es nicht warten kann

Offen ist die Werbebibliothek selbst. Wer den Werbetreibenden kennt — und den kennt man
aus `page_name` einer **einen** aufgelösten Ad —, findet dort dessen Ad-IDs:

```bash
node agent/search_ads.js --term "<Produktname>" --country SE --max 30
node agent/search_ads.js --page-id <id> --country SE
```

**Das ordnet aber keine gefundene Ad einer UUID zu und darf es nicht.** Ein
Werbetreibender schaltet mehr Ads als Jeannine verlinkt; welche zehn gemeint sind, sagt
nur ihre Liste. Die gefundenen IDs gehören in den Bericht, damit Jeannine bestätigen oder
die Links nachreichen kann — nie ungefragt in den Ordner.

**Die Suche hat genau einen Schuss pro Zeitfenster.** Gemessen am 2026-12-09: der erste
Aufruf lieferte 18 Ad-IDs, die **vier** darauf folgenden Aufrufe (mit 8 s Pause) jeweils
**0** — die Werbebibliothek drosselt den Suchendpunkt nach dem ersten Treffer deutlich
härter als die Detailseite einer einzelnen Ad. Anders als bei `fetch_ad.js` bringen
Wiederholungen hier also **nichts**. Deshalb: das Ergebnis des ersten Aufrufs **sofort
wegschreiben** und weiterverwenden, nicht erneut suchen. Kommt 0 zurück, ist das kein
Beweis, dass es keine Ads gibt.

**Was so in den Ordner kommt, bleibt vorläufig.** `scripts/import_originale.py --ids`
schreibt die betroffenen Ad-IDs als `_herkunft.nachgereicht` in
`QUELL-COPY_<Konkurrent>.json`, zusammen mit `soll_laut_sheet`. Sobald der
die AfterLib-API die UUIDs auflöst, **gegen diese Liste prüfen**: stimmen die IDs
überein, ist der Satz bestätigt; steht dort eine ID, die in der aufgelösten Liste nicht
vorkommt, ist es die falsche Ad und sie muss weg. So korrigiert sich die Notlösung
selbst, statt stillschweigend zum Dauerzustand zu werden.

1. **Arbeitsliste holen:**

   ```bash
   cd /home/user/image-automation && python3 agent/gsheets.py offen
   python3 agent/gsheets.py uebersprungen
   ```

   `offen` liefert fertig zugeordnet, was zu tun ist: Zeilen, die **neu** sind
   (J9 > Baseline 223) **oder** deren Originale-Ordner unvollständig ist. Pro Eintrag:
   `tab`, `funnel_row`, `our_name`, `competitor`, `ad_ids`, `afterlib_unresolved`,
   `soll`, `ordner_name`, `ordner_id`, `bilder_vorhanden`, `grund`.
   `uebersprungen` nennt jede neue J9-Zeile, die `offen` liegen gelassen hat, mit Grund.
   **Jeder Eintrag kommt in den Bericht**, zugeordnet wird dort nichts.

   **Die Liste wird nicht erweitert** und keine alte Zeile nachgeladen: eine Regel
   „Ad-Link-Spalte ist leer" hätte am 2026-12-07 **123 Zeilen mit rund 900 Ad-IDs**
   erfasst — die ganze Historie, die Jeannine von Hand gemacht hat. Ausdrücklich nicht
   gewollt.

2. **Zuordnung gegenprüfen:** pro Eintrag ein Agent `zeilen-matcher` mit J9-Zeile,
   Spalte A und B. Widerspricht er dem Eintrag aus Punkt 1, wird **nichts** zugeordnet
   und der Widerspruch gemeldet. Nie raten.

3. **Beide Linkformen in J9 Spalte C sind richtig:**
   `https://www.facebook.com/ads/library/?id=<ziffern>` und, seit Dezember 2026,
   `https://app.afterlib.com/ads/<uuid>`. `agent/afterlib.py` übersetzt die UUID über
   `config/afterlib_map.json` in die Meta-Ad-Library-ID; was dort fehlt, holt es seit dem
   2026-12-10 selbst über die REST-API nach, sofern `AFTERLIB_API_KEY` gesetzt ist. Beides
   passiert in `offen` von selbst. Steht danach noch etwas in `afterlib_unresolved`, ist das
   **kein** Grund zu überspringen, sondern ein Befund für den Bericht — die Zeile wird mit
   den bekannten IDs abgearbeitet und es wird **nichts** ersatzweise gesucht.
   Die AfterLib-**Vorschau** ist 600 × 600 px und verletzt §2a; das Originalbild kommt aus
   `POST /ads/<uuid>/media-download` (`docs/afterlib-api-SOP.md`).

4. **Bilder und Copy holen — GEDROSSELT.** Pro Zeile EIN Agent `ad-bild-holer`:

   ```bash
   bash agent/fetch_ads.sh /tmp/ads/<j9_row> <ad_id_1> <ad_id_2> ...
   ```

   Das Skript nimmt höchstens 3 gleichzeitig und wiederholt Fehlschläge einzeln, bis zu
   drei Runden. **Keinen Agenten pro Link starten und nichts mit mehr Parallelität** — am
   2026-12-07 gemessen: 8 gleichzeitige Abrufe ließen 6 im Bot-Schutz hängen, dieselben
   einzeln liefen durch (§3c).

5. **Ordner anlegen bzw. ergänzen und hochladen**, in der Reihenfolge der Links aus J9
   Spalte C, ab 1 durchnummeriert (ein Karussell belegt mehrere Nummern):

   ```bash
   python3 agent/gdrive.py folder <drive.originale_folder_id> "<ordner_name>"
   python3 agent/gdrive.py upload <ordner_id> "<n>_<Konkurrent>_comp.jpg" "<original_image_url>"
   ```

   Ist `ordner_id` schon gesetzt, diesen nehmen und **nur ergänzen**: vorhandene Dateien
   nicht erneut hochladen, nicht überschreiben. Von Jeannine gelöschte Quellbilder bleiben
   gelöscht, die Lücke in der Nummerierung ist kein Fehler.

6. **Quell-Copy mitspeichern — Pflicht.** Die Ad-Copy steht nur in der Werbebibliothek und
   die Links verfallen; Schritt 7.3 braucht sie später:

   ```bash
   python3 agent/build_quellcopy.py /tmp/ads/<j9_row> /tmp/ads/<j9_row>/quellcopy.json <ad_id> ...
   python3 agent/gdrive.py doc <ordner_id> "QUELL-COPY_<Konkurrent>.json" /tmp/ads/<j9_row>/quellcopy.json
   ```

7. **Vollständigkeit prüfen — blockierend:**

   ```bash
   python3 scripts/check_completeness.py originale <ordner_id> "<Konkurrent>" --soll <soll>
   ```

   Exit 1 nennt die fehlenden Nummern: einmal über Punkt 4 erneut versuchen, danach im
   Bericht benennen. **Nie „erledigt" melden, wenn hier Exit 1 steht.**

8. **Ad-Link-Spalte schreiben** (nur wenn Punkt 7 Exit 0 ergab oder mindestens ein Bild
   hochgeladen wurde):

   ```bash
   python3 agent/gsheets.py write-m "<tab>" <funnel_row> <ordner_id> "<Konkurrent>"
   ```

   Ein Link, Anzeigetext der Konkurrenzname, wie die Zeilen darüber. **Die Spalte ist
   nicht überall `M`** — in `ZA` ist es `N`; das Skript wählt sie selbst, nie vorgeben.
   War sie schon gefüllt, nicht überschreiben.

**Erst danach** weiter mit dem Rest von Schritt 2. Die so neu gefüllte Ad-Link-Spalte ist
ab sofort eine gültige Quelle für diesen Lauf — die Zeile wird also im selben Lauf
übersetzt und gerendert, nicht erst morgen.

Fehlt ein Agent (`Agent type '<name>' not found`), wird er **nicht** nachgebaut: als
ersten Punkt des Berichts melden und die Zeile mit ausdrücklichem Hinweis ohne ihn
abarbeiten (§2d).

Der Trigger `COMPETITOR ADS` (05:23) bleibt als Netz darunter und tut dasselbe; er ist
nicht mehr die **einzige** Stelle.

> **ZWEI QUELLEN, VERSCHIEDENE SPALTEN — nicht vermischen.**
> Dieser Schritt 2 beschreibt die **Markt-Tabs `FI`, `FRCA`, `ZA` und `NL/BE new`**:
> Kommentare auf Spalte **M**, Produktname aus **G**, Rückschreiben nach **L/N/O/P**.
> **Ausnahme `ZA`:** dieser Tab hat eine Spalte mehr (`K`), ab `L` ist alles um eins
> nach rechts verschoben — Kommentare auf **N**, Rückschreiben nach **M/O/P/Q**.
> Spalte nie fest annehmen, sondern aus `config/automation.config.json` →
> `sheet.tabs.<tab>.ad_links_column` lesen (CLAUDE.md §4a).
> Der Tab **`Winning Products`** hat **andere Spaltenbuchstaben**: Kommentare auf
> Spalte **D**, Produktname aus **C**, Rückschreiben nach **G/H/I**. Für ihn gilt
> **Anhang A** am Ende dieser Datei — nichts aus Schritt 2 bis 8 mit den hier
> genannten Spaltenbuchstaben darf auf ihn angewendet werden.
> **Jeder Lauf prüft beide Quellen.**

Datenquelle ist **kein** freies Ad-Library-Suchergebnis, sondern das bestehende
`config/automation.config.json` → `sheet.id` ("Funnel Sheet").

1. Für jeden Tab in `sheet.tabs` (`FI`, `FRCA`, `ZA`, `NL/BE new` → Marktcode `NLBE`):
   a. `Google_Drive.read_file_content` mit `includeComments: true` auf `sheet.id`
      aufrufen (bzw. den entsprechenden Tab, falls das Tool Tab-Auswahl unterstützt).
   b. Zeilen ab `tabs.<TAB>.start_row` bis zur letzten befüllten Zeile durchgehen.
   c. Pro Zeile: existiert an der Zelle in Spalte `sheet.columns.ad_library_links_comment_column`
      (M) ein Kommentar-Thread? Falls ja: **Head-Post-Inhalt UND alle Replies** als
      Ad-Library-Permalinks sammeln (mehrere Team-Mitglieder posten oft in derselben
      Zelle nacheinander — nichts davon verwerfen).
   d. **Kein Kommentar-Thread, aber ein Drive-Ordner-Link im Zellwert?** Dann ist der
      Ordner die Quelle. Das ist der zweite reguläre Weg, kein Sonderfall: die Routine
      `COMPETITOR ADS - J9 Success Sheet` legt die Quellbilder fertig in Drive ab und
      schreibt den Ordner als `=HYPERLINK("https://drive.google.com/drive/folders/<ID>";"<Name>")`
      nach M. Vorgehen:
      - Ordner-ID aus dem Zellwert ziehen (Formel **und** Hyperlink-Ziel prüfen — je
        nachdem, wie die Zelle gesetzt wurde, steht der Link in `=HYPERLINK(...)` oder
        in `cell.hyperlink.target`).
      - Den Ordner auflisten und **alle** Bilddateien als Quell-Ads übernehmen, in der
        Reihenfolge ihrer Dateinamen (`1_<Konkurrent>_comp.jpg`, `2_…`, …).
      - Ad-Library-Permalinks gibt es in diesem Fall nicht. **Schritt 4 entfällt für
        diese Zeile** — die Bilder liegen schon vor. Weiter mit Schritt 4, Punkt 5
        (Dedup-Check) und dann Schritt 5.
      Stehen **beide** da (Kommentar-Thread *und* Ordner-Link), hat der Kommentar-Thread
      Vorrang; der Ordner wird dann ignoriert.
2. Gegen `<Projektordner>/<market_code>/State/processed_comments.json` in Drive
   abgleichen: pro Zeile einen Hash/Fingerprint des kompletten Kommentar-Threads
   (Head-Post + alle Reply-Inhalte) speichern. Nur Zeilen mit einem **neuen oder
   geänderten** Fingerprint gegenüber dem letzten Lauf weiterverarbeiten. Ist nichts neu:
   Lauf beenden, keine weiteren Schritte, keine Chat-Nachricht nötig (kein Spam).
   Für Zeilen aus **1d** (Drive-Ordner statt Kommentar-Thread) wird derselbe State
   benutzt, der Fingerprint aber über **Ordner-ID + die sortierte Liste der Dateinamen
   mit ihren Datei-IDs** gebildet. Kommt später ein Bild in den Ordner dazu, ändert sich
   der Fingerprint und die Zeile läuft erneut — Schritt 2b (Resume) sorgt dafür, dass
   dann nur das fehlende Bild erzeugt wird, nicht der ganze Satz.
2a. **Zeilen-Sperre — verpflichtend, bevor irgendetwas für eine Zeile generiert wird.**
   Grund: zwei gleichzeitig laufende Sessions (z. B. der tägliche 6-Uhr-Trigger und ein
   manueller "Jetzt ausführen"-Lauf) haben bereits einmal dieselbe Zeile parallel
   bearbeitet — Ergebnis: ein kompletter doppelter Bildersatz (12 Bilder), der danach
   wieder überschrieben/gelöscht wurde. Reine Higgsfield-Credits verbrannt, für nichts.
   Dagegen:
   - `<Projektordner>/<market_code>/State/row_locks.json` lesen (existiert die Datei
     nicht, als `{}` behandeln). Schlüssel: `<market_code>!<Zeilennummer>`
     (z. B. `FRCA!56`).
   - Existiert für diese Zeile ein Eintrag **und** ist dessen `locked_at` jünger als
     **30 Minuten**: diese Zeile in diesem Lauf **überspringen**, nichts generieren,
     im Abschlussbericht (Schritt 8) vermerken ("Zeile X übersprungen — durch andere
     Session gesperrt seit HH:MM").
   - Sonst (kein Eintrag, oder Eintrag älter als 30 Minuten = vermutlich abgestürzte/
     hängengebliebene Session): Eintrag mit aktuellem Zeitstempel und Session-Kennung
     schreiben, dann erst mit Schritt 3 für diese Zeile fortfahren.
   - Nach Abschluss dieser Zeile (egal ob erfolgreich, übersprungen wegen Blockierung,
     oder fehlgeschlagen) den Lock-Eintrag für diese Zeile wieder **entfernen**.
   - Diese Sperre ist pro Zeile, nicht global — andere Zeilen im selben Lauf sind davon
     unberührt.

   **Dafür gibt es Code — nicht von Hand machen.** Bis zum 2026-12-07 stand diese Regel
   nur als Prosa hier und es gab nirgends eine Zeile Code dazu (`grep -rn row_locks`
   über alle `.py`/`.js`/`.sh`: nichts). Eine Regel, die jeder Lauf von Hand befolgen
   soll, befolgt irgendwann keiner. Jetzt:

   ```bash
   python3 scripts/row_lock.py acquire <state_ordner_id> "<MARKT>!<zeile>"
   ```

   **Exit-Code auswerten, er ist die eigentliche Antwort:**
   - `0` — Sperre gehört dir, weiter mit Schritt 3.
   - `2` — andere Session hält die Zeile. **Diese Zeile überspringen, nichts
     generieren.** Das Skript liefert im Feld `bericht` den fertigen Satz für
     Schritt 8.
   - `1` — Fehler (Drive nicht erreichbar, `row_locks.json` kaputt). Auch dann
     **nicht generieren**.

   Nach Abschluss der Zeile, in jedem Fall:

   ```bash
   python3 scripts/row_lock.py release <state_ordner_id> "<MARKT>!<zeile>"
   ```

   Was das Skript selbst absichert, damit es nicht umgangen werden muss:
   - Es gibt **nur die eigene** Sperre frei. Eine fremde, frische Sperre bleibt stehen
     (Exit 2) — sonst räumt ein Lauf beim Aufräumen die Sperre des anderen weg.
     Abgelaufene Sperren darf jeder entfernen, dafür ist die TTL da.
   - Es liest nach dem Schreiben zurück. Schreiben zwei Sessions gleichzeitig, merkt
     der Verlierer es (Exit 2) statt still mitzurendern.
   - Die Session-Kennung ist **nicht** der Hostname: der ist hier in jedem Container
     `vm`, zwei Sessions hätten also dieselbe und würden sich durchlassen.
   - `_comment` und `_last_release` in der Datei sind Prosa, keine Sperren; sie bleiben
     beim Schreiben unangetastet.
   - Ist `row_locks.json` kein gültiges JSON, bricht es ab und überschreibt nichts.

   Stand der Sperren ansehen (nur lesen):
   `python3 scripts/row_lock.py show <state_ordner_id>`

2b. **Resume — nur Fehlendes oder als falsch Markiertes generieren, niemals die ganze
   Zeile neu.** Grund: bricht ein Lauf mitten in einer Zeile ab (Credits alle,
   Absturz, Fehler), soll der nächste Lauf nicht bereits fertige, korrekte Bilder ein
   zweites Mal erzeugen — das verbrennt Credits ohne Nutzen. Vor **jeder** Generierung
   (Schritt 3 Produktbild UND jede einzelne Ad in Schritt 5):
   - Zielordner `Translated-Ads/<market_code>/<Lauf-Datum> - <product_name>/` in Drive
     auflisten (existiert er noch nicht, gilt als leer).
   - `<Projektordner>/<market_code>/State/flagged_for_regeneration.json` lesen
     (existiert die Datei nicht, als `{}` behandeln). Schlüssel:
     `<market_code>!<Zeilennummer>!ad<N>` (Produktbild: `...!produktbild`).
   - Existiert `<N>_<Productname>_<countrycode>` (bzw. `_produktbild.jpg`)
     bereits im Zielordner **und** ihr Schlüssel steht **nicht** in
     `flagged_for_regeneration.json`: **nicht neu generieren.** Datei unangetastet
     lassen, für Schritt 8 als bereits erledigt zählen.
   - Fehlt die Datei **oder** ihr Schlüssel steht in `flagged_for_regeneration.json`:
     generieren (bzw. neu generieren). Nach erfolgreichem Upload und bestandener
     Sprach-QA (Schritt 7.5) den Schlüssel aus `flagged_for_regeneration.json`
     entfernen.
   - Erzeugt eine Ad-QA (Schritt 7.5) einen Treffer (falscher Text): den Schlüssel
     dieses Bildes in `flagged_for_regeneration.json` **eintragen**, statt es nur im
     Abschlussbericht zu vermerken — sonst weiß ein späterer Lauf nicht, dass genau
     dieses eine Bild nachgeholt werden muss.
   - Das gilt unabhängig von Schritt 2a: eine durch Zeilen-Sperre übersprungene Zeile
     wird beim nächsten Lauf ganz normal nach dieser Resume-Logik behandelt (nicht
     alles neu, nur was fehlt).
3. Pro zu verarbeitender Zeile zusätzlich lesen:
   - Spalte `sheet.columns.competitor_url` (D) — Competitor-Funnel-/Artikel-Link.
   - Spalte `sheet.columns.product_name` (G) — unser Produktname ("new PR NAME"),
     **exakt wie im Sheet geschrieben** (inkl. ®/™).
   - Spalte `sheet.columns.price_column` (J, "Bundle/deal offer") — die korrekte(n)
     Preisstufe(n) in der Marktwährung (EUR für FI, CAD für FRCA). Fließt in die
     übersetzte Ad-Copy ein, wo der Preis genannt wird.

## Schritt 3 — EIN Produktbild pro Zeile/Produkt erzeugen (nicht pro Ad!)

**Wichtig:** Dieser Schritt läuft genau **einmal pro Zeile/Produkt**, nicht einmal pro
Ad. Das Ergebnis (ein Bild) wird in Schritt 5 für alle Ads dieser Zeile wiederverwendet
— es wird nie neu generiert, nur referenziert.

1. Competitor-Funnel-Seite aus Spalte D per `curl` herunterladen (kein Playwright/Browser
   nötig — in dieser Sandbox funktioniert Chromium über den Proxy ohnehin nicht
   zuverlässig für HTTPS, siehe Caveat in der README) und das größte/Produkt-Bild aus dem
   HTML extrahieren (z. B. per Bildgrößen-Query-Parameter die volle Auflösung anfordern,
   nicht die Thumbnail-Variante).
2. **Vor dem Higgsfield-Call: jeden sichtbaren Text auf der Verpackung/dem Etikett des
   Competitor-Fotos erfassen** — nicht nur den Produktnamen, auch Zusatzzeilen wie
   Produktkategorie, Pflegehinweis, Siegel/Badges (z. B. "SOIN MÉDICAL", "MEDICAL",
   "NATURAL FORMULA"). Für jede dieser Zusatzzeilen einen LOCKED STRING in der
   Zielsprache der Zeile festlegen (siehe `docs/language-rules.md`) — genau wie für den
   Ad-Overlay-Text in Schritt 5. **Dieses Produktbild wird für ALLE Ads der Zeile
   wiederverwendet — steht hier noch fremdsprachiger Verpackungstext, taucht er in jedem
   einzelnen Ad dieser Zeile wieder auf.** Beobachteter Fehler: ein Competitor-Foto mit
   französischem "SOIN MÉDICAL" auf der Tube wurde für eine FI-Zeile wiederverwendet —
   das französische Etikett erschien dadurch unübersetzt in mehreren fertigen
   Finnisch-Ads.
3. Dieses Competitor-Produktfoto **einmalig** per `Higgsfield.generate_image` bearbeiten:
   Produktform/-design/Farben/Licht/Winkel exakt beibehalten, sichtbaren Produktnamen
   durch `product_name` (Spalte G) ersetzen (inkl. ®/™-Handling) und **jede in Punkt 2
   erfasste Verpackungszeile durch ihren LOCKED STRING in der Zielsprache ersetzen** —
   der Prompt bekommt denselben "render exactly, do not translate"-Block wie in
   `docs/language-rules.md` Abschnitt 1. Keine fremdsprachige Verpackungszeile darf
   unverändert durchgereicht werden, auch wenn nur der Produktname als "zu ändern"
   erscheint. **Modell-Parameter `model` immer und direkt `nano_banana_pro`** (siehe
   `config/automation.config.json` → `image_model`) — kein Versuch mit einem anderen
   Modell zuerst.
4. Ergebnis mit dem `Read`-Tool ansehen und jede Verpackungszeile gegen ihren LOCKED
   STRING prüfen (wie in Schritt 7.5), bevor das Bild als Asset gilt.
5. Das Ergebnis ist DAS Produktbild-Asset für diese Zeile — merken (media_id/Job-ID) für
   Schritt 5. Bei mehreren Ads derselben Zeile wird dieses eine Bild wiederverwendet,
   nicht neu erzeugt.

## Schritt 4 — Ad-Links öffnen

> **Kam die Zeile über Schritt 2, Punkt 1d (Drive-Ordner im Zellwert statt
> Kommentar-Thread)?** Dann gibt es keine Permalinks zu öffnen. Die Quellbilder aus dem
> Ordner herunterladen (Drive-Datei-ID → Download), dann direkt zu **Punkt 5
> (Dedup-Check)** springen und weiter mit Schritt 5. Die Punkte 1 bis 4 unten gelten
> nur für Zeilen mit Kommentar-Thread.

Für jeden in Schritt 2 gesammelten Ad-Library-Permalink (Anzahl variiert pro Zeile — so
viele wie im Kommentar-Thread stehen, kein fester Wert):

1. **Zuerst prüfen, ob im M-Kommentar-Thread selbst schon eine direkte
   `fbcdn.net`-Bild-/Video-URL als Reply steht** (der Nutzer kann jederzeit auf den
   Kommentar mit dem direkten Link antworten — das ist der Standardweg, kein Sonderfall).
   Falls ja: direkt per curl herunterladen, fertig.
2. Steht nur der `facebook.com/ads/library/?id=...`-Permalink da (noch keine
   fbcdn.net-Reply): versuchen, ihn per curl zu öffnen.
3. **Korrektur vom 2026-12-06 — der Permalink IST erreichbar, per Browser.**
   Bis hierher stand an dieser Stelle, `facebook.com` sei durch die Netzwerk-Policy
   blockiert. **Das war falsch und hat Jeannine monatelang unnötig Handarbeit gekostet.**
   Gemessen: der Proxy baut die Verbindung auf (`200 Connection Established`), danach
   antwortet **Facebook selbst** mit `403` und einer JavaScript-Challenge
   (`fetch('/__rd_verify_…'); window.location.reload()`). Ein echter Browser löst sie und
   bekommt die Seite. `curl` kann das nicht — von **jeder** IP, auch von einem
   Privatanschluss. Es war nie eine Sperre dieser Sandbox.

   Deshalb gilt: **nicht per `curl` aufgeben, sondern den Browser nehmen.**
   ```
   node agent/fetch_ad.js <ad_library_id> <zielordner>
   ```
   Das Skript benutzt das vorinstallierte Playwright-Chromium und zieht
   `original_image_url` aus dem Quelltext — das unverkleinerte Original. Die im Browser
   **sichtbaren** Bilder sind 600 × 600-Vorschauen (`stp=dst-jpg_s600x600_tt6` in der
   URL); deren Signatur deckt den Größen-Parameter mit ab, `stp=` lässt sich also weder
   streichen noch hochsetzen. Details: `agent/README.md`.

   Das Laden schlägt gelegentlich fehl, obwohl die Ad existiert — bis zu drei Versuche,
   dann melden. Dafür gibt es den Agenten `ad-bild-holer` (`.claude/agents/`): einen pro
   Link, alle parallel.
4. Erst wenn auch der Browser-Weg nach drei Versuchen scheitert: **den Nutzer aktiv
   fragen** (oder darauf hinweisen, dass er direkt im Sheet-Kommentar antworten kann),
   ob er die direkte fbcdn.net-Bild-/Video-URL zu diesem Permalink schicken kann
   (Browser: Rechtsklick auf die Anzeige → "Bildadresse kopieren"). Das ist jetzt der
   Ausnahmefall, nicht mehr der Normalfall — vorher wurde hier **immer** gefragt.
5. **Dedup-Check:** Vor jeder Higgsfield-Generierung den MD5/Hash der heruntergeladenen
   Ad-Bilder innerhalb derselben Zeile vergleichen. Sind zwei Ad-Links bildidentisch
   (kommt vor — Meta zeigt dieselbe Creative unter mehreren Ad-IDs), nur einmal
   generieren und das Ergebnis für beide verwenden, nicht doppelt rendern.
4. Ergebnis: pro Ad ein lokales Bild (per curl heruntergeladen) plus, falls erkennbar,
   Headline/Primary Text der Anzeige.

## Schritt 4a — Originale-Ordner sicherstellen, IM SELBEN LAUF (BLOCKING)

**Neu am 2026-12-08**, zweite Hälfte derselben Beobachtung von Jeannine wie in
Schritt 7.5: *„und dass dann die Folie erstellt wurde mit den originalen
Competitor-Bildern — das hat nicht stattgefunden."*

Das Ablegen der Original-Ads in `<Konkurrent> - <Produkt>` unter
`drive.originale_folder_id` war **nur** die Aufgabe des Triggers `COMPETITOR ADS`
(05:23). Startet jemand `⚡ Image creation` von Hand, ist dieser Schritt nie gelaufen —
dann fehlt der Ordner, und mit ihm fehlen die Quell-Copy und die Vergleichsbilder, die
Schritt 7.4 und 7.5 brauchen. Darauf zu warten, dass morgen früh der richtige Trigger
zuerst dran ist, ist kein Ablauf.

**Deshalb, pro Zeile, vor dem ersten Render:**

```bash
python3 scripts/check_completeness.py originale <ordner_id> "<Konkurrent>" --soll <anzahl ad_ids>
```

- **Exit 0** → weiter mit Schritt 5, nichts tun.
- **Ordner fehlt oder Exit 1** → die fehlenden Nummern **in diesem Lauf** nachholen:

  ```bash
  python3 agent/gdrive.py folder <drive.originale_folder_id> "<Konkurrent> - <Produkt>"
  bash agent/fetch_ads.sh /tmp/ads/<j9_row> <fehlende ad_id> ...
  python3 agent/gdrive.py upload <ordner_id> "<n>_<Konkurrent>_comp.jpg" "<original_image_url>"
  python3 agent/build_quellcopy.py /tmp/ads/<j9_row> /tmp/ads/<j9_row>/quellcopy.json <ad_id> ...
  python3 agent/gdrive.py doc <ordner_id> "QUELL-COPY_<Konkurrent>.json" /tmp/ads/<j9_row>/quellcopy.json
  ```

  `fetch_ads.sh` nimmt höchstens 3 gleichzeitig und wiederholt Fehlschläge einzeln, bis zu
  drei Runden — **keine höhere Parallelität**, sie erzeugt die Fehlschläge selbst
  (`CLAUDE.md` §3c). Eine Datei, die schon im Ordner liegt, wird **nicht** erneut
  hochgeladen und **nicht** überschrieben.

- **Von Jeannine gelöschte Quellbilder bleiben gelöscht.** Eine Lücke in der Nummerierung
  ist dann kein Fehler und wird nicht nachgeholt (Rectafix 7 und 8 am 2026-12-07).
- Schlägt eine ID nach drei Runden fehl: diese Ad **nicht** rendern, die exakte
  Fehlermeldung in den Bericht, kein Ersatzbild erfinden.

## Schritt 5 — Übersetzung/Lokalisierung (Translation Mode)

**Quelle der Wahrheit ist der reale, im Account aktivierte Skill `image-ad-prompt-generator`
— nicht die lokale Kopie in `docs/skills/image-ad-prompt-generator.md`.** Diese Datei ist
nur eine Referenz-Zusammenfassung für den Fall, dass der Skill in der ausführenden
Session einmal nicht geladen ist.

Für **jede einzelne Ad** aus Schritt 4 (nicht gebündelt):

> **VORGESCHALTET UND BLOCKIEREND — Sprachregeln:** `docs/language-rules.md` ist vor
> diesem Schritt zu lesen, in **jedem** Lauf. Kein Higgsfield-Call ohne LOCKED STRING.
> Kurzfassung: der komplette sichtbare Bildtext wird **vorher** in der Zielsprache
> ausformuliert (`FRCA` = Québec-Französisch mit `tu`-Anrede, `FI` = natürliches
> Finnisch), als LOCKED STRING in `State/<product>_<market>_locked_strings.md` festgehalten und wörtlich in den
> Prompt gesetzt. Das Bildmodell übersetzt nichts, ergänzt nichts, korrigiert nichts.
> Kein Wort aus der Quell-Ad geht in den Prompt.

0. **LOCKED STRING erzeugen** (vor allem anderen): jeden sichtbaren Text der Ziel-Ad
   ausformulieren — Headline, Banner, Badge, Störer, CTA, Preisschild,
   Verpackungsaufdruck. Zielsprache aus dem Tab (`FI` → Finnisch, `FRCA` →
   Québec-Französisch, siehe `sheet.tabs.*.language` und
   `language_rules.<market_code>` in der Config). Max. 6 Wörter pro Textelement.
   Gegen die Verbots-/Pflichtliste in `docs/language-rules.md` Abschnitt 4 prüfen,
   **bevor** gerendert wird. Der LOCKED STRING wandert unverändert in die
   `State/<product>_<market>_locked_strings.md` aus Punkt 5.

0b. **FREIGABE — blockierend, vor dem ersten `generate_image`-Call.**
   Vollständige Regel: `docs/language-rules.md` Abschnitt 4a. Zwei Pflichtschritte:

   ```
   python3 scripts/check_locked_string.py <MARKET_CODE> <pfad_zur_locked_strings.md>
   ```

   **Exit-Code 1 = nicht rendern.** LOCKED STRING korrigieren, erneut prüfen. Erst
   bei Exit 0 weiter. Kein Higgsfield-Call, solange das Skript blockiert — das spart
   auch Credits, weil ein sprachlich falsches Bild gar nicht erst entsteht.

   Zusätzlich in die `State/<product>_<market>_locked_strings.md`, eine Zeile **pro Textelement**:
   `FREIGABE 4.1(A): "<Text>" — eigenständig im Québec-Französisch? JA, weil <Grund>`
   Für NLBE `FREIGABE 4.3(A): …` und für ZA `FREIGABE 4.4(A): …` — Wortlaut in
   `docs/language-rules.md` Abschnitt 4a.
   Fehlt der Block, ist die Ad nicht freigegeben. „Alles geprüft" zählt nicht.

   Grund für diesen Schritt: die Sprach-QA in Schritt 8.5 läuft **nach** dem Rendern
   und vergleicht Bild gegen LOCKED STRING. Sie findet nie, dass der LOCKED STRING
   selbst schon Frankreich-Französisch war. Genau dort ist FRCA monatelang
   durchgerutscht.

1. Prüfen, ob die Quell-Anzeige überhaupt ein Produkt zeigt.
   - **Zeigt sie ein Produkt:** das EINE Produktbild-Asset aus Schritt 3 (wiederverwendet,
     nicht neu erzeugt) als Referenz einsetzen — Maßstab/Winkel/Licht an die Ad-Szene
     anpassen.
   - **Zeigt sie kein Produkt:** die Anzeige visuell unverändert lassen, nur den Text
     übersetzen.

   **1a. Das Produktfoto liegt dem Call als BILD bei — blockierend (`CLAUDE.md` §2d).**
   Vorgabe von Jeannine am 2026-12-07, nachdem sie den Lieferordner gesehen hat.
   „Als Referenz einsetzen" heißt: die Datei geht als **Referenzbild** in denselben
   `generate_image`-Call wie die Quell-Ad. Nicht beschrieben, nicht nacherzählt, nicht
   aus dem Gedächtnis des Bildmodells. Der Prompt sagt zusätzlich wörtlich:

   ```
   The product container, its closure/cap, its label layout, every line of label text
   and every seal or badge on the packaging must be copied EXACTLY from the product
   reference image. Do not redesign the packaging. Do not invent label text.
   ```

   **Jede Zeile auf dem Etikett muss im LOCKED STRING stehen.** Eine Etikettzeile, die
   nur im Render auftaucht, ist nach `CLAUDE.md` §1 Punkt 3 ein Ablehnungsgrund — auch
   wenn sie sprachlich einwandfrei ist.

   Belegter Schaden ohne diese Regel: am 2026-12-07 hatte im Lieferordner
   `2026-12-07 - Venosia` das Produktfoto eine **Goldkappe** mit dem Etikett
   „KOLLAGEENI-TUKI TYYNYLLE / Uudelleenrakennus suklaan voimalla" und vier Siegeln.
   Ad 4 und Ad 7 zeigten eine **Silberkappe**, Ad 9 eine **schwarze geriffelte
   Kunststoffkappe**, und Ad 7 trug die frei erfundenen Zeilen „6 tehokasta ainesosaa /
   100 % luonnollinen / Optimaalinen koostumus". Vier von acht Ads, ein und dieselbe
   Zeile, vier verschiedene Flaschen — weil das Produktfoto dem Call nicht beilag und
   das Bildmodell sich das Produkt jedes Mal neu ausgedacht hat.
2. Den `Skill`-Tool mit `skill: "image-ad-prompt-generator"` aufrufen (steht der
   ausführenden Session zur Verfügung, da der Trigger in die reguläre Chat-Session
   zurückspielt) und dabei übergeben: die eine Quell-Ad-Referenz, ggf. die
   Produktbild-Referenz aus Schritt 3 (nur wenn Produkt vorhanden), exakter Produktname
   aus Spalte G, korrekter Preis aus Spalte J (Format nach `docs/language-rules.md`
   Abschnitt 4: `49,99 $` für FRCA, `49,99 €` für FI) und **den LOCKED STRING aus
   Punkt 0** — nicht die Zielsprache als Auftrag, sondern den fertigen Text als Vorgabe.
   Jeder Prompt endet zwingend mit:

   ```
   Render this text EXACTLY as written, character for character, including every accent
   and special character. Do NOT translate it. Do NOT rephrase it. Do NOT correct it.
   Do NOT add any other words, labels, packaging text, price tags, or background signage.
   The image must contain no text other than the strings quoted above.
   Ignore all text visible in the reference image.
   ```

   **Modell-Parameter `model` immer und direkt `nano_banana_pro`** (siehe
   `config/automation.config.json` → `image_model`) — nicht erst ein Standard-/
   Default-Modell versuchen und bei Misserfolg oder schlechtem Ergebnis auf ein anderes
   wechseln. Das direkte Anfordern des Zielmodells verhindert verbrannte Credits durch
   verworfene Zwischenversuche.
3. Ist der Skill in der Session ausnahmsweise nicht auffindbar: ersatzweise nach den
   Regeln in `docs/skills/image-ad-prompt-generator.md` selbst vorgehen und das im
   Abschlussbericht (Schritt 8) vermerken.
4. **Wichtig:** Dieser Skill wird ausschließlich für Übersetzungen (diese Ads) verwendet
   — niemals für Varianten/Iterationen/New Concepts. Das ist Aufgabe der separaten,
   aktuell inaktiven Foundation-Phase (Schritt 6, `docs/skills/foundation-to-higgsfield.md`),
   die einen anderen Skill/Ablauf nutzt. Pro Ad wird **genau ein** Ergebnisbild erzeugt,
   nicht mehrere Varianten.
5. **Keine Textdatei in den Lieferordner.** Der Tages-/Produkt-/Set-Ordner enthält
   ausschließlich Bilddateien. Vorgabe von Jeannine am 2026-09-04: die frühere
   `ad_copy.md` wird dort nicht gebraucht und ist inhaltlich nicht die richtige Ad-Copy.
   Der LOCKED-STRING- und FREIGABE-Nachweis bleibt trotzdem verpflichtend (CLAUDE.md
   Regel 1.5) — er wird als `<product>_<market>_locked_strings.md` nach
   `<Projektordner>/<market_code>/State/` geschrieben, nicht in den Lieferordner
   (`Google_Drive.create_file`, `contentMimeType: text/markdown`,
   `disableConversionToGoogleType: true`, `textContent`).

## Schritt 6 — Foundation-Phase (optional, aktuell inaktiv)

Nur wenn `foundation_phase.mode` ungleich `translation_only`. Regeln:
`docs/skills/foundation-to-higgsfield.md`. Aktuell nicht konfiguriert (keine
Foundation-Dokumente hinterlegt) — Schritt wird übersprungen.

## Schritt 7 — Rendering-Output & Drive-Upload (echte Bilddateien)

Die eigentliche Higgsfield-Generierung passiert bereits in Schritt 5 (ein Call pro Ad,
über den `image-ad-prompt-generator`-Skill). Dieser Schritt betrifft die Maße und die
**verbindliche** Ablage der echten Bilddateien in Drive.

1. **Seitenverhältnis:** Jedes generierte Bild muss exakt das Seitenverhältnis/die Maße
   der jeweiligen Quell-Anzeige haben (z. B. `1:1`, `4:5`, `9:16` — je nachdem, wie die
   Ad in der Ad Library aussieht), nicht ein Standard-Format. Vor dem Higgsfield-Call die
   Maße der Quell-Anzeige bestimmen und als `aspect_ratio` übergeben.

1a. **Mindestgröße 600 × 600 px — blockierend, gilt für JEDE Bilddatei im Lieferordner.**
   Vorgabe von Jeannine am 2026-10-07. Seitenverhältnis und Mindestgröße gelten
   **zusammen**, nicht alternativ:
   - **Jede Seite** (Breite UND Höhe) des fertigen Bildes muss **mindestens 600 px**
     betragen. `300 × 400`, `480 × 600`, `335 × 600` sind damit **ungültig** — auch dann,
     wenn das Seitenverhältnis stimmt und auch dann, wenn die Quell-Anzeige selbst so
     klein war.
   - Das Seitenverhältnis bleibt trotzdem exakt das der Quell-Anzeige. Die Mindestgröße
     wird **nie** durch Beschneiden, Strecken oder ein anderes Format erreicht, sondern
     ausschließlich dadurch, dass größer gerendert/hochskaliert wird.
   - **Richtwert beim Rendern:** lange Seite ~2048 px. Daraus ergeben sich die üblichen
     Zielmaße, alle deutlich über der Grenze:

     | Quell-Format | Zielmaße Render | kurze Seite |
     |---|---|---|
     | `1:1`  | 2048 × 2048 | 2048 ✓ |
     | `4:5`  | 1856 × 2304 | 1856 ✓ |
     | `3:4`  | 1792 × 2400 | 1792 ✓ |
     | `9:16` | 1536 × 2752 | 1536 ✓ |

   - **Nachweis vor dem Upload, pro Datei:** die tatsächlichen Pixelmaße messen, nicht
     schätzen und nicht aus dem `aspect_ratio`-Parameter ableiten:

     ```
     python3 scripts/check_image_size.py <datei> [<datei> ...]
     ```

     **Exit-Code 1 = nicht hochladen.** Das Skript prüft jede Datei einzeln und nennt die
     gemessenen Maße. Erst bei Exit 0 weiter zu Punkt 3 (Upload).
   - **Ist ein Render zu klein:** mit größerem Zielmaß im selben Seitenverhältnis neu
     rendern. Hilfsweise `Higgsfield.upscale_image` — das ändert das Motiv nicht.
   - **Pass-through-Dateien (textlose Ads, Anhang A.5 / Schritt 5.1):** das Motiv bleibt
     unverändert, das ist die stärkere Regel — ein Neurender ist hier weiterhin verboten.
     Liegt eine solche Quelldatei unter 600 px auf einer Seite, wird sie per
     `Higgsfield.upscale_image` auf die Mindestgröße gebracht (kein Neurender, Motiv
     identisch) und das im Abschlussbericht als „hochskaliert, Motiv unverändert"
     ausgewiesen.
   - Die gemessenen Maße jeder hochgeladenen Datei kommen in die State-Datei (wie die
     QA-Transkription in Punkt 5) und in den Abschlussbericht.

2. **Tages-/Produkt-Ordner anlegen:** Pro Lauf einen Ordner
   `<Lauf-Datum YYYY-MM-DD> - <product_name>` (z. B. `2026-07-25 - itzora`) unter
   `Translated-Ads/<market_code>/` erstellen (`Google_Drive.create_file`,
   `mimeType: application/vnd.google-apps.folder`, `parentId` = `drive.translated_ads_subfolders.<market_code>`
   aus der Config). Der Produktname MUSS im Ordnernamen stehen (nicht nur das Datum), damit
   mehrere Produkte am selben Tag unterscheidbar sind.

3. **Bild-Upload — ZWINGEND diese Methode, kein Markdown-Links-Workaround.**
   Der Upload ist **ein einziger `curl`-Call pro Bild** gegen den Apps-Script-Endpunkt im
   Google-Konto von Jeannine. **Keine Zugangsdaten, kein Token, kein Service-Account, kein
   Platzhalter.** Das Script holt die Bild-URL serverseitig selbst — das Bild muss für den
   Upload **nicht** auf die lokale Disk geladen werden (für die Sprach-QA in Punkt 5 schon,
   das ist ein anderer Zweck). Endpunkt und Details:
   `config/automation.config.json` → `upload_method`, Langfassung
   [`docs/drive-upload-method.md`](drive-upload-method.md).

   ```bash
   ENDPOINT="https://script.google.com/macros/s/AKfycbx3em9-sB7jMOXRg58JO94A1muKq1fy-fKT1Vb85Go71RX6K_t5E5kk5EHXRr_pqrXdOQ/exec"

   curl -sS -L "$ENDPOINT" \
     -H "Content-Type: application/json" \
     -d "{\"folderId\":\"${FOLDER_ID}\",\"name\":\"${N}_${PRODUCT}_${MARKET}\",\"url\":\"${CDN_URL}\"}"
   ```

   - `folderId` = Tages-/Produkt-Ordner aus Punkt 2 (bei `Winning Products`: der Set-Ordner).
   - `name` = Dateiname nach dem Schema unten.
   - `url` = CDN-URL des gerenderten Higgsfield-Bildes (muss ohne Login erreichbar sein).
   - **Niemals `-X POST`** — `-d` macht daraus schon einen POST; `-X POST` würde beim
     302-Redirect nach `googleusercontent.com` erneut POSTen und den Call brechen. `-L` ist
     Pflicht.
   - Der frühere Zwei-Schritt-Weg (Platzhalter per Drive-MCP + Service-Account
     `files.update` mit JWT) ist **ersatzlos gestrichen** und darf nicht wieder eingebaut
     werden.

   **Dateibenennung — verbindlich seit 2026-09-04, von Jeannine vorgegeben (unverändert):**

       <laufende Nummer>_<Productname>_<countrycode>

   Beispiel: `1_Pawox_FI`, `2_Pawox_FI`, … bzw. `1_Lumifirm_FI` … `7_Lumifirm_FI`.
   - Laufende Nummer **ohne** führende Null, beginnend bei 1.
   - Produktname mit **großem** Anfangsbuchstaben, auch wenn Spalte C ihn klein schreibt.
   - Ländercode wie im Sheet: `FI`, `FRCA`, `NLBE`, `SE`, `UK`.
   - **Keine Dateiendung im Namen** — Drive leitet sie aus dem MIME-Type ab. Die
     bestehenden Dateien `1_Lumifirm_FRCA` … `10_Lumifirm_FRCA` heißen genau so.
   - Das alte Schema `<product>_<market>_ad<N>.jpg` ist **ungültig** und darf nicht
     mehr verwendet werden.
   - Ausnahme Produktbild: bleibt `<product_name>_<market_code>_produktbild.jpg`.

4. **Verifizieren:** Der Endpunkt antwortet **auch im Fehlerfall mit HTTP 200** — ein Fehler
   kommt als HTML-Seite mit `Exception: …` zurück (z. B. `Invalid file or folder ID: …`).
   Deshalb nach jedem Call: (a) Antworttext auf `Exception` prüfen — trifft das zu, gilt der
   Upload als fehlgeschlagen und der genaue Fehlertext gehört in den Bericht; (b) die Datei
   im Zielordner nachsehen (`Google_Drive.search_files` / `get_file_metadata`), sie muss
   existieren und eine plausible Größe (> 10 KB) haben. Bei Fehlschlag den Call für diese
   Datei wiederholen — niemals eine fehlende Datei oder nur einen Link als Ergebnis stehen
   lassen.

5. **Sprach-QA — verpflichtend, vor jedem Upload, für JEDES einzelne Bild.**
   Vollständige Regeln: `docs/language-rules.md` Abschnitt 5. Kurzfassung:
   - Ergebnisbild mit dem `Read`-Tool ansehen (nicht auf OCR-Snippets der Drive-Suche
     verlassen), jedes sichtbare Wort abtippen und Zeichen für Zeichen gegen den
     LOCKED STRING aus Schritt 5 Punkt 0 diffen — inklusive Akzente, `ä`/`ö` und
     Zahlenformat.
   - Zusätzlich gegen die Landesvariante prüfen. **FRCA — diese fünf Punkte einzeln
     abhaken und einzeln protokollieren; "keine Auffälligkeiten" ohne die Einzelliste
     ist kein gültiger Log-Eintrag:**
     1. `vous / votre / vos` oder eine `-ez`-Verbform als Leseransprache
     2. **Leerzeichen vor `!` `?` `;`** (Frankreich-Satz — häufigster Fehler)
     3. ein Ausdruck, der den Test aus `docs/language-rules.md` 4.1 (A) nicht besteht
        — gilt für **jedes Produkt und jede Kategorie**, nicht nur für die Wörter in
        den Beispieltabellen 4.1 (C)/(D). Die Listen sind Abkürzungen für bekannte
        Fälle; ein Wort, das dort fehlt, ist nicht erlaubt, sondern ungeprüft.
     4. fehlender oder falscher Akzent, auch in Großbuchstaben
     5. Preis nicht im Format `<Betrag> $` (Dezimalkomma, Leerzeichen, Dollarzeichen).
        Der Betrag stammt aus Spalte J — Zahlen in `language-rules.md` sind
        Formatbeispiele, keine Preise.
     FI u. a. erfundene Komposita, `a` statt `ä`.
   - Jedes Wort im Bild, das nicht im LOCKED STRING steht — auch auf Verpackung,
     Etikett, Preisschild oder Hintergrundschild — bedeutet: **nicht hochladen**,
     neu generieren mit gekürztem LOCKED STRING. **Zusätzlich den Schlüssel dieses
     Bildes (`<market_code>!<Zeilennummer>!ad<N>`) in
     `State/flagged_for_regeneration.json` eintragen** (siehe Schritt 2b) — nicht nur
     im Abschlussbericht vermerken, sonst weiß ein späterer/neuer Lauf nicht, dass
     genau dieses eine Bild noch nachgeholt werden muss.
   - Gilt für jedes Bild einzeln, nicht als Stichprobe. Transkription jedes
     hochgeladenen Bildes in der State-Datei protokollieren. Nach erfolgreichem
     erneuten Upload und bestandener Prüfung den Schlüssel aus
     `flagged_for_regeneration.json` wieder entfernen.
   - Diese Prüfung ist ein Sicherheitsnetz. Wenn sie regelmäßig anschlägt, ist Schritt 5
     Punkt 0 falsch ausgeführt worden — dort liegt der Fehler, nicht hier.

6. Ergebnisse zusätzlich inline im Chat zeigen. Ist kein Higgsfield-MCP verfügbar: nur die
   Prompt-Texte ausgeben, Rendering überspringen (dann gibt es keine Bilddateien zum
   Hochladen).

## Schritt 7.2 — Vollständigkeitsprüfung (BLOCKING, nur zählen, nichts erzeugen)

**Ergänzung vom 2026-12-07. Ändert nichts an den Schritten davor** — sie zählt nur nach,
was sie erzeugt haben.

**Warum es das gibt, belegt und nicht vermutet:** J9 Zeile 223 `Rectafix` hatte 10
verschiedene Ad-IDs, im Originale-Ordner lagen **3** Bilder. Im Lieferordner
`2026-12-07 - Venosia` lagen **2** gerenderte Ads. Niemandem aufgefallen, weil jeder
Schritt nur gemeldet hat, was er geschafft hat, und nie, was er schuldig geblieben ist.
Jeannine hat es von Hand nachgezählt — genau die Arbeit, die die Routine abnehmen soll.

Pro Produkt, nach dem letzten Upload:

```
python3 scripts/check_completeness.py ads <quell_ordner_id> <liefer_ordner_id> \
    <produkt> <markt>
```

- **Exit 0** = so viele gerenderte Ads wie Quell-Bilder, plus Produktbild, plus
  Ad-Copy-Dokument. Erst dann darf im Bericht „fertig" stehen.
- **Exit 1** = das Skript nennt die **fehlenden Nummern**. Dann genau diese nachholen,
  die vorhandenen **nicht** neu erzeugen (`CLAUDE.md` §3a), und die Lücke im
  Abschlussbericht benennen. Niemals „erledigt" melden, wenn hier Exit 1 steht.

Für die Quellseite gibt es dieselbe Prüfung:

```
python3 scripts/check_completeness.py originale <originale_ordner_id> <konkurrent> \
    --soll <anzahl verschiedener Ad-IDs in J9 Spalte C>
```

## Schritt 7.3 — Ad-Copy-Dokument in den Lieferordner (Pflicht)

**Ergänzung vom 2026-12-07, Vorgabe von Jeannine.** Läuft **nach** den Bildern, erzeugt
kein Bild, verbraucht keine Higgsfield-Credits und ändert an Schritt 5 nichts.

Ziel: im **selben** Lieferordner wie die gerenderten Ads liegt eine **Google-Tabelle**

```
AD-COPY <Produkt> <Markt>
```

mit diesem Aufbau, Spalte für Spalte:

```
A: Ad | B: Primary Text | C: Headline | D: Description
E, F: leer
G: Primary Text (EN) | H: Headline (EN) | I: Description (EN)
```

übersetzt **und lokalisiert**, mit einer Zeile je Ad — bzw. **einer Zeile je verschiedener
Copy**, siehe die zwei Nachträge gleich unten.

**Nachtrag 1, gleiche Copy = eine Zeile.** Vorgabe von Jeannine am 2026-12-07: *„wenn
mehrere Ads die gleiche Ad-Copy haben, dass du das zusammen reinmachst, also dass du dann
links reinschreibst Ad XYZ und dann die Ad-Copy, wenn das die gleiche ist."* Zeilen mit
identischem Primary Text, Headline und Description werden zusammengelegt; links steht
dann `AD 1, 2`. Das macht `agent/ad_copy_sheet.py` selbst — nichts von Hand zusammenfassen.

**Gruppiert wird aber schon VOR dem Übersetzen.** Quell-Ads mit Zeichen für Zeichen
identischer Copy gehen als **ein** Auftrag an **einen** `ad-copy-uebersetzer`, mit allen
betroffenen Ad-Nummern. Sonst übersetzen zwei Agenten denselben Text unabhängig und
liefern zwei verschiedene Fassungen — belegt am 2026-12-07 bei Venosia FI: Quell-Ad 1 und
2 hatten denselben Text (13 328 Zeichen), in der Tabelle standen 13 283 und 13 379
Zeichen mit verschiedenen Headlines; ebenso Quell-Ad 4 und 11. Jeannine dazu: *„warum
haben die verschiedene Ad-Copys? Du sollst dir keine ausdenken, sondern genau übersetzen
und lokalisieren."*

**Nachtrag 2, englische Fassung rechts.** Vorgabe von Jeannine am 2026-12-07: *„kannst du
bitte rechts an die Seite, also erstmal so 2 Spalten freilassen oder so und dann an die
Seite … die englische Übersetzung anschreiben."* Spalten `E` und `F` bleiben leer, `G`–`I`
tragen dieselbe Copy auf Englisch, britische Schreibweise. Dort gilt dieselbe Regel:
nichts weglassen, nichts abschwächen. **Nicht** zurück-lokalisiert — Produktname, URL und
Preis stehen auch dort in der Fassung des Zielmarkts. Liefert der Agent keine englische
Fassung, bleiben `G`–`I` leer, die Spalten bleiben stehen; die Tabelle hat nie zweierlei
Aufbau. Fehlt ein Feld schon in der **Quelle** (am 2026-12-07 hatte Quell-Ad 6 keine
Description), bleibt die Zelle in beiden Sprachen leer — es wird keine erfunden.

**Sonst nichts.** Keine Anmerkungen, keine Lokalisierungsliste, kein Vorspann. Vorgabe
von Jeannine am 2026-12-07, nachdem die erste Fassung als Textdatei mit
Anmerkungsblöcken geliefert wurde: *„ich will ein Google-Drive-Sheet, wo bezeichnet steht
Ad 1, 2, 3, 4 usw. und dann Text, Headline und Description in der richtigen Sprache
lokalisiert, das wars, sonst kein Text."* Die Anmerkungen der Agenten gehen **in den
Abschlussbericht**, nicht in die Tabelle.

**Die Ad-Nummer ist die des Bildes im Lieferordner, nicht die der Quell-Ad.** Beide gehen
auseinander, sobald in der Quelle Nummern fehlen: am 2026-12-07 hatte Rectafix die
Quell-Bilder 1–6 und 9–12, gerendert wurde daraus fortlaufend 1–10 — `AD 7` im
Lieferordner ist dort Quell-Ad 9. Im Zweifel die Bilder nebeneinanderlegen und
vergleichen, nicht die Nummern gleichsetzen.

**Dies ist die eine erlaubte Zusatzdatei im Lieferordner.** Schritt 8 Punkt 1 („Keine
Textdatei im Lieferordner") bleibt für alles andere gültig, insbesondere für den
LOCKED-STRING-Nachweis, der weiterhin **nur** in `State/` liegt.

Ablauf:

1. **Quell-Copy holen.** `agent/fetch_ad.js` legt pro Ad `<id>_copy.json` ab mit
   `primary_text`, `headline`, `description`, `caption`, `cta_text`, `link_url`. Liegt
   keine solche Datei vor (die Quelle war ein Drive-Ordner ohne Ad-Link), liest der Agent
   die Copy aus dem Quellbild.
2. **Modus aus der Config lesen:** `config/automation.config.json` → `ad_copy`.
   Vorrang `modus_pro_produkt` > `modus_pro_markt` > `modus_default`.
   - `pro_ad` — jede Ad bekommt die Copy **ihrer eigenen** Quell-Ad. Normalfall.
   - `eine_fuer_alle` — **eine** Copy für alle Ads des Produkts (die der Quell-Ad mit der
     niedrigsten Nummer); sie steht einmal im Dokument, mit dem Hinweis, dass sie für alle
     gilt.
3. **Pro Ad einen `ad-copy-uebersetzer` starten**, höchstens vier gleichzeitig. Jeder
   bekommt: Nummer, Quell-Copy, Zielsprache, Quell-Produktname, unseren Produktnamen,
   unsere Funnel-URL, unseren Preis. Im Modus `eine_fuer_alle` genügt **ein** Agent.
4. **Zeilen bauen und ablegen.** Aus den Agenten-Antworten eine Liste von Listen
   erzeugen, eine je Ad, in der Reihenfolge der Bilder im Lieferordner, ohne Kopfzeile:
   ```json
   [["AD 1", "<Primary Text>", "<Headline>", "<Description>"], ["AD 2", "…", "…", "…"]]
   ```
   Dann:
   ```
   python3 agent/ad_copy_sheet.py <liefer_ordner_id> <produkt> <markt> <zeilen.json>
   ```
   **Exit-Code auswerten:**
   - `0` — in die Tabelle geschrieben, formatiert und **zurückgelesen**. Erst das ist belegt.
   - `3` — im Ordner lag keine Tabelle, deshalb wurde `AD-COPY_<Produkt>_<Markt>.csv`
     angelegt. Die Daten sind vollständig da, aber es ist keine Tabelle. **Das gehört so
     in den Bericht**, wörtlich aus dem Feld `bericht`. Grund: der Service-Account hat
     kein Drive-Kontingent und darf keine Datei anlegen, nur eine bestehende füllen
     (siehe `agent/gdrive.py`). Liegt einmal eine leere Tabelle
     `AD-COPY <Produkt> <Markt>` im Ordner, füllt die Routine sie ab dann allein.
   - `1` — Fehler, nichts geschrieben. Nicht „erledigt" melden.
5. **Im Bericht nennen:** Name und Link der Tabelle (oder der CSV mit dem Grund), Modus,
   wie viele Zeilen, die Zuordnung Lieferordner-Nummer → Quell-Ad, und jede Anmerkung der
   Agenten — die stehen **nur** hier, nicht in der Tabelle.

**Die Regel über allem** (gleiche Regel wie `CLAUDE.md` §1 Punkt 3a, nur für Text):
übersetzt und lokalisiert wird **nur** Produktname, URL, Währung im Format des Zielmarkts,
Maße, Länderbezug und Lieferversprechen. **Sonst wird nichts verändert** — nichts
weggelassen, nichts vereinfacht, nichts umformuliert, nichts abgeschwächt. Der Ton bleibt
genauso aggressiv wie im Original. Hält ein Agent eine Stelle für heikel, liefert er sie
trotzdem und nennt sie unter `ANMERKUNGEN` — die Entscheidung trifft Jeannine.
Vollständige Regel: [`.claude/agents/ad-copy-uebersetzer.md`](../.claude/agents/ad-copy-uebersetzer.md).

## Schritt 7.4 — Zuordnung prüfen: gehört die Copy zur richtigen Ad? (BLOCKING)

Vorgabe von Jeannine am 2026-12-07: *„bist du sicher, dass die Copy von den Ads gehört zu
den richtigen Ads? Hast du abgeglichen von den Bildern, ob es wirklich die richtigen Ads
sind? Mache einen Prüf-Agenten dafür."* Vollständige Regel: `CLAUDE.md` §2e.

Läuft **nach** den Bildern und der Tabelle, **vor** dem Abschlussbericht. Erzeugt kein
Bild und verbraucht keine Higgsfield-Credits.

**Das Problem:** die Nummer im Lieferordner ist **nicht** die Nummer der Quell-Ad. Die
Routine nummeriert fortlaufend über die Quell-Bilder, die es gibt — fehlt in der Quelle
eine Nummer, verschieben sich alle folgenden. Am 2026-12-07 hatte Rectafix die
Quell-Bilder 1–6 und 9–12; daraus wurde im Lieferordner 1–10, und `AD 7` dort ist
Quell-Ad 9. Diese Verschiebung wurde bis dahin **aus einer Liste übernommen und nie am
Bild nachgesehen**. Stimmt sie nicht, bekommt jede Ad ab der Lücke den Text einer
anderen — und das fällt niemandem auf, weil beide Texte für sich sprachlich einwandfrei
sind.

**Ablauf**, pro gelieferter Ad ein Agent
[`copy-zuordnungs-pruefer`](../.claude/agents/copy-zuordnungs-pruefer.md), höchstens vier
gleichzeitig. Er bekommt:

1. das **gelieferte Bild** (`<N>_<Produkt>_<Markt>`),
2. das **behauptete Quell-Bild** (`<M>_<Konkurrent>_comp.jpg`),
3. die dieser Ad zugeordnete **Copy** aus der Tabelle aus Schritt 7.3,
4. die **Quell-Copy** derselben Quell-Ad aus `QUELL-COPY_<Konkurrent>.json`,
5. den Hinweis, dass alle übrigen Quell-Bilder zum Quervergleich daneben liegen.

Er vergleicht **Bildaufbau mit Bildaufbau** — nicht Text mit Text. Alle Ads einer Zeile
bewerben dasselbe Produkt und reden über dieselbe Beschwerde; dass beide von Hämorrhoiden
handeln, beweist nichts. Entscheidend sind Aufbau, Badges, Anordnung, Zahlen und
Eigennamen.

**Urteile:**

| Urteil | Bedeutung |
|---|---|
| `ZUORDNUNG OK` | Bild und Quelle passen zusammen, Copy passt zur Quell-Copy |
| `ZUORDNUNG FALSCH` | das Bild stammt aus einer anderen Quell-Ad → Zuordnung korrigieren, Tabelle mit `ad_copy_sheet.py` neu schreiben, Lücke im Bericht benennen |
| `COPY FALSCH` | Bild stimmt, aber die Tabelle trägt den Text einer anderen Ad → Tabelle korrigieren |
| `UNSICHER` | kommt **wörtlich** in den Abschlussbericht |

Solange ein `ZUORDNUNG FALSCH` oder `COPY FALSCH` offen ist, darf **nicht** „fertig" im
Bericht stehen.

**Der Agent ist nie optional.** Fehlt er (`Agent type 'copy-zuordnungs-pruefer' not
found`), wird er **nicht** nachgebaut, indem seine Definition in einen allgemeinen
Auftrag kopiert wird, und es wird auch nicht selbst geprüft — der Lauf meldet das als
ersten Punkt des Berichts und hört auf. Dieselbe Regel wie beim `bild-pruefer`: wer
gerendert hat, liest im Bild, was er erwartet.

## Schritt 7.5 — Bildprüfung durch `bild-pruefer` IM SELBEN LAUF (BLOCKING)

**Neu am 2026-12-08, und der wichtigste Schritt dieser Datei.** Vorgabe von Jeannine,
nachdem sie die Routine von Hand gestartet hat:

> *„Die Bilder werden kreiert. Allerdings hat das nicht ausgelöst, dass die Bilder
> angeguckt wurden von diesen Agenten, die wir geplant haben. Das hat nicht
> stattgefunden. Aktuell bringt das, was wir erstellt haben, noch gar nichts."*

**Sie hatte recht, und der Grund war ein Denkfehler im Aufbau.** Die Prüfung lag
ausschließlich in einem **eigenen** Trigger (`BILD-PRUEFER`, 07:07) und die Korrektur in
einem dritten (`KORREKTUR`, 07:49). Die drei hingen nur an der **Uhr** zusammen, nicht
aneinander. Startet jemand `⚡ Image creation` von Hand — um 11 Uhr, um 15 Uhr, egal wann —
rendert dieser Lauf die Bilder und **hört auf**. Niemand prüft sie, niemand korrigiert sie,
bis zufällig der nächste Morgen kommt. Vier Trigger sind kein Fließband, sondern vier
Weckuhren.

**Deshalb prüft ab jetzt jeder Lauf seine eigenen Bilder, bevor er fertig meldet.**

1. **Pro hochgeladenem Bild einen `bild-pruefer`**, alle parallel in einer Nachricht,
   höchstens vier gleichzeitig. Er bekommt:
   - den lokalen Pfad zu genau **einem** Bild,
   - den vollständigen LOCKED STRING **dieses einen** Textelements,
   - die Zielsprache (`FRCA`, `NLBE`, `ZA`, `FI`),
   - den lokalen Pfad zum **Produktfoto** der Zeile, mit dem Auftrag aus `CLAUDE.md` §2d:
     Verschluss (Farbe!), Etikettaufbau, jede Etikettzeile, Siegel. Jede Etikettzeile muss
     im LOCKED STRING stehen.

   **Niemals den Bildprompt mitgeben.** Der frische Blick ist der ganze Zweck: wer den
   Prompt kennt, liest im Bild, was er erwartet. Ein Unter-Agent hat den Prompt dieses
   Laufs nicht gesehen — deshalb ist diese Prüfung im selben Lauf gültig.

2. **Abgelehnt → im selben Lauf nachrendern**, nach den Regeln von Schritt 5, höchstens
   **drei** Versuche pro Bild. Vorher, immer:
   `python3 scripts/check_locked_string.py <MARKT> <locked_strings.md>` — Exit 1 heißt
   **nicht rendern** (`CLAUDE.md` §1.5 und §3e). Steckt der Fehler im LOCKED STRING
   selbst, ist Neurendern grundsätzlich wirkungslos: dann Befund in den Bericht, kein
   Versuch.

3. **Nach drei Versuchen noch falsch →** Eintrag in
   `<markt>/State/flagged_for_regeneration.json` mit `versuche_gesamt`, und das exakt
   falsche Wort in den Bericht. Der Trigger `KORREKTUR` bleibt als Netz darunter, aber er
   ist nicht mehr die **einzige** Stelle, an der korrigiert wird.

4. **Fehlt der Agent** (`Agent type 'bild-pruefer' not found`): nicht nachbauen, nicht
   selbst prüfen — als ersten Punkt des Berichts melden und aufhören (`CLAUDE.md` §2d).

5. Im Bericht steht pro Produkt: wie viele Bilder geprüft, wie viele OK, jedes abgelehnte
   mit Befund und Versuchszahl. **Ohne diesen Block darf „fertig" nicht im Bericht
   stehen** — auch dann nicht, wenn alle Bilder hochgeladen sind.

## Schritt 7.6 — Endkontrolle des Lieferordners (BLOCKING)

Läuft als **letzter** Schritt vor Schritt 8, nach 7.2–7.5. Erzeugt kein Bild und
verbraucht keine Higgsfield-Credits.

```bash
python3 scripts/check_lieferordner.py <liefer_ordner_id>        # und jeden Set-Unterordner
python3 scripts/check_lieferordner.py --markt ZA                # alles eines Markts
```

Geprüft wird, was 7.2 nicht sieht — 7.2 zählt Bilder gegen Quellbilder, aber niemand hat
bisher nachgesehen, was danach im Ordner **tatsächlich** liegt:

| Prüfung | Befund, wenn verletzt |
|---|---|
| Ad-Copy liegt als **Google-Tabelle** vor | `Ad-Copy liegt nur als CSV` bzw. `Keine Ad-Copy im Ordner` |
| Jede Ad-Nummer hat eine Zeile mit **nicht leerem** Primary Text | `Ad-Copy fehlt fuer AD …` bzw. `Zeile … hat keinen Primary Text` |
| Keine zwei Ad-Nummern auf **derselben Datei** (MD5) | `Bild-Dublette: AD …, … sind dieselbe Datei` |
| Produktfoto im Ordner | `Kein Produktfoto im Ordner` |

**Exit 0 = fertig. Exit 1 = der Ordner ist nicht fertig**, jeder Befund wird einzeln
genannt. „Fertig" darf im Bericht nur stehen, wenn 7.2 **und** 7.6 für jeden Lieferordner
des Laufs mit Exit 0 durchgelaufen sind.

### Was die Routine dagegen selbst tun kann

**Fehlende Tabelle:** anlegen. Der Service-Account hat kein Drive-Kontingent, der
**Google-Drive-Konnektor** aber läuft in Jeannines Konto:
`create_file` mit `contentMimeType: application/vnd.google-apps.spreadsheet`, Titel
`AD-COPY <Produkt> <Markt>`, `parentId` = Lieferordner. Danach `agent/ad_copy_sheet.py`
noch einmal laufen lassen — es liefert dann Exit 0 statt Exit 3. Das macht die
**Haupt-Session selbst**, nie ein Unter-Agent (CLAUDE.md §0 Punkt 2).

**Fehlende Copy-Zeile:** die Copy der Quell-Ad übersetzen (Schritt 7.3). Gibt es zu einem
gelieferten Bild **keine** Quell-Copy — weil es eine Zusatz-Ad ohne eigene Quelle ist —
wird keine erfunden, sondern die bereits lokalisierte Copy derselben Zeile übernommen, die
inhaltlich zum Motiv passt (Angebotsmotiv → Angebots-Copy, reiner Produktshot →
Produkt-Copy). Welche das war, kommt in den Abschlussbericht.

**Bild-Dublette und überholte CSV:** **nicht löschen** — die Routine darf das nicht
(gemessen am 2026-12-30: Service-Account `canTrash: false`, Konnektor
`OAuth scopes do not allow`). Stattdessen mit `files.update` nach
`_DUBLETTEN - bitte loeschen` unter dem Markt-Ordner verschieben und umbenennen
(`DUBLETTE_von_<n>_…`, `ALT_AD-COPY_…`), danach die verbleibenden Bilder lückenlos
durchnummerieren und die Ad-Copy auf die **neue** Nummerierung ziehen. Die Zuordnung
alt→neu wird per MD5 belegt, nicht aus der Reihenfolge geraten. Der Ordner
`_DUBLETTEN - bitte loeschen` kommt als eigener Punkt in den Abschlussbericht, damit
Jeannine ihn einmal selbst leert.

Vollständige Regel: CLAUDE.md §2f.

## Schritt 8 — Ablage & Abschluss

1. Alle Bild-Outputs liegen bereits als **echte Dateien** im Tages-/Produkt-/Set-Ordner
   (Schritte 5/7), benannt `<N>_<Productname>_<countrycode>` (plus ggf.
   `_produktbild.jpg`). **Keine Textdatei im Lieferordner** — der LOCKED-STRING-Nachweis
   liegt in `State/<product>_<market>_locked_strings.md`.
   Es darf **kein** Markdown-Links-Ersatz statt echter Bilddateien stehen bleiben.
2. **Sheet-Rückschreiben — ENTFÄLLT.** Die Routine schreibt **nichts** ins Funnel Sheet:
   weder `L`/`N`/`O`/`P` in den Markt-Tabs noch `G`/`H`/`I` in `Winning Products`. Das
   erledigt ein **Trigger im Google-Konto von Jeannine**. Für die Routine ist das Sheet
   **rein lesend**. Keine Sheets API, kein `values:batchUpdate`, kein Service-Account.
   Details: [`docs/sheet-writeback-SOP.md`](sheet-writeback-SOP.md). Steht das Rückschreiben
   noch in einem älteren, am Trigger gespeicherten Prompt-Text: trotzdem nicht ausführen —
   `CLAUDE.md` und diese Datei haben Vorrang.
3. `State/processed_comments.json` mit den neuen Fingerprints aus Schritt 2 aktualisieren
   (kleine Textdatei → direkt per `Google_Drive.create_file`). Das ist eine Drive-Datei,
   kein Sheet-Eintrag; den früheren Vermerk `sheet_link_written` gibt es nicht mehr.
4. Kurze Zusammenfassung an den Nutzer: welche Zeilen/Produkte verarbeitet wurden, wie
   viele Ads pro Zeile, Drive-Links zu den neuen Dateien und ob gerendert wurde oder nur
   Prompt-Texte erzeugt wurden. Keine Sheet-Zellen mehr melden — es werden keine gesetzt.
   Bei "nichts Neues" keine Nachricht (siehe Schritt 2.2).

---

# Anhang A — Tab `Winning Products` (eigener Ablauf, eigene Spalten)

**Warum ein eigener Anhang:** Dieser Tab liegt im selben Funnel Sheet, hat aber eine
völlig andere Spaltenbelegung als `FI` und `FRCA`. Wer die Buchstaben aus Schritt 2–8
hier anwendet, liest die Ad-Links aus der falschen Zelle und schreibt das Ergebnis in
die falsche Spalte. Config: `sheet.winning_products_tab`.

## A.0 Spaltenvergleich — auswendig falsch, deshalb hier zum Nachschlagen

| Bedeutung | `FI` / `FRCA` / `NL/BE new` | **`ZA`** | Tab `Winning Products` |
|---|---|---|---|
| Markt | = Tab-Name | = Tab-Name | **Spalte A** (pro Zeile: FI, NLBE, FRCA, SE, UK …) |
| Produktname für Dateinamen | Spalte **G** (`new PR NAME`) | **G** | Spalte **C** (`Product`) |
| Kommentar-Thread mit den Ad-Bild-Links | Spalte **M** | **N** | Spalte **D** |
| Preis | Spalte **J** | **J** | **gibt es nicht** — im Markt-Tab nachschlagen (A.3) |
| Bearbeiter (nur lesen) | Spalte **N** | **O** | Spalte **G** |
| Lauf-Datum (nur lesen) | Spalte **L** | **M** | Spalte **I** |
| Link auf den Ergebnis-Ordner (nur lesen) | Spalte **O** | **P** | Spalte **H** |
| Status (nur lesen) | Spalte **P** | **Q** | **gibt es nicht** |

`ZA` hat eine Spalte mehr als die anderen Markt-Tabs (`K = SKU/€ Price`); ab `L` ist dort
alles um eins nach rechts verschoben. `D`, `G` und `J` stimmen überein. Verbindlich ist
`config/automation.config.json` → `sheet.tabs.<tab>.ad_links_column` und
`…writeback_columns` — siehe CLAUDE.md §4a.

> Die vier unteren Zeilen stehen nur zur Orientierung hier. **Die Routine schreibt in
> keine dieser Spalten** — und auch in keine andere. Siehe Schritt 8.2.

Erste Datenzeile: **3**. Kopfzeile ist Zeile 1.

## A.1 Neue Zeilen finden

1. `Google_Drive.read_file_content(fileId=<Funnel Sheet>, includeComments=true)`. Die
   Kommentar-Anker sind opake `workbook-range`-IDs; die Zuordnung
   `Kommentar-ID -> Winning Products!D<Zeile>` steht in der Mapping-Liste am **Ende**
   des zurückgegebenen `fileContent`.
2. Für jeden Thread auf einer `D`-Zelle: Head-Post **und alle Replies** sammeln. Das
   sind die direkten Bild-/Video-URLs (`scontent…fbcdn.net`). Der **Zellwert** von `D`
   ist nur ein Textlabel und wird ignoriert.
3. Fingerprint des ganzen Threads gegen
   `Translated-Ads/<market_code>/State/processed_comments.json` prüfen — Schlüssel
   **`WP-<Zeile>`** (z. B. `WP-87`). Nur neue/geänderte Threads verarbeiten.
4. Zeilen-Sperre wie Schritt 2a, aber Schlüssel **`WP-<market_code>!<Zeile>`**
   (z. B. `WP-FI!87`), TTL 30 Minuten, nach der Zeile wieder freigeben.

> **Warum die Präfixe `WP-` Pflicht sind:** Die Zeilennummern dieses Tabs überschneiden
> sich mit denen von `FI`/`FRCA`. `Winning Products!87` (lumifirm) und `FI!87` (Cervi)
> sind verschiedene Zeilen. Ohne Präfix überschreibt der eine State-Eintrag den anderen.

## A.2 Markt und Sprache

Der Markt steht in **Spalte A** der Zeile, nicht im Tab-Namen. Er bestimmt Zielsprache,
Sprachregeln, Drive-Zielbaum und den Ländercode im Dateinamen.

**Blockierend:** Hat dieser Markt in `docs/language-rules.md` keinen eigenen
Abschnitt 4.x, wird für die Zeile **nicht generiert** (Regel aus Abschnitt 6 dort).
Aktuell existieren **4.1 FRCA**, **4.2 FI**, **4.3 NLBE** und **4.4 ZA**. Zeilen mit
`SE` oder `UK` in Spalte A werden deshalb übersprungen und im Abschlussbericht mit dem Grund „Markt-
Abschnitt in language-rules.md fehlt" ausgewiesen.

## A.3 Preis nachschlagen

Dieser Tab hat keine Preisspalte. Im Markt-Tab aus Spalte A die Zeile suchen, deren
Spalte **G** (`new PR NAME`) dem Produktnamen aus **C** entspricht — alternativ über den
Code in **B** — und deren Spalte **J** nehmen. Niemals einen Preis aus der Quell-Ad oder
aus der Config übernehmen. Preisformat nach `docs/language-rules.md`.

## A.4 Produktbild

Wie Schritt 3, mit einer Ergänzung: Existiert im Drive-Baum des Marktes bereits ein
`<product>_<market>_produktbild.jpg` aus einem früheren Lauf, wird es **wiederverwendet
und nicht neu erzeugt** (Resume-Regel, Schritt 2b). Vor der Wiederverwendung das Bild mit
dem `Read`-Tool ansehen und prüfen, dass der Verpackungstext in der Zielsprache steht —
ein Produktbild mit englischem oder fremdsprachigem Etikett ist nach CLAUDE.md Regel 1
ein Regenerierungsfall und darf nicht in neue Ads übernommen werden.

Zeigt **keine** Quell-Ad der Zeile ein Produkt, wird gar kein Produktbild gebraucht.

## A.5 Ads erzeugen

Wie Schritt 5, unverändert: LOCKED STRING vor dem Prompt, `check_locked_string.py` mit
Exit 0, `FREIGABE`-Zeile pro Textelement, ein eigener Prompt pro Ad, Modell
`nano_banana_pro`, Seitenverhältnis exakt wie die Quell-Ad **und Mindestgröße 600 × 600 px
pro Datei** (Schritt 7.1a, `scripts/check_image_size.py` mit Exit 0 vor dem Upload).

**Textlose Ads:** Zeigt eine Quell-Ad weder Text noch Produkt (reine Illustration, Foto,
MRT-Aufnahme, Selfie), gibt es nichts zu übersetzen. Die Datei wird **unverändert
übernommen und nicht neu gerendert** — ein Neurender erzeugt ein anderes Motiv und wäre
eine Variante statt einer Übersetzung. Im Bericht als „unverändert übernommen" ausweisen.
Liegt eine solche Datei unter der Mindestgröße aus Schritt 7.1a (eine Seite < 600 px),
wird sie per `Higgsfield.upscale_image` hochskaliert — Motiv und Seitenverhältnis bleiben
identisch — und im Bericht als „hochskaliert, Motiv unverändert" ausgewiesen.

## A.6 Ablage in Drive

- Ziel: `Translated-Ads/<market_code>/<YYYY-MM-DD> - <product_name>/<Productname> Set <N>/`
  Der Set-Ordner liegt **im bestehenden Tages-/Produktordner**. Gibt es den noch nicht,
  zuerst nach `drive.day_folder_name_pattern` anlegen.
- **Set-Nummer `N`:** höchste für dieses Produkt bereits in Spalte **H** vergebene
  Set-Nummer + 1. Steht dort noch nichts, ist es **Set 2** (Set 1 = die ursprüngliche
  Übersetzung aus dem Markt-Tab).
- **Dateinamen:** `<N>_<Productname>_<countrycode>` (Schritt 7.3), also `1_Lumifirm_FI`,
  `2_Lumifirm_FI` … Ländercode = Spalte A.
- **Nur Bilddateien im Ordner.** Keine `ad_copy.md`, keine Textdatei (Schritt 5.5). Der
  LOCKED-STRING-Nachweis geht nach
  `Translated-Ads/<market_code>/State/<product>_<market>_locked_strings.md`.
- Upload-Methode wie in Schritt 7.3: ein `curl`-Call pro Bild gegen den
  Apps-Script-Endpunkt, `folderId` = **Set-Ordner**, ohne Zugangsdaten
  (`docs/drive-upload-method.md`).

## A.7 Rückschreiben ins Sheet — ENTFÄLLT

Die Routine schreibt in diesem Tab **keine einzige Zelle** — weder `G` (Bearbeiter) noch
`H` (Set-Ordner-Link) oder `I` (Lauf-Datum), und erst recht nicht `J`. Das übernimmt ein
Trigger im Google-Konto von Jeannine. Der Tab wird nur gelesen (Kommentare auf **D**,
Produktname aus **C**, Markt aus **A**, Set-Nummern aus **H**). Details:
[`docs/sheet-writeback-SOP.md`](sheet-writeback-SOP.md).

## A.8 Bericht

Pro verarbeiteter Zeile: Zeilennummer, Markt aus Spalte A, Produktname aus Spalte C,
Anzahl Ads (gerendert vs. unverändert übernommen), Link auf den Set-Ordner, Ergebnis der
Sprach-QA je Bild. Keine Sheet-Zellen melden — es werden keine gesetzt. Übersprungene Zeilen mit Grund (gesperrt, fehlender Markt-Abschnitt,
Quell-URL nicht ladbar). Ist in **beiden** Quellen nichts Neues, endet der Lauf ohne
Chat-Nachricht.
