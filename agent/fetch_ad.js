// fetch_ad.js <ad_library_id> <outdir>
// Loads the FB Ad Library page for one ad, solves the JS challenge,
// extracts original_image_url (full resolution) and downloads each image.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const unesc = s => s.replace(/\\\//g, '/').replace(/\\u0026/g, '&').replace(/\\"/g, '"');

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

  const out = { id, ok: false, images: [], videos: 0, link_url: null, error: null };

  try {
    // active_status=all ist PFLICHT. Ohne den Parameter filtert die Werbebibliothek auf
    // "nur aktive Anzeigen" (die Seite zeigt dann "Geen van de advertenties voldoen aan je
    // zoekcriteria"), und fuer eine ausgelaufene Ad kommen die Bilddaten nicht mit --
    // obwohl die Detail-Karte mit ID, Datum und "Niet-actief" sichtbar ist. Die meisten
    // Ads, die Jeannine verarbeitet, sind beim Abholen schon ausgelaufen.
    await page.goto('https://www.facebook.com/ads/library/?active_status=all&id=' + id,
      { waitUntil: 'domcontentloaded', timeout: 60000 });

    // Die Ad-Daten stehen NICHT im ersten HTML -- die Seite holt sie nach und schreibt
    // sie erst dann hinein. Wie lange das dauert, schwankt stark. Ein festes Warten
    // (frueher: 8s + networkidle + 2s) hat deshalb denselben Link mal gefunden und mal
    // nicht, und das sah wie "Ad entfernt" aus. Darum wird jetzt gewartet, BIS die Daten
    // da sind, und erst nach Ablauf der Frist aufgegeben.
    const DEADLINE_MS = 120000;
    const t0 = Date.now();
    let html = '';
    while (Date.now() - t0 < DEADLINE_MS) {
      await page.waitForTimeout(2000);
      // page.content() wirft "the page is navigating and changing the content", solange
      // die Seite noch umbaut. Das ist kein Fehlschlag, sondern heisst: noch nicht fertig.
      // Frueher riss diese Ausnahme den ganzen Lauf ab und sah wie "Ad entfernt" aus.
      let snap = '';
      try { snap = await page.content(); } catch (e) { continue; }
      if (snap.length > html.length) html = snap;
      if (html.includes('original_image_url') || html.includes('video_hd_url')) break;
      // Scrollen stoesst das Nachladen an, falls die Karte noch nicht im Blick ist.
      try { await page.mouse.wheel(0, 1200); } catch (e) {}
    }
    out.waited_ms = Date.now() - t0;
    out.html_bytes = html.length;

    if (!html.includes('original_image_url') && !html.includes('video_hd_url')) {
      const weg = /no longer available|niet langer beschikbaar|This ad is no longer|kon deze advertentie niet/i.test(html);
      out.error = weg
        ? 'Ad ist laut Seite nicht mehr verfuegbar'
        : 'nach ' + Math.round(out.waited_ms / 1000) + 's keine Mediendaten in der Seite'
          + ' (Seite geladen: ' + html.length + ' Bytes) -- Ad entfernt, nicht sichtbar,'
          + ' oder die Seite hat diesmal nicht nachgeladen';
    }

    const lm = html.match(/"link_url":"(.*?)"/);
    if (lm) out.link_url = unesc(lm[1]);
    out.videos = (html.match(/"video_hd_url":"https/g) || []).length;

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
