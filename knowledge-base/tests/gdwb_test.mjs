// Headless test for the web rule library (GDWB).
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/gdwb_test.mjs <patched.htm>
// 1. UI: separate section after the web-sourced rules (rail + chip bar), cards with the four parts,
//    search filter works, summary + text report carry it
// 2. payload integrity: every rule cites a registered source (licence, commit), has a reference, text and
//    a valid condition function; no rule without a condition
// 3. independent formation check on 60 charts. The evaluator here is written from the SOURCE conditions,
//    not from the compiled functions: a fresh YDL interpreter for saravali9 rules, a fresh interpreter for
//    the NakshatraVerse rule JSON, and regex readers for the table-key conditions of VedAstro / VedicJyotish
//    / PyJHora. It reads positions straight from the chart object.
// 4. strength: "Strong"/"Maha" re-derived with the same independent evaluator on the Navamsa
// 5. timing: dasha windows re-derived from ch.vim + Jy.subPeriods; transit and tarabala windows checked
//    with Jy.sidLon at their midpoints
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
const G = w.GDWB, Jy = w.Jy;
checks.module_loaded = !!G && !!G.data();
const D = G.data();
// ---------------------------------------------------------------- 1. UI
w.showTab('predictions', true); await new Promise(r => setTimeout(r, 2500)); await gdzIdle();
const sec = d.getElementById('s-webbulk'), mount = d.getElementById('gdWebBulk');
checks.section_in_predictions_tab = !!sec && sec.dataset.tab === 'predictions';
checks.section_after_web_rules = !!sec && sec.previousElementSibling && sec.previousElementSibling.id === 's-webrules';
checks.rail_lists_section = !!d.querySelector('#secRail [data-goto="s-webbulk"]');
checks.chip_bar = !!d.querySelector('.chips [data-goto="s-webbulk"]');
const cards = mount ? [...mount.querySelectorAll('[data-gdwb-rule]')] : [];
info.cards_first_page = cards.length;
checks.cards_rendered = cards.length >= 10;
checks.card_has_four_parts = cards.length > 0 && cards.every(c => { const t = c.textContent; return /Rule reference/.test(t) && /Strength/.test(t) && /Cancellations/.test(t) && /Delivery timeframe/.test(t); });
checks.source_links_pinned = cards.length > 0 && [...mount.querySelectorAll('[data-gdwb-rule] a[href^="https://github.com/"]')].every(a => /\/blob\/[0-9a-f]{7,}\//.test(a.href));
const q = mount && mount.querySelector('#gdwbQ');
if (q) {
  const before = mount.querySelector('#gdwbCount').textContent;
  q.value = 'Saturn'; q.dispatchEvent(new w.Event('input'));
  const after = mount.querySelector('#gdwbCount').textContent;
  const shown = [...mount.querySelectorAll('[data-gdwb-rule]')];
  checks.search_filter = before !== after && shown.length > 0 && shown.every(c => /saturn/i.test(c.textContent));
  info.search = { before, after };
  const k = mount.querySelector('#gdwbKind'); q.value = ''; q.dispatchEvent(new w.Event('input'));
  k.value = 'd'; k.dispatchEvent(new w.Event('change'));
  checks.kind_filter = [...mount.querySelectorAll('[data-gdwb-rule]')].every(c => c.dataset.gdwbKind === 'd');
  k.value = ''; k.dispatchEvent(new w.Event('change'));
} else checks.search_filter = false;
const sumHTML = (G.summaryHTMLNow || G.summaryHTML)(ch, ref);
checks.summary_html = /gdwbSummary/.test(sumHTML);
w.showTab('dashboard', true); await new Promise(r => setTimeout(r, 1500)); await gdzIdle();
checks.deferred_summary_filled_in_page = !w.GDZ || (!!w.document.getElementById('gdwbSummary') && !w.document.querySelector('[data-gdz-pending]'));
let rep = ''; try { rep = w.GDesk.reportText(); } catch (e) { info.reportErr = String(e).slice(0, 160); }
checks.text_report_section = /Web rule library \(open-source rule databases\)/i.test(rep);
info.report_excerpt = rep.slice(rep.indexOf('Web rule library'), rep.indexOf('Web rule library') + 700);
// ---------------------------------------------------------------- 2. payload integrity
const bad = [];
const ids = new Set();
D.rules.forEach(r => {
  const S = D.sources[r.src];
  if (!S || !S.license || !S.url) bad.push(r.id + ': source');
  if (ids.has(r.id)) bad.push(r.id + ': duplicate id'); ids.add(r.id);
  if (!r.ref || !String(r.text || '').trim() || !r.cond) bad.push(r.id + ': ref/text/cond');
  if (r.kind === 'n' && typeof D.fx[r.f] !== 'function') bad.push(r.id + ': fx');
  if (r.kind === 'd' && !(r.md != null || r.dx != null)) bad.push(r.id + ': dasha lord');
  if (r.kind === 'g' && !(r.gp >= 0 && r.gh >= 1 && r.gh <= 12)) bad.push(r.id + ': gochara');
  if (r.kind === 'b' && !(r.bp >= 0 && r.bn >= 0 && r.bn <= 8)) bad.push(r.id + ': bindu');
  if (r.kind === 't' && !(r.tn >= 1 && r.tn <= 9)) bad.push(r.id + ': tara');
});
checks.payload_integrity = bad.length === 0;
info.payload = { rules: D.rules.length, fx: D.fx.length, sources: Object.keys(D.sources), bad: bad.slice(0, 8), stats: D.stats.by_source };
checks.every_source_pinned = Object.values(D.sources).every(s => s.commit || /pypi/.test(s.url));
// ---------------------------------------------------------------- 3. independent evaluator
const PL = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SG = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const NAKY = ['Aswini', 'Bharani', 'Krittika', 'Rohini', 'Mrigasira', 'Arudra', 'Punarvasu', 'Pushyami', 'Aslesha', 'Makha', 'PurvaPhalguni', 'UttaraPhalguni', 'Hashta', 'Chitta', 'Swati', 'Vishakha', 'Anuradha', 'Jeshta', 'Moola', 'PurvaShadha', 'UttaraShadha', 'Sravana', 'Dhanishta', 'Satabishak', 'PurvaBhadra', 'UttaraBhadra', 'Revati'];
const UPAN = { Dhuma: 'Dhuma', Vyatipata: 'Vyatipata', Parivesha: 'Parivesha', Indrachapa: 'Indrachapa', Chapa: 'Indrachapa', Upaketu: 'Upaketu', Gulika: 'Gulika', Mandi: 'Mandi', Yamaghantaka: 'Yama Ghantaka' };
// positions object: sign per name; from D1 (with upagrahas) or a varga
function posD1(c) {
  const P = {}; c.planets.forEach((p, i) => { if (i < 9) P[PL[i]] = p.sign; }); P.Ascendant = c.asc.sign; P.Lagna = c.asc.sign;
  ((c.special && c.special.upagrahas) || []).forEach(u => { Object.entries(UPAN).forEach(([k, v]) => { if (u.name === v) P[k] = u.sign; }); });
  return { P, lon: i => c.planets[i].lon, ascLon: c.asc.lon, ch: c };
}
function posV(c, n) { const v = c.vargas[n]; const P = {}; v.planets.forEach((x, i) => { if (i < 9) P[PL[i]] = typeof x === 'number' ? x : x.sign; }); P.Ascendant = v.asc; P.Lagna = v.asc; return { P, ch: c, varga: n }; }
const house = (X, name) => ((X.P[name] - X.P.Ascendant + 12) % 12) + 1;
const MALE = ['Sun', 'Mars', 'Saturn', 'Rahu', 'Ketu'];
function benefic(X, name) {
  if (name === 'Jupiter' || name === 'Venus') return true;
  const waxing = ((X.ch.planets[1].lon - X.ch.planets[0].lon + 360) % 360) < 180;
  if (name === 'Moon') return waxing;
  if (name === 'Mercury') return !MALE.some(m => X.P[m] === X.P.Mercury) && !(X.P.Moon === X.P.Mercury && !waxing);
  return false;
}
// --- YDL: tokenizer + recursive-descent parser (independent of web_bulk.py's translator)
function ydlEval(src, X) {
  const T = src.replace(/^\s*return\s+/, '').replace(/;\s*$/, '').match(/\d+|[A-Za-z_]\w*|==|!=|>=|<=|[()+%<>,*\-]/g);
  let i = 0;
  const peek = () => T[i], next = () => T[i++];
  const atomVal = t => {
    if (/^\d+$/.test(t)) return +t;
    if (X.P[t] !== undefined || PL.includes(t) || t === 'Ascendant' || UPAN[t]) return { body: t };
    if (SG.includes(t)) return SG.indexOf(t);
    let m = /^(?:House|HOUSE|h)(\d+)$/.exec(t); if (m) return +m[1] - 1;
    if (NAKY.includes(t)) return NAKY.indexOf(t);
    throw new Error('unknown ' + t);
  };
  const sign = b => { if (typeof b === 'number') b = { body: PL[b] }; const v = X.P[b.body]; if (v === undefined) throw new Error('no position ' + b.body); return v; };
  const bh = b => (sign(b) - X.P.Ascendant + 12) % 12;
  const F = {
    getRasi: a => sign(a[0]), getBhava: a => bh(a[0]), getLordOfSign: a => PL.indexOf(['Mars', 'Venus', 'Mercury', 'Moon', 'Sun', 'Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Saturn', 'Jupiter'][a[0]]),
    getLordOfHouse: a => PL.indexOf(['Mars', 'Venus', 'Mercury', 'Moon', 'Sun', 'Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Saturn', 'Jupiter'][(X.P.Ascendant + a[0]) % 12]),
    isPlanetInHouse: a => bh(a[0]) === a[1],
    isGrahaDrishti: a => { const f = a[0].body, dd = (sign(a[1]) - sign(a[0]) + 12) % 12; return dd === 6 || (f === 'Mars' && [3, 7].includes(dd)) || (f === 'Jupiter' && [4, 8].includes(dd)) || (f === 'Saturn' && [2, 9].includes(dd)); },
    countPlanetsInHouse: a => PL.slice(0, 7).filter(p => (X.P[p] - X.P.Ascendant + 12) % 12 === a[0]).length,
    countNumberOfOccupiedSigns: () => new Set(PL.slice(0, 7).map(p => X.P[p])).size,
    isRelativeHouseOccupiedBy: a => a.slice(2).some(b => sign(b) === (sign(a[0]) + a[1]) % 12),
    isPlanetInKendra: a => bh(a[0]) % 3 === 0, isPlanetInPanaphara: a => bh(a[0]) % 3 === 1, isPlanetInApoklima: a => bh(a[0]) % 3 === 2,
    isPlanetInMovableRasi: a => sign(a[0]) % 3 === 0, isPlanetInFixedRasi: a => sign(a[0]) % 3 === 1, isPlanetInDualRasi: a => sign(a[0]) % 3 === 2,
    isBenefic: a => benefic(X, a[0].body),
    getNakshatra: a => { const n = a[0].body; const lon = n === 'Ascendant' ? X.ascLon : X.lon(PL.indexOf(n)); return Math.floor(((lon % 360) + 360) % 360 * 27 / 360) % 27; },
  };
  const val = v => (v && v.body) ? PL.indexOf(v.body) : v;   // a bare planet in arithmetic = its index (lords are compared to planets)
  function primary() {
    const t = next();
    if (t === '(') { const v = orE(); if (next() !== ')') throw new Error(')'); return v; }
    if (t === 'not' || t === 'NOT') return !primary();
    if (t === '-') return -val(primary());
    if (F[t]) { if (next() !== '(') throw new Error('('); const args = []; if (peek() !== ')') { do { args.push(addE(true)); } while (peek() === ',' && next()); } next(); return F[t](args); }
    return atomVal(t);
  }
  function mulE(raw) { let v = primary(); while (peek() === '%' || peek() === '*') { const o = next(), b = val(primary()); v = o === '%' ? val(v) % b : val(v) * b; } return v; }
  function addE(raw) { let v = mulE(raw); while (peek() === '+' || peek() === '-') { const o = next(), b = val(mulE()); v = o === '+' ? val(v) + b : val(v) - b; } return v; }
  function cmpE() { const a = addE(); const o = peek(); if (['==', '!=', '>=', '<=', '<', '>'].includes(o)) { next(); const b = val(addE()); const x = val(a); return o === '==' ? x === b : o === '!=' ? x !== b : o === '>=' ? x >= b : o === '<=' ? x <= b : o === '<' ? x < b : x > b; } return a; }
  function notE() { if (peek() === 'not' || peek() === 'NOT') { next(); return !notE(); } return cmpE(); }
  function andE() { let v = notE(); while (peek() === 'and' || peek() === 'AND') { next(); const b = notE(); v = !!v && !!b; } return v; }
  function orE() { let v = andE(); while (peek() === 'or' || peek() === 'OR') { next(); const b = andE(); v = !!v || !!b; } return v; }
  const r = orE(); if (i !== T.length) throw new Error('trailing ' + T.slice(i).join(' '));
  return !!r;
}
// --- NakshatraVerse rule JSON
const OWN = { Sun: [4], Moon: [3], Mars: [0, 7], Mercury: [2, 5], Jupiter: [8, 11], Venus: [1, 6], Saturn: [9, 10] };
const EXA = { Sun: 0, Moon: 1, Mars: 9, Mercury: 5, Jupiter: 3, Venus: 11, Saturn: 6 };
const LORD = s => ['Mars', 'Venus', 'Mercury', 'Moon', 'Sun', 'Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Saturn', 'Jupiter'][s];
// NakshatraVerse backend/rules/houses.json houseGroups and backend/services/rules/ruleEngine.js operator semantics
const GRP = { kendra: [1, 4, 7, 10], trikona: [1, 5, 9], dusthana: [6, 8, 12], upachaya: [3, 6, 10, 11], manglikHouses: [1, 2, 4, 7, 8, 12], kendraTrikona: [1, 4, 5, 7, 9, 10], dusthanaOthers: [6, 8, 12] };
function nvEval(c, X) {
  const hs = c.houses || GRP[c.houseGroup];
  if (c.houseGroup && !hs) throw new Error('group ' + c.houseGroup);
  switch (c.operator) {
    case 'not': return !nvEval(c.condition, X);
    case 'anyOf': return c.conditions.some(x => nvEval(x, X));
    case 'allOf': return c.conditions.every(x => nvEval(x, X));
    case 'houseIn': return hs.includes(house(X, c.planet));
    case 'inOwnSign': return (OWN[c.planet] || []).includes(X.P[c.planet]);
    case 'inExaltation': return EXA[c.planet] === X.P[c.planet];
    case 'inDebilitation': return EXA[c.planet] !== undefined && (EXA[c.planet] + 6) % 12 === X.P[c.planet];
    case 'sameHouse': return X.P[c.planetA] === X.P[c.planetB];
    case 'houseDistanceFromIn': return (hs || c.distances).includes(((X.P[c.planet] - X.P[c.fromPlanet || c.from] + 12) % 12) + 1);
    case 'mutualSignExchange': return LORD(X.P[c.planetA]) === c.planetB && LORD(X.P[c.planetB]) === c.planetA;
    case 'conjunctAll': return c.planets.every(p => X.P[p] === X.P[c.planets[0]]);
    case 'dispositorInHouseGroup': return hs.includes(house(X, LORD(X.P[c.planet])));
    case 'houseLordInHouses': { const lh = house(X, LORD((X.P.Ascendant + c.house - 1) % 12)); return hs.includes(lh) && lh !== c.house; }
  }
  throw new Error('nv op ' + c.operator);
}
// --- table-key conditions (VedAstro / VedicJyotish / PyJHora): read the condition sentence
const NUM = '(\\d+)(?:st|nd|rd|th)';
const UPA_RX = '(Dhuma|Vyatipata|Parivesha|Indrachapa|Upaketu|Gulika|Mandi|Yamaghantaka)';
const TABLE = [
  [new RegExp(`^(\\w+) ascendant, (\\w+) in the ${NUM} house \\(in (\\w+)\\)$`), (m, X) => X.P.Ascendant === SG.indexOf(m[1]) && house(X, m[2]) === +m[3] && X.P[m[2]] === SG.indexOf(m[4])],
  [/^Janma rasi \((\w+) sign\) (\w+) /, (m, X) => X.P[m[1]] === SG.indexOf(m[2])],
  [new RegExp(`^(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) in the ${NUM} house( from Lagna)?`), (m, X) => house(X, m[1]) === +m[2]],
  [new RegExp(`^${UPA_RX} in the ${NUM} house$`), (m, X) => X.P[m[1]] !== undefined && house(X, m[1]) === +m[2]],
  [new RegExp(`^Lord of the ${NUM} house (?:in|occupies) the ${NUM} house`), (m, X) => house(X, LORD((X.P.Ascendant + +m[1] - 1) % 12)) === +m[2]],
  [/^(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) in (\w+)$/, (m, X) => X.P[m[1]] === SG.indexOf(m[2])],
  [/^(\w+) rising \(Lagna in \w+\)$/, (m, X) => X.P.Ascendant === SG.indexOf(m[1])],
  [new RegExp(`^The ${NUM} house falls in (\\w+)$`), (m, X) => (X.P.Ascendant + +m[1] - 1) % 12 === SG.indexOf(m[2])],
  [/^Lagna in (\w+)$/, (m, X) => X.P.Ascendant === SG.indexOf(m[1])],
  [/^Moon in (\w+) nakshatra$/, (m, X) => { const N = ['Aswini', 'Bharani', 'Krittika', 'Rohini', 'Mrigashira', 'Ardra', 'Punarvasu', 'Pushya', 'Ashlesha', 'Magha', 'PurvaPhalguni', 'UttaraPhalguni', 'Hasta', 'Chitra', 'Swati', 'Vishakha', 'Anuradha', 'Jyeshtha', 'Mula', 'PurvaShadha', 'UttaraShadha', 'Sravana', 'Dhanishta', 'Shatabhisha', 'PurvaBhadra', 'UttaraBhadra', 'Revati'];
    return N.indexOf(m[1]) === Math.floor(((X.lon(1) % 360) + 360) % 360 * 27 / 360) % 27; }],
  [/^Mandi or Gulika in the same sign as (\w+)$/, (m, X) => X.P.Mandi === X.P[m[1]] || X.P.Gulika === X.P[m[1]]],
  [new RegExp(`^All seven planets \\(Sun to Saturn\\) in seven consecutive houses starting from the ${NUM} house$`), (m, X) => { const H = PL.slice(0, 7).map(p => (house(X, p) - +m[1] + 12) % 12); return H.every(h => h < 7) && new Set(H).size === 7; }],
];
// a few well-known VedAstro entries whose conditions were hand-encoded from their ConditionDescription: re-written here
const hs = (X, p, from) => ((X.P[p] - X.P[from] + 12) % 12) + 1;
const FIVE = ['Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn'];
const KEN = [1, 4, 7, 10];
const mahapurusha = (p, own) => (X => KEN.includes(house(X, p)) && (own.includes(X.P[p]) || EXA[p] === X.P[p]));
const VA_INDEP = {
  'Gajakesari Yoga': X => KEN.includes(hs(X, 'Jupiter', 'Moon')),
  'Sunapha Yoga': X => FIVE.some(p => hs(X, p, 'Moon') === 2),
  'Anapha Yoga': X => FIVE.some(p => hs(X, p, 'Moon') === 12),
  'Dhurdhura Yoga': X => FIVE.some(p => hs(X, p, 'Moon') === 2) && FIVE.some(p => hs(X, p, 'Moon') === 12),
  'Kemadruma Yoga': X => !FIVE.some(p => [2, 12].includes(hs(X, p, 'Moon'))),
  'Chandra Mangala Yoga': X => X.P.Mars === X.P.Moon,
  'Chatussagara Yoga': X => KEN.every(h => PL.slice(0, 7).some(p => house(X, p) === h)),
  'Sakata Yoga': X => [6, 8, 12].includes(hs(X, 'Moon', 'Jupiter')),
  'Vesi Yoga': X => FIVE.some(p => hs(X, p, 'Sun') === 2),
  'Vasi Yoga': X => FIVE.some(p => hs(X, p, 'Sun') === 12),
  'Obhayachari Yoga': X => FIVE.some(p => hs(X, p, 'Sun') === 2) && FIVE.some(p => hs(X, p, 'Sun') === 12),
  'Hamsa Yoga': mahapurusha('Jupiter', OWN.Jupiter), 'Malavya Yoga': mahapurusha('Venus', OWN.Venus), 'Sasa Yoga': mahapurusha('Saturn', OWN.Saturn),
  'Ruchaka Yoga': mahapurusha('Mars', OWN.Mars), 'Bhadra Yoga': mahapurusha('Mercury', OWN.Mercury),
  'Budha Aditya Yoga': X => X.P.Mercury === X.P.Sun,
  'Rajalakshana Yoga': X => ['Jupiter', 'Venus', 'Mercury', 'Moon'].every(p => KEN.includes(house(X, p))),
  'Saturn In7th': X => house(X, 'Saturn') === 7, 'Mars Venus In7th': X => house(X, 'Mars') === 7 && house(X, 'Venus') === 7,
  'Mercury Or Jupiter In7th': X => house(X, 'Mercury') === 7 || house(X, 'Jupiter') === 7,
  'Chapa Yoga': X => { const L = h => LORD((X.P.Ascendant + h - 1) % 12); return EXA[L(1)] === X.P[L(1)] && house(X, L(4)) === 10 && house(X, L(10)) === 4; },
};
function indep(r, X) {
  if (r.src === 'VA' && VA_INDEP[r.name] && X.varga == null) return VA_INDEP[r.name](X);
  if (r.src === 'SV9' && /^YDL: /.test(r.cond)) {
    if (/Source defect corrected/.test(r.note || '')) {   // the corrected Durudhura rules: read the rule name instead of the defective YDL
      const m = /caused by (\w+) and (\w+)$/.exec(r.name), a = m[1], b = m[2];
      const fa = ((X.P[a] - X.P.Moon + 12) % 12) + 1, fb = ((X.P[b] - X.P.Moon + 12) % 12) + 1;
      return (fa === 2 && fb === 12) || (fa === 12 && fb === 2);
    }
    return ydlEval(r.cond.slice(5), X);
  }
  if (r.src === 'NV' && /^Rule JSON: /.test(r.cond)) return JSON.parse(r.cond.slice(11)).every(c => nvEval(c, X));
  for (const [rx, f] of TABLE) { const m = rx.exec(r.cond); if (m) return f(m, X); }
  return undefined;
}
const charts = [ch];
for (let k = 1; k < 60; k++) { try { const c = Jy.buildChart(Object.assign({}, ch.input, { ms: ch.input.ms + k * 53.7 * 86400000 + k * 5.3 * 3600000 })); if (c && c.planets) charts.push(c); } catch (e) { info.buildErr = String(e).slice(0, 120); break; } }
info.charts = charts.length;
const natal = D.rules.filter(r => r.kind === 'n');
let tested = 0, agree = 0, formedSeen = 0, untested = new Set(), indepErr = [];
const mism = [];
let stTested = 0, stAgree = 0; const stMism = [];
const allFx = new Set();
for (const c of charts) {
  const A = G.analyse(c, ref);
  const formed = new Map(A.items.filter(i => i.r.kind === 'n').map(i => [i.r.id, i]));
  const X = posD1(c), X9 = posV(c, 9);
  for (const r of natal) {
    let v; try { v = indep(r, X); } catch (e) { indepErr.push(r.id + ': ' + String(e.message).slice(0, 60)); continue; }
    if (v === undefined) { untested.add(r.id); continue; }
    tested++; if (v) formedSeen++;
    if (v === formed.has(r.id)) agree++; else if (mism.length < 12) mism.push({ id: r.id, cond: r.cond.slice(0, 120), indep: v, module: formed.has(r.id), chart: c.input.ms });
    // strength: Strong/Maha iff the same condition holds in D9 (for varga-portable rules)
    if (v && r.vp && formed.has(r.id) && !/Source defect/.test(r.note || '')) {
      let v9; try { v9 = indep(r, X9); } catch (e) { v9 = undefined; }
      if (v9 !== undefined) { stTested++; const lv = formed.get(r.id).st.level; if ((lv === 'strong' || lv === 'maha') === v9) stAgree++; else if (stMism.length < 8) stMism.push({ id: r.id, lv, v9 }); }
    }
  }
}
info.formation = { tested, agree, formed_in_tests: formedSeen, untested_rules: untested.size, untested_sample: [...untested].slice(0, 6), mismatches: mism, evaluator_errors: [...new Set(indepErr)].slice(0, 8), evaluator_error_count: indepErr.length };
checks.formation_independent = tested > 150000 && agree === tested && indepErr.length === 0;
checks.untested_rules_are_hand_encoded_vedastro = untested.size <= 80 && [...untested].every(id => /^VA-/.test(id));
info.untested_ids = [...untested];
info.strength = { tested: stTested, agree: stAgree, mismatches: stMism };
checks.strength_navamsa = stTested > 300 && stAgree === stTested;
// ---------------------------------------------------------------- 5. timing
{
  const A = G.analyse(ch, ref);
  const rows = []; ch.vim.mds.forEach(m => { const ads = Jy.subPeriods(ch.vim.seq, m.lord, m.start, m.end - m.start) || []; rows.push({ m, ads }); });
  let dT = 0, dOk = 0; const dBad = [];
  A.items.filter(i => i.r.kind === 'd' && i.r.dx == null).forEach(i => {
    const r = i.r, exp = [];
    rows.forEach(({ m, ads }) => { if (m.end <= ch.input.ms || m.start >= ch.input.ms + 100 * 365.2425 * 864e5) return;
      if (r.lvl === 'md') { if (m.lord === r.md) exp.push(m.end); } else ads.forEach(a => { if (m.lord === r.md && a.lord === r.ad && a.end > ch.input.ms) exp.push(a.end); }); });
    dT++; const got = i.time.windows.map(x => x.end);
    if (JSON.stringify(got) === JSON.stringify(exp)) dOk++; else if (dBad.length < 5) dBad.push({ id: r.id, got: got.length, exp: exp.length });
  });
  info.dasha = { tested: dT, ok: dOk, bad: dBad };
  checks.dasha_windows = dT > 100 && dOk === dT;
  const natalTime = A.items.filter(i => i.r.kind === 'n' && !i.time.lifelong);
  const nowRow = rows.find(x => ref >= x.m.start && ref < x.m.end), nowAd = nowRow && nowRow.ads.find(a => ref >= a.start && ref < a.end);
  checks.natal_timing_active = natalTime.length > 0 && natalTime.every(i => i.active === (i.st.forming.includes(nowRow.m.lord) || i.st.forming.includes(nowAd.lord)));
  const sid = (p, t) => ((Jy.sidLon(p, t, ch.mode) % 360) + 360) % 360;
  let tT = 0, tOk = 0; const tBad = [];
  A.items.filter(i => ['g', 'b'].includes(i.r.kind)).forEach(i => {
    const r = i.r; const p = r.kind === 'g' ? r.gp : r.bp;
    [i.time.now].concat(i.time.next || []).filter(Boolean).forEach(win => {
      const mid = (Math.max(win.start, ref - 30 * 864e5) + win.end) / 2, sg = Math.floor(sid(p, mid) / 30);
      const ok = r.kind === 'g' ? ((sg - ch.planets[1].sign + 12) % 12) + 1 === r.gh : ch.av.bav[p][sg] === r.bn;
      tT++; if (ok) tOk++; else if (tBad.length < 5) tBad.push({ id: r.id, sg, win });
    });
  });
  info.transit = { tested: tT, ok: tOk, bad: tBad };
  checks.transit_windows = tT > 50 && tOk === tT;
  const bn = Math.floor(ch.planets[1].lon * 27 / 360) % 27;
  let rT = 0, rOk = 0;
  A.items.filter(i => i.r.kind === 't').forEach(i => [i.time.now].concat(i.time.next || []).filter(Boolean).forEach(win => {
    const n = Math.floor(sid(1, (win.start + win.end) / 2) * 27 / 360) % 27, cnt = ((n - bn + 27) % 27) + 1;
    rT++; if (((cnt % 9) || 9) === i.r.tn && (!i.r.cy || Math.ceil(cnt / 9) === i.r.cy)) rOk++;
  }));
  info.tarabala = { tested: rT, ok: rOk };
  checks.tarabala_windows = rT > 20 && rOk === rT;
  info.counts_test_chart = A.counts;
}
checks.no_runtime_errors = errors.length === 0;
info.errors = errors.slice(0, 5);
const failed = Object.entries(checks).filter(([k, v]) => !v).map(([k]) => k);
console.log(JSON.stringify({ failed, checks, info }, null, 1));
process.exit(failed.length ? 1 : 0);
