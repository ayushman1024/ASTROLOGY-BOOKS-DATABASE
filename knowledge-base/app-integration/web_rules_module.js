/* ============================================================================
   MYFUTURE · WEB-SOURCED RULES (GDWR) — separate section, applied to the chart
   ----------------------------------------------------------------------------
   Rules collected from public astrology websites, social-media posts and shared
   documents (payload built by knowledge-base/pipeline/web_rules.py). For every
   rule this file shows, for the calculated chart:
     * RULE REFERENCE — each formation / cancellation / strength item carries the
       source(s) it rests on: site, title, date, URL and the excerpt quoted.
     * FORMATION — evaluated from the app's own computed chart (no new astronomy;
       transit positions come from the app's Jy.signSegments).
     * STRENGTH — only the scales the sources themselves give (house percentages,
       reference counts, orb bands, combustion distance bands …) or a plain count
       of the source-listed strengthening / weakening conditions. No summed score.
     * CANCELLATIONS — every listed condition is tested; when sources disagree
       (one says "cancels", another "only weakens") the item is shown as disputed
       with both views — never merged.
     * DELIVERY TIMEFRAME — dasha windows of the planets involved (ch.vim +
       Jy.subPeriods), Sade Sati / Dhaiya windows, double-transit windows, nodal
       returns and antardasha relationships, each with the timing rule quoted.
   Folk rules the sources themselves flag as uncited are listed, never applied.
   ========================================================================== */
(function (root) {
'use strict';
const G = root.GDWR = { version: 1 };
const DAY = 86400000, YMS = 365.2425 * DAY;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const PLF = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SGF = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = ms => { const d = new Date(ms); return `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()}`; };
const fmtM = ms => { const d = new Date(ms); return `${MON[d.getMonth()]} ${d.getFullYear()}`; };
const ORD = n => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
const PL = i => i === 'asc' ? 'Lagna' : (PLF[i] || '?');
const pill = (t, c, title) => `<span class="pill ${c}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
const norm = x => ((x % 360) + 360) % 360;
const arc = (a, b) => { const d = Math.abs(norm(a) - norm(b)) % 360; return d > 180 ? 360 - d : d; };
const DUS = [6, 8, 12];
const SS_ORB = { 1: [12, 12], 2: [17, 17], 3: [14, 12], 4: [11, 11], 5: [10, 8], 6: [15, 15] };          // Surya Siddhanta via S43 [direct, retro]
const SANTH_ORB = { 1: [12, 12], 2: [17, 8], 3: [14, 12], 4: [11, 11], 5: [10, 8], 6: [16, 16] };       // S43: Santhanam note (Saturn 16, retro Mars 8)

/* ----------------------------------------------------------- payload ---- */
let DATA = null;
G.data = function () {
  if (DATA) return DATA;
  try { const el = typeof document !== 'undefined' && document.getElementById('gd-web-rules-data'); DATA = el ? (root.GDZ ? root.GDZ.json('gd-web-rules-data') : JSON.parse(el.textContent)) : null; }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdwr.data', e); DATA = null; }
  return DATA;
};
G._setData = d => { DATA = d; };      // tests
const J = () => root.Jy || {};

/* ------------------------------------------------------------ chart ----- */
function mkCtx(ch, X, Y, H) {
  const Jy = J(), P = ch.planets, ls = ch.asc.sign;
  return { ch, Jy, P, ls, X, Y, H, lord: h => Jy.houseLord ? Jy.houseLord(ls, h) : null };
}
const signOfRef = (c, r) => r === 'asc' ? c.ch.asc.sign : c.P[r].sign;
const lonOfRef = (c, r) => r === 'asc' ? c.ch.asc.lon : c.P[r].lon;
/* planet reference -> planet index (or null when the reference does not exist in this chart) */
function pr(c, r) {
  if (r == null) return null;
  if (typeof r === 'number') return r;
  if (r === 'asc') return 'asc';
  if (typeof r === 'object' && r.lord) return c.lord(r.lord);
  if (r === 'X') return c.X; if (r === 'Y') return c.Y;
  const X = c.X; if (typeof X !== 'number' || X > 6) return null;
  const E = c.Jy.EXALT || {}, SL = c.Jy.SIGNLORD || [];
  if (r === 'Xdisp') return SL[c.P[X].sign];
  if (r === 'XexLord') return E[X] ? SL[E[X][0]] : null;
  if (r === 'Xexin') { for (let q = 0; q <= 6; q++) if (E[q] && E[q][0] === c.P[X].sign && q !== X) return q; return null; }
  return null;
}
const list = (c, r) => (Array.isArray(r) ? r : [r]).map(x => pr(c, x));
function houseFrom(c, p, from) {
  const s = signOfRef(c, p);
  const base = from == null || from === 'lagna' ? c.ls : signOfRef(c, pr(c, from));
  return ((s - base + 12) % 12) + 1;
}
const dkey = (c, p) => (c.P[p] && c.P[p].dignity && c.P[p].dignity.key) || '';
function aspects(c, a, b) {                 // graha drishti, whole-sign (the app's own Jy.ASPECTS table)
  if (a === b || a == null || b == null || a === 'asc') return false;
  const sa = c.P[a].sign, sb = signOfRef(c, b);
  return (c.Jy.ASPECTS[a] || []).includes(((sb - sa + 12) % 12) + 1);
}
function d9dig(c, p) {
  const v = c.ch.vargas && c.ch.vargas[9]; if (!v || p > 6) return '';
  const s = typeof v.planets[p] === 'number' ? v.planets[p] : (v.planets[p] && v.planets[p].sign);
  const E = c.Jy.EXALT || {}, O = c.Jy.OWN || {};
  if (E[p] && E[p][0] === s) return 'exalted';
  if (E[p] && (E[p][0] + 6) % 12 === s) return 'debilitated';
  if ((O[p] || []).includes(s)) return 'own';
  return '';
}
function combOrb(p, retro, table) { const t = (table === 'santhanam' ? SANTH_ORB : SS_ORB)[p]; return t ? t[retro ? 1 : 0] : null; }

/* --------------------------------------------------------- evaluator ---- */
/* returns true / false / null (null = cannot be evaluated in this chart) */
function ev(n, c) {
  if (!n) return null;
  const r = ev0(n, c);
  return n.neg ? (r == null ? null : !r) : r;
}
function anyOf(vals) { if (vals.some(v => v === true)) return true; if (vals.every(v => v === false)) return false; return null; }
function ev0(n, c) {
  const P = c.P;
  switch (n.t) {
    case 'always': return true;
    case 'and': { const v = n.all.map(x => ev(x, c)); if (v.some(x => x === false)) return false; return v.every(x => x === true) ? true : null; }
    case 'or': return anyOf(n.any.map(x => ev(x, c)));
    case 'countTrue': { const v = n.items.map(x => ev(x, c)); return v.filter(x => x === true).length >= n.min; }
    case 'inH': { const p = pr(c, n.p); if (p == null) return null; const hs = n.h === 'Xown' ? [c.H] : n.h; return hs.includes(houseFrom(c, p, n.from)); }
    case 'inS': { const p = pr(c, n.p); return p == null ? null : n.signs.includes(signOfRef(c, p)); }
    case 'dig': { const p = pr(c, n.p); if (p == null || p === 'asc') return null; return n.d.includes(dkey(c, p)); }
    case 'd9': { const p = pr(c, n.p); if (p == null || p > 6) return null; return n.d.includes(d9dig(c, p)); }
    case 'same': { const a = pr(c, n.a); if (a == null) return null; return anyOf(list(c, n.b).map(b => b == null ? null : (b !== a && signOfRef(c, a) === signOfRef(c, b)))); }
    case 'asp': { const bs = list(c, n.b); return anyOf(list(c, n.a).flatMap(a => bs.map(b => a == null || b == null ? null : aspects(c, a, b)))); }
    case 'aspH': { const hs = (c.ls + n.h - 1) % 12; return anyOf(list(c, n.a).map(a => a == null ? null : (c.Jy.ASPECTS[a] || []).includes(((hs - P[a].sign + 12) % 12) + 1))); }
    case 'ca': { const bs = list(c, n.b); return anyOf(list(c, n.a).flatMap(a => bs.map(b => a == null || b == null ? null : (a !== b && (signOfRef(c, a) === signOfRef(c, b) || aspects(c, a, b)))))); }
    case 'sep': { const a = pr(c, n.a), b = pr(c, n.b); if (a == null || b == null) return null; const d = arc(lonOfRef(c, a), lonOfRef(c, b)); return (n.max == null || d <= n.max) && (n.min == null || d > n.min); }
    case 'relH': { const a = pr(c, n.a), b = pr(c, n.b); if (a == null || b == null) return null; return n.k.includes(((signOfRef(c, b) - signOfRef(c, a) + 12) % 12) + 1); }
    case 'occ': {
      const ref = n.from === 'lagna' ? null : pr(c, n.from);
      const cnt = n.pool.filter(q => q !== ref && n.h.includes(houseFrom(c, q, n.from))).length;
      return cnt >= (n.min || 1);
    }
    case 'lagnaIn': return n.signs.includes(c.ls);
    case 'tithi': { const t = c.ch.panchang && c.ch.panchang.tithiNo; return t ? t >= n.lo && t <= n.hi : null; }
    case 'nak': { const p = pr(c, n.p); const nk = p === 'asc' ? c.ch.asc.nak : P[p] && P[p].nak; return nk ? n.naks.includes(nk.idx) : null; }
    case 'retro': { const p = pr(c, n.p); return p == null || p === 'asc' ? null : !!P[p].retro; }
    case 'combustApp': { const p = pr(c, n.p); return p == null || p === 'asc' ? null : !!P[p].combust; }
    case 'alsoOwns': { const p = pr(c, n.p); if (p == null || p > 6) return null; const own = c.Jy.lordshipsOf ? c.Jy.lordshipsOf(p, c.ls) : []; return own.some(h => n.h.includes(h)); }
    case 'shadbalaGt': { const s = c.ch.strength || []; const a = s[n.a], b = s[n.b]; if (!a || !b || typeof a.ratio !== 'number' || typeof b.ratio !== 'number') return null; return a.ratio > b.ratio; }
    case 'notCombustSS': { const p = pr(c, n.p); const o = combOrb(p, P[p].retro, 'ss'); return o == null ? null : arc(P[p].lon, P[0].lon) > o; }
    case 'combustSS': { const p = pr(c, n.p); const o = combOrb(p, P[p].retro, n.table); return o == null ? null : arc(P[p].lon, P[0].lon) <= o; }
    case 'gandanta': { const p = pr(c, n.p); if (p == null) return null; return gDist(lonOfRef(c, p)) <= n.w + 1e-9; }
    case 'gandantaTime': { const p = pr(c, n.p); if (p == null || p === 'asc') return null; const sp = Math.abs(P[p].speed || 0); if (!sp) return null; return gDist(P[p].lon) <= sp * n.minutes / 1440; }
    case 'isX': return n.in.includes(c.X);
    case 'yuddhaX': return c.X != null && c.Y != null && arc(P[c.X].lon, P[c.Y].lon) <= 1;
    case 'exchX': return c.X != null && c.Y != null;
    case 'exchDus': {
      if (c.X == null || c.Y == null) return null;
      const hx = houseFrom(c, c.X, 'lagna'), hy = houseFrom(c, c.Y, 'lagna');
      if (!DUS.includes(hx) || !DUS.includes(hy)) return false;
      const others = [0, 1, 2, 3, 4, 5, 6, 7, 8].filter(q => q !== c.X && q !== c.Y);
      return !others.some(q => P[q].sign === P[c.X].sign || P[q].sign === P[c.Y].sign || aspects(c, q, c.X) || aspects(c, q, c.Y));
    }
    case 'kalaSarpa': return ksSides(c).max === 7;
    case 'kalaSarpaPartial': return ksSides(c).max === 6;
    case 'mangalRef': {
      const refs = [['Lagna', null], ['Moon', 1], ['Venus', 5]];
      let hit = 0, cov = 0;
      refs.forEach(([, r]) => { const h = r == null ? houseFrom(c, 2, 'lagna') : houseFrom(c, 2, r);
        if ([1, 2, 4, 7, 8, 12].includes(h)) { hit++; const row = n.table[String(h)]; if (row && row.includes(P[2].sign)) cov++; } });
      return hit ? cov === hit : null;
    }
    default: return null;
  }
}
function gDist(lon) { const j = [0, 120, 240, 360]; return Math.min(...j.map(x => Math.abs(norm(lon) - x))); }
function ksSides(c) {
  const rahu = c.P[7].lon, a = [0, 1, 2, 3, 4, 5, 6].map(i => norm(c.P[i].lon - rahu) < 180);
  const n1 = a.filter(Boolean).length;
  return { max: Math.max(n1, 7 - n1), dir: n1 >= 4 ? 'rk' : 'kr', out: a.map((v, i) => [i, v]).filter(z => z[1] !== (n1 >= 4)).map(z => z[0]) };
}

/* ------------------------------------------------------------ timing ---- */
function span(ch) { const t0 = ch.input && ch.input.ms != null ? ch.input.ms : ch.vim.mds[0].start; return { t0, t1: t0 + 100 * YMS }; }
function dashaRows(ch) {
  if (G._dr && G._dr.ch === ch) return G._dr.rows;
  const Jy = J(), rows = [];
  if (ch.vim && ch.vim.mds) {
    const { t0, t1 } = span(ch);
    ch.vim.mds.filter(m => m.end > t0 && m.start < t1).forEach(m => {
      let sub = [];
      try { sub = Jy.subPeriods ? Jy.subPeriods(ch.vim.seq, m.lord, m.start, m.end - m.start) || [] : []; } catch (e) { sub = []; }
      rows.push({ md: m.lord, start: m.start, end: m.end, ads: sub.map(a => ({ lord: a.lord, start: a.start, end: a.end })) });
    });
  }
  G._dr = { ch, rows };
  return rows;
}
function runningAt(ch, ms) {
  for (const m of dashaRows(ch)) if (ms >= m.start && ms < m.end) { const a = m.ads.find(x => ms >= x.start && ms < x.end); return { md: m.md, ad: a ? a.lord : null }; }
  return null;
}
function dashaTiming(ch, pids, ref, pairs) {
  const rows = dashaRows(ch), { t0 } = span(ch);
  const mds = [], ads = [], both = [];
  rows.forEach(m => {
    if (pids.includes(m.md)) mds.push({ lord: m.md, start: Math.max(m.start, t0), end: m.end });
    m.ads.forEach(a => {
      if (a.end <= ref) return;
      if (pids.includes(a.lord) && !pids.includes(m.md)) ads.push({ md: m.md, ad: a.lord, start: a.start, end: a.end });
      const pairOk = pairs ? pairs.some(p => p[0] === m.md && p[1] === a.lord) : (pids.includes(m.md) && pids.includes(a.lord));
      if (pairOk) both.push({ md: m.md, ad: a.lord, start: Math.max(a.start, t0), end: a.end });
    });
  });
  const now = runningAt(ch, ref);
  const active = !!(now && (pids.includes(now.md) || pids.includes(now.ad)));
  return { mds, ads: ads.slice(0, 4), both: both.slice(0, 4), now, active, t0 };
}
function segs(ch, id, a, b) {
  try { return J().signSegments ? J().signSegments(id, a, b, ch.mode) || [] : []; } catch (e) { if (root.GDDiag) root.GDDiag.note('gdwr.segs', e); return []; }
}
function sadeSati(ch, ref) {
  const { t0, t1 } = span(ch), mS = ch.planets[1].sign, S = segs(ch, 6, t0, t1);
  const out = []; let cur = null;
  S.forEach(s => {
    const rel = ((s.sign - mS + 12) % 12) + 1;
    const kind = [12, 1, 2].includes(rel) ? 'sade' : rel === 4 ? 'kantaka' : rel === 8 ? 'ashtama' : null;
    if (cur && cur.kind === kind) { cur.end = s.end; cur.parts.push({ rel, sign: s.sign, start: s.start, end: s.end }); return; }
    if (cur) out.push(cur);
    cur = kind ? { kind, start: s.start, end: s.end, parts: [{ rel, sign: s.sign, start: s.start, end: s.end }] } : null;
  });
  if (cur) out.push(cur);
  /* a retrograde Saturn can step back out of the zone for a few months: same-kind windows less than ~13 months
     apart are one cycle; the gap is kept and shown */
  const merged = [];
  out.forEach(w => { const last = merged.filter(x => x.kind === w.kind).pop();
    if (last && w.start - last.end < 400 * DAY && merged[merged.length - 1] === last) { last.gaps = (last.gaps || []).concat([{ start: last.end, end: w.start }]); last.end = w.end; w.parts.forEach(q => { const lp = last.parts[last.parts.length - 1]; if (lp && lp.sign === q.sign) lp.end = q.end; else last.parts.push(q); }); }
    else merged.push(w); });
  out.length = 0; merged.forEach(x => out.push(x));
  const av = ch.av || {};
  out.forEach(w => {
    w.parts.forEach(p => { p.sav = av.sav ? av.sav[p.sign] : null; p.bav = av.bav && av.bav[6] ? av.bav[6][p.sign] : null; });
    w.dasha = runningAt(ch, Math.max(w.start, t0));
    w.now = ref >= w.start && ref < w.end;
  });
  return out;
}
function doubleTransit(ch, ref, years) {
  const P = ch.planets, Jy = J(), ls = ch.asc.sign, t1 = ref + years * YMS;
  const JS = segs(ch, 4, ref, t1), SS = segs(ch, 6, ref, t1);
  const l7 = Jy.houseLord(ls, 7), h7 = (ls + 6) % 12, m7 = (P[1].sign + 6) % 12, l7s = P[l7].sign;
  const infl = (pid, from, target) => from === target || (Jy.ASPECTS[pid] || []).includes(((target - from + 12) % 12) + 1);
  const cuts = [...new Set([ref, t1, ...JS.map(s => s.start), ...SS.map(s => s.start)].filter(x => x >= ref && x <= t1))].sort((a, b) => a - b);
  const at = (L, ms) => { const s = L.find(x => ms >= x.start && ms < x.end); return s ? s.sign : null; };
  const lag = [], moon = [];
  for (let i = 0; i < cuts.length - 1; i++) {
    const a = cuts[i], b = cuts[i + 1], mid = (a + b) / 2, js = at(JS, mid), ss = at(SS, mid);
    if (js == null || ss == null) continue;
    const okL = (infl(4, js, h7) || infl(4, js, l7s)) && (infl(6, ss, h7) || infl(6, ss, l7s));
    const okM = infl(4, js, m7) && infl(6, ss, m7);
    const push = (L, ok) => { if (!ok) return; const last = L[L.length - 1]; if (last && Math.abs(last.end - a) < DAY) last.end = b; else L.push({ start: a, end: b, js, ss }); };
    push(lag, okL); push(moon, okM);
  }
  const sig = new Set([l7, 5, 4]); P.forEach(p => { if (p.id <= 8 && p.house === 7) sig.add(p.id); });
  for (let q = 0; q <= 8; q++) if ((Jy.ASPECTS[q] || []).includes(((h7 - P[q].sign + 12) % 12) + 1)) sig.add(q);
  const decorate = w => {
    const ads = []; dashaRows(ch).forEach(m => m.ads.forEach(x => { if (x.end > w.start && x.start < w.end) ads.push({ md: m.md, ad: x.lord, start: x.start, end: x.end, open: sig.has(m.md) || sig.has(x.lord) }); }));
    w.ads = ads; w.open = ads.some(x => x.open); w.now = ref >= w.start && ref < w.end; return w;
  };
  return { lag: lag.map(decorate), moon: moon.map(decorate), l7, h7, m7, sig: [...sig] };
}
function nodalReturns(ch, ref) {
  const { t0, t1 } = span(ch), n = ch.planets[7].sign;
  return segs(ch, 7, t0 + 2 * YMS, t1).filter(s => s.sign === n).map(s => ({ start: s.start, end: s.end, now: ref >= s.start && ref < s.end }));
}
function antarRel(ch, ref) {
  const P = ch.planets, R = J().REL || [], ls = ch.asc.sign, Ll = J().houseLord(ls, 1);
  const rows = dashaRows(ch), i = rows.findIndex(m => ref >= m.start && ref < m.end);
  const pick = [rows[i], rows[i + 1]].filter(Boolean);
  const good = ['exalted', 'moola', 'own', 'rel1', 'rel2'];
  return pick.map(m => ({ md: m.md, start: m.start, end: m.end, ads: m.ads.map(a => {
    const rel = ((P[a.lord].sign - P[m.md].sign + 12) % 12) + 1;
    const fr = a.lord <= 6 && m.md <= 6 && ((R[m.md] || [])[a.lord] === 1 || (Ll <= 6 && (R[Ll] || [])[a.lord] === 1));
    const wp = a.lord <= 6 && good.includes((P[a.lord].dignity || {}).key);
    const cat = DUS.includes(rel) ? 'dus' : [2, 7].includes(rel) ? 'maraka' : [4, 10].includes(rel) ? 'best' : null;
    return { lord: a.lord, start: a.start, end: a.end, rel, cat, soft: cat === 'dus' && fr && wp, now: ref >= a.start && ref < a.end };
  }) }));
}
function dusDasha(ch, ref) {
  const P = ch.planets, Jy = J(), ls = ch.asc.sign, rows = dashaRows(ch);
  return [6, 8, 12].map(h => {
    const L = Jy.houseLord(ls, h), k = (P[L].dignity || {}).key || '';
    const mds = rows.filter(m => m.md === L).map(m => ({ start: m.start, end: m.end, now: ref >= m.start && ref < m.end }));
    return { h, lord: L, dig: k, lighter: ['exalted', 'moola', 'own', 'rel1', 'rel2'].includes(k), heavier: ['debilitated', 'rel-1', 'rel-2'].includes(k), inDus: DUS.includes(P[L].house), house: P[L].house, mds };
  });
}

/* ------------------------------------------------------------ analysis -- */
function itemStatus(it, ok) {
  if (ok !== true) return null;
  const effs = [...new Set(it.views.map(v => v.e).filter(e => e && e !== 'note'))];
  if (!effs.length) return 'note';
  if (effs.length === 1) return effs[0];
  return effs.includes('cancel') ? 'disputed' : effs.includes('intensify') ? 'mixed' : effs[0];
}
function instances(r, ch) {
  const P = ch.planets, Jy = J(), e = r.each, out = [];
  if (!e) return [{ X: null, Y: null, H: null, label: '' }];
  if (e.planets) e.planets.forEach(p => out.push({ X: p, label: e.names ? e.names[p] : PL(p) }));
  if (e.lords) e.lords.forEach(h => out.push({ X: Jy.houseLord(ch.asc.sign, h), H: h, label: (e.names ? e.names[h] + ' — ' : '') + ORD(h) + ' lord ' + PL(Jy.houseLord(ch.asc.sign, h)) }));
  if (e.exchange) {
    const SL = Jy.SIGNLORD;
    for (let a = 0; a <= 6; a++) for (let b = a + 1; b <= 6; b++) if (SL[P[a].sign] === b && SL[P[b].sign] === a) {
      const ha = P[a].house, hb = P[b].house, hs = [ha, hb];
      const kind = hs.some(h => DUS.includes(h)) ? 'Dainya' : hs.includes(3) ? 'Khala' : 'Maha';
      out.push({ X: a, Y: b, label: `${kind} — ${PL(a)} (house ${ha}) ⇄ ${PL(b)} (house ${hb})`, kind });
    }
  }
  if (e.pairs) for (let i = 0; i < e.pairs.length; i++) for (let j = i + 1; j < e.pairs.length; j++) { const a = e.pairs[i], b = e.pairs[j]; if (arc(P[a].lon, P[b].lon) <= 1) out.push({ X: a, Y: b, label: `${PL(a)} – ${PL(b)}` }); }
  return out;
}
function pidsOf(r, c) {
  const raw = (r.timing && r.timing.dasha) || [];
  const s = new Set(); raw.forEach(x => { const p = pr(c, x); if (typeof p === 'number') s.add(p); });
  return [...s];
}
function grade(r, c, inst) {
  const g = r.grader; if (!g) return null;
  const P = c.P, X = inst.io.X, Y = inst.io.Y;
  if (g.type === 'mangal') {
    const H6 = [1, 2, 4, 7, 8, 12], pct = { 12: 50, 1: 60, 2: 80, 4: 80, 7: 100, 8: 100 };
    const refs = [['Lagna', houseFrom(c, 2, 'lagna')], ['Moon', houseFrom(c, 2, 1)], ['Venus', houseFrom(c, 2, 5)]];
    const hit = refs.filter(z => H6.includes(z[1]));
    const lvl = ['none', 'Mild', 'Moderate', 'High'][hit.length];
    const lowered = inst.cancelled && hit.length >= 2 ? ['', '', 'Mild', 'Moderate'][hit.length] : null;
    return { label: lowered ? `${lvl} → ${lowered}` : lvl, cls: hit.length >= 3 ? 'bad' : hit.length === 2 ? 'warn' : 'neu',
      lines: [`Mars counted from Lagna: house ${refs[0][1]}; from Moon: house ${refs[1][1]}; from Venus: house ${refs[2][1]} → ${hit.length} of 3 references (S5 grade: ${lvl}${lowered ? '; lowered one step to ' + lowered + ' because a recognised cancellation applies (S5)' : ''}).`,
        `S2 traditional severity: ${hit.map(z => `${z[0]} → ${ORD(z[1])} house = ${pct[z[1]]}%`).join('; ') || '—'}${inst.intens ? ' (raised further: Saturn / Rahu / Ketu / Sun with Mars, S2)' : ''}.`], src: ['S5', 'S2'] };
  }
  if (g.type === 'count') {
    const n = inst.strength.filter(s => s.ok === true).length;
    return { label: `${n} of ${inst.strength.length} conditions`, cls: n >= 2 ? 'good' : n === 1 ? 'warn' : 'neu', lines: [`${n} of the ${inst.strength.length} listed conditions hold (shown as a count — the sources give no scoring rule).`], src: g.views.map(v => v.s) };
  }
  if (g.type === 'orb' || g.type === 'orbNode') {
    const a = g.type === 'orb' ? g.a : X;
    const d = g.type === 'orb' ? arc(P[g.a].lon, P[g.b].lon) : Math.min(arc(P[a].lon, P[7].lon), arc(P[a].lon, P[8].lon));
    const lines = g.bands.map(b => { const cut = b.cuts.find(x => d <= x[0]); return `${b.s}: ${cut ? cut[1] : '—'}`; });
    const first = g.bands[0].cuts.find(x => d <= x[0]);
    return { label: `${d.toFixed(1)}° — ${first ? first[1].replace(/ \(.*\)/, '') : ''}`, cls: 'neu', lines: [`Separation ${d.toFixed(2)}°.`, ...lines], src: g.bands.map(b => b.s) };
  }
  if (g.type === 'kalasarpa') {
    const k = ksSides(c), nodeAlone = ![0, 1, 2, 3, 4, 5, 6].some(i => P[i].sign === P[7].sign || P[i].sign === P[8].sign);
    const perfect = k.max === 7 && nodeAlone;
    return { label: perfect ? 'perfect (S14)' : k.max === 7 ? 'partial (S14: a planet in a node sign)' : 'partial (6 of 7)', cls: perfect ? 'bad' : 'warn',
      lines: [`${k.max} of 7 planets on one side; ${k.dir === 'rk' ? 'planets lie in the zodiacal arc Rahu → Ketu' : 'planets lie in the zodiacal arc Ketu → Rahu'}${k.out.length ? '; outside: ' + k.out.map(PL).join(', ') : ''}.`,
        'Direction naming is disputed: S15 calls the Rahu → Ketu form “ascending … slightly more favorable”, S13 calls the ascending form “more challenging”. Both views are kept.',
        `S14 “perfect” test: nodes alone in their signs — ${nodeAlone ? 'yes' : 'no'}; all seven within the axis — ${k.max === 7 ? 'yes' : 'no'}. S14’s third clause (each sign holding a planet) is ambiguous and is not tested.`], src: ['S14', 'S15', 'S13', 'S11'] };
  }
  if (g.type === 'gandanta') {
    const d = gDist(lonOfRef(c, X));
    return { label: `${d.toFixed(2)}° from the junction${d <= 1 ? ' — within 1°' : ''}`, cls: d <= 1 ? 'bad' : 'warn', lines: [`${PL(X)} is ${d.toFixed(2)}° from the nearest water–fire junction. ${d <= 1 ? 'Inside the strongest degree (S41).' : 'Outside the 1° core (S41) but inside the 3°20′ window.'}`], src: ['S41'] };
  }
  if (g.type === 'combust') {
    const p = X, d = arc(P[p].lon, P[0].lon), lab = d < 3 ? 'very tight (<3°)' : d <= 8 ? 'moderate (3–8°)' : 'mild (8° to the orb)';
    const app = !!P[p].combust;
    return { label: `${d.toFixed(1)}° — ${lab}`, cls: d < 3 ? 'bad' : 'warn', lines: [`${PL(p)} is ${d.toFixed(2)}° from the Sun${P[p].retro ? ' (retrograde)' : ''}; Surya Siddhanta orb ${combOrb(p, P[p].retro, 'ss')}° (S43). S45 band: ${lab}.`,
      `The app's own combustion flag for ${PL(p)}: ${app ? 'combust' : 'not combust'}${app ? '' : ' — the app uses its own (different) orbs; the disagreement is shown, not resolved'}.`], src: ['S43', 'S45'] };
  }
  if (g.type === 'yuddha') {
    const a = X, b = Y;
    const venus = a === 5 || b === 5 ? `Venus (${PL(5)}) wins in S60’s quoted rule.` : 'S60: the planet further north wins — needs ecliptic latitude, which the app does not expose: winner not determined by this rule.';
    const lower = P[a].deg < P[b].deg ? a : b;
    const mars = a === 2 || b === 2 ? ' S68: Mars is generally the loser.' : '';
    return { label: 'winner disputed', cls: 'warn', lines: [`Separation ${arc(P[a].lon, P[b].lon).toFixed(2)}° (zodiacal longitude; S60 says apparent longitude should be used — approximate).`, venus, `S59 “third rule” (lower degree wins): ${PL(lower)}.${mars}`], src: ['S60', 'S59', 'S68'] };
  }
  return null;
}

G.analyse = function (ch, ref) {
  const D = G.data(); if (!D || !ch || !ch.planets) return null;
  ref = ref || Date.now();
  if (G._memo && G._memo.ch === ch && Math.abs(G._memo.ref - ref) < 6 * 3600e3) return G._memo.A;
  const res = [];
  D.rules.forEach(r => {
    const insts = instances(r, ch), shown = [];
    insts.forEach(io => {
      const c = mkCtx(ch, io.X, io.Y, io.H);
      if (r.each && r.each.when && ev(r.each.when, c) !== true) return;
      const formed = ev(r.formation.c, c);
      const evItems = L => (L || []).map(it => { const ok = it.c ? ev(it.c, c) : null; return { it, ok, st: it.apply === false ? (ok ? 'note' : null) : itemStatus(it, ok) }; });
      const variants = evItems(r.variants), strength = evItems(r.strength), cancel = evItems(r.cancel);
      const live = cancel.filter(x => x.it.apply !== false && x.ok === true);
      const cancelled = live.some(x => x.st === 'cancel');
      const disputed = !cancelled && live.some(x => x.st === 'disputed');
      const weakened = live.some(x => x.st === 'reduce' || x.st === 'disputed' || x.st === 'cancel');
      const intens = strength.some(x => x.ok === true && x.st === 'intensify') || live.some(x => x.st === 'intensify' || x.st === 'mixed');
      const inst = { r, io, formed, variants, strength, cancel, cancelled, disputed, weakened, intens };
      inst.verdict = formed !== true ? (formed === false ? 'notformed' : 'unknown') : cancelled ? 'cancelled' : disputed ? 'disputed' : weakened ? 'weakened' : 'active';
      inst.grade = formed === true ? grade(r, c, inst) : null;
      const pids = pidsOf(r, c);
      const t = r.timing || {};
      inst.time = { pids, dasha: pids.length ? dashaTiming(ch, pids, ref, t.dashaPairs) : null };
      if (formed === true) {
        if (t.transit === 'nodalReturn') inst.time.nodal = nodalReturns(ch, ref);
        if (t.special === 'gandantaMoonDasha' && io.X === 1) inst.time.gmoon = true;
        inst.time.notes = (t.notes || []).filter(nn => !nn.c || ev(nn.c, c) === true);
      }
      if (t.transit === 'sadesati') inst.time.sade = sadeSati(ch, ref);
      if (t.transit === 'doubleTransit7') inst.time.dt = doubleTransit(ch, ref, 15);
      if (t.special === 'antarRel') inst.time.antar = antarRel(ch, ref);
      if (t.special === 'dusDasha') inst.time.dus = dusDasha(ch, ref);
      inst.facts = factLines(r, c, io);
      shown.push(inst);
    });
    res.push({ r, insts: shown });
  });
  const flat = res.flatMap(x => x.insts);
  const A = { ch, ref, rules: res, data: D,
    counts: { rules: D.rules.length, formed: flat.filter(i => i.formed === true && !['transit', 'dasha'].includes(i.r.kind)).length,
      active: flat.filter(i => i.verdict === 'active' || i.verdict === 'weakened').filter(i => !['transit', 'dasha'].includes(i.r.kind)).length,
      cancelled: flat.filter(i => i.verdict === 'cancelled').length, disputed: flat.filter(i => i.verdict === 'disputed').length } };
  G._memo = { ch, ref, A };
  return A;
};
function factLines(r, c, io) {
  const P = c.P, s = new Set();
  const walk = n => { if (!n || typeof n !== 'object') return; ['p', 'a', 'b'].forEach(k => { const v = n[k]; (Array.isArray(v) ? v : [v]).forEach(x => { const p = pr(c, x); if (typeof p === 'number' && p <= 8) s.add(p); }); }); (n.all || n.any || n.items || []).forEach(walk); };
  walk(r.formation.c); if (io.X != null && io.X !== 'asc') s.add(io.X); if (io.Y != null) s.add(io.Y);
  if (r.id === 'WR-KEMADRUMA' || r.id === 'WR-SHAKATA' || r.id === 'WR-SADESATI') s.add(1);
  if (r.id === 'WR-MANGAL') { s.add(2); s.add(1); s.add(5); }
  if (r.id === 'WR-KALASARPA') [0, 1, 2, 3, 4, 5, 6, 7, 8].forEach(x => s.add(x));
  const L = [...s].sort((a, b) => a - b).map(p => `${PL(p)}: ${SGF[P[p].sign]} ${P[p].deg.toFixed(2)}°, house ${P[p].house}${P[p].retro && p < 7 ? ', retrograde' : ''}${P[p].dignity && P[p].dignity.name ? ', ' + P[p].dignity.name : ''}`);
  if (io.X === 'asc') L.unshift(`Lagna: ${SGF[c.ch.asc.sign]} ${c.ch.asc.deg.toFixed(2)}°`);
  return L;
}

/* ------------------------------------------------------------- render --- */
const VERD = {
  active: ['active', 'bad', 'good'], weakened: ['active — mitigated', 'warn', 'warn'], cancelled: ['cancelled', 'good', 'bad'],
  disputed: ['cancellation disputed', 'warn', 'warn'], notformed: ['not formed', 'neu', 'neu'], unknown: ['not evaluable', 'neu', 'neu'] };
const verdPill = i => { const v = VERD[i.verdict]; const good = i.r.tone === 'good';
  const t = good && i.verdict === 'active' ? 'formed' : good && i.verdict === 'cancelled' ? 'broken (cancelled)' : v[0];
  return pill(t, good ? v[2] : v[1]); };
const EFF = { cancel: ['cancels', 'good'], reduce: ['weakens', 'warn'], intensify: ['intensifies', 'bad'], support: ['supports', 'good'], note: ['note only', 'neu'] };
function srcRef(D, s) { const S = D.sources[s]; if (!S) return esc(s);
  const ver = (D.verified && D.verified.sources || []).includes(s);
  return `<a href="${esc(S.url)}" target="_blank" rel="noopener noreferrer" title="${esc(S.title)}">${esc(s)} · ${esc(S.site)}</a>${ver ? ' <span class="hint" title="excerpt re-checked against the live page">✔</span>' : ''}`; }
function viewsHTML(D, views) {
  return `<ul style="margin:2px 0 0 18px;display:grid;gap:2px">${views.map(v => `<li>${srcRef(D, v.s)}${v.e ? ' ' + pill(EFF[v.e][0], EFF[v.e][1]) : ''}<br><span class="hint">\u201c${esc(v.q)}\u201d</span></li>`).join('')}</ul>`;
}
const tick = ok => ok === true ? '✓' : ok === false ? '✗' : '·';
function itemsHTML(D, L, kind) {
  if (!L.length) return '<div class="hint">The sources list no conditions of this kind.</div>';
  return `<ul style="margin:2px 0 0 18px;display:grid;gap:4px">${L.map(x => {
    const it = x.it, na = it.apply === false;
    const st = x.ok === true ? (na ? pill('true in this chart — not applied', 'neu') : kind === 'cancel' ? stPill(x.st) : pill('present', x.st === 'intensify' ? 'bad' : 'good')) : x.ok === false ? '<span class="hint">not present</span>' : `<span class="hint">${it.c ? 'not evaluable here' : 'not machine-checkable'}</span>`;
    return `<li>${tick(x.ok)} ${esc(it.text)} — ${st}${it.interp ? `<br><span class="hint">Reading used: ${esc(it.interp)}</span>` : ''}<details style="margin-top:2px"><summary class="hint">source${it.views.length > 1 ? 's (' + it.views.length + ')' : ''}</summary>${viewsHTML(D, it.views)}</details></li>`;
  }).join('')}</ul>`;
}
function stPill(st) {
  return st === 'cancel' ? pill('present — cancels (all sources agree)', 'good') : st === 'disputed' ? pill('present — sources disagree: cancels vs weakens', 'warn')
    : st === 'reduce' ? pill('present — weakens', 'warn') : st === 'intensify' ? pill('present — intensifies', 'bad') : st === 'mixed' ? pill('present — sources disagree', 'warn') : pill('present — note', 'neu');
}
const ageAt = (ms, t0) => Math.max(0, Math.floor((ms - t0) / YMS));
const mark = (a, b, ref) => ref >= a && ref < b ? ' ' + pill('running now', 'accent') : '';
function timingHTML(A, i) {
  const D = A.data, ref = A.ref, T = i.time, r = i.r, out = [];
  if (T.dasha) {
    const d = T.dasha;
    out.push(`<div class="hint">Planets whose periods deliver this result: ${T.pids.map(PL).join(', ')}.${d.now ? ` Running now: ${PL(d.now.md)} MD › ${PL(d.now.ad)} AD.` : ''}</div>`);
    out.push(d.mds.map(m => `<div class="tabn">${esc(PL(m.lord))} mahadasha: ${fmt(m.start)} – ${fmt(m.end)} (age ${ageAt(m.start, d.t0)}–${ageAt(m.end, d.t0)})${mark(m.start, m.end, ref)}</div>`).join('') || '<div class="hint">No mahadasha of these planets within 100 years of birth.</div>');
    if (d.both.length) out.push(`<div class="hint" style="margin-top:4px">${r.timing.dashaPairs ? 'The period pair the source names' : 'Mahadasha and antardasha both of these planets'} (next):</div>${d.both.map(x => `<div class="tabn">${esc(PL(x.md))} › ${esc(PL(x.ad))}: ${fmt(x.start)} – ${fmt(x.end)}${mark(x.start, x.end, ref)}</div>`).join('')}`);
    if (d.ads.length) out.push(`<div class="hint" style="margin-top:4px">Their next antardashas inside other mahadashas:</div>${d.ads.map(x => `<div class="tabn">${esc(PL(x.md))} › ${esc(PL(x.ad))}: ${fmt(x.start)} – ${fmt(x.end)}${mark(x.start, x.end, ref)}</div>`).join('')}`);
  }
  if (T.gmoon) out.push('<div>The Moon is in gandanta: by S41 life begins at the Mercury → Ketu mahadasha handover (see the first periods of the dasha table).</div>');
  if (T.nodal) out.push(`<div class="hint" style="margin-top:4px">Transiting Rahu back in its natal sign (≈ every 18.6 years, S15):</div>${T.nodal.slice(0, 6).map(n => `<div class="tabn">${fmtM(n.start)} – ${fmtM(n.end)}${n.now ? ' ' + pill('now', 'accent') : ''}</div>`).join('')}`);
  if (T.sade) {
    const W = T.sade.filter(w => w.end > ref - 3 * YMS).slice(0, 6);
    const NM = { sade: 'Sade Sati', kantaka: 'Dhaiya (Kantaka Shani, 4th)', ashtama: 'Dhaiya (Ashtama Shani, 8th)' };
    out.push(`<div class="hint">Saturn's transit windows from the natal Moon (${SGF[A.ch.planets[1].sign]}), from the app's own ephemeris. Ashtakavarga per S35: sign with SAV below 28 → undesirable; Saturn BAV 4 or more → good.</div>`);
    out.push(W.map(w => `<div class="tabn"><b>${esc(NM[w.kind])}</b>: ${fmt(w.start)} – ${fmt(w.end)}${w.now ? ' ' + pill('running now', 'accent') : ''}${w.gaps ? `<br><span class="hint">Saturn steps back out of the zone (retrograde): ${w.gaps.map(g => fmtM(g.start) + '–' + fmtM(g.end)).join(', ')}</span>` : ''}<br><span class="hint">${w.parts.map(p => `${p.rel === 12 ? 'rising' : p.rel === 1 ? 'peak' : p.rel === 2 ? 'setting' : ORD(p.rel)} in ${SGF[p.sign]} ${fmtM(p.start)}–${fmtM(p.end)}: SAV ${p.sav}${p.sav != null ? (p.sav < 28 ? ' (below 28 — harder, S35)' : ' (28+)') : ''}, Saturn BAV ${p.bav}${p.bav != null ? (p.bav >= 4 ? ' (4+ — good, S35)' : '') : ''}`).join(' · ')}${w.dasha ? ` · dasha at start: ${PL(w.dasha.md)} › ${PL(w.dasha.ad)} (S37: a good dasha softens it)` : ''}</span></div>`).join('') || '<div class="hint">No window in range.</div>');
  }
  if (T.dt) {
    const dt = T.dt, row = w => `<div class="tabn">${fmt(w.start)} – ${fmt(w.end)} (Jupiter in ${SGF[w.js]}, Saturn in ${SGF[w.ss]})${w.now ? ' ' + pill('now', 'accent') : ''} ${w.open ? pill('dasha also open', 'good') : pill('dasha not open', 'neu')}${w.open ? `<br><span class="hint">${w.ads.filter(x => x.open).slice(0, 3).map(x => `${PL(x.md)} › ${PL(x.ad)} ${fmtM(x.start)}–${fmtM(x.end)}`).join(' · ')}</span>` : ''}</div>`;
    out.push(`<div class="hint">7th house ${SGF[dt.h7]}, 7th lord ${PL(dt.l7)} (natal ${SGF[A.ch.planets[dt.l7].sign]}). Dasha significators (S61): ${dt.sig.map(PL).join(', ')}. Next 15 years:</div>`);
    out.push(`<div><b>From the Lagna</b> (both influence the 7th house or its lord)</div>${dt.lag.slice(0, 8).map(row).join('') || '<div class="hint">No window in the next 15 years.</div>'}`);
    out.push(`<div style="margin-top:4px"><b>From the Moon</b> (7th from Moon, ${SGF[dt.m7]})</div>${dt.moon.slice(0, 6).map(row).join('') || '<div class="hint">No window in the next 15 years.</div>'}`);
  }
  if (T.antar) {
    const CAT = { dus: ['6/8/12 — difficult', 'bad'], maraka: ['2/7 — maraka', 'warn'], best: ['4/10 — best', 'good'] };
    out.push(T.antar.map(m => `<div style="margin-top:4px"><b>${PL(m.md)} mahadasha</b> ${fmtM(m.start)} – ${fmtM(m.end)}</div>${m.ads.map(a => `<div class="tabn">${PL(a.lord)} AD ${fmtM(a.start)}–${fmtM(a.end)}: ${ORD(a.rel)} from ${PL(m.md)} ${a.cat ? pill(CAT[a.cat][0], CAT[a.cat][1]) : '<span class="hint">no rule</span>'}${a.soft ? ' ' + pill('lessened (friend & well placed, S56)', 'good') : ''}${a.now ? ' ' + pill('running now', 'accent') : ''}</div>`).join('')}`).join(''));
  }
  if (T.dus) {
    out.push(T.dus.map(x => `<div class="tabn"><b>${ORD(x.h)} lord ${PL(x.lord)}</b> (in house ${x.house}, ${esc(x.dig || '—')}): ${x.mds.map(m => `${fmtM(m.start)}–${fmtM(m.end)}${m.now ? ' ' + pill('running now', 'accent') : ''}`).join(', ') || 'no mahadasha in range'}<br><span class="hint">${x.lighter ? 'Well placed → trouble lesser (S56). ' : x.heavier ? 'Debilitated / enemy sign → trouble more (S56). ' : ''}${x.inDus ? 'Placed in a dusthana → “the evil cancels out” per S53 (S55/S56 do not give this exception).' : ''}</span></div>`).join(''));
  }
  (T.notes || []).forEach(n => out.push(`<div class="hint">${esc(n.text)}</div>${viewsHTML(D, n.views)}`));
  out.push(`<details><summary class="hint">Timing rule${r.timing.views.length > 1 ? 's' : ''} quoted</summary>${viewsHTML(D, r.timing.views)}</details>`);
  return out.join('');
}
function cardHTML(A, i) {
  const D = A.data, r = i.r, g = i.grade;
  const kindP = pill(r.kind === 'yoga' ? 'yoga' : r.kind === 'dosha' ? 'dosha' : r.kind, r.tone === 'good' ? 'good' : r.tone === 'bad' ? 'bad' : 'neu');
  const act = i.time.dasha && i.time.dasha.active ? pill('active in the running dasha', 'accent') : '';
  const fvars = i.variants.length ? `<div class="hint" style="margin-top:4px">Variant definitions (other sources):</div>${itemsHTML(D, i.variants, 'var')}` : '';
  const notEnc = (r.not_encoded || []).length ? `<div class="hint" style="margin-top:4px">Not applied (reason stated): ${r.not_encoded.map(x => `${esc(x.text)} — ${esc(x.reason)}`).join(' · ')}</div>` : '';
  const strengthBody = `${g ? g.lines.map(l => `<div>${esc(l)}</div>`).join('') : ''}${r.grader && r.grader.views ? `<details><summary class="hint">grading source${r.grader.views.length > 1 ? 's' : ''}</summary>${viewsHTML(D, r.grader.views)}</details>` : ''}${r.grader && r.grader.bands ? `<div class="hint">${r.grader.bands.map(b => `${esc(b.s)}: \u201c${esc(b.q)}\u201d`).join('<br>')}</div>` : ''}<div class="hint" style="margin-top:4px">${r.tone === 'good' ? 'Strengthening' : 'Intensifying / strength'} conditions listed by the sources:</div>${itemsHTML(D, i.strength, 'str')}`;
  const sCount = i.strength.filter(x => x.ok === true).length, wCount = i.cancel.filter(x => x.ok === true && x.it.apply !== false).length;
  const sLabel = g ? pill(g.label, g.cls) : pill(`${sCount} strengthening · ${wCount} weakening/cancelling present`, 'neu');
  const nCancel = i.cancel.filter(x => x.ok === true && x.it.apply !== false).length;
  const cPill = nCancel ? (i.cancelled ? pill(nCancel + ' present — cancelled', 'good') : i.disputed ? pill(nCancel + ' present — disputed', 'warn') : pill(nCancel + ' present', 'warn')) : pill('none present', r.tone === 'good' ? 'good' : 'bad');
  const app = r.app_overlap ? `<div class="hint">Relation to the app's own engine: ${esc(r.app_overlap)}</div>` : '';
  const isTimingOnly = ['transit', 'dasha'].includes(r.kind);
  return `<div class="yg" data-gdwr-rule="${esc(r.id)}" data-gdwr-verdict="${i.verdict}" data-gdwr-kind="${esc(r.kind)}">
    <h3>${esc(r.name)}${i.io.label ? ' — ' + esc(i.io.label) : ''} ${kindP} ${isTimingOnly ? '' : verdPill(i)} ${act}</h3>
    <div class="hint">${esc(r.area || '')} · rule ${esc(r.id)}</div>
    ${i.facts.length ? `<div class="hint">${i.facts.map(esc).join(' · ')}</div>` : ''}
    <details><summary><b>Rule reference &amp; formation</b> ${isTimingOnly ? '' : (i.formed === true ? pill('conditions met', 'neu') : i.formed === false ? pill('conditions not met', 'neu') : pill('not evaluable', 'neu'))}</summary><div class="in" style="padding:10px;display:grid;gap:4px">
      <div><b>Rule:</b> ${esc(r.formation.text)}</div>${viewsHTML(D, r.formation.views)}${fvars}${notEnc}${app}</div></details>
    ${isTimingOnly ? '' : `<details><summary><b>Strength</b> ${sLabel}</summary><div class="in" style="padding:10px;display:grid;gap:4px">${strengthBody}</div></details>
    <details><summary><b>Cancellations</b> ${cPill}</summary><div class="in" style="padding:10px;display:grid;gap:4px">${itemsHTML(D, i.cancel, 'cancel')}<div class="hint">“Cancels” = every source quoted for the item calls it a cancellation; when one source cancels and another only weakens, the item is marked disputed and the result is not declared cancelled on its strength alone.</div></div></details>`}
    <details${isTimingOnly ? ' open' : ''}><summary><b>Delivery timeframe</b> ${act}</summary><div class="in" style="padding:10px;display:grid;gap:4px">${timingHTML(A, i)}</div></details>
  </div>`;
}
G.panelHTML = function (ch, ref) {
  const A = G.analyse(ch, ref);
  if (!A) return '<p class="hint">Web-sourced rules are not available in this build.</p>';
  G._last = A;
  const D = A.data, st = D.stats;
  const chart = A.rules.filter(x => !['transit', 'dasha'].includes(x.r.kind));
  const timingR = A.rules.filter(x => ['transit', 'dasha'].includes(x.r.kind));
  const formedCards = chart.flatMap(x => x.insts.filter(i => i.formed === true || (x.r.each && x.r.each.when)));
  const notFormed = chart.filter(x => !x.insts.some(i => i.formed === true || (x.r.each && x.r.each.when)));
  const kinds = st.source_kinds || {};
  const head = `<p class="hint" style="margin:0 0 8px">${st.rules} rules collected from ${st.sources_cited} public sources (${kinds.web || 0} websites, ${kinds.social || 0} social-media posts, ${kinds.document || 0} shared documents, ${kinds.wiki || 0} wiki) on ${esc(D.retrieved)}; ${st.items} formation variants, strength and cancellation conditions, ${st.views} quoted source excerpts. Every result below is evaluated on this chart. Sources marked ✔ were re-checked word for word before integration. These are practitioner rules from the web — kept separate from the book-based yogas above, and conflicting views are shown side by side.</p>`;
  const sumRow = `<div style="display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px">${pill(A.counts.formed + ' formed', 'neu')} ${pill(A.counts.active + ' active', 'bad')} ${pill(A.counts.cancelled + ' cancelled', 'good')} ${pill(A.counts.disputed + ' disputed', 'warn')}</div>`;
  const filt = `<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 8px"><label class="hint">Show <select id="gdwrFilter"><option value="">all results</option><option value="live">active / mitigated / disputed</option><option value="cancelled">cancelled</option></select></label></div>`;
  const nf = notFormed.length ? `<details style="margin-top:10px"><summary><b>Checked — not formed in this chart</b> <span class="hint">(${notFormed.length})</span></summary><div class="in" style="padding:10px;display:grid;gap:6px">${notFormed.map(x => `<div><b>${esc(x.r.name)}</b> — ${esc(x.r.formation.text)} <span class="hint">(${x.r.formation.views.map(v => esc(v.s)).join(', ')})</span></div>`).join('')}</div></details>` : '';
  const srcList = Object.entries(D.sources).sort((a, b) => +a[0].slice(1) - +b[0].slice(1)).map(([k, s]) => `<li>${esc(k)} ${(D.verified.sources || []).includes(k) ? '✔ ' : ''}<a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.site)} — ${esc(s.title)}</a> <span class="hint">(${esc(s.kind)}${s.date ? ', ' + esc(s.date) : ''})</span></li>`).join('');
  const rej = (D.rejected || []).map(x => `<li>${esc(x.s)}: ${esc(x.reason)}</li>`).join('');
  return `<div id="gdwrPanel">${head}${sumRow}${filt}
    <div class="grid g2" id="gdwrGrid">${formedCards.map(i => cardHTML(A, i)).join('')}</div>
    ${nf}
    <h3 style="margin:14px 0 8px">Delivery timeframes — transits and dasha rules</h3>
    <div class="grid g2">${timingR.flatMap(x => x.insts).map(i => cardHTML(A, i)).join('')}</div>
    <details style="margin-top:10px"><summary><b>All sources</b> <span class="hint">(${Object.keys(D.sources).length}; ✔ = excerpts re-checked)</span></summary><div class="in" style="padding:10px"><ol style="margin:0 0 0 18px;display:grid;gap:2px;list-style:none">${srcList}</ol>${rej ? `<div class="hint" style="margin-top:6px">Rejected:</div><ul style="margin:0 0 0 18px">${rej}</ul>` : ''}${(D.verified.corrections || []).length ? `<div class="hint" style="margin-top:6px">Corrections made during verification: ${D.verified.corrections.map(esc).join(' ')}</div>` : ''}</div></details>
    <div class="hint" style="margin-top:8px">Benefics in these rules are those the sources name. Houses are whole-sign from the Lagna unless a rule says “from the Moon / Venus / Jupiter”. Aspects are the app's whole-sign graha drishti. Statements about hardship are traditional claims quoted from the sources, not predictions.</div>
  </div>`;
};
G.render = function (ch, ref) {
  const el = typeof document !== 'undefined' && document.getElementById('gdWebRules'); if (!el || !ch) return;
  try { el.innerHTML = G.panelHTML(ch, ref || Date.now()); bind(el); }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdwr.render', e); el.innerHTML = '<p class="hint">Web-sourced rules could not be computed for this chart.</p>'; }
};
function bind(el) {
  const f = el.querySelector('#gdwrFilter');
  if (f) f.addEventListener('change', () => el.querySelectorAll('#gdwrGrid [data-gdwr-verdict]').forEach(c => {
    const v = c.dataset.gdwrVerdict, k = f.value;
    c.style.display = !k || (k === 'live' && ['active', 'weakened', 'disputed'].includes(v)) || (k === 'cancelled' && v === 'cancelled') ? '' : 'none';
  }));
}
const shortName = i => i.r.name.replace(/\s*\(.*?\)\s*/g, ' ').replace(/\s+/g, ' ').trim() + (i.io.label ? ' — ' + i.io.label : '');
G.summaryHTML = function (ch, ref) {
  try {
    const A = G.analyse(ch, ref); if (!A) return '';
    const chart = A.rules.filter(x => !['transit', 'dasha'].includes(x.r.kind)).flatMap(x => x.insts.filter(i => i.formed === true));
    const row = (lab, L, cls) => L.length ? `<div><span class="hint">${lab}:</span> ${L.map(i => pill(shortName(i), cls)).join(' ')}</div>` : '';
    const sade = A.rules.find(x => x.r.id === 'WR-SADESATI'), sw = sade && sade.insts[0] && sade.insts[0].time.sade.find(w => w.now);
    return `<div id="gdwrSummary" style="margin-top:8px"><div class="hint" style="margin-bottom:4px">Web-sourced rules (cited practitioner rules, applied to this chart) — <a href="#" data-gdwr-open="1">open the section</a></div>
      ${row('Active', chart.filter(i => i.verdict === 'active' || i.verdict === 'weakened'), 'warn')}${row('Cancellation disputed', chart.filter(i => i.verdict === 'disputed'), 'warn')}${row('Cancelled', chart.filter(i => i.verdict === 'cancelled'), 'good')}
      ${sw ? `<div><span class="hint">Saturn now:</span> ${pill(sw.kind === 'sade' ? 'Sade Sati until ' + fmtM(sw.end) : 'Dhaiya until ' + fmtM(sw.end), 'warn')}</div>` : ''}</div>`;
  } catch (e) { return ''; }
};
if (typeof document !== 'undefined') document.addEventListener('click', e => {
  const a = e.target && e.target.closest && e.target.closest('[data-gdwr-open]'); if (!a) return;
  e.preventDefault();
  const tab = document.querySelector('#tabbar [data-tab="predictions"]'); if (tab) tab.click();
  setTimeout(() => { const b = document.querySelector('#secRail [data-goto="s-webrules"]'); if (b) b.click();
    else { const sec = document.getElementById('s-webrules'); if (sec && sec.scrollIntoView) sec.scrollIntoView({ behavior: 'smooth' }); } }, 60);
});
G.reportLines = function (ch, ref) {
  try {
    const A = G.analyse(ch, ref); if (!A) return [];
    const D = A.data, L = [`Web-sourced rules: ${D.stats.rules} rules, ${D.stats.sources_cited} sources (retrieved ${D.retrieved}).`];
    A.rules.forEach(x => x.insts.forEach(i => {
      if (['transit', 'dasha'].includes(x.r.kind)) return;
      if (i.formed !== true && !(x.r.each && x.r.each.when)) return;
      L.push(`- ${shortName(i)}: ${i.verdict}${i.grade ? ' · strength ' + i.grade.label : ''} [formation: ${x.r.formation.views.map(v => v.s).join(', ')}]`);
      i.cancel.filter(c => c.ok === true && c.it.apply !== false).forEach(c => L.push(`    cancellation present (${c.st}): ${c.it.text} [${c.it.views.map(v => v.s + ':' + (v.e || '')).join(', ')}]`));
      const d = i.time.dasha; if (d) { const m = d.mds.find(z => z.end > A.ref) || d.mds[d.mds.length - 1]; if (m) L.push(`    timing: ${PL(m.lord)} mahadasha ${fmtM(m.start)}–${fmtM(m.end)}${d.active ? ' (active now)' : ''}`); }
    }));
    const sade = A.rules.find(x => x.r.id === 'WR-SADESATI');
    if (sade && sade.insts[0]) sade.insts[0].time.sade.filter(w => w.end > A.ref).slice(0, 3).forEach(w => L.push(`- Saturn ${w.kind === 'sade' ? 'Sade Sati' : w.kind === 'kantaka' ? 'Dhaiya (4th)' : 'Dhaiya (8th)'}: ${fmtM(w.start)}–${fmtM(w.end)}`));
    const dt = A.rules.find(x => x.r.id === 'WR-DOUBLETRANSIT');
    if (dt && dt.insts[0]) dt.insts[0].time.dt.lag.slice(0, 3).forEach(w => L.push(`- Double transit on the 7th: ${fmtM(w.start)}–${fmtM(w.end)}${w.open ? ' (dasha also open)' : ''}`));
    return L;
  } catch (e) { return []; }
};
G._ev = (n, ch, X, Y, H) => ev(n, mkCtx(ch, X, Y, H));
})(typeof window !== 'undefined' ? window : globalThis);
