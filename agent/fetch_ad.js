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
    await page.goto('https://www.facebook.com/ads/library/?id=' + id,
      { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(8000);
    try { await page.waitForLoadState('networkidle', { timeout: 20000 }); } catch (e) {}
    await page.waitForTimeout(2000);

    const html = await page.content();

    if (!html.includes('original_image_url') && !html.includes('video_hd_url')) {
      out.error = 'keine Mediendaten in der Seite (Ad entfernt oder nicht sichtbar)';
    }

    const lm = html.match(/"link_url":"(.*?)"/);
    if (lm) out.link_url = unesc(lm[1]);
    out.videos = (html.match(/"video_hd_url":"https/g) || []).length;

    const urls = [...html.matchAll(/"original_image_url":"(https:[^"]+?)"/g)].map(m => unesc(m[1]));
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
