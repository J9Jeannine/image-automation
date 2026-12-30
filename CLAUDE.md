# CLAUDE.md — verbindliche Regeln für dieses Repo

Diese Datei wird von jeder Claude-Code-Session in diesem Repo automatisch gelesen.
Sie hat Vorrang vor allem anderen im Repo. Wenn eine andere Datei ihr widerspricht,
gilt diese Datei.

---

## 0. Jeder Lauf ist unbeaufsichtigt — NIE fragen, NIE warten (blockierend)

Vorgabe von Jeannine am 2026-12-08: *„Hör auf, alles ernst zu fragen. Ich will mir Laptop
jetzt zuklappen und du sollst es machen."*

Die Routine läuft über geplante Aufgaben in der Cloud — um 5:23, 6:00, 7:07 und 7:49 Uhr.
Es sitzt niemand davor. **Eine Rückfrage bleibt ewig hängen und der ganze Lauf steht.**
Deshalb, in jedem Lauf, in jedem Trigger:

1. **Stelle keine Frage, auf die du eine Antwort brauchst.** Kein „soll ich…", kein
   „bitte bestätige", kein Warten auf eine Freigabe. Geht etwas nicht, arbeite den Rest
   ab und schreib es in den Abschlussbericht. Ein Befund im Bericht ist richtig; ein
   stehender Lauf ist es nie.
2. **Starte keinen Unter-Agenten, der einen Konnektor aufruft** (AfterLib, Google Drive,
   Google Sheets, Higgsfield, Shopify). Ein Unter-Agent braucht dafür eine **eigene**
   Freigabe, die niemand erteilt, und bleibt stehen. Am 2026-12-08 hat genau das einen
   Lauf blockiert. Konnektor-Aufrufe macht die Haupt-Session selbst; die Agenten aus
   `.claude/agents/` benutzen `Bash` und `Read` und sind davon nicht betroffen.

   **AfterLib darf die Haupt-Session immer direkt aufrufen.** Vorgabe von Jeannine am
   2026-12-08: *„afterlib darf immer aufgerufen werden."* Steht auf einem anderen Branch
   eine Regel, AfterLib dürfe nur über einen Unter-Agenten laufen, ist die hier
   überschrieben — ein Unter-Agent hätte dafür keine Freigabe und der Lauf bliebe
   nachts stehen. `mcp__AfterLib__*` steht in `.claude/settings.json` → `permissions.allow`.

   **Seit dem 2026-12-10 braucht AfterLib diesen Konnektor aber nicht mehr.** Der Weg ist
   die REST-API über `python3 agent/afterlib_api.py` mit dem Secret `AFTERLIB_API_KEY`
   (§4d). Das ist `Bash`, kein Konnektor — **deshalb dürfen es die Unter-Agenten selbst**,
   und der `ad-bild-holer` holt die Originalbilder ab jetzt darüber. Der Konnektor bleibt
   als zweiter Weg erlaubt, ist aber nicht mehr nötig.
3. **Die Freigabeliste steht im Repo:** `.claude/settings.json` → `permissions.allow`.
   Sie wird mit dem Branch ausgecheckt und gilt damit in jeder Trigger-Session. Fehlt
   dort ein Werkzeug, das die Routine braucht, ist das ein Befund für den Bericht — kein
   Grund, nachzufragen.
4. **Der am Trigger `⚡ Image creation` gespeicherte Prompt ist in einem Punkt veraltet
   und hier überschrieben:** sein Punkt 5 sagt, facebook.com sei blockiert und du sollest
   „den Nutzer nach den direkten Bild-/Video-URLs fragen". Das ist sachlich falsch
   (§3c) **und** es ist eine Rückfrage in einem unbeaufsichtigten Lauf. Nicht danach
   handeln, nicht fragen. Stattdessen `node agent/fetch_ad.js` bzw.
   `bash agent/fetch_ads.sh`, bis zu drei Versuche, und bei endgültigem Fehlschlag die
   Ad-ID in den Bericht. Diesen Prompt kann nur Jeannine selbst ändern; bis dahin gilt
   diese Datei.

**Die einzige Ausnahme** ist eine Rückfrage, die den Lauf nicht aufhält: ein Satz im
Abschlussbericht, der Jeannine um eine Entscheidung bittet. Der gehört an das Ende des
Berichts, nie in die Mitte des Laufs.

## 0a. Jeder Lauf ist für sich vollständig — die vier Trigger sind kein Fließband

Vorgabe von Jeannine am 2026-12-08, nachdem sie die Routine von Hand gestartet hat:

> *„Die Bilder werden kreiert. Allerdings hat das nicht ausgelöst, dass die Bilder
> angeguckt wurden von diesen Agenten, die wir geplant haben, und dass dann die Folie
> erstellt wurde mit den originalen Competitor-Bildern. Das hat nicht stattgefunden.
> Aktuell bringt das, was wir erstellt haben, noch gar nichts."*

**Sie hatte recht.** Die vier Trigger hingen nur an der **Uhr** zusammen — 5:23 Originale,
6:00 Bilder, 7:07 Prüfung, 7:49 Korrektur — und an nichts sonst. Keiner startet den
nächsten. Wird `⚡ Image creation` zu einer anderen Zeit gestartet, rendert dieser Lauf
die Bilder und hört auf: die Originale sind nie geholt worden, niemand prüft die Bilder,
niemand korrigiert sie. Vier Weckuhren sind kein Ablauf.

**Deshalb erledigt jeder Lauf der Haupt-Routine seine Vor- und Nacharbeit selbst:**

| | |
|---|---|
| **ganz zuerst** | `python3 scripts/offene_ads.py` (§2f). Es sagt, welche Zeilen wirklich Arbeit haben — unabhängig davon, ob sich ein Kommentar geändert hat. **Exit 1 heißt: es ist etwas offen, „nichts Neues“ wäre eine Falschaussage.** |
| **dann** | `docs/workflow.md` **Schritt 2.0** — **ein Kommando: `python3 scripts/import_originale.py`** (seit 2026-12-09). Es holt die Arbeitsliste, ruft die **neuen** Links aus dem J9 Success Sheet gedrosselt ab, dedupliziert per MD5, legt den Originale-Ordner an **oder benennt ihn um**, lädt nur Fehlendes hoch, schreibt `QUELL-COPY_*.json`, zählt nach und füllt die Ad-Link-Spalte. Exit 0 = vollständig, Exit 1 = Lücke (Nummern im Bericht), Exit 2 = nichts offen. Den `zeilen-matcher` zum Gegenprüfen startet weiter der Lauf. **Das ist der Schritt, der neue Produkte überhaupt erst sichtbar macht.** Ohne ihn findet der Lauf nur, was im Funnel Sheet schon als Kommentar steht. |
| **dann** | `docs/workflow.md` **Schritt 4a** — Originale-Ordner und `QUELL-COPY_*.json` einer Zeile prüfen und, wenn unvollständig, **in diesem Lauf** nachholen. Unvollständig heißt auch: `ohne_copy` bzw. `ad_ids_ohne_copy` nennt eine Ad (§2i). Nachgeholt wird über `agent/afterlib_api.py`, nie über eine Suche in der Werbebibliothek. |
| **nachher** | `docs/workflow.md` **Schritt 7.5** — pro Bild ein `bild-pruefer`, abgelehnte im selben Lauf nachrendern (max. 3 Versuche), Rest in `flagged_for_regeneration.json` |
| **zum Schluss** | `python3 scripts/check_completeness.py ads …` (§2b). Es prüft seit dem 2026-12-30 auch, ob die Ad-Copy **jede** gelieferte Ad abdeckt (§2g). Exit 1 = nicht „fertig“ melden. |
| **und** | kein `arbeit_echt`-Eintrag `quell_copy_unvollstaendig` mehr offen (§2i). Eine Zeile mit fehlender Quell-Copy kann keine vollständige Ad-Copy-Tabelle haben — „fertig“ wäre dort immer eine Falschaussage. |

Eine Zeile, deren Links Schritt 2.0 gerade eingetragen hat, wird **im selben Lauf**
übersetzt und gerendert — nicht erst am nächsten Morgen.

Der `bild-pruefer` bekommt **nie** den Bildprompt. Deshalb ist seine Prüfung auch im
selben Lauf gültig: ein Unter-Agent hat den Prompt nicht gesehen und liest im Bild nicht,
was der Renderer erwartet hat.

**Die Trigger `BILD-PRUEFER` (07:07) und `KORREKTUR` (07:49) bleiben als Netz darunter**,
aber sie sind nicht mehr die einzige Stelle, an der geprüft und korrigiert wird. „Fertig"
darf im Bericht nur stehen, wenn Schritt 4a **und** Schritt 7.5 in **diesem** Lauf
gelaufen sind **und** `scripts/check_completeness.py ads` mit Exit 0 geantwortet hat.

## 1. Sprache der Bilder — HARTE REGEL, blockierend

Vollständige Spezifikation: **`docs/language-rules.md`** — vor Schritt 5 lesen, jeden Lauf.

Die drei Kernsätze:

1. **Der finale On-Image-Text steht VOR dem Bildprompt fest.** Er wird als
   LOCKED STRING in der Zielsprache geschrieben, in `State/<product>_<market>_locked_strings.md`
   festgehalten und wörtlich in den Higgsfield-Prompt eingesetzt. Das Bildmodell
   übersetzt **nie** selbst.
2. **Kein Wort aus der Quell-Anzeige wandert in den Prompt.** Die Quell-Ad ist
   ausschließlich Layout-/Bildreferenz. Jeder Prompt enthält explizit:
   *"Ignore all text visible in the reference image."*
3. **Kein Wort im gerenderten Bild darf fehlen im LOCKED STRING.** Erscheint im Render
   irgendein Wort, das nicht im LOCKED STRING steht — auch auf Verpackung, Etikett,
   Preisschild, Hintergrundschild — ist das Bild abgelehnt und wird neu generiert.
3a. **Nichts weglassen, Visual nicht verändern.** Vorgabe von Jeannine am 2026-11-12.
   Jedes sichtbare Textelement der Quell-Ad erscheint übersetzt im Zielbild — auch
   Arzt-Zuschreibungen, Befundnamen, Prozentzahlen und Zeitangaben. Der Wortlaut wird
   übersetzt, nicht gekürzt oder umformuliert. Das Visual bleibt identisch: gleiche
   Elemente, gleiche Badges, gleiche Anordnung. Hält die Routine eine Stelle für heikel,
   wird sie trotzdem geliefert und im Abschlussbericht benannt — die Entscheidung trifft
   Jeannine. Vollständige Regel: `docs/language-rules.md` Abschnitt 2a; sie sticht die
   6-Wörter-Empfehlung in Abschnitt 3 und die Claim-Vorsicht in 4.4 (F).

4. **Jedes Wort im LOCKED STRING selbst muss ein echtes, existierendes Wort der
   Zielsprache sein — für JEDE Sprache, nicht nur FRCA/FI.** Keine erfundenen oder nur
   plausibel klingenden Wörter, keine mechanisch zusammengebauten Komposita, keine
   falschen Endungen — besonders kritisch auf Verpackungen, Etiketten und Preisschildern.
   Vollständige Regel: `docs/language-rules.md` Abschnitt 1a. Gilt automatisch für jeden
   künftigen Markt.

Zielvarianten:

- **FRCA** = Québec-Französisch (wie in Québec geschrieben/gesprochen), **nicht**
  Frankreich-Französisch. Anrede immer **tu**, nie *vous*.
- **NLBE** = EIN neutrales Niederländisch für Niederlande UND Flandern, keine
  Länder-Marker. Anrede immer **je / jouw**, nie *u / uw*. Preis `€ 29,95`, `50%`.
  Regel: `docs/language-rules.md` 4.3.
- **ZA** = südafrikanisches Englisch, britische Schreibweise (`-ise`, `colour`), Ton wie
  in der Quell-Ad. Preis `R299.99`, `50%`, `FREE DELIVERY`. Regel: `docs/language-rules.md` 4.4.
- **FI** = natürliches Finnisch eines Muttersprachlers. Keine maschinell
  zusammengesetzten Komposita, keine erfundenen Wörter.

5. **FREIGABE VOR DEM RENDERN — blockierend.** Vor dem ersten `generate_image`-Call
   jeder Ad muss `python3 scripts/check_locked_string.py <MARKET_CODE> <locked_strings.md>`
   mit Exit-Code 0 durchlaufen sein, und in der `locked_strings.md` muss pro Textelement eine
   `FREIGABE 4.x(A):`-Zeile stehen (4.1 FRCA, 4.3 NLBE, 4.4 ZA). Exit 1 oder fehlender
   Block = **nicht rendern**.

   **Einzige Ausnahme: textlose Quell-Ads.** Zeigt die Quelle überhaupt kein Wort im Bild,
   gibt es nichts zu übersetzen und deshalb keinen LOCKED STRING. Dann — und nur dann —
   tritt an die Stelle der `locked_strings.md` eine Datei `<Produkt>_<Markt>_TEXTLOS.md`
   im State-Ordner, mit einer eigenen Zeile `QUELL-AD <n>: kein On-Image-Text` **pro**
   Quell-Ad, geprüft mit
   `python3 scripts/check_locked_string.py <MARKT> --textlos <datei>`.
   **Ohne diese Datei bleibt die fehlende `locked_strings.md` ein Befund.** Die Ausnahme
   gilt nur, wenn sie vorher aufgeschrieben wurde, nie wenn sie hinterher behauptet wird.
   Grund: am 2026-12-07 hat der Bild-Prüfer Minnax FI als §1.5-Verstoß gemeldet, weil
   „kein Text vorhanden" und „Datei vergessen" im State-Ordner gleich aussahen — beide
   Male lag dort nichts. Vollständige Regel: `docs/language-rules.md` Abschnitt 1b.
   Vollständige Regel: `docs/language-rules.md` Abschnitt 4a.
   Der Grund: die QA in Abschnitt 5 vergleicht das Bild mit dem LOCKED STRING und kann
   deshalb nie finden, dass der LOCKED STRING selbst schon Frankreich-Französisch war.
   Genau dort ist FRCA monatelang durchgerutscht — bei FI kann das nicht passieren,
   weil falsches Finnisch als Nicht-Finnisch auffällt, falsches Québécois aber immer
   noch gültiges Französisch ist.

**Ein Prompt-Hinweis allein ist kein Nachweis.** Erst der geprüfte Render zählt
(`docs/language-rules.md`, Abschnitt 5).

## 2. Modelle — ZWEI verschiedene, beide fest verankert

Nicht verwechseln, beide sind Pflicht:

- **Claude-Modell dieser Routine: Opus.** Wird am Trigger gesetzt (`update_trigger`,
  Feld `model`), **nicht** über Prompt-Text — eine Anweisung wie "nutze Opus" im Prompt
  hat keinerlei Wirkung. Wird ein Lauf auf einem schwächeren Modell gestartet, im
  Abschlussbericht ausdrücklich vermerken.
- **Higgsfield-Bildmodell: `nano_banana_pro`.** Wird bei **jedem** `generate_image`-Call
  (Produktbild in Schritt 3 UND jede einzelne Ad in Schritt 5) direkt als Parameter
  `model: nano_banana_pro` übergeben. **Kein Ausprobieren mit einem Standard-/anderen
  Modell zuerst und Wechsel erst bei Fehlschlag** — das hat in der Vergangenheit Credits
  für verworfene Zwischenversuche verbrannt. Siehe `config/automation.config.json` →
  `image_model`.

## 2a. Bildgröße — Mindestmaß 600 × 600 px, blockierend

Vorgabe von Jeannine am 2026-10-07. Gilt für **jede** Bilddatei, die im Lieferordner
landet — gerenderte Ad, Produktbild und unverändert übernommene (textlose) Ad.

- **Jede Seite** (Breite UND Höhe) mindestens **600 px**. `300 × 400`, `480 × 600` oder
  `335 × 600` sind abgelehnt — auch wenn das Seitenverhältnis stimmt und auch wenn die
  Quell-Anzeige selbst so klein war.
- **Das Seitenverhältnis bleibt exakt das der Quell-Anzeige.** Die Mindestgröße wird nie
  durch Beschneiden oder Strecken erreicht, sondern nur durch größeres Rendern bzw.
  `Higgsfield.upscale_image`. Richtwert beim Rendern: lange Seite ~2048 px.
- **Nachweis vor dem Upload, pro Datei:**
  `python3 scripts/check_image_size.py <datei> …` muss mit Exit-Code 0 durchlaufen.
  Exit 1 = **nicht hochladen**, größer neu rendern. Geschätzte Maße oder der
  `aspect_ratio`-Parameter sind kein Nachweis — es zählt die gemessene Pixelgröße.
- Gemessene Maße jeder hochgeladenen Datei in die State-Datei und in den Abschlussbericht.

Vollständige Regel: `docs/workflow.md` Schritt 7.1a (Pass-through-Sonderfall dort in
Anhang A.5).

## 2b. Vollständigkeit — zählen, nicht hoffen (blockierend)

Vorgabe von Jeannine am 2026-12-07, nachdem sie es von Hand nachgezählt hat.

**Belegt an diesem Tag:** J9 Zeile 223 `Rectafix` hatte 10 verschiedene Ad-IDs, im
Originale-Ordner lagen **3** Bilder. Im Lieferordner `2026-12-07 - Venosia` lagen **2**
gerenderte Ads. Beides ist durchgerutscht, weil jeder Schritt nur gemeldet hat, was er
geschafft hat, und nie, was er schuldig geblieben ist.

Deshalb vor dem Abschlussbericht, pro Produkt:

```bash
python3 scripts/check_completeness.py ads <quell_ordner_id> <liefer_ordner_id> <produkt> <markt>
```

- **Exit 0** = so viele gerenderte Ads wie Quell-Bilder, plus Produktbild, plus
  Ad-Copy-Dokument. Erst dann darf „fertig" im Bericht stehen.
- **Exit 1** = das Skript nennt die **fehlenden Nummern**. Dann genau diese nachholen
  (Resume nach §3a, die vorhandenen nicht neu erzeugen) und die Lücke im Bericht
  benennen. **Nie „erledigt" melden, wenn hier Exit 1 steht.**

Für die Quellseite dasselbe mit `originale <ordner_id> <konkurrent> --soll <anzahl IDs>`.
Vollständige Regel: `docs/workflow.md` Schritt 7.2.

## 2d. EIN Produktfoto für alle Ads einer Zeile — blockierend

Vorgabe von Jeannine am 2026-12-07, nachdem sie den Lieferordner gesehen hat.

`docs/workflow.md` Schritt 3 sagt es seit je: pro Zeile wird **einmal** ein Produktfoto
erzeugt und danach in **jeder** Ad dieser Zeile nur noch **referenziert** — nie neu
erzeugt. Am 2026-12-07 ist genau das nicht passiert. Im Lieferordner
`2026-12-07 - Venosia` hat das Produktfoto eine **Goldkappe** und das Etikett
„KOLLAGEENI-TUKI TYYNYLLE / Uudelleenrakennus suklaan voimalla" mit vier Siegeln; Ad 7
zeigt eine **Silberkappe** mit „6 tehokasta ainesosaa / 100 % luonnollinen /
Optimaalinen koostumus" und keinem Siegel. Das Bildmodell hat sich die Flasche jedes Mal
neu ausgedacht, weil das Produktfoto dem Call nicht als Referenzbild beilag.

Deshalb, bei **jedem** `generate_image`-Call einer Ad (Schritt 5):

1. **Das Produktfoto der Zeile liegt als Referenzbild bei.** Nicht beschrieben, nicht
   nacherzählt — als Bild übergeben, zusammen mit der Quell-Ad. Der Prompt sagt
   ausdrücklich, dass Behälter, Verschluss, Etikett und Siegel **exakt** aus dem
   Produktfoto zu übernehmen sind.
2. **Jede Zeile auf dem Etikett steht im LOCKED STRING.** Eine Etikettzeile, die nur im
   Render auftaucht, ist nach §1 Punkt 3 ein Ablehnungsgrund — auch wenn sie sprachlich
   einwandfrei ist. „6 tehokasta ainesosaa" war genau so ein Fall.
3. **Der `bild-pruefer` bekommt das Produktfoto mit** und vergleicht Verschluss,
   Etikettaufbau, Etikettzeilen und Siegel. Siehe `.claude/agents/bild-pruefer.md`,
   Abschnitt „Zweite Prüfung: ist es dieselbe Flasche?".

**Der Prüf-Agent ist nie optional.** Fehlt er (`Agent type 'bild-pruefer' not found`),
wird er nicht nachgebaut und es wird auch nicht selbst geprüft — der Lauf meldet das als
ersten Punkt und hört auf. Wer gerendert hat, liest im Bild, was er erwartet.

## 2e. Zuordnung prüfen — gehört die Copy zur richtigen Ad? (blockierend)

Vorgabe von Jeannine am 2026-12-07: *„bist du sicher, dass die Copy von den Ads gehört zu
den richtigen Ads? Hast du abgeglichen von den Bildern, ob es wirklich die richtigen Ads
sind? Mache einen Prüf-Agenten dafür."*

Die Nummer im Lieferordner ist **nicht** die Nummer der Quell-Ad. Fehlt in der Quelle eine
Nummer, verschiebt sich alles danach — bei Rectafix/Venosia gab es die Quell-Bilder 1–6
und 9–12, daraus wurde im Lieferordner 1–10, und `AD 7` ist dort Quell-Ad 9. Diese
Verschiebung wurde bisher **aus einer Liste übernommen und nie am Bild nachgesehen**.
Stimmt sie nicht, bekommt jede Ad ab der Lücke den Text einer anderen — und das fällt
niemandem auf, weil beide Texte für sich sprachlich einwandfrei sind.

Deshalb, **nach** den Bildern und **vor** dem Abschlussbericht, pro gelieferter Ad ein
Agent `copy-zuordnungs-pruefer` (`.claude/agents/copy-zuordnungs-pruefer.md`). Er bekommt:

1. das gelieferte Bild,
2. das **behauptete** Quell-Bild,
3. die dieser Ad zugeordnete Copy,
4. die Quell-Copy derselben Quell-Ad,
5. und den Hinweis, dass alle übrigen Quell-Bilder zum Quervergleich daneben liegen.

Er vergleicht **Bildaufbau mit Bildaufbau** (nicht Text mit Text — alle Ads einer Zeile
reden über dasselbe Thema, das beweist nichts) und **Copy mit Quell-Copy** an Zahlen und
Eigennamen. Meldet er `ZUORDNUNG FALSCH` oder `COPY FALSCH`, ist der Lieferordner nicht
fertig: die Zuordnung wird korrigiert und die Tabelle neu geschrieben, bevor „fertig" im
Bericht steht.

**Der Agent ist nie optional**, dieselbe Regel wie in §2d: fehlt er
(`Agent type 'copy-zuordnungs-pruefer' not found`), wird er nicht nachgebaut und es wird
auch nicht selbst geprüft — der Lauf meldet das als ersten Punkt und hört auf. Registriert
wird er wie die anderen über das Setup-Skript der Umgebung `J9 Images`.

## 2f. Arbeit findet man durch Zählen, nicht durch Kommentare-Lesen (blockierend)

Vorgabe von Jeannine am 2026-12-30: *„warum auch teilweise die Routine nicht einfach
greift und die Bilder erstellt, weil teilweise die Ads nicht erstellt werden für mehrere
Tage, obwohl ja alles da drin ist"*.

**Die Ursache stand in `docs/workflow.md` Schritt 2 Punkt 2:** eine Zeile wurde nur
bearbeitet, wenn ihr *Kommentar-Fingerprint* neu oder geändert war — „Ist nichts neu:
Lauf beenden". Diese Auswahl ist **ereignisbasiert** und damit blind für den einzigen
Zustand, auf den es ankommt: *liegt im Lieferordner, was liegen soll?*

Drei Wege, auf denen eine fertig vorbereitete Zeile dadurch liegen bleibt — alle belegt:

1. **Schritt 2.0 schreibt den Ordner-Link als Zellwert**, nicht als Kommentar. Es ändert
   sich also gar kein Kommentar-Fingerprint, und die Zeile wird nie als „neu" erkannt.
2. **Der Fingerprint wird in Schritt 8 geschrieben, ohne zu prüfen, ob etwas geliefert
   wurde.** Bricht ein Lauf danach ab (Credits leer, Absturz), gilt die Zeile für immer
   als gesehen.
3. **`sheet.import_tabs` ist `["FI","ZA"]`** — FRCA- und NLBE-Zeilen tauchen in keiner
   Arbeitsliste auf.

**Deshalb, als ERSTER Schritt jedes Laufs, vor Schritt 2:**

```bash
python3 scripts/offene_ads.py            # alle Märkte
python3 scripts/offene_ads.py --markt ZA --kurz
```

Das Skript liest **keinen** State und **keine** Kommentare. Es vergleicht pro Zeile
Originale-Ordner gegen Lieferordner gegen Ad-Copy und nennt, was fehlt.

- **Exit 0** = nichts offen. Nur dann darf ein Lauf „nichts Neues" melden und enden.
- **Exit 1** = es gibt Arbeit. Die Felder `arbeit_echt` und `fehlende_ads` sagen, welche.
  **„Nichts Neues" ist dann eine Falschaussage** — auch wenn `processed_comments.json`
  das Gegenteil behauptet.

`processed_comments.json` bleibt als Zusatzsignal erlaubt (es findet geänderte
Kommentare schneller), ist aber **nie mehr** der Grund, einen Lauf zu beenden.

## 2g. Ad-Copy muss JEDE gelieferte Ad abdecken (blockierend)

Vorgabe von Jeannine am 2026-12-30: *„Teilweise passiert es, dass die Add-Copies nicht
für alles geschrieben werden … teilweise fehlen manche Add-Copies für manche Ads."*

**Warum das monatelang durchging:** `scripts/check_completeness.py` hat nur geprüft, ob
eine Datei existiert, deren Name mit `AD-COPY` beginnt. Eine Tabelle mit 6 Zeilen für
16 Ads war damit „ja". Belegt am 2026-12-30 durch Nachzählen in Drive:

| Lieferordner | Ads im Ordner | Ads mit Copy |
|---|---|---|
| `2026-12-27 - Quitvanta` | 11 | 5 |
| `2026-12-28 - Florivelle` | 11 | 5 |
| `2026-12-28 - Senselle` | 16 | 6 |
| `2026-12-27 - Viresta` | 10 | 10, aber eine Zeile ohne Description |

Vier Lieferungen aus drei Tagen, 22 Ads ohne Copy, kein einziger Befund.

```bash
python3 scripts/check_ad_copy.py <liefer_ordner_id> <produkt> <markt>
```

- **Exit 0** = jede Bildnummer im Lieferordner kommt in Spalte A genau einmal vor, und
  Primary Text, Headline und Description sind gefüllt. `AD 1, 2, 3` deckt drei Nummern
  ab — das ist die gewollte Zusammenlegung aus §2c, kein Fehler.
- **Exit 1** = Lücke, Dublette, leere Zelle oder eine Copy ohne Bild. **Nicht „fertig"
  melden.** Genau die genannten Nummern nachübersetzen, die vorhandenen nicht neu
  schreiben.
- **Exit 2** = es liegt überhaupt keine Ad-Copy im Ordner.

`scripts/check_completeness.py ads` ruft diese Prüfung seit dem 2026-12-30 selbst auf und
gibt Exit 1 weiter. Wer §2b befolgt, befolgt §2g automatisch mit.

## 2h. Doppelte Bilder erkennt man optisch, nicht per MD5 (blockierend)

Vorgabe von Jeannine am 2026-12-30: *„Oft passiert es aber, dass wir Fotos doppelt haben,
die gleich aussehen."*

Bis dahin verglich die Routine **nur Bytes** (`md5()` in `agent/build_quellcopy.py` und
`scripts/import_originale.py`). Facebook liefert dasselbe Motiv aber regelmäßig zweimal
aus — anderer CDN-Parameter, andere JPEG-Qualität, anderes Byte-Ergebnis. Gemessen:

| Originale-Ordner | Dateien | verschiedene Motive |
|---|---|---|
| `nicora - Hengivra` | 22 | **15** |
| `prosta vit - Prostavia` | 12 | **10** |

Das kostet doppelt: die Vollständigkeitsprüfung meldet dauerhaft fehlende Ads, die es nie
gab — und **die Copy-Nummern verrutschen**, weil dasselbe Motiv zwei Nummern bekommt. Das
ist die Ursache der falsch zugeordneten Ad-Copy, die Jeannine am 2026-12-29 im
Airvanta-Sheet gefunden hat.

Beide Nummerierungsstellen benutzen jetzt **dieselbe** Funktion:

```bash
python3 agent/bildhash.py <ordner_id>              # Drive-Ordner nachsehen
python3 agent/bildhash.py --lokal <datei> ...      # lokal
```

aHash über 16×16 Graustufen, 256 Bit, Schwelle 12. Gemessen lagen echte Dubletten bei
0–2 Bit, verschiedene Motive derselben Kampagne bei über 60. Fehlt Pillow, fällt das
Modul auf MD5 zurück und **sagt das** — es bricht nie einen Lauf ab.

**`QUELL-COPY_<Konkurrent>.json` trägt seit dem 2026-12-30 pro Copy den Dateinamen
(`bild`), zu dem sie gehört.** Eine Zählung allein verrutscht, sobald jemand später ein
Bild in den Ordner legt; ein Dateiname nicht. `scripts/offene_ads.py` meldet
`quell_copy_passt_nicht`, wenn `anzahl` nicht zur Zahl der Motive im Ordner passt — genau
der Befund, der Airvanta, Quitvanta, Senselle und Florivelle am ersten Tag aufgefallen
wäre.

## 2i. Eine unvollständige Quell-Copy ist ein Befund, kein Erfolg (blockierend)

Vorgabe von Jeannine am 2026-12-30: *„Es ist ja nicht nur der Fakt, dass es jetzt mit
diesen 6 Produkten ist, sondern es ist ja immer wieder weiter das Problem, dass es immer
wieder passiert. Ich will, dass das Problem grundsätzlich fixt."*

**Das ist die gemeinsame Ursache fast aller Ad-Copy-Fehler.** `agent/build_quellcopy.py`
hat jede Ad, deren Abruf scheiterte, in einen Block `ohne_copy` geschrieben — und danach
mit **Exit 0** geendet. Kein Schritt danach hat diesen Block je gelesen. Der Lauf hielt die
Datei für fertig, nummerierte die verbliebenen Copies von 1 an durch und deckte den Rest
mit einer Füllzeile ab. Daraus entstehen **gleichzeitig** die fehlenden Ad-Copies, die
verrutschte Zuordnung und die scheinbar doppelten Motive.

Belegt am 2026-12-30 an sechs ZA-Lieferungen vom 27./28.12.2026:

| Lieferung | Ad-IDs | Copies in der Datei | in `ohne_copy` | Folge in der Tabelle |
|---|---|---|---|---|
| `2026-12-27 - Viresta` | 11 | 6 | 5 | Zeile `AD 7, 8, 9, 10` ohne Description |
| `2026-12-27 - Prostiva` | 11 | 6 | 5 | Zeile `AD 7, 8, 9, 10` ohne Description |
| `2026-12-27 - Pulmiva` | 11 | 7 | 5 | Ads 6, 7, 8, 9 ganz ohne Copy |
| `2026-12-27 - Quitvanta` | 15 | 8 | 7 | Ads 2, 4, 7, 8, 9, 11 ganz ohne Copy |
| `2026-12-28 - Florivelle` | 9 | 5 | 6 | 6 leere Zellen |
| `2026-12-28 - Senselle` | 8 | 8 | 0 | AD 9 und AD 10 ganz leer |

Der Grund stand in jeder dieser Dateien wörtlich drin: *„Bot-Schutz hat nach 14 Reloads
immer noch nicht durchgelassen"*. **Genau diese Ads liefert die AfterLib-REST-API
klaglos** — am 2026-12-30 nachgewiesen für `1118603930412124`, die seit dem 27.12. als
nicht abrufbar galt.

Verbindlich, in jedem Lauf:

1. **`agent/build_quellcopy.py` holt jede Ad ohne Copy über `agent/afterlib_api.py` nach.**
   Das ist `Bash`, kein Konnektor (§4d) — es geht also auch unbeaufsichtigt und in einem
   Unter-Agenten. Es wird **nicht** in der öffentlichen Werbebibliothek gesucht; eine dort
   nicht gefundene Ad bleibt ein Befund (§4d Punkt 3).
2. **Exit 3 heißt: mindestens eine Ad-ID hat keine Copy.** Die Datei ist geschrieben und
   brauchbar, aber sie deckt nicht alle Ads ab. `scripts/import_originale.py` wertet das
   aus und zählt die Zeile als **Lücke**. „Erledigt" darf dann nicht im Bericht stehen.
   Die offenen IDs stehen in `ad_ids_ohne_copy`.
3. **`scripts/offene_ads.py` findet das auch in alten Ordnern.** Es meldet
   `quell_copy_unvollstaendig`, sobald `ohne_copy` bzw. `ad_ids_ohne_copy` eine Ad nennt,
   die keine Copy hat und nicht als optische Dublette übersprungen wurde. Das zählt zu
   `arbeit_echt` — eine solche Zeile gilt nie als fertig, egal was im State steht.
4. **Die Copy wird zusätzlich je Ad-ID abgelegt.** `copies` ist nach laufender Nummer
   geschlüsselt, und eine laufende Nummer verrutscht, sobald jemand später ein Bild in den
   Ordner legt oder eine Ad in diesem Lauf kein Bild bekommt. `copies_nach_ad_id`
   verrutscht nie. Schritt 7.3 und der `copy-zuordnungs-pruefer` lesen **bevorzugt dort**.

**Die Zahl `anzahl` ist kein Nachweis für Vollständigkeit.** Sie zählt nur die Copies, die
angekommen sind, nie die, die fehlen. Eine Datei mit `anzahl: 8` und sieben Ads in
`ohne_copy` sah bis zum 2026-12-30 genauso aus wie eine vollständige.

## 2j. Ad-Nummern in der Copy-Tabelle werden geparst, nicht geraten (blockierend)

Zwei Lesefehler in `scripts/check_ad_copy.py`, beide am 2026-12-30 belegt und behoben:

- **Bereiche.** `AD 1-3` wurde als `[1, 3]` gelesen — die 2 fiel lautlos weg. Je nach
  Tabelle meldete die Prüfung dadurch eine Lücke, die es nicht gab, oder übersah eine, die
  es gab. Jetzt wird der Bereich ausgeschrieben: `[1, 2, 3]`.
- **Buchstaben-Varianten.** `AD 1, AD 1b, AD 2, AD 2b` (so steht es in der
  Senselle-Tabelle vom 28.12.) ergab `[1, 1, 2, 2]` und damit zwei gemeldete Dubletten,
  die keine sind — `1b` ist dieselbe Bildnummer in einer zweiten Variante, keine zweite
  Abdeckung von Bild 1. Jetzt zählt jede Nummer je Zeile genau einmal.

Eine gemeldete Dublette oder Lücke, die aus einer Schreibweise des Labels entsteht, ist
schlimmer als keine Prüfung: sie lenkt den nächsten Lauf auf eine Ad, der nichts fehlt,
und lässt die echte Lücke daneben stehen.

## 2k. Sperren gelten über Formatgrenzen hinweg (blockierend)

`scripts/row_lock.py` liest Sperren als Schlüssel der obersten Ebene (`ZA!44`). In
`State/row_locks.json` des Marktes ZA liegt aber bis heute die **ältere, von Hand
geschriebene Form** — `{"locks": [{"key": "ZA-37", "status": "released", …}],
"open_locks": []}`. Sie stammt aus der Zeit, als die Sperrregel nur als Prosa in
`docs/workflow.md` stand (§3).

Zwei Folgen, beide am 2026-12-30 belegt:

1. **`row_lock.py show` ist abgestürzt** (`AttributeError: 'list' object has no attribute
   'get'`), sobald jemand nachsehen wollte, wer eine Zeile hält.
2. **`acquire` hat die Alt-Sperren nicht gesehen.** Eine offene Sperre in der alten Form
   ist dort unsichtbar — zwei Sessions können dieselbe Zeile nehmen. Genau dieser Schaden
   ist am 2026-08-28 schon einmal eingetreten (Dermaflex FI, 12 doppelt gerenderte Bilder).

Beides ist behoben: beim Lesen werden offene Alt-Sperren in die heutige Form übersetzt
(`ZA-44` → `ZA!44`, `tab`+`row` → `ZA!45`), freigegebene ignoriert, und `show` meldet
fremde Einträge, statt abzustürzen. **Geschrieben wird weiter nur die heutige Form**; die
alten Listen bleiben unangetastet in der Datei stehen.

## 2c. Ad-Copy-Dokument im Lieferordner (Pflicht)

Vorgabe von Jeannine am 2026-12-07. Läuft **nach** den Bildern, erzeugt kein Bild und
verbraucht keine Higgsfield-Credits.

In **denselben** Lieferordner wie die gerenderten Ads gehört eine **Google-Tabelle**
`AD-COPY <Produkt> <Markt>` mit diesem Aufbau — Spalte für Spalte, `A` bis `I`:

| A: Ad | B: Primary Text | C: Headline | D: Description | E | F | G: Primary Text (EN) | H: Headline (EN) | I: Description (EN) |
|---|---|---|---|---|---|---|---|---|
| AD 1, 2, 3 | … | … | … | *leer* | *leer* | … | … | … |

**Sonst nichts.** Keine Anmerkungen, keine Lokalisierungsliste, kein Vorspann, keine
zweite Datei. Vorgabe von Jeannine am 2026-12-07, nachdem die erste Fassung als
Textdatei mit Anmerkungsblöcken geliefert wurde: *„ich will ein Google-Drive-Sheet, wo
bezeichnet steht Ad 1, 2, 3, 4 usw. und dann Text, Headline und Description in der
richtigen Sprache lokalisiert, das wars, sonst kein Text."*

**Gleiche Copy = EINE Zeile.** Nachtrag von Jeannine am 2026-12-07: *„wenn mehrere Ads
die gleiche Ad-Copy haben, dass du das zusammen reinmachst, also dass du dann links
reinschreibst Ad XYZ und dann die Ad-Copy, wenn das die gleiche ist."* Zeilen mit
identischem Primary Text **und** Headline **und** Description werden zu einer Zeile
zusammengelegt, links steht dann `AD 1, 2, 3`. Die Reihenfolge ist die der ersten Ad der
Gruppe. Verglichen wird der **ganze** Text, deutsche wie englische Spalte: gleicher
Primary Text bei anderer Headline ist **nicht** dieselbe Copy und bleibt getrennt. Im
Modus `eine_fuer_alle` bleibt dadurch genau eine Zeile übrig. Das macht
`agent/ad_copy_sheet.py` selbst — nichts von Hand zusammenfassen.

**Englische Fassung rechts, nach zwei leeren Spalten.** Nachtrag von Jeannine am
2026-12-07: *„kannst du bitte rechts an die Seite, also erstmal so 2 Spalten freilassen
oder so und dann an die Seite … die englische Übersetzung anschreiben."* Spalten `E` und
`F` bleiben leer, `G`/`H`/`I` tragen Primary Text, Headline und Description auf Englisch.
Die englische Fassung ist dieselbe Copy, nur auf Englisch — es gilt dort dieselbe Regel
wie für die Zielsprache: nichts weglassen, nichts abschwächen, nichts umformulieren.
Lokalisiert wird in der englischen Spalte **nicht** zurück: Produktname, URL und Preis
stehen dort genauso wie in der Zielsprache. Liefert der Agent keine englische Fassung,
bleiben `G`–`I` leer, aber die Spalten bleiben stehen — die Tabelle hat nie zweierlei
Aufbau.

**Die Ad-Nummer ist die des Bildes im Lieferordner, nicht die der Quell-Ad.** Die beiden
gehen auseinander, sobald in der Quelle Nummern fehlen: am 2026-12-07 hatte Rectafix die
Quell-Bilder 1–6 und 9–12, die Routine hat daraus fortlaufend 1–10 gerendert. `AD 7` im
Lieferordner ist dort Quell-Ad 9. Im Zweifel die Bilder vergleichen, nicht die Nummern
gleichsetzen.

Geschrieben wird mit:

```bash
python3 agent/ad_copy_sheet.py <liefer_ordner_id> <produkt> <markt> <zeilen.json>
```

Exit `0` = in die Tabelle geschrieben **und zurückgelesen**. Exit `3` = im Ordner lag
keine Tabelle, deshalb wurde `AD-COPY_<Produkt>_<Markt>.csv` angelegt — die Daten sind
vollständig da, aber es ist keine Tabelle; **das gehört so in den Bericht**. Grund: der
Service-Account hat kein Drive-Kontingent und kann keine Datei anlegen, nur eine
bestehende füllen. Einmal eine leere Tabelle `AD-COPY <Produkt> <Markt>` in den Ordner
legen, und die Routine füllt sie ab dann allein. Exit `1` = Fehler, nichts geschrieben.

Die Tabelle ist die **einzige** zusätzliche Datei im Lieferordner; für alles andere gilt
`docs/workflow.md` Schritt 8 Punkt 1 weiter, der LOCKED-STRING-Nachweis bleibt in
`State/`.

- Quelle der Copy: `agent/fetch_ad.js` legt pro Ad `<id>_copy.json` ab (Primary Text,
  Headline, Description, CTA, Ziel-URL). Fehlt sie, liest der Agent die Copy aus dem
  Quellbild.
- Agent: `ad-copy-uebersetzer`, einer pro **verschiedener Quell-Copy**, höchstens vier
  gleichzeitig. **Vorher gruppieren, nicht hinterher.** Quell-Ads mit Zeichen für Zeichen
  identischer Copy gehen als **ein** Auftrag an **einen** Agenten, mit allen betroffenen
  Ad-Nummern. Sonst übersetzen zwei Agenten denselben Text unabhängig und liefern zwei
  verschiedene Fassungen — belegt am 2026-12-07 bei Venosia FI: Quell-Ad 1 und 2 hatten
  denselben Text (13 328 Zeichen), in der Tabelle standen 13 283 und 13 379 Zeichen mit
  verschiedenen Headlines; ebenso Quell-Ad 4 und 11. Jeannine dazu: *„warum haben die
  verschiedene Ad-Copys? Du sollst dir keine ausdenken, sondern genau übersetzen und
  lokalisieren."*
- Ablage: `python3 agent/ad_copy_sheet.py` (oben). Es liest nach dem Schreiben zurück
  und bricht bei Abweichung ab.
- **Modus**, aus `config/automation.config.json` → `ad_copy`, Vorrang
  `modus_pro_produkt` > `modus_pro_markt` > `modus_default`:
  `pro_ad` (jede Ad ihre eigene Copy, Normalfall) oder `eine_fuer_alle` (eine Copy für
  alle Ads des Produkts). Jeannine sagt den Wunsch im Chat, er wird **dort** eingetragen
  und gepusht — ein Chat allein wirkt nicht, weil die Routine unbeaufsichtigt läuft und
  nur das Repo liest. Dafür gibt es einen Befehl, damit der Satz im Chat genügt:

  ```bash
  python3 scripts/set_ad_copy_mode.py                      # zeigt, was gerade gilt
  python3 scripts/set_ad_copy_mode.py eine_fuer_alle       # Standard für alles
  python3 scripts/set_ad_copy_mode.py pro_ad --markt FI    # nur für einen Markt
  python3 scripts/set_ad_copy_mode.py eine_fuer_alle --produkt Venosia
  python3 scripts/set_ad_copy_mode.py --loeschen --produkt Venosia
  ```

  Das Skript ändert nur die Config und nennt danach den Push-Befehl. **Es committet
  nicht selbst** — auf dem Branch, von dem die Routine liest, soll nichts ungeprüft
  landen. Ohne Push bleibt der alte Modus gültig.

**Übersetzt UND lokalisiert**, und zwar nur: Produktname, URL, Währung im Format des
Zielmarkts, Maße, Länderbezug, Lieferversprechen. **Sonst wird nichts verändert** —
nichts weggelassen, nichts vereinfacht, nichts umformuliert, nichts abgeschwächt, der Ton
bleibt genauso aggressiv wie im Original. Heikle Stellen werden **geliefert** und im
Bericht benannt; die Entscheidung trifft Jeannine. Gleiche Logik wie §1 Punkt 3a, nur für
Text. Vollständig: `docs/workflow.md` Schritt 7.3 und
`.claude/agents/ad-copy-uebersetzer.md`.

## 3. Nebenläufigkeit

Zwei gleichzeitig laufende Sessions dürfen nie dieselbe Sheet-Zeile bearbeiten — das hat
bereits einmal einen kompletten doppelten Bildersatz erzeugt und Credits verschwendet.
Jede Session sperrt eine Zeile vor der Generierung über
`State/row_locks.json` (30-Minuten-TTL) und gibt sie danach wieder frei. Siehe
`docs/workflow.md` Schritt 2a. Verpflichtend, kein Sonderfall.

**Seit dem 2026-12-07 gibt es dafür Code — nicht mehr von Hand:**

```bash
python3 scripts/row_lock.py acquire <state_ordner_id> "<MARKT>!<zeile>"   # vor dem Rendern
python3 scripts/row_lock.py release <state_ordner_id> "<MARKT>!<zeile>"   # danach, immer
```

Der **Exit-Code ist die Antwort**: `0` = Sperre gehört dir, weiter. `2` = andere Session
hält die Zeile, **überspringen und nichts generieren** (das Skript liefert den Satz für
den Bericht im Feld `bericht`). `1` = Fehler, auch dann **nicht generieren**.
Schlüsselform `FI!164`, für den Tab `Winning Products` `WP-FI!87`.

Vorher stand die Regel nur als Prosa in `docs/workflow.md` und es gab keine Zeile Code
dazu. Belegter Schaden ohne sie (`config/automation.config.json` → `concurrency_lock`):
am 2026-08-28 liefen zwei Sessions auf derselben Zeile (Dermaflex FI), die Ordner
`Dermaflex` und `dernaflex2` entstanden gleichzeitig, 12 Bilder wurden doppelt gerendert
und wieder verworfen.

## 3a. Resume — nach Abbruch nur Fehlendes nachholen

Bricht ein Lauf mitten in einer Zeile ab (Credits alle, Absturz, Fehler), generiert der
nächste Lauf **nicht** die ganze Zeile neu, sondern nur die Ad-Bilder, die im
Zielordner noch fehlen oder in `State/flagged_for_regeneration.json` als falsch markiert
sind. Bereits vorhandene, nicht markierte Bilder bleiben unangetastet. Siehe
`docs/workflow.md` Schritt 2b. Verpflichtend, kein Sonderfall.

## 3d. Gesperrte Produkte — nie wieder anfassen (blockierend)

Vorgabe von Jeannine am 2026-12-08: **Venosia muss nicht mehr verändert werden.**

Verbindliche Liste: `config/automation.config.json` → `gesperrte_produkte.liste`.
Für jedes Produkt auf dieser Liste gilt, in **jedem** Trigger:

- **`BILD-PRUEFER` prüft es nicht** und setzt keinen Eintrag in
  `flagged_for_regeneration.json` dafür — auch nicht, wenn die Bilder jünger als 24 Stunden
  sind und auch nicht, wenn ein alter Eintrag noch offen aussieht.
- **`KORREKTUR` rendert es nicht neu**, egal was in `flagged_for_regeneration.json` steht.
  Vorhandene Einträge dazu werden **nicht** gelöscht, sondern übersprungen und im Bericht
  als „gesperrt, übersprungen" genannt.
- Die Haupt-Routine erzeugt dafür keine neuen Bilder und lädt nichts nach.

Grund: ohne diese Regel hätte der erste echte `KORREKTUR`-Lauf die vier am 2026-12-07
geflaggten Venosia-Ads neu gerendert — gegen Jeannines ausdrückliche Anweisung und auf
Kosten von Higgsfield-Credits. Ein Produkt kommt von der Liste nur runter, wenn Jeannine
es sagt.

## 3e. Fehler im LOCKED STRING sind durch Neurendern nicht behebbar (blockierend)

Vorgabe aus dem Lauf vom 2026-12-08. **Dies ist der teuerste Fehlertyp der ganzen
Routine**, weil er aussieht wie ein Bildfehler und keiner ist.

Steht der Fehler im LOCKED STRING selbst, schreibt das Bildmodell ihn **getreu ab**. Der
Render ist damit korrekt, der `bild-pruefer` lehnt ihn trotzdem ab, `KORREKTUR` rendert
neu, bekommt dasselbe Ergebnis und verbrennt drei Versuche — **jeden Tag neu**, weil der
Eintrag in `flagged_for_regeneration.json` nie zugeht. Belegt am 2026-12-08:

| Stelle | im LOCKED STRING stand |
|---|---|
| FI 165 Aistelle Ad 7 | `org@smia` im Zitatblock |
| FI 166 Movelle, FI 167 NiskaVire Ad 4 | `<FUNNEL-URL FEHLT>` |

Deshalb:

1. **`scripts/check_locked_string.py` prüft das jetzt marktunabhängig** (Funktion
   `pruefe_schrott`): kaputte Tokens mit `@`, Platzhalter wie `<…>` / `TODO` / `FEHLT`,
   Mojibake, HTML-Reste, literale `\n`, lateinisch-kyrillische Mischwörter. Exit 1 =
   **nicht rendern**, in jedem Trigger, auch im Korrekturlauf.
2. **Ein Exit 1 aus dieser Prüfung wird nie durch einen Render-Versuch beantwortet.**
   Er bedeutet: der LOCKED STRING muss korrigiert werden, und das entscheidet Jeannine.
   Im Bericht die Datei, das Textelement und das genaue Token nennen.
3. **Versuchsdeckel pro Bild, über Läufe hinweg.** Jeder Eintrag in
   `flagged_for_regeneration.json` führt `versuche_gesamt` mit und zählt bei jedem Lauf
   hoch. Ab **9** (drei Läufe × drei Versuche) rendert `KORREKTUR` dieses Bild **nicht
   mehr**, sondern meldet es einmal als „Deckel erreicht, braucht eine Entscheidung".
   Der Eintrag bleibt stehen, er wird nicht gelöscht. Ohne diesen Deckel kosten zwei
   hängende Ads sechs Renders pro Tag, unbegrenzt.

## 3f. Kleinstschrift am Produkt — unleserlich ist richtig, erfunden ist falsch

Zweiter Fehlertyp, den Neurendern nicht behebt. Belegt am 2026-12-08 an Movelle FI
(Funnel-Zeile 166), nach insgesamt neun Versuchen:

| Ad | Was passiert | Versuche |
|---|---|---|
| AD 1 | Die Tube liegt in der Hand, der Daumen deckt das Etikett halb zu. Die finnischen Zeilen sind länger als die der Quelle. `liikkuvuutta` endet jedes Mal als `liikkuvu` / `liikkuv`, zuletzt bricht auch `allergioita` ab. | **5** |
| AD 2 | Die Tube steht klein und weit hinten vor der Apotheke. Bei der Größe erzeugt das Modell überhaupt kein lesbares Etikett, sondern erfindet es: `LEGNSAIN WED HYALUNOME1/NA`, `inkkovoulta`, `viikosan`. | **4** |

Der LOCKED STRING ist in beiden Fällen einwandfrei (`check_locked_string.py FI` Exit 0).
Der Fehler hängt nicht am Text, sondern an der **Bildkomposition**: unterhalb einer
gewissen Größe kann das Bildmodell keine Buchstaben mehr setzen und rät. Jeder weitere
Versuch rät neu.

**Entscheidend: die Quell-Anzeige zeigt an derselben Stelle auch nichts Lesbares.** Wer
dort lesbare Zeilen verlangt, verlangt mehr als die Quelle hergibt. Deshalb wird nichts
weggelassen (§1 Punkt 3a bleibt unberührt) — es wird so geliefert, wie die Quelle es
zeigt. Verbindlich:

1. **Erst zwei Versuche mit voll lesbarem Etikett.** Erst wenn beide am selben
   Textelement scheitern, greift diese Regel. Kein Abkürzen.
2. **Dann wird die Kleinstschrift als unleserliche Textur gerendert** — Struktur ohne
   Buchstabenformen, genau wie in der Quelle. Behälter, Verschluss, Farbe, Etikettaufbau
   und Siegel kommen weiter **exakt** aus dem Produktfoto (§2d bleibt vollständig
   gültig). Das Visual ändert sich nicht: dieselbe Tube, dieselbe Fläche, nur ohne
   erfundene Wörter darauf.
3. **Vorher aufschreiben, nie hinterher behaupten.** In die `locked_strings.md` kommt pro
   betroffenem Element eine eigene Zeile:

       KLEINSTSCHRIFT <Element>: unleserlich (Quelle <Datei> zeigt dort ebenfalls nichts Lesbares)

   Ohne diese Zeile bleibt ein unleserliches Etikett ein Befund. Dieselbe Disziplin wie
   beim Textlos-Nachweis in §1.5 — „zu klein für Buchstaben" und „Etikett vergessen"
   sehen im Bild sonst gleich aus.
4. **Der `bild-pruefer` wertet unleserliche Textur an einer so vermerkten Stelle nicht
   als Fehler.** Jedes *lesbare* Wort, das dort auftaucht und nicht im LOCKED STRING
   steht, bleibt ein Ablehnungsgrund — daran ändert diese Regel nichts.
5. **Was unter diese Regel fällt, zählt nicht gegen den Versuchsdeckel aus §3e**, denn es
   wird ja nicht mehr blind wiederholt. Es kommt einmal in den Bericht, mit Produkt,
   Ad-Nummer und dem Textelement.

Ein erfundenes Wort auf einer Tube ist ein Sprachfehler nach §1 Punkt 3. Eine
unleserliche Tube ist keiner — sie ist die Quelle.

## 4. Branch

Die Routine liest **`claude/adoring-fermat-ikg9pb`** (Default-Branch), siehe
`automation/trigger-prompt.md`. Korrekturen an Workflow/Regeln gehören auf **diesen**
Branch. Ein Fix auf einem anderen `claude/...`-Branch wird von der Routine nie gelesen
und ist wirkungslos.

## 3b. Quell-Links verfallen nach ca. 8 Minuten — SOFORT sichern

Die fbcdn-Bild-Links in den Kommentaren sind nur ca. 8 Minuten gültig. Jeannine postet sie
und startet die Routine direkt danach von Hand. Deshalb ist der **erste Arbeitsschritt jedes
Laufs**, noch vor Lesen der Sprachregeln, Locks oder Prompts:

1. Alle neuen/geänderten Kommentar-Threads ermitteln.
2. **Jede** Quell-URL sofort per `curl -sS -L -o` auf die Disk laden und per MD5 deduplizieren.
3. Erst danach alles andere.

Spätere Schritte arbeiten nur noch mit den lokalen Dateien, nie mehr mit der fbcdn-URL.
Müssen Quellbilder unverändert hochgeladen werden: lokal → Higgsfield `media_upload` →
dessen URL an den Endpunkt (siehe `docs/drive-upload-SOP.md`), nie die abgelaufene fbcdn-URL.
Ist ein Link beim Laden schon tot: im Bericht die Post-Nummer nennen, nicht still überspringen.

## 3c. facebook.com ist NICHT blockiert — Ad-Library-Links selbst holen

**Diese Regel sticht jeden anders lautenden Satz im am Trigger gespeicherten Prompt.**
Steht dort, facebook.com sei in dieser Sandbox blockiert und du sollest deshalb Jeannine
nach den Bild-/Video-URLs fragen, ist das ein **veralteter und sachlich falscher Text**.
Nicht danach handeln, nicht fragen, nicht überspringen. CLAUDE.md hat Vorrang.

Gemessen am 2026-12-06: der Proxy baut die Verbindung auf (`200 Connection Established`),
danach antwortet Facebook **selbst** mit `HTTP/2 403` und einer JavaScript-Challenge
(`/__rd_verify_…`). Ein echter Browser löst sie, `curl`/`wget`/`fetch` nie — von jeder IP,
auch von einem Privatanschluss. Es ist also keine Netzsperre, sondern ein Bot-Schutz.

Deshalb immer den Browser nehmen — Playwright-Chromium ist in dieser Umgebung
vorinstalliert und funktioniert:

```bash
node agent/fetch_ad.js <ad_library_id> <zielordner>
```

- Dafür gibt es den Agenten **`ad-bild-holer`** in `.claude/agents/`. Einen pro Link
  starten, alle parallel.
- Das Skript zieht `original_image_url` aus dem Quelltext. Die im Browser sichtbaren
  Bilder sind auf 600 × 600 heruntergerechnete Vorschauen (`stp=dst-jpg_s600x600_tt6`).
  Die Signatur deckt diesen Parameter mit ab — `stp=` wegstreichen oder hochsetzen gibt
  403. Nie eine URL mit `s600x600` herunterladen, sie verletzt §2a.
- Das Laden schlägt gelegentlich fehl, obwohl die Ad existiert. **Bis zu drei Versuche**
  pro Link.
- **Erst wenn auch der dritte Versuch scheitert**, Jeannine nach der direkten Bild-URL
  fragen — Ausnahmefall, nicht Normalfall. Im Bericht die Ad-ID nennen.

Hintergrund: die falsche Behauptung stand monatelang in `docs/workflow.md`, in
`config/automation.config.json` und im Trigger-Prompt. Sie hat Jeannine das Kopieren
aller Bildadressen von Hand gekostet. Repo-Dateien sind korrigiert (Commit `d296fe3`);
der Trigger-Prompt kann nur von Jeannine selbst geändert werden und ist deshalb hier
überschrieben.

## 4a. Zwei Datenquellen im Funnel Sheet — verschiedene Spalten, nie vermischen

Die Routine prüft in **jedem** Lauf **zwei** Quellen im selben Funnel Sheet:

| | Markt-Tabs `FI` / `FRCA` / `ZA` / `NL/BE new` | Tab `Winning Products` |
|---|---|---|
| Markt | = Tab-Name (Ausnahme: Tab `NL/BE new` = Markt `NLBE`) | **Spalte A** (pro Zeile) |
| Ad-Links als Kommentar auf | Spalte **M** — **aber `ZA`: Spalte N** | Spalte **D** |
| Produktname | Spalte **G** | Spalte **C** |
| Preis | Spalte **J** | gibt es nicht — im Markt-Tab nachschlagen |

### Der ZA-Tab hat andere Spalten als die übrigen Markt-Tabs

`ZA` hat eine Spalte **mehr**: `K = SKU/€ Price`. Ab `L` ist dort deshalb **alles um eins
nach rechts verschoben**. `D`, `G` und `J` stimmen mit den anderen Tabs überein, alles ab
`L` nicht:

| | `FI` / `FRCA` / `NL/BE new` | **`ZA`** |
|---|---|---|
| Competitor-Ad-Link (Quelle) | **M** | **N** |
| Ordner-Link der Routine | **O** | **P** |
| Lauf-Datum | L | M |
| Bearbeiter | N | O |
| Status | P | Q |

**Die Spalte nie fest als `M` annehmen.** Verbindlich ist
`config/automation.config.json` → `sheet.tabs.<tab>.ad_links_column` bzw.
`…writeback_columns`; `sheet.columns.ad_library_links_comment_column` ist nur noch
Fallback. Hilfsfunktion: `agent/gsheets.py` → `ad_links_column(tab)`.

Belegt am 2026-12-06 durch Auslesen von `A1:Q2` und der HYPERLINK-Formeln aller vier
Markt-Tabs. Folge des alten Fehlers: die Routine hat in `ZA` nie einen Ad-Link gefunden —
**26 ZA-Zeilen** tragen etwas in `N`, davon **21 einen Drive-/Ad-Hyperlink**, und alle
waren für die Routine unsichtbar, weil sie in `M` suchte. Korrigiert.

**Nicht verwechselt werden darf das mit dem Rückschreiben.** Die Datei
`apps-script/Code.gs` im Repo schrieb bis zum 2026-12-06 für jeden Tab `L`/`N`/`O`/`P`
und war damit für `ZA` falsch. Die in Jeannines Konto **bereitgestellte** Version hatte
diesen Fehler offenbar nicht: in `ZA` stehen `claude` in `O` und `in progress` in `Q`,
beides Signatur-Strings von `fillFunnelSheet()` und beide in den ZA-richtigen Spalten
(Zeilen 17–38). Veraltet war also die Repo-Datei, nicht die Bereitstellung. Sie ist
jetzt angeglichen, **aber nicht ungeprüft in den Script-Editor kopieren** — der dort
stehende Code kann Änderungen enthalten, die es im Repo nicht gibt.

**Zweiter regulärer Weg in der Ad-Link-Spalte: ein Drive-Ordner-Link als Zellwert.** Steht in M
kein Kommentar-Thread, aber ein Link auf einen Drive-Ordner, sind die Bilder in diesem
Ordner die Quell-Ads. Dort legt die Routine `COMPETITOR ADS - J9 Success Sheet` die aus
der Werbebibliothek geholten Originale ab. Kein Sonderfall, nicht überspringen.
Stehen beide da, hat der Kommentar-Thread Vorrang. Ablauf: `docs/workflow.md`
Schritt 2 Punkt 1d und der Kasten vor Schritt 4.

**Das Sheet wird von der Routine nur gelesen.** Den Eintrag Datum/Bearbeiter/Ordner-Link/
Status (`L`/`N`/`O`/`P`, in `ZA` `M`/`O`/`P`/`Q` — siehe Tabelle oben)
macht die Apps-Script-Web-App selbst: nach **jedem** Bild-Upload ruft
`doPost` die Funktion `fillFunnelSheet()` auf (Code: `apps-script/Code.gs`), zusätzlich
stündlicher Zeit-Trigger. Die Upload-Antwort enthält dafür das Feld `"sheet"`.
**Pflicht am Ende jedes Laufs mit Uploads:** einmal `{"action":"fill"}` an den Endpunkt
schicken und die Antwort (`sheet: ok: …` bzw. `ERROR: …`) wörtlich in den Abschlussbericht
übernehmen. Steht dort `ERROR` oder fehlt das Feld `sheet`, ist der Sheet-Eintrag
**nicht** passiert — das muss im Bericht stehen, nie „erledigt“ behaupten.
Siehe `docs/sheet-writeback-SOP.md`.

**Die Buchstaben der einen Quelle gelten nie für die andere.** Ablauf für die Markt-Tabs:
`docs/workflow.md` Schritt 2–8. Ablauf für `Winning Products`: `docs/workflow.md`
**Anhang A**. Konfiguration: `config/automation.config.json` → `sheet.columns` (nur
FI/FRCA) bzw. `sheet.winning_products_tab`.

State-Schlüssel für `Winning Products` immer mit Präfix **`WP-`** — die Zeilennummern
beider Quellen überschneiden sich.

**Welche Markt-Tabs gelesen werden, steht allein in `config/automation.config.json` →
`sheet.tabs`** (aktuell `FI`, `FRCA`, `ZA`, `NL/BE new`). Nennt der am Trigger gespeicherte
Prompt nur `FI` und `FRCA`, ist das ein veralteter Text: trotzdem alle Tabs aus
`sheet.tabs` prüfen. CLAUDE.md hat Vorrang.

**Wenn der Trigger-Prompt nur die Markt-Tabs nennt, gilt trotzdem diese Datei:** beide
Quellen prüfen. Ältere, am Trigger gespeicherte Prompt-Texte erwähnen `Winning Products`
noch nicht — das ist kein Grund, den Tab zu überspringen. CLAUDE.md hat Vorrang.

## 4c. Opt-in Comp-Ads-Ordner auch für `Winning Products` Spalte D

Vorgabe von Jeannine am 2026-12-09, ihr Wortlaut: *„ich will bitte dass der agent der die
links und so öffnet und die compbilder speichert dass auch hierfür macht dass in D kann
dann der folder rein der comp ads falls weitere gefunden werden, das werde ich aber aktiv
sagen wie jetzt von hämorfrei sollen die ads darein"*.

Der „zweite reguläre Weg" aus §4a (ein Drive-Ordner-Link als Zellwert statt eines
Kommentar-Threads) gilt damit **zusätzlich** für den Tab `Winning Products`, Spalte **D**
(`sheet.winning_products_tab.columns.ad_links_comment_column`) — mit einem entscheidenden
Unterschied zu FI/ZA:

- **Kein automatischer Lauf.** `sheet.import_tabs` bleibt `["FI", "ZA"]` und wird **nicht**
  um `Winning Products` erweitert — §0a/§4a gelten dort unverändert weiter, dieselbe
  Abgrenzung wie bei SE/UK/NLBE/Relaunch Jan/Black Friday/Iterations.
- **Nur auf ausdrücklichen Zuruf, pro Zeile.** Jeannine nennt im Chat den
  Konkurrenznamen (Spalte A im J9 Success Sheet, z. B. `hämorfrei`) und die Zeile/das
  Produkt im Funnel Sheet, für die die Bilder gelten sollen. Ohne diesen Zuruf bleibt
  Spalte D leer — kein Ordner wird auf Verdacht angelegt.
- **Ablauf je Zuruf:**
  1. AfterLib-Links der genannten Konkurrenzzeile aus J9 Success Sheet Spalte C lesen
     (`agent/gsheets.py` kennt die Zeile über Spalte A).
  2. Ordner `<Konkurrent> - <unser Produktname>` unter `drive.originale_folder_id`
     anlegen oder wiederverwenden (`originale_ordner_schema`, unverändert aus §4a/Schritt 2 —
     **nicht** das ältere, produktname-only Schema, das einige Alt-Zeilen in Spalte D
     zeigen, z. B. `Healara`/`Hylon`).
  3. Bilder laden: `ad-bild-holer` pro Facebook-Ad-Library-Link, oder — wo die Session
     direkten AfterLib-MCP-Zugriff hat (`get_ad` + `create_ad_media_download`) — darüber,
     da `create_ad_media_download` dieselben Originalbilder liefert, ohne den
     Playwright-Umweg über facebook.com. Dateien `<N>_<Konkurrent>_comp.jpg`, dazu
     `QUELL-COPY_<Konkurrent>.json` nach demselben Schema wie die bestehenden Originale-
     Ordner (Primary Text, Headline, Description, CTA, Ziel-URL pro Ad).
  4. Link in `Winning Products` Spalte D der genannten Zeile eintragen
     (`=HYPERLINK("https://drive.google.com/drive/folders/<ID>";"<Konkurrent>")`).
  5. J9 Success Sheet Spalte D („In sheet") dieser Konkurrenzzeile auf `Yes` setzen —
     genau das Signal, das die FI/ZA-Routine auch für ihre eigenen Importe nutzt, damit
     niemand denselben Konkurrenten doppelt importiert.
- **Kein Rückschreiben sonst.** Datum/Bearbeiter/Status-Spalten in `Winning Products`
  bleiben unberührt (`kein_rueckschreiben` gilt weiter) — nur Spalte D bekommt den Link.

**Beleg, am 2026-12-09 so ausgeführt:** Konkurrent `hämorfrei` (J9 Success Sheet Zeile 234,
7 AfterLib-Ads, Landingpage `rabatt.vita-trends.com/hämorfrei`) für `Winning Products`
Zeile 112 (`Peravelle`, Code 153). Ordner `hämorfrei - Peravelle` unter `Originale`,
Drive-ID `19Rbcr_-kf0i9wZIPDZol_rH0uTjm1UqT`, 7 Bilder + `QUELL-COPY_hämorfrei.json`. Link
in `Winning Products!D112`, J9 Success Sheet `D234` = `Yes`.

## 4d. AfterLib läuft über die REST-API, nicht über den Konnektor (blockierend)

Auftrag von Jeannine am 2026-12-10: *„Update the existing Image Creation Routine to
permanently use the AfterLib API through the AFTERLIB_API_KEY secret in the cloud
environment. Ensure that every scheduled execution can automatically access AfterLib
without requiring manual authentication."*

**Warum.** Der MCP-Konnektor ist an die **Session** gebunden. Am 2026-12-10 stand er auf
`connected: true` bei `enabledInChat: false` — kein einziges `mcp__AfterLib__*` war
geladen. Ein unbeaufsichtigter Lauf kann daran nichts ändern: er schaltet keinen
Konnektor ein und fragt niemanden (§0). Folge an diesem Tag: J9 **231, 232, 233**
(Virelia, Rovelle, ProteVelle) mit zusammen **48 AfterLib-Links** und **null** auflösbaren
Ad-IDs. Ein API-Schlüssel ist nicht an die Session gebunden.

| | |
|---|---|
| Umgebungsvariable | `AFTERLIB_API_KEY` |
| Ablage | Cloud-Umgebung **J9 Images** → Secrets. **Nie im Repo.** |
| Client | `agent/afterlib_api.py` |
| SOP | `docs/afterlib-api-SOP.md` |
| Config | `config/automation.config.json` → `afterlib` |

Verbindlich, in jedem Trigger:

1. **Die Originalbilder kommen aus `POST /v1/ads/<uuid>/media-download`.** Das ist die
   Datei, die der Werbetreibende hochgeladen hat. `primaryMedia.url` und
   `media[].previewUrl` sind Vorschauen unter 600 px und verletzen §2a — nie laden.
   Die `downloadUrl` ist ein **Einmal-Link mit 2 Minuten Gültigkeit**: sofort laden, nie
   speichern, nie weitergeben (gleiche Disziplin wie §3b).
2. **Unter-Agenten dürfen das.** `python3 agent/afterlib_api.py` ist `Bash`, kein
   Konnektor; §0 Punkt 2 greift nicht. `ad-bild-holer` nimmt bei einem AfterLib-Link die
   API und bei einem Facebook-Link weiter `agent/fetch_ad.js`.
3. **Fehlt der Schlüssel, wird NICHT gesucht.** Kein `agent/search_ads.js`, keine Suche in
   der öffentlichen Werbebibliothek, kein „ähnliches" Bild — sondern ein Befund im
   Bericht mit den offenen UUIDs. Dasselbe bei HTTP `402 PAYMENT_REQUIRED`
   (AfterLib-Credits leer).

   **Das ist der teure Teil dieser Regel.** Am 2026-12-10 ist die Routine ersatzweise in
   die Werbebibliothek ausgewichen und hat für `frimod`/Rovelle **9 von 20** Ads gefunden
   — und vier Bilder eines **fremden Produkts** (Purixin, Gicht) mit in den
   Originale-Ordner gelegt. Jeannine dazu: *„wir wollen keine anderen komischen Bilder
   haben sondern sollen die original bilder sein"*. Eine fehlende Ad ist ein Befund; ein
   fremdes Bild im Ordner zieht sich durch LOCKED STRING, Render und Ad-Copy und kostet
   einen ganzen Lauf.

   `agent/search_ads.js` bleibt ausschließlich für Zeilen, die **gar keinen**
   AfterLib-Link haben.
4. **Rate Limit einhalten:** 120 pro Schlüssel und 600 pro Konto je 60 s. Der Client
   drosselt auf 90 und wartet bei 429 die Sekunden aus `Retry-After` ab. Nicht aufdrehen.
5. **`config/afterlib_map.json` ist nur noch ein Cache.** `agent/afterlib.py` →
   `ad_ids()` holt fehlende UUIDs selbst über die API nach. Eine nicht gepushte Map kostet
   ab jetzt Credits, nicht die ganze Zeile.

**Am Netzwerk ist nichts zu tun.** Gemessen am 2026-12-10 aus der Sandbox:
`api.afterlib.com/v1/health` → `{"success":true,"version":"3.0"}`, `app.afterlib.com` und
`afterlib.com` → HTTP 200. Die 403 auf unauthentifizierten Ad-Pfaden ist Cloudflare
(`cf-mitigated: challenge`), keine Netzsperre, und entfällt mit dem `Bearer`-Header.

## 4b. Bild-Upload — ein `curl`-Call, keine Zugangsdaten

Bilder kommen per **einem `curl`-Call pro Bild** in Drive, gegen den Apps-Script-Endpunkt in
Jeannines Google-Konto:

```bash
curl -sS -L "<endpoint aus config/automation.config.json -> upload_method.endpoint>" \
  -H "Content-Type: application/json" \
  -d '{"folderId":"<Ordner-ID>","name":"<Dateiname>","url":"<Bild-URL>"}'
```

- **Kein Service-Account, kein Token, kein OAuth, kein Platzhalter, kein `files.update`.**
  Der alte Zwei-Schritt-Weg ist ersatzlos gestrichen und darf nicht wieder eingebaut werden.
- **Niemals `-X POST`** — `-d` setzt POST schon; `-X POST` bricht am 302-Redirect. `-L` ist
  Pflicht.
- Der Endpunkt antwortet **auch im Fehlerfall mit HTTP 200** (HTML mit `Exception: …`).
  Deshalb Antwort auf `Exception` prüfen **und** die Datei im Zielordner verifizieren.
- Ordner, Namensschema und Ablauf bleiben unverändert: `docs/drive-upload-method.md`.

## 5. Einzige Quelle der Wahrheit

- Ablauf: `docs/workflow.md`
- Sprache: `docs/language-rules.md`
- Bild-Upload: `docs/drive-upload-method.md` (Kurz-SOP: `docs/drive-upload-SOP.md`)
- AfterLib: `docs/afterlib-api-SOP.md` (Client: `agent/afterlib_api.py`)
- Konfiguration: `config/automation.config.json`
- Trigger-Prompt: `automation/trigger-prompt.md`

Keine zweiten Kopien dieser Dateien anlegen.
