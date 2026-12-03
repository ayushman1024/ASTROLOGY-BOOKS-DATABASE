/* ============================================================================
   MYFUTURE · YOGA TIMELINE, CHART EVIDENCE AND PREDICTION JOURNAL (GDYT)
   ----------------------------------------------------------------------------
   Presentation only. Nothing here calculates a chart, a dasha or a yoga:
     * yogas        = ch.yogas, exactly as detectYogas()/rateYogas() produced them
     * dashas       = ch.vim (Vimshottari tree) + Jy.subPeriods, the engine's own
     * placements   = ch.planets[i].house / .sign and Jy.houseLord, the engine's own
     * book clauses = explicit placement conditions extracted from verse wording at
                      build time (knowledge-base/pipeline/conditions.py)
   Timing rule used (the one rateYogas() already applies to the yoga cards): a
   yoga acts in the mahadasha / antardasha of the planets that form it. The
   verses stating this are quoted in the panel, together with the classical
   exception that Nabhasa (pattern) yogas act throughout life.
   No probabilities and no scores are produced. Verse tone is a keyword signal
   and is labelled as such. The journal stores what the user writes; it is
   never read back into any rule, weight or calculation.
   ========================================================================== */
(function (root) {
'use strict';
const T = root.GDYT = { version: 1 };
const DAY = 86400000, YMS = 365.2425 * DAY;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const PLF = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SGF = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = ms => { const d = new Date(ms); return `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()}`; };
const ymd = ms => new Date(ms).toISOString().slice(0, 10);
const PL = i => ((root.Jy && root.Jy.PL) || PLF)[i] || PLF[i];
const ORD = n => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
const chartKey = ch => ch && ch.input ? ch.input.ms + '|' + ch.input.lat + '|' + ch.input.lon : '';
const chartName = ch => (ch && ch.input && (ch.input.name || ch.input.nm || ch.input.label)) || '';
const isBad = y => y.cat === 'Dosha' || y.tone === 'bad';
const yPlanets = y => (y.planets || []).filter(i => i <= 8);
const timed = y => !y.pattern && yPlanets(y).length && !/Vargottama/.test(y.name);
const kbRule = id => (root.Jy && root.Jy.kb && root.Jy.kb.byId) ? root.Jy.kb.byId(id) : null;
const cite = r => (root.GDKBX && root.GDKBX.cite && r.ext) ? root.GDKBX.cite(r) : `${r.sourceGrantha} ${r.chapter}${r.verse ? '.' + r.verse : ''}`;

/* ------------------------------------------------- classical basis -------- */
const BASIS = ['BPHS-ALT-33-94-99', 'SARAVALI-41-74', 'PHALADEEPIKA-20-54', 'RAMAN-300-1-2'];
const WHOLE_LIFE = ['BPHS-ALT-35-50', 'SARAVALI-21-20-21', 'RAMAN-300-1-88'];
function quote(id, rx) {
  const r = kbRule(id); if (!r || !r.translation) return '';
  const t = r.translation, m = rx.exec(t);
  let a = 0, b = Math.min(t.length, 320);
  if (m) { a = Math.max(0, t.lastIndexOf('.', m.index - 1) + 1); b = t.indexOf('.', m.index + m[0].length); b = b < 0 ? t.length : Math.min(t.length, b + 1, a + 420); }
  return `<li><span class="hint"><b>${esc(cite(r))}</b></span><br>“${esc(t.slice(a, b).trim())}”</li>`;
}
function basisHTML() {
  const rx = /dasa|dasha|period|bhukt/i;
  const a = BASIS.map(id => quote(id, rx)).filter(Boolean).join('');
  const b = WHOLE_LIFE.map(id => quote(id, /throughout|all times|independent|whole|felt/i)).filter(Boolean).join('');
  if (!a && !b) return '<p class="hint">The rule is the one the app\u2019s yoga cards already use. (The extension knowledge base is not loaded, so the supporting verses cannot be quoted here.)</p>';
  return `${a ? `<p class="hint" style="margin:0 0 4px">Rule applied: a yoga gives its results in the dashas of the planets that form it. Your books say:</p><ul style="margin:0 0 8px 18px;display:grid;gap:6px">${a}</ul>` : ''}
    ${b ? `<p class="hint" style="margin:0 0 4px">Recorded exception: Nabhasa (pattern) yogas act throughout life, not only in particular dashas:</p><ul style="margin:0 0 0 18px;display:grid;gap:6px">${b}</ul>` : ''}`;
}

/* ------------------------------------------------- yoga × dasha ----------- */
function analyse(ch, ref) {
  const Jy = root.Jy, t0 = ch.input.ms, t1 = t0 + 100 * YMS;
  const ys = (ch.yogas || []).filter(timed);
  const pattern = (ch.yogas || []).filter(y => y.pattern);
  const mds = ch.vim.mds.filter(m => m.end > t0 && m.start < t1).map(m => {
    const mdY = ys.filter(y => yPlanets(y).includes(m.lord));
    const ads = Jy.subPeriods(ch.vim.seq, m.lord, m.start, m.end - m.start).filter(a => a.end > t0 && a.start < t1).map(a => ({
      lord: a.lord, start: Math.max(a.start, t0), end: a.end,
      both: ys.filter(y => yPlanets(y).includes(m.lord) && yPlanets(y).includes(a.lord)),
      adOnly: ys.filter(y => !yPlanets(y).includes(m.lord) && yPlanets(y).includes(a.lord))
    }));
    return { lord: m.lord, start: Math.max(m.start, t0), end: m.end, mdY, ads };
  });
  let now = null;
  mds.forEach(m => { if (ref >= m.start && ref < m.end) { const a = m.ads.find(x => ref >= x.start && ref < x.end); now = { md: m, ad: a || null }; } });
  const windows = [];
  mds.forEach(m => m.ads.forEach(a => { if (a.both.length && a.end > ref) windows.push({ md: m.lord, ad: a.lord, start: a.start, end: a.end, yogas: a.both }); }));
  windows.sort((p, q) => p.start - q.start);
  return { ys, pattern, mds, now, windows, t0 };
}
const chip = y => `<span class="pill ${isBad(y) ? 'bad' : 'good'}" title="${esc(y.why || '')}">${esc(y.name)}</span>`;
const chips = list => list.length ? list.map(chip).join(' ') : '<span class="hint">none</span>';

T.timelineHTML = function (ch, ref) {
  try {
    if (!ch || !ch.vim || !root.Jy || !root.Jy.subPeriods) return '';
    T._ch = ch; T._ref = ref;
    const A = analyse(ch, ref), age = ms => ((ms - A.t0) / YMS).toFixed(1);
    if (!A.ys.length && !A.pattern.length) return '';
    const total = A.mds.reduce((s, m) => s + (m.end - m.start), 0);
    const bar = A.mds.map(m => {
      const g = m.mdY.filter(y => !isBad(y)).length, b = m.mdY.filter(isBad).length;
      const run = ref >= m.start && ref < m.end, past = m.end <= ref;
      return `<div title="${esc(PL(m.lord))} mahadasha ${fmt(m.start)} – ${fmt(m.end)}: ${g} yoga(s), ${b} dosha(s)" style="flex:${((m.end - m.start) / total).toFixed(4)};min-width:22px;padding:4px 3px;border-radius:4px;text-align:center;font-size:11px;line-height:1.25;background:var(--surface2);${run ? 'outline:2px solid var(--accent);' : ''}${past ? 'opacity:.55;' : ''}"><b>${esc(PL(m.lord).slice(0, 2))}</b><br><span style="color:var(--good)">${g || ''}</span>${g && b ? '·' : ''}<span style="color:var(--bad)">${b || ''}</span></div>`;
    }).join('');
    let nowHTML = '<p class="hint">The reference date is outside the first 100 years of the Vimshottari sequence.</p>';
    if (A.now) {
      const m = A.now.md, a = A.now.ad;
      const both = a ? a.both : [], mdOnly = m.mdY.filter(y => !both.includes(y)), adOnly = a ? a.adOnly : [];
      nowHTML = `<div style="margin-bottom:6px"><b>${esc(PL(m.lord))}</b> mahadasha (${fmt(m.start)} – ${fmt(m.end)})${a ? ` › <b>${esc(PL(a.lord))}</b> antardasha (${fmt(a.start)} – ${fmt(a.end)})` : ''}</div>
        <div style="display:grid;gap:5px">
          <div><span class="hint">Both period lords form the yoga (strongest activation):</span><br>${chips(both)}</div>
          <div><span class="hint">Active through the mahadasha lord:</span><br>${chips(mdOnly)}</div>
          <div><span class="hint">Touched through the antardasha lord only:</span><br>${chips(adOnly)}</div>
          ${A.pattern.length ? `<div><span class="hint">Pattern (Nabhasa-type) yogas, which the books say act throughout life:</span><br>${chips(A.pattern)}</div>` : ''}
        </div>`;
    }
    const next = A.windows.slice(0, 10).map((w, i) => `<tr><td class="tabn">${fmt(w.start)} – ${fmt(w.end)}<br><span class="hint">age ${age(w.start)}–${age(w.end)}${ref >= w.start ? ' · running' : ''}</span></td><td>${esc(PL(w.md))} › ${esc(PL(w.ad))}</td><td>${chips(w.yogas)}</td><td><button type="button" class="btn ghost" style="padding:2px 8px;font-size:12px" data-gdyt-act="jwin" data-i="${i}">+ journal</button></td></tr>`).join('');
    const mdRows = A.mds.map(m => {
      const run = ref >= m.start && ref < m.end;
      const rows = m.ads.filter(a => a.both.length || a.adOnly.length).map(a => `<tr><td class="tabn">${esc(PL(a.lord))}</td><td class="tabn">${fmt(a.start)} – ${fmt(a.end)}${ref >= a.start && ref < a.end ? ' <span class="pill warn">running</span>' : ''}</td><td>${a.both.length ? chips(a.both) : ''}${a.both.length && a.adOnly.length ? '<br>' : ''}${a.adOnly.length ? `<span class="hint">AD lord only:</span> ${chips(a.adOnly)}` : ''}</td></tr>`).join('');
      return `<details${run ? ' open' : ''}><summary><b>${esc(PL(m.lord))}</b> mahadasha · ${fmt(m.start)} – ${fmt(m.end)} <span class="hint">(age ${age(m.start)}–${age(m.end)})</span>${run ? ' <span class="pill warn">running</span>' : m.end <= ref ? ' <span class="pill neu">past</span>' : ''} · ${m.mdY.length ? chips(m.mdY) : '<span class="hint">its lord forms no detected yoga</span>'}</summary>
        ${rows ? `<div class="tw" style="margin:6px 0 10px"><table><thead><tr><th>Antardasha</th><th>Dates</th><th>Yogas activated</th></tr></thead><tbody>${rows}</tbody></table></div>` : '<p class="hint" style="margin:6px 0 10px">No antardasha in this mahadasha belongs to a yoga planet.</p>'}</details>`;
    }).join('');
    return `<div class="card" id="gdytTimeline" style="margin-bottom:14px"><h3 style="margin:0 0 6px">Yoga timeline — when each detected yoga is active</h3>
      <p class="hint" style="margin:0 0 8px">Built from the yogas listed below and the Vimshottari dashas already calculated. Green = yogas, red = doshas, counted per mahadasha. No percentages: a period is only marked by whether its lords form the yoga.</p>
      <div style="display:flex;gap:2px;margin:6px 0 10px" aria-label="Mahadasha bar">${bar}</div>
      <div class="grid g2" style="gap:12px">
        <div><h4 style="margin:0 0 6px">Running now <span class="hint">(${fmt(ref)})</span></h4>${nowHTML}</div>
        <div><h4 style="margin:0 0 6px">Next windows where both period lords form a yoga</h4>${next ? `<div class="tw"><table><thead><tr><th>Dates</th><th>MD › AD</th><th>Yogas</th><th></th></tr></thead><tbody>${next}</tbody></table></div>` : '<p class="hint">None in the first 100 years.</p>'}</div>
      </div>
      <details style="margin-top:10px"><summary><b>Every mahadasha and the yogas it activates</b></summary><div style="margin-top:6px">${mdRows}</div></details>
      <details style="margin-top:6px"><summary><b>Why these periods? (classical basis)</b></summary><div class="in" style="padding:10px">${basisHTML()}</div></details>
      <div class="hint" id="gdytToast" style="margin-top:6px" aria-live="polite"></div></div>`;
  } catch (e) { if (root.GDDiag) root.GDDiag.note('gdyt.timeline', e); return ''; }
};
T.bindTimeline = function () {
  const host = document.getElementById('yogas'); if (!host || host.dataset.gdytBound) return;
  host.dataset.gdytBound = '1';
  host.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-gdyt-act="jwin"]'); if (!b || !T._ch) return;
    const A = analyse(T._ch, T._ref), w = A.windows[+b.dataset.i]; if (!w) return;
    addEntry(T._ch, { area: '', statement: `${PL(w.md)} › ${PL(w.ad)} (${fmt(w.start)} – ${fmt(w.end)}): ${w.yogas.map(y => y.name).join(', ')} active (both period lords form the yoga).`,
      from: ymd(w.start), to: ymd(w.end), basis: w.yogas.map(y => ({ type: 'yoga', ref: y.name, label: `${y.name} — ${y.src || ''}` })).concat([{ type: 'window', ref: `${w.md}/${w.ad}`, label: `${PL(w.md)} MD › ${PL(w.ad)} AD` }]) });
    const t = document.getElementById('gdytToast'); if (t) t.textContent = 'Added to the prediction journal (Ask tab → What the books say about this chart).';
  });
};

/* ------------------------------------------------- chart evidence --------- */
let baseClauses = null;
function clausesOf(r) {
  if (r.chartClauses) return r.chartClauses;
  if (!baseClauses) {
    baseClauses = new Map();
    const bc = root.GDKBX && root.GDKBX.baseClauses;
    if (bc) Object.keys(bc).forEach(id => baseClauses.set(id, bc[id].c));
  }
  return baseClauses.get(r.ruleId) || null;
}
function facts(ch) {
  const P = ch.planets, ls = ch.asc.sign, Jy = root.Jy;
  const lord = h => Jy.houseLord(ls, h);
  return { P, ls, lord, house: i => P[i].house, sign: i => P[i].sign };
}
function holds(c, F) {
  if (c.k === 'ph') return c.p.every(p => c.h.includes(F.house(p)));
  if (c.k === 'lh') return c.h.includes(F.house(F.lord(c.l)));
  if (c.k === 'ps') return c.p.every(p => c.s.includes(F.sign(p)));
  return false;
}
function touches(c, F, A) {
  const H = A.houses, K = A.karakas || [];
  if (c.k === 'ph') return c.p.some(p => K.includes(p) || H.includes(F.house(p)));
  if (c.k === 'lh') return H.includes(c.l) || H.includes(F.house(F.lord(c.l)));
  if (c.k === 'ps') return c.p.some(p => K.includes(p) || H.includes(F.house(p)));
  return false;
}
function chartSays(c, F) {
  if (c.k === 'ph') return c.p.map(p => `${PL(p)} in the ${ORD(F.house(p))}`).join(', ');
  if (c.k === 'lh') { const l = F.lord(c.l); return `lord of the ${ORD(c.l)} (${PL(l)}) in the ${ORD(F.house(l))}`; }
  return c.p.map(p => `${PL(p)} in ${SGF[F.sign(p)]}`).join(', ');
}
function matches(ch, A) {
  const F = facts(ch), out = [];
  ((root.GD_KB && root.GD_KB.rules) || []).forEach(r => {
    const cls = clausesOf(r); if (!cls || !r.translation) return;
    cls.forEach(cl => {
      if (cl.o[1] > r.translation.length) return;
      if (!cl.c.every(c => holds(c, F))) return;
      if (A && !cl.c.some(c => touches(c, F, A))) return;
      out.push({ r, cl, says: cl.c.map(c => chartSays(c, F)).join('; ') });
    });
  });
  return out;
}
function sentenceHTML(r, cl) {
  const t = r.translation, a = cl.o[0], b = cl.o[1];
  const marks = cl.c.map(c => c.t).filter(Boolean).sort((p, q) => p[0] - q[0]);
  let html = '', i = a;
  marks.forEach(([s, e]) => { if (s < i || e > b) return; html += esc(t.slice(i, s)) + '<mark>' + esc(t.slice(s, e)) + '</mark>'; i = e; });
  return html + esc(t.slice(i, b));
}
const toneOf = cl => cl.tp.length && cl.tn.length ? 'mixed' : cl.tp.length ? 'pos' : cl.tn.length ? 'neg' : 'none';
const TONE = { pos: ['Supportive wording', 'good'], neg: ['Adverse wording', 'bad'], mixed: ['Mixed wording', 'warn'], none: ['No result words recognised', 'neu'] };

function evidenceHTML(ch, ref, areaKey) {
  const AREAS = (root.Jy.ask && root.Jy.ask.AREAS) || {};
  const keys = Object.keys(AREAS); if (!keys.length) return '<p class="hint">Life areas are not available in this build.</p>';
  if (!AREAS[areaKey]) areaKey = keys[0];
  const A = AREAS[areaKey], F = facts(ch);
  const sel = `<label>Life area <select id="gdevArea">${keys.map(k => `<option value="${esc(k)}"${k === areaKey ? ' selected' : ''}>${esc((AREAS[k].label && AREAS[k].label[0]) || k)}</option>`).join('')}</select></label>`;
  const factRows = A.houses.map(h => {
    const s = (F.ls + h - 1) % 12, occ = F.P.filter(p => p.id <= 8 && p.house === h).map(p => PL(p.id)), L = F.lord(h);
    return `<tr><td class="tabn">${ORD(h)}</td><td>${SGF[s]}</td><td>${occ.join(', ') || '—'}</td><td>${esc(PL(L))} in the ${ORD(F.house(L))} (${SGF[F.sign(L)]})</td></tr>`;
  }).join('');
  const kar = (A.karakas || []).map(k => `${PL(k)}: ${ORD(F.house(k))} house, ${SGF[F.sign(k)]}`).join(' · ');
  // running dasha lords and the area houses they rule or occupy (facts only)
  let dash = '';
  try {
    const md = ch.vim.mds.find(m => ref >= m.start && ref < m.end);
    if (md) {
      const ad = root.Jy.subPeriods(ch.vim.seq, md.lord, md.start, md.end - md.start).find(a => ref >= a.start && ref < a.end);
      const link = l => { const rules = A.houses.filter(h => F.lord(h) === l), occ = A.houses.includes(F.house(l)) ? F.house(l) : null, kk = (A.karakas || []).includes(l);
        const bits = []; if (rules.length) bits.push(`rules the ${rules.map(ORD).join(', ')}`); if (occ) bits.push(`sits in the ${ORD(occ)}`); if (kk) bits.push('is a karaka of this area');
        return bits.length ? bits.join(', ') : 'no direct link to this area\u2019s houses'; };
      dash = `<div style="margin-top:6px"><span class="hint">Running periods:</span> <b>${esc(PL(md.lord))}</b> MD (${link(md.lord)})${ad ? ` › <b>${esc(PL(ad.lord))}</b> AD (${link(ad.lord)})` : ''}</div>`;
    }
  } catch (e) { /* facts are optional */ }
  // detected yogas linked to the area by lordship / karaka
  const lords = new Map(); A.houses.forEach(h => { const l = F.lord(h); if (!lords.has(l)) lords.set(l, []); lords.get(l).push(h); });
  const ylinks = (ch.yogas || []).filter(y => !/Vargottama/.test(y.name)).map(y => {
    const why = []; yPlanets(y).forEach(p => { if (lords.has(p)) why.push(`${PL(p)} rules the ${lords.get(p).map(ORD).join(', ')}`); if ((A.karakas || []).includes(p)) why.push(`${PL(p)} is a karaka`); });
    return why.length ? { y, why } : null; }).filter(Boolean);
  const nextWin = y => { const w = ((y.timing && y.timing.best) || []).filter(x => x.end > ref).sort((p, q) => p.start - q.start)[0]; return w ? `${PL(w.md)} › ${PL(w.ad)} ${fmt(w.start)} – ${fmt(w.end)}` : (y.pattern ? 'acts throughout life (pattern yoga)' : '—'); };
  const yRows = ylinks.map(({ y, why }, i) => `<tr><td>${chip(y)}</td><td>${isBad(y) ? '<span class="pill bad">opposes</span>' : '<span class="pill good">supports</span>'}</td><td class="hint">${esc(why.join('; '))}</td><td class="tabn">${esc(nextWin(y))}</td><td><button type="button" class="btn ghost" style="padding:2px 8px;font-size:12px" data-gdev-act="jy" data-i="${i}">+ journal</button></td></tr>`).join('');
  T._ylinks = ylinks;
  // verses whose explicit placement conditions are met
  const M = matches(ch, A); T._matches = M;
  const groups = { pos: [], neg: [], mixed: [], none: [] };
  M.forEach((m, i) => { m.i = i; groups[toneOf(m.cl)].push(m); });
  Object.values(groups).forEach(g => g.sort((p, q) => p.cl.x - q.cl.x || String(p.r.sourceGrantha).localeCompare(String(q.r.sourceGrantha))));
  const card = m => `<div style="border-left:3px solid var(--surface2);padding:4px 0 4px 10px">
      <div class="hint"><b>${esc(cite(m.r))}</b> · ${esc(m.r.verification || '')} · your chart: ${esc(m.says)}</div>
      <div style="font-size:13px">${sentenceHTML(m.r, m.cl)}</div>
      <div class="hint">${m.cl.tp.length ? `supportive words: ${esc(m.cl.tp.join(', '))}` : ''}${m.cl.tp.length && m.cl.tn.length ? ' · ' : ''}${m.cl.tn.length ? `adverse words: ${esc(m.cl.tn.join(', '))}` : ''}
        ${m.cl.x ? '<br><span style="color:var(--warn)">The sentence also states conditions this tool does not check (aspect, dignity, strength, association…). Read it against the chart before relying on it.</span>' : ''}</div>
      <button type="button" class="btn ghost" style="padding:2px 8px;font-size:12px;margin-top:3px" data-gdev-act="jv" data-i="${m.i}">+ journal</button></div>`;
  const grp = k => groups[k].length ? `<details${k === 'pos' || k === 'neg' ? ' open' : ''}><summary><span class="pill ${TONE[k][1]}">${TONE[k][0]}</span> <b>${groups[k].length}</b> verse${groups[k].length === 1 ? '' : 's'}</summary><div style="display:grid;gap:8px;margin:8px 0">${groups[k].slice(0, 60).map(card).join('')}${groups[k].length > 60 ? `<div class="hint">${groups[k].length - 60} more not shown.</div>` : ''}</div></details>` : '';
  const srcN = new Set(M.map(m => m.r.sourceGrantha)).size;
  return `<div class="row" style="gap:10px;align-items:flex-end;flex-wrap:wrap;margin-bottom:8px">${sel}</div>
    <div class="grid g2" style="gap:12px">
      <div><h4 style="margin:0 0 6px">Chart facts used</h4><div class="tw"><table><thead><tr><th>House</th><th>Sign</th><th>Occupants</th><th>Lord</th></tr></thead><tbody>${factRows}</tbody></table></div>
        ${kar ? `<div class="hint" style="margin-top:4px">Karakas: ${esc(kar)}</div>` : ''}${dash}</div>
      <div><h4 style="margin:0 0 6px">Detected yogas linked to this area</h4>${yRows ? `<div class="tw"><table><thead><tr><th>Yoga</th><th></th><th>Link</th><th>Next window</th><th></th></tr></thead><tbody>${yRows}</tbody></table></div>` : '<p class="hint">No detected yoga involves a lord of these houses or a karaka.</p>'}
        <p class="hint" style="margin-top:4px">“Supports/opposes” is the yoga’s own classification in the app (yoga vs dosha). The link is by lordship or karaka only.</p></div>
    </div>
    <h4 style="margin:12px 0 4px">Verses whose placement conditions are met in this chart</h4>
    <p class="hint" style="margin:0 0 6px">${M.length} statement${M.length === 1 ? '' : 's'} from ${srcN} source${srcN === 1 ? '' : 's'} whose explicitly stated placements (planet in house, house lord in house, planet in sign — counted from the Lagna) are all true for this chart and touch this area’s houses or karakas. Grouped by the result words they contain (a keyword signal, not an interpretation). These are counts of verses, not probabilities. Different books can disagree; both are shown and nothing is merged.</p>
    ${M.length ? ['pos', 'neg', 'mixed', 'none'].map(grp).join('') : '<p class="hint">No verse with a fully matching placement condition was found for this area.</p>'}`;
}

/* ------------------------------------------------- journal ---------------- */
const JKEY = 'gdJournal', JLS = 'myfuture.gdJournal';
const OUT = { pending: 'Pending', 'came-true': 'Came true', partly: 'Partly', 'did-not': 'Did not happen' };
function jLoad() {
  let v = null;
  try { v = root.MyFutureStorage && root.MyFutureStorage.getSync(JKEY); } catch (e) { v = null; }
  if (!v || !Array.isArray(v.entries)) { try { v = JSON.parse(localStorage.getItem(JLS) || 'null'); } catch (e) { v = null; } }
  return v && Array.isArray(v.entries) ? v : { v: 1, entries: [] };
}
function jSave(v) {
  v.updated = new Date().toISOString();
  try { if (root.MyFutureStorage) root.MyFutureStorage.put(JKEY, v); } catch (e) { /* memory/ls legs below */ }
  try { localStorage.setItem(JLS, JSON.stringify(v)); } catch (e) { /* storage may be unavailable */ }
}
function addEntry(ch, e) {
  const J = jLoad();
  J.entries.push(Object.assign({ id: 'j' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), chartKey: chartKey(ch), chartName: chartName(ch),
    created: new Date().toISOString(), outcome: 'pending', outcomeNote: '', outcomeDate: '' }, e));
  jSave(J); T.renderJournal(ch);
}
T.addEntry = addEntry; T.journal = jLoad;
T.renderJournal = function (ch) {
  const el = document.getElementById('gdJournal'); if (!el || !ch) return;
  const AREAS = (root.Jy.ask && root.Jy.ask.AREAS) || {};
  const J = jLoad(), key = chartKey(ch), mine = J.entries.filter(x => x.chartKey === key).sort((p, q) => q.created.localeCompare(p.created));
  const cnt = k => mine.filter(x => x.outcome === k).length;
  const rows = mine.map(x => `<tr data-id="${esc(x.id)}"><td class="tabn">${esc(x.created.slice(0, 10))}<br><span class="hint">${esc((AREAS[x.area] && AREAS[x.area].label && AREAS[x.area].label[0]) || x.area || '')}</span></td>
      <td><textarea data-f="statement" rows="2" style="width:100%;min-width:220px">${esc(x.statement)}</textarea>${(x.basis || []).length ? `<div class="hint">Basis: ${esc(x.basis.map(b => b.label).join(' · '))}</div>` : ''}</td>
      <td class="tabn"><input type="date" data-f="from" value="${esc(x.from || '')}"><br><input type="date" data-f="to" value="${esc(x.to || '')}"></td>
      <td><select data-f="outcome">${Object.keys(OUT).map(k => `<option value="${k}"${x.outcome === k ? ' selected' : ''}>${OUT[k]}</option>`).join('')}</select><br><input data-f="outcomeNote" placeholder="what happened" value="${esc(x.outcomeNote || '')}" style="margin-top:4px;width:140px"></td>
      <td><button type="button" class="btn ghost" style="padding:2px 8px;font-size:12px" data-gdj-act="del">Delete</button></td></tr>`).join('');
  el.innerHTML = `<h4 style="margin:0 0 6px">Prediction journal <span class="hint">(${mine.length} for this chart)</span></h4>
    <p class="hint" style="margin:0 0 6px">${mine.length ? `${cnt('came-true')} came true · ${cnt('partly')} partly · ${cnt('did-not')} did not happen · ${cnt('pending')} pending. ` : ''}A record you keep yourself. It is stored on this device only and is never used to change any rule, score or calculation.</p>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:flex-end;margin-bottom:8px">
      <label style="flex:1;min-width:220px">New entry<textarea id="gdjNew" rows="2" style="width:100%" placeholder="What do you expect, and when?"></textarea></label>
      <label>From<br><input type="date" id="gdjFrom"></label><label>To<br><input type="date" id="gdjTo"></label>
      <button type="button" class="btn" data-gdj-act="add">Add</button>
      <button type="button" class="btn ghost" data-gdj-act="export">Export JSON</button>
      <label class="btn ghost" style="cursor:pointer">Import JSON<input type="file" accept=".json,application/json" data-gdj-act="import" hidden></label>
    </div>
    ${rows ? `<div class="tw"><table><thead><tr><th>Added</th><th>Statement</th><th>Window</th><th>Outcome</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>` : '<p class="hint">No entries yet. Use “+ journal” next to a verse, a yoga or a timeline window, or write one above.</p>'}`;
};
function bindJournal(host) {
  if (host.dataset.gdjBound) return; host.dataset.gdjBound = '1';
  const upd = (id, f, v) => { const J = jLoad(), x = J.entries.find(e => e.id === id); if (!x) return; x[f] = v; if (f === 'outcome') x.outcomeDate = new Date().toISOString().slice(0, 10); jSave(J); };
  host.addEventListener('change', e => {
    const t = e.target, f = t.dataset && t.dataset.f, tr = t.closest && t.closest('tr[data-id]');
    if (f && tr) { upd(tr.dataset.id, f, t.value); if (f === 'outcome') T.renderJournal(T._evCh); return; }
    if (t.dataset && t.dataset.gdjAct === 'import' && t.files && t.files[0]) {
      const rd = new FileReader();
      rd.onload = () => { try { const inc = JSON.parse(rd.result), J = jLoad(), have = new Set(J.entries.map(x => x.id)); let n = 0;
        (inc.entries || []).forEach(x => { if (x && x.id && !have.has(x.id) && typeof x.statement === 'string') { J.entries.push(x); n++; } });
        jSave(J); T.renderJournal(T._evCh); const s = document.getElementById('gdevNote'); if (s) s.textContent = `Imported ${n} new journal entr${n === 1 ? 'y' : 'ies'} (existing entries were kept).`; } catch (x) { alert('Not a journal file.'); } };
      rd.readAsText(t.files[0]);
    }
  });
  host.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-gdj-act],[data-gdev-act]'); if (!b) return;
    const ch = T._evCh, act = b.dataset.gdjAct || b.dataset.gdevAct, area = (document.getElementById('gdevArea') || {}).value || '';
    if (act === 'add') { const v = (document.getElementById('gdjNew') || {}).value || ''; if (!v.trim()) return; addEntry(ch, { area, statement: v.trim(), from: document.getElementById('gdjFrom').value, to: document.getElementById('gdjTo').value, basis: [] }); }
    else if (act === 'del') { const tr = b.closest('tr[data-id]'); if (!tr || !confirm('Delete this journal entry?')) return; const J = jLoad(); J.entries = J.entries.filter(x => x.id !== tr.dataset.id); jSave(J); T.renderJournal(ch); }
    else if (act === 'export') {
      const txt = JSON.stringify(Object.assign({ app: 'MyFuture', kind: 'myfuture.predictionJournal' }, jLoad()), null, 1);
      if (root.GD && root.GD.saveFile) root.GD.saveFile('myfuture-prediction-journal.json', txt, 'application/json');
      else { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], { type: 'application/json' })); a.download = 'myfuture-prediction-journal.json'; a.click(); }
    }
    else if (act === 'jv') { const m = T._matches && T._matches[+b.dataset.i]; if (!m) return;
      const t = m.r.translation.slice(m.cl.o[0], m.cl.o[1]).trim();
      addEntry(ch, { area, statement: `${cite(m.r)}: “${t.length > 300 ? t.slice(0, 300) + '…' : t}”`, from: '', to: '', basis: [{ type: 'verse', ref: m.r.ruleId, label: cite(m.r) + ' (your chart: ' + m.says + ')' }] }); }
    else if (act === 'jy') { const L = T._ylinks && T._ylinks[+b.dataset.i]; if (!L) return; const y = L.y;
      const w = ((y.timing && y.timing.best) || []).filter(x => x.end > T._evRef).sort((p, q) => p.start - q.start)[0];
      addEntry(ch, { area, statement: `${y.name}: ${y.effect || ''}${w ? ` Expected in ${PL(w.md)} › ${PL(w.ad)} (${fmt(w.start)} – ${fmt(w.end)}).` : ''}`, from: w ? ymd(w.start) : '', to: w ? ymd(w.end) : '',
        basis: [{ type: 'yoga', ref: y.name, label: `${y.name} — ${y.src || ''}; ${L.why.join('; ')}` }] }); }
    if (act === 'jv' || act === 'jy') { const s = document.getElementById('gdevNote'); if (s) s.textContent = 'Added to the journal below.'; }
  });
}

T.setArea = function (k) { T._area = k; };
T.renderEvidence = function (ch, ref) {
  try {
    const el = document.getElementById('gdEvidence'); if (!el || !ch || !root.Jy) return;
    T._evCh = ch; T._evRef = ref;
    const key = chartKey(ch) + '|' + (T._area || '') + '|' + (root.GDKBX && root.GDKBX.ready ? 'x' : '') + '|' + Math.floor(ref / DAY);
    if (el.dataset.key === key) { T.renderJournal(ch); return; }
    el.dataset.key = key;
    el.innerHTML = `<div id="gdevBody">${evidenceHTML(ch, ref, T._area)}</div><div class="hint" id="gdevNote" aria-live="polite" style="margin:6px 0"></div><div class="card" id="gdJournal" style="margin-top:12px"></div>`;
    const sel = document.getElementById('gdevArea');
    if (sel) sel.addEventListener('change', () => { T._area = sel.value; el.dataset.key = ''; T.renderEvidence(T._evCh, T._evRef); });
    bindJournal(el); T.renderJournal(ch);
  } catch (e) { if (root.GDDiag) root.GDDiag.note('gdyt.evidence', e); }
};
// the journal lives in IndexedDB; repaint once the storage layer has hydrated
if (root.MyFutureStorage && root.MyFutureStorage.ready) root.MyFutureStorage.ready.then(() => { if (T._evCh) T.renderJournal(T._evCh); });

/* test hooks (used by knowledge-base/tests) */
T._analyse = analyse; T._matches_for = (ch, areaKey) => matches(ch, areaKey ? root.Jy.ask.AREAS[areaKey] : null);
})(window);
