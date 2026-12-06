/* ============================================================================
   MYFUTURE · PLANET DELIVERY (GDPD) — what each graha gives, when and how
   ----------------------------------------------------------------------------
   One card per graha (Sun … Ketu) answering, from cited rules only:
     * WHICH STATE the planet is in — every avastha scheme of BPHS ch. 45:
         Baladi (5), Jagradadi (3), Deeptadi (9), Lajjitadi (6)  -> read from
           the app's own calculations (Jy.roles, Jy.deeptadi, planet.lajjitadi)
         Shayanadi (12) + Cheshta sub-state (3)                  -> computed
           here with the formula of BPHS 45.30-37 (the app had no Shayanadi)
     * WHAT IT GIVES — the BPHS ch. 45 sentence(s) for that state and planet,
       quoted exactly (payload: knowledge-base/pipeline/planet_delivery.py),
       marked "applies" / "does not apply" / "check" from the placement words
       printed in the sentence (house, sign, exaltation, paksha, conjunction,
       aspect). Life areas (money, status, health …) and good/bad are keyword
       signals and are labelled as such.
     * HOW MUCH — the result grades BPHS prints: Baladi 45.4 (¼, ½, full,
       negligible, nil), Jagradadi 45.6 (full, medium, nil), Cheshta 45.38-39
       (medium, full, negligible).
     * PROTECTION / RESCUE / DELAY / DENIAL — a tag is shown only when a cited
       rule's condition is true in this chart (rule table PROT/RESCUE/DENY
       below; delays from verses in the knowledge base that say "later on",
       "after marriage", "old age", "delay" … and whose placements hold).
     * WHEN — the planet's Vimshottari mahadasha and antardashas from the
       app's own dasha tree (ch.vim, Jy.subPeriods).
   No probabilities, no invented weights. Calculation stays in the app; this
   file only reads the computed chart.
   ========================================================================== */
(function (root) {
'use strict';
const G = root.GDPD = { version: 1 };
const DAY = 86400000, YMS = 365.2425 * DAY;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const PLF = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu'];
const SGF = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = ms => { const d = new Date(ms); return `${d.getDate()} ${MON[d.getMonth()]} ${d.getFullYear()}`; };
const ORD = n => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
const PL = i => PLF[i] || '?';
const pill = (t, c, title) => `<span class="pill ${c}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
// Same convention as the app's own engines (NATURAL_BENEFIC = Moon, Mercury, Jupiter, Venus).
const BEN = new Set([1, 3, 4, 5]);
const isBen = i => BEN.has(i), isMal = i => !BEN.has(i);
const KENDRA = [1, 4, 7, 10];
const BPHS = 'BPHS (1.HTM ed.)';

/* ----------------------------------------------------------- payload ---- */
let DATA = null;
G.data = function () {
  if (DATA) return DATA;
  try { const el = document.getElementById('gd-planet-delivery-data'); DATA = el ? (root.GDZ ? root.GDZ.json('gd-planet-delivery-data') : JSON.parse(el.textContent)) : null; }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdpd.data', e); DATA = null; }
  return DATA;
};
const J = () => root.Jy || {};
const rule = id => { try { return (J().kb && J().kb.byId && J().kb.byId(id)) || null; } catch (e) { return null; } };
const ruleText = id => { const r = rule(id); return r ? (r.translation || '') : ''; };
function cite(id) {
  const r = rule(id);
  if (r && root.GDKBX && root.GDKBX.cite) { try { return root.GDKBX.cite(r); } catch (e) { /* fall through */ } }
  return r ? `${r.sourceGrantha || id} ${r.chapter || ''}.${r.verse || ''}` : id;
}

/* ------------------------------------------------------------ chart ----- */
function facts(ch) {
  const Jy = J(), P = ch.planets, ls = ch.asc.sign;
  const lord = h => Jy.houseLord(ls, h);
  const asp = (a, b) => a !== b && (Jy.ASPECTS[a] || []).includes(((P[b].sign - P[a].sign + 12) % 12) + 1);
  const conj = (a, b) => a !== b && P[a].sign === P[b].sign;
  const tithi = ch.panchang && ch.panchang.tithiNo;
  const waxing = tithi ? tithi <= 15 : null;
  const strength = i => { const s = (ch.strength || [])[i]; return s && typeof s.ratio === 'number' ? s : null; };
  const owns = i => { const o = []; for (let h = 1; h <= 12; h++) if (lord(h) === i) o.push(h); return o; };
  return { P, ls, lord, asp, conj, tithi, waxing, strength, owns, Jy };
}
const dkey = p => (p.dignity && p.dignity.key) || '';
const debil = p => dkey(p) === 'debilitated';
const strongDig = p => ['exalted', 'moola', 'own'].includes(dkey(p));

/* --------------------------------------------- Shayanadi (BPHS 45.30-37) --- */
/* (star no. × planet no. × navamsa no.) + Moon's star no. + birth ghati + Lagna sign no., remainder by 12
   star no.: Ashvini = 1 … Revati = 27 (Abhijit is not counted). planet no.: Sun 1 … Saturn 7 (BPHS);
   Rahu 8, Ketu 9 (Encyclopedia of Vedic Astrology – Dasha, ch. 4 p. 351). navamsa no.: 1–9 inside the sign.
   ghati: Santhanam's note (BPHS vol. 1 p. 454): "20 gh 2 vigh is 21 gh" = the running ghati; the completed
   ghati is shown as a variant when it changes the state. Remainder 0 = 12th state (Nidra). */
const PADD = [5, 2, 2, 3, 5, 3, 3, 4, 4];        // Cheshta additives, BPHS 45.30-37 (Rahu (Ketu) 4)
function birthGhati(ch) {
  const pg = ch.panchang || {}, ms = ch.input && ch.input.ms;
  if (ms == null || pg.sunrise == null) return null;
  let g = (ms - pg.sunrise) / DAY * 60;           // same expression the app uses in specialPoints()
  if (g < 0) g += 60;
  return g;
}
function shayanadiOf(ch, pid, ghatiInt) {
  const p = ch.planets[pid], moon = ch.planets[1];
  const s = p.nak.idx + 1, n = Math.floor((p.lon % 30) / (30 / 9)) + 1, a = moon.nak.idx + 1, r = ch.asc.sign + 1;
  const total = s * (pid + 1) * n + a + ghatiInt + r;
  const rem = total % 12;
  return { state: rem === 0 ? 11 : rem - 1, s, p: pid + 1, n, a, g: ghatiInt, r, total };
}
G._shayanadi = shayanadiOf;        // exposed for the test (Santhanam's worked example)

/* Anka value of the first syllable, BPHS 45.30-37 notes (1.HTM ed.):
   1: a ka cha ḍa dha bha va · 2: i kha ja ḍha na ma sha · 3: u ga jha ta pa ya śa · 4: e gha ṭa tha pha ra sa · 5: o ca ṭha da ba la ha
   Devanagari is read in IAST (ca = च, cha = छ, ṭa = ट, ta = त, śa = श, sha = ष). Latin spellings that cannot
   tell dental from retroflex (t, th, d, dh), च from छ (ch) or श from ष (sh) give every candidate. */
const ANKA_DEV = { 'अ': 1, 'क': 1, 'छ': 1, 'ड': 1, 'ध': 1, 'भ': 1, 'व': 1, 'इ': 2, 'ख': 2, 'ज': 2, 'ढ': 2, 'न': 2, 'म': 2, 'ष': 2,
  'उ': 3, 'ग': 3, 'झ': 3, 'त': 3, 'प': 3, 'य': 3, 'श': 3, 'ए': 4, 'घ': 4, 'ट': 4, 'थ': 4, 'फ': 4, 'र': 4, 'स': 4,
  'ओ': 5, 'च': 5, 'ठ': 5, 'द': 5, 'ब': 5, 'ल': 5, 'ह': 5 };
const ANKA_LAT = [['chh', [1]], ['ch', [5, 1]], ['kh', [2]], ['gh', [4]], ['jh', [3]], ['th', [5, 4]], ['dh', [2, 1]], ['ph', [4]], ['bh', [1]],
  ['sh', [3, 2]], ['k', [1]], ['g', [3]], ['j', [2]], ['t', [4, 3]], ['d', [1, 5]], ['n', [2]], ['p', [3]], ['f', [4]], ['b', [5]], ['m', [2]],
  ['y', [3]], ['r', [4]], ['l', [5]], ['v', [1]], ['w', [1]], ['s', [4]], ['h', [5]], ['c', [5, 1]], ['q', [1]], ['z', [2]], ['x', [1]],
  ['a', [1]], ['i', [2]], ['u', [3]], ['e', [4]], ['o', [5]]];
function ankaOf(name) {
  const t = String(name || '').trim();
  if (!t) return null;
  const ch0 = t[0];
  if (ANKA_DEV[ch0]) return { values: [ANKA_DEV[ch0]], from: ch0, how: 'Devanagari letter' };
  if (/[\u0900-\u097F]/.test(ch0)) return { values: [1, 2, 3, 4, 5], from: ch0, how: 'Devanagari letter not in the printed table' };
  const low = t.toLowerCase().replace(/[^a-z]/g, '');
  if (/^(ai|au)/.test(low)) return { values: [1, 2, 3, 4, 5], from: low.slice(0, 2), how: 'vowel not in the printed table' };
  for (const [k, v] of ANKA_LAT) if (low.startsWith(k)) return { values: v, from: k, how: v.length > 1 ? 'Latin spelling — ambiguous' : 'Latin spelling' };
  return null;
}
const CHESHTA = ['Vicheshta', 'Drishti', 'Cheshta'];     // remainder 0, 1, 2
function cheshtaOf(state, pid, anka) {
  const A = state + 1;
  return CHESHTA[(((A * A + anka) % 12) + PADD[pid]) % 3];
}

/* ---------------------------------------------- applicability of a clause --- */
function clauseStatus(c, pid, F, extra) {
  const p = F.P[pid], why = [];
  let ok = true, check = false;
  if (c.h && c.h.length) { const hit = c.h.includes(p.house); why.push(`${PL(pid)} in the ${ORD(p.house)} — sentence names house ${c.h.join('/')}`); ok = ok && hit; }
  if (c.oh) { const hit = !c.oh.includes(p.house); why.push(`"other houses" = not ${c.oh.join('/')}; ${PL(pid)} is in the ${ORD(p.house)}`); ok = ok && hit; }
  if (c.s && c.s.length) { const hit = c.s.includes(p.sign); why.push(`${PL(pid)} in ${SGF[p.sign]} — sentence names ${c.s.map(x => SGF[x]).join('/')}`); ok = ok && hit; }
  if (c.os) { const hit = !c.os.includes(p.sign); why.push(`"other signs" = not ${c.os.map(x => SGF[x]).join('/')}`); ok = ok && hit; }
  (c.c || []).forEach(k => {
    if (k === 'exalted') { ok = ok && dkey(p) === 'exalted'; why.push(`exaltation: ${dkey(p) === 'exalted' ? 'yes' : 'no'}`); }
    else if (k === 'friendlySign') { const v = strongDig(p) || /^rel[12]$/.test(dkey(p)) || (extra.deep && extra.deep.rel > 0); ok = ok && v; why.push(`own / exaltation / friendly sign: ${v ? 'yes' : 'no'}`); }
    else if (k === 'waxing' || k === 'waning') { if (F.waxing == null) { check = true; why.push('paksha unknown'); } else { const v = k === 'waxing' ? F.waxing : !F.waxing; ok = ok && v; why.push(`Moon ${F.waxing ? 'waxing (Shukla)' : 'waning (Krishna)'}`); } }
    else if (k === 'full') { if (F.tithi === 15) why.push('Purnima tithi'); else if (F.waxing) { check = true; why.push(`bright half, tithi ${F.tithi} — the verse says "Full (Purna)"`); } else { ok = false; why.push('dark half'); } }
    else if (k === 'conjRahu') { const v = F.conj(pid, 7); ok = ok && v; why.push(`with Rahu: ${v ? 'yes' : 'no'}`); }
    else if (k === 'conjSaturn') { const v = F.conj(pid, 6); ok = ok && v; why.push(`with Saturn: ${v ? 'yes' : 'no'}`); }
    else if (k === 'conjJupiter' || k === 'noConjJupiter') { const v = F.conj(pid, 4); ok = ok && (k === 'conjJupiter' ? v : !v); why.push(`with Jupiter: ${v ? 'yes' : 'no'}`); }
    else if (k === 'aspMal' || k === 'aspBen') { const set = k === 'aspMal' ? isMal : isBen; const who = F.P.filter(o => o.id !== pid && set(o.id) && (F.asp(o.id, pid) || F.conj(o.id, pid))).map(o => PL(o.id)); ok = ok && who.length > 0; why.push(`${k === 'aspMal' ? 'malefic' : 'benefic'} aspect/conjunction: ${who.join(', ') || 'none'}`); }
    else if (k === 'malSign') { const l = J().SIGNLORD ? J().SIGNLORD[p.sign] : null; if (l == null) check = true; else { ok = ok && isMal(l); why.push(`sign lord ${PL(l)} (${isMal(l) ? 'malefic' : 'benefic'})`); } }
    else if (k === 'strong' || k === 'weak') { const s = F.strength(pid); if (!s) { check = true; why.push('shadbala not available'); } else { const v = s.ratio >= 1; ok = ok && (k === 'strong' ? v : !v); why.push(`shadbala ${s.ratio.toFixed(2)} × required (${v ? 'meets' : 'below'})`); } }
  });
  return { st: !ok ? 'no' : check ? 'check' : 'yes', why };
}

/* ------------------------------------------------- rule tables (cited) ---- */
/* Each entry: id (kb rule), kind, test(pid, F, X) -> true / false. Readings of vague words are stated in `read`. */
const PROT = [
  { id: 'BPHS-ALT-10-2', kind: 'protect', test: (i, F) => [3, 4, 5].includes(i) && KENDRA.includes(F.P[i].house), label: 'Mercury, Jupiter or Venus in a kendra from the Lagna: "all evils are destroyed"' },
  { id: 'BPHS-ALT-10-3', also: ['PHALADEEPIKA-13-22', 'SARAVALI-12-1'], kind: 'protect', test: (i, F) => i === 4 && F.P[i].house === 1 && !F.P[i].combust && !debil(F.P[i]),
    label: 'a strong Jupiter in the Lagna wards off evils', read: '"strong / brilliant" read as: not combust and not debilitated' },
  { id: 'BPHS-ALT-10-4', kind: 'protect', test: (i, F) => i === F.lord(1) && KENDRA.includes(F.P[i].house) && strongDig(F.P[i]),
    label: 'Lagna lord strongly placed in a kendra counteracts all evils', read: '"strongly placed" read as: exalted, moolatrikona or own sign' },
  { id: 'SARAVALI-12-13', kind: 'protect', test: (i, F) => (i === 4 || i === 5) && KENDRA.includes(F.P[4].house) && KENDRA.includes(F.P[5].house), label: 'Jupiter and Venus both in kendras: evils of the bhavas and of the Moon are countered' },
  { id: 'SARAVALI-12-3-5', kind: 'protect', test: (i, F) => i === 7 && [3, 6, 11].includes(F.P[7].house) && F.P.some(o => isBen(o.id) && F.asp(o.id, 7)), label: 'Rahu in the 3rd, 6th or 11th aspected by a benefic: all evils destroyed' },
  { id: 'SARAVALI-12-3-5', kind: 'protect', key: 'malben', test: (i, F) => { const p = F.P[i], SL = J().SIGNLORD; return isMal(i) && SL && isBen(SL[p.sign]) && p.varga9 != null && isBen(SL[p.varga9]) && F.P.some(o => isBen(o.id) && F.asp(o.id, i)); },
    label: 'malefic in a benefic\u2019s sign and navamsa, aspected by a benefic: its evil is removed' },
  { id: 'SARAVALI-12-10-11', kind: 'protect', test: (i, F) => i === 7 && F.P[7].house === 1 && [0, 1, 3].includes(F.P[7].sign), label: 'Rahu in the Lagna in Aries, Taurus or Cancer protects from all evils' },
  { id: 'SARAVALI-12-6-7', kind: 'protect', test: (i, F, X) => isBen(i) && (X.roles.yuddha || []).some(y => y.winner === i) && F.P.some(o => o.id !== i && isBen(o.id) && F.asp(o.id, i)), label: 'benefic that wins a planetary war and is aspected by another benefic destroys all evils' },
  { id: 'SARAVALI-11-13-14', kind: 'protect', test: (i, F, X) => i === 1 && (strongDig(F.P[1]) || /^rel[12]$/.test(dkey(F.P[1])) || ((X.deep[1] || {}).rel > 0)) && F.P.some(o => isBen(o.id) && F.asp(o.id, 1)) && !F.P.some(o => isMal(o.id) && F.asp(o.id, 1)),
    label: 'Moon in exaltation, own or friendly sign, aspected by benefics and not by malefics, counteracts all evils' },
  { id: 'SARAVALI-11-11-12', kind: 'protect', test: (i, F) => { if (i !== 1) return false; const SL = J().SIGNLORD; const d = SL && SL[F.P[1].sign]; return d != null && d !== 1 && isMal(d) && (F.asp(d, 1) || F.conj(d, 1)); }, label: 'Moon in a malefic\u2019s sign but aspected by her dispositor does not prove evil' },
  { v: 147, kind: 'protect', test: (i, F, X) => isBen(i) && X.shay[i] === 0, label: 'benefic in Shayana: benefic effects at all times' },
  { v: 149, kind: 'protect', test: (i, F, X) => isMal(i) && F.P[i].house === 7 && X.shay[i] === 11 && !F.P.some(o => o.id !== i && isMal(o.id) && F.asp(o.id, i)), label: 'malefic in the 7th in Nidra with no other malefic aspect: auspicious effects' },
  { v: 150, kind: 'protect', test: (i, F, X) => isMal(i) && F.P[i].house === 5 && (X.shay[i] === 11 || X.shay[i] === 0), label: 'malefic in the 5th in Nidra or Shayana: auspicious effects' },
  { v: 154, kind: 'support', test: (i, F, X) => i === 1 && F.P[1].house === 10 && (X.shay[1] === 10 || X.shay[1] === 3), label: 'Moon in the 10th in Kautuka or Prakasha: Raja yoga' },
];
const DENY = [
  { v: 148, kind: 'denial', test: (i, F, X) => isMal(i) && X.shay[i] === 8, label: 'malefic in Bhojana: "everything will be destroyed"' },
  { v: 153, kind: 'denial', test: (i, F, X) => isMal(i) && F.P[i].house === 10 && (X.shay[i] === 0 || X.shay[i] === 8), label: 'malefic in the 10th in Shayana or Bhojana: miseries through one\u2019s own deeds' },
  { v: 151, kind: 'danger', test: (i, F, X) => isMal(i) && F.P[i].house === 8 && (X.shay[i] === 11 || X.shay[i] === 0) && !F.P.some(o => isBen(o.id) && (F.asp(o.id, i) || F.conj(o.id, i))), label: 'malefic in the 8th in Nidra or Shayana (no benefic aspect): the verse speaks of danger from authority' },
  { v: 152, kind: 'danger', test: (i, F, X) => isMal(i) && F.P[i].house === 8 && (X.shay[i] === 11 || X.shay[i] === 0) && F.P.some(o => isBen(o.id) && (F.asp(o.id, i) || F.conj(o.id, i))), label: 'malefic in the 8th in Nidra or Shayana with a benefic aspect / conjunction: the verse modifies 45.151' },
];
const LATER = /\b(later on|later in life|in later life|happy later|latter part of (?:his |the )?life|in the end|eventually|late in life|in (?:his )?old age|after (?:his |the )?(?:marriage|middle age|\d+\w* year)|delay\w*)\b/i;

/* Neecha bhanga: the same four checks as the app's prediction engine (NB1-NB4), mirrored here because the
   engine does not export them. NB1 dispositor in a kendra from Lagna or Moon, NB2 planet exalted in that
   sign in a kendra from Lagna or Moon, NB3 the planet itself in a kendra from Lagna or Moon, NB4 dispositor
   joins or aspects it. Two or more = cancelled, one = partial (as in the engine). */
const EXALT_SIGN = { 0: 0, 1: 1, 2: 9, 3: 5, 4: 3, 5: 11, 6: 6 }, DEBIL_OF = { 0: 5, 1: 2, 2: 4, 3: 3, 4: 3, 5: 2, 6: 0 };
function neechaBhanga(ch, pid, F) {
  const p = ch.planets[pid];
  if (pid > 6 || !debil(p)) return null;
  const SL = J().SIGNLORD, ls = ch.asc.sign, mS = ch.planets[1].sign;
  const k = (sign, base) => KENDRA.includes(((sign - base + 12) % 12) + 1);
  const debSign = (EXALT_SIGN[pid] + 6) % 12, disp = SL[debSign], r = [];
  if (disp !== pid) { const dp = ch.planets[disp]; if (k(dp.sign, ls) || k(dp.sign, mS)) r.push(`NB1: the lord of ${SGF[debSign]}, ${PL(disp)}, is in a kendra from the Lagna or Moon`); }
  const eo = DEBIL_OF[pid];
  if (eo !== undefined && eo !== pid) { const ep = ch.planets[eo]; if (k(ep.sign, ls) || k(ep.sign, mS)) r.push(`NB2: ${PL(eo)}, exalted in ${SGF[debSign]}, is in a kendra from the Lagna or Moon`); }
  if (k(p.sign, ls) || k(p.sign, mS)) r.push(`NB3: ${PL(pid)} itself is in a kendra from the Lagna or Moon`);
  if (disp !== pid && (F.conj(disp, pid) || F.asp(disp, pid))) r.push(`NB4: its dispositor ${PL(disp)} joins or aspects it`);
  return { reasons: r, applies: r.length >= 2, partial: r.length === 1 };
}

/* --------------------------------------------------- KB verses: delays ---- */
let baseClauses = null;
function clausesOf(r) {
  if (r.chartClauses) return r.chartClauses;
  if (!baseClauses) { baseClauses = new Map(); const bc = root.GDKBX && root.GDKBX.baseClauses; if (bc) Object.keys(bc).forEach(id => baseClauses.set(id, bc[id].c)); }
  return baseClauses.get(r.ruleId) || null;
}
function laterVerses(ch, F) {
  const out = {}; for (let i = 0; i < 9; i++) out[i] = [];
  ((root.GD_KB && root.GD_KB.rules) || []).forEach(r => {
    const cls = clausesOf(r); if (!cls || !r.translation) return;
    cls.forEach(cl => {
      if (!cl.c || cl.o[1] > r.translation.length) return;
      const sent = r.translation.slice(cl.o[0], cl.o[1]);
      if (!LATER.test(sent)) return;
      const ok = cl.c.every(c => c.k === 'ph' ? c.p.every(p => c.h.includes(F.P[p].house)) : c.k === 'lh' ? c.h.includes(F.P[F.lord(c.l)].house) : c.k === 'ps' ? c.p.every(p => c.s.includes(F.P[p].sign)) : false);
      if (!ok) return;
      const who = new Set();
      cl.c.forEach(c => { if (c.k === 'lh') who.add(F.lord(c.l)); else (c.p || []).forEach(p => who.add(p)); });
      const word = (sent.match(LATER) || [''])[0];
      who.forEach(p => out[p].push({ r, sent, word, x: cl.x, delay: /^delay/i.test(word) }));
    });
  });
  return out;
}

/* ------------------------------------------------------- dasha timing ---- */
function timing(ch, pid, ref) {
  const Jy = J();
  if (!ch.vim || !ch.vim.mds) return null;
  const t0 = ch.input && ch.input.ms != null ? ch.input.ms : ch.vim.mds[0].start, t1 = t0 + 100 * YMS;
  const mds = [], ads = []; let now = null;
  ch.vim.mds.filter(m => m.end > t0 && m.start < t1).forEach(m => {
    if (m.lord === pid) mds.push({ start: Math.max(m.start, t0), end: m.end });
    let sub = [];
    try { sub = Jy.subPeriods ? (Jy.subPeriods(ch.vim.seq, m.lord, m.start, m.end - m.start) || []) : []; } catch (e) { sub = []; }
    sub.forEach(a => {
      if (a.lord === pid && a.end > ref) ads.push({ md: m.lord, start: Math.max(a.start, t0), end: a.end });
      if (ref >= a.start && ref < a.end) now = { md: m.lord, ad: a.lord };
    });
  });
  return { mds, ads: ads.slice(0, 4), now, t0 };
}

/* ----------------------------------------------------------- analysis ---- */
const BALADI = { Bala: ['¼ of the results', 'warn'], Baala: ['¼ of the results', 'warn'], Kumara: ['½ of the results', 'warn'], Yuva: ['full results', 'good'], Vriddha: ['negligible results', 'bad'], Mrita: ['nil results', 'bad'] };
const JAGRAT = { Jagrat: ['full results', 'good'], Swapna: ['medium results', 'warn'], Sushupti: ['nil results', 'bad'] };
const CHGRADE = { Drishti: ['medium', 'warn'], Cheshta: ['full', 'good'], Vicheshta: ['negligible', 'bad'] };
const LAJ = { Garvita: 'Garvit', Mudita: 'Mudit', Lajjita: 'Lajjit', Kshobhita: 'Kshobhit', Kshudhita: 'Kshudhit', Trushita: 'Trushit' };
const LAJ_GOOD = { Garvita: 1, Mudita: 1 };
const AREA_LABEL = { money: 'Money', status: 'Status & fame', health: 'Health', family: 'Family & spouse', learning: 'Learning', conflict: 'Enemies & disputes', travel: 'Travel & foreign' };

function baladiName(p, roleRow) {
  if (roleRow) return roleRow.baladi || null;
  return p.id <= 6 && p.avastha ? String(p.avastha).split(' ')[0] : null;   // nodes: not used (see note in the card)
}

G.analyse = function (ch, ref, syllableOverride) {
  const D = G.data(); if (!D || !ch || !ch.planets) return null;
  const F = facts(ch), Jy = F.Jy;
  let roles = {}, deep = [];
  try { roles = Jy.roles ? Jy.roles(ch) : {}; } catch (e) { roles = {}; }
  try { deep = Jy.deeptadi ? Jy.deeptadi(ch) : []; } catch (e) { deep = []; }
  const deepBy = {}; (deep || []).forEach(d => { deepBy[d.id] = d; });
  const g = birthGhati(ch);
  const gRun = g == null ? null : Math.floor(g) + 1, gDone = g == null ? null : Math.floor(g);
  const name = syllableOverride != null && syllableOverride !== '' ? syllableOverride : ((ch.meta && ch.meta.name) || '');
  const anka = /^sample chart$/i.test(name.trim()) && syllableOverride == null ? null : ankaOf(name);
  const shay = {}, shayAlt = {};
  for (let i = 0; i < 9; i++) {
    shay[i] = gRun == null ? null : shayanadiOf(ch, i, gRun).state;
    shayAlt[i] = gDone == null ? null : shayanadiOf(ch, i, gDone).state;
  }
  const X = { roles, deep: deepBy, shay };
  const later = laterVerses(ch, F);
  const planets = [];
  for (let i = 0; i < 9; i++) {
    const p = ch.planets[i], row = (roles.avastha || []).find(a => a.id === i) || null;
    const sh = gRun == null ? null : shayanadiOf(ch, i, gRun);
    const alt = shayAlt[i] != null && shayAlt[i] !== shay[i] ? shayAlt[i] : null;
    const chesh = sh && anka ? [...new Set(anka.values.map(v => cheshtaOf(sh.state, i, v)))] : null;
    // BPHS 45 sentences for this planet in this state
    const blk = D.shayanadi[String(i)], text = D.texts[blk.rule];
    const mk = (c, via) => Object.assign({ t: text.slice(c.o[0], c.o[1]) }, c, clauseStatus(c, i, F, { deep: deepBy[i] }), via != null ? { via } : {});
    const clauses = [];
    if (sh) (blk.states[String(sh.state)] || []).forEach(c => {
      clauses.push(mk(c));
      // a sentence that says "the same effects as in <state>" pulls in that state's sentences
      (c.ref || []).forEach(j => (blk.states[String(j)] || []).filter(o => !(o.ref || []).length).forEach(o => clauses.push(mk(o, j))));
    });
    const altClauses = alt != null ? (blk.states[String(alt)] || []).map(c => Object.assign({ t: text.slice(c.o[0], c.o[1]) }, c, clauseStatus(c, i, F, { deep: deepBy[i] }))) : [];
    const laj = (p.lajjitadi || []).map(n => { const k = LAJ[n]; const L = k && D.lajjitadi[k]; return { name: n, good: !!LAJ_GOOD[n], t: L ? D.texts[L.rule].slice(L.o[0], L.o[1]) : '' }; });
    const tags = [];
    const add = (kind, label, src, extra) => tags.push(Object.assign({ kind, label, src }, extra || {}));
    PROT.forEach(R => { let ok = false; try { ok = R.test(i, F, X); } catch (e) { ok = false; } if (ok) add(R.kind, R.label, R.id ? [R.id].concat(R.also || []) : [`BPHS 45.${R.v}`], { read: R.read, v: R.v }); });
    DENY.forEach(R => { let ok = false; try { ok = R.test(i, F, X); } catch (e) { ok = false; } if (ok) add(R.kind, R.label, [`BPHS 45.${R.v}`], { v: R.v }); });
    const bal = baladiName(p, row), jag = row ? row.jagradadi : null;
    if (bal && /^Mrita/.test(bal)) add('denial', 'Baladi: Mrita — BPHS 45.4 grades its results as nil', ['BPHS-ALT-45-4']);
    if (bal && /^Vriddha/.test(bal)) add('weak', 'Baladi: Vriddha — BPHS 45.4 grades its results as negligible', ['BPHS-ALT-45-4']);
    if (jag === 'Sushupti') add('denial', 'Jagradadi: Sushupti (enemy sign or debilitation) — BPHS 45.6 grades its results as nil', ['BPHS-ALT-45-6']);
    (p.lajjitadi || []).forEach(n => {
      if (n === 'Kshudhita' || n === 'Kshobhita') add('denial', `${n}: "the Bhavas occupied by a Grah in Kshudhit or Kshobhit are destroyed" — here the ${ORD(p.house)} house`, ['BPHS-ALT-45-11-18']);
      if (p.house === 10 && (n === 'Lajjita' || n === 'Kshudhita' || n === 'Kshobhita')) add('denial', `${n} in the 10th: "the person will always be subjected to miseries"`, ['BPHS-ALT-45-19-23']);
      if (p.house === 5 && n === 'Lajjita') add('denial', 'Lajjita in the 5th: the verse speaks of loss of progeny or a single surviving child', ['BPHS-ALT-45-19-23']);
      if (p.house === 7 && (n === 'Kshobhita' || n === 'Trushita')) add('danger', `${n} in the 7th: the verse speaks of danger to the spouse`, ['BPHS-ALT-45-19-23']);
    });
    const nb = neechaBhanga(ch, i, F);
    if (nb && nb.applies) add('rescue', `Debilitated, but the debilitation is cancelled (neecha bhanga): ${nb.reasons.join('; ')}`, ['PHALADEEPIKA-7-26'], { quote: { t: 'The neecha will be there, but in the end one triumphs.', src: 'Article "Debilitated planets" (a4-debilitated-planets…, p. 6), quoting the author\u2019s teacher' } });
    else if (nb && nb.partial) add('rescue-partial', `Debilitated; only one cancellation condition holds (${nb.reasons[0]}) — weakened, not removed`, ['PHALADEEPIKA-7-26']);
    else if (nb) add('weak', 'Debilitated and no neecha bhanga condition holds (checked NB1–NB4)', ['PHALADEEPIKA-7-26']);
    if (i <= 6 && debil(p) && p.retro && ![6, 8, 12].includes(p.house) && !p.combust) add('rescue', 'Debilitated but retrograde, not combust and not in the 6th/8th/12th: "even if he be in debilitation, is capable of making a person equal to a king"', ['PHALADEEPIKA-7-3']);
    clauses.filter(c => c.st === 'yes' && LATER.test(c.t)).forEach(c => add('later', `Its BPHS 45 state sentence says: \u201c${c.t.trim()}\u201d`, [blk.rule]));
    later[i].forEach(L => add(L.delay ? 'delay' : 'later', `\u201c${L.sent.trim()}\u201d${L.x ? ' (the verse adds conditions not checked here)' : ''}`, [L.r.ruleId]));
    if (sh && chesh && chesh.length === 1 && chesh[0] === 'Vicheshta') add('weak', 'Cheshta sub-state Vicheshta — BPHS 45.38-39: the state\u2019s results are negligible', ['BPHS-ALT-45-38-39']);
    // areas: natural significations (app life-area table) + houses ruled / occupied
    const AREAS = (Jy.ask && Jy.ask.AREAS) || {};
    const owns = F.owns(i);
    const karAreas = [], houseAreas = [];
    Object.keys(AREAS).forEach(k => { const A = AREAS[k]; const lab = (A.label && (A.label[0] || A.label)) || A.en || k;
      if ((A.karakas || A.kar || []).includes(i)) karAreas.push(lab);
      const h0 = (A.houses || [])[0]; if (h0 === p.house || owns.includes(h0)) houseAreas.push(lab); });   // primary house only
    // good / bad signals by life area: per-phrase area + result words from the applicable sentences (payload "ps")
    const sig = {};
    const put = (a, v, src) => { sig[a] = sig[a] || { good: [], bad: [], mixed: [] }; (v > 0 ? sig[a].good : v < 0 ? sig[a].bad : sig[a].mixed).push(src); };
    clauses.forEach(c => { if (c.st === 'no') return; (c.ps || []).forEach(([a, v]) => put(a, v, 'Shayanadi ' + D.states[c.via != null ? c.via : sh.state])); });
    (p.lajjitadi || []).forEach(n => { const L = LAJ[n] && D.lajjitadi[LAJ[n]]; if (L) (L.ps || []).forEach(([a, v]) => put(a, v, n)); });
    planets.push({ id: i, p, bal, jag, deep: deepBy[i] || null, laj, sh, alt, chesh, clauses, altClauses, tags, nb,
      time: timing(ch, i, ref), owns, karAreas, houseAreas, sig, str: F.strength(i) });
  }
  return { planets, ghati: g, gRun, gDone, anka, name, F, ref };
};

/* --------------------------------------------------------------- UI ------ */
const KIND = { protect: ['Protection', 'good'], support: ['Support', 'good'], rescue: ['Last-minute rescue', 'accent'], 'rescue-partial': ['Partial rescue', 'warn'],
  later: ['Delayed / later delivery', 'warn'], delay: ['Delay (stated)', 'warn'], weak: ['Weak delivery', 'warn'], denial: ['Denial signal', 'bad'], danger: ['Danger statement', 'bad'] };
const ORDER = ['protect', 'support', 'rescue', 'rescue-partial', 'later', 'delay', 'weak', 'denial', 'danger'];
function tagPills(tags) {
  const seen = {}; tags.forEach(t => { seen[t.kind] = (seen[t.kind] || 0) + 1; });
  return ORDER.filter(k => seen[k]).map(k => pill(KIND[k][0] + (seen[k] > 1 ? ` ×${seen[k]}` : ''), KIND[k][1])).join(' ');
}
const ST = { yes: ['applies', 'good'], no: ['does not apply', 'neu'], check: ['check', 'warn'] };
function toneOf(c) {
  const v = (c.ps || []).map(x => x[1]); if (!v.length) return null;
  return v.every(x => x > 0) ? ['favourable wording', 'good'] : v.every(x => x < 0) ? ['adverse wording', 'bad'] : ['mixed wording', 'warn'];
}
function srcLine(ids) { return ids.map(id => /^BPHS 45\./.test(id) ? `${BPHS} ${id.replace('BPHS ', '')}` : cite(id)).join(' · '); }

function cardHTML(A, x) {
  const D = G.data(), S = D.states, p = x.p, i = x.id;
  const shName = x.sh ? S[x.sh.state] : null;
  const chTxt = x.chesh ? (x.chesh.length === 1 ? x.chesh[0] : x.chesh.join(' or ')) : null;
  const head = [
    x.sh ? pill(`Shayanadi: ${shName}${chTxt ? ' · ' + chTxt : ''}`, 'accent', 'BPHS 45.30-37') : pill('Shayanadi: birth time needed', 'neu'),
    x.bal ? pill(`Baladi: ${x.bal}`, (BALADI[x.bal] || ['', 'neu'])[1], (BALADI[x.bal] || [''])[0]) : '',
    x.jag ? pill(`Jagradadi: ${x.jag}`, (JAGRAT[x.jag] || ['', 'neu'])[1], (JAGRAT[x.jag] || [''])[0]) : '',
    x.deep ? pill(`Deeptadi: ${x.deep.state}`, 'neu') : '',
    ...x.laj.map(l => pill(l.name, l.good ? 'good' : 'bad')),
  ].filter(Boolean).join(' ');
  const pos = `${SGF[p.sign]} ${p.deg != null ? p.deg.toFixed(1) + '°' : ''} · ${ORD(p.house)} house · ${p.nak ? p.nak.name + ' ' + p.nak.pada : ''}${p.retro && i < 7 ? ' · retrograde' : ''}${p.combust ? ' · combust' : ''}${p.dignity && p.dignity.name && p.dignity.name !== '—' ? ' · ' + p.dignity.name : ''}`;
  // grades
  const grade = [];
  if (x.bal && BALADI[x.bal]) grade.push(`Baladi ${x.bal}: <b>${BALADI[x.bal][0]}</b> <span class="hint">(${esc(cite('BPHS-ALT-45-4'))})</span>`);
  if (x.jag && JAGRAT[x.jag]) grade.push(`Jagradadi ${x.jag}: <b>${JAGRAT[x.jag][0]}</b> <span class="hint">(${esc(cite('BPHS-ALT-45-6'))})</span>`);
  if (x.chesh) grade.push(`Cheshta sub-state ${esc(chTxt)}: <b>${x.chesh.map(c => CHGRADE[c][0]).join(' or ')}</b> share of the Shayanadi result <span class="hint">(${esc(cite('BPHS-ALT-45-38-39'))})</span>`);
  if (i > 6) grade.push('<span class="hint">Baladi / Jagradadi / Deeptadi: the app computes these for the seven grahas only (the nodes have no agreed own or exaltation sign in this app).</span>');
  // what it gives (BPHS 45 sentences)
  const cl = x.clauses.length ? x.clauses.map(c => { const t = toneOf(c); return `<li>${pill(ST[c.st][0], ST[c.st][1], c.why.join('; '))} ${t ? pill(t[0], t[1], 'keyword signal') : ''} ${(c.a || []).map(a => pill(AREA_LABEL[a] || a, 'neu')).join(' ')}${c.via != null ? ' ' + pill('referenced: ' + S[c.via] + ' sentence', 'neu') : ''}<br>\u201c${esc(c.t.trim())}\u201d${c.why.length ? `<div class="hint">${esc(c.why.join(' · '))}</div>` : ''}</li>`; }).join('') : '<li class="hint">No birth time / sunrise, so the Shayanadi state cannot be computed.</li>';
  const blk = D.shayanadi[String(i)];
  const alt = x.alt != null ? `<div class="hint" style="margin-top:6px">Variant: with the completed ghati (${A.gDone}) instead of the running ghati (${A.gRun}) the state would be <b>${esc(S[x.alt])}</b>: ${x.altClauses.filter(c => c.st !== 'no').map(c => '\u201c' + esc(c.t.trim()) + '\u201d').join(' ') || '—'}</div>` : '';
  const lajHTML = x.laj.length ? `<div style="margin-top:6px"><b>Lajjitadi</b> <span class="hint">(${esc(cite('BPHS-ALT-45-24-29'))})</span><ul style="margin:2px 0 0 18px">${x.laj.map(l => `<li>${pill(l.name, l.good ? 'good' : 'bad')} \u201c${esc(l.t)}\u201d</li>`).join('')}</ul></div>` : '';
  // area grid
  const areas = Object.keys(AREA_LABEL).filter(a => x.sig[a]).map(a => { const s = x.sig[a];
    return `<tr><td style="padding:2px 8px 2px 0">${esc(AREA_LABEL[a])}</td><td>${s.good.length ? pill('good: ' + [...new Set(s.good)].join(', '), 'good') : ''} ${s.mixed.length ? pill('mixed: ' + [...new Set(s.mixed)].join(', '), 'warn') : ''} ${s.bad.length ? pill('bad: ' + [...new Set(s.bad)].join(', '), 'bad') : ''}</td></tr>`; }).join('');
  const areaHTML = areas ? `<table class="tabn" style="margin-top:6px;border-collapse:collapse"><tbody>${areas}</tbody></table><div class="hint">Life areas and good / bad are keyword signals read phrase by phrase from the applicable sentences above (and the Lajjitadi verse), not a score.</div>` : '<div class="hint">No life-area words in the applicable sentences.</div>';
  // channels
  const chan = `<div><b>Through:</b> rules ${x.owns.length ? x.owns.map(ORD).join(' & ') + ' house' : '—'}; sits in the ${ORD(p.house)}${x.houseAreas.length ? ` → ${esc(x.houseAreas.join(', '))}` : ''}</div>${x.karAreas.length ? `<div><b>Natural significator for:</b> ${esc(x.karAreas.join(', '))} <span class="hint">(app life-area table)</span></div>` : ''}`;
  // tags
  const tagHTML = x.tags.length ? `<ul style="margin:2px 0 0 18px;display:grid;gap:3px">${ORDER.flatMap(k => x.tags.filter(t => t.kind === k)).map(t => `<li>${pill(KIND[t.kind][0], KIND[t.kind][1])} ${esc(t.label)}${t.read ? ` <span class="hint">(${esc(t.read)})</span>` : ''}${t.quote ? `<div class="hint">\u201c${esc(t.quote.t)}\u201d — ${esc(t.quote.src)}</div>` : ''}<div class="hint">Source: ${esc(srcLine(t.src))}</div></li>`).join('')}</ul>` : '<div class="hint">No protection, rescue, delay or denial rule from the indexed books is met for this planet.</div>';
  // timing
  const T = x.time; let tim = '<div class="hint">Dasha tree not available.</div>';
  if (T) {
    const mark = (s, e) => A.ref >= s && A.ref < e ? ' ' + pill('running', 'warn') : e < A.ref ? ' ' + pill('past', 'neu') : '';
    const age = ms => ((ms - T.t0) / YMS).toFixed(1);
    tim = `${T.mds.map(m => `<div class="tabn">${esc(PL(i))} mahadasha: ${fmt(m.start)} – ${fmt(m.end)} (age ${Math.max(0, age(m.start))}–${age(m.end)})${mark(m.start, m.end)}</div>`).join('') || `<div class="hint">No ${esc(PL(i))} mahadasha within 100 years of birth.</div>`}
      ${T.ads.length ? `<div class="hint" style="margin-top:4px">Next ${esc(PL(i))} antardashas</div>${T.ads.map(a => `<div class="tabn">${esc(PL(a.md))} › ${esc(PL(i))}: ${fmt(a.start)} – ${fmt(a.end)}${mark(a.start, a.end)}</div>`).join('')}` : ''}
      ${T.now ? `<div class="hint">Now: ${esc(PL(T.now.md))} › ${esc(PL(T.now.ad))}${T.now.md === i || T.now.ad === i ? ' — this planet is active now' : ''}</div>` : ''}
      <div class="hint">The avasthas describe effects \u201cnot only during native\u2019s life span but also in their period or sub-periods\u201d (Encyclopedia of Vedic Astrology – Dasha, ch. 4 p. 351); in exaltation \u201cthe Grahas reveal effects in a pronounced manner\u201d (${esc(cite('BPHS-ALT-45-38-39'))}).</div>`;
  }
  const active = T && T.now && (T.now.md === i || T.now.ad === i) ? ' ' + pill(T.now.md === i && T.now.ad === i ? 'active now (MD+AD)' : T.now.md === i ? 'active now (MD)' : 'active now (AD)', 'warn') : '';
  const calc = x.sh ? `<div class="hint">Shayanadi: (star ${x.sh.s} × planet ${x.sh.p} × navamsa ${x.sh.n}) + Moon\u2019s star ${x.sh.a} + ghati ${x.sh.g} + Lagna ${x.sh.r} = ${x.sh.total}; ${x.sh.total} mod 12 = ${x.sh.total % 12} → ${esc(shName)}.${x.chesh ? ` Cheshta: (${x.sh.state + 1}² + anka ${A.anka.values.join('/')}) mod 12 + ${PADD[i]}, mod 3 → ${esc(chTxt)}.` : ''} ${esc(BPHS)} 45.30-37${i > 6 ? '; planet number ' + (i + 1) + ' for ' + PL(i) + ' from Encyclopedia of Vedic Astrology – Dasha, ch. 4 p. 351 (BPHS numbers Sun 1 to Saturn 7 only)' : ''}.</div>` : '';
  return `<div class="yg" data-gdpd-planet="${i}" data-gdpd-state="${x.sh ? x.sh.state : ''}">
    <h3>${esc(PL(i))} ${tagPills(x.tags)}${active}</h3>
    <div class="hint">${esc(pos)}</div>
    <div style="margin:4px 0">${head}</div>
    ${chan}
    <details open><summary><b>What it gives in this state</b> — ${esc(shName || '—')} <span class="hint">(${esc(BPHS)} ${esc(blk.verses)})</span></summary><div class="in" style="padding:10px"><ul style="margin:0 0 0 18px;display:grid;gap:6px">${cl}</ul>${alt}${lajHTML}${areaHTML}</div></details>
    <details><summary><b>Protection · rescue · delay · denial</b> ${tagPills(x.tags) || pill('none found', 'neu')}</summary><div class="in" style="padding:10px">${tagHTML}</div></details>
    <details><summary><b>How much (result grades)</b></summary><div class="in" style="padding:10px;display:grid;gap:4px">${grade.map(gr => `<div>${gr}</div>`).join('')}${calc}</div></details>
    <details><summary><b>When</b>${active}</summary><div class="in" style="padding:10px;display:grid;gap:4px">${tim}</div></details>
  </div>`;
}

const LS = 'gdpd.syllable';
function getSyl() { try { return root.localStorage ? root.localStorage.getItem(LS) : null; } catch (e) { return null; } }
G.panelHTML = function (ch, ref) {
  const A = G.analyse(ch, ref, getSyl());
  if (!A) return '<p class="hint">Planet delivery data not available in this build.</p>';
  G._last = A;
  const D = G.data(), S = D.states;
  const rows = A.planets.map(x => `<tr><td><a href="#" data-gdpd-go="${x.id}">${esc(PL(x.id))}</a></td><td>${x.sh ? esc(S[x.sh.state]) : '—'}${x.chesh ? ' · ' + esc(x.chesh.join('/')) : ''}</td><td>${esc(x.bal || '—')} / ${esc(x.jag || '—')}</td><td>${tagPills(x.tags) || '<span class="hint">—</span>'}</td><td>${x.time && x.time.mds[0] ? fmt(x.time.mds[0].start).replace(/^\d+ /, '') + ' – ' + fmt(x.time.mds[0].end).replace(/^\d+ /, '') : '—'}</td></tr>`).join('');
  const syl = A.anka ? `first syllable \u201c${esc(A.anka.from)}\u201d → anka ${A.anka.values.join(' or ')} (${esc(A.anka.how)})` : 'no name syllable — the Cheshta sub-state is not computed';
  const santh = `<details><summary><b>About the sub-state (Cheshta) — two readings kept</b></summary><div class="in" style="padding:10px;display:grid;gap:4px">
      <div>${esc(BPHS)} 45.38-39: \u201c${esc(ruleText('BPHS-ALT-45-38-39').slice(0, 260))}\u2026\u201d</div>
      <div>R. Santhanam, BPHS vol. 1, notes to 45.38-39 (p. 456, scanned; OCR spelling normalised): \u201cIf a planet is in good Avastha and is in Cheshta (sub state), the good effects will be full. If the sub state is Vicheshta, the good effects are neutralised. If the sub state is Drishti, good effects will be feebly felt. \u2026 If a planet is in bad Avastha with Cheshta as sub state, the evil effects will be less. With Drishti, evil effects will be visibly felt. If Vicheshta is sub state, bad effects are neutralized.\u201d</div>
      <div class="hint">The two differ for adverse states (BPHS text: Cheshta = full; Santhanam: Cheshta = less). Both are shown; neither is merged into the other.</div></div></details>`;
  return `<div id="gdpdPanel">
    <div class="hint" style="margin-bottom:6px">Every graha\u2019s state in all five avastha schemes of ${esc(BPHS)} ch. 45, the verse that describes what it gives in that state (quoted, with an applies / does-not-apply check), its result grade, and the cited rules for protection, last-minute rescue, delay and denial. Birth ghati ${A.ghati != null ? A.ghati.toFixed(2) + ' (running ghati ' + A.gRun + ')' : 'unknown'}; ${syl}.</div>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:8px"><label class="hint" for="gdpdSyl">First syllable of the personal name (for Cheshta):</label>
      <input id="gdpdSyl" type="text" maxlength="12" style="width:110px" value="${esc(getSyl() || '')}" placeholder="${esc((A.name || '').slice(0, 3))}"><button type="button" id="gdpdSylGo">Apply</button>
      <span class="hint">Devanagari (e.g. का, श) is exact; Latin t/d/ch/sh are ambiguous and show both results.</span></div>
    <table class="tabn" style="width:100%;border-collapse:collapse;margin-bottom:10px"><thead><tr><th style="text-align:left">Planet</th><th style="text-align:left">Shayanadi · sub-state</th><th style="text-align:left">Baladi / Jagradadi</th><th style="text-align:left">Signals</th><th style="text-align:left">Mahadasha</th></tr></thead><tbody>${rows}</tbody></table>
    ${A.planets.map(x => cardHTML(A, x)).join('')}
    ${santh}
    <div class="hint" style="margin-top:8px">${esc(BPHS)} 45.155: \u201c${esc((() => { const g = G.data().general['155']; return g ? G.data().texts[g.rule].slice(g.o[0], g.o[1]).replace(/^155\.\s*/, '') : ''; })())}\u201d — a nil / negligible grade or a denial signal is one input to that judgement, not a verdict on its own.</div>
    <div class="hint" style="margin-top:8px">No four-state avastha scheme for Ketu (or any graha) was found in the indexed books; BPHS gives Ketu the 12 Shayanadi states with three sub-states, all shown above. Benefics here = Moon, Mercury, Jupiter, Venus (the app\u2019s convention). Classical statements about danger or death are quoted as statements of the text, not predictions.</div>
  </div>`;
};
G.render = function (ch, ref) {
  const el = document.getElementById('gdPlanetDelivery'); if (!el || !ch) return;
  try { el.innerHTML = G.panelHTML(ch, ref || Date.now()); G._ch = ch; G._ref = ref || Date.now(); bind(el); }
  catch (e) { if (root.GDDiag) root.GDDiag.note('gdpd.render', e); el.innerHTML = '<p class="hint">Planet delivery could not be computed for this chart.</p>'; }
};
function bind(el) {
  const go = el.querySelector('#gdpdSylGo'), inp = el.querySelector('#gdpdSyl');
  if (go && inp) go.addEventListener('click', () => { try { root.localStorage.setItem(LS, inp.value.trim()); } catch (e) { /* private mode */ } G.render(G._ch, G._ref); });
  el.querySelectorAll('[data-gdpd-go]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); const c = el.querySelector(`[data-gdpd-planet="${a.dataset.gdpdGo}"]`); if (c && c.scrollIntoView) c.scrollIntoView({ behavior: 'smooth', block: 'start' }); }));
}
G.summaryHTML = function (ch, ref) {
  try {
    const A = G.analyse(ch, ref, getSyl()); if (!A) return '';
    const who = k => A.planets.map(x => [x.id, x.tags.filter(t => k.includes(t.kind)).length]).filter(z => z[1]).map(z => PL(z[0]) + (z[1] > 1 ? ' ×' + z[1] : ''));
    const row = (lab, list, cls) => list.length ? `<div><span class="hint">${lab}:</span> ${list.map(n => pill(n, cls)).join(' ')}</div>` : '';
    return `<div id="gdpdSummary" style="margin-top:8px"><div class="hint" style="margin-bottom:4px">Planet delivery (BPHS ch. 45 avasthas + cited protection / denial rules) — <a href="#" data-gdpd-open="1">open the section</a></div>
      ${row('Protection / support', who(['protect', 'support']), 'good')}${row('Last-minute rescue', who(['rescue']), 'accent')}${row('Delayed / later delivery', who(['later', 'delay']), 'warn')}${row('Denial signals', who(['denial']), 'bad')}</div>`;
  } catch (e) { return ''; }
};
/* summary link -> Strength tab -> this section (activateSection is not global, so click the app's own controls) */
if (typeof document !== 'undefined') document.addEventListener('click', e => {
  const a = e.target && e.target.closest && e.target.closest('[data-gdpd-open]'); if (!a) return;
  e.preventDefault();
  const tab = document.querySelector('#tabbar [data-tab="strength"]'); if (tab) tab.click();
  setTimeout(() => { const b = document.querySelector('#secRail [data-goto="s-grahaphala"]'); if (b) b.click();
    else { const sec = document.getElementById('s-grahaphala'); if (sec && sec.scrollIntoView) sec.scrollIntoView({ behavior: 'smooth' }); } }, 60);
});
G.reportLines = function (ch, ref) {
  try {
    const A = G.analyse(ch, ref, getSyl()); if (!A) return [];
    const S = G.data().states, L = [`BPHS ch. 45 avasthas (birth ghati ${A.ghati != null ? A.ghati.toFixed(2) : '?'}; Cheshta ${A.anka ? 'from syllable "' + A.anka.from + '"' : 'not computed'}):`];
    A.planets.forEach(x => {
      L.push(`- ${PL(x.id)}: Shayanadi ${x.sh ? S[x.sh.state] : '?'}${x.chesh ? ' (' + x.chesh.join('/') + ')' : ''}; Baladi ${x.bal || '-'}; Jagradadi ${x.jag || '-'}${x.laj.length ? '; ' + x.laj.map(l => l.name).join(', ') : ''}`);
      x.clauses.filter(c => c.st === 'yes').forEach(c => L.push(`    gives: "${c.t.trim()}"`));
      ORDER.forEach(k => x.tags.filter(t => t.kind === k).forEach(t => L.push(`    [${KIND[k][0]}] ${t.label} (${srcLine(t.src)})`)));
    });
    return L;
  } catch (e) { return []; }
};
})(typeof window !== 'undefined' ? window : globalThis);
