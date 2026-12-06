// 100,000-chart reference sample for the chart rankings (GDRK).
//
// Builds random birth charts with the app's own engine and scores each one with the
// app's own code, exactly like the app's GD_buildReference() (same generator, same
// seed, same ranges: 1900-01-01..2020-12-31, any time of day, latitude 8-35 N,
// longitude 68-97 E, IST, Lahiri), only many more of them. Chart i always gets the
// same birth data, so charts 0..2999 are the app's original 3,000-chart sample.
//
// Per chart it records:
//   * chartQuality (the "Chart vitality" score and its six parts)
//   * per house: Bhava Bala (rupas), SAV bindus, lord quality index, benefic and
//     malefic occupants  -> purushartha and house rankings
//   * the core yogas (name, strength %), the Encyclopedia yogas (GDYE, entry id +
//     level) and the web-rule-library birth-chart rules (GDWB, rule id + level)
//
// Work is split into blocks of 500 charts; finished blocks are skipped on restart.
// Usage (one process per CPU):
//   NODE_PATH=... node --max-old-space-size=1500 reference_sample.mjs APP.htm OUTDIR WORKER WORKERS N
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { JSDOM, VirtualConsole } = require('jsdom');

const [app, outDir, wS, WS, NS] = process.argv.slice(2);
const W = +wS, NW = +WS, N = +NS, BLOCK = +(process.env.RANK_BLOCK || 500), SEED = 12345;
fs.mkdirSync(outDir, { recursive: true });
const aggFile = path.join(outDir, `agg_${W}.jsonl`), rawFile = path.join(outDir, `raw_${W}.jsonl`);
const done = new Set();
if (fs.existsSync(aggFile)) fs.readFileSync(aggFile, 'utf8').split('\n').filter(Boolean).forEach(l => { try { done.add(JSON.parse(l).block); } catch (e) {} });
// drop raw lines of unfinished blocks (a crash mid-block)
if (fs.existsSync(rawFile)) {
  const keep = fs.readFileSync(rawFile, 'utf8').split('\n').filter(Boolean).filter(l => { try { return done.has(Math.floor(JSON.parse(l).i / BLOCK)); } catch (e) { return false; } });
  fs.writeFileSync(rawFile, keep.length ? keep.join('\n') + '\n' : '');
}

const vc = new VirtualConsole();
const dom = new JSDOM(fs.readFileSync(app, 'utf8'), { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
  url: 'http://localhost/MyFuture1.htm', beforeParse(w) {
    w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = function () {};
    w.TextDecoder = TextDecoder; w.TextEncoder = TextEncoder; w.indexedDB = undefined; w.confirm = () => true; } });
const w = dom.window;
await new Promise(r => setTimeout(r, 1500));
await w.Jy.kb.ready;
const J = w.Jy;
const REF = Date.UTC(2026, 0, 1);   // GDYE needs a reference date for its timing block; formation does not depend on it
const r1 = x => Math.round(x * 10) / 10, r2 = x => Math.round(x * 100) / 100;
const BEN = [1, 3, 4, 5], MAL = [0, 2, 6, 7, 8];

function stateAt(i) {             // generator state before chart i (4 draws per chart, as in GD_buildReference)
  let s0 = SEED >>> 0;
  for (let k = 0; k < 4 * i; k++) s0 = (s0 * 1664525 + 1013904223) >>> 0;
  return s0;
}
const nBlocks = Math.ceil(N / BLOCK);
for (let b = 0; b < nBlocks; b++) {
  if (b % NW !== W || done.has(b)) continue;
  const t0 = Date.now();
  let s0 = stateAt(b * BLOCK);
  const rnd = () => { s0 = (s0 * 1664525 + 1013904223) >>> 0; return s0 / 4294967296; };
  const agg = { block: b, n: 0, fails: 0, core: {}, enc: {}, web: {} };
  const raw = [];
  for (let i = b * BLOCK; i < Math.min(N, (b + 1) * BLOCK); i++) {
    const dayMs = Date.UTC(1900, 0, 1) + Math.floor(rnd() * 44195) * 86400000;
    const todMs = Math.floor(rnd() * 86400) * 1000;
    const lat = 8 + rnd() * 27, lon = 68 + rnd() * 29;
    try {
      const rawc = J.buildChart({ ms: dayMs + todMs, lat, lon, offsetSec: 19800, ayanamsa: 'lahiri' });
      const c = J.predict.prepare(rawc) || rawc;
      const q = J.predict.chartQuality(c);
      if (!isFinite(q.total)) throw new Error('nan');
      const bb = J.bhavaBala(c, J.shadbala(c, {}));
      const ls = c.asc.sign;
      const h = [];
      for (let k = 1; k <= 12; k++) {
        const sign = (ls + k - 1) % 12, lord = J.houseLord(ls, k);
        const Lq = c._q && c._q[lord] && isFinite(c._q[lord].q) ? c._q[lord].q : 50;
        const occ = c.planets.filter(p => p.id <= 8 && p.sign === sign).map(p => p.id);
        h.push([r2(bb[k - 1].rupa), c.av.sav[sign], r1(Lq), occ.filter(x => BEN.includes(x)).length, occ.filter(x => MAL.includes(x)).length]);
      }
      // core yogas
      // n = instances (one name can form more than once in a chart, e.g. "Raja Yoga"), c = charts
      let ny = 0; const seen = new Set();
      c.yogas.forEach(y => {
        const k = y.name, e = agg.core[k] || (agg.core[k] = { n: 0, c: 0, cat: y.cat, tone: y.tone || '', pct: {} });
        e.n++; ny++; if (!seen.has(k)) { seen.add(k); e.c++; }
        const pk = y.pct == null ? 'null' : String(y.pct); e.pct[pk] = (e.pct[pk] || 0) + 1;
      });
      // encyclopedia yogas
      let ne = 0;
      const S = w.GDYE.scan(c, REF);
      (S ? S.detected : []).forEach(d => {
        const lv = d.level === 'maha' ? 2 : d.level === 'strong' ? 1 : 0;
        const e = agg.enc[d.r.id] || (agg.enc[d.r.id] = [0, 0, 0]); e[lv]++; ne++;
      });
      // web rule library, birth-chart rules
      const WB = w.GDWB.natalScan(c);
      WB.forEach(([id, lv]) => { const e = agg.web[id] || (agg.web[id] = [0, 0, 0]); e[lv]++; });
      raw.push(JSON.stringify({ i, q1: Math.round(q.total * 10) / 10, q: r2(q.total), p: q.parts.map(x => r2(x[1])), h, ny,
        ng: c.yogas.filter(y => !(y.tone === 'bad' || y.cat === 'Dosha')).length, ne, nw: WB.length }));
      agg.n++;
    } catch (e) { agg.fails++; raw.push(JSON.stringify({ i, fail: String(e && e.message || e).slice(0, 120) })); }
  }
  fs.appendFileSync(rawFile, raw.join('\n') + '\n');
  agg.ms = Date.now() - t0;
  fs.appendFileSync(aggFile, JSON.stringify(agg) + '\n');
  console.log(`worker ${W} block ${b} n=${agg.n} fails=${agg.fails} ${(agg.ms / 1000).toFixed(0)}s`);
}
console.log(`worker ${W} finished`);
process.exit(0);
