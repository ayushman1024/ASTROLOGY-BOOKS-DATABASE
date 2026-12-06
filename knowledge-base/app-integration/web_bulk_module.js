/* ============================================================================
   MYFUTURE · WEB RULE LIBRARY (GDWB) - the bulk library of web-sourced rules
   ----------------------------------------------------------------------------
   Every rule that open-source Jyotish projects publish in machine-readable
   form (saravali9, VedAstro, VedicJyotish, PyJHora, NakshatraVerse,
   astro-skill, ndastro-api) is evaluated against the chart the app has
   already calculated. Each rule carries its source (repository, file, key,
   commit, licence) and the source's own words.

   Where the rules come from
     knowledge-base/pipeline/web_bulk.py writes GDWB_DATA (web_bulk_data.js):
     the rules, plus one compiled condition function per distinct condition
     (GDWB_DATA.fx). Conditions come from the sources' own rule languages
     (saravali9 YDL, NakshatraVerse rule JSON, VedAstro calculators) or from a
     table key that fully determines them. Vague conditions are not encoded.

   What this file does (no astronomy is computed here)
     * formation: evaluates each condition on the Rasi chart (ch.planets,
       ch.asc, ch.special.upagrahas, ch.av, ch.vargas, ch.panchang)
     * strength: the same three levels the encyclopedia yogas use (book
       Introduction p.3-4): Ordinary = met in D1 only; Strong = also met in
       D9; Maha = D9 plus another varga, with a forming planet vargottama.
       Each forming planet's dignity and the app's Shadbala ratio are shown
       as facts.
     * cancellations: the general weakening rule from the same book
       (Introduction p.4), applied to favourable results: a forming planet
       debilitated (D1 or D9), combust, or with/aspected by a natural malefic.
       Also shown: other sources that give a different result for the same
       condition, and the cancellation verdict of the matching Web-sourced
       rule (GDWR) where one exists.
     * delivery timeframe: Vimshottari periods of the forming planets (the
       app's ch.vim + Jy.subPeriods); exact Mahadasha/Antardasha windows for
       dasha rules; transit windows from Jy.signSegments for gochara and
       ashtakavarga-gochara rules; Moon-nakshatra windows from Jy.sidLon for
       tarabala rules.
   ========================================================================== */
(function (root) {
'use strict';
const G = root.GDWB = { version: 1 };
const DAY = 86400000, YMS = 365.2425 * DAY;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const PLF = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SGF = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const TARA = ['Janma', 'Sampat', 'Vipat', 'Kshema', 'Pratyak', 'Sadhana', 'Naidhana', 'Mitra', 'Parama Mitra'];
const VARGAS = [2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60];
const SEVEN = [0, 1, 2, 3, 4, 5, 6], MAL = [0, 2, 6, 7, 8];
const UPA_ID = { Dhuma: 10, Vyatipata: 11, Parivesha: 12, Indrachapa: 13, Chapa: 13, Upaketu: 14, Gulika: 15, Mandi: 16, Maandi: 16, Yamaghantaka: 17, 'Yama Ghantaka': 17 };
const KIND = { n: 'Birth chart', d: 'Dasha', g: 'Transit (gochara)', b: 'Ashtakavarga transit', t: 'Tarabala (daily)' };
const TONE = { g: ['favourable', 'good'], b: ['unfavourable', 'bad'], m: ['mixed', 'warn'], '': ['not stated', 'neu'] };
const AREA = { wealth: 'Money', career: 'Career / status', fame: 'Fame', health: 'Health / longevity', marriage: 'Marriage', children: 'Children', learning: 'Learning', family: 'Family', travel: 'Travel / foreign', spiritual: 'Spiritual', character: 'Character' };
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = ms => { const d = new Date(ms); return `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()}`; };
const fmtM = ms => { const d = new Date(ms); return `${MON[d.getMonth()]} ${d.getFullYear()}`; };
const pill = (t, c, title) => `<span class="pill ${c}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
const norm = x => ((x % 360) + 360) % 360;
const J = () => root.Jy || {};
const PL = i => PLF[i] || '?';

let DATA = null;
G.data = function () {
  // GDZ (0009): the payload block is stored gzip+base64 and run on first use
  if (!DATA && !root.GDWB_DATA && root.GDZ) { try { root.GDZ.run('gd-web-bulk-data'); } catch (e) { if (root.GDDiag) root.GDDiag.note('gdwb.data', e); } }
  if (!DATA && root.GDWB_DATA) DATA = root.GDWB_DATA; return DATA;
};
G._setData = d => { DATA = d; };

/* ------------------------------------------------------------ context ---- */
/* c.s[body] = sign 0-11 (0-8 planets, 9 Lagna, 10-17 upagrahas; D1 only for 10-17)
   All helpers follow the semantics of the sources (see web_bulk.py). */
function mkCtx(ch, vn) {
  const Jy = J(), SL = Jy.SIGNLORD || [], E = Jy.EXALT || {}, O = Jy.OWN || {}, R = Jy.REL || [], A = Jy.ASPECTS || {};
  const s = new Array(18).fill(null);
  const d1 = !vn || vn === 1;
  if (d1) {
    ch.planets.forEach((p, i) => { if (i < 9) s[i] = p.sign; });
    s[9] = ch.asc.sign;
    const U = (ch.special && ch.special.upagrahas) || [];
    U.forEach(u => { const id = UPA_ID[u.name]; if (id != null && typeof u.sign === 'number') s[id] = u.sign; });
  } else {
    const v = ch.vargas && ch.vargas[vn]; if (!v) return null;
    s[9] = v.asc; (v.planets || []).forEach((x, i) => { if (i < 9) s[i] = typeof x === 'number' ? x : (x && x.sign); });
  }
  const P = ch.planets;
  const moonWax = norm(P[1].lon - P[0].lon) < 180;
  const c = { s, vn: d1 ? 1 : vn };
  c.b = p => s[p] == null ? NaN : (s[p] - s[9] + 12) % 12;
  c.h = p => s[p] == null ? NaN : ((s[p] - s[9] + 12) % 12) + 1;
  c.hf = (p, f) => (s[p] == null || s[f] == null) ? NaN : ((s[p] - s[f] + 12) % 12) + 1;
  c.SL = sg => SL[sg];
  c.L = h => SL[(s[9] + h - 1) % 12];
  c.L0 = h0 => SL[(s[9] + h0) % 12];
  c.iph = (p, h0) => c.b(p) === h0;
  c.gd = (a, t) => {                         // saravali9 isGrahaDrishti: full aspects only
    if (s[a] == null || s[t] == null) return false;
    const d = (s[t] - s[a] + 12) % 12;
    return d === 6 || (a === 2 && (d === 3 || d === 7)) || (a === 4 && (d === 4 || d === 8)) || (a === 6 && (d === 2 || d === 9));
  };
  c.cnt0 = h0 => SEVEN.filter(p => c.b(p) === h0).length;
  c.cnt = h => c.cnt0(h - 1);
  c.occ = () => new Set(SEVEN.map(p => s[p])).size;
  c.rel0 = (p, h0, list) => list.some(q => s[q] != null && s[q] === (h0 + s[p]) % 12);
  c.ken = p => c.b(p) % 3 === 0;
  c.pan = p => c.b(p) % 3 === 1;            // 2nd, 5th, 8th, 11th
  c.apo = p => c.b(p) % 3 === 2;            // 3rd, 6th, 9th, 12th
  c.mov = p => s[p] % 3 === 0; c.fix = p => s[p] % 3 === 1; c.dua = p => s[p] % 3 === 2;
  c.ben = p => {                             // saravali9 isBenefic with its defaults (moonBenefic=1, mercuryBenefic=1)
    if (p === 4 || p === 5) return true;
    if (p === 1) return moonWax;
    if (p === 3) return ![0, 2, 6, 7, 8].some(q => s[q] === s[3]) && !(s[1] === s[3] && !moonWax);
    return false;
  };
  c.nk = p => { const lon = p === 9 ? ch.asc.lon : P[p].lon; return Math.floor(norm(lon) / (360 / 27)) % 27; };
  c.ex = p => !!(E[p] && E[p][0] === s[p]);
  c.deb = p => !!(E[p] && (E[p][0] + 6) % 12 === s[p]);
  c.own = p => (O[p] || []).includes(s[p]);
  c.bv = p => (ch.av && ch.av.bav && ch.av.bav[p]) ? ch.av.bav[p][s[p]] : NaN;
  c.bvs = (p, sg) => (ch.av && ch.av.bav && ch.av.bav[p]) ? ch.av.bav[p][sg] : NaN;
  c.wax = () => moonWax;
  c.comb = p => !!(P[p] && P[p].combust);
  c.asp = (a, b) => a !== b && s[a] != null && s[b] != null && (A[a] || []).includes(((s[b] - s[a] + 12) % 12) + 1);
  c.asps = (a, sg) => s[a] != null && (A[a] || []).includes(((sg - s[a] + 12) % 12) + 1);
  c.fs = p => !!(R[p] && R[p][SL[s[p]]] === 1);
  c.rel = (a, b) => (R[a] && R[a][b] != null) ? R[a][b] : 0;
  c.v9s = p => { const v = ch.vargas && ch.vargas[9]; if (!v) return null; const x = v.planets[p]; return typeof x === 'number' ? x : (x && x.sign); };
  c.day = () => { const pc = ch.panchang || {}, ms = ch.input && ch.input.ms; return pc.sunrise != null && pc.sunset != null ? ms >= pc.sunrise && ms < pc.sunset : c.h(0) >= 7; };
  c.male = () => /^m/i.test(String((ch.input && ch.input.gender) || (ch.meta && ch.meta.gender) || ''));
  c.female = () => /^f/i.test(String((ch.input && ch.input.gender) || (ch.meta && ch.meta.gender) || ''));
  c.ar = () => Array.isArray(ch.arudha) && typeof ch.arudha[0] === 'number' ? ch.arudha[0] : null;   // ch.arudha[0] = Arudha Lagna sign
  return c;
}
G._ctx = mkCtx;

/* ------------------------------------------------------------ timing ----- */
function cache(ch, k) {
  if (!Object.prototype.hasOwnProperty.call(ch, k)) { try { Object.defineProperty(ch, k, { value: {}, enumerable: false, configurable: true, writable: true }); } catch (e) { return {}; } }
  return ch[k];
}
function span(ch) { const t0 = ch.input && ch.input.ms != null ? ch.input.ms : ch.vim.mds[0].start; return { t0, t1: t0 + 100 * YMS }; }
function dashaRows(ch) {
  if (ch._gdwbRows) return ch._gdwbRows;
  const Jy = J(), rows = [], { t0, t1 } = span(ch);
  (ch.vim && ch.vim.mds || []).forEach((m, i) => {
    if (m.end <= t0 || m.start >= t1) return;
    let ads = [];
    try { ads = Jy.subPeriods(ch.vim.seq, m.lord, m.start, m.end - m.start) || []; } catch (e) { ads = []; }
    rows.push({ md: m.lord, n: rows.length + 1, start: Math.max(m.start, t0), end: m.end, ads: ads.filter(a => a.end > t0).map(a => ({ ad: a.lord, start: Math.max(a.start, t0), end: a.end })) });
  });
  try { Object.defineProperty(ch, '_gdwbRows', { value: rows, enumerable: false, configurable: true }); } catch (e) { /* frozen */ }
  return rows;
}
function natalTiming(ch, ref, pids) {
  if (!pids.length) return { lifelong: true };
  const set = new Set(pids), rows = dashaRows(ch), mds = [], ads = [];
  let now = null;
  rows.forEach(m => {
    if (set.has(m.md)) mds.push({ md: m.md, start: m.start, end: m.end });
    m.ads.forEach(a => {
      if (set.has(a.ad) || set.has(m.md)) {
        const both = set.has(a.ad) && set.has(m.md);
        if (a.end > ref && (both || set.has(a.ad))) ads.push({ md: m.md, ad: a.ad, start: a.start, end: a.end, both });
      }
      if (ref >= a.start && ref < a.end) now = { md: m.md, ad: a.ad, mdIn: set.has(m.md), adIn: set.has(a.ad), start: a.start, end: a.end };
    });
  });
  return { mds, ads: ads.slice(0, 5), now, active: !!(now && (now.mdIn || now.adIn)) };
}
function dashaMatches(ch, ref, r, c) {
  const D = G.data(), rows = dashaRows(ch), out = [];
  const pre = r.pre != null ? D.fx[r.pre] : null;
  if (pre && !pre(c)) return { formed: false, why: 'natal condition not met' };
  const dx = r.dx != null ? D.fx[r.dx] : null;
  rows.forEach(m => {
    if (r.lvl === 'md') {
      const ok = dx ? !!safe(() => dx(c, m.md, null, m.n)) : m.md === r.md;
      if (ok) out.push({ md: m.md, ad: null, start: m.start, end: m.end });
    } else {
      m.ads.forEach(a => {
        const ok = dx ? !!safe(() => dx(c, m.md, a.ad, m.n)) : (m.md === r.md && a.ad === r.ad);
        if (ok) out.push({ md: m.md, ad: a.ad, start: a.start, end: a.end });
      });
    }
  });
  if (!out.length) return { formed: false, why: 'no such period between birth and age 100' };
  const now = out.find(w => ref >= w.start && ref < w.end) || null;
  const next = out.filter(w => w.start > ref).slice(0, 3);
  return { formed: true, windows: out, now, next, active: !!now };
}
function safe(f) { try { return f(); } catch (e) { return false; } }
const HORIZON = { 0: 1.2, 1: 0.09, 2: 2.2, 3: 1.2, 4: 6, 5: 1.2, 6: 15, 7: 9.5, 8: 9.5 };
const LOOKBACK = { 0: 0.15, 1: 0.02, 2: 0.7, 3: 0.3, 4: 1.5, 5: 0.4, 6: 3, 7: 2, 8: 2 };   // years: longer than the longest stay in one sign, so a running window shows its true start
function segsFor(ch, pid, ref) {
  const C = cache(ch, '_gdwbSeg'), k = pid + '|' + Math.floor(ref / DAY);
  if (C[k]) return C[k];
  let S = [];
  try { S = J().signSegments ? (J().signSegments(pid, ref - LOOKBACK[pid] * YMS, ref + HORIZON[pid] * YMS, ch.mode) || []) : []; } catch (e) { S = []; }
  C[k] = S;
  return S;
}
function transitWindows(ch, ref, pid, test) {
  const S = segsFor(ch, pid, ref).filter(x => x.end > ref && test(x.sign));
  const merged = [];
  S.forEach(x => { const l = merged[merged.length - 1]; if (l && l.sign === x.sign && Math.abs(l.end - x.start) < DAY) l.end = x.end; else merged.push({ start: x.start, end: x.end, sign: x.sign }); });
  const now = merged.find(w => ref >= w.start && ref < w.end) || null;
  return { formed: merged.length > 0, now, next: merged.filter(w => w.start > ref).slice(0, 3), active: !!now, horizon: HORIZON[pid] };
}
function taraWindows(ch, ref) {
  const C = cache(ch, '_gdwbTara'), k = Math.floor(ref / DAY);
  if (C[k]) return C[k];
  const Jy = J(), birthNak = Math.floor(norm(ch.planets[1].lon) / (360 / 27)), out = [];
  const nakAt = ms => { try { return Math.floor(norm(Jy.sidLon(1, ms, ch.mode)) / (360 / 27)) % 27; } catch (e) { return null; } };
  let cur = null;
  for (let t = ref - 2 * DAY; t <= ref + 30 * DAY; t += 3600000) {
    const n = nakAt(t); if (n == null) break;
    if (cur && cur.nak === n) { cur.end = t + 3600000; continue; }
    if (cur) out.push(cur);
    const cnt = ((n - birthNak + 27) % 27) + 1;
    cur = { nak: n, start: t, end: t + 3600000, count: cnt, tara: (cnt % 9) || 9, cycle: Math.ceil(cnt / 9) };
  }
  if (cur) out.push(cur);
  C[k] = out;
  return out;
}

/* ------------------------------------------------------------ analysis --- */
function digLabel(c, p) { return c.ex(p) ? 'exalted' : c.deb(p) ? 'debilitated' : c.own(p) ? 'own sign' : ''; }
function strengthOf(ch, r, c1, memoV) {
  const D = G.data(), f = D.fx[r.f], forming = (r.pl || []).concat(resolvedLords(c1, r)).filter((v, i, a) => v <= 8 && a.indexOf(v) === i);
  const held = [1];
  if (r.vp) VARGAS.forEach(v => {
    const key = r.f + '|' + v;
    if (!(key in memoV)) { const C = mkCtx(ch, v); memoV[key] = C ? !!safe(() => f(C, null, null, null)) : false; }
    if (memoV[key]) held.push(v);
  });
  const vgt = forming.some(p => ch.planets[p] && ch.planets[p].vargottama);
  let level = 'ordinary'; const why = ['Condition met in the Rasi chart (D1).'];
  if (!r.vp) why.push('This condition uses birth-only factors (nakshatra, bindus, upagrahas, Moon phase, day/night or a divisional position), so it is not re-tested per varga.');
  if (held.includes(9)) { level = 'strong'; why.push('The same condition is also met in the Navamsa (D9).'); }
  const others = held.filter(v => v !== 1 && v !== 9);
  if (held.includes(9) && others.length && vgt) { level = 'maha'; why.push(`Met in D1, D9 and ${others.map(v => 'D' + v).join(', ')}, with ${forming.filter(p => ch.planets[p].vargottama).map(PL).join(', ')} vargottama.`); }
  const facts = forming.map(p => {
    const st = (ch.strength || [])[p], ratio = st && (st.ratio || (st.shad && st.shad.ratio));
    const dg = digLabel(c1, p) || ((ch.planets[p].dignity && ch.planets[p].dignity.name) || '');
    return `${PL(p)}: ${dg || 'sign ' + SGF[ch.planets[p].sign]}${ch.planets[p].combust ? ', combust' : ''}${ch.planets[p].retro ? ', retrograde' : ''}${ratio ? `, Shadbala ${ratio.toFixed(2)}× required` : ''}`;
  });
  return { level, why, held, forming, facts };
}
function resolvedLords(c, r) { return (r.lh || []).map(h => c.L(h)); }
function weakening(ch, c1, forming) {
  const C9 = mkCtx(ch, 9), out = [];
  forming.forEach(p => {
    if (p > 6) return;
    if (c1.deb(p)) out.push(`${PL(p)} debilitated in D1`);
    if (ch.planets[p].combust) out.push(`${PL(p)} combust`);
    if (C9 && C9.deb(p)) out.push(`${PL(p)} debilitated in the Navamsa`);
    const m = MAL.filter(x => x !== p && (c1.s[x] === c1.s[p] || c1.asp(x, p)));
    if (m.length) out.push(`${PL(p)} with/aspected by ${m.map(PL).join(', ')}`);
  });
  return out;
}
const GDWR_LINK = [[/kemadruma/i, 'WR-KEMADRUMA'], [/gaja\s*-?kesari/i, 'WR-GAJAKESARI'], [/s[h]?akata/i, 'WR-SHAKATA'], [/budha\s*-?aditya|nipuna/i, 'WR-BUDHADITYA'],
  [/guru\s*-?chand[a]?l/i, 'WR-GURUCHANDAL'], [/grahan/i, 'WR-GRAHAN'], [/shrapit/i, 'WR-SHRAPIT'], [/pit(r|ru)a?\s*dosh/i, 'WR-PITRA'], [/kala?\s*-?sarpa|kaal\s*sarp/i, 'WR-KALASARPA'],
  [/mangal|manglik|kuja\s*dosh/i, 'WR-MANGAL'], [/vipar[ie]ta|harsha|sarala|vimala/i, 'WR-VIPARITA'], [/neecha\s*bhanga/i, 'WR-NEECHABHANGA']];
function gdwrVerdict(name, ch, ref) {
  const hit = GDWR_LINK.find(x => x[0].test(name || '')); if (!hit || !root.GDWR) return null;
  try {
    const A = root.GDWR.analyse(ch, ref); if (!A) return null;
    const x = A.rules.find(y => y.r.id === hit[1]); if (!x) return null;
    const i = x.insts.find(z => z.formed === true) || x.insts[0];
    return { id: hit[1], name: x.r.name, formed: i ? i.formed : null, verdict: i ? i.verdict : null };
  } catch (e) { return null; }
}

/* GDZ (0009): the transit scans behind G.analyse, split into small jobs (one planet each) that the
   app runs in idle time before the panel is drawn, so no single step holds the page for long.
   The results go into the same per-chart caches G.analyse reads; nothing else changes. */
G.prewarm = function (ch, ref) {
  const D = G.data(); if (!D || !ch || !ch.planets) return [];
  ref = ref || Date.now();
  const P = new Set();
  D.rules.forEach(r => { if (r.kind === 'g') P.add(r.gp); else if (r.kind === 'b') P.add(r.bp); });
  const jobs = [...P].filter(p => p != null).sort((a, b) => a - b).map(pid => () => segsFor(ch, pid, ref));
  if (D.rules.some(r => r.kind === 't')) jobs.push(() => taraWindows(ch, ref));
  return jobs;
};
G.analyse = function (ch, ref) {
  const D = G.data(); if (!D || !ch || !ch.planets) return null;
  ref = ref || Date.now();
  const dayKey = Math.floor(ref / DAY);
  if (G._memo && G._memo.ch === ch && G._memo.day === dayKey) return G._memo.A;
  const c1 = mkCtx(ch, 1);
  const val = new Array(D.fx.length);
  const evf = i => { if (val[i] === undefined) val[i] = !!safe(() => D.fx[i](c1, null, null, null)); return val[i]; };
  const memoV = {}, items = [];
  const byF = {};
  D.rules.forEach((r, idx) => {
    if (r.kind === 'n' && r.f != null) (byF[r.f] = byF[r.f] || []).push(idx);
  });
  let tara = null;
  D.rules.forEach((r, idx) => {
    let it = null;
    if (r.kind === 'n') {
      if (r.f == null || !evf(r.f)) return;
      const st = strengthOf(ch, r, c1, memoV);
      const tone = r.tone || '';
      const weak = tone !== 'b' ? weakening(ch, c1, st.forming) : [];
      const peers = (byF[r.f] || []).filter(j => j !== idx).map(j => D.rules[j]);
      // a conflict = another SOURCE gives the opposite result for the same condition on a shared life area
      // (sections of one source about different topics are not conflicts)
      const shares = p => { const a = r.ar || [], b = p.ar || []; return (!a.length && !b.length) || a.some(x => b.includes(x)); };
      const conflict = peers.filter(p => p.src !== r.src && shares(p) && ((p.tone === 'g' && tone === 'b') || (p.tone === 'b' && tone === 'g')));
      it = { idx, r, st, weak, peers, conflict, time: natalTiming(ch, ref, st.forming), wr: gdwrVerdict(r.name, ch, ref) };
      it.active = !!it.time.active;
    } else if (r.kind === 'd') {
      const m = dashaMatches(ch, ref, r, c1); if (!m.formed) return;
      it = { idx, r, time: m, active: m.active, st: { level: null, forming: [r.md, r.ad].filter(x => x != null) } };
      it.weak = [];
    } else if (r.kind === 'g') {
      const ms = ch.planets[1].sign;
      const w = transitWindows(ch, ref, r.gp, sg => ((sg - ms + 12) % 12) + 1 === r.gh); if (!w.formed) return;
      it = { idx, r, time: w, active: w.active, weak: [], st: { level: null, forming: [r.gp] } };
    } else if (r.kind === 'b') {
      const bav = ch.av && ch.av.bav && ch.av.bav[r.bp]; if (!bav) return;
      const w = transitWindows(ch, ref, r.bp, sg => bav[sg] === r.bn); if (!w.formed) return;
      it = { idx, r, time: w, active: w.active, weak: [], st: { level: null, forming: [r.bp] } };
    } else if (r.kind === 't') {
      tara = tara || taraWindows(ch, ref);
      const W = tara.filter(x => x.tara === r.tn && (!r.cy || x.cycle === r.cy) && x.end > ref);
      if (!W.length) return;
      const now = W.find(x => ref >= x.start && ref < x.end) || null;
      it = { idx, r, time: { now, next: W.filter(x => x.start > ref).slice(0, 3), active: !!now }, active: !!now, weak: [], st: { level: null, forming: [1] } };
    }
    if (it) items.push(it);
  });
  const counts = { rules: D.rules.length, formed: items.length, active: items.filter(i => i.active).length,
                   natal: items.filter(i => i.r.kind === 'n').length, dasha: items.filter(i => i.r.kind === 'd').length,
                   transit: items.filter(i => ['g', 'b', 't'].includes(i.r.kind)).length,
                   strong: items.filter(i => i.st.level === 'strong').length, maha: items.filter(i => i.st.level === 'maha').length,
                   weakened: items.filter(i => i.weak && i.weak.length).length, conflicts: items.filter(i => i.conflict && i.conflict.length).length,
                   conditionsTrue: val.filter(Boolean).length };
  const A = { data: D, ref, items, counts, c1 };
  G._memo = { ch, day: dayKey, A };
  return A;
};

/* Birth-chart rules only, formation + strength level, no timing: used by the
   100,000-chart reference sample (pipeline/reference_sample.mjs) to count how
   often each rule forms. Same evaluator and strength rule as analyse(). */
G.natalScan = function (ch) {
  const D = G.data(); if (!D || !ch || !ch.planets) return [];
  const c1 = mkCtx(ch, 1), val = new Array(D.fx.length), memoV = {}, out = [];
  D.rules.forEach(r => {
    if (r.kind !== 'n' || r.f == null) return;
    if (val[r.f] === undefined) val[r.f] = !!safe(() => D.fx[r.f](c1, null, null, null));
    if (!val[r.f]) return;
    const st = strengthOf(ch, r, c1, memoV);
    out.push([r.id, st.level === 'maha' ? 2 : st.level === 'strong' ? 1 : 0]);
  });
  return out;
};

/* ------------------------------------------------------------ UI --------- */
const LEVEL = { ordinary: ['Ordinary', 'neu', 'Rasi only — encyclopedia scale: “40% results”'], strong: ['Strong', 'accent', 'Rasi + Navamsa — encyclopedia scale: “70% results”'], maha: ['Maha', 'good', 'several vargas + vargottama — encyclopedia scale: “100% results”'] };
function srcLink(D, src, ref) {
  const S = D.sources[src] || {};
  const m = /^([^\s:\[]+)/.exec(ref || ''), path = m ? m[1] : '';
  if (S.repo && S.commit && /\//.test(S.repo) && !/pypi/.test(S.url || '') && path && !/\.whl/.test(path)) {
    const base = { SV9: '', VA: '', VJ: 'public/assets/database/', PJ: '', NV: '', AS: '', ND: '' }[src] || '';
    return `https://github.com/${S.repo}/blob/${S.commit}/${base}${path}`;
  }
  return S.url || '#';
}
function winTxt(w) { return `${fmt(w.start)} – ${fmt(w.end)}`; }
function timingHTML(it, ref) {
  const r = it.r, T = it.time;
  const mark = (s, e) => ref >= s && ref < e ? ' ' + pill('running', 'warn') : e < ref ? ' ' + pill('past', 'neu') : '';
  if (r.kind === 'n') {
    if (T.lifelong) return '<div class="hint">No planet is named in this condition (Lagna, sign or upagraha only), so it describes the whole life and has no dasha trigger.</div>';
    const md = T.mds.map(m => `<li>${esc(PL(m.md))} Mahadasha: ${winTxt(m)}${mark(m.start, m.end)}</li>`).join('');
    const ad = T.ads.map(a => `<li>${esc(PL(a.md))}–${esc(PL(a.ad))}: ${winTxt(a)}${a.both ? ' ' + pill('MD + AD', 'accent') : ''}${mark(a.start, a.end)}</li>`).join('');
    const now = T.now ? `<div>Now: ${esc(PL(T.now.md))}–${esc(PL(T.now.ad))} until ${fmt(T.now.end)} ${T.now.mdIn && T.now.adIn ? pill('active (MD + AD)', 'warn') : T.now.mdIn ? pill('active (MD)', 'warn') : T.now.adIn ? pill('touched (AD)', 'warn') : pill('not running now', 'neu')}</div>` : '';
    return `${now}${md ? `<div class="hint" style="margin-top:4px">Mahadashas of ${esc(it.st.forming.map(PL).join(', '))}:</div><ul style="margin:2px 0 0 18px">${md}</ul>` : `<div class="hint">${esc(it.st.forming.map(PL).join(', '))} ${it.st.forming.length > 1 ? 'have' : 'has'} no Mahadasha between birth and age 100; results come in their Antardashas.</div>`}${ad ? `<div class="hint" style="margin-top:4px">Next Antardashas:</div><ul style="margin:2px 0 0 18px">${ad}</ul>` : ''}<div class="hint" style="margin-top:4px">Timing rule: the result is delivered in the dasha periods of the planets that form it (the encyclopedia's general rule, Introduction p.4, also used by the yoga cards).</div>`;
  }
  if (r.kind === 'd') {
    const L = (T.windows || []).map(w => `<li>${esc(PL(w.md))}${w.ad != null ? '–' + esc(PL(w.ad)) : ' Mahadasha'}: ${winTxt(w)}${mark(w.start, w.end)}</li>`).join('');
    return `<div>${T.now ? pill('running now', 'warn') + ' until ' + fmt(T.now.end) : T.next && T.next.length ? 'Next: ' + winTxt(T.next[0]) : 'All matching periods are in the past.'}</div><ul style="margin:4px 0 0 18px">${L}</ul>`;
  }
  if (r.kind === 'g' || r.kind === 'b') {
    const L = [T.now].concat(T.next || []).filter(Boolean).map(w => `<li>${esc(PL(r.gp != null ? r.gp : r.bp))} in ${esc(SGF[w.sign])}: ${winTxt(w)}${mark(w.start, w.end)}</li>`).join('');
    return `<div>${T.now ? pill('in force now', 'warn') : 'Next window:'}</div><ul style="margin:4px 0 0 18px">${L}</ul><div class="hint">Transit windows from the app's ephemeris (looked ahead ${T.horizon} years). Vedha (obstruction) is not applied by these source entries.</div>`;
  }
  if (r.kind === 't') {
    const L = [T.now].concat(T.next || []).filter(Boolean).map(w => `<li>Moon in nakshatra ${w.nak + 1} (${TARA[w.tara - 1]} tara, cycle ${w.cycle}): ${fmt(w.start)} ${new Date(w.start).toTimeString().slice(0, 5)} – ${fmt(w.end)} ${new Date(w.end).toTimeString().slice(0, 5)}${mark(w.start, w.end)}</li>`).join('');
    return `<div>${T.now ? pill('today', 'warn') : 'Next:'}</div><ul style="margin:4px 0 0 18px">${L}</ul>`;
  }
  return '';
}
function cardHTML(A, it) {
  const D = A.data, r = it.r, S = D.sources[r.src] || {}, ref = A.ref;
  const T = TONE[r.tone || ''];
  const lv = it.st && it.st.level ? LEVEL[it.st.level] : null;
  const status = it.active ? pill(r.kind === 'n' ? 'dasha running now' : 'in force now', 'warn') : '';
  const also = (r.also || []).map(a => `<li>${esc((D.sources[a.src] || {}).name || a.src)} — <a href="${esc(srcLink(D, a.src, a.ref))}" target="_blank" rel="noopener noreferrer">${esc(a.ref)}</a></li>`).join('');
  const refBox = `<details open><summary><b>Rule reference</b> ${pill(r.src, 'neu', S.license)} <span class="hint">${esc(r.book || '')}</span></summary><div class="in" style="padding:8px;display:grid;gap:3px">
    <div><span class="hint">Condition:</span> ${esc(r.cond)}</div>
    <div><span class="hint">Source:</span> ${esc(S.name || r.src)} — <a href="${esc(srcLink(D, r.src, r.ref))}" target="_blank" rel="noopener noreferrer">${esc(r.ref)}</a> <span class="hint">(${esc(S.license || '')}${S.commit ? ', commit ' + esc(String(S.commit).slice(0, 7)) : ''})</span></div>
    ${r.note ? `<div class="hint">${esc(r.note)}</div>` : ''}${also ? `<div class="hint">The same text is also published by:</div><ul style="margin:0 0 0 18px">${also}</ul>` : ''}</div></details>`;
  const effect = `<div style="margin:6px 0">${esc(r.text)}</div>${r.hi ? `<details><summary class="hint">हिन्दी</summary><div lang="hi" style="padding:4px 0">${esc(r.hi)}</div></details>` : ''}`;
  let strength = '';
  if (r.kind === 'n' && lv) {
    const vr = it.st.held.length > 1 ? it.st.held.filter(v => v !== 1).map(v => pill('D' + v, v === 9 ? 'accent' : 'neu')).join(' ') : '<span class="hint">no divisional chart besides D1</span>';
    strength = `<details><summary><b>Strength</b> ${pill(lv[0], lv[1])} <span class="hint">${esc(lv[2])}</span></summary><div class="in" style="padding:8px;display:grid;gap:3px">${it.st.why.map(w => `<div>${esc(w)}</div>`).join('')}<div><span class="hint">Also met in:</span> ${vr}</div>${it.st.facts.length ? `<div class="hint">Forming planets (the app's own dignity and Shadbala):</div><ul style="margin:0 0 0 18px">${it.st.facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}</div></details>`;
  } else {
    strength = `<details><summary><b>Strength</b> <span class="hint">${r.kind === 'd' ? 'set by the dasha lord\'s natal state, quoted in the text' : 'time-based rule; strength is not graded'}</span></summary><div class="in hint" style="padding:8px">${r.kind === 'd' ? 'Classical dasha texts grade the result by the lord\'s natal dignity, house and associations. Where the text states such conditions they are quoted above; the forming planets\' dignity: ' + esc((it.st.forming || []).map(p => PL(p) + ' ' + (digLabel(A.c1, p) || SGF[A.c1.s[p]])).join('; ')) + '.' : 'The source states the result for the period; no grading is given.'}</div></details>`;
  }
  const cParts = [];
  if (it.weak && it.weak.length) cParts.push(`<div><b>General weakening present</b> <span class="hint">(encyclopedia Introduction p.4)</span>: ${esc(it.weak.join('; '))}</div>`);
  else if (r.kind === 'n' && r.tone !== 'b') cParts.push('<div class="hint">None of the general weakening factors applies (no forming planet debilitated, combust, or with/aspected by a natural malefic).</div>');
  if (r.kind === 'n' && r.tone === 'b') cParts.push('<div class="hint">Unfavourable result: the general weakening rule is applied to favourable results only. See the other sources below for differing views.</div>');
  if (it.wr) cParts.push(`<div>Matching web-sourced rule <b>${esc(it.wr.name)}</b> (${esc(it.wr.id)}): ${it.wr.formed === true ? 'verdict ' + pill(it.wr.verdict || '?', it.wr.verdict === 'cancelled' ? 'good' : 'warn') + ' — its cancellation conditions are checked in the Web-sourced rules section.' : 'not formed by that section\'s stricter definition.'}</div>`);
  if (it.conflict && it.conflict.length) cParts.push(`<div>${pill('conflict', 'bad')} ${it.conflict.length} rule${it.conflict.length > 1 ? 's' : ''} from another source give${it.conflict.length > 1 ? '' : 's'} the opposite result for the same condition on the same life area (${esc(it.conflict.map(p => p.id).join(', '))}, listed below). Both are kept.</div>`);
  if (r.note && /text itself states further conditions/.test(r.note)) cParts.push('<div class="hint">The text names its own conditions for good or bad results (sign, house, association). Read them against the chart; they are quoted, not evaluated.</div>');
  const cancel = `<details><summary><b>Cancellations</b> ${it.weak && it.weak.length ? pill('weakened', 'warn') : ''}${it.conflict && it.conflict.length ? ' ' + pill('conflict', 'bad') : ''}</summary><div class="in" style="padding:8px;display:grid;gap:4px">${cParts.join('') || '<div class="hint">The source gives no cancellation for this rule.</div>'}</div></details>`;
  const peers = it.peers && it.peers.length ? `<details><summary class="hint">Same condition in other sources (${it.peers.length})</summary><div class="in" style="padding:8px;display:grid;gap:6px">${it.peers.slice(0, 12).map(p => `<div>${pill(p.src, 'neu')} ${pill(TONE[p.tone || ''][0], TONE[p.tone || ''][1])} <span class="hint">${esc(p.book)}</span><br>${esc(p.text.length > 420 ? p.text.slice(0, 420) + '…' : p.text)}</div>`).join('')}</div></details>` : '';
  const time = `<details${it.active ? ' open' : ''}><summary><b>Delivery timeframe</b> ${status}</summary><div class="in" style="padding:8px">${timingHTML(it, ref)}</div></details>`;
  return `<div class="card" data-gdwb-rule="${esc(r.id)}" data-gdwb-kind="${r.kind}" style="padding:12px">
    <h3 style="margin:0 0 4px;font-size:15px">${esc(r.name || r.cond)}</h3>
    <div style="display:flex;flex-wrap:wrap;gap:4px;margin-bottom:4px">${pill(KIND[r.kind], 'neu')} ${pill(T[0], T[1], r.tsrc === 'source' ? 'nature stated by the source' : 'estimated from the wording of the text')} ${lv ? pill(lv[0], lv[1]) : ''} ${status} ${(r.ar || []).map(a => pill(AREA[a] || a, 'neu')).join(' ')}</div>
    ${effect}${r.kind === 'n' && root.GDRK ? root.GDRK.webLine(it) : ''}${refBox}${strength}${cancel}${time}${peers}</div>`;
}
const PAGE = 30;
function filtered(A, F) {
  const q = (F.q || '').toLowerCase().trim();
  return A.items.filter(it => {
    const r = it.r;
    if (F.src && r.src !== F.src) return false;
    if (F.kind && r.kind !== F.kind) return false;
    if (F.area && !(r.ar || []).includes(F.area)) return false;
    if (F.tone && (r.tone || '') !== F.tone) return false;
    if (F.only === 'active' && !it.active) return false;
    if (F.only === 'strong' && !['strong', 'maha'].includes(it.st.level)) return false;
    if (F.only === 'conflict' && !(it.conflict && it.conflict.length)) return false;
    if (q && !((r.name || '') + ' ' + r.text + ' ' + (r.cond || '') + ' ' + (r.book || '') + ' ' + (r.hi || '')).toLowerCase().includes(q)) return false;
    return true;
  }).sort((a, b) => (b.active - a.active) || ((b.st.level === 'maha') - (a.st.level === 'maha')) || ((b.st.level === 'strong') - (a.st.level === 'strong')) || a.idx - b.idx);
}
G.panelHTML = function (ch, ref) {
  const A = G.analyse(ch, ref);
  if (!A) return '<p class="hint">The web rule library is not available in this build.</p>';
  const D = A.data, st = D.stats, C = A.counts;
  const srcN = Object.keys(D.sources).length;
  const head = `<p class="hint" style="margin:0 0 8px"><b>${st.rules_total.toLocaleString()}</b> rules from ${srcN} open-source Jyotish databases on GitHub and PyPI (${Object.entries(st.by_source).map(([k, v]) => `${k} ${v.toLocaleString()}`).join(', ')}), covering ${st.distinct_natal_conditions.toLocaleString()} distinct birth-chart conditions plus dasha, transit and tarabala rules. Another ${st.merged_copies_total.toLocaleString()} word-for-word copies were merged into the rule they copy (their Hindi translations kept: ${st.with_hindi.toLocaleString()} rules have Hindi). All of them were evaluated on this chart: <b>${C.formed.toLocaleString()}</b> apply (${C.natal} birth-chart, ${C.dasha} dasha, ${C.transit} transit/tarabala within the look-ahead), <b>${C.active}</b> are running now. ${st.not_encoded_total} source entries were not applied because their condition is vague or missing; the report lists each one with its reason.</p>`;
  const sum = `<div style="display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px">${pill(C.formed + ' apply', 'neu')} ${pill(C.active + ' running now', 'warn')} ${pill(C.maha + ' Maha', 'good')} ${pill(C.strong + ' Strong', 'accent')} ${pill(C.weakened + ' weakened', 'warn')} ${pill(C.conflicts + ' with conflicting sources', 'bad')}</div>`;
  const opt = (id, lab, L) => `<label class="hint">${lab} <select id="${id}"><option value="">all</option>${L.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join('')}</select></label>`;
  const filt = `<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 8px">
    <input id="gdwbQ" type="search" placeholder="Search rules (English or हिन्दी)…" style="min-width:220px">
    ${opt('gdwbSrc', 'Source', Object.entries(D.sources).map(([k, s]) => [k, k + ' — ' + s.name.split(':')[0]]))}
    ${opt('gdwbKind', 'Type', Object.entries(KIND))}
    ${opt('gdwbArea', 'Area', Object.entries(AREA))}
    ${opt('gdwbTone', 'Result', [['g', 'favourable'], ['b', 'unfavourable'], ['m', 'mixed']])}
    ${opt('gdwbOnly', 'Show', [['active', 'running now'], ['strong', 'Strong / Maha'], ['conflict', 'with conflicting sources']])}
    <span class="hint" id="gdwbCount"></span></div>`;
  const srcList = Object.entries(D.sources).map(([k, s]) => `<li><b>${esc(k)}</b> <a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.name)}</a> — ${esc(s.license)}${s.commit ? ', commit ' + esc(String(s.commit).slice(0, 10)) : ''}; ${(st.by_source[k] || 0).toLocaleString()} rules. <span class="hint">${esc(s.note)}</span></li>`).join('');
  const excl = (st.excluded_sources || []).map(x => `<li>${esc(x.repo)} <span class="hint">(${esc(x.license)})</span>: ${esc(x.reason)}</li>`).join('');
  return `<div id="gdwbPanel">${head}${sum}${filt}<div class="grid g2" id="gdwbGrid"></div>
    <div style="margin:10px 0"><button type="button" class="btn" id="gdwbMore">Show more</button></div>
    <details style="margin-top:10px"><summary><b>Sources and licences</b> <span class="hint">(${srcN})</span></summary><div class="in" style="padding:10px"><ul style="margin:0 0 0 18px;display:grid;gap:4px">${srcList}</ul><div class="hint" style="margin-top:6px">Not used:</div><ul style="margin:0 0 0 18px">${excl}</ul></div></details>
    <div class="hint" style="margin-top:8px">Houses are whole-sign from the Lagna, as the source projects compute them. saravali9 aspects are full aspects only (7th for all, plus 4th/8th Mars, 5th/9th Jupiter, 3rd/10th Saturn). Other sources use the app's graha drishti. “Result” is the nature the source states (VedAstro) or, if it states none, an estimate from the wording (marked as such). Statements about hardship are quoted classical claims, not predictions.</div></div>`;
};
function bind(el, A) {
  const F = {}; let shown = 0, list = [];
  const grid = el.querySelector('#gdwbGrid'), more = el.querySelector('#gdwbMore'), cnt = el.querySelector('#gdwbCount');
  const draw = reset => {
    if (reset) { list = filtered(A, F); shown = 0; grid.innerHTML = ''; }
    const add = list.slice(shown, shown + PAGE).map(it => cardHTML(A, it)).join('');
    grid.insertAdjacentHTML('beforeend', add); shown = Math.min(list.length, shown + PAGE);
    if (cnt) cnt.textContent = `${shown} of ${list.length} shown`;
    if (more) more.style.display = shown < list.length ? '' : 'none';
  };
  [['gdwbQ', 'q'], ['gdwbSrc', 'src'], ['gdwbKind', 'kind'], ['gdwbArea', 'area'], ['gdwbTone', 'tone'], ['gdwbOnly', 'only']].forEach(([id, k]) => {
    const x = el.querySelector('#' + id); if (!x) return;
    x.addEventListener(id === 'gdwbQ' ? 'input' : 'change', () => { F[k] = x.value; draw(true); });
  });
  if (more) more.addEventListener('click', () => draw(false));
  draw(true);
}
G.render = function (ch, ref) {
  const el = typeof document !== 'undefined' && document.getElementById('gdWebBulk'); if (!el || !ch) return;
  try { el.innerHTML = G.panelHTML(ch, ref || Date.now()); const A = G.analyse(ch, ref || Date.now()); if (A) bind(el, A); }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdwb.render', e); el.innerHTML = '<p class="hint">The web rule library could not be computed for this chart.</p>'; }
};
G.summaryHTML = function (ch, ref) {
  try {
    const A = G.analyse(ch, ref); if (!A) return '';
    const C = A.counts;
    const top = A.items.filter(i => i.r.kind === 'n' && i.st.level === 'maha').slice(0, 6);
    const run = A.items.filter(i => i.r.kind === 'd' && i.active).slice(0, 4);
    return `<div id="gdwbSummary" style="margin-top:8px"><div class="hint" style="margin-bottom:4px">Web rule library: ${C.formed.toLocaleString()} of ${C.rules.toLocaleString()} open-source rules apply, ${C.active} running now — <a href="#" data-gdwb-open="1">open the library</a></div>
      ${top.length ? `<div><span class="hint">Maha strength:</span> ${top.map(i => pill(i.r.name || i.r.cond, 'good', i.r.text.slice(0, 200))).join(' ')}</div>` : ''}
      ${run.length ? `<div><span class="hint">Dasha texts for the running period:</span> ${run.map(i => pill(i.r.name + ' (' + i.r.src + ')', 'warn', i.r.text.slice(0, 200))).join(' ')}</div>` : ''}</div>`;
  } catch (e) { return ''; }
};
if (typeof document !== 'undefined') document.addEventListener('click', e => {
  const a = e.target && e.target.closest && e.target.closest('[data-gdwb-open]'); if (!a) return;
  e.preventDefault();
  const tab = document.querySelector('#tabbar [data-tab="predictions"]'); if (tab) tab.click();
  setTimeout(() => { const b = document.querySelector('#secRail [data-goto="s-webbulk"]'); if (b) b.click();
    else { const sec = document.getElementById('s-webbulk'); if (sec && sec.scrollIntoView) sec.scrollIntoView({ behavior: 'smooth' }); } }, 60);
});
G.reportLines = function (ch, ref) {
  try {
    const A = G.analyse(ch, ref); if (!A) return [];
    const D = A.data, C = A.counts;
    const L = [`Web rule library: ${C.formed} of ${C.rules} rules from ${Object.keys(D.sources).length} open-source databases apply; ${C.active} running now; ${C.maha} Maha, ${C.strong} Strong.`];
    const line = it => {
      const t = it.time; let w = '';
      if (it.r.kind === 'n' && t && t.now) w = ` · now ${PL(t.now.md)}-${PL(t.now.ad)}${it.active ? ' (active)' : ''}`;
      if (it.r.kind !== 'n' && t) w = t.now ? ` · in force until ${fmt(t.now.end)}` : t.next && t.next[0] ? ` · next ${fmt(t.next[0].start)}` : '';
      return `- [${it.r.id}] ${it.r.name || it.r.cond}${it.st.level ? ' · ' + it.st.level : ''}${it.weak && it.weak.length ? ' · weakened' : ''}${it.conflict && it.conflict.length ? ' · conflicting sources' : ''}${w} — ${it.r.book}; ${it.r.ref}`;
    };
    A.items.filter(i => i.active).slice(0, 40).forEach(i => L.push(line(i)));
    A.items.filter(i => !i.active && i.r.kind === 'n' && ['maha', 'strong'].includes(i.st.level)).slice(0, 40).forEach(i => L.push(line(i)));
    return L;
  } catch (e) { return []; }
};
})(typeof window !== 'undefined' ? window : globalThis);
