// Headless test for the encyclopedia yoga engine (GDYE).
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/gdye_test.mjs <patched.htm>
// 1. the panel renders in Detected Yogas, the Yoga Library is gone from navigation
// 2. independent re-implementation of a few formations (Mahapurusha, Gaja Kesari,
//    Sunapha/Anapha/Duradhara, Kemadruma clause) checked against GDYE on 40 charts
// 3. cross-check with the app's core detector: Pancha Mahapurusha and Gajakesari
// 4. every detected yoga carries strength, cancellation and timing data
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
await new Promise(r => setTimeout(r, 1500));
await w.Jy.kb.ready;
const checks = {}, info = {};
let ch = w.GD_inspect && w.GD_inspect() ? w.GD_inspect().chart : null;
if (!ch) { d.getElementById('f').dispatchEvent(new w.Event('submit', { cancelable: true })); await new Promise(r => setTimeout(r, 2500)); ch = w.GD_inspect().chart; }
checks.chart = !!ch;
const ref = Date.now();
const D = w.GDYE.data();
checks.payload_loaded = !!(D && D.rules && D.rules.length > 250);
info.rules = D && D.rules.length; info.undetectable = D && D.undetectable.length; info.entriesInBook = D && D.entriesInBook;

// 1. UI
w.showTab('predictions', true); await new Promise(r => setTimeout(r, 1500));
const panel = d.getElementById('gdyeEnc');
checks.panel_rendered = !!panel;
checks.old_panel_replaced = !!panel && !/exact-pattern matcher checked/.test(d.getElementById('yogas').textContent);
checks.timeline_still_rendered = !!d.getElementById('gdytTimeline');
checks.core_yogas_still_rendered = /combinations detected by the tool/.test(d.getElementById('yogas').textContent);
const lib = d.getElementById('s-yogas-lib');
checks.yoga_library_hidden = !!lib && lib.hidden && w.getComputedStyle(lib).display === 'none';
const navHits = Array.from(d.querySelectorAll('a,button,[data-sec],[data-target]')).filter(el => /Yoga library|Classical Yoga Reference Library/i.test(el.textContent || '') && !el.closest('#s-yogas-lib'));
info.nav_hits = navHits.map(el => el.outerHTML.slice(0, 200) + ' @ ' + (el.parentElement && (el.parentElement.id || el.parentElement.className)));
checks.yoga_library_not_in_nav = navHits.length === 0;
info.panel_head = panel ? panel.querySelector('p').textContent.replace(/\s+/g, ' ').slice(0, 700) : null;
// filters work
if (panel) {
  const sel = d.getElementById('gdyeLevel'); sel.value = 'maha'; sel.dispatchEvent(new w.Event('change'));
  const vis = Array.from(panel.querySelectorAll('[data-gdye-part]')).filter(x => x.style.display !== 'none');
  checks.filter_level = vis.every(x => x.dataset.gdyeLevel === 'maha');
  sel.value = ''; sel.dispatchEvent(new w.Event('change'));
}

// 2. independent re-implementation on many charts
const Jy = w.Jy, KEN = [1, 4, 7, 10];
const S = w.GDYE.scan(ch, ref);
const ids = s => new Set(s.detected.map(x => x.r.id));
const OWNX = { 2: [0, 7, 9], 3: [2, 5], 4: [8, 11, 3], 5: [1, 6, 11], 6: [9, 10, 6] };
const mine = c => {
  const out = new Set(), P = c.planets, asc = c.asc.sign, hs = p => ((P[p].sign - asc + 12) % 12) + 1, fm = p => ((P[p].sign - P[1].sign + 12) % 12) + 1;
  [[2, 'ENC-0001'], [3, 'ENC-0002'], [4, 'ENC-0003'], [5, 'ENC-0004'], [6, 'ENC-0005']].forEach(([p, id]) => {
    if (['own', 'moola', 'exalted'].includes(P[p].dignity.key) && KEN.includes(hs(p))) out.add(id);
  });
  if (KEN.includes(fm(4))) out.add('ENC-0011');
  const sev = [0, 2, 3, 4, 5, 6];
  if (sev.filter(p => p !== 0).some(p => fm(p) === 2)) out.add('ENC-0018');
  if (sev.filter(p => p !== 0).some(p => fm(p) === 12)) out.add('ENC-0019');
  if (sev.some(p => fm(p) === 2) && sev.some(p => fm(p) === 12)) out.add('ENC-0020');
  return out;
};
const want = ['ENC-0001', 'ENC-0002', 'ENC-0003', 'ENC-0004', 'ENC-0005', 'ENC-0011', 'ENC-0018', 'ENC-0019', 'ENC-0020'];
let n = 0, diff = [];
const charts = [ch];
for (let k = 1; k < 40; k++) {
  try { const c = Jy.buildChart(Object.assign({}, ch.input, { ms: ch.input.ms + k * 37.3 * 86400000 + k * 3.7 * 3600000 })); if (c && c.planets) charts.push(c); } catch (e) { info.buildErr = String(e).slice(0, 120); break; }
}
for (const c of charts) {
  if (!c.yogas) c.yogas = [];
  const g = ids(w.GDYE.scan(c, ref)), m = mine(c); n++;
  want.forEach(id => { if (g.has(id) !== m.has(id)) diff.push(`${id}@chart${n}: gdye=${g.has(id)} independent=${m.has(id)}`); });
}
checks.independent_reimplementation_agrees = diff.length === 0 && n >= 10;
info.charts_compared = n; info.disagreements = diff.slice(0, 10);

// 3. cross-check with the app's own core detector on the start-up chart
const core = (ch.yogas || []).map(y => y.name);
const pairs = [['Ruchaka Yoga', 'ENC-0001'], ['Bhadra Yoga', 'ENC-0002'], ['Hamsa Yoga', 'ENC-0003'], ['Malavya Yoga', 'ENC-0004'], ['Sasa Yoga', 'ENC-0005'], ['Gajakesari Yoga', 'ENC-0011'], ['Sunapha Yoga', 'ENC-0018'], ['Anapha Yoga', 'ENC-0019'], ['Durudhara Yoga', 'ENC-0020']];
const g0 = ids(S);
info.core_vs_gdye = pairs.map(([nm, id]) => `${nm}: core=${core.includes(nm)} gdye=${g0.has(id)}`);
checks.mahapurusha_and_gajakesari_agree_with_core = pairs.slice(0, 6).every(([nm, id]) => core.includes(nm) === g0.has(id));

// 4. completeness of each detected record
checks.every_detection_has_strength_cancel_timing = S.detected.length > 0 && S.detected.every(x => x.level && Array.isArray(x.held) && x.held[0] === 1 && x.timing && Array.isArray(x.cLines) && Array.isArray(x.general));
info.detected = S.detected.map(x => `${x.r.id} ${x.r.name} [${x.level}${x.cancelled ? ', cancel' : ''}${x.general.length ? ', weakened' : ''}] D${x.held.join('/D')} · ${x.forming.map(p => w.Jy.PL[p]).join('+') || 'pattern'}${x.timing.now && (x.timing.now.mdIn || x.timing.now.adIn) ? ' · ACTIVE' : ''}`);
info.legacy_matches = (() => { try { return w.eval('typeof encyclopediaYogaScan') === 'function' ? w.eval('encyclopediaYogaScan')(ch).matches.map(r => r.ruleId) : 'not global'; } catch (e) { return String(e).slice(0, 80); } })();
info.timing_counts = { mdWindows: S.detected.reduce((s, x) => s + ((x.timing.mds || []).length), 0), strongWindows: S.detected.reduce((s, x) => s + ((x.timing.both || []).length), 0) };
// 4. visible everywhere the app lists yogas (migration 0004)
{
  const y = d.getElementById('yogas');
  // migration 0008 places the one-line yoga-ranking card (#gdrkYogas) above it; the encyclopedia panel stays
  // first among the yoga lists
  const kids = [...y.children].filter(e => e.id !== 'gdrkYogas');
  info.yogas_children_head = [...y.children].slice(0, 3).map(e => e.id || e.className);
  checks.encyclopedia_panel_first_in_yogas = !!kids[0] && kids[0].id === 'gdyeEnc';
  const sm = d.getElementById('gdyeSummary');
  const pills = sm ? sm.querySelectorAll('[data-goto="s-yogas"]') : [];
  checks.summary_shows_encyclopedia_yogas = !!sm && d.getElementById('summary').contains(sm) && pills.length > 0;
  info.summary_pills = Array.from(pills).map(p => p.textContent);
  const byName = new Map(S.detected.map(x => [x.r.name, x]));
  checks.summary_tags_match_scan = pills.length > 0 && Array.from(pills).every(p => {
    const x = byName.get(p.textContent.split(' · ')[0]); if (!x || x.cancelled) return false;
    return /weakened/.test(p.textContent) === x.general.length > 0 && p.classList.contains(x.tone === 'bad' ? 'bad' : 'good');
  });
  checks.gajakesari_is_favourable = S.detected.filter(x => /Gaja Kesari Yoga|Harsha Yoga/.test(x.r.name)).every(x => x.tone === 'good');
  const dash = d.getElementById('dashsec');
  checks.dashboard_chip = !!dash && /Encyclopedia yogas/.test(dash.textContent) && dash.textContent.includes(String(S.detected.length));
  const rep = w.GDesk.reportText();
  checks.report_lists_encyclopedia_yogas = /Encyclopedia yogas \(automatic detection\)/i.test(rep) && S.detected.every(x => rep.includes(x.r.name));
  w.showTab('predictions', true); await new Promise(r => setTimeout(r, 800));
  const chip = d.querySelector('#predict [data-goto="s-yogas"]');
  checks.predictions_chip_bar_has_encyclopedia_yogas = !!chip && /Encyclopedia yogas/.test(chip.textContent);
  // click a summary pill from another tab -> lands on the Yogas section
  w.showTab('chart', true); await new Promise(r => setTimeout(r, 800));
  const p0 = d.querySelector('#gdyeSummary [data-goto="s-yogas"]');
  if (p0) { p0.click(); await new Promise(r => setTimeout(r, 1200)); }
  const ys = d.getElementById('s-yogas');
  checks.summary_pill_navigates_to_yogas = !!p0 && d.body.dataset.tab === 'predictions' && ys.classList.contains('secshow');
  info.after_click = { tab: d.body.dataset.tab, shown: (d.querySelector('section.secshow[data-tab="predictions"]') || {}).id };
}
// 5. range members and the 3,412-number index
{
  const R = id => D.rules.find(r => r.id === id);
  // the Planet-in-2nd range: every printed comma alternative is its own member with ONE sign (was one impossible AND)
  const m2 = D.rules.filter(r => r.id.startsWith('ENC-0704-0725.'));
  checks.planet_in_2nd_members_split = m2.length >= 6 && m2.every(r => (JSON.stringify(r.c).match(/"t":"inS"/g) || []).length === 1);
  // independent re-implementation of member conditions on the 40 charts
  const hs = (c, p) => ((c.planets[p].sign - c.asc.sign + 12) % 12) + 1;
  const asp = { 2: [4, 7, 8], 4: [5, 7, 9], 6: [3, 7, 10], 7: [5, 7, 9], 8: [5, 7, 9] };
  const aspects12 = (c, p) => (asp[p] || [7]).some(k => (c.planets[p].sign + k - 1) % 12 === (c.asc.sign + 11) % 12);
  const lord = (c, h) => [2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 6, 4][(c.asc.sign + h - 1) % 12];
  const want2 = c => {
    const out = new Set();
    [2, 3, 4, 5, 6, 7, 9, 10, 11].forEach((h, i) => { if (hs(c, 0) === h) out.add('ENC-2611-2650.' + (i + 1)); });
    [3, 4, 5, 6, 7, 8, 9, 10, 11, 12].forEach((h, i) => { if (hs(c, 4) === h) out.add('ENC-2711-2750.' + (i + 2)); });
    let k = 0; for (let a = 0; a < 7; a++) for (let b = a + 1; b < 7; b++) { k++; if (c.planets[a].sign === c.planets[b].sign && [2, 11].includes(hs(c, a))) out.add('ENC-0461-0470.' + k); }
    const n12 = [0, 1, 2, 3, 4, 5, 6, 7, 8].filter(p => hs(c, p) === 12).length;
    [1155, 1156, 1157, 1158, 1159].forEach((id, i) => { if (n12 === i + 1) out.add('ENC-' + id); });
    const na = [0, 1, 2, 3, 4, 5, 6, 7, 8].filter(p => aspects12(c, p)).length;
    [6, 7, 8, 9].forEach((x, i) => { if (na === x) out.add('ENC-1160-1170.' + (i + 1)); });
    [[1, 5], [1, 9], [5, 9]].forEach(([a, b], i) => { const la = lord(c, a), lb = lord(c, b); if (la !== lb && [2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 6, 4][c.planets[la].sign] === lb && [2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 6, 4][c.planets[lb].sign] === la) out.add('ENC-0170-0190.' + (i + 1)); });
    return out;
  };
  const ids2 = D.rules.map(r => r.id).filter(id => /^ENC-(2611-2650|2711-2750)\.([1-9]|1[01])$/.test(id) && !/2711-2750\.1$/.test(id) || /^ENC-0461-0470\./.test(id) || /^ENC-115[5-9]$/.test(id) || /^ENC-1160-1170\./.test(id) || /^ENC-0170-0190\.[123]$/.test(id));
  const diff2 = []; let nc = 0;
  for (const c of charts) {
    const g = ids(w.GDYE.scan(c, ref)), m = want2(c); nc++;
    ids2.forEach(id => { if (g.has(id) !== m.has(id)) diff2.push(`${id}@chart${nc}: gdye=${g.has(id)} independent=${m.has(id)}`); });
  }
  checks.range_members_agree_with_independent_check = diff2.length === 0 && ids2.length >= 50;
  info.range_member_rules = D.rules.filter(r => r.basis === 'range-member').length;
  info.member_ids_compared = ids2.length; info.member_disagreements = diff2.slice(0, 10);
  // a planet owning both houses is not a "conjunction of the two lords"
  checks.same_planet_lords_not_a_conjunction = w.GDYE._ev({ t: 'conj', s: { lords: [5, 10] } }, Object.assign({}, ch, { asc: Object.assign({}, ch.asc, { sign: 3 }) }), 1) === false;
  // every number 1..3412 has a row in the index; lookup by number and by name
  const cov = new Set(); (D.index || []).forEach(r => { for (let n = r[0]; n <= r[1]; n++) cov.add(n); });
  checks.index_covers_all_3412_numbers = cov.size === 3412 && Math.min(...cov) === 1 && Math.max(...cov) === 3412;
  const l1 = w.GDYE.lookup(ch, ref, '2625'), l2 = w.GDYE.lookup(ch, ref, 'gaja kesari');
  checks.lookup_by_number_and_name = l1.some(r => r.n <= 2625 && r.to >= 2625) && l2.some(r => r.n === 11);
  info.lookup_2625 = l1.map(r => `${r.n}-${r.to} ${r.name} ${r.st}`);
  checks.index_block_rendered = !!d.getElementById('gdyeIndex') && /All 3412 numbers/.test(d.getElementById('gdyeIndex').textContent);
}
info.js_errors = errors.slice(0, 5);
checks.no_js_errors = errors.length === 0;
const ok = Object.values(checks).every(Boolean);
console.log(JSON.stringify({ ok, checks, info }, null, 1));
process.exit(ok ? 0 : 1);
