// Headless test for the chart rankings (GDRK, migration 0008).
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/gdrk_test.mjs <patched.htm> [kb_work/rank/expect.json]
// 1. reference embedded; vitality percentile uses the 100,000-chart distribution and equals an
//    independent count over the histogram; the vitality card names the new sample size
// 2. purusharthas / houses: charts of the sample are rebuilt here from the generator (same seed and
//    draws) and their house scores and percentiles compared with the values the build script
//    computed from the sample file (expect.json)
// 3. UI: Rankings section (before Yogas), overview card, rail + chip, summary, text report
// 4. a ranking line under every core yoga card, every Encyclopedia yoga card and every web-library
//    birth-chart card shown; numbers re-derived from the embedded counts
// Prints a JSON report; exit code 1 on any failed check.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { JSDOM, VirtualConsole } = require('jsdom');
const file = process.argv[2], expFile = process.argv[3] || 'kb_work/rank/expect.json';
const errors = [];
const vc = new VirtualConsole();
vc.on('jsdomError', e => { const m = String(e.message || e); if (!/Could not parse CSS stylesheet/.test(m)) errors.push(m.slice(0, 200)); });
const dom = new JSDOM(fs.readFileSync(file, 'utf8'), { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
  url: 'http://localhost/MyFuture1.htm', beforeParse(w) {
    w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = function () {};
    w.TextDecoder = TextDecoder; w.TextEncoder = TextEncoder; w.indexedDB = undefined; w.confirm = () => true; } });
const w = dom.window, d = w.document;
// migration 0009 (GDZ) draws the web rule library, web rules and planet delivery when the browser is idle:
// wait until those deferred jobs are done (and their placeholders replaced)
const gdzIdle = async () => { for (let i = 0; i < 600; i++) { if (!w.GDZ || (!w.GDZ.pending() && !w.document.querySelector('[data-gdz-pending]'))) return true; await new Promise(r => setTimeout(r, 100)); } return false; };
await new Promise(r => setTimeout(r, 1500));
await w.Jy.kb.ready;
const checks = {}, info = {};
const ch = w.GD_inspect().chart, Jy = w.Jy, R = w.GDRK;
checks.module_loaded = !!R && !!R.data();
const D = R.data(), N = D.n;
info.reference = { charts: N, failed: D.failed, check_first_3000: D.check_first_3000 };
checks.reference_100k = N + D.failed === 100000 && D.failed / 100000 < 0.001;
// the app's own generator (GD_buildReference, untouched) must give the same charts as the sample
const gb = w.GD_buildReference(40, 12345);
info.gd_buildReference = { app: gb.values.slice(0, 6), sample: (D.first40_sorted || []).slice(0, 6), fails: gb.fails };
checks.app_generator_reproduces_sample = gb.fails === 0 && JSON.stringify(gb.values) === JSON.stringify(D.first40_sorted);
// ------------------------------------------------------------- 1. vitality
const total = D.vitality.c.reduce((s, x) => s + x, 0);
checks.vitality_hist_complete = total === N;
const indep = v => { let s = 0; D.vitality.c.forEach((c, i) => { if ((D.vitality.lo + i) / 10 <= v + 1e-9) s += c; }); return Math.max(0, Math.min(100, Math.round(s / N * 100))); };
const q = Jy.predict.chartQuality(ch);
info.vitality = { total: q.total, pct: q.pct, independent: indep(q.total) };
let vOk = 0, vT = 0;
for (let v = 35; v <= 85; v += 0.37) { vT++; if (Jy.predict.chartQuality.length >= 0 && R.vitalityPct(v) === indep(v)) vOk++; }
checks.vitality_percentile = q.pct === indep(q.total) && vOk === vT;
// ------------------------------------------------------------- 2. purusharthas on sample charts
const exp = fs.existsSync(expFile) ? JSON.parse(fs.readFileSync(expFile, 'utf8')) : [];
function stateAt(i) { let s0 = 12345 >>> 0; for (let k = 0; k < 4 * i; k++) s0 = (s0 * 1664525 + 1013904223) >>> 0; return s0; }
let pT = 0, pOk = 0; const pBad = [];
for (const e of exp.slice(0, 60)) {
  let s0 = stateAt(e.i); const rnd = () => { s0 = (s0 * 1664525 + 1013904223) >>> 0; return s0 / 4294967296; };
  const dayMs = Date.UTC(1900, 0, 1) + Math.floor(rnd() * 44195) * 86400000, todMs = Math.floor(rnd() * 86400) * 1000, lat = 8 + rnd() * 27, lon = 68 + rnd() * 29;
  const raw = Jy.buildChart({ ms: dayMs + todMs, lat, lon, offsetSec: 19800, ayanamsa: 'lahiri' }); const c = Jy.predict.prepare(raw) || raw;
  const qq = Jy.predict.chartQuality(c), H = R.houses(c), P = R.purusharthas(c);
  pT++;
  const okQ = Math.round(qq.total * 10) / 10 === e.q1;
  const okH = H.every((x, k) => Math.abs(x.score - e.house[k]) < 0.05);
  const okP = P.list.every(p => Math.abs(p.score - e.puru[p.id]) < 0.05 && Math.abs(p.pct - e.puru_pct[p.id]) <= 1);
  if (okQ && okH && okP) pOk++; else if (pBad.length < 5) pBad.push({ i: e.i, okQ, okH, okP });
}
info.purushartha_sample = { tested: pT, ok: pOk, bad: pBad };
checks.purushartha_matches_sample = pT >= 50 && pOk === pT;
const P = R.purusharthas(ch);
info.test_chart = { purusharthas: P.order.map(p => `${p.rank}. ${p.name} ${p.pct}% (${p.score.toFixed(2)})`), houses: R.houses(ch).map(x => `${x.h}:${x.pct}`).join(' ') };
checks.purushartha_ranks = P.order.map(p => p.rank).join('') === '1234' && P.list.every(p => p.pct >= 0 && p.pct <= 100);
// ------------------------------------------------------------- 3. UI
w.showTab('predictions', true); await new Promise(r => setTimeout(r, 2500)); await gdzIdle();
const sec = d.getElementById('s-rank');
checks.section_before_yogas = !!sec && sec.dataset.tab === 'predictions' && sec.nextElementSibling && sec.nextElementSibling.id === 's-yogas';
checks.section_rendered = !!d.querySelector('#gdRank [data-gdrk-puru="dharma"]') && d.querySelectorAll('#gdRank [data-gdrk-puru]').length === 4;
checks.house_table = d.querySelectorAll('#gdRank table tbody tr').length === 12;
checks.rail_lists_section = !!d.querySelector('#secRail [data-goto="s-rank"]');
checks.chip_bar = !!d.querySelector('.chips [data-goto="s-rank"]');
const ov = d.getElementById('gdrkOverview');
info.overview_found = !!ov;
const sizeTxt = N.toLocaleString('en-US');
checks.vitality_text_sample_size = d.body.innerHTML.indexOf(`of ${sizeTxt} randomly generated charts`) >= 0 && d.body.innerHTML.indexOf('of 3,000 randomly generated charts') < 0;
// ------------------------------------------------------------- 4. yoga lines
const coreCards = [...d.querySelectorAll('#yogas .yg')].filter(el => !el.hasAttribute('data-gdye-part'));
const coreLines = d.querySelectorAll('#yogas .gdrk-line[data-gdrk-yoga]');
info.core = { yogas: ch.yogas.length, cards: coreCards.length, lines: coreLines.length };
checks.core_line_under_every_yoga = coreLines.length >= ch.yogas.length && ch.yogas.every(y => [...coreLines].some(l => l.dataset.gdrkYoga === y.name));
const encCards = d.querySelectorAll('#yogas [data-gdye-part]'), encLines = d.querySelectorAll('#yogas [data-gdye-part] .gdrk-line[data-gdrk-enc]');
info.enc = { cards: encCards.length, lines: encLines.length };
checks.enc_line_under_every_card = encCards.length > 0 && encLines.length === encCards.length;
const webNatal = d.querySelectorAll('#gdWebBulk [data-gdwb-kind="n"]'), webLines = d.querySelectorAll('#gdWebBulk [data-gdwb-kind="n"] .gdrk-line[data-gdrk-web]');
info.web = { natal_cards_first_page: webNatal.length, lines: webLines.length };
checks.web_line_under_every_natal_card = webNatal.length > 0 && webLines.length === webNatal.length;
// numbers re-derived for every core yoga with a strength %
let yT = 0, yOk = 0; const yBad = [];
ch.yogas.forEach(y => {
  const e = D.core[y.name]; const line = [...coreLines].find(l => l.dataset.gdrkYoga === y.name); if (!e || !line) return;
  yT++;
  const f = e.c / N, fp = x => { const v = x * 100; return v === 0 ? '0%' : v < 0.1 ? '<0.1%' : v < 10 ? v.toFixed(1) + '%' : Math.round(v) + '%'; };
  let ok = line.textContent.indexOf(`Found in ${fp(f)} of`) >= 0;
  if (y.pct != null && e.h.length) {
    let below = 0; e.h.forEach((c, i) => { if (e.lo + i < y.pct) below += c; });
    const beats = Math.round(below / (e.n - e.nul) * 100);
    ok = ok && (line.textContent.indexOf(`than in ${beats}%`) >= 0 || line.textContent.indexOf(`beats ${beats}%`) >= 0);
  }
  if (ok) yOk++; else if (yBad.length < 4) yBad.push({ name: y.name, text: line.textContent.slice(0, 200) });
});
info.core_numbers = { tested: yT, ok: yOk, bad: yBad };
checks.core_numbers = yT > 0 && yOk === yT;
// encyclopedia numbers
let eT = 0, eOk = 0;
[...encCards].forEach(card => {
  const l = card.querySelector('.gdrk-line'); if (!l) return; const e = D.enc[l.dataset.gdrkEnc]; eT++;
  const c = e ? e[0] + e[1] + e[2] : 0, v = c / N * 100, f = v === 0 ? '0%' : v < 0.1 ? '<0.1%' : v < 10 ? v.toFixed(1) + '%' : Math.round(v) + '%';
  if (e ? l.textContent.indexOf(`Found in ${f} of`) >= 0 : /Not formed in any/.test(l.textContent)) eOk++;
});
info.enc_numbers = { tested: eT, ok: eOk };
checks.enc_numbers = eT > 0 && eOk === eT;
const Y = R.yogaRank(ch, Date.now());
info.yoga_rank = { balance: Y.balance, balancePct: Y.balancePct, counts: Y.counts, rarest: Y.rarest.slice(0, 5).map(x => `${x.name} top ${(x.top * 100).toFixed(2)}%`) };
checks.yoga_summary = !!d.getElementById('gdrkYogas') && Y.balancePct != null;
// summary + report
w.showTab('dashboard', true); await new Promise(r => setTimeout(r, 1500)); await gdzIdle();
checks.summary_block = !!d.getElementById('gdrkSummary');
const lines = R.reportLines(ch, Date.now());
info.report = lines;
checks.report_lines = lines.length >= 6 && /Rankings against/.test(lines[0]);
checks.no_runtime_errors = errors.length === 0;
info.errors = errors.slice(0, 5);
const failed = Object.entries(checks).filter(([k, v]) => !v).map(([k]) => k);
console.log(JSON.stringify({ failed, checks, info }, null, 1));
process.exit(failed.length ? 1 : 0);
