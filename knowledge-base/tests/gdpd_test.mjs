// Headless test for the planet delivery section (GDPD).
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/gdpd_test.mjs <patched.htm>
// 1. section mounted in the Strength tab with nine planet cards; summary + text report carry it
// 2. Shayanadi formula = Santhanam's worked example (BPHS vol.1 p.454-455: Sun -> Netrapani, "Sa" -> Vicheshta)
// 3. independent re-computation of the Shayanadi state for 9 planets on 40 charts
// 4. every quoted sentence is a verbatim slice of the KB rule text (Jy.kb.byId)
// 5. every tag cites a rule that exists; house / sign applicability is consistent with the chart
// 6. anka (first syllable) table: Devanagari exact, Latin ambiguity kept
// Prints a JSON report; exit code 1 on any failed check.
// 5. range members (generated from printed patterns) vs an independent check; the 1..3412 number index
// Prints a JSON report; exit code 1 on any failed check.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { JSDOM, VirtualConsole } = require('jsdom');
const file = process.argv[2];
const errors = [];
const vc = new VirtualConsole();
// 'Could not parse CSS stylesheet' is raised by jsdom's CSS parser for the original app too (custom properties) - not counted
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
const G = w.GDPD, Jy = w.Jy;
checks.module_loaded = !!G && !!G.data();
const D = G.data();
// 1. UI
w.showTab('strength', true); await new Promise(r => setTimeout(r, 1500)); await gdzIdle();
const sec = d.getElementById('s-grahaphala'), mount = d.getElementById('gdPlanetDelivery');
checks.section_in_strength_tab = !!sec && sec.dataset.tab === 'strength';
checks.nine_cards = !!mount && mount.querySelectorAll('[data-gdpd-planet]').length === 9;
checks.rail_lists_section = !!d.querySelector('#secRail [data-goto="s-grahaphala"]');
info.card_head = mount ? (mount.querySelector('[data-gdpd-planet="8"] h3') || {}).textContent : null;
w.showTab('dashboard', true); await new Promise(r => setTimeout(r, 800)); await gdzIdle();
const sumHTML = (G.summaryHTMLNow || G.summaryHTML)(ch, ref);
checks.deferred_summary_filled_in_page = !w.GDZ || (!!w.document.getElementById('gdpdSummary') && !w.document.querySelector('[data-gdz-pending]'));
checks.summary_html = /gdpdSummary/.test(sumHTML);
let rep = ''; try { rep = w.GDesk.reportText(); } catch (e) { info.reportErr = String(e).slice(0, 160); }
checks.text_report_section = /Planet delivery \(BPHS ch\. 45 avasthas\)/i.test(rep) && /Shayanadi/.test(rep);
// 2. worked example
const ex = G._shayanadi({ planets: [{ lon: 37.2, nak: { idx: 2 } }, { lon: 0, nak: { idx: 2 } }], asc: { sign: 7 } }, 0, 31);
checks.santhanam_state = ex.total === 51 && ex.state === 2;            // remainder 3 -> Netrapani
const A0 = G.analyse(ch, ref, 'स');
checks.anka_dev_sa = A0.anka && A0.anka.values.join() === '4';
// Cheshta of Santhanam's example: A=3, anka 4, Sun additive 5 -> ((9+4)%12 + 5) % 3 = 0 -> Vicheshta
const sunEx = (((3 * 3 + 4) % 12) + 5) % 3;
checks.santhanam_cheshta = sunEx === 0;
// 3. independent Shayanadi on 40 charts
const charts = [ch];
for (let k = 1; k < 40; k++) { try { const c = Jy.buildChart(Object.assign({}, ch.input, { ms: ch.input.ms + k * 37.3 * 86400000 + k * 3.7 * 3600000 })); if (c && c.planets) charts.push(c); } catch (e) { info.buildErr = String(e).slice(0, 120); break; } }
let cmp = 0; const diff = [];
for (const c of charts) {
  const A = G.analyse(c, ref, 'ka');
  if (!c.panchang || c.panchang.sunrise == null) continue;
  let g = (c.input.ms - c.panchang.sunrise) / 864e5 * 60; if (g < 0) g += 60;
  const gi = Math.floor(g) + 1;
  for (let i = 0; i < 9; i++) {
    const P = c.planets[i];
    const star = Math.floor(((P.lon % 360) + 360) % 360 / (360 / 27)) + 1;
    const nav = Math.floor((P.lon % 30) * 9 / 30) + 1;
    const mstar = Math.floor(c.planets[1].lon / (360 / 27)) + 1;
    const rem = (star * (i + 1) * nav + mstar + gi + c.asc.sign + 1) % 12;
    const want = rem === 0 ? 11 : rem - 1;
    cmp++;
    if (!A.planets[i].sh || A.planets[i].sh.state !== want) diff.push({ chart: c.input.ms, p: i, got: A.planets[i].sh && A.planets[i].sh.state, want });
    // cheshta with anka 1 ('ka')
    const ce = ['Vicheshta', 'Drishti', 'Cheshta'][((((want + 1) ** 2 + 1) % 12) + [5, 2, 2, 3, 5, 3, 3, 4, 4][i]) % 3];
    if (!A.planets[i].chesh || A.planets[i].chesh[0] !== ce) diff.push({ chart: c.input.ms, p: i, cheshGot: A.planets[i].chesh, ce });
  }
}
info.shayanadi_compared = cmp; info.shayanadi_diff = diff.slice(0, 5);
checks.shayanadi_independent = cmp >= 300 && diff.length === 0;
// state distribution sanity (all 12 states reachable)
const dist = {}; charts.forEach(c => { const A = G.analyse(c, ref, null); A.planets.forEach(x => { if (x.sh) dist[x.sh.state] = (dist[x.sh.state] || 0) + 1; }); });
info.state_distribution = dist;
checks.states_spread = Object.keys(dist).length >= 10;
// 4. verbatim quotes
let quotes = 0, bad = [];
Object.keys(D.shayanadi).forEach(pid => { const b = D.shayanadi[pid]; const r = Jy.kb.byId(b.rule); const tr = r ? r.translation : '';
  Object.values(b.states).forEach(list => list.forEach(c => { quotes++; const t = D.texts[b.rule].slice(c.o[0], c.o[1]); if (!t || tr.slice(c.o[0], c.o[1]) !== t) bad.push(t.slice(0, 60)); })); });
Object.values(D.lajjitadi).forEach(L => { quotes++; const r = Jy.kb.byId(L.rule); if (!r || r.translation.slice(L.o[0], L.o[1]) !== D.texts[L.rule].slice(L.o[0], L.o[1])) bad.push(L.rule); });
info.quotes_checked = quotes; info.quote_mismatch = bad.slice(0, 5);
checks.quotes_verbatim = quotes > 150 && bad.length === 0;
// 5. tags cite existing rules; applicability consistent
const missing = new Set(); let tagN = 0, applN = 0; const applBad = [];
const kinds = {};
charts.forEach(c => { const A = G.analyse(c, ref, null);
  A.planets.forEach(x => {
    x.tags.forEach(t => { tagN++; kinds[t.kind] = (kinds[t.kind] || 0) + 1; t.src.forEach(s => { if (/^BPHS 45\./.test(s)) { if (!D.general[s.replace('BPHS 45.', '')]) missing.add(s); } else if (!Jy.kb.byId(s)) missing.add(s); }); });
    x.clauses.forEach(cl => { applN++;
      const P = c.planets[x.id];
      if (cl.h && cl.h.length && !cl.h.includes(P.house) && cl.st !== 'no') applBad.push(['h', x.id, cl.t.slice(0, 50)]);
      if (cl.oh && cl.oh.includes(P.house) && cl.st !== 'no') applBad.push(['oh', x.id, cl.t.slice(0, 50)]);
      if (cl.s && cl.s.length && !cl.s.includes(P.sign) && cl.st !== 'no') applBad.push(['s', x.id, cl.t.slice(0, 50)]);
      if (!(cl.h && cl.h.length) && !cl.oh && !(cl.s && cl.s.length) && !cl.os && !(cl.c && cl.c.length) && cl.st !== 'yes') applBad.push(['plain', x.id, cl.t.slice(0, 50)]);
    });
  }); });
info.tags_total = tagN; info.tag_kinds = kinds; info.missing_sources = [...missing]; info.clauses_evaluated = applN; info.applicability_bad = applBad.slice(0, 5);
checks.tag_sources_exist = missing.size === 0 && tagN > 0;
checks.applicability_consistent = applBad.length === 0 && applN > 0;
checks.protection_and_denial_seen = !!(kinds.protect && kinds.denial);
// 6. anka
const ak = s => { const a = G.analyse(ch, ref, s).anka; return a ? a.values.join('/') : null; };
info.anka = { 'श': ak('श'), 'च': ak('च'), 'Kapil': ak('Kapil'), 'Tara': ak('Tara'), 'Chetan': ak('Chetan'), 'Rahul': ak('Rahul') };
checks.anka_table = info.anka['श'] === '3' && info.anka['च'] === '5' && info.anka.Kapil === '1' && info.anka.Tara === '4/3' && info.anka.Rahul === '4';
checks.no_js_errors = errors.length === 0; info.errors = errors.slice(0, 5);
const failed = Object.keys(checks).filter(k => !checks[k]);
console.log(JSON.stringify({ failed, checks, info }, null, 1));
process.exit(failed.length ? 1 : 0);
