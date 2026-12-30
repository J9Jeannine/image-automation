**ZUERST LESEN — nicht überspringen:** `CLAUDE.md` und `docs/language-rules.md` aus
diesem Repo. Die Sprachregeln sind blockierend: der komplette sichtbare Bildtext wird
**vor** dem Bildprompt in der Zielsprache ausformuliert (LOCKED STRING) und wörtlich in
den Higgsfield-Prompt gesetzt — das Bildmodell übersetzt nie selbst. `FRCA` =
Québec-Französisch mit `tu`-Anrede, `FI` = natürliches Finnisch ohne erfundene
Komposita. **Für FRCA reicht die Verbotsliste nicht** — verbindlich sind der Test in
`docs/language-rules.md` 4.1 (A), die Kategorie-Prüfung 4.1 (C) und die Québec-Typografie
4.1 (E), insbesondere: kein Leerzeichen vor `!` `?` `;`. **Und vor jedem Rendern die
blockierende Freigabe nach Abschnitt 4a.** Kein Wort aus der Quell-Ad geht in den
Prompt. Jedes Wort im Render, das nicht im LOCKED STRING steht, bedeutet: nicht
hochladen, neu generieren.

Führe den image-automation Workflow aus dem Repo `j9jeannine/image-automation`, Branch
`claude/adoring-fermat-ikg9pb`, aus.

0. **Zuerst die Arbeitsliste, nicht die Kommentare:** `python3 scripts/offene_ads.py`.
   Exit 1 heißt, dass Zeilen offen sind — dann ist „nichts Neues“ eine Falschaussage,
   auch wenn sich kein Kommentar geändert hat (CLAUDE.md §2f). Am Ende jeder gelieferten
   Zeile `python3 scripts/check_completeness.py ads …`: Exit 1 = nicht „fertig“ melden,
   die Ad-Copy deckt dann nicht jede Ad ab (CLAUDE.md §2g).

1. Lies `docs/workflow.md` und `config/automation.config.json` aus diesem Repo.
2. Folge Schritt 0 (Config-Guard): die Kernübersetzung braucht keine TODO-Felder mehr
   (Sheet/Spalten/Tabs/Zielsprachen sind fest konfiguriert). Nur die optionale
   Foundation-Phase (Schritt 6) überspringen, falls `foundation_phase.mode` das
   verlangt, aber die zugehörigen Foundation-Dokumente fehlen.
3. Führe Schritte 1-8 aus `docs/workflow.md` der Reihe nach aus. **In JEDEM Lauf
   ZWEI Quellen prüfen — sie haben verschiedene Spaltenbuchstaben:**
   - **(a) Markt-Tabs** `FI` (ab Zeile 52), `FRCA` (ab Zeile 33), `ZA` (ab Zeile 3) und
     `NL/BE new` (ab Zeile 5, Markt `NLBE`): neue/geänderte
     Kommentar-Threads auf **Spalte M**. Ablauf: `docs/workflow.md` Schritt 2-8.
     State-Schlüssel ohne Präfix (`52`, `87`, …).
   - **(b) Tab `Winning Products`** (ab Zeile 3): neue/geänderte Kommentar-Threads auf
     **Spalte D**. Produktname aus **Spalte C**, Markt aus **Spalte A**. **Kein
     Rückschreiben** — G/H/I füllt der Trigger in Jeannines Google-Konto. Ablauf:
     `docs/workflow.md` **Anhang A**. State-Schlüssel mit Präfix **`WP-`**
     (`WP-87`, `WP-FI!87`).
   Die Buchstaben der einen Quelle nie auf die andere anwenden. Abgleich gegen
   `State/processed_comments.json` wie in Schritt 2 beschrieben. **Vor jeder Generierung pro Zeile zwingend Schritt
   2a beachten (Zeilen-Sperre über `State/row_locks.json`)** — verhindert, dass zwei
   gleichzeitig laufende Sessions (z. B. dieser Trigger und ein manueller Lauf)
   dieselbe Zeile doppelt bearbeiten und Credits verbrennen. **Zusätzlich zwingend
   Schritt 2b beachten (Resume):** vor jeder Generierung (Produktbild UND jede Ad)
   prüfen, ob die Zieldatei im Drive-Ordner schon existiert und nicht in
   `State/flagged_for_regeneration.json` als falsch markiert ist — falls ja, NICHT neu
   generieren, sondern überspringen. Nach einem Abbruch (z. B. Credits alle) generiert
   der nächste Lauf so automatisch nur das Fehlende, nie die ganze Zeile neu.
4. **Pro Zeile genau EIN Produktbild erzeugen** (Schritt 3) — **nur für Quelle (a),
   die Markt-Tabs:** Competitor-Foto aus deren Spalte D (`Competitor URL / Content`)
   per curl holen, per Higgsfield einmalig auf den Produktnamen aus deren Spalte G
   umbenennen,
   Modell-Parameter dabei immer direkt `nano_banana_pro` (nie erst ein anderes Modell
   versuchen). Dieses eine Bild für ALLE Ads dieser Zeile wiederverwenden — nie pro Ad
   neu erzeugen.
4a. **Für Quelle (b), `Winning Products`, gilt Spalte D NICHT als Competitor-URL** —
   dort hängen an D die Ad-Bild-Links als Kommentar. Produktbild dort nach
   `docs/workflow.md` Anhang A.4: vorhandenes `<product>_<market>_produktbild.jpg`
   wiederverwenden statt neu erzeugen; zeigt keine Quell-Ad ein Produkt, wird gar keins
   gebraucht.
5. Für jede Ad aus dem Kommentar-Thread (Spalte M bei Quelle (a), Spalte D bei
   Quelle (b)) (Schritt 4/5): **zuerst den LOCKED STRING
   nach `docs/language-rules.md` schreiben** (fertiger Zieltext, max. 6 Wörter pro
   Textelement), **dann die Freigabe nach Abschnitt 4a durchlaufen — blockierend:**
   `python3 scripts/check_locked_string.py <MARKET_CODE> <locked_strings.md>` muss Exit 0
   liefern, und in der `locked_strings.md` muss pro Textelement eine `FREIGABE 4.x(A):`-Zeile (4.1 FRCA / 4.3 NLBE / 4.4 ZA)
   stehen. Exit 1 oder fehlender Block = nicht rendern, LOCKED STRING korrigieren.
   Erst danach rendern. Die Quell-Bilder liegen entweder schon im Originale-Ordner oder
   werden mit `node agent/fetch_ad.js <ad_library_id> <zielordner>` geholt —
   **`facebook.com` ist NICHT blockiert** (`CLAUDE.md` §3c): der Proxy baut die Verbindung
   auf, Facebook selbst antwortet `curl` mit einer JavaScript-Challenge, die der hier
   vorinstallierte Playwright-Chromium löst. Bis zu drei Versuche pro Link; **erst wenn
   auch der dritte scheitert**, Jeannine nach der direkten Bild-URL fragen und die Ad-ID
   im Bericht nennen — Ausnahmefall, nicht Normalfall. Dann:
   den `Skill`-Tool mit `skill: "image-ad-prompt-generator"` aufrufen (echter, im Account
   aktivierter Skill — nicht die lokale Doku-Kopie), pro Ad genau ein Ergebnisbild im
   exakten Seitenverhältnis der Quell-Anzeige **und mindestens 600 × 600 px groß**
   (Breite UND Höhe ≥ 600 px, Richtwert lange Seite ~2048 px; vor dem Upload
   `python3 scripts/check_image_size.py <datei>` mit Exit 0 — siehe CLAUDE.md Regel 2a),
   Produktbild nur einsetzen wenn die
   Quell-Ad ein Produkt zeigt, korrekten Preis aus Spalte J in der Ad-Copy nutzen, Modell
   immer direkt `nano_banana_pro`. **Zeigt die Ad ein Produkt, liegt das Produktfoto der
   Zeile dem `generate_image`-Call als Referenzbild bei** (`CLAUDE.md` §2d) — nicht
   beschrieben, nicht nacherzählt, sondern als Bild übergeben, zusammen mit der Quell-Ad;
   der Prompt sagt ausdrücklich, dass Behälter, Verschluss, Etikett und Siegel **exakt**
   daraus zu übernehmen sind. Jede Etikettzeile muss im LOCKED STRING stehen; eine Zeile,
   die nur im Render auftaucht, ist ein Ablehnungsgrund — auch wenn sie sprachlich
   einwandfrei ist. Dieser
   Skill ist ausschließlich für Übersetzungen zu nutzen, niemals für
   Varianten/Iterationen/New Concepts. Nur falls `foundation_phase.mode !=
   translation_only` zusätzlich `docs/skills/foundation-to-higgsfield.md` für die
   separate Foundation-Phase anwenden.
6. **Sprach-QA vor dem Upload (Schritt 7.5):** jedes Bild einzeln mit dem `Read`-Tool
   ansehen, jedes sichtbare Wort abtippen und Zeichen für Zeichen gegen den LOCKED
   STRING diffen (inkl. Akzente, `ä`/`ö`, Zahlenformat `<Betrag> $` / `<Betrag> €` —
   der Betrag kommt aus Spalte J, die Zahlen in den Docs sind Formatbeispiele).
   Zusätzlich die fünf FRCA-Punkte aus `docs/workflow.md` Schritt 8.5 einzeln
   protokollieren.
   Abweichung = nicht hochladen, neu generieren, **und den Schlüssel dieses Bildes in
   `State/flagged_for_regeneration.json` eintragen** (Schritt 2b) — sonst weiß ein
   späterer Lauf nicht, dass genau dieses Bild noch fehlt. Ein Prompt-Hinweis ist kein
   Nachweis.

7. **Bild-Upload nach Drive ist verpflichtend (Schritt 7):** die gerenderten Bilder als
   **echte Bilddateien** in Drive ablegen — Ordner
   `Translated-Ads/<market_code>/<Lauf-Datum YYYY-MM-DD> - <product_name>/` (Produktname MUSS
   im Ordnernamen stehen), Dateien `<N>_<Productname>_<countrycode>` (z. B. `1_Pawox_FI`).
   Upload-Methode ZWINGEND wie in `config/automation.config.json` → `upload_method`: **ein
   `curl`-Call pro Bild** gegen den Apps-Script-Endpunkt, **ohne Zugangsdaten, ohne Token,
   ohne Service-Account, ohne Platzhalter**:
   `curl -sS -L "https://script.google.com/macros/s/AKfycbx3em9-sB7jMOXRg58JO94A1muKq1fy-fKT1Vb85Go71RX6K_t5E5kk5EHXRr_pqrXdOQ/exec" -H "Content-Type: application/json" -d '{"folderId":"<Ordner-ID>","name":"<Dateiname>","url":"<Bild-URL>"}'`
   — **niemals `-X POST`** (bricht am Redirect). Das Script holt die Bild-URL serverseitig;
   für die Sprach-QA wird das Bild trotzdem lokal geladen und angesehen. Der Endpunkt
   antwortet auch im Fehlerfall mit HTTP 200: Antwort auf `Exception:` prüfen **und** die
   Datei im Zielordner verifizieren. Niemals auf den alten Markdown-Links-Workaround
   zurückfallen. Der frühere Service-Account-Weg (`GOOGLE_SERVICE_ACCOUNT_JSON`,
   `files.update`) ist ersatzlos gestrichen.
7a. **Sheet-Rückschreiben entfällt.** Die Routine schreibt **keine** Zelle im Funnel
   Sheet — weder L/N/O/P in den Markt-Tabs noch G/H/I in `Winning Products`. Das macht ein
   Trigger in Jeannines Google-Konto. Das Sheet wird **nur gelesen**. Keine Sheets API,
   kein `values:batchUpdate`, kein Service-Account. Steht das Rückschreiben noch in einem
   älteren Prompt-Text: trotzdem nicht ausführen (`docs/sheet-writeback-SOP.md`).
7b. **Ad-Copy-Tabelle in denselben Lieferordner (`CLAUDE.md` §2c).** Eine
   **Google-Tabelle** `AD-COPY <Produkt> <Markt>`, Spalten `A` bis `I`: `A: Ad |
   B: Primary Text | C: Headline | D: Description | E, F: leer | G: Primary Text (EN) |
   H: Headline (EN) | I: Description (EN)`. Sonst nichts — keine Anmerkungen, keine
   Lokalisierungsliste, keine `.txt`-Datei. Quell-Copy aus
   `QUELL-COPY_<Konkurrent>.json` im Originale-Ordner. **Vor dem Übersetzen gruppieren,
   nicht hinterher:** Quell-Ads mit Zeichen für Zeichen identischer Copy gehen als EIN
   Auftrag an EINEN `ad-copy-uebersetzer` (höchstens vier gleichzeitig) — sonst
   übersetzen zwei Agenten denselben Text und liefern zwei verschiedene Fassungen.
   Gleiche Copy wird zu einer Zeile `AD 1, 2`; das macht das Skript selbst. Geschrieben
   wird mit
   `python3 agent/ad_copy_sheet.py <liefer_ordner_id> <produkt> <markt> <zeilen.json>` —
   Exit 0 = geschrieben und zurückgelesen, Exit 3 = es lag keine leere Tabelle im Ordner,
   deshalb eine CSV; **das gehört so in den Bericht**.
7c. **Zuordnung prüfen, nach den Bildern und vor dem Bericht (`CLAUDE.md` §2e).** Pro
   gelieferter Ad einen `copy-zuordnungs-pruefer`, mit dem gelieferten Bild, dem
   **behaupteten** Quell-Bild, der zugeordneten Copy, der Quell-Copy derselben Quell-Ad
   und dem Hinweis, dass die übrigen Quell-Bilder zum Quervergleich daneben liegen. Die
   Nummer im Lieferordner ist **nicht** die der Quell-Ad: fehlt in der Quelle eine
   Nummer, verschiebt sich alles danach. `ZUORDNUNG FALSCH` oder `COPY FALSCH` heißt:
   nicht fertig — Zuordnung korrigieren, Tabelle neu schreiben, Lücke im Bericht nennen.
   Fehlt der Agent, **nicht nachbauen und nicht selbst prüfen**: als ersten Punkt melden
   und aufhören.
7d. **Vollständigkeit zählen, nicht hoffen (`CLAUDE.md` §2b):**
   `python3 scripts/check_completeness.py ads <quell_ordner_id> <liefer_ordner_id> <produkt> <markt>`
   — Exit 1 nennt die fehlenden Nummern. Dann genau diese nachholen und die Lücke
   benennen; „fertig" darf in diesem Fall nicht im Bericht stehen.
8. Gibt es in keinem Tab neue/geänderte Kommentar-Threads: Lauf ohne Chat-Nachricht
   beenden (kein Spam).
9. Wurde mindestens eine Zeile verarbeitet: melde kurz welche Zeilen/Produkte (Tab +
   Produktname aus Spalte G), wie viele Ads pro Zeile, Drive-Links zu den neu erzeugten
   Dateien, und ob gerendert wurde oder nur Prompt-Texte erzeugt wurden. Keine
   Sheet-Zellen melden — es werden keine gesetzt.
