#!/usr/bin/env python3
"""
GDWB: the bulk library of web-sourced astrology rules.

This adds to GDWR (web_rules.py, 22 hand-curated rules). It converts the rule
databases that open-source Jyotish projects publish on GitHub/PyPI into
machine-checkable rules. The app's GDWB module evaluates every rule against
the chart, and shows strength, cancellations and the delivery timeframe for
each one.

Inputs
    kb_work/web_bulk/src/<source>/...   raw files, downloaded by `--fetch` from
                                        pinned commits (see SOURCES[*]['fetch']).
                                        kb_work/ is git-ignored.
Outputs
    knowledge-base/data/web_rules_bulk/web_bulk_data.js
        the payload embedded in the app: rules, plus one compiled condition
        function per distinct condition
    knowledge-base/data/web_rules_bulk/web_bulk_stats.json
        counts per source and per kind, the dedup log, and the list of
        entries that were NOT encoded, each with its reason
    knowledge-base/data/web_rules_bulk/import_log.jsonl
        one line per run (idempotent: the same inputs give the same sha)

Rules
  * Nothing is invented. Each rule carries the source's own wording, the
    source file and key, the repository, the commit and the licence.
  * A condition is encoded only when it is exact: either it comes from the
    source's own machine-readable rule (saravali9 YDL, NakshatraVerse rule
    JSON, VedAstro C# calculators), or the table's key fully determines it
    (planet x sign x house, lord x house, dasha lord x sub-lord, ...).
    Vague conditions ("powerful", "afflicted", "few bindus") are not encoded;
    they are listed in stats['not_encoded'] with their reason.
  * The same condition from several sources stays as separate rules that share
    one compiled condition. Conflicts stay visible.
  * A word-for-word copy of the same text (e.g. VedicJyotish re-publishing
    saravali9) is merged into one rule. The copy's Hindi translation is kept and
    the duplicate is recorded in stats['merged_copies'].
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, OrderedDict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.environ.get('GDWB_SRC') or os.path.join(ROOT, 'kb_work', 'web_bulk', 'src')
OUT = os.path.join(ROOT, 'knowledge-base', 'data', 'web_rules_bulk')

PL = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']
SG = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']
ORD = lambda n: '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
# body ids used by the compiled conditions: 0-8 planets, 9 Lagna, 10.. upagrahas
UPA = {'Dhuma': 10, 'Vyatipata': 11, 'Parivesha': 12, 'Chapa': 13, 'Indrachapa': 13, 'Upaketu': 14,
       'Gulika': 15, 'Mandi': 16, 'Maandi': 16, 'Yamaghantaka': 17}
BODY = dict({p: i for i, p in enumerate(PL)}, Ascendant=9, Lagna=9, **UPA)
BODYNAME = {i: p for i, p in enumerate(PL)}
BODYNAME.update({9: 'Lagna', 10: 'Dhuma', 11: 'Vyatipata', 12: 'Parivesha', 13: 'Indrachapa (Chapa)', 14: 'Upaketu',
                 15: 'Gulika', 16: 'Mandi', 17: 'Yamaghantaka'})
VIM_SEQ = [0, 1, 2, 7, 4, 6, 3, 8, 5]           # Sun Moon Mars Rahu Jupiter Saturn Mercury Ketu Venus

SOURCES = OrderedDict([
    ('SV9', dict(name='saravali9 (successor of Maitreya 8): yoga and dasa rule files', repo='saravali/saravali9',
                 url='https://github.com/saravali/saravali9', license='Unlicense (public domain dedication)',
                 paths=['src/resources/yoga/*.json', 'src/resources/dasa/*.json'],
                 note='Rules are written in the YDL rule language and evaluated here with the semantics of saravali9 src/astro/YdlInterpreter.cpp. Texts are the English translations of Saravali, Phala Deepika, BPHS, Brihat Jataka and Jataka Parijata that the project ships.')),
    ('VA', dict(name='VedAstro: HoroscopeDataList / EventDataList and the C# calculators', repo='VedAstro/VedAstro',
                url='https://github.com/VedAstro/VedAstro', license='MIT',
                paths=['Library/XMLData/HoroscopeDataList.xml', 'Library/XMLData/EventDataList.xml', 'Library/XMLData/HoroscopeDataList-not-proved.xml', 'Library/Logic/Calculate/Muhurtha.cs'],
                note='Conditions follow the project\'s calculators in Muhurtha.cs where they exist (dasa, gochara, ashtakavarga gochara, tarabala, special dasa rules). For natal entries they follow the entry name and ConditionDescription, and only where those are exact. Texts are mostly B.V. Raman (How to Judge a Horoscope, Hindu Predictive Astrology, Muhurtha).')),
    ('VJ', dict(name='VedicJyotish: phal (results) database, English + Hindi', repo='PtPrashantTripathi/VedicJyotish',
                url='https://github.com/PtPrashantTripathi/VedicJyotish', license='GPL-2.0-or-later (LICENSE text inherited from Maitreya)',
                paths=['public/assets/database/phal/*.json'],
                note='The Bhrigu Samhita table is keyed by ascendant sign x planet x house, the same lookup that src/backend/services/YogPhala/BhriguSamhita/getPlanetRasiHouseEffects.ts performs. The other tables re-publish the Maitreya/saravali texts with a Hindi translation. Word-for-word copies are merged and keep the Hindi.')),
    ('PJ', dict(name='PyJHora 5.0.6 (PyPI): prediction resource files', repo='naturalstupid/PyJHora',
                url='https://pypi.org/project/PyJHora/5.0.6/', license='AGPL-3.0-or-later',
                paths=['jhora/lang/prediction_msgs_en.json', 'jhora/lang/dasha_predictions_en.json'],
                note='The lookups are the ones PyJHora itself performs (jhora/horoscope/prediction/general.py and dasha_prediction.py): planet by house from lagna, lord of house h by the house it occupies, and Maha Dasa by the natal sign of its lord. Bhuktis are taken in Vimsottari order from the Maha lord. Texts are from B.V. Raman, How to Judge a Horoscope, plus one web source for the Moon-sign texts.')),
    ('NV', dict(name='NakshatraVerse: rule-engine JSON (yogas, doshas, transits)', repo='vivek-kumar-kandu/NakshatraVerse',
                url='https://github.com/vivek-kumar-kandu/NakshatraVerse', license='MIT',
                paths=['backend/rules/yogasAdvanced.json', 'backend/rules/doshasAdvanced.json', 'backend/rules/transitEffects.json'],
                note='The project\'s own condition JSON is translated operator by operator. The texts are the project\'s own modern summaries.')),
    ('AS', dict(name='astro-skill: gochar narrative data (Hindi + English)', repo='adityarya24/astro-skill',
                url='https://github.com/adityarya24/astro-skill', license='MIT', paths=['astro/data/gochar_narrative_data.json'],
                note='One-line transit readings by house from the natal Moon, for Saturn, Jupiter and Rahu.')),
    ('ND', dict(name='ndastro-api: Tarabala reference data', repo='dhuruvah-apps/ndastro-api',
                url='https://github.com/dhuruvah-apps/ndastro-api', license='GPL-3.0', paths=['ndastro_api/resources/data/tarabala.json'],
                note='The nine taras: name, nature and effects. Only the tarabala table is used; the other files are descriptive essays without conditions.')),
])
EXCLUDED_SOURCES = [
    dict(repo='master12coder/daiv-ai', license='AGPL-3.0', reason='Its BPHS chapter YAMLs give verse numbers, but text_sanskrit is mostly empty and the English prose reads as modern paraphrase that cannot be checked against a published translation. Under the no-invented-citations rule it is not used.'),
    dict(repo='martin-pe/maitreya8', license='GPL-2.0-or-later', reason='Same rule files as saravali9, its Unlicense successor. saravali9 is used instead, so nothing is counted twice.'),
    dict(repo='PyJHora yoga_msgs_en.json (284 yogas)', license='AGPL-3.0-or-later', reason='The conditions exist only as Python functions (jhora/horoscope/chart/yoga.py, 13,125 lines) plus a prose summary. They were not translated in this round, and 284 is not counted as applied.'),
    dict(repo='VedAstro EventDataList muhurtha entries (Travel, Agriculture, Building, ...)', license='MIT', reason='Electional rules that choose a moment for an activity, not rules about a birth chart. 118 entries; not applied to the natal chart.'),
    dict(repo='ndastro-api (other files), astro-fusion/astro-blogs, vastucartapps/blog, Jyotish-Tark and others', license='various / none', reason='Descriptive essays without machine-checkable conditions, or repositories without a licence.'),
]

# ----------------------------------------------------------------- helpers
def nrm(t):
    return re.sub(r'[^a-z0-9]+', '', (t or '').lower())

def clean(t):
    t = re.sub(r'<p>|<br\s*/?>', ' \u00b6 ', t or '')
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'\s+', ' ', t).strip()

POS = r'\b(wealth|wealthy|rich|riches|happy|happiness|fame|famous|honou?r|honou?red|respect|learned|learning|virtuous|prosper\w*|success\w*|gain\w*|fortun\w*|kingdom|king\'?s? favou?r|beneficence|valou?r|eloquen\w*|intelligen\w*|wise|wisdom|charitable|comfort\w*|joy|pleasure|victory|recovery|auspicious|good|long[- ]lived|healthy|promotion|courage\w*|generous|religious|devot\w*|vehicles|conveyances|ornaments|renown\w*|distinction|leader\w*|minister|affluen\w*|splendour|enjoy\w*)\b'
NEG = r'\b(disease\w*|ill|illness|sick\w*|poor|poverty|loss\w*|lose|enem(y|ies)|death|die|dies|quarrel\w*|miser\w*|sorrow\w*|grief|troubl\w*|suffer\w*|wicked|evil|danger\w*|fear\w*|distress\w*|penury|disgrace|wander\w*|separation|widow\w*|accident\w*|wound\w*|thief|theft|imprison\w*|punish\w*|anxiet\w*|bad|harm\w*|destruct\w*|calamit\w*|short[- ]lived|deprived|unhapp\w*|obstacle\w*|debt\w*|leper|mad|foolish|cruel|sinful|hostil\w*|afflict\w*|malefic|inauspicious|failure\w*|reverses|penalty|grievance)\b'

def tone_kw(t):
    p, n = len(re.findall(POS, t, re.I)), len(re.findall(NEG, t, re.I))
    if p == 0 and n == 0: return ''
    if p >= 2 * n + 1 and p > n: return 'g'
    if n >= 2 * p + 1 and n > p: return 'b'
    return 'm'

AREAS = OrderedDict([
    ('wealth', r'\b(wealth\w*|money|rich\w*|poor|poverty|gain\w*|finance\w*|property|properties|lands?|cattle|treasure|earn\w*|income|riches|debt\w*|prosper\w*)\b'),
    ('career', r'\b(king|kings|government|ruler|career|profession\w*|employment|job|business|trade|authority|power|position|minister|commander|leader\w*|status|rank|promotion|superiors?|politic\w*|service)\b'),
    ('fame', r'\b(fame|famous|renown\w*|honou?r\w*|respect\w*|reputation|celebrated|recognition|disgrace|name and fame)\b'),
    ('health', r'\b(disease\w*|ill\w*|sick\w*|health\w*|fever|pain|body|eyes?|stomach|wound\w*|injur\w*|accident\w*|surgery|ailment\w*|leprosy|leper|bilious|phlegm\w*|windy|diseased|blood|skin|teeth|constitution|longevity|long[- ]lived|short[- ]lived|death|die)\b'),
    ('marriage', r'\b(wife|wives|husband|spouse|marri\w*|wedlock|women|woman|sexual|sex|passion\w*|conjugal|partner)\b'),
    ('children', r'\b(child\w*|sons?|daughters?|progeny|issue|offspring)\b'),
    ('learning', r'\b(learn\w*|educat\w*|scholar\w*|intelligen\w*|wisdom|wise|knowledge|shastras?|vedas?|study|studies|intellect\w*|memory)\b'),
    ('family', r'\b(mother|father|parents?|brothers?|sisters?|siblings?|relatives?|family|kinsmen|friends?)\b'),
    ('travel', r'\b(travel\w*|journey\w*|foreign|abroad|wander\w*|pilgrimage|residence in)\b'),
    ('spiritual', r'\b(relig\w*|devot\w*|god|gods|deit\w*|spiritual\w*|pious|charit\w*|sacrifice\w*|temple\w*|holy|dharma|moksha|ascetic\w*|renunciat\w*)\b'),
    ('character', r'\b(temper\w*|nature|disposition|character|truthful|liar|cruel|kind|generous|virtuous|wicked|proud|modest|honest|courage\w*|cunning|angry|irascible|intelligent|clever)\b'),
])

def areas_of(t):
    return [a for a, rx in AREAS.items() if re.search(rx, t, re.I)][:4]

def ljson(path):
    t = open(path, encoding='utf-8-sig').read()
    try:
        return json.loads(t, strict=False)
    except json.JSONDecodeError:
        return json.loads(re.sub(r',\s*([\]}])', r'\1', t), strict=False)

# ------------------------------------------------------- condition registry
FX = []                 # distinct condition sources (JS expressions)
FXI = {}
NOT_PORTABLE = re.compile(r'c\.(nk|bv|bvs|wax|comb|day|male|female|v9|ar)\b|c\.s\[(1[0-7])\]|c\.h\((1[0-7])\)|c\.b\((1[0-7])\)')

def fx(expr):
    expr = re.sub(r'\s+', ' ', expr).strip()
    if expr not in FXI:
        FXI[expr] = len(FX)
        FX.append(expr)
    return FXI[expr]

def planets_in(expr):
    """planets referenced (for dasha timing): literal ids in s[]/h()/b()/... plus lord lookups (resolved at runtime)."""
    ids = set()
    for m in re.finditer(r'c\.(?:s\[|h\(|b\(|ex\(|own\(|deb\(|ben\(|bv\(|hf\(|comb\(|nk\()(\d+)', expr):
        v = int(m.group(1))
        if v <= 8: ids.add(v)
    for m in re.finditer(r'c\.(?:gd|asp|cj)\((\d+),\s*(\d+)', expr):
        for g in (1, 2):
            v = int(m.group(g))
            if v <= 8: ids.add(v)
    for m in re.finditer(r'c\.(?:rel0|iph|hf)\((\d+),\s*(\d+)', expr):
        v = int(m.group(1))
        if v <= 8: ids.add(v)
        if 'hf(' in m.group(0) and int(m.group(2)) <= 8: ids.add(int(m.group(2)))
    for m in re.finditer(r'c\.rel0\(\d+,\s*\d+,\s*\[([\d, ]+)\]', expr):
        for v in m.group(1).split(','):
            if int(v) <= 8: ids.add(int(v))
    for m in re.finditer(r'\[([\d, ]+)\]\.(?:some|every)', expr):
        for v in m.group(1).split(','):
            v = int(v)
            if v <= 8: ids.add(v)
    return sorted(ids)

def lords_in(expr):
    return sorted({int(m.group(1)) for m in re.finditer(r'c\.L\((\d+)\)', expr)} |
                  {int(m.group(1)) + 1 for m in re.finditer(r'c\.L0\((\d+)\)', expr)})

RULES = []
NOT_ENCODED = []
MERGED = []
FIXED = []
TEXTIDX = {}            # normalised text -> rule index (for word-for-word copies)

def add(src, ref, book, name, cond_text, text, kind='n', expr=None, hi=None, tone=None, extra=None, merge_key=True):
    text = clean(text)
    if not text:
        NOT_ENCODED.append(dict(src=src, ref=ref, reason='empty text in source'))
        return None
    key = nrm(text)
    if merge_key and len(key) > 40 and key in TEXTIDX and RULES[TEXTIDX[key]]['src'] != src:
        r = RULES[TEXTIDX[key]]
        a = dict(src=src, ref=ref)
        if expr is not None: a['f'] = fx(expr)
        r.setdefault('also', []).append(a)
        if hi and not r.get('hi'): r['hi'] = clean(hi)
        m = dict(kept=r['id'], copy_src=src, copy_ref=ref)
        if expr is not None and 'f' in r:
            m['same_condition_text'] = re.sub(r'\s+', ' ', expr).strip() == FX[r['f']]
        elif extra and r['kind'] == 'd':
            m['same_condition'] = all(extra.get(k) == r.get(k) for k in ('md', 'ad', 'lvl'))
        MERGED.append(m)
        return r
    r = OrderedDict(id='%s-%04d' % (src, sum(1 for x in RULES if x['src'] == src) + 1), src=src, ref=ref, book=book,
                    name=name, cond=cond_text, text=text, kind=kind)
    if hi: r['hi'] = clean(hi)
    if expr is not None:
        r['f'] = fx(expr)
        r['pl'] = planets_in(expr)
        lo = lords_in(expr)
        if lo: r['lh'] = lo
        r['vp'] = 0 if NOT_PORTABLE.search(expr) else 1
    r['tone'] = tone or tone_kw(text)
    r['tsrc'] = 'source' if tone else 'wording'
    r['ar'] = areas_of(text + ' ' + (name or ''))
    if extra: r.update(extra)
    RULES.append(r)
    if merge_key and len(key) > 40 and key not in TEXTIDX: TEXTIDX[key] = len(RULES) - 1
    return r

# ===================================================== 1. saravali9 YDL
YDL_FUN = {
    'getRasi': 'S', 'getBhava': 'B', 'getLordOfSign': 'SL', 'getLordOfHouse': 'L0', 'isPlanetInHouse': 'IPH',
    'isGrahaDrishti': 'gd', 'countPlanetsInHouse': 'cnt0', 'countNumberOfOccupiedSigns': 'occ',
    'isRelativeHouseOccupiedBy': 'rel0', 'isPlanetInKendra': 'ken', 'isPlanetInApoklima': 'apo',
    'isPlanetInPanaphara': 'pan', 'isPlanetInMovableRasi': 'mov', 'isPlanetInFixedRasi': 'fix',
    'isPlanetInDualRasi': 'dua', 'isBenefic': 'ben', 'getNakshatra': 'nk'}
NAK_YDL = ['Aswini', 'Bharani', 'Krittika', 'Rohini', 'Mrigasira', 'Arudra', 'Punarvasu', 'Pushyami', 'Aslesha', 'Makha',
           'PurvaPhalguni', 'UttaraPhalguni', 'Hashta', 'Chitta', 'Swati', 'Vishakha', 'Anuradha', 'Jeshta', 'Moola',
           'PurvaShadha', 'UttaraShadha', 'Sravana', 'Dhanishta', 'Satabishak', 'PurvaBhadra', 'UttaraBhadra', 'Revati']

def ydl_to_js(rule):
    """Translate one YDL rule to a JS expression over the context c (see web_bulk_module.js)."""
    s = rule.strip()
    s = re.sub(r'^\s*return\s+', '', s)
    s = s.rstrip().rstrip(';').strip()
    toks = re.findall(r'\d+|[A-Za-z_]\w*|==|!=|>=|<=|[()+%<>,*-]|\S', s)
    out, i, stack = [], 0, []
    while i < len(toks):
        t = toks[i]
        if t in ('and', 'AND'): out.append('&&')
        elif t in ('or', 'OR'): out.append('||')
        elif t in ('not', 'NOT'): out.append('!')
        elif t in YDL_FUN:
            f = YDL_FUN[t]
            if toks[i + 1] != '(': raise ValueError('call without ( : ' + t)
            if f == 'S': out.append('c.s['); stack.append(']')
            elif f == 'B': out.append('c.b('); stack.append(')')
            elif f == 'IPH': out.append('c.iph('); stack.append(')')
            elif f == 'rel0':
                # isRelativeHouseOccupiedBy( P, h, a, b, ... ) -> c.rel0(P, h, [a, b, ...])
                j = toks.index(')', i)
                args = [x for x in toks[i + 2:j] if x != ',']
                conv = [str(conv_atom(a)) for a in args]
                out.append('c.rel0(%s,%s,[%s])' % (conv[0], conv[1], ','.join(conv[2:])))
                i = j + 1
                continue
            else: out.append('c.%s(' % f); stack.append(')')
            i += 2
            continue
        elif t == '(':
            out.append('('); stack.append(')')
        elif t == ')':
            out.append(stack.pop())
        elif t == ',': out.append(',')
        elif t in ('==', '!=', '>=', '<=', '<', '>', '+', '%', '-', '*'):
            out.append({'==': '===', '!=': '!=='}.get(t, t))
        else:
            out.append(str(conv_atom(t)))
        i += 1
    if stack: raise ValueError('unbalanced')
    js = ''.join(x if x in ('&&', '||') else x for x in out)
    js = js.replace('&&', ' && ').replace('||', ' || ')
    return js

def conv_atom(t):
    if t.isdigit(): return int(t)
    if t in BODY: return BODY[t]
    if t in SG: return SG.index(t)
    m = re.fullmatch(r'(?:House|HOUSE|h)(\d+)', t)
    if m: return int(m.group(1)) - 1
    if t in NAK_YDL: return NAK_YDL.index(t)
    raise ValueError('unknown identifier ' + t)

SV9_BOOK = {
    '10AscendantMantreswar': ('Phala Deepika (Mantreswara)', 'Lagna and planets in signs'),
    '15NabhasaSaravali': ('Saravali (Kalyana Varma)', 'Nabhasa yogas'),
    '16LunarSaravali': ('Saravali (Kalyana Varma)', 'Lunar yogas (Sunapha, Anapha, Durudhura, Kemadruma)'),
    '20HousesSaravali': ('Saravali (Kalyana Varma)', 'Planets in houses'),
    '21HousesMantreswar': ('Phala Deepika (Mantreswara)', 'Planets in houses'),
    '25LordshipParasara': ('Brihat Parashara Hora Shastra', 'Lord of a house in each house'),
    '30SunSaravali': ('Saravali (Kalyana Varma)', 'Sun in signs and aspected by planets'),
    '31MoonSaravali': ('Saravali (Kalyana Varma)', 'Moon in signs and aspected by planets'),
    '32MarsSaravali': ('Saravali (Kalyana Varma)', 'Mars in signs and aspected by planets'),
    '33MercurySaravali': ('Saravali (Kalyana Varma)', 'Mercury in signs and aspected by planets'),
    '34JupiterSaravali': ('Saravali (Kalyana Varma)', 'Jupiter in signs and aspected by planets'),
    '35VenusSaravali': ('Saravali (Kalyana Varma)', 'Venus in signs and aspected by planets'),
    '36SaturnSaravali': ('Saravali (Kalyana Varma)', 'Saturn in signs and aspected by planets'),
    '40UpagrahasParasara': ('Brihat Parashara Hora Shastra', 'Upagrahas in houses'),
    '41NakshtrasBrihatJataka': ('Brihat Jataka (Varahamihira)', 'Moon in each nakshatra'),
    '50ConjunctionsSaravali': ('Saravali (Kalyana Varma)', 'Conjunctions of two or more planets'),
}

def do_saravali9():
    yd = os.path.join(SRC, 'saravali9', 'yoga')
    for fn in sorted(os.listdir(yd)):
        if not fn.endswith('.json'): continue
        base = fn[:-5]
        book, chap = SV9_BOOK[base]
        d = ljson(os.path.join(yd, fn))
        for k, x in enumerate(d['configs']):
            ref = 'src/resources/yoga/%s #%d' % (fn, k + 1)
            try:
                js = ydl_to_js(x['rule'])
            except Exception as e:
                NOT_ENCODED.append(dict(src='SV9', ref=ref, reason='YDL not translatable: %s' % e)); continue
            fixnote = None
            md_ = re.match(r'Durudhura Yoga caused by (\w+) and (\w+)$', x['description'].strip())
            if md_ and x['rule'].count('isRelativeHouseOccupiedBy') == 1:
                a_, b_ = PL.index(md_.group(1)), PL.index(md_.group(2))
                js = '((c.hf(%d,1)===2 && c.hf(%d,1)===12) || (c.hf(%d,1)===12 && c.hf(%d,1)===2))' % (a_, b_, a_, b_)
                fixnote = ('Source defect corrected: the saravali9 YDL for this rule only tests "either planet in the 2nd from the Moon", '
                           'which is Sunapha, not Durudhura. Re-encoded from the rule name and text (one planet in the 2nd and the other in the 12th from the Moon), '
                           'the definition saravali9 itself uses for Durudhura (rule #3 of the same file).')
            bk = book
            if x.get('source') and x['source'] not in book: bk = '%s (file says: %s)' % (book, x['source'])
            r = add('SV9', ref, bk, x['description'], 'YDL: ' + re.sub(r'\s+', ' ', x['rule']).strip(), x['effect'], 'n', js,
                    extra=dict(chap=chap, grp=x.get('group') or chap))
            if r is not None and x.get('highervargas') is False: r['vp'] = 0
            if r is not None and fixnote: r['note'] = fixnote; FIXED.append(dict(id=r['id'], ref=ref, note=fixnote))
    dd = os.path.join(SRC, 'saravali9', 'dasa')
    for fn in sorted(os.listdir(dd)):
        if not fn.endswith('.json'): continue
        d = ljson(os.path.join(dd, fn))
        for k, x in enumerate(d['configs']):
            ref = 'src/resources/dasa/%s #%d' % (fn, k + 1)
            md = PL.index(x['lord']); ad = PL.index(x['sublord']) if x.get('sublord') else None
            book = {'Hora Shastra': 'Brihat Parashara Hora Shastra', 'Jataka Parijata': 'Jataka Parijata (ch. 18)',
                    'Phala Deepika': 'Phala Deepika (Mantreswara)'}.get(x.get('source'), x.get('source') or '')
            name = '%s Mahadasha' % PL[md] + (', %s Antardasha' % PL[ad] if ad is not None else '')
            add('SV9', ref, book, name, 'Vimshottari: %s' % name, x['effect'], 'd',
                extra=dict(md=md, ad=ad, lvl='ad' if ad is not None else 'md', dexpr=None,
                           note='The text itself states further conditions (sign, house, association) that refine the result; they are quoted, not evaluated.'))

# ===================================================== 2. VedAstro
def va_events(fn):
    s = open(os.path.join(SRC, 'vedastro', fn), encoding='utf-8-sig').read()
    out = []
    for e in re.findall(r'<Event>(.*?)</Event>', s, re.S):
        g = lambda tag: (re.search(r'<%s>(.*?)</%s>' % (tag, tag), e, re.S) or [None, ''])[1]
        out.append(dict(name=g('Name').strip(), nature=g('Nature').strip(), desc=clean(g('Description')),
                        cond=clean(g('ConditionDescription')), tag=g('Tag').strip(),
                        summ=re.findall(r'<(Mind|Body|Money)>(\w+)</\1>', e)))
    return out

VA_TONE = {'Good': 'g', 'Bad': 'b', 'Neutral': 'm'}
BEN_N = '[3,4,5]'            # natural benefics used by B.V. Raman's yoga definitions: Mercury, Jupiter, Venus
MAL_N = '[0,2,6,7,8]'        # natural malefics: Sun, Mars, Saturn, Rahu, Ketu
KEN = '[1,4,7,10]'
TRI = '[1,5,9]'
KT = '[1,4,7,10,5,9]'
VA_NAMED = {
    'GajakesariYoga': 'KEN.includes(c.hf(4,1))',
    'SunaphaYoga': 'c.rel0(1,1,[2,3,4,5,6])',
    'AnaphaYoga': 'c.rel0(1,11,[2,3,4,5,6])',
    'DhurdhuraYoga': 'c.rel0(1,1,[2,3,4,5,6]) && c.rel0(1,11,[2,3,4,5,6])',
    'KemadrumaYoga': '!c.rel0(1,1,[2,3,4,5,6]) && !c.rel0(1,11,[2,3,4,5,6])',
    'ChandraMangalaYoga': 'c.s[2]===c.s[1]',
    'ChatussagaraYoga': 'KEN.every(h=>c.cnt(h)>0)',
    'VasumathiYoga': 'BEN.every(p=>[3,6,10,11].includes(c.h(p))) || BEN.every(p=>[3,6,10,11].includes(c.hf(p,1)))',
    'RajalakshanaYoga': '[4,5,3,1].every(p=>KEN.includes(c.h(p)))',
    'SakataYoga': '[6,8,12].includes(c.hf(1,4))',
    'AmalaYoga': 'BEN.some(p=>c.h(p)===10 || c.hf(p,1)===10)',
    'VesiYoga': 'c.rel0(0,1,[2,3,4,5,6])',
    'VasiYoga': 'c.rel0(0,11,[2,3,4,5,6])',
    'ObhayachariYoga': 'c.rel0(0,1,[2,3,4,5,6]) && c.rel0(0,11,[2,3,4,5,6])',
    'HamsaYoga': 'KEN.includes(c.h(4)) && (c.own(4)||c.ex(4))',
    'MalavyaYoga': 'KEN.includes(c.h(5)) && (c.own(5)||c.ex(5))',
    'SasaYoga': 'KEN.includes(c.h(6)) && (c.own(6)||c.ex(6))',
    'RuchakaYoga': 'KEN.includes(c.h(2)) && (c.own(2)||c.ex(2))',
    'BhadraYoga': 'KEN.includes(c.h(3)) && (c.own(3)||c.ex(3))',
    'BudhaAdityaYoga': 'c.s[3]===c.s[0]',
    'MahabhagyaYogaMale': 'c.male() && c.day() && [0,1,9].every(p=>c.s[p]%2===0)',
    'MahabhagyaYogaFemale': 'c.female() && !c.day() && [0,1,9].every(p=>c.s[p]%2===1)',
    'ChapaYoga': 'c.ex(c.L(1)) && c.h(c.L(4))===10 && c.h(c.L(10))===4',
    'SreenathaYoga': 'c.ex(c.L(7)) && c.h(c.L(7))===10 && c.s[c.L(10)]===c.s[c.L(9)]',
    'GauriYoga': 'c.v9s(c.L(10))!=null && c.h(c.SL(c.v9s(c.L(10))))===10 && c.ex(c.SL(c.v9s(c.L(10)))) && c.s[c.SL(c.v9s(c.L(10)))]===c.s[c.L(1)]',
    'VanchanaChoraBheethiYoga': '(MAL.some(p=>c.h(p)===1) && TRI.includes(c.h(15))) || [6,7,8].some(p=>c.s[p]===c.s[c.L(1)] && p!==c.L(1))',
}
for k, v in list(VA_NAMED.items()):
    VA_NAMED[k] = v.replace('KEN', KEN).replace('BEN', BEN_N).replace('MAL', MAL_N).replace('TRI', TRI)
VA_NAMED_NOTE = {
    'SunaphaYoga': 'Planets counted: Mars, Mercury, Jupiter, Venus, Saturn (Sun and the nodes excluded, as in Saravali).',
    'AnaphaYoga': 'Planets counted: Mars, Mercury, Jupiter, Venus, Saturn (Sun and the nodes excluded, as in Saravali).',
    'DhurdhuraYoga': 'Planets counted: Mars, Mercury, Jupiter, Venus, Saturn.',
    'KemadrumaYoga': 'Planets counted: Mars, Mercury, Jupiter, Venus, Saturn. The cancellations are in the Web rules section (Kemadruma).',
    'ChatussagaraYoga': 'Planets counted: Sun to Saturn.',
    'VanchanaChoraBheethiYoga': 'Alternatives 1 and 3 are tested. Alternative 2 ("Gulika associated with lords of kendras and trikonas") is not tested because "associated" is not defined.',
    'MahabhagyaYogaMale': 'Day birth means born between sunrise and sunset, by the app\'s panchang.',
    'MahabhagyaYogaFemale': 'Night birth means born outside sunrise to sunset, by the app\'s panchang.',
}
MALIKA = ['Lagna', 'Dhana', 'Vikrama', 'Sukha', 'Putra', 'Satru', 'Kalatra', 'Randhra', 'Bhagya', 'Karma', 'Labha', 'Vyaya']
VA_AV = {      # Ashtakavarga yogas whose ConditionDescription is exact; bindus = the planet's own Bhinnashtakavarga
    'SunAshtakavargaYoga2': '[3,4].includes(c.bv(0)) && !c.ex(0) && !c.own(0)',
    'SunAshtakavargaYoga3': 'c.L(1)===0 && c.bv(0)>=6',
    'SunAshtakavargaYoga5': 'c.bv(0)>5 && KT.includes(c.h(0))',
    'SunAshtakavargaYoga6': 'KT.includes(c.h(0)) && c.fs(0) && [3,4,5].includes(c.bv(0))',
    'SunAshtakavargaYoga7': 'c.h(0)===9 && c.s[7]===c.s[0] && c.bv(0)===3',
    'SunAshtakavargaYoga8': 'c.h(0)===5 && c.bv(0)===3 && [1,2,6].every(p=>c.s[p]===c.s[0])',
    'SunAshtakavargaYoga9': 'c.h(0)===3 && [3,4].includes(c.bv(0)) && MAL.some(p=>p!==0 && c.h(p)===9)',
    'SunAshtakavargaYoga10': 'c.h(0)===6 && c.bv(0)===4 && c.asp(4,0)',
    'SunAshtakavargaYoga11': 'KT.includes(c.h(0)) && c.bv(0)>=5',
    'MoonAshtakavargaYoga1A': '[1,2,3].includes(c.bv(1))',
    'MoonAshtakavargaYoga1B': '[1,2,3].includes(c.bv(1)) && [2,3].includes([0,2,3,4,5,6].filter(p=>c.s[p]===c.s[1]).length)',
    'MoonAshtakavargaYoga2B': '[6,11].includes(c.h(1)) && c.bv(1)>6',
    'MoonAshtakavargaYoga4': 'KEN.includes(c.h(1)) && [7,8].includes(c.bv(1))',
    'MoonAshtakavargaYoga6': 'c.h(7)===2 && [7,8].includes(c.h(1)) && [1,2,3].includes(c.bv(1))',
    'MoonAshtakavargaYoga8': '[1,4,7,10,12].includes(c.h(1)) && [1,2,3].includes(c.bv(1)) && MAL.some(p=>c.h(p)===4)',
    'MoonAshtakavargaYoga9': '!c.wax() && c.h(1)===1 && c.bv(1)<=3',
    'MarsAshtakavargaYoga2': '(c.ex(2)||c.own(2)) && [9,4,10,1].includes(c.h(2)) && c.bv(2)===8',
    'MarsAshtakavargaYoga3': '[8,4,0,3,9].includes(c.s[9]) && c.h(2)===1 && c.bv(2)===4',
    'MarsAshtakavargaYoga4': 'c.bv(2)===8',
    'MarsAshtakavargaYoga5': 'c.bv(2)===8 && [1,10,2].includes(c.h(2))',
    'MarsAshtakavargaYoga6': 'c.bv(2)===8 && [1,10,2].includes(c.h(2)) && (c.ex(2)||c.own(2))',
    'MarsAshtakavargaYoga7': 'c.bv(2)>=4 && (c.h(2)===1 || [1,9,10].includes(c.hf(2,1))) && (c.own(2)||c.ex(2))',
    'MarsAshtakavargaYoga8': 'c.L(2)===2 && c.h(2)===6 && c.bv(2)===6',
    'MarsAshtakavargaYoga10A': 'c.bv(2)===6 && [6,8,12].includes(c.h(2)) && (c.deb(2)||c.comb(2)) && c.s[1]===c.s[2] && c.wax()',
    'MarsAshtakavargaYoga11': 'c.bv(2)===4 && [5,1,4,7,10].includes(c.h(2))',
    'MarsAshtakavargaYoga16': 'c.h(2)===3 && c.bv(2)>=5 && BEN.some(p=>c.s[p]===c.s[2] || c.asp(p,2))',
    'MarsAshtakavargaYoga19': 'c.h(2)===3 && c.bv(2)===3',
    'MarsAshtakavargaYoga22': 'KT.includes(c.h(2)) && [8,0,9].includes(c.s[2]) && c.bv(2)===4',
    'MarsAshtakavargaYoga23': 'c.bv(2)>=5 && (c.s[2]===c.s[6] || (c.asp(2,6) && c.asp(6,2)))',
    'MarsAshtakavargaYoga24': '[1,2,3].includes(c.bv(2)) && (c.s[3]===c.s[2] || c.asp(3,2))',
    'MarsAshtakavargaYoga25': 'c.bv(2)>=5 && (c.s[1]===c.s[2] || c.asp(1,2))',
    'MercuryAshtakavargaYoga3': '[1,2,3].includes(c.bv(3)) && [6,8].includes(c.h(3)) && ![4,5].some(p=>c.asp(p,3))',
    'MercuryAshtakavargaYoga4': '[1,2,3].includes(c.bv(3)) && [6,8,12].includes(c.h(3)) && c.s[5]===c.s[3]',
    'MercuryAshtakavargaYoga5': 'KT.includes(c.h(3)) && c.bv(3)===5 && [4,6].some(p=>c.s[p]===c.s[3] || c.asp(p,3))',
    'MercuryAshtakavargaYoga6': 'c.bv(3)===5 && [4,6].includes(c.hf(3,6)) && (c.h(4)===2 || c.asps(4,(c.s[9]+1)%12))',
    'MercuryAshtakavargaYoga7': 'c.bv(3)===5 && (c.s[4]===c.s[3] || c.s[2]===c.s[3] || c.asp(2,3))',
    'MercuryAshtakavargaYoga8': 'c.bvs(3,c.s[8])===3 && (c.h(8)===5 || c.s[8]===c.s[c.L(5)])',
    'MercuryAshtakavargaYoga9': 'c.bv(3)===4 && [0,7].includes(c.s[3]) && [1,6].includes(c.v9s(3)) && c.asp(4,3)',
    'MercuryAshtakavargaYoga12B': '[6,8,12].includes(c.h(c.SL(c.s[3])))',
}
for k, v in list(VA_AV.items()):
    VA_AV[k] = v.replace('KEN', KEN).replace('BEN', BEN_N).replace('MAL', MAL_N).replace('KT', KT)
VA_MISC = {
    'MarsVenusIn7th': 'c.h(2)===7 && c.h(5)===7',
    'MercuryOrJupiterIn7th': 'c.h(3)===7 || c.h(4)===7',
    'LeoLagna7thLordSaturnIn2': 'c.s[9]===4 && c.h(6)===2',
    'SaturnIn7thNotLagnaLord': 'c.h(6)===7 && c.L(1)!==6 && c.L(7)!==6',
    'MarsIn7thNoBenefics': 'c.h(2)===7 && !BEN.some(p=>c.s[p]===c.s[2] || c.asp(p,2))',
    'SunVenusIn5th7th9th': '[5,7,9].includes(c.h(0)) && [5,7,9].includes(c.h(5))',
    'Lord7And1Friends': 'c.L(1)!==c.L(7) && c.rel(c.L(1),c.L(7))===1 && c.rel(c.L(7),c.L(1))===1',
    'Lord7And1NotFriends': 'c.L(1)!==c.L(7) && c.rel(c.L(1),c.L(7))===-1 && c.rel(c.L(7),c.L(1))===-1',
    'SaturnIn7th': 'c.h(6)===7',
    'SaturnIn2WithVenus': 'c.h(6)===2 && c.asp(5,6)',
    'MoonMarsIn2WithSaturnAspect': 'c.h(1)===2 && c.h(2)===2 && c.asp(6,1)',
    'SunIn2WithNoSaturnAspect': 'c.h(0)===2 && !c.asp(6,0)',
    'MoonIn2WithMercuryAspect': 'c.h(1)===2 && c.asp(3,1)',
    'MercuryAndEvilIn2WithMoonAspect': 'c.h(3)===2 && [2,6,7,8,0].some(p=>c.h(p)===2) && c.asp(1,3)',
    'Lord2WithEvilInHouse': 'c.h(c.L(2))===2 && MAL.some(p=>p!==c.L(2) && (c.h(p)===2 || c.asp(p,c.L(2))))',
    'Lord2And3In6WithEvilPlanet': 'c.h(c.L(2))===6 && c.h(c.L(3))===6 && MAL.some(p=>p!==c.L(2) && p!==c.L(3) && (c.h(p)===6 || c.asp(p,c.L(2)) || c.asp(p,c.L(3))))',
    'MaleficIn11FromArudha': 'MAL.some(p=>c.ar()!=null && (c.s[p]-c.ar()+12)%12===10)',
    'BeneficIn11FromArudha': 'BEN.some(p=>c.ar()!=null && (c.s[p]-c.ar()+12)%12===10)',
    'AriesRisingWithEvilPlanet': 'c.s[9]===0 && c.s[6]===0 && c.s[1]===0',
    'GeminiRisingWithEvilPlanet': 'c.s[9]===2 && MAL.some(p=>c.s[p]===2)',
}
for k, v in list(VA_MISC.items()):
    VA_MISC[k] = v.replace('BEN', BEN_N).replace('MAL', MAL_N)
VA_MISC_NOTE = {
    'MercuryAndEvilIn2WithMoonAspect': 'Evil planets taken as Sun, Mars, Saturn, Rahu, Ketu.',
    'Lord2WithEvilInHouse': 'Evil planets taken as Sun, Mars, Saturn, Rahu, Ketu.',
    'MaleficIn11FromArudha': 'Arudha Lagna taken from the app (ch.arudha[0]).',
    'BeneficIn11FromArudha': 'Arudha Lagna taken from the app (ch.arudha[0]).',
    'AriesRisingWithEvilPlanet': 'The entry text names Saturn and the Moon in Aries; that is what is tested.',
    'SaturnIn2WithVenus': 'The name says "with Venus" and the text says "aspected by Venus". The text is tested.',
}

def va_tone(e):
    return VA_TONE.get(e['nature'])

def do_vedastro():
    for fn, ref0 in (('HoroscopeDataList.xml', 'Library/XMLData/HoroscopeDataList.xml'),
                     ('HoroscopeDataList-not-proved.xml', 'Library/XMLData/HoroscopeDataList-not-proved.xml')):
        notp = 'not-proved' in fn
        for e in va_events(fn):
            n, ref = e['name'], '%s : %s' % (ref0, e['name'])
            book = 'B.V. Raman (as compiled by VedAstro)' + (' - file marked "not proved" by VedAstro' if notp else '')
            expr, cond, note = None, e['cond'] or None, None
            m = re.fullmatch(r'(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)InHouse(\d+)', n)
            m2 = re.fullmatch(r'House(\d+)LordInHouse(\d+)', n) or re.fullmatch(r'Lord(\d+)InHouse(\d+)', n)
            m3 = re.fullmatch(r'(\w+?)Rising', n)
            m4 = re.fullmatch(r'(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn)In(%s)' % '|'.join(SG), n)
            m5 = re.fullmatch(r'(Dhuma|Vyatipaata|Parivesha|Indrachaapa|Upaketu|Yamaghantaka|Gulika|Maandi)InHouse(\d+)', n)
            m6 = re.fullmatch(r'House(\d+)In(%s)' % '|'.join(SG), n)
            m7 = re.fullmatch(r'MaandiGulikaWith(\w+)', n)
            m8 = re.fullmatch(r'(\w+)MalikaYoga', n)
            if m:
                p, h = PL.index(m.group(1)), int(m.group(2)); expr = 'c.h(%d)===%d' % (p, h)
                c0 = '%s in the %s house' % (m.group(1), ORD(h))
                if cond and cond.strip().rstrip('.').lower() != c0.lower():
                    expr = None      # the description adds a qualifier (afflicted / fortified / ...) that is not evaluated
                cond = c0
            elif m2:
                a, b = int(m2.group(1)), int(m2.group(2)); expr = 'c.h(c.L(%d))===%d' % (a, b)
                c0 = 'Lord of the %s house in the %s house' % (ORD(a), ORD(b))
                if cond and cond.strip().rstrip('.').lower() != c0.lower():
                    expr = None      # the description adds a qualifier (afflicted / fortified / ...) that is not evaluated
                cond = c0
            elif m3 and m3.group(1) in SG:
                expr = 'c.s[9]===%d' % SG.index(m3.group(1)); cond = '%s rising (Lagna in %s)' % (m3.group(1), m3.group(1))
            elif m4:
                expr = 'c.s[%d]===%d' % (PL.index(m4.group(1)), SG.index(m4.group(2))); cond = '%s in %s' % (m4.group(1), m4.group(2))
            elif m5:
                u = {'Vyatipaata': 'Vyatipata', 'Indrachaapa': 'Indrachapa', 'Maandi': 'Mandi'}.get(m5.group(1), m5.group(1))
                b, h = UPA[u], int(m5.group(2)); expr = 'c.h(%d)===%d' % (b, h); cond = '%s in the %s house' % (u, ORD(h))
            elif m6:
                h, sg = int(m6.group(1)), SG.index(m6.group(2)); expr = '(c.s[9]+%d)%%12===%d' % (h - 1, sg); cond = 'The %s house falls in %s' % (ORD(h), m6.group(2))
            elif m7 and m7.group(1) in PL:
                expr = '(c.s[15]===c.s[%d] || c.s[16]===c.s[%d])' % (PL.index(m7.group(1)), PL.index(m7.group(1)))
                cond = 'Mandi or Gulika in the same sign as %s' % m7.group(1)
                note = 'VedAstro names it "MaandiGulika"; the app computes Gulika and Mandi separately, and either one counts.'
            elif m8 and m8.group(1) in MALIKA:
                h0 = MALIKA.index(m8.group(1))
                expr = '[0,1,2,3,4,5,6].every(k=>c.cnt(((%d+k)%%12)+1)>=1)' % h0
                cond = 'All seven planets (Sun to Saturn) in seven consecutive houses starting from the %s house' % ORD(h0 + 1)
                note = 'The ConditionDescription in VedAstro\'s XML repeats "House 2" for several Malika entries; the house is taken from the yoga\'s name.'
            elif n in VA_NAMED:
                expr = VA_NAMED[n]; note = VA_NAMED_NOTE.get(n)
            elif n in VA_AV:
                expr = VA_AV[n]; note = 'Bindus = the planet\'s own Bhinnashtakavarga in the sign it occupies (app ch.av.bav).'
            elif n in VA_MISC:
                expr = VA_MISC[n]; note = VA_MISC_NOTE.get(n)
            if expr is None:
                NOT_ENCODED.append(dict(src='VA', ref=ref, reason='condition not exact (%s)' % (e['cond'][:120] or 'no ConditionDescription; name only')))
                continue
            dup = sum(1 for x in RULES if x['src'] == 'VA' and x['ref'] == ref)
            if dup:
                NOT_ENCODED.append(dict(src='VA', ref=ref, reason='duplicate entry name in the XML'))
                continue
            add('VA', ref, book, re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', n), cond or n, e['desc'], 'n', expr, tone=va_tone(e),
                extra=dict(note=note) if note else None)
    # --------- events (time-based), with the calculators of Muhurtha.cs
    for e in va_events('EventDataList.xml'):
        n, ref, tag = e['name'], 'Library/XMLData/EventDataList.xml : %s' % e['name'], e['tag']
        book = 'B.V. Raman (as compiled by VedAstro)'
        if not e['desc']:
            NOT_ENCODED.append(dict(src='VA', ref=ref, reason='no description text in the XML (placeholder entry, tag %s)' % tag)); continue
        m = re.fullmatch(r'(\w+?)GocharaInHouse(\d+)', n)
        m2 = re.fullmatch(r'(\w+?)Transit(\d)Bindu', n)
        m3 = re.fullmatch(r'(%s)(\w+?)PD1' % '|'.join(SG), n)
        m4 = re.fullmatch(r'(\w+?)(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)PD2', n)
        m5 = re.fullmatch(r'Tarabala(\w+?)(Strong|Middling|Weak)', n)
        tone = va_tone(e)
        if m and m.group(1) in PL:
            p, h = PL.index(m.group(1)), int(m.group(2))
            extra = dict(pl=[p], gp=p, gh=h)
            if e['summ']: extra['summ'] = {k: v for k, v in e['summ']}
            add('VA', ref, book, '%s transiting the %s house from the Moon' % (PL[p], ORD(h)),
                'Gochara: %s in the %s sign from the natal Moon (Calculate.IsGocharaOccurring)' % (PL[p], ORD(h)), e['desc'], 'g', tone=tone, extra=extra)
        elif m2 and m2.group(1) in PL:
            p, b = PL.index(m2.group(1)), int(m2.group(2))
            add('VA', ref, book, '%s transiting a sign with %d bindus' % (PL[p], b),
                'Ashtakavarga gochara: %s transits a sign holding %d bindus in its own Bhinnashtakavarga (Calculate.IsPlanetGocharaBindu)' % (PL[p], b),
                e['desc'], 'b', tone=tone, extra=dict(pl=[p], bp=p, bn=b))
        elif m3 and m3.group(2) in PL:
            sg, p = SG.index(m3.group(1)), PL.index(m3.group(2))
            add('VA', ref, book, '%s Mahadasha, %s natally in %s' % (PL[p], PL[p], SG[sg]),
                '%s natally in %s, and the %s Mahadasha running (Muhurtha.cs %s)' % (PL[p], SG[sg], PL[p], n), e['desc'], 'd',
                tone=tone, extra=dict(md=p, ad=None, lvl='md', pre=fx('c.s[%d]===%d' % (p, sg)), pl=[p]))
        elif m4 and m4.group(1) in PL:
            a, b = PL.index(m4.group(1)), PL.index(m4.group(2))
            add('VA', ref, book, '%s Mahadasha, %s Antardasha' % (PL[a], PL[b]), 'Vimshottari %s-%s (Muhurtha.cs %s)' % (PL[a], PL[b], n),
                e['desc'], 'd', tone=tone, extra=dict(md=a, ad=b, lvl='ad', pl=[a, b]))
        elif m5:
            names = ['Janma', 'Sampat', 'Vipat', 'Kshema', 'Pratyak', 'Sadhana', 'Naidhana', 'Mitra', 'ParamaMitra']
            if m5.group(1) not in names:
                NOT_ENCODED.append(dict(src='VA', ref=ref, reason='unknown tara name')); continue
            tn, cy = names.index(m5.group(1)) + 1, ['Strong', 'Middling', 'Weak'].index(m5.group(2)) + 1
            add('VA', ref, book, 'Tarabala: %s tara (%s, cycle %d)' % (m5.group(1), m5.group(2), cy),
                'The Moon\'s nakshatra on the day, counted from the birth nakshatra, is tara %d (%s) in cycle %d (Calculate.Tarabala)' % (tn, m5.group(1), cy),
                e['desc'], 't', tone=tone, extra=dict(tn=tn, cy=cy, pl=[1]))
        elif tag == 'DasaSpecialRules' and n in VA_DASA_SPECIAL:
            dexpr, cond = VA_DASA_SPECIAL[n]
            add('VA', ref, book, re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', n), cond + ' (Muhurtha.cs %s)' % n, e['desc'], 'd', tone=tone,
                extra=dict(md=None, ad=None, lvl='ad' if 'A' in re.sub(r'c\.\w+', '', dexpr) else 'md', dx=fx(dexpr)))
        else:
            NOT_ENCODED.append(dict(src='VA', ref=ref, reason='electional/muhurtha or unimplemented calculator (tag %s)' % tag))

# M = mahadasha lord, A = antardasha lord, N = mahadasha count from birth (1 = dasa running at birth)
VA_DASA_SPECIAL = {
    'Lord6And8Dasa': ('M===c.L(6) || M===c.L(8)', 'Mahadasha of the lord of the 6th or the 8th'),
    'Lord5And9Dasa': ('M===c.L(5) || M===c.L(9)', 'Mahadasha of the lord of the 5th or the 9th'),
    'Lord5And9DasaBhukti': ('(M===c.L(5) && A===c.L(9)) || (M===c.L(9) && A===c.L(5))', 'Antardasha of the 5th lord in the Mahadasha of the 9th lord, or vice versa'),
    'Lord2Dasa': ('M===c.L(2)', 'Mahadasha of the lord of the 2nd'),
    'Lord3Dasa': ('M===c.L(3)', 'Mahadasha of the lord of the 3rd'),
    'LagnaLordDasa': ('M===c.L(1)', 'Mahadasha of the lord of the Lagna (the calculator does not test "Lagna powerful")'),
    'Saturn4thDasa': ('M===6 && N===4', 'Saturn Mahadasha when it is the 4th dasa of life'),
    'Jupiter6thDasa': ('M===4 && N===6', 'Jupiter Mahadasha when it is the 6th dasa of life'),
    'SunWithLord9Or10Dasa': ('M===0 && (c.own(0) || c.s[0]===c.s[c.L(9)] || c.s[0]===c.s[c.L(10)])', 'Sun Mahadasha, Sun in own sign or with the lord of the 9th or 10th'),
    'SunWithLord5Dasa': ('M===0 && c.s[0]===c.s[c.L(5)]', 'Sun Mahadasha, Sun with the lord of the 5th'),
    'SunWithLord2Dasa': ('M===0 && c.s[0]===c.s[c.L(2)]', 'Sun Mahadasha, Sun with the lord of the 2nd'),
    'ExaltedSunDasa': ('M===0 && c.ex(0)', 'Sun Mahadasha, Sun exalted at birth'),
    'BhuktiDasaLordInBadHouses': ('[[6,8],[8,6],[12,2],[2,12]].some(x=>c.hf(A,M)===x[0])', 'Antardasha lord in the 6th/8th or 12th/2nd from the Mahadasha lord'),
}

# ===================================================== 3. VedicJyotish
NAK_VJ = ['Aswini', 'Bharani', 'Krittika', 'Rohini', 'Mrigashira', 'Ardra', 'Punarvasu', 'Pushya', 'Ashlesha', 'Magha',
          'PurvaPhalguni', 'UttaraPhalguni', 'Hasta', 'Chitra', 'Swati', 'Vishakha', 'Anuradha', 'Jyeshtha', 'Mula',
          'PurvaShadha', 'UttaraShadha', 'Sravana', 'Dhanishta', 'Shatabhisha', 'PurvaBhadra', 'UttaraBhadra', 'Revati']
def do_vedicjyotish():
    base = os.path.join(SRC, 'vedicjyotish')
    bh = ljson(os.path.join(base, 'bhrigu_samhita_planet_rasi_house.json'))
    for asg, pm in bh.items():
        for pn, hm in pm.items():
            for h, v in hm.items():
                a, p, hh = SG.index(asg), PL.index(pn), int(h)
                add('VJ', 'phal/bhrigu_samhita_planet_rasi_house.json [%s][%s][%s]' % (asg, pn, h), 'Bhrigu Samhita (as published by VedicJyotish)',
                    '%s Lagna, %s in the %s house' % (asg, pn, ORD(hh)), '%s ascendant, %s in the %s house (in %s)' % (asg, pn, ORD(hh), SG[(a + hh - 1) % 12]),
                    v.get('english', ''), 'n', 'c.s[9]===%d && c.h(%d)===%d' % (a, p, hh), hi=v.get('hindi'))
    # re-published tables: merge word-for-word copies with saravali9, encode the rest by their key
    def table(fn, book, mk):
        d = ljson(os.path.join(base, fn))
        for k1, v1 in d.items():
            if isinstance(v1, dict) and 'english' in v1:
                mk(fn, book, (k1,), v1)
                continue
            for k2, v2 in v1.items():
                if isinstance(v2, dict) and 'english' not in v2:
                    for k3, v3 in v2.items():
                        mk(fn, book, (k1, k2, k3), v3)
                else:
                    mk(fn, book, (k1, k2), v2)
    def generic(fn, book, keys, v, expr=None, cond=None, name=None):
        en = v.get('english', '') if isinstance(v, dict) else str(v)
        key = nrm(clean(en))
        ref = 'phal/%s %s' % (fn, ''.join('[%s]' % k for k in keys))
        if key in TEXTIDX:
            add('VJ', ref, book, name or '', cond or '', en, 'n', expr, hi=v.get('hindi') if isinstance(v, dict) else None)
            return
        if expr is None:
            NOT_ENCODED.append(dict(src='VJ', ref=ref, reason='not a word-for-word copy of a saravali9 text and the table key is not a complete condition'))
            return
        add('VJ', ref, book, name, cond, en, 'n', expr, hi=v.get('hindi') if isinstance(v, dict) else None)
    def lordship(fn, book, keys, v):
        a, b = int(keys[0]), int(keys[1])
        generic(fn, book, keys, v, 'c.h(c.L(%d))===%d' % (a, b), 'Lord of the %s house in the %s house' % (ORD(a), ORD(b)), 'Lord of %s in %s' % (ORD(a), ORD(b)))
    def upag(fn, book, keys, v):
        u, h = keys[0], int(keys[1])
        b = UPA.get(u)
        generic(fn, book, keys, v, 'c.h(%d)===%d' % (b, h) if b is not None else None, '%s in the %s house' % (u, ORD(h)), '%s in the %s house' % (u, ORD(h)))
    def planet_house(fn, book, keys, v):
        p, h = PL.index(keys[0]), int(keys[1])
        generic(fn, book, keys, v, 'c.h(%d)===%d' % (p, h), '%s in the %s house' % (keys[0], ORD(h)), '%s in the %s house' % (keys[0], ORD(h)))
    def planet_rasi(fn, book, keys, v):
        p = PL.index(keys[0]); s = SG.index(keys[1]) if keys[1] in SG else None
        generic(fn, book, keys, v, 'c.s[%d]===%d' % (p, s) if s is not None else None, '%s in %s' % (keys[0], keys[1]), '%s in %s' % (keys[0], keys[1]))
    def asc(fn, book, keys, v):
        generic(fn, book, keys, v, 'c.s[9]===%d' % SG.index(keys[0]), 'Lagna in %s' % keys[0], 'Ascendant in %s' % keys[0])
    def moon_nak(fn, book, keys, v):
        i = NAK_VJ.index(keys[0])
        generic(fn, book, keys, v, 'c.nk(1)===%d' % i, 'Moon in %s nakshatra' % keys[0], 'Moon in %s' % keys[0])
    def aspect(fn, book, keys, v):
        generic(fn, book, keys, v)
    def dasha(fn, book, keys, v):
        generic(fn, book, keys, v)
    for fn, book, mk in (('bphs_lordship.json', 'Brihat Parashara Hora Shastra (as published by VedicJyotish)', lordship),
                         ('bphs_upagraha.json', 'Brihat Parashara Hora Shastra (as published by VedicJyotish)', upag),
                         ('phala_deepika_planet_house.json', 'Phala Deepika (as published by VedicJyotish)', planet_house),
                         ('saravali_house_position.json', 'Saravali (as published by VedicJyotish)', planet_house),
                         ('saravali_rasi_position.json', 'Saravali (as published by VedicJyotish)', planet_rasi),
                         ('phala_deepika_ascendant.json', 'Phala Deepika (as published by VedicJyotish)', asc),
                         ('brihat_jataka_moon_nakshatra.json', 'Brihat Jataka (as published by VedicJyotish)', moon_nak),
                         ('saravali_aspect.json', 'Saravali (as published by VedicJyotish)', aspect)):
        table(fn, book, mk)
    # dasha tables: {lord: {source: text}} and {md: {ad: {source: text}}}
    md = ljson(os.path.join(base, 'maha_dasha_phal.json'))
    for lord, srcs in md.items():
        for s, v in srcs.items():
            en = v.get('english', '') if isinstance(v, dict) else v
            ref = 'phal/maha_dasha_phal.json [%s][%s]' % (lord, s)
            p = PL.index(lord)
            if nrm(clean(en)) in TEXTIDX:
                add('VJ', ref, s, '', '', en, 'd', hi=v.get('hindi') if isinstance(v, dict) else None, extra=dict(md=p, ad=None, lvl='md')); continue
            add('VJ', ref, '%s (as published by VedicJyotish)' % s, '%s Mahadasha' % lord, 'Vimshottari: %s Mahadasha' % lord, en, 'd',
                hi=v.get('hindi') if isinstance(v, dict) else None, extra=dict(md=p, ad=None, lvl='md', pl=[p]))
    ad = ljson(os.path.join(base, 'antar_dasha_phal.json'))
    for m_, subs in ad.items():
        for a_, srcs in subs.items():
            for s, v in srcs.items():
                en = v.get('english', '') if isinstance(v, dict) else v
                ref = 'phal/antar_dasha_phal.json [%s][%s][%s]' % (m_, a_, s)
                p, q = PL.index(m_), PL.index(a_)
                if nrm(clean(en)) in TEXTIDX:
                    add('VJ', ref, s, '', '', en, 'd', hi=v.get('hindi') if isinstance(v, dict) else None, extra=dict(md=p, ad=q, lvl='ad')); continue
                add('VJ', ref, '%s (as published by VedicJyotish)' % s, '%s Mahadasha, %s Antardasha' % (m_, a_), 'Vimshottari %s-%s' % (m_, a_), en, 'd',
                    hi=v.get('hindi') if isinstance(v, dict) else None, extra=dict(md=p, ad=q, lvl='ad', pl=[p, q]))

# ===================================================== 4. PyJHora
def do_pyjhora():
    base = os.path.join(SRC, 'pyjhora', 'lang')
    d = ljson(os.path.join(base, 'prediction_msgs_en.json'))
    book = 'B.V. Raman, How to Judge a Horoscope (as shipped in PyJHora prediction_msgs_en.json)'
    for h, arr in d['planets_in_houses'].items():
        for p, t in enumerate(arr):
            add('PJ', 'jhora/lang/prediction_msgs_en.json planets_in_houses[%s][%d]' % (h, p), book, '%s in the %s house' % (PL[p], ORD(int(h))),
                '%s in the %s house from Lagna (general.py _get_planets_in_houses_prediction)' % (PL[p], ORD(int(h))), t, 'n', 'c.h(%d)===%d' % (p, int(h)))
    for h, arr in d['lord_of_a_house_joining_lord_of_another_house'].items():
        for k, t in enumerate(arr):
            a, b = int(h), k + 1
            add('PJ', 'jhora/lang/prediction_msgs_en.json lord_of_a_house_joining_lord_of_another_house[%s][%d]' % (h, k), book,
                'Lord of the %s in the %s house' % (ORD(a), ORD(b)),
                'Lord of the %s house occupies the %s house (general.py _get_lords_in_houses_prediction). The text also speaks of joining the %s lord.' % (ORD(a), ORD(b), ORD(b)),
                t, 'n', 'c.h(c.L(%d))===%d' % (a, b))
    for s in ('1', '2'):
        jr = d['janma_raasi_' + s]
        src = jr.get('source', '').replace('Source: ', '')
        for sg in range(12):
            for k, t in jr[str(sg + 1)].items():
                add('PJ', 'jhora/lang/prediction_msgs_en.json janma_raasi_%s[%d][%s]' % (s, sg + 1, k), '%s (as shipped in PyJHora)' % src,
                    'Moon sign %s: %s' % (SG[sg], k), 'Janma rasi (Moon sign) %s (general.py _get_general_lagna_rasi_prediction)' % SG[sg], t, 'n',
                    'c.s[1]===%d' % sg)
    dp = ljson(os.path.join(base, 'dasha_predictions_en.json'))
    bk = 'B.V. Raman, How to Judge a Horoscope (as shipped in PyJHora dasha_predictions_en.json)'
    for lord, v in dp.items():
        p = int(lord)
        for sg, t in enumerate(v['predictions']):
            add('PJ', 'jhora/lang/dasha_predictions_en.json [%s].predictions[%d]' % (lord, sg), bk, '%s Mahadasha, %s natally in %s' % (PL[p], PL[p], SG[sg]),
                'The %s Mahadasha, with %s in %s at birth (dasha_prediction.py: predictions[n], n = natal sign of the Maha lord)' % (PL[p], PL[p], SG[sg]),
                t, 'd', extra=dict(md=p, ad=None, lvl='md', pre=fx('c.s[%d]===%d' % (p, sg)), pl=[p]))
        i0 = VIM_SEQ.index(p)
        for i, t in enumerate(v['bhuktis']):
            q = VIM_SEQ[(i0 + i) % 9]
            add('PJ', 'jhora/lang/dasha_predictions_en.json [%s].bhuktis[%d]' % (lord, i), bk, '%s Mahadasha, %s Antardasha' % (PL[p], PL[q]),
                'Vimshottari %s-%s (dasha_prediction.py: bhuktis[i] in Vimsottari order from the Maha lord)' % (PL[p], PL[q]), t, 'd',
                extra=dict(md=p, ad=q, lvl='ad', pl=[p, q]))

# ===================================================== 5. NakshatraVerse
NV_GROUP = None   # backend/rules/houses.json houseGroups (loaded in do_nakshatraverse)

def nv_cond(c):
    op = c['operator']
    P = lambda k='planet': PL.index(c[k]) if c[k] in PL else (9 if c[k] in ('Ascendant', 'Lagna') else None)
    houses = c.get('houses')
    if houses is None and 'houseGroup' in c:
        if c['houseGroup'] not in NV_GROUP: raise ValueError('unknown NakshatraVerse houseGroup %s' % c['houseGroup'])
        houses = NV_GROUP[c['houseGroup']]
    if op == 'not': return '!(' + nv_cond(c['condition']) + ')'
    if op == 'anyOf': return '(' + ' || '.join(nv_cond(x) for x in c['conditions']) + ')'
    if op == 'allOf': return '(' + ' && '.join(nv_cond(x) for x in c['conditions']) + ')'
    if op == 'houseIn': return '%s.includes(c.h(%d))' % (json.dumps(houses), P())
    if op == 'inOwnSign': return 'c.own(%d)' % P()
    if op == 'inExaltation': return 'c.ex(%d)' % P()
    if op == 'inDebilitation': return 'c.deb(%d)' % P()
    if op == 'signIn': return '%s.includes(c.s[%d])' % (json.dumps([SG.index(s) for s in c['signs']]), P())
    if op == 'sameHouse': return 'c.s[%d]===c.s[%d]' % (P('planetA'), P('planetB'))
    if op == 'houseDistanceFromIn':
        return '%s.includes(c.hf(%d,%d))' % (json.dumps(houses or c.get('distances')), P(), P('fromPlanet' if 'fromPlanet' in c else 'from'))
    if op == 'mutualSignExchange':
        a, b = P('planetA'), P('planetB')
        return '(c.SL(c.s[%d])===%d && c.SL(c.s[%d])===%d)' % (a, b, b, a)
    if op == 'conjunctAll':
        ps = [PL.index(x) for x in c['planets']]
        return '(' + ' && '.join('c.s[%d]===c.s[%d]' % (ps[0], q) for q in ps[1:]) + ')'
    if op == 'dispositorInHouseGroup':
        return '%s.includes(c.h(c.SL(c.s[%d])))' % (json.dumps(houses), P())
    if op == 'houseLordInHouses':
        # ruleEngine.js: allowed.includes(lordHouse) && lordHouse !== condition.house
        return '(%s.includes(c.h(c.L(%d))) && c.h(c.L(%d))!==%d)' % (json.dumps(houses), int(c['house']), int(c['house']), int(c['house']))
    raise ValueError('unknown NakshatraVerse operator %s (%s)' % (op, json.dumps(c)[:160]))

def do_nakshatraverse():
    global NV_GROUP
    base = os.path.join(SRC, 'nakshatraverse')
    NV_GROUP = ljson(os.path.join(base, 'houses.json'))['houseGroups']
    for fn in ('yogasAdvanced.json', 'doshasAdvanced.json'):
        d = ljson(os.path.join(base, fn))
        for r in d['rules']:
            ref = 'backend/rules/%s : %s' % (fn, r['id'])
            try:
                expr = ' && '.join(nv_cond(c) for c in r['conditions'])
            except Exception as e:
                NOT_ENCODED.append(dict(src='NV', ref=ref, reason=str(e)[:200])); continue
            add('NV', ref, 'NakshatraVerse rule set (modern summary)', r['name'], 'Rule JSON: ' + json.dumps(r['conditions']),
                re.sub(r'\{[A-Za-z_]+\}', '(see chart)', r['detailTemplate']), 'n', expr)
    t = ljson(os.path.join(base, 'transitEffects.json'))
    for pn, hm in t['effects'].items():
        p = PL.index(pn)
        for h, txt in hm.items():
            add('NV', 'backend/rules/transitEffects.json effects[%s][%s]' % (pn, h), 'NakshatraVerse transit notes (modern summary)',
                '%s transiting the %s house from the Moon' % (pn, ORD(int(h))), 'Gochara: %s in the %s sign from the natal Moon' % (pn, ORD(int(h))),
                txt, 'g', extra=dict(pl=[p], gp=p, gh=int(h)))

def do_astroskill():
    d = ljson(os.path.join(SRC, 'astroskill', 'gochar_narrative_data.json'))
    nm = {'Shani': 6, 'Guru': 4, 'Rahu': 7}
    for k, hm in d['house_lines'].items():
        p = nm[k]
        for h, v in hm.items():
            add('AS', 'astro/data/gochar_narrative_data.json house_lines[%s][%s]' % (k, h), 'astro-skill gochar notes (modern one-liners)',
                '%s transiting the %s house from the Moon' % (PL[p], ORD(int(h))), 'Gochara: %s in the %s sign from the natal Moon' % (PL[p], ORD(int(h))),
                v.get('en', ''), 'g', hi=v.get('hi'), extra=dict(pl=[p], gp=p, gh=int(h)))

def do_ndastro():
    d = ljson(os.path.join(SRC, 'ndastro', 'tarabala.json'))
    for t in d['tarabalas']:
        tn = int(t['taraNumber'])
        eff = t.get('effects') or t.get('description') or ''
        if isinstance(eff, list): eff = '; '.join(map(str, eff))
        if isinstance(eff, dict): eff = '; '.join('%s: %s' % (k, v) for k, v in eff.items())
        text = '%s. %s' % (t.get('description', ''), eff if eff != t.get('description') else '')
        nat = (t.get('nature') or '').lower()
        tone = 'g' if re.search(r'auspicious|favou?rable|good|benefic', nat) and not re.search(r'in|un', nat[:2]) else ('b' if re.search(r'inauspicious|unfavou?rable|bad|malefic', nat) else None)
        add('ND', 'ndastro_api/resources/data/tarabala.json tarabalas[%d]' % (tn - 1), 'ndastro-api tarabala reference (modern summary)',
            'Tarabala: %s (tara %d)' % (t.get('name'), tn), 'The Moon\'s nakshatra on the day is the %s tara from the birth nakshatra (any cycle)' % ORD(tn),
            text, 't', tone=tone, extra=dict(tn=tn, cy=0, pl=[1]))

# ------------------------------------------------------------------ main
FETCH = [
    # (local dir, repo, commit, [(repo path, local name)])
    ('saravali9', 'saravali/saravali9', '61ecef30c5419514023fedbd88876e894f3c0eb0',
     [('LICENSE', 'LICENSE')] + [('src/resources/yoga/%s.json' % b, 'yoga/%s.json' % b) for b in SV9_BOOK] +
     [('src/resources/dasa/%s.json' % b, 'dasa/%s.json' % b) for b in (
         'BphsVimsottariMahadasas', 'BphsVimsottariSun', 'BphsVimsottariMoon', 'BphsVimsottariMars', 'BphsVimsottariRahu',
         'BphsVimsottariJupiter', 'BphsVimsottariSaturn', 'BphsVimsottariMercury', 'BphsVimsottariKetu', 'BphsVimsottariVenus',
         'JatakaParijataCh18', 'PhalaDeepikaVimsottariAntardasas')]),
    ('vedastro', 'VedAstro/VedAstro', '4d14da8ae07560d5a4d8ba95ea6f5f5cf997e298',
     [('LICENSE.md', 'LICENSE')] + [('Library/XMLData/%s' % f, f) for f in ('HoroscopeDataList.xml', 'HoroscopeDataList-not-proved.xml', 'EventDataList.xml')]),
    ('vedicjyotish', 'PtPrashantTripathi/VedicJyotish', 'e700a290dc7a07b85035c24d843352cb30eea306',
     [('LICENSE', 'LICENSE')] + [('public/assets/database/phal/%s.json' % f, '%s.json' % f) for f in (
         'antar_dasha_phal', 'bhrigu_samhita_planet_rasi_house', 'bphs_lordship', 'bphs_upagraha', 'brihat_jataka_moon_nakshatra',
         'maha_dasha_phal', 'phala_deepika_ascendant', 'phala_deepika_planet_house', 'saravali_aspect', 'saravali_house_position',
         'saravali_rasi_position')]),
    ('nakshatraverse', 'vivek-kumar-kandu/NakshatraVerse', '6433bf9904672c0ce50cb3113043033fb262ab21',
     [('LICENSE', 'LICENSE')] + [('backend/rules/%s.json' % f, '%s.json' % f) for f in ('yogasAdvanced', 'doshasAdvanced', 'transitEffects', 'houses')]),
    ('astroskill', 'adityarya24/astro-skill', '1dd22ebcf95775dd060f4fba924909db5905921a',
     [('LICENSE', 'LICENSE'), ('astro/data/gochar_narrative_data.json', 'gochar_narrative_data.json')]),
    ('ndastro', 'dhuruvah-apps/ndastro-api', 'a0a7d5a95210daf65a90cdb493f33280ee661843',
     [('LICENSE', 'LICENSE'), ('ndastro_api/resources/data/tarabala.json', 'tarabala.json')]),
]
PYJHORA_WHEEL = ('PyJHora', '5.0.6')

def fetch():
    """Download the raw inputs from their pinned commits into kb_work/web_bulk/src (needs the gh CLI and network;
    PyJHora comes from its PyPI wheel). The texts are not committed to the public repository - see the report."""
    import subprocess, zipfile, glob, tempfile
    prov = {}
    for local, repo, commit, files in FETCH:
        for rp, ln in files:
            dst = os.path.join(SRC, local, ln)
            if os.path.exists(dst): continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            b = subprocess.run(['gh', 'api', '-H', 'Accept: application/vnd.github.raw', 'repos/%s/contents/%s?ref=%s' % (repo, rp, commit)],
                               capture_output=True, check=True).stdout
            open(dst, 'wb').write(b)
        prov[local] = dict(repo=repo, commit=commit)
    lang = os.path.join(SRC, 'pyjhora', 'lang')
    if not os.path.exists(os.path.join(lang, 'prediction_msgs_en.json')):
        tmp = tempfile.mkdtemp()
        subprocess.run([sys.executable, '-m', 'pip', 'download', '--no-deps', '--only-binary=:all:', '-d', tmp,
                        '%s==%s' % PYJHORA_WHEEL], check=True)
        whl = glob.glob(os.path.join(tmp, '*.whl'))[0]
        with zipfile.ZipFile(whl) as z:
            for n in z.namelist():
                if n.startswith('jhora/lang/') and n.endswith('.json'):
                    os.makedirs(lang, exist_ok=True)
                    open(os.path.join(lang, os.path.basename(n)), 'wb').write(z.read(n))
    prov['pyjhora'] = dict(pypi='%s %s' % PYJHORA_WHEEL)
    pp = os.path.join(SRC, 'provenance.json')
    if not os.path.exists(pp):
        json.dump(prov, open(pp, 'w'), indent=1)
    print('inputs ready in', SRC)
    return prov

def main():
    if '--fetch' in sys.argv: fetch()
    if not os.path.isdir(SRC):
        sys.exit('missing %s - run the fetch commands from the report first' % SRC)
    prov = ljson(os.path.join(SRC, 'provenance.json'))
    do_saravali9(); do_vedastro(); do_vedicjyotish(); do_pyjhora(); do_nakshatraverse(); do_astroskill(); do_ndastro()
    srcs = OrderedDict()
    for k, v in SOURCES.items():
        pk = {'SV9': 'saravali9', 'VA': 'vedastro', 'VJ': 'vedicjyotish', 'PJ': 'pyjhora', 'NV': 'nakshatraverse', 'AS': 'astroskill', 'ND': 'ndastro'}[k]
        srcs[k] = dict(v, commit=prov.get(pk, {}).get('commit') or prov.get(pk, {}).get('pypi'), retrieved='2026-12-03')
    by_src = Counter(r['src'] for r in RULES)
    by_kind = Counter(r['kind'] for r in RULES)
    copies = Counter(m['copy_src'] for m in MERGED)
    conds_natal = len({r['f'] for r in RULES if 'f' in r})
    stats = OrderedDict(
        rules_total=len(RULES), distinct_natal_conditions=conds_natal, compiled_condition_functions=len(FX),
        by_source=dict(by_src), by_kind=dict(by_kind),
        merged_copies_total=len(MERGED), merged_copies_by_source=dict(copies),
        texts_total_including_merged_copies=len(RULES) + len(MERGED),
        with_hindi=sum(1 for r in RULES if r.get('hi')),
        not_encoded_total=len(NOT_ENCODED), not_encoded_by_source=dict(Counter(x['src'] for x in NOT_ENCODED)),
        not_encoded_reasons=dict(Counter(re.sub(r'\(.*', '', x['reason']).strip() for x in NOT_ENCODED)),
        excluded_sources=EXCLUDED_SOURCES)
    payload = OrderedDict(version=1, generated='2026-12-03', sources=srcs, rules=RULES, stats=stats)
    os.makedirs(OUT, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    fxs = ',\n'.join('(c,M,A,N)=>(%s)' % e for e in FX)
    js = ('/* GDWB payload - generated by knowledge-base/pipeline/web_bulk.py - do not edit by hand.\n'
          '   Rule texts belong to their sources; see sources[*].license. */\n'
          '(function(root){root.GDWB_DATA=%s;\nroot.GDWB_DATA.fx=[\n%s\n];})(typeof window!=="undefined"?window:globalThis);\n' % (body, fxs))
    open(os.path.join(OUT, 'web_bulk_data.js'), 'w', encoding='utf-8').write(js)
    # public index: every rule with its reference, condition and compiled test, WITHOUT the source texts
    # (web_bulk_data.js carries the texts and stays out of the public git history - see the report, "Licensing")
    idx = []
    for r in RULES:
        x = OrderedDict((k, r[k]) for k in ('id', 'src', 'ref', 'book', 'name', 'cond', 'kind', 'tone', 'tsrc', 'ar', 'pl', 'lh', 'vp',
                                            'md', 'ad', 'lvl', 'gp', 'gh', 'bp', 'bn', 'tn', 'cy', 'note', 'grp') if k in r)
        if 'f' in r: x['test'] = FX[r['f']]
        if 'pre' in r: x['pre'] = FX[r['pre']]
        if 'dx' in r: x['dx'] = FX[r['dx']]
        if r.get('also'): x['also'] = [dict(src=a['src'], ref=a['ref']) for a in r['also']]
        x['text_sha1'] = hashlib.sha1(r['text'].encode('utf-8')).hexdigest()[:12]
        x['has_hindi'] = bool(r.get('hi'))
        idx.append(x)
    open(os.path.join(OUT, 'web_bulk_index.json'), 'w', encoding='utf-8').write(
        json.dumps(dict(version=1, generated='2026-12-03', sources=srcs, rules=idx), ensure_ascii=False, indent=0))
    st = dict(stats, not_encoded=NOT_ENCODED, merged_copies=MERGED, source_defects_corrected=FIXED)
    open(os.path.join(OUT, 'web_bulk_stats.json'), 'w', encoding='utf-8').write(json.dumps(st, ensure_ascii=False, indent=1))
    sha = hashlib.sha1(js.encode('utf-8')).hexdigest()
    log = os.path.join(OUT, 'import_log.jsonl')
    prev = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    if not prev or prev[-1].get('sha1') != sha:
        with open(log, 'a') as f:
            f.write(json.dumps(dict(run=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), sha1=sha, rules=len(RULES), fx=len(FX),
                                    by_source=dict(by_src))) + '\n')
    print(json.dumps(dict(stats, excluded_sources=len(EXCLUDED_SOURCES)), indent=1))
    print('payload', os.path.getsize(os.path.join(OUT, 'web_bulk_data.js')), 'bytes sha1', sha)

if __name__ == '__main__':
    main()
