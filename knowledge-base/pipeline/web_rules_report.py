# Generates docs/WEB_RULES_REPORT.md from data/web_rules/web_rules.json, kb_work/tests/wr_dump.json (kb_work/tests/wr_dump.mjs) and kb_work/tests/gdwr_out.json.
import json
D=json.load(open('knowledge-base/data/web_rules/web_rules.json',encoding='utf-8'))
R=json.load(open('kb_work/tests/wr_dump.json',encoding='utf-8'))
T=json.load(open('kb_work/tests/gdwr_out.json',encoding='utf-8'))
st=D['stats']; S=D['sources']
def srcs(r):
    s=set()
    def w(o):
        if isinstance(o,dict):
            if 's' in o and 'q' in o: s.add(o['s'])
            for v in o.values(): w(v)
        elif isinstance(o,list):
            for v in o: w(v)
    w(r); return sorted(s,key=lambda x:int(x[1:]))
TIM={'WR-SADESATI':'Saturn transit windows + SAV/BAV + dasha','WR-DOUBLETRANSIT':'Jupiter+Saturn transit windows + dasha significators','WR-ANTAR':'every antardasha rated from the MD lord','WR-DUSDASHA':'MDs of 6/8/12 lords with placement','WR-KALASARPA':'Rahu/Ketu dashas + 18.6-yr nodal returns','WR-GURUCHANDAL':'Jupiter–Rahu / Rahu–Jupiter periods'}
rows=[]
for r in D['rules']:
    nc=len([c for c in r.get('cancel',[]) if c.get('apply',True)]); nf=len([c for c in r.get('cancel',[]) if not c.get('apply',True)])
    disp=sum(1 for c in r.get('cancel',[]) if len({v.get('e') for v in c['views'] if v.get('e') not in (None,'note')})>1)
    t=TIM.get(r['id'],'dashas of '+', '.join(str(x) for x in r['timing'].get('dasha',[])) if r['timing'].get('dasha') else '')
    pl={0:'Sun',1:'Moon',2:'Mars',3:'Mercury',4:'Jupiter',5:'Venus',6:'Saturn',7:'Rahu',8:'Ketu','X':'forming planet','Y':'partner planet'}
    if r['id'] not in TIM:
        t='dashas of '+', '.join((f"{x['lord']}th lord" if isinstance(x,dict) else pl.get(x,str(x))) for x in r['timing'].get('dasha',[]))
    rows.append(f"| {r['name']} | {r['kind']} | {len(r.get('variants',[]))} | {len(r.get('strength',[]))} | {nc}{' (+'+str(nf)+' not applied)' if nf else ''} | {disp} | {t} | {', '.join(srcs(r))} |")
kinds=st['source_kinds']
src_rows=[f"| {k} | {v['kind']} | {v['site']} | [{v['title']}]({v['url']}) | {v.get('date') or '—'} | {'✔' if k in D['verified']['sources'] else ''} |" for k,v in sorted(S.items(),key=lambda x:int(x[0][1:]))]
res=[]
for r in R['results']:
    if r['kind'] in ('transit','dasha'): continue
    g=r.get('grade'); gl=g['label'] if g else '—'
    canc='; '.join(f"{c[0]} → **{c[1]}** ({c[3]})" for c in r['cancelPresent']) or 'none present'
    d=r.get('dasha') or {}
    tim='; '.join(d.get('mds',[]))+ ((' · pairs: '+'; '.join(d['both'][:2])) if d.get('both') else '')
    vmap={'active':'Active','weakened':'Active — mitigated','cancelled':'Cancelled','disputed':'Cancellation disputed'}
    res.append(f"| {r['name']}{(' — '+r['label']) if r['label'] else ''} | {vmap.get(r['verdict'],r['verdict'])} | {gl} | {canc} | {tim.replace('..',' → ')} |")
sade=[x for x in R['results'] if x['id']=='WR-SADESATI'][0]['sade']
NM={'sade':'Sade Sati','kantaka':'Dhaiya — Kantaka (4th)','ashtama':'Dhaiya — Ashtama (8th)'}
SG=['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces']
sade_rows=[]
for w in sade:
    seen=[]
    for p in w['parts']:
        if p not in seen: seen.append(p)
    ORD={'1':'1st','2':'2nd','4':'4th','8':'8th','12':'12th'}
    parts=', '.join(f"{ORD[p.split('@')[0]]} from Moon in {SG[int(p.split('@')[1].split(' ')[0])]} (SAV {p.split('sav')[1].split(' ')[0]}, Saturn BAV {p.split('bav')[1]})" for p in seen)+(' — retrograde re-entries merged' if len(w['parts'])>len(seen) else '')
    sade_rows.append(f"| {NM[w['kind']]} | {w['s']} → {w['e']}{' **(now)**' if w['now'] else ''} | {parts} | {w['dasha']} |")
dt=[x for x in R['results'] if x['id']=='WR-DOUBLETRANSIT'][0]['dt']
dt_rows=[f"| {z.split(' ')[0].replace('..',' → ')} | Jupiter in {SG[int(z.split(' J')[1].split(' ')[0])]}, Saturn in {SG[int(z.split(' S')[1].split(' ')[0])]} | {'open: '+z.split('open:')[1] if 'open:' in z else 'not open'} |" for z in dt['lag'][:6]]
ant=[x for x in R['results'] if x['id']=='WR-ANTAR'][0]['antar']
ant_rows=[]
for m in ant:
    for a in m['ads']:
        p=a.split(' '); cat={'dus':'6/8/12 — difficult','maraka':'2/7 — maraka','best':'4/10 — best','-':'—'}[p[3]]
        ant_rows.append(f"| {m['md']} › {p[0]} | {p[1]} | {p[2].replace('rel','')} | {cat}{' (lessened)' if 'soft' in a else ''}{' **← now**' if 'NOW' in a else ''} |")
ch=T['checks']; inf=T['info']
md=f"""# Web-sourced astrology rules: achievement report

*MyFuture app, build `6ff9df0b` · migration 0006 · module `GDWR` · {D['retrieved']}*

## 1. What was asked

> Check the internet, social media and astrology books on websites, find the rules of astrology, adopt them
> in our tool, apply each rule and deliver results with the rule reference, strength, cancellations and
> delivery timeframes, in a separate section. After completing the task, generate a report of what you achieved.

## 2. What was delivered

| Deliverable | Where | State |
|---|---|---|
| Rule research | {st['sources_cited']} public sources: {kinds['web']} websites, {kinds['social']} social-media posts (X, Reddit), {kinds['document']} shared documents (Scribd uploads, course PDFs), {kinds['wiki']} wiki page; 1 more source rejected with its reason | done |
| Machine-checkable rule base | `knowledge-base/pipeline/web_rules.py` → `knowledge-base/data/web_rules/web_rules.json` | **{st['rules']} rules · {st['items']} conditions · {st['views']} quoted source excerpts** |
| Rules applied to the chart | `knowledge-base/app-integration/web_rules_module.js` (`window.GDWR`) | done |
| Separate section | Predictions tab → **"Web-sourced rules — applied to this chart"** (`s-webrules`), right after *Yogas and doshas*; also in the side rail, the Predictions chip bar, the summary page and the text report | done |
| For every result | rule reference (source, quoted excerpt, link) · strength · every cancellation tested · delivery timeframe | done |
| Integration | migration 0006: 6 anchored patches, rebuilt from the pristine original, reversible with `--revert` | done |
| Tests | `knowledge-base/tests/gdwr_test.mjs`: **{sum(ch.values())}/{len(ch)} checks pass**; all earlier suites still pass (see §7) | done |
| Documentation | README §1, §5e, §6, §7, §8; this report | done |

## 3. How the rules were found and adopted

1. **Search.** Rules were searched topic by topic: Mangal dosha, Kemadruma, Kala Sarpa, Gaja Kesari, Neecha Bhanga,
   Viparita, Parivartana, the conjunction doshas, Pitra, Shakata, Budha-Aditya, Gandanta, combustion, Graha Yuddha,
   Sade Sati / Dhaiya, double transit and dasha relationships. Each search covered articles, social posts and
   shared documents.
2. **Selection.** A rule was kept only when a page stated its formation precisely enough to compute.
   * Social posts were kept only when they named their source: an X post crediting N. S. Radhakrishnan (1973)
     for six Kemadruma cancellations; an X thread on Sade Sati by Moon sign; one Reddit thread on antardasha relations.
   * Rules that the sources themselves call folk or uncited (Mangal dosha ending at age 28, being born on a Tuesday)
     are stored and shown as notes, never applied.
3. **Encoding.** Each formation, variant, strength and cancellation item is a condition tree over the computed
   chart, with one or more *views*: (source, quoted excerpt, the effect that source gives the item).
   * When sources disagree, both views are kept. One may call an item a cancellation while another says it only weakens.
   * Vague words such as "strong" or "well placed" carry a stated reading (for example: own sign, moolatrikona or exaltation).
4. **Verification.** 8 sources ({', '.join(D['verified']['sources'])}) were re-fetched before integration, and every
   excerpt used from them was compared word for word with the live page. The Scribd document is served
   letter-substituted and was decoded for the check. Two excerpts were applied too widely and were corrected:
""" + '\n'.join('   * '+c for c in D['verified']['corrections']) + f"""
5. **Rejection.** S40 was rejected because it gives two contradictory gandanta zones. The reason is stored in the payload.

## 4. The rules adopted

Columns: variant definitions · strength conditions · cancellation conditions applied · items on which the sources disagree · timing basis · sources.

| Rule | Kind | Var. | Str. | Canc. | Disputed | Delivery timeframe from | Sources |
|---|---|---|---|---|---|---|---|
""" + '\n'.join(rows) + f"""

**How a verdict is reached.** A result is **Cancelled** only when a present cancellation item is called a
cancellation by every source quoted for it. When sources disagree on a present item, the result is
**Cancellation disputed**. When only weakening items are present, it is **Active — mitigated**.
Strength is never a summed score. It is shown only on the scales the sources give:
* Mangal reference count (Mild/Moderate/High) and house percentages;
* orb bands;
* combustion distance bands;
* distance from the gandanta junction;
* Kala Sarpa perfect/partial;
* otherwise a plain count of the source-listed conditions.

## 5. Results on the app's sample chart

Test chart used by all suites: 15 May 1990, 10:30 IST, New Delhi (Lahiri, whole-sign houses); Cancer Lagna, Moon in Sagittarius.
Results computed on {R['ref']}.

### 5.1 Yogas and doshas

| Result | Verdict | Strength | Cancellations present (source:effect) | Delivery timeframe |
|---|---|---|---|---|
""" + '\n'.join(res) + f"""

Checked and **not formed** in this chart: {', '.join(R['notFormed'])}.

Reading the table:
* **Mangal dosha** is formed: Mars is 8th from the Lagna and 12th from Venus, so 2 of 3 references (Moderate).
  * It is cancelled by the "Mars in Aquarius or Leo" exception, which S2 (Bhaktiras) lists as a cancellation. That lowers the grade one step to
    Mild, per S5's rule.
  * Jupiter's aspect on Mars and the Cancer Lagna are also present. On both, the sources disagree
    ("cancels" vs "weakens"), and the card shows both views.
* **Viparita (Harsha)**: Jupiter, the 6th lord, is in the 12th. It also owns the 9th. Aditya Sharma (S25) says that
  breaks the reversal; AstroSight (S27) and AstroMedha (S28) say it only weakens it. The result is disputed.
* **Shrapit** and **Pitra** are active in the running Rahu mahadasha.

### 5.2 Saturn: Sade Sati and Dhaiya (from the natal Moon, Sagittarius)

| Window | Dates | Signs, with SAV and Saturn BAV (S35: SAV < 28 harder; BAV ≥ 4 good) | Dasha at start |
|---|---|---|---|
""" + '\n'.join(sade_rows) + f"""

The previous Sade Sati ran from 2 Nov 2014 to 17 Jan 2023, matching the public dates for a Sagittarius Moon.
Saturn's retrograde steps out of the zone are kept as gaps inside one cycle.

### 5.3 Double transit on the 7th house (marriage timing filter, S61; 7th lord {dt['l7']})

| Window | Transit | Dasha also open? (significators: {', '.join(dt['sig'])}) |
|---|---|---|
""" + '\n'.join(dt_rows) + f"""

### 5.4 Antardasha quality (antardasha lord counted from the mahadasha lord; S53–S56)

| Period | Starts | House from MD lord | Rule |
|---|---|---|---|
""" + '\n'.join(ant_rows) + f"""

## 6. What the section looks like

Each result card has four parts, in the same card style as the existing yoga cards:
1. **Rule reference & formation**: the rule text, every source's quoted excerpt with link and date, and other
   sources' variant definitions, each marked ✓/✗ for the chart.
2. **Strength**: the source's own scale, plus each strengthening or intensifying condition marked ✓/✗ with its source.
3. **Cancellations**: every listed condition, marked present or not present. A present item says whether it
   *cancels (all sources agree)*, *weakens* or is *disputed*. Not-applied folk rules are shown separately.
4. **Delivery timeframe**: dasha windows (*running now* is marked), source-named period pairs, transit windows
   and the quoted timing rule.

There is a filter (all / active · mitigated · disputed / cancelled), a list of rules checked and not formed,
and the full source list. ✔ marks the re-verified sources.

## 7. Testing

| Suite | Result |
|---|---|
| `gdwr_test.mjs` (new) | **{sum(ch.values())}/{len(ch)}**. Independent re-implementation of 15 formations on 60 charts: {inf['formations_compared']} comparisons, **0 differences**. Verdict logic on {inf['verdicts_checked']} formed results: 0 errors; all four verdicts occur ({', '.join(f"{k} {v}" for k,v in inf['verdict_distribution'].items())}). Sade Sati and double-transit windows re-checked against the ephemeris. Antardasha table re-computed. 0 JS errors. |
| `gdpd_test.mjs` | 18/18 |
| `gdye_test.mjs` | 27/27 |
| `gdyt_test.mjs` | 14/14 |
| `app_regression.mjs` (original vs patched) | all checks true: no new errors, search not reduced, filters superset, multilingual equivalence |
| App's own `GDSelfTest` (50 tests) | 47/50, the same 3 failures as the unmodified original (they need computed CSS colours, `fetch` and layout, which jsdom lacks); run on the build just before the final one-excerpt data fix |

## 8. Limitations, stated exactly

* These are **practitioner rules from public web pages**, not verses from the books. They live in their own
  section and are not merged into the book-based knowledge base.
* Excerpts from 8 of the 67 sources were re-checked word for word before integration. The rest were captured
  while reading the pages during research.
* No astronomy was added. The engine does not expose ecliptic latitude, so Graha Yuddha's "northern planet wins"
  rule is reported as undetermined. The Venus rule and the lower-degree rule are shown instead, and the
  separation uses zodiacal longitude, which is approximate.
* Not encoded, with reasons stated in the payload:
  * two Kemadruma cancellations that are not defined precisely enough;
  * Saturn-nakshatra sub-windows inside Sade Sati;
  * mitigations given only by the rejected source.
* Kala Sarpa's twelve names are not shown, because the sources say the names are not uniformly attested.
  The direction naming is disputed between sources, and both views are shown.
* Statements about hardship are traditional claims quoted from the sources, not predictions.

## 9. Sources ({len(S)}; ✔ = excerpts re-checked)

| Id | Kind | Site | Title | Date | ✔ |
|---|---|---|---|---|---|
""" + '\n'.join(src_rows) + "\n\nRejected: " + '; '.join(f"{x['s']}: {x['reason']}" for x in D['rejected']) + "\n"
open('knowledge-base/docs/WEB_RULES_REPORT.md','w',encoding='utf-8').write(md)
print(len(md))
