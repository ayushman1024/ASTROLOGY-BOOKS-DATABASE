/* ============================================================================
   MYFUTURE · KNOWLEDGE-BASE EXTENSION (GDKBX)
   ----------------------------------------------------------------------------
   Adds verse-level rules extracted from the classical texts in the user's
   library to the existing classical knowledge base, plus:
     * multilingual search (Devanagari Sanskrit / Hindi / Marathi, IAST,
       English and common spelling variants: गजकेसरी = Gajakesari = Gaja-Kesari)
     * a sources / knowledge-library panel with citations (book, chapter,
       verse, page) and an extractive "ask the books" retrieval
     * a nakshatra reference module (27 + Abhijit kept separate)
     * classical citations under every yoga the existing engine detects
   Nothing here calculates a chart and nothing is generated: every text shown
   is the source's own wording, with its page reference.
   The base payload (GD_KB_GZ) is not modified; the extension is merged into
   window.GD_KB before Jy.kb.ready resolves. Remove this script and the
   GD_KB_EXT_GZ script to return to the original behaviour.
   ========================================================================== */
(function (root) {
'use strict';
const X = root.GDKBX = { ready: false, lex: [], sources: [], library: null, extRules: 0 };

/* ------------------------------------------------ transliteration + fold -- */
let TV = {}, TM = {}, TC = {}, TO = {};
const DEVA = /[\u0900-\u097F]/;
function devaToIast(s) {
  s = s.normalize('NFC');
  let out = '', i = 0;
  const n = s.length;
  while (i < n) {
    let ch = s[i], nxt = i + 1 < n ? s[i + 1] : '';
    if (TC[ch + nxt] !== undefined) { ch = ch + nxt; i += 1; nxt = i + 1 < n ? s[i + 1] : ''; }
    if (TC[ch] !== undefined) {
      out += TC[ch];
      if (nxt === '\u094D') { i += 2; continue; }
      if (TM[nxt] !== undefined) { out += TM[nxt]; i += 2; continue; }
      out += 'a'; i += 1; continue;
    }
    if (TV[ch] !== undefined) out += TV[ch];
    else if (TO[ch] !== undefined) out += TO[ch];
    else out += ch;
    i += 1;
  }
  return out;
}
function fold(s) {
  if (!s) return '';
  s = String(s);
  if (DEVA.test(s)) s = devaToIast(s);
  s = s.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  s = s.replace(/[^a-z0-9 ]+/g, ' ');
  s = s.replace(/sh/g, 's').replace(/ch/g, 'c').replace(/w/g, 'v').replace(/ph/g, 'f');
  s = s.replace(/aa/g, 'a').replace(/ee/g, 'i').replace(/oo/g, 'u').replace(/ii/g, 'i').replace(/uu/g, 'u');
  s = s.replace(/(.)\1+/g, '$1');
  s = s.split(/\s+/).filter(Boolean).map(w => (w.length > 3 && w.endsWith('a')) ? w.slice(0, -1) : w).join(' ');
  return s.trim();
}
function foldCompact(s) { return fold(s).replace(/ /g, ''); }
function skeleton(s) {
  let k = foldCompact(s).replace(/ri/g, 'r');
  k = k.replace(/m(?=[^aeiouypbmv])/g, 'n');
  return k.replace(/a/g, '');
}
X.fold = fold; X.skeleton = skeleton; X.devaToIast = devaToIast;

/* ---------------------------------------------------------------- lexicon -- */
const skelIndex = new Map(), byEnt = new Map();
function buildLexicon(lex) {
  X.lex = lex;
  lex.forEach(e => {
    byEnt.set(e.id, e);
    const names = [e.en, e.sa, e.hi, e.mr, e.iast].concat(e.aliases || []);
    e._folds = Array.from(new Set(names.filter(Boolean).map(fold).filter(f => f.replace(/ /g, '').length >= 3)));
    names.filter(Boolean).forEach(nm => {
      const k = skeleton(nm);
      if (k.length < 2) return;
      if (!skelIndex.has(k)) skelIndex.set(k, new Set());
      skelIndex.get(k).add(e.id);
    });
  });
}
const GENERIC = new Set(['yog', 'yg', 'dsa', 'dasa', 'bhv', 'bhava', 'rsi', 'grh', 'graha', 'nksatr']);
const STOP = new Set(['in', 'of', 'the', 'is', 'a', 'an', 'and', 'or', 'to', 'with', 'for', 'from', 'at', 'by', 'on', 'what',
  'does', 'do', 'when', 'which', 'how', 'house', 'se', 'me', 'men', 'ka', 'ki', 'ke', 'ho', 'to', 'hai', 'aur', 'ani', 'madhye',
  'mdhye', 'asel', 'tr', 'tar', 'yadi', 'ca', 'tu', 'cha', 'va']);
/* Resolve a query to lexicon entities (longest n-gram first) + leftover terms. */
function expand(q) {
  const words = String(q || '').trim().split(/\s+/).filter(Boolean);
  const used = new Array(words.length).fill(false), ents = [];
  for (let n = Math.min(4, words.length); n >= 1; n--) {
    for (let i = 0; i + n <= words.length; i++) {
      if (used.slice(i, i + n).some(Boolean)) continue;
      const k = skeleton(words.slice(i, i + n).join(' '));
      if (n === 1 && GENERIC.has(k)) continue;
      const hit = skelIndex.get(k);
      if (hit) { hit.forEach(id => ents.push(id)); for (let j = i; j < i + n; j++) used[j] = true; }
    }
  }
  const terms = words.filter((w, i) => !used[i]).map(fold).filter(t => t.length >= 2 && !STOP.has(t));
  return { entities: Array.from(new Set(ents)), terms, qf: fold(q) };
}
X.expand = expand;
X.entity = id => byEnt.get(id) || null;

/* --------------------------------------------------------- ranking/search -- */
function recFold(r) {
  if (r._f === undefined) {
    r._f = ' ' + fold([r.translation, r.chapterTitle, r.subjectDetail, r.sourceText, r.interpretation, r.results,
      r.sourceGrantha, (r.topics || []).join(' ')].filter(Boolean).join(' ').slice(0, 4000)) + ' ';
  }
  return r._f;
}
/* Speed (v2): the folded title and the set of words of each record are cached, and every
   record/entity answer is memoised, so repeated searches (one per life area, one per yoga
   card) no longer re-fold and re-scan 9,000 texts. The answers are the same as before: an alias
   of one word is a whole word of the folded text, and an alias of several words is still found
   with the same ' alias ' substring test, after a quick check that its first word occurs. */
function recWords(r) {
  if (r._w === undefined) Object.defineProperty(r, '_w', { value: new Set(recFold(r).split(' ')), enumerable: false, writable: true, configurable: true });
  return r._w;
}
function titleFold(r) {
  if (r._t === undefined) Object.defineProperty(r, '_t', { value: ' ' + fold((r.subjectDetail || '') + ' ' + (r.chapterTitle || '')) + ' ', enumerable: false, writable: true, configurable: true });
  return r._t;
}
function hasEntityRaw(r, id) {
  if (r.entities && r.entities.indexOf(id) >= 0) return true;
  const e = byEnt.get(id); if (!e) return false;
  if (e.type === 'graha' && r.planets && r.planets.indexOf(e.index) >= 0) return true;
  if (e.type === 'bhava' && r.houses && r.houses.indexOf(e.index + 1) >= 0) return true;
  const W = recWords(r);
  return e._folds.some(a => {
    const sp = a.indexOf(' ');
    if (sp < 0) return W.has(a);
    return W.has(a.slice(0, sp)) && recFold(r).indexOf(' ' + a + ' ') >= 0;
  });
}
function hasEntity(r, id) {
  let m = r._em;
  if (m === undefined) { m = {}; Object.defineProperty(r, '_em', { value: m, enumerable: false, writable: true, configurable: true }); }
  const v = m[id];
  if (v !== undefined) return v;
  return (m[id] = hasEntityRaw(r, id));
}
function scoreRec(r, x) {
  let s = 0;
  const f = recFold(r);
  const title = titleFold(r);
  for (const id of x.entities) {
    if (!hasEntity(r, id)) continue;
    s += 12;
    const e = byEnt.get(id);
    if (e && e.type === 'yoga' && e._folds.some(a => title.indexOf(' ' + a + ' ') >= 0)) s += 8;  // record is *about* this yoga
  }
  if (x.entities.length && s < 12 * x.entities.length && !x.terms.length) return 0;  // all entities must match
  if (x.entities.length && s === 0) return 0;
  let hits = 0;
  for (const t of x.terms) if (f.indexOf(t) >= 0) hits++;
  if (x.terms.length && !hits && !s) return 0;
  s += hits * 2 + (x.terms.length && hits === x.terms.length ? 5 : 0);
  if (x.qf.length > 3 && f.indexOf(' ' + x.qf) >= 0) s += 10;
  if (r.cited) s += 1;
  return s;
}
X.rank = function (pool, q, limit) {
  const x = expand(q);
  if (!x.entities.length && !x.terms.length) return pool.slice(0, limit || 60);
  const scored = [];
  for (const r of pool) { const s = scoreRec(r, x); if (s > 0) scored.push({ r, s }); }
  scored.sort((a, b) => b.s - a.s);
  return scored.slice(0, limit || 60).map(o => o.r);
};

/* ------------------------------------------------------------ citations --- */
function cite(r) {
  const parts = [r.sourceGrantha];
  if (r.chapter !== undefined && r.chapter !== null && r.chapter !== '') parts.push(String(r.chapter) + (r.verse ? '.' + r.verse : ''));
  else if (r.verse) parts.push('v. ' + r.verse);
  if (r.sourcePages && r.sourcePages.length) parts.push((r.pageUnit === 'block' ? 'block ' : 'p. ') + r.sourcePages.join('–'));
  return parts.join(' · ');
}
X.cite = cite;
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* Classical verses for a yoga detected by the existing engine. */
const yMemo = new Map();
function memoBy(kind, name, limit, f) {
  const k = kind + '|' + name + '|' + (limit || '') + '|' + root.GD_KB.rules.length;
  if (!yMemo.has(k)) yMemo.set(k, f());
  return yMemo.get(k);
}
X.yogaCites = function (name, limit) {
  if (!X.ready || !root.GD_KB) return [];
  return memoBy('c', name, limit, () => yogaCitesRaw(name, limit));
};
function yogaCitesRaw(name, limit) {
  const x = expand(String(name || '').replace(/\(.*?\)/g, ''));
  const yogaEnts = x.entities.filter(id => id.startsWith('yoga:'));
  if (!yogaEnts.length) return [];
  const about = r => { const t = titleFold(r);
    return yogaEnts.some(id => byEnt.get(id)._folds.some(a => t.indexOf(' ' + a + ' ') >= 0)) ? 2 : 0; };
  return root.GD_KB.rules.filter(r => r.subject === 'yoga' && r.ext && yogaEnts.some(id => hasEntity(r, id)))
    .map(r => ({ r, k: about(r) + (r.interpretation ? 1 : 0) })).sort((a, b) => b.k - a.k).map(o => o.r).slice(0, limit || 6);
}
/* Statements in the books that weaken or cancel a yoga. Found by wording only;
   they are listed for reading and are NOT evaluated against the chart. */
const CANCEL = /\b(cancel(?:s|led|lation|ling)?|bhanga|nullif(?:y|ied|ies)|annul(?:s|led)?|neutrali[sz](?:e|es|ed)|counteract(?:s|ed)?|ineffective|no\s+effect|(?:will|would|does|do)\s+not\s+(?:produce|give|operate|materiali[sz]e|fructify|hold)|is\s+lost|spoil(?:s|ed|t)?|destroy(?:s|ed)?\s+the\s+(?:yoga|good)|becomes?\s+(?:weak|useless|futile|void)|rendered\s+(?:void|useless|ineffective))\b/i;
let cancelPool = null;
X.yogaCancellations = function (name, limit) {
  if (!X.ready || !root.GD_KB) return [];
  return memoBy('x', name, limit, () => yogaCancellationsRaw(name, limit));
};
function yogaCancellationsRaw(name, limit) {
  const x = expand(String(name || '').replace(/\(.*?\)/g, ''));
  const yogaEnts = x.entities.filter(id => id.startsWith('yoga:'));
  if (!yogaEnts.length) return [];
  const folds = yogaEnts.flatMap(id => (byEnt.get(id) || { _folds: [] })._folds);
  const out = [];
  // the wording test does not depend on the yoga: run it once over the KB, in KB order (same result, far fewer entity scans)
  if (!cancelPool || cancelPool.n !== root.GD_KB.rules.length) {
    cancelPool = root.GD_KB.rules.filter(r => r.ext && !((r.garbleScore || 0) > 0.12) && CANCEL.test(r.translation || ''));
    cancelPool.n = root.GD_KB.rules.length;
  }
  for (const r of cancelPool) {
    if (out.length >= (limit || 6)) break;
    if (!yogaEnts.some(id => hasEntity(r, id))) continue;
    const t = r.translation, m = CANCEL.exec(t);
    const a = Math.max(0, t.lastIndexOf('.', m.index - 1) + 1), b0 = t.indexOf('.', m.index + m[0].length);
    const b = b0 < 0 ? t.length : Math.min(t.length, b0 + 1, a + 500);
    const sentence = t.slice(a, b).trim(), f = ' ' + fold(sentence) + ' ';
    // OCR/legacy-font garble inside the sentence (e.g. 'HaEqHaE*Tsa {flFqf'): skip rather than show noise
    if ((sentence.match(/[{}\\\u20ac<>|~*]/g) || []).length >= 2 || (sentence.match(/\b\w*[a-z][A-Z]\w*\b/g) || []).length >= 2) continue;
    // the cancelling sentence itself must name this yoga (or say "this yoga")
    if (!folds.some(x => f.indexOf(' ' + x + ' ') >= 0) && !/\b(?:this|the|said|above)\s+yoga\b/i.test(sentence)) continue;
    out.push({ r, sentence, word: m[0] });
  }
  return out;
};
const FORM_LABEL = { 'formation-stated': 'definition stated', 'formation-in-verse': 'formation stated in the verse',
  'yoga-named-no-condition': 'yoga named, no condition stated', 'yoga-context': 'mentions the yoga', 'no-definition-read': 'definition not readable' };
X.yogaCitesHTML = function (name) {
  const rs = X.yogaCites(name, 6), cx = X.yogaCancellations(name, 6);
  if (!rs.length && !cx.length) return '';
  const form = rs.length ? `<div class="hint" style="margin-bottom:2px"><b>Formation and results</b></div>${rs.map(r =>
    `<div><div class="hint"><b>${esc(cite(r))}</b> · ${esc(FORM_LABEL[r.formationStatus] || r.verification)}</div><div style="font-size:13px">${esc((r.interpretation || r.translation || '').slice(0, 700))}</div>${r.results ? `<div class="hint">Results: ${esc(r.results.slice(0, 300))}</div>` : ''}</div>`).join('')}` : '';
  const canc = cx.length ? `<div class="hint" style="margin:6px 0 2px"><b>Cancellation and weakening, as the books state it</b> (found by wording such as “${esc(cx[0].word)}”; not checked against this chart)</div>${cx.map(c =>
    `<div><div class="hint"><b>${esc(cite(c.r))}</b></div><div style="font-size:13px">${esc(c.sentence)}</div></div>`).join('')}` : '';
  return `<details><summary><b>Classical sources (${rs.length + cx.length})</b> <span class="hint">verbatim, from your library${cx.length ? ' · incl. ' + cx.length + ' on cancellation' : ''}</span></summary><div class="in" style="padding:10px;display:grid;gap:8px">${form}${canc}<div class="hint">Parallel statements from different books are listed separately and are not merged; wording may differ between sources.</div></div></details>`;
};

/* --------------------------------------------------- reference library ---- */
X.loadLibrary = function (cb) {
  if (X.library) return cb && cb(null, X.library);
  const go = () => inflate(root.GD_LIBRARY_GZ).then(txt => {
    const lib = JSON.parse(txt); delete root.GD_LIBRARY_GZ;
    const docs = new Map(lib.docs.map(d => [d.doc_id, d]));
    lib.passages.forEach(p => { p.doc = docs.get(p.d); });
    X.library = lib; cb && cb(null, lib);
  }).catch(e => cb && cb(e));
  if (root.GD_LIBRARY_GZ) return go();
  const s = document.createElement('script');
  s.src = 'MyFuture.library.js';
  s.onload = () => root.GD_LIBRARY_GZ ? go() : cb && cb(new Error('library file did not define GD_LIBRARY_GZ'));
  s.onerror = () => cb && cb(new Error('MyFuture.library.js was not found next to this HTML file'));
  document.head.appendChild(s);
};
function libFold(p) { if (p._f === undefined) p._f = ' ' + fold((p.ct || '') + ' ' + p.t) + ' '; return p._f; }
function scoreLib(p, x) {
  let s = 0; const f = libFold(p);
  for (const id of x.entities) {
    if (p.e && p.e.indexOf(id) >= 0) { s += 12; continue; }
    const e = byEnt.get(id); if (e && e._folds.some(a => f.indexOf(' ' + a + ' ') >= 0)) s += 10;
  }
  if (x.entities.length && s === 0) return 0;
  let hits = 0; for (const t of x.terms) if (f.indexOf(t) >= 0) hits++;
  if (x.terms.length && !hits && !s) return 0;
  s += hits * 2 + (x.terms.length && hits === x.terms.length ? 5 : 0);
  if (x.qf.length > 3 && f.indexOf(' ' + x.qf) >= 0) s += 10;
  if (p.q > 0.2) s -= 4;
  return s;
}
/* Extractive retrieval over rules + library passages; returns cited passages. */
X.retrieve = function (q, k) {
  const x = expand(q), out = [];
  (root.GD_KB ? root.GD_KB.rules : []).forEach(r => { const s = scoreRec(r, x); if (s > 0) out.push({ s, kind: 'rule', r }); });
  if (X.library) X.library.passages.forEach(p => { const s = scoreLib(p, x); if (s > 0) out.push({ s: s - 1, kind: 'library', p }); });
  out.sort((a, b) => b.s - a.s);
  return out.slice(0, k || 10);
};

/* ----------------------------------------------------------------- panel --- */
function libCite(p) {
  const d = p.doc || {};
  return [d.title, p.c != null ? 'ch. ' + p.c : null, p.v ? 'v. ' + p.v : null, (d.unit === 'block' ? 'block ' : 'p. ') + (p.p[0] === p.p[1] ? p.p[0] : p.p.join('–'))].filter(Boolean).join(' · ');
}
function hitHTML(h) {
  if (h.kind === 'rule') {
    const r = h.r;
    return `<div class="card" style="margin-bottom:6px;padding:10px"><div class="hint"><b>${esc(cite(r))}</b> · ${esc(r.verification || '')}</div>${r.originalText ? `<div style="font-size:13px">${esc(r.originalText.slice(0, 400))}</div>` : ''}<div style="font-size:13.5px">${esc((r.translation || r.interpretation || r.sourceText || '').slice(0, 900))}</div></div>`;
  }
  const p = h.p;
  return `<div class="card" style="margin-bottom:6px;padding:10px"><div class="hint"><b>${esc(libCite(p))}</b> · library${p.o ? ' · OCR conf ' + p.o : ''}${p.q > 0.2 ? ' · text partly garbled' : ''}</div><div style="font-size:13px;white-space:pre-wrap">${esc(p.t.slice(0, 900))}</div><div class="hint">${esc((p.doc || {}).path || '')}</div></div>`;
}
X.renderPanel = function () {
  const host = document.getElementById('kbExtSec');
  if (!host || !X.ready) return;
  if (host.dataset.built) return;
  host.dataset.built = '1';
  const J = root.Jy || {};
  const rules = root.GD_KB.rules, cnt = {};
  rules.forEach(r => { cnt[r.sourceGrantha] = (cnt[r.sourceGrantha] || 0) + 1; });
  const srcRows = (root.GD_KB.sources || []).map(s => `<tr><td>${esc(s.grantha)}${s.granthaDevanagari ? ' <span class="hint">' + esc(s.granthaDevanagari) + '</span>' : ''}</td><td>${esc(s.author || '')}</td><td>${esc(s.translator || '')}</td><td class="n">${cnt[s.grantha] || 0}</td></tr>`).join('');
  const naks = X.lex.filter(e => e.type === 'nakshatra');
  const abh = X.lex.find(e => e.id === 'nakshatra:abhijit');
  const dms = d => { const D = Math.floor(d + 1e-9), m = Math.round((d - D) * 60); return `${D}°${String(m).padStart(2, '0')}′`; };
  const span = 360 / 27;
  const nkRows = naks.map(e => {
    const i = e.index, a = i * span, b = a + span;
    const lord = J.VIM_ORDER && J.PL ? J.PL[J.VIM_ORDER[i % 9]] : '';
    const s1 = J.SIGNS ? J.SIGNS[Math.floor(a / 30)] : '', s2 = J.SIGNS ? J.SIGNS[Math.floor((b - 1e-6) / 30)] : '';
    return `<tr><td class="n">${i + 1}</td><td><a href="#" data-kbq="${esc(e.en)}">${esc(e.en)}</a></td><td>${esc(e.sa)}</td><td>${esc(e.iast)}</td><td>${esc(lord)}</td><td class="n">${s1} ${dms(a % 30)} – ${s2} ${dms(((b - 1e-6) % 30) + 1e-6)}</td></tr>`;
  }).join('');
  host.innerHTML = `
  <div class="card" style="margin-top:12px">
    <h3 style="margin:0 0 6px">Ask the books <span class="hint">extractive retrieval — shows source passages with citations, never a generated answer</span></h3>
    <div class="ctl" style="align-items:end"><label style="flex:1 1 320px">Question or term <input id="kbxQ" type="search" placeholder="e.g. गजकेसरी योग · Jupiter in 7th house · शनि साढ़े साती · Vimshottari Rahu"></label>
    <button id="kbxLib" class="btn">Load reference library</button></div>
    <p class="hint" id="kbxStat">Searches ${rules.length} knowledge-base rules. Load the reference library (MyFuture.library.js, kept next to this file) to include every extracted book and article.</p>
    <div id="kbxRes"></div>
  </div>
  <details class="card" style="margin-top:10px"><summary><b>Sources in the knowledge base</b> <span class="hint">${(root.GD_KB.sources || []).length} sources · ${rules.length} rules (${X.extRules} added from your library)</span></summary>
    <div style="overflow:auto"><table class="tbl"><thead><tr><th>Source</th><th>Author</th><th>Translator</th><th>Rules</th></tr></thead><tbody>${srcRows}</tbody></table></div>
    <p class="hint">Verification levels: ${Object.entries(root.GD_KB.verificationLevels || {}).map(([k, v]) => `<b>${esc(k)}</b> — ${esc(v)}`).join('<br>')}</p></details>
  <details class="card" style="margin-top:10px"><summary><b>Nakshatras</b> <span class="hint">27 in sequence; Abhijit listed separately</span></summary>
    <div style="overflow:auto"><table class="tbl"><thead><tr><th>#</th><th>Name</th><th>संस्कृत</th><th>IAST</th><th>Vimshottari lord</th><th>Span (sidereal)</th></tr></thead><tbody>${nkRows}</tbody></table></div>
    <p class="hint">Spans are 13°20′ each from 0° Aries; lords follow the app's own Vimshottari order. ${abh ? `<b>${esc(abh.en)} (${esc(abh.sa)})</b> is not one of the 27 and is shown only for muhurta / the 28-nakshatra scheme; its span varies by tradition, so none is asserted here.` : ''} Click a name to see every rule that mentions it.</p></details>`;
  const run = () => {
    const q = document.getElementById('kbxQ').value.trim();
    const res = document.getElementById('kbxRes');
    if (!q) { res.innerHTML = ''; return; }
    const hits = X.retrieve(q, 12), x = expand(q);
    const ents = x.entities.map(id => byEnt.get(id)).filter(Boolean).map(e => `${e.en} / ${e.sa}`).join(', ');
    res.innerHTML = (ents ? `<p class="hint">Understood as: ${esc(ents)}${x.terms.length ? ' + ' + esc(x.terms.join(' ')) : ''}</p>` : '') +
      (hits.length ? hits.map(hitHTML).join('') : '<p class="hint">No passage found.</p>');
  };
  let tmr; document.getElementById('kbxQ').addEventListener('input', () => { clearTimeout(tmr); tmr = setTimeout(run, 250); });
  document.getElementById('kbxLib').addEventListener('click', () => {
    const st = document.getElementById('kbxStat'); st.textContent = 'Loading reference library…';
    X.loadLibrary((err, lib) => {
      st.textContent = err ? ('Library not loaded: ' + err.message) : `Library loaded: ${lib.docs.length} documents, ${lib.passages.length} passages. Results now include them.`;
      if (!err) run();
    });
  });
  host.querySelectorAll('[data-kbq]').forEach(a => a.addEventListener('click', ev => {
    ev.preventDefault();
    const box = document.getElementById('kbQ');
    if (box) { box.value = a.dataset.kbq; box.dispatchEvent(new Event('input')); box.scrollIntoView({ behavior: 'smooth' }); }
  }));
};

/* ----------------------------------------------------------- merge/load --- */
async function inflate(b64) {
  const bin = atob(b64), u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  if (typeof DecompressionStream === 'function') {
    try { return await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'))).text(); }
    catch (e) { /* fall through */ }
  }
  return root.GD_gunzipPureJS(u8);
}
X.inflate = inflate;
function expandRule(r, S, notes) {
  const s = S[r.sk] || {};
  r.sourceGrantha = s.grantha; r.sourceGranthaDevanagari = s.granthaDevanagari || null;
  r.sourceAuthor = s.author; r.translator = s.translator; r.edition = s.edition; r.sourcePath = s.sourcePath;
  r.copyright = s.copyright; r.sourceUrl = r.sourceUrl || '';
  r.verificationNote = notes[r.verification] || '';
  if (r.subject === 'yoga' && r.sourceText === undefined) r.sourceText = r.translation;
  if (r.formationStatus === 'formation-in-verse' && !r.interpretation) { r.interpretation = r.translation; r.conditions = [r.translation]; }
  ['planets', 'houses', 'topics', 'entities', 'conditions', 'sourcePages'].forEach(k => { if (!Array.isArray(r[k])) r[k] = []; });
  return r;
}
async function mergeExt(base) {
  if (!base || !root.GD_KB_EXT_GZ || base.extMerged) return base;
  const ext = JSON.parse(await inflate(root.GD_KB_EXT_GZ));
  delete root.GD_KB_EXT_GZ;
  TV = ext.translit.V; TM = ext.translit.M; TC = ext.translit.C; TO = ext.translit.O;
  buildLexicon(ext.lexicon);
  const S = {}; ext.sources.forEach(s => { S[s.key] = s; });
  const have = new Set(base.rules.map(r => r.ruleId));
  const add = ext.rules.filter(r => !have.has(r.ruleId)).map(r => expandRule(r, S, ext.verificationNotes || {}));
  const merged = Object.assign({}, base, {
    rules: base.rules.concat(add),
    sources: (base.sources || []).concat(ext.sources.map(s => Object.assign({}, s))),
    verificationLevels: Object.assign({}, base.verificationLevels || {}, ext.verificationLevels || {}),
    ruleCount: base.rules.length + add.length, extMerged: ext.version, extBuilt: ext.built
  });
  X.extRules = add.length; X.sources = ext.sources; X.subjectLabels = ext.subjectLabels || {};
  X.baseClauses = ext.baseClauses || {};   // placement clauses for the app's own rules; the rules themselves are untouched
  root.GD_KB = merged;
  X.ready = true;
  if (root.Jy && root.Jy.kb && root.Jy.kb.reindex) root.Jy.kb.reindex();
  return merged;
}
X.mergeExt = mergeExt;
if (root.__kbReady && typeof root.__kbReady.then === 'function') {
  root.__kbReady = root.__kbReady.then(base => mergeExt(base).catch(e => { console.warn('KB extension not loaded:', e && e.message); return base; }));
}
})(typeof window !== 'undefined' ? window : globalThis);
