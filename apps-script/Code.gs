// Apps-Script-Web-App in Jeannines Google-Konto ("Unbenanntes Projekt").
// Diese Datei ist die Quelle der Wahrheit fuer den Code im Script-Editor.
// 1) doPost: laedt ein Bild per URL in einen Drive-Ordner (Upload der Routine).
// 2) Nach JEDEM Upload: fillFunnelSheet() traegt Datum/Bearbeiter/Ordner/Status ein.
//    Die Spalten stehen PRO TAB in COLS -- ZA weicht ab (M/O/P/Q statt L/N/O/P).
// 3) Zusaetzlich stuendlicher Zeit-Trigger als Netz (einmalig installTrigger() ausfuehren).

const SHEET_ID = '1SkD7jrC-othtbwTYyz1VCK1HPIkEKHxc_hSAvRp2iL8';
const MARKETS = {
  FI:   '1Ey4aVRrpzrzolETnzKVxVCZQGZjm0P5K', // Translated-Ads/FI
  FRCA: '1ZeW7nKHrCMNOBH6jIKZrzNYjJWXPvQDW', // Translated-Ads/FRCA
  ZA:   '1XyBfLC5DwBBROzwwfiO25WmsyuJxRJ6f', // Translated-Ads/ZA
  'NL/BE new': '1GO1rGgSkUDMlsVhu06ACxkr4WJzrg-Mp' // Translated-Ads/NLBE
};

// Zielspalten PRO TAB -- nicht fuer alle gleich.
//
// Der ZA-Tab hat eine Spalte MEHR als die anderen (K = "SKU/ EUR Price"), deshalb ist
// dort ab L alles um eins nach rechts verschoben. Belegt am 2026-12-06 durch Auslesen von
// A1:Q2 und der HYPERLINK-Formeln aller vier Markt-Tabs: in FI/FRCA/'NL/BE new' tragen die
// Ordner-Links das Label unseres Produktnamens in O, in ZA in P.
//
// ACHTUNG, DRIFT: diese Datei schrieb bis zum 2026-12-06 fuer JEDEN Tab L/N/O/P, war fuer
// ZA also falsch. Die im Google-Konto BEREITGESTELLTE Version hatte diesen Fehler
// offenbar nicht: in ZA stehen "claude" in O und "in progress" in Q -- beides Signatur-
// Strings genau dieser Funktion, und beide in den ZA-richtigen Spalten (Zeilen 17-38).
// Also war die Repo-Datei veraltet, nicht die Bereitstellung. Wer diese Datei in den
// Script-Editor kopiert, muss vorher den dort stehenden Code vergleichen, sonst gehen
// Aenderungen verloren, die nur dort existieren.
//
// Spiegelbild von config/automation.config.json -> sheet.tabs.<tab>.writeback_columns.
const COLS = {
  FI:          { date: 'L', editor: 'N', folder: 'O', status: 'P' },
  FRCA:        { date: 'L', editor: 'N', folder: 'O', status: 'P' },
  ZA:          { date: 'M', editor: 'O', folder: 'P', status: 'Q' },
  'NL/BE new': { date: 'L', editor: 'N', folder: 'O', status: 'P' }
};

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  const req = JSON.parse(e.postData.contents);
  if (req.action === 'fill') {
    return json_({ sheet: fillFunnelSheet() });
  }
  // Macht aus einer bereits im Ordner liegenden CSV eine echte Google-Tabelle.
  // Gebraucht wird das, weil der Service-Account der Routine in Drive KEINE Datei
  // anlegen kann ("Service Accounts do not have storage quota") -- auch keine
  // Tabelle. Dieses Skript laeuft in Jeannines Konto und hat das Kontingent.
  // Aufruf: {"action":"csv2sheet","fileId":"<CSV>","folderId":"<Zielordner>",
  //          "name":"AD-COPY <Produkt> <Markt>"}
  // Liegt im Ordner schon eine Tabelle dieses Namens, wird sie gefuellt statt
  // einer zweiten -- mehrfach aufrufbar, es entstehen keine Dubletten.
  if (req.action === 'csv2sheet') {
    const folder = DriveApp.getFolderById(req.folderId);
    const rows = Utilities.parseCsv(
      DriveApp.getFileById(req.fileId).getBlob().getDataAsString('UTF-8'));
    if (!rows.length) { return json_({ error: 'CSV ist leer' }); }
    const breite = rows.reduce(function (m, r) { return Math.max(m, r.length); }, 0);
    const voll = rows.map(function (r) {
      const z = r.slice();
      while (z.length < breite) { z.push(''); }
      return z;
    });
    let ss;
    const da = folder.getFilesByName(req.name);
    if (da.hasNext()) {
      ss = SpreadsheetApp.open(da.next());
    } else {
      ss = SpreadsheetApp.create(req.name);
      const datei = DriveApp.getFileById(ss.getId());
      folder.addFile(datei);
      DriveApp.getRootFolder().removeFile(datei);
    }
    const blatt = ss.getSheets()[0];
    blatt.clear();
    blatt.getRange(1, 1, voll.length, breite).setValues(voll);
    SpreadsheetApp.flush();
    return json_({
      id: ss.getId(),
      name: req.name,
      zeilen: voll.length,
      spalten: breite,
      link: 'https://docs.google.com/spreadsheets/d/' + ss.getId() + '/edit'
    });
  }
  const folder = DriveApp.getFolderById(req.folderId);
  const blob = UrlFetchApp.fetch(req.url).getBlob().setName(req.name);
  const file = folder.createFile(blob);
  let sheet;
  try { sheet = fillFunnelSheet(); } catch (err) { sheet = 'ERROR: ' + err; }
  return json_({
    id: file.getId(),
    link: 'https://drive.google.com/file/d/' + file.getId() + '/view',
    sheet: sheet
  });
}

function setIfEmpty_(sh, a1, value, isFormula) {
  const cell = sh.getRange(a1);
  if (String(cell.getValue() || '').trim() || cell.getFormula()) return false;
  if (isFormula) { cell.setFormula(value); } else { cell.setValue(value); }
  return true;
}

// Liest alle Ordner "<YYYY-MM-DD> - <Produkt>" unter Translated-Ads/<Markt> und traegt
// fuer jede Zeile, deren Spalte G den Produktnamen hat, die Spalten aus COLS ein
// -- nur leere Zellen.
function fillFunnelSheet() {
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    const ss = SpreadsheetApp.openById(SHEET_ID);
    const written = [];
    Object.keys(MARKETS).forEach(function (tab) {
      const sh = ss.getSheetByName(tab);
      if (!sh) return;
      const col = COLS[tab];
      if (!col) { written.push(tab + '!SKIP (keine Spalten in COLS)'); return; }
      const folders = {};
      const it = DriveApp.getFolderById(MARKETS[tab]).getFolders();
      while (it.hasNext()) {
        const f = it.next();
        const m = f.getName().match(/^(\d{4})-(\d{2})-(\d{2})\s*-\s*(.+)$/);
        if (!m) continue;
        const key = m[4].trim().toLowerCase();
        const iso = m[1] + m[2] + m[3];
        if (folders[key] && folders[key].iso > iso) continue; // neuester Ordner gewinnt
        folders[key] = { id: f.getId(), iso: iso,
          date: new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) };
      }
      const last = sh.getLastRow();
      const names = sh.getRange('G1:G' + last).getValues();
      for (let i = 1; i < last; i++) { // Zeile 1 = Kopfzeile
        const name = String(names[i][0] || '').trim();
        if (!name) continue;
        const hit = folders[name.toLowerCase()];
        if (!hit) continue;
        const r = i + 1;
        const o = setIfEmpty_(sh, col.folder + r,
          '=HYPERLINK("https://drive.google.com/drive/folders/' + hit.id + '";"' + name + '")', true);
        setIfEmpty_(sh, col.date + r, hit.date, false);
        setIfEmpty_(sh, col.editor + r, 'claude', false);
        setIfEmpty_(sh, col.status + r, 'in progress', false);
        if (o) written.push(tab + '!' + r + ' ' + name);
      }
    });
    return written.length ? 'ok: ' + written.join(', ') : 'ok: nichts Neues';
  } finally {
    lock.releaseLock();
  }
}

// EINMAL im Editor ausfuehren: legt einen stuendlichen Trigger fuer fillFunnelSheet an.
function installTrigger() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'fillFunnelSheet') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('fillFunnelSheet').timeBased().everyHours(1).create();
}
