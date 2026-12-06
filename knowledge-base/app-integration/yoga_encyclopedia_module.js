/* ============================================================================
   MYFUTURE · ENCYCLOPEDIA YOGA ENGINE (GDYE)
   ----------------------------------------------------------------------------
   Automatic detection of the yogas printed in "The Complete Encyclopedia of
   Astrological Yogas" (the user's PDF), with strength, cancellation and
   fruitful periods, in the style of the app's own yoga cards.

   Where the rules come from
     knowledge-base/pipeline/yoga_encyclopedia.py  parses the PDF into entries
     knowledge-base/pipeline/yoga_compiler.py      turns each Formation line into
                                                   a condition tree (nothing is
                                                   guessed: a formation is used
                                                   only if EVERY condition line
                                                   compiles)
     knowledge-base/pipeline/yoga_rules.py         writes the rule payload that is
                                                   embedded below as JSON
   What this file does
     * evaluates every compiled formation against the chart the app already
       calculated (ch.planets, ch.asc, ch.vargas, ch.karakas, ch.panchang);
       no astronomy is computed here
     * strength  = the book's own three levels (Introduction p.3-4, Appendix D
       p.245): Ordinary = conditions met in Rasi only; Strong = also met in the
       Navamsa or the entry's own "Strong" line holds; Maha = met across several
       vargas with vargottama, or the entry's own "Maha" line holds. The same
       formation is re-evaluated in each divisional chart the app computes.
     * cancellation = the entry's own Cancellation lines (evaluated where they
       compile, listed for manual checking where they do not) plus the book's
       general weakening rule (Introduction p.4): debilitation or combustion of
       a key planet, malefic aspect/conjunction, weakness in the Navamsa.
     * fruitful periods = the book's general timing rule (Introduction p.4):
       mahadasha of a planet forming the yoga, antardasha of participating
       planets; computed from the app's own Vimshottari tree (ch.vim and
       Jy.subPeriods). The entry's own Timing lines are quoted.
   No probabilities are produced. The book's "40% / 70% / 100% results" scale
   is quoted as the book's statement only.
   ========================================================================== */
(function (root) {
'use strict';
const E = root.GDYE = { version: 1 };
const DAY = 86400000, YMS = 365.2425 * DAY;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const PLF = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SGF = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = ms => { const d = new Date(ms); return `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()}`; };
const ORD = n => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
const PL = i => PLF[i] || '?';
// The book's own groupings: "All benefics (Jupiter, Venus, Mercury, Moon)" (entry 802),
// "All malefics (Sun, Mars, Saturn, Rahu, Ketu)" (entry 386). "Seven planets" = Sun..Saturn (Nabhasa part).
const BEN = [4, 5, 3, 1], MAL = [0, 2, 6, 7, 8], SEVEN = [0, 1, 2, 3, 4, 5, 6], NINE = [0, 1, 2, 3, 4, 5, 6, 7, 8];
const VARGAS = [2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60];
const KARF = { AK: 'Atmakaraka', AmK: 'Amatyakaraka', BK: 'Bhratrikaraka', MK: 'Matrikaraka', PK: 'Putrakaraka', GK: 'Gnatikaraka', DK: 'Darakaraka' };
const BOOK = 'The Complete Encyclopedia of Astrological Yogas';
// node types whose truth depends on where planets stand in the chart being read (D1 or a varga)
const PLACEMENT = { inH: 1, inS: 1, dig: 1, strong: 1, weak: 1, conj: 1, with: 1, asp: 1, inf: 1, mutasp: 1, rel: 1, exch: 1, afflicted: 1, empty: 1, occ: 1, cnt: 1, only: 1, houses: 1, consec: 1, alone: 1, hsign: 1 };
function placementDependent(n) {
  if (!n || typeof n !== 'object') return false;
  if (n.all) return n.all.some(placementDependent);
  if (n.any) return n.any.some(placementDependent);
  return !!PLACEMENT[n.t] && !(n.v && n.v !== 1);
}

/* ------------------------------------------------------------- payload --- */
let DATA = null;
E.data = function () {
  if (DATA) return DATA;
  try { const el = document.getElementById('gd-yoga-enc-data'); DATA = el ? (root.GDZ ? root.GDZ.json('gd-yoga-enc-data') : JSON.parse(el.textContent)) : null; }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdye.data', e); DATA = null; }
  return DATA;
};

/* ------------------------------------------------------------- chart ----- */
function J() { return root.Jy || {}; }
function ctx(ch, v) {
  if (v === 1 || v == null) return { v: 1, sign: ch.planets.map(p => p.sign), asc: ch.asc.sign, ch };
  const V = ch.vargas && ch.vargas[v];
  if (!V || !Array.isArray(V.planets)) return null;
  return { v, sign: V.planets.slice(0, 9), asc: V.asc, ch };
}
const SL = s => (J().SIGNLORD || [2, 5, 3, 1, 0, 3, 5, 2, 4, 6, 6, 4])[((s % 12) + 12) % 12];
const lordOf = (C, h) => SL(C.asc + h - 1);
function digKey(C, p) {
  if (p > 6) return 'node';
  if (C.v === 1) {
    const k = C.ch.planets[p].dignity && C.ch.planets[p].dignity.key;
    if (k === 'rel2' || k === 'rel1') return 'friend';
    if (k === 'rel-1' || k === 'rel-2') return 'enemy';
    if (k === 'rel0') return 'neutral';
    return k || 'neutral';
  }
  const Jy = J(), s = C.sign[p], ex = Jy.EXALT && Jy.EXALT[p] ? Jy.EXALT[p][0] : null;
  if (s === ex) return 'exalted';
  if (ex != null && s === (ex + 6) % 12) return 'debilitated';
  if (Jy.OWN && Jy.OWN[p] && Jy.OWN[p].includes(s)) return 'own';
  const lr = SL(s), r = Jy.REL && Jy.REL[p] ? Jy.REL[p][lr] : 0;
  return r > 0 ? 'friend' : r < 0 ? 'enemy' : 'neutral';
}
const isStrong = (C, p) => ['exalted', 'own', 'moola'].includes(digKey(C, p));
const isWeak = (C, p) => digKey(C, p) === 'debilitated' || (C.v === 1 && !!C.ch.planets[p].combust);
const house = (C, p, from) => ((C.sign[p] - (from === 'moon' ? C.sign[1] : C.asc) + 24) % 12) + 1;
const houseSign = (C, h, from) => ((from === 'moon' ? C.sign[1] : C.asc) + h - 1) % 12;
function aspects(C, a, sign) {
  const A = (J().ASPECTS || {})[a] || [7];
  return A.some(k => (C.sign[a] + k - 1) % 12 === sign);
}
function karOf(C, k) {
  const full = KARF[k]; if (!full) return null;
  const x = (C.ch.karakas || []).find(r => String(r.role || '').startsWith(full));
  return x ? x.id : null;
}
function res(C, s) {
  if (!s) return null;
  if (s.pl) return { ids: [...new Set(s.pl)], any: !!s.anyOf };
  if (s.lord != null) return { ids: [lordOf(C, s.lord)] };
  if (s.lords) return { ids: [...new Set(s.lords.map(h => lordOf(C, h)))] };
  if (s.mix) return { ids: [...new Set(s.mix.pl.concat(s.mix.lords.map(h => lordOf(C, h))))] };
  if (s.kar) { const k = karOf(C, s.kar); return k == null ? null : { ids: [k] }; }
  if (s.kars) { const ks = s.kars.map(k => karOf(C, k)); return ks.some(x => x == null) ? null : { ids: [...new Set(ks)] }; }
  if (s.grp === 'benefic') return { ids: BEN, grp: 1 };
  if (s.grp === 'malefic') return { ids: MAL, grp: 1 };
  if (s.grp === 'seven') return { ids: SEVEN, grp: 1 };
  if (s.grp === 'nine') return { ids: NINE, grp: 1 };
  return null;
}
function quant(R, q, f) {
  const qq = R.any ? (q === 'none' ? 'none' : 'any') : (q || 'all');
  return qq === 'any' ? R.ids.some(f) : qq === 'none' ? !R.ids.some(f) : R.ids.every(f);
}
const pairs = ids => { const o = []; for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) o.push([ids[i], ids[j]]); return o; };

/* ------------------------------------------------------------- evaluator - */
function ev(n, C, X) {
  if (!n) return false;
  if (n.v && n.v !== 1 && C.v !== n.v) {           // condition explicitly in another divisional chart
    const C2 = X.ctx(n.v); if (!C2) return false;
    return ev(n, C2, X);
  }
  let r = false, R, B;
  switch (n.t) {
    case 'and': r = n.all.every(x => ev(x, C, X)); break;
    case 'or': r = n.any.some(x => ev(x, C, X)); break;
    case 'inH': R = res(C, n.s); r = !!R && quant(R, n.q, p => n.h.includes(house(C, p, n.from))); break;
    case 'inS': R = res(C, n.s); r = !!R && quant(R, n.q, p => n.signs.includes(C.sign[p])); break;
    case 'dig': R = res(C, n.s); r = !!R && quant(R, n.q, p => n.d.includes(digKey(C, p))); break;
    case 'strong': R = res(C, n.s); r = !!R && quant(R, n.q, p => isStrong(C, p)); break;
    case 'weak': R = res(C, n.s); r = !!R && quant(R, n.q, p => isWeak(C, p)); break;
    // two house lords that are the same planet (e.g. Mars owning 5th and 10th) are not a "conjunction of lords"
    case 'conj': R = res(C, n.s); r = !!R && R.ids.length > 1 && new Set(R.ids.map(p => C.sign[p])).size === 1; break;
    case 'with': R = res(C, n.s); B = res(C, n.o);
      r = !!R && !!B && quant(R, 'all', p => { const o = B.ids.filter(x => x !== p); if (!o.length) return false; return (n.q === 'any' || B.any) ? o.some(x => C.sign[x] === C.sign[p]) : o.every(x => C.sign[x] === C.sign[p]); });
      break;
    case 'asp': {
      const A = res(C, n.a); if (!A) { r = false; break; }
      let targets;
      if (n.bh) targets = n.bh.map(h => ({ sign: houseSign(C, h, 'lagna'), self: -1 }));
      else { B = res(C, n.b); if (!B) { r = false; break; } targets = B.ids.map(p => ({ sign: C.sign[p], self: p })); }
      const min = n.min || 1;
      r = targets.length > 0 && targets.every(t => { const k = A.ids.filter(a => a !== t.self && aspects(C, a, t.sign)).length; return k >= min && (n.max == null || k <= n.max); });
      break;
    }
    case 'inf': {
      const A = res(C, n.a); if (!A) { r = false; break; }
      if (n.bh) { const ss = n.bh.map(h => houseSign(C, h, 'lagna')); r = quant(A, n.q || 'any', a => ss.some(s => C.sign[a] === s || aspects(C, a, s))); }
      else { B = res(C, n.b); r = !!B && B.ids.every(t => A.ids.some(a => a !== t && (C.sign[a] === C.sign[t] || aspects(C, a, C.sign[t])))); }
      break;
    }
    case 'mutasp': R = res(C, n.s); r = !!R && R.ids.length > 1 && pairs(R.ids).every(([a, b]) => aspects(C, a, C.sign[b]) && aspects(C, b, C.sign[a])); break;
    case 'rel': R = res(C, n.s); r = !!R && R.ids.length > 1 && pairs(R.ids).every(([a, b]) => n.k.includes((C.sign[b] - C.sign[a] + 12) % 12)); break;
    case 'exch': R = res(C, n.s); r = !!R && R.ids.length === 2 && R.ids[0] !== R.ids[1] && SL(C.sign[R.ids[0]]) === R.ids[1] && SL(C.sign[R.ids[1]]) === R.ids[0]; break;
    case 'combust': R = res(C, n.s); r = !!R && quant(R, n.q, p => !!C.ch.planets[p].combust); break;
    case 'retro': R = res(C, n.s); r = !!R && quant(R, n.q, p => !!C.ch.planets[p].retro); break;
    case 'vargottama': R = res(C, n.s); r = !!R && quant(R, n.q, p => !!C.ch.planets[p].vargottama); break;
    case 'afflicted':
      if (n.h) { const ss = n.h.map(h => houseSign(C, h, 'lagna')); r = ss.some(s => MAL.some(m => C.sign[m] === s || aspects(C, m, s))); }
      else { R = res(C, n.s); r = !!R && quant(R, 'all', p => MAL.filter(m => m !== p).some(m => C.sign[m] === C.sign[p] || aspects(C, m, C.sign[p]))); }
      break;
    case 'empty': r = SEVEN.filter(p => !(n.from === 'moon' && p === 1)).every(p => !n.h.includes(house(C, p, n.from))); break;
    case 'occ': {
      let pool = n.grp === 'benefic' ? BEN : n.grp === 'malefic' ? MAL : n.grp === 'nine' ? NINE : SEVEN;
      pool = pool.filter(p => !(n.from === 'moon' && p === 1) && !(n.excl || []).includes(p));
      if (n.only) {
        const occ = [0, 1, 2, 3, 4, 5, 6, 7, 8].filter(p => n.h.includes(house(C, p, n.from)));
        r = occ.length >= (n.n || 1) && occ.every(p => pool.includes(p));
      } else { const k = pool.filter(p => n.h.includes(house(C, p, n.from))).length; r = n.eq ? k === n.n : k >= (n.n || 1); }
      break;
    }
    case 'cnt': {   /* how many of n.pl stand in n.h (from Lagna or Moon): min/max planets, min distinct houses, optional dignity of every participant */
      const part = n.pl.filter(p => n.h.includes(house(C, p, n.from)));
      const hs = new Set(part.map(p => house(C, p, n.from)));
      r = part.length >= (n.min || 1) && (n.max == null || part.length <= n.max) && hs.size >= (n.distinctH || 1)
        && (!n.partDig || part.every(p => n.partDig.includes(digKey(C, p))));
      break;
    }
    case 'only': r = SEVEN.every(p => n.h.includes(house(C, p, n.from || 'lagna'))); break;
    case 'houses': r = new Set(SEVEN.map(p => C.sign[p])).size === n.n; break;
    case 'consec': {
      const occ = [...new Set(SEVEN.map(p => C.sign[p]))];
      const span = Math.min(...occ.map(s0 => Math.max(...occ.map(x => (x - s0 + 12) % 12)) + 1));
      r = span === n.n; break;
    }
    case 'rk': {
      const P = C.ch.planets, ra = P[7].lon, d = SEVEN.map(p => (P[p].lon - ra + 360) % 360);
      r = d.every(x => x > 0 && x < 180) || d.every(x => x > 180 && x < 360); break;
    }
    case 'paksha': { const t = (C.ch.panchang && C.ch.panchang.tithiNo) || 0; r = n.p === 'shukla' ? (t >= 1 && t <= 15) : t > 15; break; }
    case 'tithi': { const t = (C.ch.panchang && C.ch.panchang.tithiNo) || 0; r = n.t2 === 'amavasya' ? t === 30 : t === 15; break; }
    case 'nak': R = res(C, n.s); r = !!R && quant(R, 'all', p => n.naks.includes(C.ch.planets[p].nak && C.ch.planets[p].nak.idx)); break;
    case 'kar': R = res(C, n.s); { const k = karOf(C, n.k); r = !!R && k != null && R.ids.includes(k); } break;
    case 'hsign': r = n.h.every(h => n.signs.includes(houseSign(C, h, 'lagna'))); break;
    case 'alone': R = res(C, n.s); r = !!R && quant(R, 'all', p => SEVEN.filter(x => x !== p).every(x => C.sign[x] !== C.sign[p])); break;
    case 'yoga': r = X.hasYoga(n.name); break;
    default: r = false;
  }
  return n.neg ? !r : r;
}

/* subjects named positively by a rule = the planets that "form" the yoga (for timing) */
function formingPlanets(n, C, out, neg) {
  if (!n || typeof n !== 'object') return out;
  const ng = neg || !!n.neg;
  if (n.t === 'and') n.all.forEach(x => formingPlanets(x, C, out, ng));
  else if (n.t === 'or') { const pick = n.any.find(x => ev(x, C, C.X)) || n.any[0]; formingPlanets(pick, C, out, ng); }
  else if (!ng && n.t === 'cnt') n.pl.filter(p => n.h.includes(house(C, p, n.from))).forEach(p => out.add(p));
  else if (!ng && n.t === 'occ') {
    let pool = n.grp === 'benefic' ? BEN : n.grp === 'malefic' ? MAL : n.grp === 'nine' ? NINE : SEVEN;
    pool.filter(p => !(n.from === 'moon' && p === 1) && !(n.excl || []).includes(p) && n.h.includes(house(C, p, n.from))).forEach(p => out.add(p));
  }
  else if (!ng && !['empty', 'only', 'houses', 'consec', 'rk', 'paksha', 'tithi', 'yoga', 'hsign', 'afflicted'].includes(n.t)) {
    ['s', 'o'].forEach(k => { const R = n[k] ? res(C, n[k]) : null; if (R && !(R.grp && n[k].grp === 'seven')) R.ids.forEach(p => out.add(p)); });
    if (n.t === 'asp' && n.a) { const R = res(C, n.a); if (R && !R.grp) R.ids.forEach(p => out.add(p));
      if (R && R.grp && n.bh) { const ss = n.bh.map(h => houseSign(C, h, 'lagna')); R.ids.filter(a => ss.some(sg => aspects(C, a, sg))).forEach(p => out.add(p)); } }
    if (n.t === 'inf' && n.a) { const R = res(C, n.a); if (R && !R.grp) R.ids.forEach(p => out.add(p)); }
  }
  return out;
}
/* placements quoted as evidence for one formation line */
function facts(n, C) {
  const ids = new Set();
  (function walk(x) {
    if (!x || typeof x !== 'object') return;
    if (x.all) x.all.forEach(walk); if (x.any) x.any.forEach(walk);
    ['s', 'o', 'a', 'b'].forEach(k => { const R = x[k] ? res(C, x[k]) : null; if (R && !R.grp) R.ids.forEach(p => ids.add(p)); });
  })(n);
  return [...ids].map(p => `${PL(p)} ${SGF[C.sign[p]]} ${ORD(house(C, p, 'lagna'))}${p <= 6 ? ' (' + digKey(C, p) + ')' : ''}${C.ch.planets[p].retro && p < 7 ? ' R' : ''}${C.ch.planets[p].combust ? ' combust' : ''}`).join(' · ');
}
const normName = s => String(s || '').toLowerCase().replace(/\([^)]*\)/g, ' ').replace(/[^a-z]+/g, ' ').replace(/\byoga\b/g, ' ').replace(/\s+/g, '').trim();

/* ------------------------------------------------------------- scan ------ */
const SCANS = new WeakMap();
/* one scan per chart object and reference day; every view (panel, summary, dashboard, report) shares it */
E.scanCached = function (ch, ref) {
  if (!ch || typeof ch !== 'object') return null;
  const day = Math.floor((ref == null ? Date.now() : ref) / 864e5);
  const hit = SCANS.get(ch);
  if (hit && hit.day === day && hit.n === (ch.yogas || []).length) return hit.S;
  const S = E.scan(ch, ref == null ? Date.now() : ref);
  if (S) SCANS.set(ch, { day, n: (ch.yogas || []).length, S });
  return S;
};
const LV = { maha: 3, strong: 2, ordinary: 1 };
function ranked(S, tone) {
  return S.detected.filter(d => d.tone === tone && !d.cancelled)
    .sort((a, b) => (LV[b.level] - LV[a.level]) || (a.general.length ? 1 : 0) - (b.general.length ? 1 : 0) || a.r.n - b.r.n);
}
function lvShort(d) { return d.level === 'maha' ? 'Maha' : d.level === 'strong' ? 'Strong' : ''; }
/* Summary page: a row of pills under "Notable combinations" */
E.summaryHTML = function (ch, ref) {
  try {
    const S = E.scanCached(ch, ref); if (!S) return '';
    const g = ranked(S, 'good'), b = ranked(S, 'bad');
    const pillOf = (d, cls) => `<button type="button" class="pill ${cls}" data-goto="s-yogas" title="${esc((d.r.results || [])[0] || '')}" style="cursor:pointer;border:0">${esc(d.r.name)}${lvShort(d) ? ' · ' + lvShort(d) : ''}${d.general.length ? ' · weakened' : ''}</button>`;
    return `<div id="gdyeSummary"><div class="hint" style="margin-bottom:4px">From the Yoga Encyclopedia — ${S.detected.length} of ${S.rules} checkable yogas formed in this chart</div>
      <div class="chips">${g.length ? g.slice(0, 10).map(d => pillOf(d, 'good')).join(' ') : '<span class="hint">No favourable encyclopedia yoga formed</span>'}${g.length > 10 ? ` <span class="hint">+${g.length - 10} more</span>` : ''}</div>
      ${b.length ? `<div class="chips" style="margin-top:4px">${b.slice(0, 6).map(d => pillOf(d, 'bad')).join(' ')}${b.length > 6 ? ` <span class="hint">+${b.length - 6} more</span>` : ''}</div>` : ''}</div>`;
  } catch (e) { if (root.GDDiag) root.GDDiag.note('gdye.summary', e); return ''; }
};
/* Dashboard chip: [label, value, sub] */
E.chipInfo = function (ch, ref) {
  try {
    const S = E.scanCached(ch, ref); if (!S) return null;
    const g = ranked(S, 'good');
    return ['Encyclopedia yogas', String(S.detected.length), g.slice(0, 3).map(d => d.r.name).join(', ')];
  } catch (e) { return null; }
};
/* Plain-text report lines */
E.reportLines = function (ch, ref) {
  try {
    const S = E.scanCached(ch, ref); if (!S) return [];
    const L = [`${S.detected.length} of ${S.rules} machine-checkable entries of "${BOOK}" are formed (D1, strength from ${VARGAS.length} vargas):`];
    S.detected.forEach(d => {
      const tags = [d.level, d.tone === 'bad' ? 'difficult' : null, d.cancelled ? 'cancelled' : d.general.length ? 'weakened' : null].filter(Boolean).join(', ');
      L.push(`- ${d.r.name} [${tags}] (entry ${d.r.nTo ? d.r.n + '-' + d.r.nTo : d.r.n}, p.${d.r.page}): ${(d.r.results || [])[0] || ''}`);
    });
    return L;
  } catch (e) { return []; }
};

E.scan = function (ch, ref) {
  const D = E.data(); if (!D || !ch || !ch.planets) return null;
  const cache = {};
  const X = { ctx: v => (cache[v] = cache[v] || ctx(ch, v)), hasYoga: null };
  const C1 = X.ctx(1); C1.X = X;
  const have = new Set((ch.yogas || []).map(y => normName(y.name)));
  X.hasYoga = name => have.has(normName(name));
  const hasDep = r => JSON.stringify(r.c).indexOf('"t":"yoga"') >= 0;
  const order = D.rules.filter(r => !hasDep(r)).concat(D.rules.filter(hasDep));
  const out = [];
  order.forEach(r => {
    let ok = false;
    try { ok = ev(r.c, C1, X); } catch (e) { if (root.GDDiag) root.GDDiag.note('gdye.eval.' + r.id, e); }
    if (!ok) return;
    have.add(normName(r.name));
    out.push(analyse(r, ch, ref, X));
  });
  return { rules: D.rules.length, entries: D.entriesInBook, detected: out, data: D };
};

function analyse(r, ch, ref, X) {
  const C1 = X.ctx(1);
  // the same formation in every divisional chart the app has computed
  const vdep = placementDependent(r.c);
  const held = [1].concat(!vdep ? [] : VARGAS.filter(v => { const C = X.ctx(v); if (!C) return false; C.X = X; try { return ev(r.c, C, X); } catch (e) { return false; } }));
  const forming = [...formingPlanets(r.c, C1, new Set())];
  const vgt = forming.some(p => ch.planets[p] && ch.planets[p].vargottama);
  // the entry's own strength lines
  const sLines = (r.strength || []).map(s => ({ text: s.text, level: s.level, compiled: !!s.c, holds: s.c ? safe(() => ev(s.c, C1, X)) : null }));
  let level = 'ordinary', why = ['Formation met in the Rasi chart (D1).'];
  if (!vdep) why.push('The formation does not depend on divisional placements (e.g. vargottama, retrogression, tithi), so it is not re-tested per varga.');
  const ownStrong = sLines.find(s => s.holds && s.level === 'strong'), ownMaha = sLines.find(s => s.holds && s.level === 'maha');
  if (held.includes(9)) { level = 'strong'; why.push('Same formation also met in the Navamsa (D9).'); }
  if (ownStrong) { level = 'strong'; why.push(`Entry's own strength line holds: “${ownStrong.text}”.`); }
  const others = held.filter(v => v !== 1 && v !== 9);
  if ((held.includes(9) && others.length >= 1 && vgt) || ownMaha) {
    level = 'maha';
    if (ownMaha) why.push(`Entry's own Maha line holds: “${ownMaha.text}”.`);
    else why.push(`Met in D1, D9 and ${others.map(v => 'D' + v).join(', ')} with ${forming.filter(p => ch.planets[p].vargottama).map(PL).join(', ')} vargottama.`);
  }
  // cancellations: entry's own lines + the book's general weakening rule
  const cLines = (r.cancel || []).map(s => ({ text: s.text, compiled: !!s.c, holds: s.c ? safe(() => ev(s.c, C1, X)) : null }));
  const tone = r.tone || 'good';
  const general = [];
  if (tone !== 'bad') {
    const C9 = X.ctx(9);
    forming.forEach(p => {
      if (p > 6) return;
      if (digKey(C1, p) === 'debilitated') general.push(`${PL(p)} debilitated in D1`);
      if (ch.planets[p].combust) general.push(`${PL(p)} combust`);
      if (C9 && digKey(C9, p) === 'debilitated') general.push(`${PL(p)} debilitated in the Navamsa`);
      const m = MAL.filter(x => x !== p && (C1.sign[x] === C1.sign[p] || aspects(C1, x, C1.sign[p])));
      if (m.length) general.push(`${PL(p)} with/aspected by ${m.map(PL).join(', ')}`);
    });
  }
  const cancelled = cLines.some(c => c.holds === true);
  // fruitful periods
  const timing = periods(ch, ref, forming, r);
  const variants = r.variants ? r.variants.filter(v => v.c && safe(() => ev(v.c, C1, X))).map(v => v.text) : null;
  return { r, tone, held, forming, level, why, sLines, cLines, general, cancelled, timing, variants,
           lines: (r.c.all || [r.c]).map(n => ({ src: n.src || '', ok: safe(() => ev(n, C1, X)), facts: facts(n, C1) })) };
}
function safe(f) { try { return !!f(); } catch (e) { return false; } }

function periods(ch, ref, forming, r) {
  const Jy = J();
  if (!forming.length) return { pattern: true };
  if (!ch.vim || !ch.vim.mds || !Jy.subPeriods) return { none: true };
  const t0 = ch.input && ch.input.ms != null ? ch.input.ms : ch.vim.mds[0].start, t1 = t0 + 100 * YMS;
  const set = new Set(forming), mds = [], both = [];
  let now = null;
  ch.vim.mds.filter(m => m.end > t0 && m.start < t1).forEach(m => {
    const mdIn = set.has(m.lord);
    if (mdIn) mds.push({ lord: m.lord, start: Math.max(m.start, t0), end: m.end });
    let ads = [];
    try { ads = Jy.subPeriods(ch.vim.seq, m.lord, m.start, m.end - m.start) || []; } catch (e) { ads = []; }
    ads.forEach(a => {
      const adIn = set.has(a.lord);
      if (mdIn && adIn) both.push({ md: m.lord, ad: a.lord, start: Math.max(a.start, t0), end: a.end });
      if (ref >= a.start && ref < a.end) now = { md: m.lord, ad: a.lord, mdIn, adIn, start: a.start, end: a.end };
    });
  });
  return { mds, both, now, t0 };
}

/* ------------------------------------------------------------- UI -------- */
const LEVEL = { ordinary: ['Ordinary', 'neu', 'Rasi only — the book: “40% results”'], strong: ['Strong', 'accent', 'Rasi + Navamsa or enhanced factors — the book: “70% results”'], maha: ['Maha', 'good', 'multiple vargas + vargottama — the book: “100% results”'] };
const PARTS = { 1: 'Pancha Mahapurusha & Core Maha Yogas', 2: 'Major Raja Yogas', 3: 'Nabhasa Yogas', 4: 'Dhana Yogas', 5: 'Arishta Yogas', 6: 'Sanyasa Yogas', 7: 'Marriage Yogas', 8: 'Putra & Vidya Yogas', 9: 'Bandhana & Roga Yogas', 10: 'Rare & Special Yogas' };
const pill = (t, c, title) => `<span class="pill ${c}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
const yAge = (ms, t0) => ((ms - t0) / YMS).toFixed(1);

function card(d, ref) {
  const r = d.r, L = LEVEL[d.level], T = d.timing;
  const mark = (s, e) => ref >= s && ref < e ? ' <span class="pill warn">running</span>' : e < ref ? ' <span class="pill neu">past</span>' : '';
  let active = '';
  if (T.now && (T.now.mdIn || T.now.adIn)) active = T.now.mdIn && T.now.adIn ? pill('active now (MD+AD)', 'warn') : pill(T.now.mdIn ? 'active now (MD)' : 'touched now (AD)', 'warn');
  const status = d.cancelled ? pill('cancellation present', 'bad', 'One of the entry\u2019s own cancellation conditions is met') : d.general.length ? pill('weakened', 'warn', d.general.join('; ')) : '';
  const id = r.nTo ? `${r.n}–${r.nTo}` : r.n;
  const lines = d.lines.map(l => `<li>${l.ok ? '✓' : '✗'} ${esc(l.src)}${l.facts ? `<br><span class="hint">${esc(l.facts)}</span>` : ''}</li>`).join('');
  const notes = (r.formationNotes || []).length ? `<div class="hint">Descriptive line(s) in the formation, not tested: ${esc(r.formationNotes.join(' · '))}</div>` : '';
  const vargRow = `<div><span class="hint">Formation also met in:</span> ${d.held.length > 1 ? d.held.filter(v => v !== 1).map(v => pill('D' + v, v === 9 ? 'accent' : 'neu')).join(' ') : '<span class="hint">no divisional chart besides D1</span>'}</div>`;
  const sOwn = d.sLines.length ? `<div class="hint" style="margin-top:4px">Strength lines printed for this entry:</div><ul style="margin:2px 0 0 18px">${d.sLines.map(s => `<li>${s.holds === true ? '✓' : s.holds === false ? '✗' : '·'} ${esc(s.text)}${s.compiled ? '' : ' <span class="hint">(descriptive / not machine-checkable)</span>'}</li>`).join('')}</ul>` : '';
  const strength = `<details><summary><b>Strength</b> ${pill(L[0], L[1])} <span class="hint">${esc(L[2])}</span></summary><div class="in" style="padding:10px;display:grid;gap:4px">${d.why.map(w => `<div>${esc(w)}</div>`).join('')}${vargRow}${sOwn}<div class="hint">Levels as defined in the book (Introduction p.3–4, Appendix D p.245).</div></div></details>`;
  const cOwn = d.cLines.length ? `<ul style="margin:2px 0 0 18px">${d.cLines.map(c => `<li>${c.holds === true ? '<b style="color:var(--bad)">present</b>' : c.holds === false ? 'not present' : '<span class="hint">check manually</span>'} — ${esc(c.text)}</li>`).join('')}</ul>` : '<div class="hint">The entry prints no cancellation lines.</div>';
  const cGen = d.tone === 'bad' ? '<div class="hint">Difficult yoga: the general weakening rule is not applied to it.</div>' : d.general.length ? `<div>General weakening factors found: ${esc(d.general.join('; '))}</div>` : '<div class="hint">No general weakening factor (debilitation, combustion, malefic association, Navamsa debility) on the forming planets.</div>';
  const cancel = `<details><summary><b>Cancellations</b> ${status || pill('none found', 'good')}</summary><div class="in" style="padding:10px;display:grid;gap:4px"><div class="hint">This entry\u2019s own cancellation lines:</div>${cOwn}<div class="hint" style="margin-top:4px">The book\u2019s general rule (Introduction p.4: malefic aspects or conjunctions, debilitation or combustion of key planets, weakness in divisional charts):</div>${cGen}</div></details>`;
  let tim;
  if (T.pattern) tim = `<div class="hint">Whole-chart pattern: no single forming planet, so no dasha window is computed.${r.part === 3 ? ' (Nabhasa yogas — see “Why these periods?” in the timeline above.)' : ''}</div>`;
  else if (T.none) tim = '<div class="hint">Dasha tree not available.</div>';
  else {
    const up = T.both.filter(x => x.end > ref).slice(0, 3), shown = up.length ? up : T.both.slice(-2);
    tim = `<div class="hint">Forming planets: ${d.forming.map(PL).join(', ')}. Rule (book, Introduction p.4): results in the mahadasha of a planet forming the yoga and the antardasha of participating planets.</div>
      ${T.mds.map(m => `<div class="tabn">${esc(PL(m.lord))} MD: ${fmt(m.start)} – ${fmt(m.end)} (age ${Math.max(0, yAge(m.start, T.t0))}–${yAge(m.end, T.t0)})${mark(m.start, m.end)}</div>`).join('') || '<div class="hint">No mahadasha of a forming planet within 100 years.</div>'}
      ${shown.length ? `<div class="hint" style="margin-top:4px">Closest strong windows (mahadasha and antardasha both forming planets)</div>${shown.map(x => `<div class="tabn">${esc(PL(x.md))} › ${esc(PL(x.ad))}: ${fmt(x.start)} – ${fmt(x.end)}${mark(x.start, x.end)}</div>`).join('')}` : ''}`;
  }
  const own = (r.timing || []).length ? `<div class="hint" style="margin-top:4px">The entry\u2019s own timing lines:</div><ul style="margin:2px 0 0 18px">${r.timing.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : '';
  const timing = `<details><summary><b>Fruitful periods</b> ${active}</summary><div class="in" style="padding:10px;display:grid;gap:4px">${tim}${own}</div></details>`;
  const results = (r.results || []).length ? `<div class="eff">${esc(r.results.slice(0, 4).join('; '))}${r.results.length > 4 ? ' …' : ''}</div>` : '';
  const more = (r.results || []).length > 4 ? `<details><summary><b>All stated results</b></summary><div class="in" style="padding:10px"><ul style="margin:0 0 0 18px">${r.results.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div></details>` : '';
  const variant = d.variants ? `<div class="hint">Variant line(s) met: ${esc(d.variants.join(' · ') || '—')}</div>` : '';
  const basis = r.basis === 'formation-section' ? '' : r.basis === 'heading' ? ' (the heading itself states the condition)'
    : r.basis === 'range-variant-lines' ? ' (range heading; each printed line is a separate yoga)'
    : r.basis === 'range-member' ? ' (member of a numbered range: the condition below is the pattern printed for the range; the book gives no separate number for this member)'
    : r.basis === 'composite' ? ' (the entry is defined as a combination of other yogas, each detected separately)'
    : ' (unlabelled condition lines under the heading)';
  const fam = r.familyText ? `<div class="hint">Printed for the range: “${esc(r.familyText)}”${r.member ? ' — this member: <b>' + esc(r.member) + '</b>' : ''}${r.memberNote ? ' (' + esc(r.memberNote) + ')' : ''}</div>` : '';
  return `<div class="yg" data-gdye-part="${r.part}" data-gdye-tone="${d.tone}" data-gdye-level="${d.level}" data-gdye-active="${active ? 1 : 0}">
    <h3>${esc(r.name)} ${pill(d.tone === 'bad' ? 'difficult' : 'yoga', d.tone === 'bad' ? 'bad' : 'good')} ${pill(L[0], L[1], L[2])} ${status} ${active}</h3>
    <div class="hint">Entry ${esc(id)} · ${esc(PARTS[r.part] || r.partTitle || '')}${r.group ? ' · in “' + esc(r.group) + '”' : ''} · PDF page ${esc(r.page)}</div>
    ${fam}${d.forming.length ? `<div>${d.forming.map(p => `<span class="pill neu">${esc(PL(p))}</span>`).join(' ')}</div>` : ''}
    ${results}${variant}${root.GDRK ? root.GDRK.encLine(d) : ''}
    <details><summary><b>Formation (as printed) and chart evidence</b></summary><div class="in" style="padding:10px;display:grid;gap:4px"><ul style="margin:0 0 0 18px;display:grid;gap:3px">${lines}</ul>${notes}<div class="hint">Source: ${esc(BOOK)}, entry ${esc(id)}, PDF p.${esc(r.page)}${esc(basis)}. Houses are whole-sign from the Lagna unless the line says “from Moon”.</div></div></details>
    ${strength}${cancel}${timing}${more}</div>`;
}

/* every number 1..3412: which entry prints it and what was done with it in this chart */
const IST = { formed: ['formed in this chart', 'good'], checked: ['checked — not formed', 'neu'], none: ['book prints no formation', 'warn'], unreadable: ['formation not exact enough to test', 'warn'], absent: ['number not printed in the PDF', 'bad'] };
function indexRows(S) {
  const D = S.data, det = new Set(S.detected.map(d => d.r.id));
  return (D.index || []).map(r => {
    const ids = r[6] || [], hit = ids.filter(i => det.has(i));
    const st = r[5] === 'rule' ? (hit.length ? 'formed' : 'checked') : r[5];
    return { n: r[0], to: r[1], name: r[2], page: r[3], part: r[4], st, ids, hit };
  });
}
function numberStats(rows) {
  // per number: 'exact' = inside an entry or range whose (member) condition is tested exactly
  const rank = { exact: 3, unreadable: 2, none: 1, absent: 0 }, best = new Map();
  rows.forEach(r => { const st = r.st === 'formed' || r.st === 'checked' ? 'exact' : r.st;
    for (let n = r.n; n <= r.to; n++) if (!best.has(n) || rank[st] > rank[best.get(n)]) best.set(n, st); });
  const c = { exact: 0, unreadable: 0, none: 0, absent: 0 }; best.forEach(v => { c[v]++; });
  return c;
}
function indexRowHTML(r, D) {
  const rule = id => (D.rules || []).find(x => x.id === id);
  const mem = r.ids.length > 1 || (r.ids[0] && r.ids[0].indexOf('.') > 0) ? ` <span class="hint">· ${r.ids.length} member rule(s) checked${r.hit.length ? ', formed: ' + r.hit.map(i => esc((rule(i) || {}).member || i)).join(', ') : ''}</span>` : '';
  return `<li data-gdye-idx="${r.n}-${r.to}"><b>${r.n === r.to ? r.n : r.n + '–' + r.to}</b> ${esc(r.name || '—')} ${pill(IST[r.st][0], IST[r.st][1])}${r.page ? ` <span class="hint">p.${esc(r.page)}</span>` : ''}${mem}</li>`;
}
E.lookup = function (ch, ref, q) {
  const S = E.scanCached(ch, ref); if (!S) return [];
  q = String(q || '').trim().toLowerCase(); if (!q) return [];
  const num = /^\d+$/.test(q) ? +q : null, nq = normName(q);
  return indexRows(S).filter(r => num != null ? (num >= r.n && num <= r.to) : (nq && normName(r.name).indexOf(nq) >= 0)).slice(0, 60);
};

E.panelHTML = function (ch, ref) {
  try {
    const S = E.scanCached(ch, ref); if (!S) return '';
    E._lastChart = { ch, ref };
    const D = S.data, det = S.detected;
    const by = {}; det.forEach(d => (by[d.r.part] = by[d.r.part] || []).push(d));
    const nAct = det.filter(d => d.timing.now && (d.timing.now.mdIn || d.timing.now.adIn)).length;
    const nLvl = k => det.filter(d => d.level === k).length;
    const parts = Object.keys(by).sort((a, b) => a - b).map(p => `<h3 style="margin:14px 0 8px" data-gdye-head="${p}">${esc(PARTS[p] || 'Part ' + p)} <span class="hint">(${by[p].length})</span></h3><div class="grid g2" data-gdye-grid="${p}">${by[p].map(d => card(d, ref)).join('')}</div>`).join('');
    const U = D.undetectable || [], uc = {}; U.forEach(u => { uc[u.status] = (uc[u.status] || 0) + 1; });
    const reasons = D.reasons || [];
    const rows = indexRows(S), ns = numberStats(rows);
    const nMembers = D.rules.filter(r => r.basis === 'range-member').length;
    const partRows = Object.keys(PARTS).map(p => {
      const xs = rows.filter(r => String(r.part) === p), c = numberStats(xs);
      return `<tr><td>${esc(PARTS[p])}</td><td class="tabn">${(by[p] || []).length}</td><td class="tabn">${c.exact}</td><td class="tabn">${c.unreadable}</td><td class="tabn">${c.none}</td></tr>`;
    }).join('');
    const idxBlock = `<details style="margin-top:12px" id="gdyeIndex"><summary><b>All ${D.claimed} numbers — status in this chart</b> <span class="hint">${det.length} yogas formed · ${ns.exact} numbers covered by exact conditions · ${ns.unreadable} formation not exact · ${ns.none} no formation printed · ${ns.absent} not in the PDF</span></summary>
        <div style="margin-top:6px;display:grid;gap:6px">
          <p class="hint" style="margin:0">Each number is counted once, under the best thing the app could do with the entry that prints it. Numbers inside a range (e.g. “2611–2650”) count as covered when the member conditions printed for that range are tested; the book does not give every member a separate number. The look-up shows, for any number or name, whether it was formed in this chart, checked and not formed, or why it cannot be checked.</p>
          <label class="hint">Look up a number or name <input id="gdyeLookup" type="search" placeholder="e.g. 2625 or Gaja Kesari" style="min-width:220px"></label>
          <ul id="gdyeLookupOut" style="margin:0 0 0 18px;display:grid;gap:3px"></ul>
          <table class="hint" style="border-collapse:collapse"><thead><tr><th style="text-align:left">Part</th><th>yogas formed</th><th>numbers covered</th><th>not exact</th><th>no formation</th></tr></thead><tbody>${partRows}</tbody></table>
        </div></details>`;
    const uList = Object.keys(PARTS).map(p => {
      const xs = U.filter(u => String(u.part) === p); if (!xs.length) return '';
      return `<details><summary>${esc(PARTS[p])} <span class="hint">(${xs.length})</span></summary><div class="in" style="padding:8px"><ul style="margin:0 0 0 18px;columns:2;column-gap:24px">${xs.map(u => `<li><b>${esc(u.nTo ? u.n + '–' + u.nTo : u.n)}</b> ${esc(u.name)} <span class="hint">p.${esc(u.page)} · ${u.status === 'no-formation-in-book' ? 'book gives no formation' : esc((u.why || 'formation not machine-readable'))}</span></li>`).join('')}</ul></div></details>`;
    }).join('');
    return `<div class="card" id="gdyeEnc" style="margin-top:16px">
      <h3 style="margin:0 0 6px">Encyclopedia yogas — ${det.length} found in this chart <span class="pill accent">new</span></h3>
      <div class="warnbox" style="margin:0 0 8px">New in this build: every yoga below was detected automatically from the attached PDF (<i>${esc(BOOK)}</i>) for this chart, with strength (D1 + ${VARGAS.length} divisional charts), cancellations and dasha periods. It replaces the old “encyclopedia scan” and the Yoga Library page. The app’s own core yogas follow further down.</div>
      <p class="hint" style="margin:0 0 8px">${esc(BOOK)}: the title page claims ${D.claimed} yogas; the PDF prints ${D.entriesInBook} headed entries and range headings (the other numbers appear only inside ranges such as “804–850”, without individual formations). <b>${S.rules}</b> formations can be checked exactly (${S.rules - nMembers} headed entries + ${nMembers} members generated from patterns printed in range headings); all of them were tested against this chart in D1, and every match was re-tested in ${VARGAS.length} divisional charts for strength. <b>${det.length}</b> are formed in this chart (${nLvl('maha')} Maha, ${nLvl('strong')} Strong, ${nLvl('ordinary')} Ordinary; ${nAct} active in the running dasha). Formation lines that could not be read exactly are never guessed — those entries are listed at the bottom.</p>
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 6px">
        <label class="hint">Part <select id="gdyePart"><option value="">all</option>${Object.keys(by).sort((a, b) => a - b).map(p => `<option value="${p}">${esc(PARTS[p] || p)}</option>`).join('')}</select></label>
        <label class="hint">Kind <select id="gdyeTone"><option value="">all</option><option value="good">yogas</option><option value="bad">difficult</option></select></label>
        <label class="hint">Strength <select id="gdyeLevel"><option value="">all</option><option value="maha">Maha</option><option value="strong">Strong</option><option value="ordinary">Ordinary</option></select></label>
        <label class="hint"><input type="checkbox" id="gdyeAct"> active in the running dasha only</label>
      </div>
      ${parts || '<p class="hint">None of the checkable encyclopedia formations is met in this chart.</p>'}
      ${idxBlock}
      <details style="margin-top:12px"><summary><b>Entries that cannot be auto-detected (${U.length})</b> <span class="hint">${uc['no-formation-in-book'] || 0} without any formation in the book · ${uc['formation-not-machine-readable'] || 0} with a formation that is not exact enough to test</span></summary>
        <div style="margin-top:6px">${reasons.length ? `<p class="hint">Most common reasons: ${reasons.slice(0, 8).map(x => esc(x[0]) + ' (' + x[1] + ')').join(' · ')}</p>` : ''}${uList}</div></details>
      <p class="lt-disc" style="margin-top:8px">A match reports that the printed formation is present in the chart. Results are the book\u2019s claims; timing follows the book\u2019s general rule and the app\u2019s Vimshottari dashas. No probability is implied.</p></div>`;
  } catch (e) { if (root.GDDiag) root.GDDiag.note('gdye.panel', e); return ''; }
};
E.bind = function () {
  const host = document.getElementById('gdyeEnc'); if (!host || host.dataset.bound) return;
  host.dataset.bound = '1';
  const apply = () => {
    const p = (document.getElementById('gdyePart') || {}).value || '', t = (document.getElementById('gdyeTone') || {}).value || '';
    const l = (document.getElementById('gdyeLevel') || {}).value || '', a = !!(document.getElementById('gdyeAct') || {}).checked;
    host.querySelectorAll('[data-gdye-part]').forEach(el => {
      const show = (!p || el.dataset.gdyePart === p) && (!t || el.dataset.gdyeTone === t) && (!l || el.dataset.gdyeLevel === l) && (!a || el.dataset.gdyeActive === '1');
      el.style.display = show ? '' : 'none';
    });
    host.querySelectorAll('[data-gdye-grid]').forEach(g => {
      const any = [...g.children].some(c => c.style.display !== 'none');
      g.style.display = any ? '' : 'none';
      const h = host.querySelector(`[data-gdye-head="${g.dataset.gdyeGrid}"]`); if (h) h.style.display = any ? '' : 'none';
    });
  };
  ['gdyePart', 'gdyeTone', 'gdyeLevel', 'gdyeAct'].forEach(id => { const el = document.getElementById(id); if (el) el.addEventListener('change', apply); });
  const lk = document.getElementById('gdyeLookup'), lo = document.getElementById('gdyeLookupOut');
  if (lk && lo) lk.addEventListener('input', () => {
    const ch = E._lastChart, S = ch && E.scanCached(ch.ch, ch.ref); if (!S) return;
    const xs = E.lookup(ch.ch, ch.ref, lk.value);
    lo.innerHTML = lk.value.trim() ? (xs.length ? xs.map(r => indexRowHTML(r, S.data)).join('') : '<li class="hint">No entry with that number or name.</li>') : '';
  });
};
/* summary pills jump to the Yogas section through the app's own tab + section-rail buttons */
E.gotoYogas = function () {
  const tb = document.querySelector('#tabbar [data-tab="predictions"]');
  if (tb && document.body.dataset.tab !== 'predictions') tb.click();
  setTimeout(() => {
    const rb = document.querySelector('#secRail [data-goto="s-yogas"], #secIndex [data-goto="s-yogas"]');
    if (rb) rb.click();
    setTimeout(() => { const el = document.getElementById('gdyeEnc'); if (el && el.scrollIntoView) el.scrollIntoView({ block: 'start' }); }, 60);
  }, 60);
};
if (typeof document !== 'undefined') document.addEventListener('click', e => {
  const b = e.target && e.target.closest && e.target.closest('#gdyeSummary [data-goto]');
  if (!b) return;
  e.preventDefault(); E.gotoYogas();
});
/* test hooks */
E._ev = (node, ch, v) => { const cache = {}; const X = { ctx: w => (cache[w] = cache[w] || ctx(ch, w)), hasYoga: () => false }; const C = X.ctx(v || 1); C.X = X; return ev(node, C, X); };
})(window);
