// Headless test for the web-sourced rules section (GDWR).
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/gdwr_test.mjs <patched.htm>
// 1. separate section in the Predictions tab (rail + chip bar), cards rendered; summary + text report carry it
// 2. payload integrity: every view cites a registered source with a non-empty excerpt; every rule has
//    formation views and timing views; folk rules are never applied
// 3. independent re-computation of 15 formations on 60 charts (written here from the rule text, not from the module)
// 4. verdict logic: "cancelled" only when an applied item whose sources all say "cancel" is present;
//    "disputed" when a present item has a cancel view and a weaker view
// 5. timing: Sade Sati / Dhaiya windows and double-transit windows re-checked against Jy.sidLon at their midpoints;
//    antardasha relationship re-computed
// Prints a JSON report; exit code 1 on any failed check.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { JSDOM, VirtualConsole } = require('jsdom');
const file = process.argv[2];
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
let ch = w.GD_inspect && w.GD_inspect() ? w.GD_inspect().chart : null;
if (!ch) { d.getElementById('f').dispatchEvent(new w.Event('submit', { cancelable: true })); await new Promise(r => setTimeout(r, 2500)); ch = w.GD_inspect().chart; }
checks.chart = !!ch;
const ref = Date.now();
const G = w.GDWR, Jy = w.Jy;
checks.module_loaded = !!G && !!G.data();
const D = G.data();
// ---------------------------------------------------------------- 1. UI
w.showTab('predictions', true); await new Promise(r => setTimeout(r, 2000)); await gdzIdle();
const sec = d.getElementById('s-webrules'), mount = d.getElementById('gdWebRules');
checks.section_in_predictions_tab = !!sec && sec.dataset.tab === 'predictions';
checks.section_after_yogas = !!sec && sec.previousElementSibling && sec.previousElementSibling.id === 's-yogas';
checks.cards_rendered = !!mount && mount.querySelectorAll('[data-gdwr-rule]').length >= 3;
info.cards = mount ? mount.querySelectorAll('[data-gdwr-rule]').length : 0;
checks.rail_lists_section = !!d.querySelector('#secRail [data-goto="s-webrules"]');
checks.chip_bar = !!d.querySelector('.chips [data-goto="s-webrules"]');
checks.card_has_four_parts = !!mount && [...mount.querySelectorAll('[data-gdwr-kind="dosha"],[data-gdwr-kind="yoga"]')].every(c => {
  const t = c.textContent; return /Rule reference/.test(t) && /Strength/.test(t) && /Cancellations/.test(t) && /Delivery timeframe/.test(t); });
checks.source_links = !!mount && mount.querySelectorAll('a[href^="http"]').length > 50;
info.card_heads = mount ? [...mount.querySelectorAll('[data-gdwr-rule] h3')].slice(0, 30).map(h => h.textContent.replace(/\s+/g, ' ').trim()) : [];
const sumHTML = (G.summaryHTMLNow || G.summaryHTML)(ch, ref);
checks.summary_html = /gdwrSummary/.test(sumHTML);
let rep = ''; try { rep = w.GDesk.reportText(); } catch (e) { info.reportErr = String(e).slice(0, 160); }
checks.text_report_section = /Web-sourced rules \(cited, applied to this chart\)/i.test(rep);
info.report_excerpt = rep.slice(rep.search(/web-sourced rules \(cited/i), rep.search(/web-sourced rules \(cited/i) + 900);
// ---------------------------------------------------------------- 2. payload integrity
let views = 0; const badV = [];
const walk = (o, where) => { if (Array.isArray(o)) o.forEach((x, i) => walk(x, where)); else if (o && typeof o === 'object') {
  if (o.s && o.q !== undefined) { views++; if (!D.sources[o.s] || !String(o.q).trim()) badV.push(where + ':' + o.s); }
  Object.entries(o).forEach(([k, v]) => walk(v, where)); } };
D.rules.forEach(r => walk(r, r.id));
info.views = views; info.bad_views = badV.slice(0, 5);
checks.views_cite_sources = views >= 300 && badV.length === 0;
checks.rules_have_formation_and_timing = D.rules.every(r => r.formation.views.length && r.timing.views.length);
checks.urls_https_or_http = Object.values(D.sources).every(s => /^https?:\/\//.test(s.url));
checks.verified_registry = (D.verified.sources || []).length >= 8 && (D.verified.sources || []).every(s => D.sources[s]);
// ---------------------------------------------------------------- 3. independent formations
const charts = [ch];
for (let k = 1; k < 60; k++) { try { const c = Jy.buildChart(Object.assign({}, ch.input, { ms: ch.input.ms + k * 53.7 * 86400000 + k * 5.3 * 3600000 })); if (c && c.planets) charts.push(c); } catch (e) { info.buildErr = String(e).slice(0, 120); break; } }
const H = (c, p, refSign) => ((c.planets[p].sign - refSign + 12) % 12) + 1;
const arc = (a, b) => { const x = Math.abs(a - b) % 360; return x > 180 ? 360 - x : x; };
const sameS = (c, a, b) => c.planets[a].sign === c.planets[b].sign;
const SL = Jy.SIGNLORD;
const indep = {
  'WR-MANGAL': c => [c.asc.sign, c.planets[1].sign, c.planets[5].sign].some(s => [1, 2, 4, 7, 8, 12].includes(H(c, 2, s))),
  'WR-KEMADRUMA': c => ![2, 3, 4, 5, 6].some(p => [2, 12].includes(H(c, p, c.planets[1].sign))),
  'WR-GAJAKESARI': c => [1, 4, 7, 10].includes(H(c, 4, c.planets[1].sign)),
  'WR-GURUCHANDAL': c => sameS(c, 4, 7),
  'WR-VISH': c => sameS(c, 6, 1),
  'WR-ANGARAK': c => sameS(c, 2, 7),
  'WR-SHRAPIT': c => sameS(c, 6, 7),
  'WR-SHAKATA': c => [6, 8, 12].includes(H(c, 1, c.planets[4].sign)),
  'WR-BUDHADITYA': c => sameS(c, 0, 3),
  'WR-KALASARPA': c => { const r = c.planets[7].lon; const n = [0, 1, 2, 3, 4, 5, 6].filter(i => ((c.planets[i].lon - r + 360) % 360) < 180).length; return n === 0 || n === 7; },
};
const indepEach = {
  'WR-GRAHAN': c => [0, 1].filter(p => sameS(c, p, 7) || sameS(c, p, 8)),
  'WR-COMBUST': c => { const o = { 1: [12, 12], 2: [17, 17], 3: [14, 12], 4: [11, 11], 5: [10, 8], 6: [15, 15] }; return [1, 2, 3, 4, 5, 6].filter(p => arc(c.planets[p].lon, c.planets[0].lon) <= o[p][c.planets[p].retro ? 1 : 0]); },
  'WR-GANDANTA': c => [0, 1, 2, 3, 4, 5, 6, 7, 8, 'asc'].filter(p => { const L = p === 'asc' ? c.asc.lon : c.planets[p].lon; return Math.min(...[0, 120, 240, 360].map(j => Math.abs(L - j))) <= 10 / 3 + 1e-9; }),
  'WR-VIPARITA': c => [6, 8, 12].filter(h => { const L = Jy.houseLord(c.asc.sign, h); return [6, 8, 12].includes(H(c, L, c.asc.sign)); }).map(h => Jy.houseLord(c.asc.sign, h)),
  'WR-PARIVARTANA': c => { const o = []; for (let a = 0; a <= 6; a++) for (let b = a + 1; b <= 6; b++) if (SL[c.planets[a].sign] === b && SL[c.planets[b].sign] === a) o.push(a + '-' + b); return o; },
};
let cmp = 0; const diff = []; const seen = {};
for (const c of charts) {
  const A = G.analyse(c, ref);
  const byId = Object.fromEntries(A.rules.map(x => [x.r.id, x]));
  Object.entries(indep).forEach(([id, f]) => { cmp++; const want = f(c), got = byId[id].insts[0].formed === true;
    if (want) seen[id] = (seen[id] || 0) + 1; if (want !== got) diff.push({ id, ms: c.input.ms, want, got }); });
  Object.entries(indepEach).forEach(([id, f]) => { cmp++;
    const want = f(c).map(String).sort().join(), got = byId[id].insts.filter(i => i.formed === true).map(i => id === 'WR-PARIVARTANA' ? i.io.X + '-' + i.io.Y : String(i.io.X)).sort().join();
    if (want) seen[id] = (seen[id] || 0) + 1; if (want !== got) diff.push({ id, ms: c.input.ms, want, got }); });
}
info.formations_compared = cmp; info.formation_diff = diff.slice(0, 6); info.formed_counts_60_charts = seen;
checks.formations_independent = cmp >= 800 && diff.length === 0;
checks.formations_exercised = Object.keys(seen).length >= 13;
// ---------------------------------------------------------------- 4. verdict logic
let vN = 0; const vBad = [];
for (const c of charts) {
  const A = G.analyse(c, ref);
  A.rules.forEach(x => x.insts.forEach(i => { if (i.formed !== true || ['transit', 'dasha'].includes(x.r.kind)) return; vN++;
    const live = i.cancel.filter(z => z.ok === true && z.it.apply !== false);
    const allCancel = z => { const e = [...new Set(z.it.views.map(v => v.e).filter(e => e && e !== 'note'))]; return e.length === 1 && e[0] === 'cancel'; };
    const someCancel = z => z.it.views.some(v => v.e === 'cancel') && !allCancel(z);
    const want = live.some(allCancel) ? 'cancelled' : live.some(someCancel) ? 'disputed' : live.some(z => z.it.views.some(v => ['reduce', 'cancel'].includes(v.e))) ? 'weakened' : 'active';
    if (want !== i.verdict) vBad.push({ id: x.r.id, ms: c.input.ms, want, got: i.verdict });
    // folk / non-applied items never count
    i.cancel.filter(z => z.it.apply === false).forEach(z => { if (z.st && z.st !== 'note') vBad.push({ id: x.r.id, folk: z.it.id }); });
  }));
}
info.verdicts_checked = vN; info.verdict_bad = vBad.slice(0, 5);
checks.verdict_logic = vN > 200 && vBad.length === 0;
const verdicts = {}; charts.forEach(c => G.analyse(c, ref).rules.forEach(x => x.insts.forEach(i => { if (i.formed === true) verdicts[i.verdict] = (verdicts[i.verdict] || 0) + 1; })));
info.verdict_distribution = verdicts;
checks.all_verdicts_reachable = ['active', 'weakened', 'cancelled', 'disputed'].every(k => verdicts[k] > 0);
// ---------------------------------------------------------------- 5. timing
const A = G.analyse(ch, ref);
const byId = Object.fromEntries(A.rules.map(x => [x.r.id, x]));
const sade = byId['WR-SADESATI'].insts[0].time.sade;
let sBad = 0; sade.forEach(wd => wd.parts.forEach(p => { const mid = (p.start + p.end) / 2; const s = Math.floor(Jy.sidLon(6, mid, ch.mode) / 30);
  const rel = ((s - ch.planets[1].sign + 12) % 12) + 1; if (s !== p.sign || rel !== p.rel) sBad++;
  if (wd.kind === 'sade' && ![12, 1, 2].includes(rel)) sBad++; if (wd.kind === 'kantaka' && rel !== 4) sBad++; if (wd.kind === 'ashtama' && rel !== 8) sBad++; }));
const cycles = sade.filter(x => x.kind === 'sade' && x.start > ch.input.ms + 864e5 && x.end < ch.input.ms + 99 * 31556952000);
info.sade_cycles = cycles.map(x => [new Date(x.start).toISOString().slice(0, 10), new Date(x.end).toISOString().slice(0, 10), +((x.end - x.start) / 31556952000).toFixed(1)]);
checks.sade_sati_windows = sade.length >= 6 && sBad === 0 && cycles.every(x => { const y = (x.end - x.start) / 31556952000; return y > 5.5 && y < 9.5; });
const dt = byId['WR-DOUBLETRANSIT'].insts[0].time.dt; let dBad = 0;
const inf = (pid, from, t) => from === t || Jy.ASPECTS[pid].includes(((t - from + 12) % 12) + 1);
const l7s = ch.planets[dt.l7].sign;
dt.lag.forEach(x => { const mid = (x.start + x.end) / 2, js = Math.floor(Jy.sidLon(4, mid, ch.mode) / 30), ss = Math.floor(Jy.sidLon(6, mid, ch.mode) / 30);
  if (!((inf(4, js, dt.h7) || inf(4, js, l7s)) && (inf(6, ss, dt.h7) || inf(6, ss, l7s)))) dBad++; });
info.double_transit = dt.lag.slice(0, 4).map(x => [new Date(x.start).toISOString().slice(0, 10), new Date(x.end).toISOString().slice(0, 10), x.open]);
checks.double_transit_windows = dBad === 0;
const ar = byId['WR-ANTAR'].insts[0].time.antar; let aBad = 0;
ar.forEach(m => m.ads.forEach(a => { const rel = ((ch.planets[a.lord].sign - ch.planets[m.md].sign + 12) % 12) + 1; const cat = [6, 8, 12].includes(rel) ? 'dus' : [2, 7].includes(rel) ? 'maraka' : [4, 10].includes(rel) ? 'best' : null; if (rel !== a.rel || cat !== a.cat) aBad++; }));
checks.antar_relationship = ar.length >= 1 && aBad === 0 && ar[0].ads.length === 9;
const gk = byId['WR-GAJAKESARI'].insts[0];
checks.dasha_windows_for_yoga = !!(gk.time.dasha && gk.time.dasha.mds.length && gk.time.dasha.mds.every(m => [4, 1].includes(m.lord)));
// test-chart facts (Cancer lagna, Mars in Aquarius 8th from Lagna / 12th from Venus) -> Mangal formed, Jupiter aspects Mars
const mg = byId['WR-MANGAL'].insts[0];
info.mangal = { formed: mg.formed, verdict: mg.verdict, grade: mg.grade && mg.grade.label, present: mg.cancel.filter(z => z.ok === true).map(z => z.it.id + ':' + z.st) };
checks.mangal_test_chart = mg.formed === true && mg.cancel.some(z => z.it.id === 'jupiter' && z.ok === true) && mg.cancel.some(z => z.it.id === 'aquarius-leo' && z.ok === true);
info.test_chart_results = A.rules.flatMap(x => x.insts.filter(i => i.formed === true && !['transit', 'dasha'].includes(x.r.kind)).map(i => `${x.r.id}${i.io.label ? ' [' + i.io.label + ']' : ''}: ${i.verdict}${i.grade ? ' · ' + i.grade.label : ''}`));
checks.no_js_errors = errors.length === 0; info.errors = errors.slice(0, 5);
const failed = Object.keys(checks).filter(k => !checks[k]);
console.log(JSON.stringify({ failed, checks, info }, null, 1));
process.exit(failed.length ? 1 : 0);
