// Headless test for the yoga timeline / chart evidence / journal module (GDYT).
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/gdyt_test.mjs <patched.htm>
// Uses the sample chart the app loads at start-up and the app's read-only
// window.GD_inspect() hook. Prints a JSON report; exit code 1 on any failed check.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { JSDOM, VirtualConsole } = require('jsdom');
const file = process.argv[2];
const errors = [];
const vc = new VirtualConsole();
vc.on('jsdomError', e => errors.push(String(e.message || e).slice(0, 200)));
const dom = new JSDOM(fs.readFileSync(file, 'utf8'), { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
  url: 'http://localhost/MyFuture1.htm', beforeParse(w) {
    w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = function () {};
    w.TextDecoder = TextDecoder; w.TextEncoder = TextEncoder; w.indexedDB = undefined; w.confirm = () => true; } });
const w = dom.window, d = w.document;
await new Promise(r => setTimeout(r, 1500));
await w.Jy.kb.ready;
const checks = {}, info = {};
let ch = w.GD_inspect && w.GD_inspect() ? w.GD_inspect().chart : null;
if (!ch) { d.getElementById('f').dispatchEvent(new w.Event('submit', { cancelable: true })); await new Promise(r => setTimeout(r, 2500)); ch = w.GD_inspect().chart; }
checks.chart = !!ch;
const ref = Date.now();

// 1. timeline is rendered in the Yogas section
w.showTab('predictions', true); await new Promise(r => setTimeout(r, 800));
try { if (!d.getElementById('gdytTimeline')) { /* section may be deferred */ d.getElementById('s-yogas') && w.eval('typeof renderYogas'); } } catch (e) { }
let yg = d.getElementById('yogas');
if (!d.getElementById('gdytTimeline')) { // force render through the public tab switch again
  w.showTab('predictions', true); await new Promise(r => setTimeout(r, 1500)); yg = d.getElementById('yogas'); }
checks.timeline_rendered = !!d.getElementById('gdytTimeline');
checks.core_yogas_still_rendered = !!(yg && /combinations detected by the tool/.test(yg.textContent));
info.timeline_text = (d.getElementById('gdytTimeline') || {}).textContent ? d.getElementById('gdytTimeline').textContent.replace(/\s+/g, ' ').slice(0, 900) : null;

// 2. timeline windows == the app's own y.timing.best for every yoga (independent cross-check)
const A = w.GDYT._analyse(ch, ref);
let mism = 0, compared = 0;
A.ys.forEach(y => {
  const mine = [];
  A.mds.forEach(m => m.ads.forEach(a => { if (a.both.includes(y)) mine.push(m.lord + '/' + a.lord + '@' + Math.round(a.start / 60000)); }));
  const app = (y.timing.best || []).map(b => b.md + '/' + b.ad + '@' + Math.round(b.start / 60000));
  compared++;
  if (mine.sort().join() !== app.sort().join()) { mism++; if (mism < 4) info['mismatch_' + y.name] = { mine: mine.slice(0, 4), app: app.slice(0, 4) }; }
});
checks.windows_equal_app_timing = mism === 0 && compared > 0;
info.yogas_timed = compared; info.pattern_yogas = A.pattern.length; info.next_windows = A.windows.slice(0, 5).map(x => `${x.md}/${x.ad} ${new Date(x.start).toISOString().slice(0, 10)} ${x.yogas.map(y => y.name).join('+')}`);
info.now = A.now ? { md: A.now.md.lord, ad: A.now.ad && A.now.ad.lord, mdYogas: A.now.md.mdY.map(y => y.name) } : null;

// 3. evidence panel in the Ask tab
w.showTab('ask', true); await new Promise(r => setTimeout(r, 1200));
const ev = d.getElementById('gdEvidence');
checks.evidence_rendered = !!(ev && ev.querySelector('#gdevArea'));
info.areas = Object.keys(w.Jy.ask.AREAS);
const P = ch.planets, lord = h => w.Jy.houseLord(ch.asc.sign, h);
let bad = 0, total = 0; const perArea = {};
for (const k of info.areas) {
  const M = w.GDYT._matches_for(ch, k); perArea[k] = M.length;
  M.forEach(m => { total++;
    m.cl.c.forEach(c => {  // independent re-check of every condition against the chart
      const ok = c.k === 'ph' ? c.p.every(p => c.h.includes(P[p].house)) : c.k === 'lh' ? c.h.includes(P[lord(c.l)].house) : c.p.every(p => c.s.includes(P[p].sign));
      if (!ok) bad++; });
    if (m.r.translation.slice(m.cl.o[0], m.cl.o[1]).trim().length < 10) bad++;
  });
}
checks.every_shown_verse_condition_holds = bad === 0;
info.matches_per_area = perArea; info.matches_total = total;
const all = w.GDYT._matches_for(ch, null);
info.matches_any_area = all.length;
info.sample_matches = all.slice(0, 6).map(m => ({ cite: w.GDKBX.cite(m.r), says: m.says, text: m.r.translation.slice(m.cl.o[0], m.cl.o[1]).slice(0, 200), x: m.cl.x, tp: m.cl.tp, tn: m.cl.tn }));
info.base_rule_matches = all.filter(m => !m.r.ext).length;

// 4. area switch + journal round trip
const sel = d.getElementById('gdevArea');
if (sel) { sel.value = 'marriage'; sel.dispatchEvent(new w.Event('change', { bubbles: true })); await new Promise(r => setTimeout(r, 300)); }
checks.area_switch = (d.getElementById('gdevArea') || {}).value === 'marriage';
const before = w.GDYT.journal().entries.length;
const vb = d.querySelector('[data-gdev-act="jv"]') || d.querySelector('[data-gdev-act="jy"]');
if (vb) vb.click();
await new Promise(r => setTimeout(r, 200));
const after = w.GDYT.journal().entries.length;
checks.journal_add_from_verse = !vb || after === before + 1;
const row = d.querySelector('#gdJournal tr[data-id] select[data-f="outcome"]');
if (row) { row.value = 'came-true'; row.dispatchEvent(new w.Event('change', { bubbles: true })); }
await new Promise(r => setTimeout(r, 200));
const J = w.GDYT.journal();
checks.journal_outcome_saved = !row || J.entries.some(e => e.outcome === 'came-true' && e.outcomeDate);
checks.journal_persisted_ls = !!w.localStorage.getItem('myfuture.gdJournal');
info.journal_sample = J.entries[0] ? { statement: J.entries[0].statement.slice(0, 160), basis: J.entries[0].basis, outcome: J.entries[0].outcome } : null;
// add from timeline window
w.showTab('predictions', true); await new Promise(r => setTimeout(r, 600));
const tb = d.querySelector('[data-gdyt-act="jwin"]'); if (tb) tb.click();
checks.journal_add_from_timeline = !tb || w.GDYT.journal().entries.length === after + 1;
// the ask flow still works and steers the evidence area
w.showTab('ask', true); await new Promise(r => setTimeout(r, 400));
const box = d.getElementById('askBox'); if (box) { box.value = 'When will my career improve?'; d.getElementById('askBtn').click(); }
await new Promise(r => setTimeout(r, 1500));
checks.ask_still_answers = /career|Career/.test((d.getElementById('askLog') || {}).textContent || '');
checks.evidence_follows_question = (d.getElementById('gdevArea') || {}).value === 'career';
// 5. yoga card citations include cancellation statements where the books have them
const gk = w.GDKBX.yogaCancellations('Kemadruma Yoga', 6);
info.kemadruma_cancellation_statements = gk.map(c => w.GDKBX.cite(c.r) + ': ' + c.sentence.slice(0, 140));
checks.no_gdyt_errors = !errors.some(e => /GDYT|gdyt|gdev|gdj/i.test(e));
info.errors = errors.slice(0, 8);
const failed = Object.entries(checks).filter(([, v]) => !v).map(([k]) => k);
console.log(JSON.stringify({ checks, failed, info }, null, 1));
process.exit(failed.length ? 1 : 0);
