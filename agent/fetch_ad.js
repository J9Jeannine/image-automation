// fetch_ad.js <ad_library_id> <outdir>
//
// Holt zu EINER Ad aus der Facebook-Werbebibliothek:
//   - das Original-Bild in voller Aufloesung (original_image_url)
//   - die Ad-Copy: Primary Text, Headline, Description, CTA, Ziel-URL
//
// Ausgabe: JSON auf stdout. Die Copy liegt zusaetzlich als <id>_copy.json im Zielordner.
//
// WARUM DIE HTTP-ANTWORT UND NICHT page.content() -- das war der eigentliche Fehler.
// Gemessen am 2026-12-07: die Seite liefert die Ad-Daten als JSON in <script>-Bloecken
// ihrer eigenen Antwort. React baut den DOM danach neu auf und WIRFT DIESE BLOECKE WEG.
// page.content() liest den DOM, also die Seite NACH dem Umbau -- da ist das JSON weg.
// Belegt an ID 3413000482422825: page.content() lieferte 1 211 469 Bytes ganz ohne
// "original_image_url", die Antwort derselben Seite 445 122 Bytes MIT allen Feldern.
// Genau daher kam die Flakyness ("gestern ging derselbe Link, heute nicht") und die
// falsche Meldung "Ad entfernt". Wer hier auf page.content() zurueckbaut, baut den
// Fehler wieder ein.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const unesc = s => s.replace(/\\\//g, '/').replace(/\\u0026/g, '&').replace(/\\"/g, '"');

// JSON-String-Literal aus dem Quelltext in echten Text verwandeln (\n, \uXXXX, Emojis).
function jstr(roh) {
  try { return JSON.parse('"' + roh + '"'); } catch (e) { return unesc(roh); }
}

function feld(html, name) {
  const m = html.match(new RegExp('"' + name + '":"((?:[^"\\\\]|\\\\.)*)"'));
  return m ? jstr(m[1]) : null;
}

(async () => {
  const id = process.argv[2];
  const outdir = process.argv[3];
  fs.mkdirSync(outdir, { recursive: true });

  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    viewport: { width: 1400, height: 2200 },
    locale: 'nl-NL',
  });
  const page = await ctx.newPage();

  const out = { id, ok: false, images: [], videos: 0, link_url: null, copy: null, error: null };

  try {
    // Jede Dokument-Antwort mitschneiden, BEVOR navigiert wird. Die mit den Ad-Daten
    // gewinnt; sonst die groesste (bei Weiterleitungen kommen mehrere).
    // NICHT die groesste Antwort nehmen, sondern die RICHTIGE. Dieselbe URL liefert
    // manchmal die Trefferliste des ganzen Werbekontos statt der einen Ad, und die ist
    // GROESSER: gemessen am 2026-12-07 an ID 2190983491771299 kam einmal eine Antwort
    // mit 630 571 Bytes und 31 Bildern und einmal die richtige mit 443 950 Bytes und
    // genau einem. Wer nach Laenge auswaehlt, nimmt verlaesslich die falsche.
    // Kennzeichen der richtigen Seite: sie enthaelt "ad_archive_id":"<unsere ID>".
    const MARKE = '"ad_archive_id":"' + id + '"';
    let antwort = '';
    const istTreffer = t => t.includes(MARKE);
    page.on('response', async (res) => {
      try {
        if (res.request().resourceType() !== 'document') return;
        const t = await res.text();
        const hatMedien = t.includes('original_image_url') || t.includes('video_hd_url');
        if (istTreffer(t) && hatMedien) {
          if (!(istTreffer(antwort) && antwort.includes('original_image_url'))) antwort = t;
        } else if (hatMedien && !istTreffer(antwort)) {
          if (!antwort.includes('original_image_url') || t.length > antwort.length) antwort = t;
        } else if (!antwort && t.length > 0) {
          antwort = t;
        }
      } catch (e) { /* Antwort nicht mehr lesbar -- die naechste zaehlt */ }
    });

    // active_status=all ist PFLICHT. Ohne den Parameter filtert die Werbebibliothek auf
    // "nur aktive Anzeigen" (die Seite zeigt dann "Geen van de advertenties voldoen aan je
    // zoekcriteria"), und fuer eine ausgelaufene Ad kommen die Ad-Daten nicht mit. Die
    // meisten Ads, die Jeannine verarbeitet, sind beim Abholen schon ausgelaufen.
    await page.goto('https://www.facebook.com/ads/library/?active_status=all&id=' + id,
      { waitUntil: 'domcontentloaded', timeout: 60000 });

    // DEN BOT-SCHUTZ AUSSITZEN. Facebook antwortet oft zuerst mit HTTP 403 und einer
    // 481 Byte grossen Challenge-Seite (`__rd_verify_…`), die sich selbst neu laedt.
    // Diese Seite enthaelt keine Ad-Daten. Sie kann MEHRFACH hintereinander kommen:
    // gemessen am 2026-12-07 an ID 1690716285825361 kamen NEUN Challenges, erst die
    // zehnte Antwort war die echte Seite mit 459 364 Bytes und allen Feldern. Genau
    // deshalb galten vier IDs als "liefert reproduzierbar nichts" -- sie waren nie weg,
    // es wurde nur zu frueh aufgegeben. Also: selbst neu laden, bis die Daten da sind.
    const MAX_RELOADS = 14;
    const t0 = Date.now();
    const da = () => antwort.includes('original_image_url') || antwort.includes('video_hd_url');
    let reloads = 0;
    for (let i = 0; i < MAX_RELOADS && !da(); i++) {
      await page.waitForTimeout(4000);
      if (da()) break;
      try {
        await page.reload({ waitUntil: 'domcontentloaded', timeout: 40000 });
        reloads++;
      } catch (e) { /* naechster Versuch */ }
    }
    out.reloads = reloads;

    // Letzter Rettungsanker: falls die Daten diesmal doch nur im DOM stehen.
    if (!antwort.includes('original_image_url') && !antwort.includes('video_hd_url')) {
      try {
        const dom = await page.content();
        if (dom.includes('original_image_url') || dom.includes('video_hd_url')) antwort = dom;
      } catch (e) { /* Seite baut noch um */ }
    }

    // AUF UNSERE AD ZUSCHNEIDEN. Steht in der Antwort doch eine Liste, nehmen wir nur
    // den Abschnitt ab unserer ad_archive_id bis zur naechsten -- dort stehen Bild und
    // Copy GENAU dieser Ad. So wird aus der Trefferliste kein Totalausfall mehr.
    let html = antwort;
    const alleIds = [...antwort.matchAll(/"ad_archive_id":"(\d+)"/g)];
    if (alleIds.length > 1) {
      const eigen = alleIds.findIndex(m => m[1] === id);
      if (eigen >= 0) {
        const von = alleIds[eigen].index;
        const bis = eigen + 1 < alleIds.length ? alleIds[eigen + 1].index : antwort.length;
        html = antwort.slice(von, bis);
        out.zugeschnitten = { ads_auf_der_seite: alleIds.length, bytes: html.length };
      }
    }
    out.waited_ms = Date.now() - t0;
    out.html_bytes = html.length;

    if (!html.includes('original_image_url') && !html.includes('video_hd_url')) {
      const weg = /no longer available|niet langer beschikbaar|This ad is no longer|kon deze advertentie niet/i.test(html);
      out.error = weg
        ? 'Ad ist laut Seite nicht mehr verfuegbar'
        : html.includes('__rd_verify_')
          ? 'Bot-Schutz hat nach ' + reloads + ' Reloads immer noch nicht durchgelassen'
            + ' (letzte Antwort: Challenge-Seite, ' + html.length + ' Bytes).'
            + ' Die Ad ist dadurch NICHT als entfernt belegt -- erneut versuchen.'
          : 'keine Mediendaten in der Antwort der Seite (' + html.length + ' Bytes) --'
            + ' Ad entfernt oder nicht sichtbar';
      await browser.close();
      console.log(JSON.stringify(out, null, 2));
      return;
    }

    out.link_url = feld(html, 'link_url');
    out.videos = (html.match(/"video_hd_url":"https/g) || []).length;

    // DIE AD-COPY. Genau die Felder, die Jeannine im Ad-Manager eintraegt:
    //   body.text        -> Primary Text
    //   title            -> Headline
    //   link_description -> Description
    // Fehlt ein Feld in der Quelle, bleibt es null -- nie erfinden, nie aus einem
    // anderen Feld ableiten.
    const bm = html.match(/"body":\{"text":"((?:[^"\\]|\\.)*)"/);
    out.copy = {
      ad_library_id: id,
      page_name: feld(html, 'page_name'),
      primary_text: bm ? jstr(bm[1]) : null,
      headline: feld(html, 'title'),
      description: feld(html, 'link_description'),
      caption: feld(html, 'caption'),
      cta_text: feld(html, 'cta_text'),
      link_url: out.link_url,
    };
    const copyFile = path.join(outdir, id + '_copy.json');
    fs.writeFileSync(copyFile, JSON.stringify(out.copy, null, 2));
    out.copy_file = copyFile;

    const urls = [...html.matchAll(/"original_image_url":"(https:[^"]+?)"/g)].map(m => unesc(m[1]));

    // SCHUTZ GEGEN DIE TREFFERLISTE. Mit active_status=all zeigt /ads/library/?id=<ID>
    // nicht immer nur diese eine Ad: manchmal rendert sie die Suchergebnisliste des
    // ganzen Werbekontos. Gemessen am 2026-12-07: ID 1104220775905990 lieferte so 29
    // Bilder. Die waeren alle als Quell-Ads dieses einen Produkts in Drive gelandet.
    // Eine einzelne Ad hat in der Praxis hoechstens eine Handvoll Bilder (Karussell).
    // Mehr heisst: falsche Seite, nichts herunterladen, laut melden.
    const MAX_BILDER = 10;
    const eindeutig = new Set(urls.map(u => u.split('?')[0]));
    if (eindeutig.size > MAX_BILDER) {
      out.error = 'Seite zeigte ' + eindeutig.size + ' Bilder statt einer einzelnen Ad'
        + ' -- das ist die Trefferliste des Werbekontos, nicht Ad ' + id + '.'
        + ' Nichts heruntergeladen (Grenze ' + MAX_BILDER + ').';
      out.bilder_auf_der_seite = eindeutig.size;
      await browser.close();
      console.log(JSON.stringify(out, null, 2));
      return;
    }

    const seen = new Set();
    let n = 0;
    for (const u of urls) {
      const key = u.split('?')[0];
      if (seen.has(key)) continue;
      seen.add(key);
      n++;
      const r = await ctx.request.get(u);
      const rec = { n, url: u, status: r.status(), file: null, bytes: 0 };
      if (r.ok()) {
        const buf = await r.body();
        const f = path.join(outdir, id + '_' + n + '.jpg');
        fs.writeFileSync(f, buf);
        rec.file = f; rec.bytes = buf.length;
      }
      out.images.push(rec);
    }
    out.ok = out.images.some(i => i.file);
  } catch (e) {
    out.error = String(e.message || e);
  }

  await browser.close();
  console.log(JSON.stringify(out, null, 2));
})();
