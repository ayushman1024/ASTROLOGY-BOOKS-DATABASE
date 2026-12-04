// Headless regression test for the MyFuture app before/after the KB extension.
//   NODE_PATH=<dir with jsdom> node knowledge-base/tests/app_regression.mjs <original.htm> <patched.htm> [library.js]
// Loads both files in jsdom (scripts executed, no network), waits for the
// knowledge base, runs the app's own self-test if present, and compares.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { JSDOM, VirtualConsole } = require('jsdom');

const log = (...a) => process.stderr.write('[' + new Date().toISOString().slice(11, 19) + '] ' + a.join(' ') + '\n');
async function load(file, libFile) {
  log('loading', file);
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', e => errors.push('jsdomError: ' + (e.message || e).toString().slice(0, 300)));
  vc.on('error', (...a) => errors.push('console.error: ' + a.map(String).join(' ').slice(0, 300)));
  const html = fs.readFileSync(file, 'utf8');
  const t0 = Date.now();
  const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc, url: 'http://localhost/MyFuture1.htm',
    beforeParse(w) {
      w.matchMedia = w.matchMedia || (() => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} }));
      w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = function () {};
      // jsdom lacks these browser APIs; provide Node's implementations
      w.TextDecoder = TextDecoder; w.TextEncoder = TextEncoder;
      w.indexedDB = undefined;  // force the app's documented localStorage/memory fallback
    } });
  const w = dom.window;
  await new Promise(r => setTimeout(r, 1500));
  let ok = false;
  try { ok = await Promise.race([w.Jy.kb.ready, new Promise(r => setTimeout(() => r('timeout'), 120000))]); } catch (e) { errors.push('ready: ' + e.message); }
  const res = { file, loadMs: Date.now() - t0, ready: ok, errors };
  log('ready', ok, res.loadMs + 'ms');
  res.stats = w.Jy && w.Jy.kb ? w.Jy.kb.stats() : null;
  res.globals = ['Jy', 'GD', 'MF', 'GDesk', 'MyFutureStorage', 'GDSelfTest', 'GDKBX'].filter(k => w[k] !== undefined);
  res.jyKeys = w.Jy ? Object.keys(w.Jy).length : 0;
  const Q = ['yoga', 'Gajakesari', 'गजकेसरी योग', 'Gaja-Kesari', 'Jupiter 7th house', 'गुरु', 'बृहस्पति', 'शनि', 'Vimshottari Rahu',
    'विंशोत्तरी', 'neecha bhanga', 'नीचभंग', 'Ashwini', 'अश्विनी', 'Kemadruma', 'केमद्रुम योग', 'navamsa', 'Saturn in Aries'];
  res.search = {};
  if (w.Jy && w.Jy.kb) for (const q of Q) {
    const r = w.Jy.kb.search({ q, limit: 500 });
    res.search[q] = { n: r.length, top: r.slice(0, 2).map(x => x.ruleId) };
  }
  log('search done');
  res.filters = w.Jy && w.Jy.kb ? {
    house7: w.Jy.kb.search({ house: 7, limit: 100000 }).length,
    planet4: w.Jy.kb.search({ planet: 4, limit: 100000 }).length,
    subjYoga: w.Jy.kb.search({ subject: 'yoga', limit: 100000 }).length,
    cite_4_7: w.Jy.kb.citePlanetInHouse(4, 7).map(r => r.ruleId),
    byId: !!w.Jy.kb.byId('BPHS-3-1-14') || !!w.Jy.kb.byId(((w.GD_KB || {rules: []}).rules[0] || {}).ruleId)
  } : null;
  log('filters done');
  if (w.GDSelfTest && !process.env.SKIP_SELFTEST) {
    try {
      const fn = typeof w.GDSelfTest === 'function' ? w.GDSelfTest : (w.GDSelfTest.run || w.GDSelfTest.runAll);
      const out = fn ? await fn.call(w.GDSelfTest) : null;
      res.selfTest = out && typeof out === 'object' ? JSON.parse(JSON.stringify(out, (k, v) => typeof v === 'function' ? undefined : v)).summary || out : String(out);
    } catch (e) { res.selfTest = 'error: ' + e.message; }
    res.selfTestKeys = Object.keys(w.GDSelfTest);
  }
  log('selftest done');
  if (w.GDKBX) {
    const X = w.GDKBX;
    res.ext = { ready: X.ready, extRules: X.extRules, lex: X.lex.length,
      fold: ['गजकेसरी योग', 'Gajakesari Yoga', 'Gaja-Kesari Yoga'].map(X.fold), skel: ['गजकेसरी', 'Gaja-Kesari', 'Gajakesari'].map(X.skeleton),
      expand: ['गजकेसरी योग', 'बृहस्पति', 'Guru in 7th house', 'शनि साढ़े साती', 'Ashwini nakshatra'].map(q => ({ q, ...X.expand(q) })),
      yogaCites: ['Gaja Kesari Yoga', 'Budha-Aditya Yoga', 'Sasa Yoga', 'Kemadruma Yoga'].map(n => ({ n, cites: X.yogaCites(n).map(r => r.ruleId) })),
      retrieve: X.retrieve('गजकेसरी योग', 5).map(h => h.kind + ':' + (h.r ? h.r.ruleId : h.p.id)) };
    // render the knowledge UI + panel in the DOM
    try {
      if (typeof w.renderKnowledgeUI === 'function') w.renderKnowledgeUI();
      const host = w.document.getElementById('kbExtSec');
      if (host && !host.dataset.built) X.renderPanel();
      res.ext.panelBuilt = !!(host && host.dataset.built);
      res.ext.panelRows = host ? host.querySelectorAll('tr').length : 0;
      res.ext.kbsecCards = w.document.querySelectorAll('#kbResults .kbcard').length;
    } catch (e) { res.ext.panelError = e.message; }
    if (libFile) {
      const s = w.document.createElement('script'); s.textContent = fs.readFileSync(libFile, 'utf8'); w.document.head.appendChild(s);
      const lib = await new Promise(r => X.loadLibrary((e, l) => r(e ? { error: e.message } : { docs: l.docs.length, passages: l.passages.length })));
      res.ext.library = lib;
      res.ext.retrieveWithLib = X.retrieve('मीन लग्न', 5).map(h => h.kind + ':' + (h.r ? h.r.ruleId : h.p.doc.title + ' p' + h.p.p[0]));
      res.ext.retrieveWithLib2 = X.retrieve('Kemadruma cancellation', 5).map(h => h.kind + ':' + (h.r ? h.r.ruleId : h.p.doc.title + ' p' + h.p.p[0]));
    }
  }
  w.close();
  return res;
}

const [orig, patched, lib] = process.argv.slice(2);
const a = process.env.ONLY_PATCHED ? null : await load(orig);
if (process.env.ONLY_ORIG) { console.log(JSON.stringify(a, null, 1)); process.exit(0); }
const b = await load(patched, lib);
const report = { original: a, patched: b, checks: {} };
const c = report.checks;
c.base_ready = a.ready === true; c.patched_ready = b.ready === true;
c.rule_count_grew = b.stats && a.stats && b.stats.total > a.stats.total;
c.no_new_errors = b.errors.filter(e => !a.errors.includes(e)).length === 0;
c.new_errors = b.errors.filter(e => !a.errors.includes(e));
c.base_search_not_reduced = Object.keys(a.search).every(q => b.search[q].n >= Math.min(a.search[q].n, 1));
c.filters_superset = a.filters && b.filters && b.filters.house7 >= a.filters.house7 && b.filters.planet4 >= a.filters.planet4 && b.filters.subjYoga >= a.filters.subjYoga;
c.multilingual_equivalence = b.search['गजकेसरी योग'].n > 0 && b.search['Gajakesari'].n > 0 && b.search['Gaja-Kesari'].n > 0;
c.selfTest_same = JSON.stringify(a.selfTest) === JSON.stringify(b.selfTest);
console.log(JSON.stringify(report, null, 1));
