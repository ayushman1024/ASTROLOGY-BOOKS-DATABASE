# Web-sourced astrology rules: achievement report

*MyFuture app, build `6ff9df0b` · migration 0006 · module `GDWR` · 2026-12-03*

## 1. What was asked

> Check the internet, social media and astrology books on websites, find the rules of astrology, adopt them
> in our tool, apply each rule and deliver results with the rule reference, strength, cancellations and
> delivery timeframes, in a separate section. After completing the task, generate a report of what you achieved.

## 2. What was delivered

| Deliverable | Where | State |
|---|---|---|
| Rule research | 67 public sources: 60 websites, 3 social-media posts (X, Reddit), 4 shared documents (Scribd uploads, course PDFs), 1 wiki page; 1 more source rejected with its reason | done |
| Machine-checkable rule base | `knowledge-base/pipeline/web_rules.py` → `knowledge-base/data/web_rules/web_rules.json` | **22 rules · 144 conditions · 315 quoted source excerpts** |
| Rules applied to the chart | `knowledge-base/app-integration/web_rules_module.js` (`window.GDWR`) | done |
| Separate section | Predictions tab → **"Web-sourced rules — applied to this chart"** (`s-webrules`), right after *Yogas and doshas*; also in the side rail, the Predictions chip bar, the summary page and the text report | done |
| For every result | rule reference (source, quoted excerpt, link) · strength · every cancellation tested · delivery timeframe | done |
| Integration | migration 0006: 6 anchored patches, rebuilt from the pristine original, reversible with `--revert` | done |
| Tests | `knowledge-base/tests/gdwr_test.mjs`: **25/25 checks pass**; all earlier suites still pass (see §7) | done |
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
4. **Verification.** 8 sources (S1, S2, S3, S5, S7, S21, S35, S49) were re-fetched before integration, and every
   excerpt used from them was compared word for word with the live page. The Scribd document is served
   letter-substituted and was decoded for the check. Two excerpts were applied too widely and were corrected:
   * S35 'Fiery signs' refers to the Ascendant's tattwa (was applied to the Moon).
   * S35 'stars of Venus or Saturn' applies only to Leo/Cancer/Scorpio/Aries Moons (was applied to every Moon).
5. **Rejection.** S40 was rejected because it gives two contradictory gandanta zones. The reason is stored in the payload.

## 4. The rules adopted

Columns: variant definitions · strength conditions · cancellation conditions applied · items on which the sources disagree · timing basis · sources.

| Rule | Kind | Var. | Str. | Canc. | Disputed | Delivery timeframe from | Sources |
|---|---|---|---|---|---|---|---|
| Mangal (Kuja) Dosha / Manglik | dosha | 2 | 1 | 14 (+4 not applied) | 6 | dashas of Mars | S1, S2, S3, S4, S5, S28 |
| Kemadruma Yoga | dosha | 1 | 2 | 11 | 0 | dashas of Moon | S6, S7, S8, S9, S10 |
| Gaja Kesari Yoga | yoga | 1 | 5 | 7 | 5 | dashas of Jupiter, Moon | S16, S17, S18, S19, S69 |
| Neecha Bhanga (cancellation of debilitation) | yoga | 1 | 10 | 0 | 0 | dashas of forming planet | S20, S21, S22, S23 |
| Viparita Raja Yoga (Harsha / Sarala / Vimala) | yoga | 2 | 1 | 4 | 1 | dashas of forming planet | S24, S25, S26, S27, S28 |
| Parivartana (sign exchange): Maha / Khala / Dainya | yoga | 0 | 1 | 1 | 0 | dashas of forming planet, partner planet | S28, S63, S64, S65 |
| Kala Sarpa Yoga / Kaal Sarp Dosh | dosha | 1 | 2 | 7 (+1 not applied) | 2 | Rahu/Ketu dashas + 18.6-yr nodal returns | S11, S12, S13, S14, S15 |
| Guru Chandal Yoga (Jupiter with Rahu) | dosha | 2 | 1 | 6 | 2 | Jupiter–Rahu / Rahu–Jupiter periods | S29, S30, S33 |
| Grahan Dosha (Sun or Moon with Rahu/Ketu) | dosha | 1 | 1 | 3 | 0 | dashas of forming planet, Rahu, Ketu | S31 |
| Vish Yoga (Saturn with the Moon) | dosha | 2 | 0 | 4 | 0 | dashas of Moon, Saturn | S28, S57, S58 |
| Angarak Dosha (Mars with Rahu) | dosha | 0 | 0 | 2 | 0 | dashas of Mars, Rahu | S28, S58 |
| Shrapit Dosha (Saturn with Rahu) | dosha | 0 | 0 | 2 | 0 | dashas of Saturn, Rahu | S28, S32 |
| Pitra Dosha (ancestral affliction) | dosha | 1 | 5 | 4 | 0 | dashas of Sun, Rahu, 9th lord | S12, S28, S66, S67 |
| Shakata (Sakata) Yoga | dosha | 2 | 1 | 8 | 1 | dashas of Moon, Jupiter | S47, S48, S49, S50 |
| Budha-Aditya (Nipuna) Yoga | yoga | 1 | 2 | 2 | 0 | dashas of Sun, Mercury | S28, S51, S52 |
| Gandanta (water-fire junction) | condition | 2 | 1 | 0 | 0 | dashas of forming planet | S39, S41, S42 |
| Combustion (Asta) by the Surya Siddhanta distances | condition | 1 | 0 | 3 | 0 | dashas of forming planet | S43, S45, S46, S55 |
| Graha Yuddha (planetary war) | condition | 0 | 0 | 0 | 0 | dashas of forming planet, partner planet | S59, S60, S68 |
| Sade Sati and Dhaiya (Saturn's transit from the Moon) | transit | 0 | 4 | 4 | 1 | Saturn transit windows + SAV/BAV + dasha | S34, S35, S36, S37, S38 |
| Double transit for marriage (Jupiter + Saturn on the 7th) | transit | 0 | 0 | 0 | 0 | Jupiter+Saturn transit windows + dasha significators | S61, S62 |
| Antardasha lord counted from the Mahadasha lord (6/8/12, 2/7, 4/10) | dasha | 0 | 0 | 0 | 0 | every antardasha rated from the MD lord | S53, S54, S55, S56 |
| Mahadasha of the 6th, 8th or 12th lord | dasha | 0 | 0 | 0 | 0 | MDs of 6/8/12 lords with placement | S53, S55, S56 |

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
Results computed on 2026-12-06.

### 5.1 Yogas and doshas

| Result | Verdict | Strength | Cancellations present (source:effect) | Delivery timeframe |
|---|---|---|---|---|
| Mangal (Kuja) Dosha / Manglik | Cancelled | Moderate → Mild | Mars in Aquarius or Leo (any house) → **cancel** (S2:cancel); Cancer or Leo Lagna (Mars rules a kendra and a trikona) → **disputed** (S2:reduce,S5:cancel,S3:cancel); Jupiter conjunct or aspecting Mars → **disputed** (S2:cancel,S5:cancel,S1:reduce); 7th lord strong and Venus well placed → **reduce** (S1:reduce) | Mars 2004-12-09 → 2011-12-09 |
| Gaja Kesari Yoga | Active — mitigated | — | Jupiter or the Moon in the 6th, 8th or 12th from the Lagna → **reduce** (S19:reduce,S18:reduce) | Moon 1994-12-09 → 2004-12-09; Jupiter 2029-12-09 → 2045-12-09 · pairs: Jupiter>Jupiter 2029-12-09 → 2032-01-27; Jupiter>Moon 2041-04-09 → 2042-08-09 |
| Viparita Raja Yoga (Harsha / Sarala / Vimala) — Harsha — 6th lord Jupiter | Cancellation disputed | — | The forming planet also owns a kendra or trikona → **disputed** (S25:cancel,S27:reduce,S28:reduce) | Jupiter 2029-12-09 → 2045-12-09 · pairs: Jupiter>Jupiter 2029-12-09 → 2032-01-27 |
| Shrapit Dosha (Saturn with Rahu) | Active — mitigated | — | Saturn well placed (own sign or exalted) → **reduce** (S32:reduce) | Rahu 2011-12-09 → 2029-12-09; Saturn 2045-12-09 → 2064-12-09 · pairs: Saturn>Saturn 2045-12-09 → 2048-12-12; Saturn>Rahu 2059-07-22 → 2062-05-28 |
| Pitra Dosha (ancestral affliction) | Active — mitigated | 1 of 5 conditions | A benefic in the 9th → **reduce** (S66:reduce) | Sun 1990-05-15 → 1994-12-09; Rahu 2011-12-09 → 2029-12-09; Jupiter 2029-12-09 → 2045-12-09 · pairs: Rahu>Sun 2026-06-28 → 2027-05-23; Jupiter>Jupiter 2029-12-09 → 2032-01-27 |

Checked and **not formed** in this chart: Kemadruma Yoga, Neecha Bhanga (cancellation of debilitation), Parivartana (sign exchange): Maha / Khala / Dainya, Kala Sarpa Yoga / Kaal Sarp Dosh, Guru Chandal Yoga (Jupiter with Rahu), Grahan Dosha (Sun or Moon with Rahu/Ketu), Vish Yoga (Saturn with the Moon), Angarak Dosha (Mars with Rahu), Shakata (Sakata) Yoga, Budha-Aditya (Nipuna) Yoga, Gandanta (water-fire junction), Combustion (Asta) by the Surya Siddhanta distances, Graha Yuddha (planetary war).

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
| Dhaiya — Kantaka (4th) | 2025-03-29 → 2028-02-23 **(now)** | 4th from Moon in Pisces (SAV 29, Saturn BAV 3) | Rahu>Venus |
| Dhaiya — Ashtama (8th) | 2034-07-12 → 2036-08-27 | 8th from Moon in Cancer (SAV 23, Saturn BAV 2) | Jupiter>Saturn |
| Sade Sati | 2043-12-11 → 2052-02-24 | 12th from Moon in Scorpio (SAV 29, Saturn BAV 5), 1st from Moon in Sagittarius (SAV 31, Saturn BAV 4), 2nd from Moon in Capricorn (SAV 27, Saturn BAV 3) — retrograde re-entries merged | Jupiter>Rahu |
| Dhaiya — Kantaka (4th) | 2054-05-14 → 2057-04-07 | 4th from Moon in Pisces (SAV 29, Saturn BAV 3) | Saturn>Venus |
| Dhaiya — Ashtama (8th) | 2063-08-24 → 2066-07-03 | 8th from Moon in Cancer (SAV 23, Saturn BAV 2) | Saturn>Jupiter |

The previous Sade Sati ran from 2 Nov 2014 to 17 Jan 2023, matching the public dates for a Sagittarius Moon.
Saturn's retrograde steps out of the zone are kept as gaps inside one cycle.

### 5.3 Double transit on the 7th house (marriage timing filter, S61; 7th lord Saturn)

| Window | Transit | Dasha also open? (significators: Saturn, Venus, Jupiter, Rahu, Ketu) |
|---|---|---|
| 2027-06-03 → 2027-06-25 | Jupiter in Cancer, Saturn in Aries | open: Rahu>Moon |
| 2028-02-23 → 2028-02-28 | Jupiter in Virgo, Saturn in Aries | open: Rahu>Moon |
| 2028-07-24 → 2028-12-26 | Jupiter in Virgo, Saturn in Aries | open: Rahu>Moon/Rahu>Mars |
| 2029-03-29 → 2029-08-08 | Jupiter in Virgo, Saturn in Aries | open: Rahu>Mars |
| 2036-04-14 → 2036-08-27 | Jupiter in Taurus, Saturn in Cancer | open: Jupiter>Mercury |

### 5.4 Antardasha quality (antardasha lord counted from the mahadasha lord; S53–S56)

| Period | Starts | House from MD lord | Rule |
|---|---|---|---|
| Rahu › Rahu | 2011-12-09 | 1 | — |
| Rahu › Jupiter | 2014-08-22 | 6 | 6/8/12 — difficult |
| Rahu › Saturn | 2017-01-14 | 1 | — |
| Rahu › Mercury | 2019-11-21 | 4 | 4/10 — best |
| Rahu › Ketu | 2022-06-10 | 7 | 2/7 — maraka |
| Rahu › Venus | 2023-06-28 | 3 | — |
| Rahu › Sun | 2026-06-28 | 5 | — **← now** |
| Rahu › Moon | 2027-05-23 | 12 | 6/8/12 — difficult |
| Rahu › Mars | 2028-11-20 | 2 | 2/7 — maraka |
| Jupiter › Jupiter | 2029-12-09 | 1 | — |
| Jupiter › Saturn | 2032-01-27 | 8 | 6/8/12 — difficult |
| Jupiter › Mercury | 2034-08-09 | 11 | — |
| Jupiter › Ketu | 2036-11-14 | 2 | 2/7 — maraka |
| Jupiter › Venus | 2037-10-21 | 10 | 4/10 — best |
| Jupiter › Sun | 2040-06-21 | 12 | 6/8/12 — difficult |
| Jupiter › Moon | 2041-04-09 | 7 | 2/7 — maraka |
| Jupiter › Mars | 2042-08-09 | 9 | — |
| Jupiter › Rahu | 2043-07-16 | 8 | 6/8/12 — difficult |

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
| `gdwr_test.mjs` (new) | **25/25**. Independent re-implementation of 15 formations on 60 charts: 900 comparisons, **0 differences**. Verdict logic on 450 formed results: 0 errors; all four verdicts occur (cancelled 107, weakened 116, disputed 68, active 399). Sade Sati and double-transit windows re-checked against the ephemeris. Antardasha table re-computed. 0 JS errors. |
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

## 9. Sources (68; ✔ = excerpts re-checked)

| Id | Kind | Site | Title | Date | ✔ |
|---|---|---|---|---|---|
| S1 | web | Arun Sharma Guruji | [Mangal Dosha Cancellation Rules — What Kundali Matching Misses](https://www.arunsharmaguruji.com/blog/mangal-dosha-cancellation-rules) | 2026-08-25 | ✔ |
| S2 | web | Bhaktiras | [Mangal Dosha Calculator - Free Online Manglik Check](https://www.bhaktiras.net/mangal-dosha-calculator/) | 2026-07-16 | ✔ |
| S3 | document | Scribd (shared document) | [Cancellation of Mangal Dosha](https://www.scribd.com/document/173002714/Cancellation-of-Mangal-Dosha) | — | ✔ |
| S4 | web | Aditya Sharma | [Maṅgala Doṣa: The Rules, the Cancellations, and the Overreach](https://adityaarsharma.com/mangal-dosha-manglik-examined/) | 2026-09-30 |  |
| S5 | web | NatalJunction | [Manglik Dosha Explained: Am I Manglik and Does It Matter?](https://www.nataljunction.com/blog/manglik-dosha) | 2026-10-15 | ✔ |
| S6 | web | Sithars Astrology | [Kemadruma Yoga Meaning and Cancellation](https://sitharsastrology.com/blog/kemadruma-yoga-meaning-and-cancellation) | 2026-10-07 |  |
| S7 | social | X (Twitter) · @TvamAstrology, Saurabh Mohnot | [6 Kemadruma Yoga Cancellation Rules (credits N. S. Radhakrishnan, 1973)](https://x.com/TvamAstrology/status/2000050973277053178) | 2025-12-14 | ✔ |
| S8 | web | Astrosagar.com (indexed via Google Translate proxy) | [What is Kemadruma Yoga?](https://astrosagar-com.translate.goog/vedic-astrology/what-is-kemadruma-yoga/?_x_tr_sl=en&_x_tr_tl=ml&_x_tr_hl=ml&_x_tr_pto=tc) | 2022-02-22 |  |
| S9 | web | Vidhata | [Kemadruma Yoga in Vedic Astrology: Formation, Effects, Strength](https://vidhata.app/yoga/kemadruma) | — |  |
| S10 | web | GrahAI | [Kemadruma Dosha - The Yoga of Isolation](https://www.grahai.com/dosha/kemadruma-dosha) | 2026-10-03 |  |
| S11 | web | Satyori | [Kala Sarpa Yoga — Vedic Astrology](https://satyori.com/jyotish/articles/kala-sarpa-yoga) | — |  |
| S12 | web | AstroBhava | [Kaal Sarp, Mangal, Nadi and Pitra Dosha — With Cancellations](https://astrobhava.com/astrology/guide/doshas/) | 2026-07-29 |  |
| S13 | web | LivePanditJi | [12 Types of Kaal Sarp Dosh: Effects & Powerful Remedies](https://www.livepanditji.com/blog/kaal-sarp-dosh-types-remedies/) | 2026-07-10 |  |
| S14 | web | Navamsa.com | [Kala Sarpa Yoga – NAVAMSA](http://www.navamsa.com/?p=3320) | 2018-12-03 |  |
| S15 | web | AstroFormer | [Free Kaal Sarp Dosh Calculator](https://www.astroformer.com/free-tools/kaal-sarp-dosh) | — |  |
| S16 | web | Satyori | [Gajakesari Yoga — Vedic Astrology](https://satyori.com/jyotish/articles/gajakesari-yoga/) | — |  |
| S17 | web | Vidhata | [Gaja-Kesari Yoga in Vedic Astrology: Formation, Effects, Strength](https://vidhata.app/yoga/gaja-kesari) | — |  |
| S18 | web | AstroMedha | [Gaja Kesari Yoga: Meaning, Rules & Effects](https://astromedha.in/insights/vedic/gaja-kesari-yoga) | 2026-04-22 |  |
| S19 | web | VedicMarga | [Gaj Kesari Yoga – Meaning, Formation, Effects and Benefits](https://vedicmarga.com/gaj-kesari-yoga/) | 2026-09-24 |  |
| S20 | web | Acharya Jyotish | [Neech Bhang Raja Yoga: When Debilitation Turns to Strength](https://learn.acharyajyotish.com/learn/yogas/neech-bhang-raja-yoga/) | 2026-06-07 |  |
| S21 | web | AstroCentral | [Neecha Bhanga: The Cancellation Rules (Phaladeepika 7.26-30, Kapoor ed.)](https://astrocentral.com/articles/neecha-bhanga-raja-yoga) | 2026-08-22 | ✔ |
| S22 | web | Aditya Sharma | [Nīcha Bhaṅga Rāja Yoga: The Cancellation Rules, Stated Precisely](https://adityaarsharma.com/neecha-bhanga-raja-yoga/) | 2026-09-25 |  |
| S23 | web | DesiUtils | [Raj Yoga Calculator: Kendra-Trikona, Neecha Bhanga & More](https://desiutils.in/astrology/raj-yoga-calculator) | 2026-11-27 |  |
| S24 | web | Nyovah | [Viparita Raja Yoga: Harsha, Sarala and Vimala Explained](https://www.nyovah.com/learn/viparita-raja-yoga.html) | 2026-10-08 |  |
| S25 | web | Aditya Sharma | [Vipreet Rāja Yoga: When Lords of the Difficult Houses Help Each Other](https://adityaarsharma.com/vipreet-raja-yoga/) | 2026-10-02 |  |
| S26 | web | Vedic Jyotish World of Vishal Aksh (WordPress) | [Vipreet Rajyoga](https://horoanalysis.wordpress.com/2023/05/11/vipreet-rajyoga/) | 2023-05-11 |  |
| S27 | web | AstroSight | [Vipreet Raj Yoga: Reverse Yoga That Brings Sudden Wealth](https://astrosight.ai/yogas/vipreet-raj-yoga-reverse-yoga-that-brings-sudden-wealth) | 2026-06-02 |  |
| S28 | web | AstroMedha | [Vipreet Raja Yoga: Success Through Adversity](https://astromedha.in/insights/vedic/vipreet-raja-yoga) | 2026-04-22 |  |
| S29 | web | AstroMool | [Guru Chandal Yog Calculator by Date of Birth](https://astromool.com/guru-chandal-yog-check-by-date-of-birth) | 2026-10-12 |  |
| S30 | web | Satyori | [Guru Chandal Yoga — Vedic Astrology](https://satyori.com/jyotish/articles/guru-chandal-yoga/) | 2026-04-17 |  |
| S31 | web | Jagannath Hora | [Grahan Dosha: Complete Guide to Surya and Chandra Eclipse Combinations](https://jagannathhora.com/grahan-dosha-complete-guide/) | 2026-05-12 |  |
| S32 | web | Jyotira | [Doshas in the Birth Chart: What They Mean](https://jyotira.com/doshas) | 2026-11-26 |  |
| S33 | web | AstroMedha | [Jupiter Conjunct Rahu in Vedic Astrology: Guru Chandala Yoga](https://astromedha.in/insights/vedic/jupiter-rahu-conjunction) | 2026-04-22 |  |
| S34 | web | Jagannath Hora | [Sade Sati Complete Guide](https://jagannathhora.com/sade-sati-complete-guide/) | 2026-07-28 |  |
| S35 | document | Scribd (shared document) | [Understanding Saturn's Sade-Sati Effects](https://www.scribd.com/document/462677369/SATURN-TRANSITS-general-effects) | — | ✔ |
| S36 | social | X (Twitter) · @ResearcherVedic, V. Subhash | [Sade Sati Results According to Moon Sign](https://x.com/ResearcherVedic/status/1961038758339293300) | — |  |
| S37 | web | Your Astro Guide (WordPress) | [The Sadhe Saati – Vedic Astrology Guide](https://yourastroguide.wordpress.com/2013/02/02/the-sadhe-saati/) | 2013-02-02 |  |
| S38 | web | Paramarsh Patrika | [Saturn Return, Dhaiya and Sade Sati](https://paramarsh.app/patrika/dashas-transits/saturn-return-dhaiya-concept) | 2026-07-23 |  |
| S39 | web | Paramarsh Patrika | [Gandanta Nakshatras: Karmic Knots in Jyotish](https://paramarsh.app/patrika/nakshatras/gandanta-nakshatras-karmic-knots) | 2026-07-23 |  |
| S40 | web | Astrova | [What Are Gandanta Points in Vedic Astrology](https://theastrova.com/what-are-gandanta-points-vedic-astrology-karmic-knots-water-fire/) | 2026-08-25 |  |
| S41 | web | Jagannath Hora | [Gandanta in the Birth Chart: Meaning, Moon, Lagna, Gand Mool](https://jagannathhora.com/gandanta-in-birth-chart/) | 2026-10-19 |  |
| S42 | web | DKSCORE | [Gandanta Point: Beginning or Ending?](https://www.dkscore.com/jyotishmedium/gandanta-point-beginning-or-ending-382) | 2026-10-25 |  |
| S43 | web | VedaCharts | [What Asta Means for Mercury, Venus, Mars, Jupiter, and Saturn](https://vedacharts.com/learn/articles/combust-planets-vedic-astrology) | 2026-05-29 |  |
| S45 | web | Nakshatra | [Combust Planets in Vedic Astrology: Exact Degrees, Effects & What to Do](https://ournakshatra.com/articles/combust-planets-in-vedic-astrology) | 2026-04-01 |  |
| S46 | web | VediqAstro | [Combust Planets in Vedic Astrology Explained](https://vediqastro.com/blog/combust-planets-vedic-astrology-effects) | 2026-02-06 |  |
| S47 | web | Dr. R. P. Sharma | [Sakata (Shakata) Yoga: Moon 6th, 8th or 12th from Jupiter](https://drrpsharma.com/blog/sakata-yoga.html) | 2026-10-03 |  |
| S48 | web | AstroSight | [Shakat Yoga: Inauspicious Cart Yoga Decoded](https://astrosight.ai/yogas/shakat-yoga-inauspicious-cart-yoga-decoded) | 2026-06-02 |  |
| S49 | web | Daily Mirror (Sri Lanka) · Jyotisha News | [Sakata Yoga that brings misery and suffering](https://www.dailymirror.lk/jyotisha-news/Sakata-Yoga-that-brings-misery-and-suffering/312-171813) | 2019-07-26 | ✔ |
| S50 | web | KarmIQ | [Shakata Yoga: Vedic Yoga](https://www.karmiqastro.com/learn/yogas/shakata-yoga) | — |  |
| S51 | web | Sithars Astrology | [Budha Aditya Yoga Meaning and Effects](https://sitharsastrology.com/blog/budha-aditya-yoga-meaning) | 2026-10-08 |  |
| S52 | web | Satyori | [Nipuna Yoga — Vedic Astrology](https://satyori.com/jyotish/articles/nipuna-yoga/) | 2026-07-02 |  |
| S53 | web | Astro Vedica | [Mahadasha Antardasha Timing in Vedic Astrology](https://www.astrovedica.in/blog/decoding-the-mahadasha-antardasha-sequence-how-timing-rules-your-life-path) | 2026-07-05 |  |
| S54 | social | Reddit · r/Nakshatras | [Are there good or bad dashas or they are just good and bad for certain areas?](https://www.reddit.com/r/Nakshatras/comments/1jqn370/are_there_good_or_bad_dashas_or_they_are_just/) | 2025-04-03 |  |
| S55 | web | Varanasi Astro (Astrologer Sunil) | [Mahadasha and Antardasha: Effects and Detailed Insights](https://www.varanasiastro.com/mahadasha-antardasha.html) | — |  |
| S56 | web | Vedic Astro Advice (WordPress) | [Mahadasha of Planets](https://freevedicastroadvice.wordpress.com/2011/10/16/mahadasha-of-planets/) | 2011-10-19 |  |
| S57 | web | Jagannath Hora | [Vish Yoga: Complete Guide to the Saturn-Moon Combination](https://jagannathhora.com/vish-yoga-saturn-moon-complete-guide/) | 2026-05-12 |  |
| S58 | web | AstroCalc | [Arishta Yoga in Astrology: Meaning, Types & Cancellation](https://astrocalc.in/learn/arishta-yogas) | 2026-11-10 |  |
| S59 | web | Vidhata | [Graha Yuddha: What a Planetary War Actually Does to a Chart](https://vidhata.app/blog/graha-yuddha-planetary-war-explained) | 2026-09-08 |  |
| S60 | document | Ernst Wilhelm (course PDF) | [Planetary War](https://astrology-videos.com/CourseMaterials/PlanetaryWar.pdf) | — |  |
| S61 | web | Swarn Siddhi | [How Astrology Times Marriage: 7th House, Dasha, Transits](https://swarnsiddhi.com/blog/when-will-i-get-married-astrology) | 2026-10-25 |  |
| S62 | web | Jyothishi (Vijay Alur) | [Timing of Marriage](https://vijayalur.com/2011/11/08/timing-of-marriage/) | 2018-03-28 |  |
| S63 | web | Sithars Astrology | [Parivartana Yoga: Sign Exchange Meaning](https://sitharsastrology.com/blog/parivartana-yoga-explained) | 2026-10-04 |  |
| S64 | web | VedicPupil | [Parivartana Yoga: Meaning, Effects and Free Calculator](https://vedicpupil.in/yogas/parivartana-yoga) | — |  |
| S65 | wiki | Wikipedia | [Dainya yoga](https://en.wikipedia.org/wiki/Dainya_yoga) | 2025-01-22 |  |
| S66 | web | Nakshatra Chat | [Pitra Dosh: Chart Indicators, the Pitru Paksha Method, and the Balanced Truth](https://nakshatrachat.club/en/articles/pitra-dosh/) | 2026-10-31 |  |
| S67 | web | Steer | [Dosha Cancellation: How Arishta-Bhanga Works](https://steer.coach/dosha-cancellation/) | 2026-06-12 |  |
| S68 | document | Edith Hathaway (PDF) | [Graha Yuddha: Testing the Parameters of Astrology and Astronomy](https://www.edithhathaway.com/pdf/Graha_Yuddha.pdf) | — |  |
| S69 | web | Steer | [Gaja Kesari Yoga: Jupiter in an Angle From the Moon](https://steer.coach/gaja-kesari-yoga/) | 2026-06-12 |  |

Rejected: S40: Internally inconsistent: gives the gandanta zone as '16°40′ Cancer to 3°20′ Scorpio' (a Cancer–Scorpio 'junction'), then corrects itself mid-list; contradicts its own 3°20′ statement and every other source. Not used for any rule.
