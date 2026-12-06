/* ==========================================================================
   GDRK — chart rankings against a 100,000-chart reference sample
   --------------------------------------------------------------------------
   Data: <script type="application/json" id="gd-rank-data"> written by
   knowledge-base/pipeline/reference_build.py from the sample produced by
   knowledge-base/pipeline/reference_sample.mjs (100,000 random charts,
   1900-2020, Indian latitudes, built and scored by this same app's code —
   the same generator and seed as the app's own GD_buildReference()).

   What is ranked (percentile = share of the 100,000 charts at or below):
     * Chart vitality   — the app's chartQuality(); its percentile() now reads
                          the 100,000-chart distribution (migration 0008).
     * Purusharthas     — Dharma (houses 1, 5, 9), Artha (2, 6, 10),
                          Kama (3, 7, 11), Moksha (4, 8, 12). Each house is
                          scored from three classical measures the app already
                          computes: Bhava Bala (rupas), Sarvashtakavarga
                          bindus, and the house lord's quality index. Each is
                          standardised against the sample (z), averaged, and
                          put on a 50 ± 10 scale; a purushartha is the mean of
                          its three houses. The weights (equal thirds) are this
                          tool's choice, stated here, not a classical rule.
     * Yogas            — for every yoga card: how many of the 100,000 charts
                          form it, and where this chart's strength stands
                          (core yogas: strength %; Encyclopedia yogas and web
                          rule library: Ordinary / Strong / Maha level).
   No outcome data is involved: this ranks charts against charts, not people.
   ========================================================================== */
(function (root) {
'use strict';
const R = root.GDRK = { version: 1 };
const PUR = [
  ['dharma', 'Dharma', 'duty, virtue, fortune, father, teachers, faith'],
  ['artha', 'Artha', 'wealth, work, career, resources, status'],
  ['kama', 'Kama', 'desires, relationships, marriage, gains, friends'],
  ['moksha', 'Moksha', 'liberation, inner life, home and peace, endings, letting go'],
];
const PLF = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SGF = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const ORD = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pill = (t, c, title) => `<span class="pill ${c}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
const J = () => root.Jy || {};

/* ------------------------------------------------------------- data ------ */
let D = null;
R.data = function () {
  if (D) return D;
  try { const el = typeof document !== 'undefined' && document.getElementById('gd-rank-data'); D = el ? (root.GDZ ? root.GDZ.json('gd-rank-data') : JSON.parse(el.textContent)) : null; }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdrk.data', e); D = null; }
  if (D) prep(D);
  return D;
};
function cumOf(h) { if (!h.cum) { let s = 0; h.cum = h.c.map(x => (s += x)); } return h.cum; }
function prep(d) { [d.vitality, d.yogaBalance].concat(d.houses, Object.values(d.puru)).forEach(cumOf); }
/* share (0..1) of the sample at or below v, for a histogram {lo, s, c} with bins of 1/s */
function shareLE(h, v) {
  const cum = cumOf(h), k = Math.floor(v * (h.s || 10) + 1e-9) - h.lo;
  if (k < 0) return 0;
  return cum[Math.min(k, cum.length - 1)] / cum[cum.length - 1];
}
const P100 = s => Math.max(0, Math.min(100, Math.round(s * 100)));
R.N = () => (R.data() || {}).n || 0;
R.vitalityPct = v => { const d = R.data(); return d ? P100(shareLE(d.vitality, v)) : null; };
const fmtN = n => Number(n).toLocaleString('en-IN');
/* percentages of the sample: small values keep a decimal so rare yogas do not all read "0%" */
function fp(x) { const v = x * 100; return v === 0 ? '0%' : v < 0.1 ? '<0.1%' : v < 10 ? v.toFixed(1) + '%' : Math.round(v) + '%'; }
function rarity(f) { return f < 0.01 ? ['very rare', 'good'] : f < 0.05 ? ['rare', 'good'] : f < 0.15 ? ['uncommon', 'accent'] : f < 0.4 ? ['common', 'neu'] : ['very common', 'neu']; }
function band(p) {
  return p >= 75 ? ['winning strongly — top quarter', 'good'] : p >= 60 ? ['winning — above most charts', 'good']
    : p >= 40 ? ['middle of the range', 'accent'] : p >= 25 ? ['weakened — below most charts', 'warn'] : ['weak — bottom quarter', 'bad'];
}

/* ------------------------------------------------------- purusharthas ---- */
const memo = new WeakMap();
R.houses = function (ch) {
  const d = R.data(); if (!d || !ch || !ch.planets) return null;
  const m = memo.get(ch); if (m && m.houses) return m.houses;
  const Jy = J(), ls = ch.asc.sign;
  let bb = null;
  try { bb = Jy.bhavaBala(ch, Jy.shadbala(ch, {})); } catch (e) { if (root.GDDiag) root.GDDiag.note('gdrk.bhavaBala', e); return null; }
  const mu = d.house.mu, sd = d.house.sd;
  const out = [];
  for (let k = 0; k < 12; k++) {
    const h = k + 1, sign = (ls + k) % 12, lord = Jy.houseLord(ls, h);
    const lq = ch._q && ch._q[lord] && isFinite(ch._q[lord].q) ? ch._q[lord].q : 50;
    const rupa = bb[k].rupa, sav = ch.av.sav[sign];
    const z = { bb: (rupa - mu.bb) / sd.bb, sav: (sav - mu.sav) / sd.sav, lq: (lq - mu.lq) / sd.lq };
    const score = 50 + 10 * (z.bb + z.sav + z.lq) / 3;
    out.push({ h, sign, lord, rupa, sav, lq, z, score, pct: P100(shareLE(d.houses[k], score)),
               occ: ch.planets.filter(p => p.id <= 8 && p.sign === sign).map(p => p.id) });
  }
  memo.set(ch, Object.assign(m || {}, { houses: out }));
  return out;
};
R.purusharthas = function (ch) {
  const d = R.data(), H = R.houses(ch); if (!d || !H) return null;
  const list = PUR.map(([id, name, about]) => {
    const hs = d.puruHouses[id].map(h => H[h - 1]);
    const score = hs.reduce((s, x) => s + x.score, 0) / 3;
    const pct = P100(shareLE(d.puru[id], score));
    return { id, name, about, houses: hs, score, pct, band: band(pct) };
  });
  const order = list.slice().sort((a, b) => b.pct - a.pct || b.score - a.score);
  order.forEach((p, i) => { p.rank = i + 1; });
  return { list, order, best: order[0], worst: order[3] };
};
function barHTML(label, v, sub) {
  const c = v >= 60 ? 'good' : v >= 40 ? 'accent' : v >= 25 ? 'warn' : 'bad';
  return `<div style="display:flex;align-items:center;gap:8px;margin:4px 0;flex-wrap:wrap"><span style="min-width:150px;flex:0 1 190px"><b>${esc(label)}</b>${sub ? `<br><span class="hint">${esc(sub)}</span>` : ''}</span><span style="flex:1;min-width:120px;max-width:260px;height:9px;background:var(--surface2);border-radius:3px;display:block"><i style="display:block;height:100%;width:${v}%;background:var(--${c});border-radius:3px"></i></span><b class="tabn">${v}%</b></div>`;
}
function houseWhy(x) {
  const d = R.data(), cm = d.house.comp[x.h - 1];
  const t = [`Bhava Bala ${x.rupa.toFixed(2)} rupa (average for this house ${cm.bb.mean.toFixed(2)})`,
             `${x.sav} SAV bindus (average ${cm.sav.mean.toFixed(1)})`,
             `lord ${PLF[x.lord]} quality ${x.lq.toFixed(0)} (average ${cm.lq.mean.toFixed(0)})`];
  return t.join(' · ');
}
R.overviewHTML = function (ch) {
  try {
    const P = R.purusharthas(ch); if (!P) return '';
    return `<div class="card" id="gdrkOverview" style="margin-top:14px"><h3>Purusharthas — where this chart wins and where it is weaker</h3>
      <p class="hint">Percentile against ${fmtN(R.N())} charts built and scored by this same code: the share of those charts whose houses for that aim are as strong or weaker.</p>
      ${P.order.map(p => barHTML(`${p.rank}. ${p.name}`, p.pct, p.band[0])).join('')}
      <p style="margin:6px 0 0">Strongest: <b>${esc(P.best.name)}</b> (${P.best.pct}%). Weakest: <b>${esc(P.worst.name)}</b> (${P.worst.pct}%). <a href="#" data-gdrk-open="1">Full ranking, house by house</a></p></div>`;
  } catch (e) { if (root.GDDiag) root.GDDiag.note('gdrk.overview', e); return ''; }
};

/* --------------------------------------------------------------- yogas --- */
function coreStats(y) {
  const d = R.data(); if (!d) return null;
  const e = d.core[y.name], N = d.n;
  if (!e) return { none: true, N };
  const f = e.c / N, out = { N, f, e };
  if (y.pct != null && e.h.length) {
    const tot = e.n - e.nul; let below = 0, eq = 0;
    e.h.forEach((c, i) => { const p = e.lo + i; if (p < y.pct) below += c; else if (p === y.pct) eq += c; });
    out.beats = tot ? below / tot : 0;                // share of instances weaker than this one
    out.top = f * (tot ? (tot - below) / tot : 0);    // share of all charts with this yoga at this strength or more
  }
  return out;
}
R.coreLine = function (y) {
  try {
    const s = coreStats(y); if (!s) return '';
    const bad = y.tone === 'bad' || y.cat === 'Dosha';
    let t;
    if (s.none) t = `Not formed in any of the ${fmtN(s.N)} reference charts — exceptionally rare by this tool's rules.`;
    else {
      const rr = rarity(s.f);
      t = `Found in <b>${fp(s.f)}</b> of ${fmtN(s.N)} charts ${pill(rr[0], rr[1])}`;
      if (s.beats != null) t += bad
        ? ` · intensity ${y.pct}% is higher than in <b>${Math.round(s.beats * 100)}%</b> of the charts that have it`
        : ` · strength ${y.pct}% beats <b>${Math.round(s.beats * 100)}%</b> of the charts that have it · <b>top ${fp(s.top)}</b> of all charts for this yoga`;
      if (bad) t += ` · ${fp(1 - s.f)} of charts are free of it`;
    }
    return `<div class="gdrk-line hint" data-gdrk-yoga="${esc(y.name)}" style="margin:4px 0;padding:4px 8px;border-left:3px solid var(--accent);background:var(--surface2);border-radius:3px">📊 <b>Ranking</b>: ${t}</div>`;
  } catch (e) { return ''; }
};
const LVN = ['Ordinary', 'Strong', 'Maha'];
function levelLine(e, lv, bad, what) {
  const N = R.N(); if (!N) return '';
  if (!e) return `Not formed in any of the ${fmtN(N)} reference charts.`;
  const c = e[0] + e[1] + e[2], f = c / N, rr = rarity(f);
  let t = `Found in <b>${fp(f)}</b> of ${fmtN(N)} charts ${pill(rr[0], rr[1])}`;
  if (bad) return t + ` · ${fp(1 - f)} of charts are free of it`;
  const at = e.slice(lv).reduce((s, x) => s + x, 0) / N;
  t += ` · Strong or Maha in ${fp((e[1] + e[2]) / N)}, Maha in ${fp(e[2] / N)}`;
  t += ` · this chart (${LVN[lv]}): <b>top ${fp(at)}</b> of all charts for this ${what}`;
  return t;
}
const LINE = (attr, id, t) => `<div class="gdrk-line hint" ${attr}="${esc(id)}" style="margin:4px 0;padding:4px 8px;border-left:3px solid var(--accent);background:var(--surface2);border-radius:3px">📊 <b>Ranking</b>: ${t}</div>`;
R.encLine = function (dd) {
  try {
    const d = R.data(); if (!d || !dd || !dd.r) return '';
    const lv = dd.level === 'maha' ? 2 : dd.level === 'strong' ? 1 : 0;
    return LINE('data-gdrk-enc', dd.r.id, levelLine(d.enc[dd.r.id], lv, dd.tone === 'bad', 'yoga'));
  } catch (e) { return ''; }
};
R.webLine = function (it) {
  try {
    const d = R.data(); if (!d || !it || !it.r || it.r.kind !== 'n') return '';
    const lv = it.st && it.st.level === 'maha' ? 2 : it.st && it.st.level === 'strong' ? 1 : 0;
    return LINE('data-gdrk-web', it.r.id, levelLine(d.web[it.r.id], lv, it.r.tone === 'b', 'rule'));
  } catch (e) { return ''; }
};
function countShares(h, v) {          // {fewer, same, more} shares for an integer count histogram
  const N = h.c.reduce((s, x) => s + x, 0); let fewer = 0, same = 0;
  h.c.forEach((c, i) => { const k = h.lo + i; if (k < v) fewer += c; else if (k === v) same += c; });
  return { fewer: fewer / N, same: same / N, more: (N - fewer - same) / N };
}
function yogaCounts(ch, ref) {
  const out = { ng: (ch.yogas || []).filter(y => !(y.tone === 'bad' || y.cat === 'Dosha')).length, ne: null, nw: null };
  try { if (root.GDYE) { const S = root.GDYE.scanCached ? root.GDYE.scanCached(ch, ref) : root.GDYE.scan(ch, ref); out.ne = S ? S.detected.length : null; } } catch (e) {}
  try { if (root.GDWB && root.GDWB.natalScan) out.nw = root.GDWB.natalScan(ch).length; } catch (e) {}
  return out;
}
R.yogaRank = function (ch, ref) {
  const d = R.data(); if (!d || !ch) return null;
  const m = memo.get(ch); if (m && m.yr) return m.yr;
  let bal = null;
  try { const q = J().predict.chartQuality(ch); bal = q.parts[2][1]; } catch (e) {}
  const cnt = yogaCounts(ch, ref || Date.now());
  const yr = { balance: bal, balancePct: bal == null ? null : P100(shareLE(d.yogaBalance, bal)), counts: cnt,
               ng: countShares(d.counts.ng, cnt.ng), ne: cnt.ne == null ? null : countShares(d.counts.ne, cnt.ne),
               nw: cnt.nw == null ? null : countShares(d.counts.nw, cnt.nw) };
  // the rarest favourable yogas in this chart (core + encyclopedia)
  const rare = [];
  (ch.yogas || []).forEach(y => { if (y.tone === 'bad' || y.cat === 'Dosha') return; const s = coreStats(y); if (s && !s.none) rare.push({ name: y.name, kind: 'core', f: s.f, top: s.top != null ? s.top : s.f }); });
  try {
    const S = root.GDYE && (root.GDYE.scanCached ? root.GDYE.scanCached(ch, ref || Date.now()) : null);
    (S ? S.detected : []).forEach(x => { if (x.tone === 'bad') return; const e = d.enc[x.r.id]; if (!e) return; const lv = x.level === 'maha' ? 2 : x.level === 'strong' ? 1 : 0;
      rare.push({ name: x.r.name, kind: 'encyclopedia', f: (e[0] + e[1] + e[2]) / d.n, top: e.slice(lv).reduce((s, v) => s + v, 0) / d.n, level: LVN[lv] }); });
  } catch (e) {}
  yr.rarest = rare.sort((a, b) => a.top - b.top).filter((x, i, a) => a.findIndex(z => z.name === x.name) === i).slice(0, 10);
  memo.set(ch, Object.assign(m || {}, { yr }));
  return yr;
};
R.yogaSummaryHTML = function (ch, ref) {
  try {
    const Y = R.yogaRank(ch, ref); if (!Y) return '';
    const cl = (s, v, what) => s ? `<li>${v} ${what}: more than <b>${fp(s.fewer)}</b> of charts, as many as ${fp(s.same)}, fewer than ${fp(s.more)}</li>` : '';
    return `<div class="card" id="gdrkYogas" style="margin-bottom:12px"><h3 style="margin-top:0">Yoga ranking against ${fmtN(R.N())} charts</h3>
      ${Y.balancePct != null ? barHTML('Yoga balance', Y.balancePct, 'good minus difficult yogas (the vitality score’s yoga part)') : ''}
      <ul style="margin:6px 0 0 18px">${cl(Y.ng, Y.counts.ng, 'favourable core yogas')}${cl(Y.ne, Y.counts.ne, 'Encyclopedia yogas formed')}${cl(Y.nw, Y.counts.nw, 'web-library birth-chart rules formed')}</ul>
      ${Y.rarest.length ? `<div style="margin-top:6px"><span class="hint">Rarest favourable yogas in this chart (share of all charts that have them at this strength or more):</span><br>${Y.rarest.map(x => pill(`${x.name} · top ${fp(x.top)}`, x.top < 0.05 ? 'good' : 'neu', x.kind + (x.level ? ', ' + x.level : ''))).join(' ')}</div>` : ''}
      <p class="hint" style="margin:6px 0 0">Every yoga card below carries a 📊 Ranking line: how many of the ${fmtN(R.N())} charts form it and where this chart's strength stands among them.</p></div>`;
  } catch (e) { if (root.GDDiag) root.GDDiag.note('gdrk.yogaSummary', e); return ''; }
};

/* ------------------------------------------------------------- section --- */
R.sectionHTML = function (ch, ref) {
  const d = R.data(); if (!d) return '<p class="hint">Ranking data is not embedded in this build.</p>';
  const P = R.purusharthas(ch), H = R.houses(ch); if (!P) return '<p class="hint">Rankings could not be computed for this chart.</p>';
  let vit = '';
  try { const q = J().predict.chartQuality(ch); vit = `<div class="card"><h3 style="margin-top:0">Chart vitality</h3><div style="display:flex;gap:14px;align-items:baseline;flex-wrap:wrap"><b style="font-size:26px" class="tabn">${q.total.toFixed(1)}</b>${pill(q.tier, 'accent')}<span>Outranks <b>${q.pct}%</b> of ${fmtN(d.n)} charts.</span></div><p class="hint" style="margin:6px 0 0">Median of the sample ${d.summary.vitality.median}, 10th percentile ${d.summary.vitality.p10}, 90th percentile ${d.summary.vitality.p90}. Structural soundness only (see the overview card for what it measures).</p></div>`; } catch (e) {}
  const pcards = P.list.map(p => {
    const hs = p.houses.slice().sort((a, b) => b.pct - a.pct);
    return `<div class="yg" data-gdrk-puru="${p.id}"><h3>${esc(p.name)} ${pill('#' + p.rank + ' of 4', p.rank === 1 ? 'good' : p.rank === 4 ? 'warn' : 'neu')} ${pill(p.band[0], p.band[1])}</h3>
      <div class="hint">${esc(p.about)} — houses ${p.houses.map(x => x.h).join(', ')}</div>
      ${barHTML('Percentile', p.pct, `score ${p.score.toFixed(1)} (sample median ${d.summary.puru[p.id].median})`)}
      <ul style="margin:4px 0 0 18px;display:grid;gap:3px">${hs.map(x => `<li><b>${ORD(x.h)} house</b> (${SGF[x.sign]}, lord ${PLF[x.lord]}${x.occ.length ? ', with ' + x.occ.map(i => PLF[i]).join(', ') : ''}): <b>${x.pct}%</b> ${x.pct >= 60 ? pill('strong point', 'good') : x.pct < 40 ? pill('weak point', 'warn') : ''}<br><span class="hint">${esc(houseWhy(x))}</span></li>`).join('')}</ul></div>`;
  }).join('');
  const rows = H.map(x => `<tr><td><b>${x.h}</b></td><td>${SGF[x.sign]}</td><td>${PLF[x.lord]}</td><td class="tabn">${x.rupa.toFixed(2)}</td><td class="tabn">${x.sav}</td><td class="tabn">${x.lq.toFixed(0)}</td><td class="tabn">${x.score.toFixed(1)}</td><td class="tabn"><b>${x.pct}%</b></td><td>${PUR.find(([id]) => d.puruHouses[id].includes(x.h))[1]}</td></tr>`).join('');
  return `${vit}
    <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Purushartha ranking — where this chart is winning and where it is weaker</h3>
      ${P.order.map(p => barHTML(`${p.rank}. ${p.name}`, p.pct, p.band[0])).join('')}
      <p style="margin:6px 0 0">Winning: <b>${esc(P.list.filter(p => p.pct >= 60).map(p => p.name).join(', ') || 'none above the 60th percentile')}</b>. Weakened: <b>${esc(P.list.filter(p => p.pct < 40).map(p => p.name).join(', ') || 'none below the 40th percentile')}</b>.</p></div>
    <div class="grid g2" style="margin-top:12px">${pcards}</div>
    <details style="margin-top:12px"><summary><b>All twelve houses ranked</b></summary><div class="tw" tabindex="0" role="region" aria-label="Scrollable table"><table><thead><tr><th scope="col">House</th><th scope="col">Sign</th><th scope="col">Lord</th><th scope="col">Bhava Bala (rupa)</th><th scope="col">SAV</th><th scope="col">Lord quality</th><th scope="col">Score</th><th scope="col">Percentile</th><th scope="col">Purushartha</th></tr></thead><tbody>${rows}</tbody></table></div></details>
    <details style="margin-top:8px"><summary><b>How these rankings are made</b></summary><div class="in hint" style="padding:10px;display:grid;gap:4px">
      <div>Reference: ${fmtN(d.n)} random birth charts (${esc(d.generator.dates)}; ${esc(d.generator.place)}; ${esc(d.generator.ayanamsa)}), built by this app's own engine and scored by the same code that scores this chart. Same generator and seed as the app's own GD_buildReference(), which reproduces these charts exactly (checked). The app's earlier 3,000-value list was frozen from an older version of the scoring code${d.check_first_3000 ? ` (median ${d.check_first_3000.refq_median} against ${d.check_first_3000.new_median_same_charts} for the same 3,000 charts scored today)` : ''}; it stays in the file for comparison but is no longer used.</div>
      <div>Percentile = share of the ${fmtN(d.n)} charts at or below this chart's score.</div>
      <div>House score: Bhava Bala (BPHS), Sarvashtakavarga bindus of the house sign, and the app's quality index of the house lord — each standardised against all houses of all sample charts, averaged with equal weight (this tool's choice), on a 50 ± 10 scale. A purushartha is the mean of its three houses: Dharma 1-5-9, Artha 2-6-10, Kama 3-7-11, Moksha 4-8-12 (the four trikonas).</div>
      <div>Winning = 60th percentile or above; weakened = below the 40th. This compares charts with charts. It is not a measured probability of success and not a ranking of people.</div></div></details>`;
};
R.render = function (ch, ref) {
  const el = typeof document !== 'undefined' && document.getElementById('gdRank'); if (!el || !ch) return;
  try { el.innerHTML = R.sectionHTML(ch, ref || Date.now()); }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdrk.render', e); el.innerHTML = '<p class="hint">Rankings could not be computed for this chart.</p>'; }
};
R.summaryHTML = function (ch) {
  try {
    const P = R.purusharthas(ch); if (!P) return '';
    return `<div id="gdrkSummary" style="margin-top:8px"><div class="hint" style="margin-bottom:4px">Purushartha ranking against ${fmtN(R.N())} charts — <a href="#" data-gdrk-open="1">open the rankings</a></div>${P.order.map(p => pill(`${p.name} ${p.pct}%`, p.pct >= 60 ? 'good' : p.pct < 40 ? 'warn' : 'neu', p.band[0])).join(' ')}</div>`;
  } catch (e) { return ''; }
};
R.reportLines = function (ch, ref) {
  try {
    const d = R.data(), P = R.purusharthas(ch); if (!P) return [];
    const L = [`Rankings against ${d.n} reference charts (share of charts at or below this chart):`];
    try { const q = J().predict.chartQuality(ch); L.push(`- Chart vitality ${q.total.toFixed(1)}: outranks ${q.pct}%.`); } catch (e) {}
    P.order.forEach(p => L.push(`- ${p.rank}. ${p.name} (houses ${p.houses.map(x => x.h).join(', ')}): ${p.pct}% — ${p.band[0]}; houses ${p.houses.map(x => `${x.h}: ${x.pct}%`).join(', ')}`));
    const Y = R.yogaRank(ch, ref);
    if (Y && Y.balancePct != null) L.push(`- Yoga balance: ${Y.balancePct}%.`);
    if (Y && Y.rarest.length) L.push(`- Rarest favourable yogas: ${Y.rarest.slice(0, 6).map(x => `${x.name} (top ${fp(x.top)})`).join('; ')}.`);
    return L;
  } catch (e) { return []; }
};
if (typeof document !== 'undefined') document.addEventListener('click', e => {
  const a = e.target && e.target.closest && e.target.closest('[data-gdrk-open]'); if (!a) return;
  e.preventDefault();
  const tab = document.querySelector('#tabbar [data-tab="predictions"]'); if (tab) tab.click();
  setTimeout(() => { const b = document.querySelector('#secRail [data-goto="s-rank"]'); if (b) b.click();
    else { const sec = document.getElementById('s-rank'); if (sec && sec.scrollIntoView) sec.scrollIntoView({ behavior: 'smooth' }); } }, 60);
});
R._shareLE = shareLE;
})(window);
