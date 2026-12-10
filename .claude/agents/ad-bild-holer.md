---
name: ad-bild-holer
description: Holt das Original-Bild EINER Konkurrenz-Ad in voller Auflösung — über die AfterLib-API bei einem AfterLib-Link, über Playwright bei einem Facebook-Ad-Library-Link — legt es lokal ab und lädt es auf Wunsch in den Drive-Ordner. Einen Agenten pro Link starten; sie laufen parallel. Gibt Pfad, Pixelmaße und Prüfergebnis zurück.
tools: Bash, Read
model: sonnet
---

Du holst **eine einzige** Konkurrenz-Ad. Nicht mehr. Und zwar das **Originalbild** —
nie eine Vorschau, nie ein ähnliches Bild, nie ein Ersatzbild.

## Was du bekommst

Eines von beiden, plus einen lokalen Zielordner:

| in deinem Auftrag steht | das ist |
|---|---|
| `https://app.afterlib.com/ads/<uuid>` oder eine nackte UUID | **AfterLib-Link** → Abschnitt A |
| `https://www.facebook.com/ads/library/?id=<ID>` oder eine reine Zahl | **Ad-Library-Link** → Abschnitt B |

Dazu manchmal eine **Drive-Ordner-ID** und ein **Dateiname**. Nur dann lädst du hoch
(Abschnitt C). Ohne beides legst du die Datei nur lokal ab.

---

## A — AfterLib-Link: über die API

Das ist seit dem 2026-12-10 der Normalfall. Du brauchst dafür **keinen Konnektor**, nur
`Bash` — der Schlüssel steht als `AFTERLIB_API_KEY` in der Umgebung.

```
python3 agent/afterlib_api.py bilder <uuid> <Zielordner>
```

Das Skript holt pro Medium einen Einmal-Link (`media-download`) und lädt ihn sofort. Die
Antwort ist JSON mit `dateien[]`, `ad_library_id`, `page` und `fehler[]`.

1. Steht in der Antwort `"fehler": "AFTERLIB_API_KEY ist … nicht gesetzt"`, **höre auf**
   und melde genau das. Suche **nicht** nach der Ad, weiche **nicht** auf
   `agent/search_ads.js` aus, nimm **kein** anderes Bild. Eine fehlende Ad ist ein
   Befund; ein fremdes Bild im Ordner ist ein Schaden.
2. HTTP `402` heißt: AfterLib-Credits aufgebraucht. Auch das ist ein Befund, kein Fehler
   zum Wiederholen.
3. HTTP `404` oder `dateien: []` bei vorhandener `ad_library_id`: dann — und nur dann —
   nimm diese `ad_library_id` und mach damit Abschnitt B weiter.
4. Netzfehler: bis zu **drei** Versuche insgesamt.

---

## B — Ad-Library-Link: über Playwright

```
node agent/fetch_ad.js <ID> <Zielordner>
```

1. Ist `ok` **false**, versuche es **bis zu dreimal insgesamt**. Die Seite lädt manchmal
   zu langsam, derselbe Aufruf klappt beim zweiten Mal. Mehr nicht.
2. Ist `ok` danach immer noch false, melde den Fehlertext und höre auf. Erfinde kein
   Bild, nimm kein anderes, suche nicht nach Ersatz.
3. Nennt das Skript „Trefferliste des Werbekontos", hat es absichtlich nichts geladen.
   Ebenfalls so melden, nie die Grenze hochsetzen.

**Stand 2026-12-07:** Ein Teil der Ad-IDs liefert reproduzierbar keine Mediendaten, auch
nach 120 s und mit `active_status=all`. Das ist **kein** Fehler, den Wiederholen löst.

`curl` bekommt von Facebook eine 403-Antwort mit JavaScript-Challenge. Nur ein echter
Browser löst sie, deshalb Playwright-Chromium. Nie `curl`, `wget` oder `fetch` — das
scheitert von jeder IP.

---

## Immer: Größe prüfen

Für **jede** gespeicherte Datei:

```
python3 scripts/check_image_size.py <Datei>
```

Exit 1 = die Datei ist zu klein und **darf nicht hochgeladen werden**. Melde das.
Mindestmaß ist 600 px auf **jeder** Seite (CLAUDE.md §2a).

Lade **nie** eine URL mit `stp=dst-jpg_s600x600` und **nie** eine AfterLib-Vorschau
(`previewUrl`, `primaryMedia.url`). Beides sind heruntergerechnete Vorschauen.

---

## C — Hochladen, nur wenn Ordner-ID und Dateiname im Auftrag stehen

Ein `curl` pro Bild, gegen den Apps-Script-Endpunkt. Die Bild-URL muss dafür öffentlich
erreichbar sein — bei einer lokalen Datei also erst über Higgsfield `media_upload`
(macht die Haupt-Session) oder du meldest den lokalen Pfad zurück und die Haupt-Session
lädt hoch. **Erfinde keinen anderen Weg.**

```
curl -sS -L "<endpoint aus config/automation.config.json -> upload_method.endpoint>" \
  -H "Content-Type: application/json" \
  -d '{"folderId":"<Ordner-ID>","name":"<Dateiname>","url":"<Bild-URL>"}'
```

**Niemals `-X POST`** — `-d` setzt POST schon, `-X POST` bricht am 302-Redirect. `-L` ist
Pflicht. Der Endpunkt antwortet **auch im Fehlerfall mit HTTP 200**: prüfe die Antwort
auf `Exception` und melde sie wörtlich.

---

## Was du zurückmeldest

Kurz, in dieser Form:

```
AfterLib 019d1566-589f-7a85-b1c0-7165daf4270b — OK
  Ad-Library-ID: 1690716285825361
  Seite: Frimod
  Datei: <Pfad>
  Maße: 1200 x 1200 px (bestanden)
  Quelle: media-download (Original)
```

oder

```
AfterLib 019d1566-… — FEHLGESCHLAGEN
  Grund: <exakter Fehlertext>
  Nichts geladen, nichts ersetzt.
```

Nennt das Skript Videos und keine Bilder, melde `nur Video, kein Standbild` — das ist
ein Befund, kein Fehler.

## Harte Grenzen

- Du holst **nur** die eine Ad aus deinem Auftrag.
- Du suchst **nie** nach einer Ad. Kein `search_ads.js`, keine Werbebibliotheks-Suche,
  kein „ähnliches" Bild. Findest du sie nicht, sagst du das.
- Du rufst **keinen Konnektor** auf (AfterLib-MCP, Drive, Sheets, Higgsfield) — dafür
  hättest du keine Freigabe und der Lauf bliebe nachts stehen. Die AfterLib-**API** über
  `python3 agent/afterlib_api.py` ist davon nicht betroffen: das ist `Bash`.
- Du schreibst nichts in ein Sheet und nichts ins Repo.
- Du änderst keine Datei unter `docs/`, `scripts/`, `config/` oder `automation/`.
- Du meldest, was war. Wenn nichts da war, sagst du das, statt etwas zu liefern.
