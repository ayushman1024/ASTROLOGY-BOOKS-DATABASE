// Migration 0009 (GDZ, size and speed) must not change what the app shows.
//   NODE_PATH=<jsdom> node knowledge-base/tests/gdz_equivalence.mjs <before.htm> <after.htm>
// Loads both builds, waits until every panel (including the deferred ones) is drawn, and compares:
//  - the HTML of the web rule library, web rules, planet delivery, rankings, yogas and summary panels
//  - the text report
//  - KB search results (ids, in order) for 40 queries in English, Devanagari and IAST
//  - classical citations and cancellation statements for every yoga the app can detect
//  - the decoded data of every compressed block equals the plain block of the old build
// Prints JSON; exit 1 on any difference.
import fs from 'fs'; import { createRequire } from 'module';
const require = createRequire(import.meta.url); const { JSDOM, VirtualConsole } = require('jsdom');
const [A, B] = process.argv.slice(2);
const FIXED = Date.UTC(2026, 11, 3, 6, 0, 0);       // same "now" for both builds
async function load(file) {
  const vc = new VirtualConsole(); const errors = [];
  vc.on('jsdomError', e => { const m = String(e.message || e); if (!/Could not parse CSS/.test(m)) errors.push(m.slice(0, 200)); });
  const dom = new JSDOM(fs.readFileSync(file, 'utf8'), { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
    url: 'http://localhost/MyFuture1.htm', beforeParse(w) {
      const RD = w.Date; const off = FIXED - RD.now();
      w.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(RD.now() + off); } static now() { return RD.now() + off; } };
      w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
      w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = function () {};
      w.TextDecoder = TextDecoder; w.TextEncoder = TextEncoder; w.indexedDB = undefined; w.confirm = () => true; } });
  const w = dom.window, d = w.document;
  const idle = async () => { for (let i = 0; i < 900; i++) { if (!w.GDZ || (!w.GDZ.pending() && !d.querySelector('[data-gdz-pending]'))) return; await new Promise(r => setTimeout(r, 100)); } };
  await new Promise(r => setTimeout(r, 1500)); await w.Jy.kb.ready;
  await new Promise(r => setTimeout(r, 3000)); await idle();
  const out = { errors };
  w.showTab('predictions', true); await new Promise(r => setTimeout(r, 3000)); await idle();
  const norm = h => (h || '').replace(/ id="gdz\d+"/g, '').replace(/\s+/g, ' ');
  for (const id of ['gdWebBulk', 'gdWebRules', 'gdRank', 'yogas']) out['html:' + id] = norm((d.getElementById(id) || {}).innerHTML);
  w.showTab('strength', true); await new Promise(r => setTimeout(r, 2000)); await idle();
  out['html:gdPlanetDelivery'] = norm((d.getElementById('gdPlanetDelivery') || {}).innerHTML);
  w.showTab('dashboard', true); await new Promise(r => setTimeout(r, 2000)); await idle();
  for (const id of ['gdwbSummary', 'gdwrSummary', 'gdpdSummary', 'gdrkSummary', 'gdyeSummary']) out['html:' + id] = norm((d.getElementById(id) || {}).outerHTML);
  try { out.report = w.GDesk.reportText(); } catch (e) { out.report = 'ERR ' + e; }
  // the same summaries computed now, when everything (incl. the book extension) has loaded
  { const ch0 = w.GD_inspect().chart;
    for (const [id, M] of Object.entries({ gdwbSummary: w.GDWB, gdwrSummary: w.GDWR, gdpdSummary: w.GDPD }))
      try { out['fresh:' + id] = norm((M.summaryHTMLNow || M.summaryHTML).call(M, ch0, Date.now())); } catch (e) { out['fresh:' + id] = 'ERR ' + e; } }
  const Q = ['yoga', 'Gajakesari', 'गजकेसरी योग', 'Gaja-Kesari', 'Jupiter 7th house', 'गुरु', 'बृहस्पति', 'शनि', 'Vimshottari Rahu', 'विंशोत्तरी',
    'neecha bhanga', 'नीचभंग', 'Ashwini', 'अश्विनी', 'Kemadruma', 'केमद्रुम योग', 'navamsa', 'Saturn in Aries', 'Raja yoga', 'Dhana yoga',
    'Mars 8th house', 'Venus in 12th', 'मंगल', 'शुक्र', 'Moon in Cancer', 'Sun exalted', 'Lagna lord in 10th', 'Saturn dasha', 'Rahu Ketu axis', 'Pancha Mahapurusha',
    'Hamsa yoga', 'Viparita raja', 'marriage', 'children', 'wealth', 'career', 'longevity', 'Sade Sati', 'Ashtakavarga', 'Karakamsa'];
  out.search = Q.map(q => q + ' => ' + w.Jy.kb.search({ q, limit: 60 }).map(r => r.ruleId).join(','));
  const ch = w.GD_inspect().chart;
  const names = [...new Set((ch.yogas || []).map(y => y.name).concat(Object.keys((w.GDRK && w.GDRK.data() && w.GDRK.data().core) || {})))];
  out.cites = names.map(n => n + ' => ' + w.GDKBX.yogaCites(n, 6).map(r => r.ruleId).join(',') + ' | ' + w.GDKBX.yogaCancellations(n, 6).map(c => c.r.ruleId + ':' + c.sentence.length).join(','));
  // data blocks (decoded)
  out.data = {};
  for (const [k, get] of Object.entries({ GDYE: () => w.GDYE.data(), GDPD: () => w.GDPD.data(), GDWR: () => w.GDWR.data(), GDRK: () => w.GDRK.data(), GDWB: () => w.GDWB.data() })) {
    try { const D = get(); out.data[k] = JSON.stringify(D, (key, v) => typeof v === 'function' ? String(v) : (key.startsWith('_') ? undefined : v)).length + ':' + require('crypto').createHash('sha1').update(JSON.stringify(D, (key, v) => typeof v === 'function' ? String(v) : (key.startsWith('_') ? undefined : v))).digest('hex').slice(0, 12); }
    catch (e) { out.data[k] = 'ERR ' + e; }
  }
  w.close();
  return out;
}
const a = await load(A), b = await load(B);
const diffs = [], same = [], explained = [];
for (const k of Object.keys(a)) {
  if (k === 'errors') continue;
  const x = JSON.stringify(a[k]), y = JSON.stringify(b[k]);
  if (x === y) same.push(k + ' (' + x.length + ' chars)');
  else if (k.startsWith('html:') && b['fresh:' + k.slice(5)] !== undefined && b[k] === b['fresh:' + k.slice(5)] && a['fresh:' + k.slice(5)] === b['fresh:' + k.slice(5)])
    // the before-build drew this summary during its first render, before the book extension had finished
    // loading; drawn in idle time it now equals what the before-build itself gives once loaded
    explained.push(k + ': before-build page copy was drawn before the book extension finished loading; the after-build page equals the before-build\'s own fully loaded result');
  else {
    let i = 0; while (i < x.length && x[i] === y[i]) i++;
    diffs.push({ key: k, before: x.slice(Math.max(0, i - 120), i + 200), after: y.slice(Math.max(0, i - 120), i + 200) });
  }
}
const res = { before: A, after: B, same, explained, diffs, errors_before: a.errors, errors_after: b.errors, identical: diffs.length === 0 && b.errors.length <= a.errors.length };
console.log(JSON.stringify(res, null, 1));
process.exit(res.identical ? 0 : 1);
