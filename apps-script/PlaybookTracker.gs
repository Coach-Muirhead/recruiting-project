/**
 * Playbook Tracker — logs Defensive Playbook views into the CHS Baseball App spreadsheet.
 *
 * Setup (one time):
 *  1. Go to script.google.com → New project. Name it "Playbook Tracker".
 *  2. Delete everything in Code.gs, paste this whole file, and click Save.
 *  3. Deploy → New deployment → gear icon → Web app.
 *       Execute as: Me
 *       Who has access: Anyone
 *     Click Deploy, approve the permissions, and copy the Web app URL (ends in /exec).
 *  4. Send that URL to Claude (or paste it into LOG_URL at the top of playbook/tracking.js).
 *
 * If you change this code later: Deploy → Manage deployments → edit (pencil) →
 * Version: New version → Deploy. The URL stays the same.
 */

const SHEET_ID = '1xYTq9H0X_zJXHcOsxy5XmCnQBhCED55O6Y5BmXcJknE'; // CHS Baseball App
const LOG_TAB = 'PlaybookLog';
const EVENTS = ['Opened', 'Viewed', 'Tab', 'Quiz', 'Time'];

function doGet(e) {
  const p = (e && e.parameter) || {};
  if (p.action === 'roster') return json_(roster_());
  if (p.action === 'log') { log_(p); return json_({ ok: true }); }
  return json_({ ok: true, app: 'Playbook Tracker' });
}

function doPost(e) {
  log_((e && e.parameter) || {});
  return ContentService.createTextOutput('ok');
}

/** Active players from the Roster tab (cached for 10 minutes). */
function roster_() {
  const cache = CacheService.getScriptCache();
  const hit = cache.get('roster');
  if (hit) return JSON.parse(hit);
  const values = SpreadsheetApp.openById(SHEET_ID).getSheetByName('Roster').getDataRange().getValues();
  const head = values.shift();
  const ni = head.indexOf('Name'), ai = head.indexOf('Active');
  const names = values
    .filter(r => r[ni] && String(r[ai]).trim().toLowerCase() !== 'no')
    .map(r => String(r[ni]).trim());
  cache.put('roster', JSON.stringify(names), 600);
  return names;
}

function log_(p) {
  const event = clean_(p.event);
  if (EVENTS.indexOf(event) < 0) return;            // ignore anything that isn't a playbook event
  let player = clean_(p.player);
  if (!player) return;
  if (player !== 'Guest' && roster_().indexOf(player) < 0) player = player + ' (not on roster)';
  const detail = event === 'Time' || event === 'Quiz' ? Number(p.detail) || 0 : clean_(p.detail);

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) return;
  try {
    const ss = SpreadsheetApp.openById(SHEET_ID);
    let sh = ss.getSheetByName(LOG_TAB);
    if (!sh) {
      sh = ss.insertSheet(LOG_TAB);
      sh.appendRow(['Timestamp', 'Player', 'Event', 'Play', 'Detail', 'Session', 'Device']);
      sh.setFrozenRows(1);
    }
    sh.appendRow([new Date(), player, event, clean_(p.component), detail, clean_(p.session), clean_(p.device)]);
  } finally {
    lock.releaseLock();
  }
}

/** Short plain text only, so nothing typed into the page can become a formula. */
function clean_(v) {
  let s = String(v == null ? '' : v).replace(/[\r\n\t]+/g, ' ').trim().slice(0, 120);
  if (/^[=+\-@]/.test(s)) s = "'" + s;
  return s;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
