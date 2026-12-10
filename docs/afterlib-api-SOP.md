# AfterLib-API — Kurz-SOP

**Gilt ab 2026-12-10.** Ersetzt den MCP-Konnektor als Weg, AfterLib-Links aufzulösen
und Konkurrenz-Bilder zu holen. Vollständiger Code: `agent/afterlib_api.py`.

---

## 1. Warum nicht mehr der Konnektor

Der MCP-Konnektor `AfterLib` ist an die **Session** gebunden. Am 2026-12-10 stand er
auf `connected: true`, aber `enabledInChat: false` — kein einziges `mcp__AfterLib__*`
Werkzeug war in der Session geladen. Ein unbeaufsichtigter Lauf kann daran nichts
ändern: er kann keinen Konnektor einschalten und niemanden fragen (CLAUDE.md §0).

Folge an diesem Tag: J9-Zeilen **231, 232, 233** (Virelia, Rovelle, ProteVelle) hatten
zusammen **48 AfterLib-Links** und keine einzige auflösbare Ad-ID. Die Routine ist
ersatzweise in die öffentliche Werbebibliothek ausgewichen — und genau dort kommt der
Schaden her, den Jeannine gesehen hat:

> *„wir wollen keine anderen komischen Bilder haben sondern sollen die original bilder sein"*

Bei `frimod`/Rovelle lieferte die Suche **9 von 20** Ads, und zwischen den Treffern lagen
vier Bilder eines völlig anderen Produkts (Purixin, Gicht). Die Suche findet, was
öffentlich auffindbar ist — nicht, was Jeannine verlinkt hat.

**Ein API-Schlüssel ist nicht an die Session gebunden.** Er steht als Secret in der
Cloud-Umgebung und ist in *jedem* geplanten Lauf da.

## 2. Der Schlüssel

| | |
|---|---|
| Umgebungsvariable | `AFTERLIB_API_KEY` |
| Ablageort | Cloud-Umgebung **J9 Images** → Secrets |
| im Repo | **nie.** Kein Fallback-Wert, keine Datei, kein Beispielschlüssel. |

Fehlt die Variable, bricht `agent/afterlib_api.py` mit Klartext ab und die Routine
meldet das als Befund. **Sie weicht nicht auf die Werbebibliotheks-Suche aus** — dieser
stille Rückfall ist genau der Fehler, der oben Schaden angerichtet hat.

Setzen kann den Schlüssel nur Jeannine (Umgebungs-Einstellungen). Prüfen, ob er da ist:

```bash
test -n "${AFTERLIB_API_KEY:-}" && echo vorhanden || echo FEHLT
python3 agent/afterlib_api.py pruefen
```

`pruefen` ruft `GET /v1/account` und gibt API-Version und restliche Credits zurück.
Das gehört an den Anfang jedes Laufs, der AfterLib braucht.

## 3. Die vier Aufrufe

Basis `https://api.afterlib.com/v1`, Header `Authorization: Bearer <AFTERLIB_API_KEY>`.

| Aufruf | wofür |
|---|---|
| `GET /account` | Schlüssel prüfen, Credits |
| `GET /ads/<uuid>` | eine Ad: `adLibraryId`, `media[].assetId`, Text, `appUrl` |
| `GET /ads/lookup?link=<link>` | dieselbe Ad über Ad-Library-Link oder -ID |
| `POST /ads/<uuid>/media-download` mit `{"assetId": N}` | **`downloadUrl` → Originaldatei** |

Der letzte ist der wichtige. Er liefert die Datei, die der Werbetreibende hochgeladen
hat — nicht die Vorschau.

## 4. Harte Regeln

1. **Nur `media-download` ist die Bildquelle.** `primaryMedia.url` und `media[].previewUrl`
   sind Vorschauen: kleiner als 600 px, Verstoß gegen CLAUDE.md §2a. Nie herunterladen.
2. **`downloadUrl` ist ein Einmal-Link mit 2 Minuten Gültigkeit.** Sofort laden, nie
   speichern, nie an einen Unter-Agenten weitergeben, nie in eine State-Datei schreiben.
   Dieselbe Disziplin wie bei den fbcdn-Links (CLAUDE.md §3b, dort ~8 Minuten).
3. **Rate Limit: 120 Anfragen pro Schlüssel und 600 pro Konto in 60 Sekunden.** Der Client
   drosselt auf 90 und wartet bei HTTP 429 die Sekunden aus `Retry-After` ab. Nicht
   umgehen, nicht parallel aufdrehen.
4. **Kein Rückfall auf die Suche.** Lässt sich eine UUID nicht auflösen, kommt sie als
   Befund in den Bericht. `agent/search_ads.js` ist ab jetzt ausschließlich für Zeilen
   gedacht, die **gar keinen** AfterLib-Link haben.
5. **HTTP 402** heißt `PAYMENT_REQUIRED`: AfterLib-Credits aufgebraucht. Das ist ein
   Befund für Jeannine, kein Fehler zum Wiederholen.

## 5. Normaler Ablauf einer Zeile

```bash
# 1. Verbindung einmal pro Lauf prüfen
python3 agent/afterlib_api.py pruefen

# 2. Die UUIDs der J9-Zeile auflösen (schreibt sie in config/afterlib_map.json)
python3 agent/afterlib_api.py aufloesen <uuid> <uuid> ...

# 3. Originalbilder holen -- eine Ad pro Aufruf
python3 agent/afterlib_api.py bilder <uuid> <lokaler_zielordner>

# 4. Jede Datei auf Mindestmaß prüfen (CLAUDE.md 2a)
python3 scripts/check_image_size.py <zielordner>/*.jpg

# 5. Hochladen wie immer -- ein curl pro Bild gegen den Apps-Script-Endpunkt
#    (docs/drive-upload-SOP.md). NIE -X POST, -L ist Pflicht.
```

Schritt 2 ist der, der `import_originale.py` wieder arbeitsfähig macht: `afterlib.ad_ids()`
findet die IDs danach in der Map und die Zeile fällt nicht mehr aus der Arbeitsliste.

## 6. Verhältnis zu `fetch_ad.js`

`agent/fetch_ad.js` (Playwright) bleibt — aber als **zweiter** Weg:

| Lage | Weg |
|---|---|
| AfterLib-Link in der Zelle, Schlüssel da | **API**, `media-download` |
| AfterLib-Link, Schlüssel fehlt oder HTTP 402 | **nichts laden**, Befund in den Bericht |
| Facebook-Ad-Library-Link in der Zelle | `fetch_ad.js` wie bisher |
| API kennt die Ad (404) oder sie hat keine Medien | `adLibraryId` → `fetch_ad.js` als Fallback |

Die API ist der Normalfall, weil sie die Originaldatei direkt gibt und den Bot-Schutz
von facebook.com gar nicht berührt.

## 7. Netzwerk

**Nichts freizuschalten.** Gemessen am 2026-12-10 aus dieser Sandbox:

| Host | Antwort |
|---|---|
| `api.afterlib.com/v1/health` | `{"success":true,"version":"3.0"}` |
| `app.afterlib.com` | HTTP 200 |
| `afterlib.com` | HTTP 200 |

Unauthentifizierte Ad-Pfade antworten mit HTTP 403 und `cf-mitigated: challenge` — das
ist Cloudflare, keine Netzsperre. Mit `Authorization: Bearer …` entfällt das. Die
Netzwerk-Policy der Umgebung erlaubt AfterLib also bereits; es fehlt **nur** der
Schlüssel.
