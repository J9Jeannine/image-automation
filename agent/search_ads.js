// search_ads.js --term "<Suchbegriff>" | --page-id <id>  [--country SE] [--max 30]
//
// Findet die Ad-Library-IDs eines Werbetreibenden in der OEFFENTLICHEN Meta-
// Werbebibliothek. Kein Login. Ausgabe: JSON auf stdout.
//
// WOFUER DAS GEBRAUCHT WIRD
// -------------------------
// DIES IST DIE NOTLOESUNG, NICHT DER WEG. Seit Dezember 2026 stehen in J9 Spalte C
// ausschliesslich AfterLib-Links (https://app.afterlib.com/ads/<uuid>). Aufgeloest
// werden die regulaer von der HAUPT-SESSION ueber mcp__AfterLib__get_ad; das Ergebnis
// gehoert in config/afterlib_map.json (agent/afterlib.py add). Genau so sind J9 226
// und 227 am 2026-12-08 durchgelaufen -- siehe die Notizen in der Map.
//
// Dieses Skript ist nur fuer den Fall, dass der Konnektor in der Session fehlt und
// es nicht warten kann. Die oeffentliche Seite "Shared ad" hilft dann nicht: sie
// antwortet mit HTTP 200, zeigt "This ad didn't load / Sign in" und fragt die
// Ad-Daten ohne Clerk-Sitzung gar nicht ab -- ein echter Browser aendert daran
// nichts, anders als bei facebook.com.
//
// Offen ist dagegen die Werbebibliothek selbst. Wer den Werbetreibenden kennt --
// und den kennt man aus der EINEN aufgeloesten Ad (page_name) --, findet dort
// dessen Ads samt Ad-Library-ID und kann sie mit fetch_ad.js regulaer holen.
//
// WICHTIG, DAMIT NICHTS GERATEN WIRD: dieses Skript ordnet KEINE gefundene Ad
// einer AfterLib-UUID zu. Es liefert nur, was der Werbetreibende gerade schaltet.
// Ob das dieselben Ads sind, die in J9 verlinkt sind, entscheidet ein Mensch
// bzw. der Abgleich ueber die eine bekannte ID. Siehe docs/workflow.md 2.0.
//
// WARUM DIE HTTP-ANTWORT UND NICHT page.content(): dieselbe Falle wie in
// fetch_ad.js -- die Seite liefert die Ad-Daten als JSON in <script>-Bloecken
// ihrer eigenen Antwort, React baut den DOM danach neu auf und wirft sie weg.
const { chromium } = require('playwright');

const unesc = s => s.replace(/\\\//g, '/').replace(/\\u0026/g, '&').replace(/\\"/g, '"');

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i > -1 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

(async () => {
  const term = arg('--term', null);
  const pageId = arg('--page-id', null);
  const country = arg('--country', 'ALL');
  const max = parseInt(arg('--max', '30'), 10);
  if (!term && !pageId) {
    console.log(JSON.stringify({ ok: false, error: 'weder --term noch --page-id angegeben' }));
    process.exit(1);
  }

  const params = new URLSearchParams({
    active_status: 'all', ad_type: 'all', country,
    is_targeted_country: 'false', media_type: 'all', search_type: 'keyword_unordered',
  });
  if (pageId) { params.set('view_all_page_id', pageId); params.set('search_type', 'page'); }
  else { params.set('q', term); }
  const url = 'https://www.facebook.com/ads/library/?' + params.toString();

  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      + '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    viewport: { width: 1400, height: 2400 },
    locale: 'en-US',
  });
  const page = await ctx.newPage();

  // Alle Antworten sammeln, die Ad-Daten enthalten -- Navigation UND die
  // GraphQL-Nachladungen beim Scrollen.
  let roh = '';
  page.on('response', async r => {
    try {
      const ct = r.headers()['content-type'] || '';
      if (!/html|json|javascript/i.test(ct)) return;
      const t = await r.text();
      if (/ad_archive_id|adArchiveID/.test(t)) roh += '\n' + t;
    } catch (e) { /* Antwort schon verworfen -- egal, es kommen weitere */ }
  });

  const out = { ok: false, url, country, term, page_id: pageId, ads: [], error: null };
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await page.waitForTimeout(7000);
    // Nachladen anstossen, bis genug zusammen ist oder die Seite nichts mehr gibt.
    for (let i = 0; i < 8; i++) {
      const vorher = roh.length;
      await page.mouse.wheel(0, 6000);
      await page.waitForTimeout(2500);
      const ids = new Set([...roh.matchAll(/"ad_archive_id":"(\d+)"/g)].map(m => m[1]));
      if (ids.size >= max) break;
      if (roh.length === vorher && i > 2) break;
    }
  } catch (e) {
    out.error = String(e).slice(0, 300);
  }

  const seen = new Map();
  for (const m of roh.matchAll(/"ad_archive_id":"(\d+)"/g)) {
    if (!seen.has(m[1])) seen.set(m[1], { ad_id: m[1] });
  }
  // Seitenname und Start-Datum sind nicht pro ID sicher zuzuordnen (ein Treffer
  // kann mehrere Karten umfassen), deshalb nur gesammelt melden.
  out.page_names = [...new Set([...roh.matchAll(/"page_name":"((?:[^"\\]|\\.)*)"/g)]
    .map(m => unesc(m[1])))].slice(0, 10);
  out.ads = [...seen.values()].slice(0, max);
  out.gefunden = out.ads.length;
  out.ok = out.ads.length > 0;
  if (!out.ok && !out.error) {
    out.error = 'keine ad_archive_id in der Antwort -- Suche ohne Treffer oder Bot-Schutz';
  }
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
  process.exit(out.ok ? 0 : 1);
})();
