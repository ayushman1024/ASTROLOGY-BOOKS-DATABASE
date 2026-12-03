// Runs the app's own GDSelfTest suite (234 tests) on one HTML file in jsdom and
// writes {passed, failed, total, tests[]} as JSON.  Used to prove the KB
// extension does not change any existing self-test outcome.
//   NODE_PATH=<jsdom dir> node selftest_compare.mjs <file.htm> <out.json>
import fs from 'fs'; import { createRequire } from 'module';
const require = createRequire(import.meta.url); const { JSDOM, VirtualConsole } = require('jsdom');
const [file, out] = process.argv.slice(2);
const vc = new VirtualConsole();
const dom = new JSDOM(fs.readFileSync(file, 'utf8'), { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
  url: 'http://localhost/MyFuture1.htm', beforeParse(w) {
    w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = function () {}; w.TextDecoder = TextDecoder; w.TextEncoder = TextEncoder; w.indexedDB = undefined; } });
const w = dom.window;
await new Promise(r => setTimeout(r, 1500));
await w.Jy.kb.ready;
const t0 = Date.now();
const res = w.GDSelfTest.runAsync ? await w.GDSelfTest.runAsync() : w.GDSelfTest.run();
const slim = { file, ms: Date.now() - t0, passed: res.passed, failed: res.failed, total: res.total,
  tests: res.tests.map(t => ({ name: t.name, ok: t.ok, detail: String(t.detail || '').slice(0, 300) })) };
fs.writeFileSync(out, JSON.stringify(slim, null, 1));
console.log(file, slim.passed, '/', slim.total, 'failed', slim.failed, slim.ms + 'ms');
process.exit(0);
