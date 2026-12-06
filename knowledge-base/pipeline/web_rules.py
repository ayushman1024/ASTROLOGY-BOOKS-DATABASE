#!/usr/bin/env python3
"""Web-sourced astrology rules (GDWR) - curated, cited, machine-checkable.

Every rule below was collected on 2026-12-03 from public web pages, social-media posts
and shared documents (web search excerpts; see `SOURCES`). Nothing is invented:
  * each formation / cancellation / strength / timing item carries one or more *views*,
    each view = (source id, the verbatim excerpt it rests on, the effect that source gives it);
  * when sources disagree (e.g. a condition is a cancellation for one site and only a
    softener for another) both views are stored and the app shows the item as "disputed";
  * folk rules the sources themselves flag as uncited are kept as notes and never applied;
  * conditions that cannot be read exactly from the chart the app computes are listed in
    `not_encoded` with the reason.

Output: knowledge-base/data/web_rules/web_rules.json (validated; consumed by
knowledge-base/app-integration/web_rules_module.js via integrate_app.py, migration 0006).

    python3 knowledge-base/pipeline/web_rules.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "knowledge-base" / "data" / "web_rules" / "web_rules.json"
RETRIEVED = "2026-12-03"

# --------------------------------------------------------------------------- sources
# kind: web (article / blog), social (X, Reddit), document (shared PDF / Scribd upload), wiki
# tier: classical-cited (page names a classical verse for the claim), practitioner, social
SOURCES = {
    "S1": ("https://www.arunsharmaguruji.com/blog/mangal-dosha-cancellation-rules", "Arun Sharma Guruji", "Mangal Dosha Cancellation Rules — What Kundali Matching Misses", "2026-08-25", "web"),
    "S2": ("https://www.bhaktiras.net/mangal-dosha-calculator/", "Bhaktiras", "Mangal Dosha Calculator - Free Online Manglik Check", "2026-07-16", "web"),
    "S3": ("https://www.scribd.com/document/173002714/Cancellation-of-Mangal-Dosha", "Scribd (shared document)", "Cancellation of Mangal Dosha", None, "document"),
    "S4": ("https://adityaarsharma.com/mangal-dosha-manglik-examined/", "Aditya Sharma", "Maṅgala Doṣa: The Rules, the Cancellations, and the Overreach", "2026-09-30", "web"),
    "S5": ("https://www.nataljunction.com/blog/manglik-dosha", "NatalJunction", "Manglik Dosha Explained: Am I Manglik and Does It Matter?", "2026-10-15", "web"),
    "S6": ("https://sitharsastrology.com/blog/kemadruma-yoga-meaning-and-cancellation", "Sithars Astrology", "Kemadruma Yoga Meaning and Cancellation", "2026-10-07", "web"),
    "S7": ("https://x.com/TvamAstrology/status/2000050973277053178", "X (Twitter) · @TvamAstrology, Saurabh Mohnot", "6 Kemadruma Yoga Cancellation Rules (credits N. S. Radhakrishnan, 1973)", "2025-12-14", "social"),
    "S8": ("https://astrosagar-com.translate.goog/vedic-astrology/what-is-kemadruma-yoga/?_x_tr_sl=en&_x_tr_tl=ml&_x_tr_hl=ml&_x_tr_pto=tc", "Astrosagar.com (indexed via Google Translate proxy)", "What is Kemadruma Yoga?", "2022-02-22", "web"),
    "S9": ("https://vidhata.app/yoga/kemadruma", "Vidhata", "Kemadruma Yoga in Vedic Astrology: Formation, Effects, Strength", None, "web"),
    "S10": ("https://www.grahai.com/dosha/kemadruma-dosha", "GrahAI", "Kemadruma Dosha - The Yoga of Isolation", "2026-10-03", "web"),
    "S11": ("https://satyori.com/jyotish/articles/kala-sarpa-yoga", "Satyori", "Kala Sarpa Yoga — Vedic Astrology", None, "web"),
    "S12": ("https://astrobhava.com/astrology/guide/doshas/", "AstroBhava", "Kaal Sarp, Mangal, Nadi and Pitra Dosha — With Cancellations", "2026-07-29", "web"),
    "S13": ("https://www.livepanditji.com/blog/kaal-sarp-dosh-types-remedies/", "LivePanditJi", "12 Types of Kaal Sarp Dosh: Effects & Powerful Remedies", "2026-07-10", "web"),
    "S14": ("http://www.navamsa.com/?p=3320", "Navamsa.com", "Kala Sarpa Yoga – NAVAMSA", "2018-12-03", "web"),
    "S15": ("https://www.astroformer.com/free-tools/kaal-sarp-dosh", "AstroFormer", "Free Kaal Sarp Dosh Calculator", None, "web"),
    "S16": ("https://satyori.com/jyotish/articles/gajakesari-yoga/", "Satyori", "Gajakesari Yoga — Vedic Astrology", None, "web"),
    "S17": ("https://vidhata.app/yoga/gaja-kesari", "Vidhata", "Gaja-Kesari Yoga in Vedic Astrology: Formation, Effects, Strength", None, "web"),
    "S18": ("https://astromedha.in/insights/vedic/gaja-kesari-yoga", "AstroMedha", "Gaja Kesari Yoga: Meaning, Rules & Effects", "2026-04-22", "web"),
    "S19": ("https://vedicmarga.com/gaj-kesari-yoga/", "VedicMarga", "Gaj Kesari Yoga – Meaning, Formation, Effects and Benefits", "2026-09-24", "web"),
    "S20": ("https://learn.acharyajyotish.com/learn/yogas/neech-bhang-raja-yoga/", "Acharya Jyotish", "Neech Bhang Raja Yoga: When Debilitation Turns to Strength", "2026-06-07", "web"),
    "S21": ("https://astrocentral.com/articles/neecha-bhanga-raja-yoga", "AstroCentral", "Neecha Bhanga: The Cancellation Rules (Phaladeepika 7.26-30, Kapoor ed.)", "2026-08-22", "web"),
    "S22": ("https://adityaarsharma.com/neecha-bhanga-raja-yoga/", "Aditya Sharma", "Nīcha Bhaṅga Rāja Yoga: The Cancellation Rules, Stated Precisely", "2026-09-25", "web"),
    "S23": ("https://desiutils.in/astrology/raj-yoga-calculator", "DesiUtils", "Raj Yoga Calculator: Kendra-Trikona, Neecha Bhanga & More", "2026-11-27", "web"),
    "S24": ("https://www.nyovah.com/learn/viparita-raja-yoga.html", "Nyovah", "Viparita Raja Yoga: Harsha, Sarala and Vimala Explained", "2026-10-08", "web"),
    "S25": ("https://adityaarsharma.com/vipreet-raja-yoga/", "Aditya Sharma", "Vipreet Rāja Yoga: When Lords of the Difficult Houses Help Each Other", "2026-10-02", "web"),
    "S26": ("https://horoanalysis.wordpress.com/2023/05/11/vipreet-rajyoga/", "Vedic Jyotish World of Vishal Aksh (WordPress)", "Vipreet Rajyoga", "2023-05-11", "web"),
    "S27": ("https://astrosight.ai/yogas/vipreet-raj-yoga-reverse-yoga-that-brings-sudden-wealth", "AstroSight", "Vipreet Raj Yoga: Reverse Yoga That Brings Sudden Wealth", "2026-06-02", "web"),
    "S28": ("https://astromedha.in/insights/vedic/vipreet-raja-yoga", "AstroMedha", "Vipreet Raja Yoga: Success Through Adversity", "2026-04-22", "web"),
    "S29": ("https://astromool.com/guru-chandal-yog-check-by-date-of-birth", "AstroMool", "Guru Chandal Yog Calculator by Date of Birth", "2026-10-12", "web"),
    "S30": ("https://satyori.com/jyotish/articles/guru-chandal-yoga/", "Satyori", "Guru Chandal Yoga — Vedic Astrology", "2026-04-17", "web"),
    "S31": ("https://jagannathhora.com/grahan-dosha-complete-guide/", "Jagannath Hora", "Grahan Dosha: Complete Guide to Surya and Chandra Eclipse Combinations", "2026-05-12", "web"),
    "S32": ("https://jyotira.com/doshas", "Jyotira", "Doshas in the Birth Chart: What They Mean", "2026-11-26", "web"),
    "S33": ("https://astromedha.in/insights/vedic/jupiter-rahu-conjunction", "AstroMedha", "Jupiter Conjunct Rahu in Vedic Astrology: Guru Chandala Yoga", "2026-04-22", "web"),
    "S34": ("https://jagannathhora.com/sade-sati-complete-guide/", "Jagannath Hora", "Sade Sati Complete Guide", "2026-07-28", "web"),
    "S35": ("https://www.scribd.com/document/462677369/SATURN-TRANSITS-general-effects", "Scribd (shared document)", "Understanding Saturn's Sade-Sati Effects", None, "document"),
    "S36": ("https://x.com/ResearcherVedic/status/1961038758339293300", "X (Twitter) · @ResearcherVedic, V. Subhash", "Sade Sati Results According to Moon Sign", None, "social"),
    "S37": ("https://yourastroguide.wordpress.com/2013/02/02/the-sadhe-saati/", "Your Astro Guide (WordPress)", "The Sadhe Saati – Vedic Astrology Guide", "2013-02-02", "web"),
    "S38": ("https://paramarsh.app/patrika/dashas-transits/saturn-return-dhaiya-concept", "Paramarsh Patrika", "Saturn Return, Dhaiya and Sade Sati", "2026-07-23", "web"),
    "S39": ("https://paramarsh.app/patrika/nakshatras/gandanta-nakshatras-karmic-knots", "Paramarsh Patrika", "Gandanta Nakshatras: Karmic Knots in Jyotish", "2026-07-23", "web"),
    "S40": ("https://theastrova.com/what-are-gandanta-points-vedic-astrology-karmic-knots-water-fire/", "Astrova", "What Are Gandanta Points in Vedic Astrology", "2026-08-25", "web"),
    "S41": ("https://jagannathhora.com/gandanta-in-birth-chart/", "Jagannath Hora", "Gandanta in the Birth Chart: Meaning, Moon, Lagna, Gand Mool", "2026-10-19", "web"),
    "S42": ("https://www.dkscore.com/jyotishmedium/gandanta-point-beginning-or-ending-382", "DKSCORE", "Gandanta Point: Beginning or Ending?", "2026-10-25", "web"),
    "S43": ("https://vedacharts.com/learn/articles/combust-planets-vedic-astrology", "VedaCharts", "What Asta Means for Mercury, Venus, Mars, Jupiter, and Saturn", "2026-05-29", "web"),
    "S45": ("https://ournakshatra.com/articles/combust-planets-in-vedic-astrology", "Nakshatra", "Combust Planets in Vedic Astrology: Exact Degrees, Effects & What to Do", "2026-04-01", "web"),
    "S46": ("https://vediqastro.com/blog/combust-planets-vedic-astrology-effects", "VediqAstro", "Combust Planets in Vedic Astrology Explained", "2026-02-06", "web"),
    "S47": ("https://drrpsharma.com/blog/sakata-yoga.html", "Dr. R. P. Sharma", "Sakata (Shakata) Yoga: Moon 6th, 8th or 12th from Jupiter", "2026-10-03", "web"),
    "S48": ("https://astrosight.ai/yogas/shakat-yoga-inauspicious-cart-yoga-decoded", "AstroSight", "Shakat Yoga: Inauspicious Cart Yoga Decoded", "2026-06-02", "web"),
    "S49": ("https://www.dailymirror.lk/jyotisha-news/Sakata-Yoga-that-brings-misery-and-suffering/312-171813", "Daily Mirror (Sri Lanka) · Jyotisha News", "Sakata Yoga that brings misery and suffering", "2019-07-26", "web"),
    "S50": ("https://www.karmiqastro.com/learn/yogas/shakata-yoga", "KarmIQ", "Shakata Yoga: Vedic Yoga", None, "web"),
    "S51": ("https://sitharsastrology.com/blog/budha-aditya-yoga-meaning", "Sithars Astrology", "Budha Aditya Yoga Meaning and Effects", "2026-10-08", "web"),
    "S52": ("https://satyori.com/jyotish/articles/nipuna-yoga/", "Satyori", "Nipuna Yoga — Vedic Astrology", "2026-07-02", "web"),
    "S53": ("https://www.astrovedica.in/blog/decoding-the-mahadasha-antardasha-sequence-how-timing-rules-your-life-path", "Astro Vedica", "Mahadasha Antardasha Timing in Vedic Astrology", "2026-07-05", "web"),
    "S54": ("https://www.reddit.com/r/Nakshatras/comments/1jqn370/are_there_good_or_bad_dashas_or_they_are_just/", "Reddit · r/Nakshatras", "Are there good or bad dashas or they are just good and bad for certain areas?", "2025-04-03", "social"),
    "S55": ("https://www.varanasiastro.com/mahadasha-antardasha.html", "Varanasi Astro (Astrologer Sunil)", "Mahadasha and Antardasha: Effects and Detailed Insights", None, "web"),
    "S56": ("https://freevedicastroadvice.wordpress.com/2011/10/16/mahadasha-of-planets/", "Vedic Astro Advice (WordPress)", "Mahadasha of Planets", "2011-10-19", "web"),
    "S57": ("https://jagannathhora.com/vish-yoga-saturn-moon-complete-guide/", "Jagannath Hora", "Vish Yoga: Complete Guide to the Saturn-Moon Combination", "2026-05-12", "web"),
    "S58": ("https://astrocalc.in/learn/arishta-yogas", "AstroCalc", "Arishta Yoga in Astrology: Meaning, Types & Cancellation", "2026-11-10", "web"),
    "S59": ("https://vidhata.app/blog/graha-yuddha-planetary-war-explained", "Vidhata", "Graha Yuddha: What a Planetary War Actually Does to a Chart", "2026-09-08", "web"),
    "S60": ("https://astrology-videos.com/CourseMaterials/PlanetaryWar.pdf", "Ernst Wilhelm (course PDF)", "Planetary War", None, "document"),
    "S61": ("https://swarnsiddhi.com/blog/when-will-i-get-married-astrology", "Swarn Siddhi", "How Astrology Times Marriage: 7th House, Dasha, Transits", "2026-10-25", "web"),
    "S62": ("https://vijayalur.com/2011/11/08/timing-of-marriage/", "Jyothishi (Vijay Alur)", "Timing of Marriage", "2018-03-28", "web"),
    "S63": ("https://sitharsastrology.com/blog/parivartana-yoga-explained", "Sithars Astrology", "Parivartana Yoga: Sign Exchange Meaning", "2026-10-04", "web"),
    "S64": ("https://vedicpupil.in/yogas/parivartana-yoga", "VedicPupil", "Parivartana Yoga: Meaning, Effects and Free Calculator", None, "web"),
    "S65": ("https://en.wikipedia.org/wiki/Dainya_yoga", "Wikipedia", "Dainya yoga", "2025-01-22", "wiki"),
    "S66": ("https://nakshatrachat.club/en/articles/pitra-dosh/", "Nakshatra Chat", "Pitra Dosh: Chart Indicators, the Pitru Paksha Method, and the Balanced Truth", "2026-10-31", "web"),
    "S67": ("https://steer.coach/dosha-cancellation/", "Steer", "Dosha Cancellation: How Arishta-Bhanga Works", "2026-06-12", "web"),
    "S68": ("https://www.edithhathaway.com/pdf/Graha_Yuddha.pdf", "Edith Hathaway (PDF)", "Graha Yuddha: Testing the Parameters of Astrology and Astronomy", None, "document"),
    "S69": ("https://steer.coach/gaja-kesari-yoga/", "Steer", "Gaja Kesari Yoga: Jupiter in an Angle From the Moon", "2026-06-12", "web"),
}

# sources looked at and NOT used, with the reason (kept so nothing is silently skipped)
REJECTED = [
    {"s": "S40", "reason": "Internally inconsistent: gives the gandanta zone as '16°40′ Cancer to 3°20′ Scorpio' (a Cancer–Scorpio "
                           "'junction'), then corrects itself mid-list; contradicts its own 3°20′ statement and every other source. "
                           "Not used for any rule."},
]

# Excerpts were captured while reading the pages during research. These sources were re-fetched before
# integration and every excerpt used from them was compared against the live text (the Scribd S35 text is served
# letter-substituted; it was decoded for the check). Two S35 excerpts were found to be mis-applied
# (Ascendant vs Moon; sign-restricted nakshatra rule) and were corrected.
VERIFIED = {"date": "2026-12-03", "sources": ["S1", "S2", "S3", "S5", "S7", "S21", "S35", "S49"],
            "corrections": ["S35 'Fiery signs' refers to the Ascendant's tattwa (was applied to the Moon).",
                            "S35 'stars of Venus or Saturn' applies only to Leo/Cancer/Scorpio/Aries Moons (was applied to every Moon)."]}

# --------------------------------------------------------------------------- DSL helpers
K = [1, 4, 7, 10]
DUS = [6, 8, 12]
STRONG = ["exalted", "own", "moola"]
MAL = [0, 2, 6, 7, 8]      # natural malefics as listed by S27/S26 ("Mars, Saturn, Rahu, Ketu, Sun")
BEN3 = [3, 4, 5]          # "benefics (Mercury, Jupiter, Venus)" - S8
SEVEN = [0, 1, 2, 3, 4, 5, 6]


def L(h): return {"lord": h}
def ALL(*a): return {"t": "and", "all": list(a)}
def ANY(*a): return {"t": "or", "any": list(a)}
def NOT(x): return dict(x, neg=True)
def inH(p, h, frm="lagna", q=None): return {"t": "inH", "p": p, "h": h, "from": frm, **({"q": q} if q else {})}
def inS(p, signs): return {"t": "inS", "p": p, "signs": signs}
def dig(p, d): return {"t": "dig", "p": p, "d": d}
def d9(p, d): return {"t": "d9", "p": p, "d": d}
def same(a, b): return {"t": "same", "a": a, "b": b}
def asp(a, b): return {"t": "asp", "a": a, "b": b}
def aspH(a, h): return {"t": "aspH", "a": a, "h": h}
def ca(a, b): return {"t": "ca", "a": a, "b": b}          # conjunct (same sign) or aspecting
def sep(a, b, mx=None, mn=None): return {"t": "sep", "a": a, "b": b, **({"max": mx} if mx is not None else {}), **({"min": mn} if mn is not None else {})}
def relH(a, b, k): return {"t": "relH", "a": a, "b": b, "k": k}
def occ(h, frm, pool, mn=1): return {"t": "occ", "h": h, "from": frm, "pool": pool, "min": mn}
def lagnaIn(signs): return {"t": "lagnaIn", "signs": signs}
def tithi(lo, hi): return {"t": "tithi", "lo": lo, "hi": hi}
def nak(p, naks): return {"t": "nak", "p": p, "naks": naks}
def retro(p): return {"t": "retro", "p": p}
def combust(p): return {"t": "combustApp", "p": p}
def alsoOwns(p, h): return {"t": "alsoOwns", "p": p, "h": h}
def V(s, q, e=None): return {"s": s, "q": q, **({"e": e} if e else {})}


def item(id_, text, c, views, interp=None, apply=True):
    o = {"id": id_, "text": text, "c": c, "views": views}
    if interp: o["interp"] = interp
    if not apply: o["apply"] = False
    return o


GENERIC_TIMING = V("S28", "Yogas deliver results primarily during the mahadasha or antardasha of the planets that form them.")

# --------------------------------------------------------------------------- rules
RULES = []

# 1. Mangal (Kuja) dosha ---------------------------------------------------------
H6 = [1, 2, 4, 7, 8, 12]
RULES.append({
    "id": "WR-MANGAL", "name": "Mangal (Kuja) Dosha / Manglik", "kind": "dosha", "tone": "bad", "aliases": ["Manglik", "Mangal Dosha", "Kuja Dosha"],
    "area": "Marriage and partnership",
    "formation": {"text": "Mars in the 1st, 2nd, 4th, 7th, 8th or 12th house counted from the Lagna, the Moon or Venus.",
                  "c": ANY(inH(2, H6, "lagna"), inH(2, H6, 1), inH(2, H6, 5)),
                  "views": [V("S5", "You are Manglik (you have Mangal dosha, also called Kuja dosha) when Mars sits in the 1st, 2nd, 4th, 7th, 8th or 12th house of your Vedic birth chart, counted from the Lagna"),
                            V("S1", "Some traditions also count from the Moon and from Venus in addition to the ascendant, which widens the net further.")]},
    "variants": [
        item("five-house", "Five-house list (no 2nd house): 1, 4, 7, 8, 12 from Lagna, Moon or Venus",
             ANY(inH(2, [1, 4, 7, 8, 12], "lagna"), inH(2, [1, 4, 7, 8, 12], 1), inH(2, [1, 4, 7, 8, 12], 5)),
             [V("S4", "When Maṅgala occupies the first, fourth, seventh, eighth or twelfth house counted from the lagna, the chart is said to carry kuja doṣa"),
              V("S2", "The 2nd house (family and speech) is a later addition that South Indian practice adopted; most North Indian lists leave it out")]),
        item("lagna-only", "Counted from the Lagna only", inH(2, H6, "lagna"),
             [V("S5", "The Lagna is the primary reference, and in much of South India it is the only one.")]),
    ],
    "grader": {"type": "mangal",
               "views": [V("S2", "The widely used percentage scale assigns 50% to the 12th house, 60% to the 1st, 80% to the 2nd and 4th, and 100% to the 7th and 8th."),
                         V("S5", "Our Kundali grades it as Mild (one reference), Moderate (two) or High (all three). A recognised cancellation lowers a Moderate or High grade by one step.")]},
    "strength": [
        item("sun-sat-node-with-mars", "Saturn, Rahu, Ketu or the Sun in the same sign as Mars (raises severity)",
             ANY(same(6, 2), same(7, 2), same(8, 2), same(0, 2)),
             [V("S2", "When Saturn, Rahu, Ketu or the Sun shares the sign with Mars, the traditional severity rises further, up to 250%.", "intensify")]),
    ],
    "cancel": [
        item("own-exalted", "Mars in its own sign (Aries, Scorpio) or exalted (Capricorn)", dig(2, STRONG),
             [V("S2", "Mars in its own sign (Aries, Scorpio) or exalted (Capricorn) – Jataka Parijata.", "cancel"),
              V("S1", "A well-placed Mars behaves quite differently from an afflicted one, and the dosha is held to be substantially reduced or removed.", "cancel"),
              V("S5", "Mars in its own signs (Aries or Scorpio) or exalted in Capricorn is said to act constructively rather than destructively.", "cancel")]),
        item("raman-sign-house", "Sign-in-house exceptions (from the Lagna): Gemini/Virgo in 2nd, Aries/Scorpio in 4th, Capricorn/Cancer in 7th, Sagittarius/Pisces in 8th, Taurus/Libra in 12th",
             ANY(ALL(inH(2, [2]), inS(2, [2, 5])), ALL(inH(2, [4]), inS(2, [0, 7])), ALL(inH(2, [7]), inS(2, [9, 3])),
                 ALL(inH(2, [8]), inS(2, [8, 11])), ALL(inH(2, [12]), inS(2, [1, 6]))),
             [V("S2", "The sign-in-house exceptions from B.V. Raman’s Muhurtha: Gemini or Virgo in the 2nd, Aries or Scorpio in the 4th, Capricorn or Cancer in the 7th, Sagittarius or Pisces in the 8th, Taurus or Libra in the 12th, and Mars in Aquarius or Leo anywhere.", "cancel"),
              V("S1", "Mars in the second house in Gemini or Virgo, in the fourth in Aries or Scorpio, in the seventh in Capricorn or Cancer, in the eighth in Sagittarius or Pisces, in the twelfth in Taurus or Libra — each is treated as an exception in common practice.", "cancel")],
             interp="Houses counted from the Lagna (S1/S2 state the house without a reference point; S3 applies its version from Lagna, Moon or Venus)."),
        item("aquarius-leo", "Mars in Aquarius or Leo (any house)", inS(2, [10, 4]),
             [V("S2", "The sign-in-house exceptions from B.V. Raman’s Muhurtha: Gemini or Virgo in the 2nd, Aries or Scorpio in the 4th, Capricorn or Cancer in the 7th, Sagittarius or Pisces in the 8th, Taurus or Libra in the 12th, and Mars in Aquarius or Leo anywhere.", "cancel")]),
        item("s3-sign-house", "Scribd rules 1, 5-9: sign exceptions per house, counted from the Lagna, the Moon and Venus (every afflicting reference must be covered)",
             {"t": "mangalRef", "table": {"2": [0, 7, 2, 5], "4": [0, 7, 9, 3, 6, 1], "7": [0, 7, 9, 3], "8": [8, 11, 3, 9], "12": [2, 5, 1, 6]}},
             [V("S3", "If Kuja occupies Mesha, Vrischika, Mithuna or Kanya rasis (signs owned by Kujahimself and Budha), and such signs happen to be the 2nd sign from Lagna,Moon or Venus, then there is no evil effect from Kuja Dosha.", "cancel"),
              V("S3", "If Kuja occupies signs owned by Venus (Tula or Vrishabha), or it's own signs(Mesha or Vrischika), and it happens to be in the 4th sign counted from Lagna,Moon or Venus, then there is no evil effect from Kuja Dosha.", "cancel"),
              V("S3", "Even if Kuja is in the 7th counted from Lagna, Moon or Venus, if the signoccupied is mesha, Kataka, Vrischika or Makara, there is no evil effect fromKuja Dosha.", "cancel"),
              V("S3", "If Kuja is in the 8th sign counted from Lagna, Moon or Venus, and if such a signis Dhanus or Meena (signs owned by Jupiter), or Kataka (debilatation sign for Mars), or Makara (exaltation sign for Mars), then there is no evil effect fromKuja Dosha.", "cancel"),
              V("S3", "If Kuja occupies the 12th sign counted from Lagna, Moon or Venus and if thesign is owned by Mercury or Venus, then there is no evil effect from KujaDosha.", "cancel")],
             interp="Rule 1 (4th/7th in Aries, Scorpio, Capricorn, Cancer) is merged into the 4th and 7th rows. The 1st house has no sign row in S3. Each reference (Lagna/Moon/Venus) that puts Mars in a dosha house must be covered."),
        item("aje-lagne", "Muhurta verse “Aje lagne…”: Aries in the 1st, Cancer in the 8th, Sagittarius in the 12th",
             ANY(ALL(inH(2, [1]), inS(2, [0])), ALL(inH(2, [8]), inS(2, [3])), ALL(inH(2, [12]), inS(2, [8]))),
             [V("S2", "The parallel muhurta verse (“Aje lagne…”) adds Aries in the 1st, Cancer in the 8th and Sagittarius in the 12th. The two lists disagree slightly at the 8th house, so each applied item names its source.", "cancel"),
              V("S5", "Our Kundali also checks Mars in Aries in the 1st, in Scorpio in the 4th, in Capricorn in the 7th and in Sagittarius in the 12th.", "cancel")]),
        item("yogakaraka-lagna", "Cancer or Leo Lagna (Mars rules a kendra and a trikona)",
             lagnaIn([3, 4]),
             [V("S2", "Yogakaraka Mars: for Cancer and Leo ascendants Mars rules the best houses and gives no dosha from the Lagna – Jataka Parijata.", "reduce"),
              V("S5", "Some lists exempt Cancer and Leo rising.", "cancel"),
              V("S3", "People who are born with lagna in the signs owned by Sun or Moon do not have Kuja Dosha.", "cancel")],
             interp="S2 removes only the count from the Lagna (encoded as 'weakens' for the whole dosha); S3 and S5 exempt the chart outright."),
        item("jupiter", "Jupiter conjunct or aspecting Mars", ca(4, 2),
             [V("S2", "Jupiter conjunct or aspecting Mars – Muhurtha Chintamani; the most respected aspect-based cancellation.", "cancel"),
              V("S5", "Jupiter, the great benefic, in the same sign as Mars or casting its aspect on it (from the 5th, 7th or 9th sign) is widely held to neutralise the dosha.", "cancel"),
              V("S1", "Where Jupiter conjoins Mars or aspects it, the harsher expression is tempered.", "reduce")]),
        item("mercury", "Mercury conjunct or aspecting Mars", ca(3, 2),
             [V("S3", "is either aspected by or conjoined with Jupiter (Guru) or Mercury(Budha), then the evil results of Kuja Dosha stand mitigated.", "cancel"),
              V("S5", "Some texts, the Jataka Parijata among them, extend this to Mercury.", "cancel")]),
        item("movable", "Mars in a movable sign (Aries, Cancer, Libra, Capricorn)", inS(2, [0, 3, 6, 9]),
             [V("S3", "If Kuja occupies any of the Chara Rasis (Mesha, Kataka, Tula and Makara) ... then the evil results of Kuja Dosha will be mitigated.", "cancel"),
              V("S5", "The Jataka Chandrika is cited for a broader exception when Mars is in a movable sign (Aries, Cancer, Libra or Capricorn).", "cancel"),
              V("S2", "Softening factors that are shown but never change the verdict: Mars in a movable sign", "reduce")]),
        item("sat-node-contact", "Saturn, Rahu or Ketu conjunct or aspecting Mars", ANY(ca(6, 2), ca(7, 2), ca(8, 2)),
             [V("S3", "Some Sages opine that if Saturn, Rahu or Ketu conjoin or aspect Kuja, then the evil effects of Kuja Dosha are cancelled.", "cancel"),
              V("S2", "When Saturn, Rahu, Ketu or the Sun shares the sign with Mars, the traditional severity rises further", "intensify")]),
        item("saturn-aspect", "Saturn aspects Mars", asp(6, 2),
             [V("S1", "Where it aspects Mars, the impulsive quality the dosha is concerned with is held in check, and several schools treat this as mitigating.", "reduce")]),
        item("moon-with-mars", "Moon conjunct Mars", same(1, 2),
             [V("S1", "A strong Moon in conjunction is read similarly, softening rather than removing.", "reduce"),
              V("S3", "So also, Moon and Kuja in conjunction assure that no evil isproduced due to Kuja Dosha.", "cancel"),
              V("S2", "Moon conjunct Mars", "reduce")]),
        item("debilitated", "Mars debilitated (Cancer)", dig(2, ["debilitated"]),
             [V("S2", "debilitated Mars (texts genuinely disagree on this one)", "reduce"),
              V("S5", "The Muhurta Chintamani is cited for a version of this rule for Mars in the 4th and 7th houses, which also includes Cancer, Mars's sign of debilitation.", "cancel")]),
        item("seventh-venus", "7th lord strong and Venus well placed", ALL(dig(L(7), STRONG), dig(5, STRONG)),
             [V("S1", "Where the seventh lord is strong and Venus is well placed, the chart supports marriage regardless of where Mars sits.", "reduce")],
             interp="“Strong / well placed” read as own sign, moolatrikona or exaltation."),
        item("age-28", "Dosha ends at age 28", None,
             [V("S2", "No classical text gives an age limit. ... We display it as a note, never as a rule.", "note"),
              V("S4", "I have only found this age clause in secondary compilations and have not traced it to a primary verse I can cite with confidence.", "note"),
              V("S1", "Treat this as the softest of the conditions. It is practice convention rather than a firm rule", "note")], apply=False),
        item("tuesday", "Born on a Tuesday", None,
             [V("S2", "A folk rule that appears on some sites without any classical citation we could trace. Not applied.", "note")], apply=False),
        item("nak-exempt", "South Indian nakshatra exemptions (13 nakshatras; the source names only Ashwini, Pushya, Swati, Revati)", nak(1, [0, 7, 14, 26]),
             [V("S2", "The South Indian parihara tradition exempts births under thirteen nakshatras including Ashwini, Pushya, Swati and Revati. Regional, respectable, and shown as a note when it matches your chart.", "note")],
             interp="Only the four nakshatras the source names are checked (Moon's nakshatra); the other nine are not named and are not guessed.", apply=False),
        item("both-partners", "Both partners Manglik (matching only)", None,
             [V("S2", "It applies to couples, not to an individual chart, so it appears in guidance rather than in the verdict.", "note"),
              V("S4", "If the two people being matched both carry the doṣa, it is cancelled.", "note")], apply=False),
    ],
    "timing": {"dasha": [2], "views": [GENERIC_TIMING]},
    "app_overlap": "The app's own Manglik check lives in Marriage matching (Kuta Milan); it counts Lagna/Moon/Venus and notes own/exalted Mars. This section applies the full cited cancellation list.",
})

# 2. Kemadruma ------------------------------------------------------------------
RULES.append({
    "id": "WR-KEMADRUMA", "name": "Kemadruma Yoga", "kind": "dosha", "tone": "bad", "aliases": ["Kemadruma"],
    "area": "Mind, support, finances",
    "formation": {"text": "No planet other than the Sun, Rahu and Ketu in the 2nd or 12th sign from the Moon.",
                  "c": NOT(occ([2, 12], 1, [2, 3, 4, 5, 6])),
                  "views": [V("S6", "Kemadruma yoga forms when no planet other than the Sun, Rahu and Ketu is in the 2nd or 12th sign from the Moon."),
                            V("S9", "Kemadruma is in BPHS at 37.11-13, in the Lunar Yogas chapter with Sunapha, Anapha and Duradhara")]},
    "variants": [
        item("strict-kendra", "Stricter definition: also no planet in a kendra from the Moon", ALL(NOT(occ([2, 12], 1, [2, 3, 4, 5, 6])), NOT(occ([1, 4, 7, 10], 1, [0, 2, 3, 4, 5, 6]))),
             [V("S9", "(3) no planet sits in a kendra from the Moon (1st, 4th, 7th, 10th from the Moon). All three conditions must hold simultaneously.")]),
    ],
    "strength": [
        item("moon-dusthana", "Moon in a dusthana (6, 8, 12)", inH(1, DUS),
             [V("S9", "The yoga is strongest in its negative effects when the Moon is in a dusthana (6, 8, 12) without any cancellation.", "intensify")]),
        item("moon-weak", "Moon debilitated or waning", ANY(dig(1, ["debilitated"]), tithi(16, 30)),
             [V("S9", "strength in the negative sense increases when the Moon is also debilitated, waning, or closely afflicted by malefics", "intensify")]),
    ],
    "cancel": [
        item("kendra-lagna", "A planet (other than the Moon) in a kendra from the Lagna", occ(K, "lagna", [0, 2, 3, 4, 5, 6]),
             [V("S6", "Any planet other than the Moon in the 1st, 4th, 7th or 10th house", "cancel"),
              V("S8", "Presence of planets in kendras from the Lagna. When this happens, the adverse Kemadruma yields place to a highly benefic Kalpadruma yoga", "cancel"),
              V("S7", "If any Kendra from Lagna is occupied by planets, Kemadruma is cancelled.", "cancel")],
             interp="Sun to Saturn counted; Rahu/Ketu not counted (the formation itself leaves the nodes out)."),
        item("moon-kendra-lagna", "Moon in a kendra from the Lagna", inH(1, K),
             [V("S9", "BPHS builds one into the definition, a Moon in a kendra from the Lagna.", "cancel"),
              V("S10", "Phaladīpikā (6.5) says Kemadruma does not form when the Moon is in a kendra, is joined by a planet, or has a planet in a kendra from it", "cancel")]),
        item("kendra-moon", "Mars, Mercury, Jupiter, Venus or Saturn in a kendra from the Moon", occ(K, 1, [2, 3, 4, 5, 6]),
             [V("S6", "Any planet in the 1st, 4th, 7th or 10th sign counted from the Moon", "cancel"),
              V("S7", "If any planet other than the Sun occupies any Kendra from the Moon, Kemadruma is cancelled.", "cancel"),
              V("S8", "Presence of planets in kendras from the Moon.", "cancel")]),
        item("sun-kendra-moon", "Only the Sun in a kendra from the Moon", ALL(occ(K, 1, [0]), NOT(occ(K, 1, [2, 3, 4, 5, 6]))),
             [V("S6", "Any planet in the 1st, 4th, 7th or 10th sign counted from the Moon", "cancel"),
              V("S7", "If any planet other than the Sun occupies any Kendra from the Moon, Kemadruma is cancelled.", "note")]),
        item("moon-joined", "A planet in the same sign as the Moon", occ([1], 1, [0, 2, 3, 4, 5, 6]),
             [V("S6", "A planet in the same sign as the Moon", "cancel"),
              V("S10", "is joined by a planet", "cancel")]),
        item("jupiter-aspect", "Jupiter aspects the Moon", asp(4, 1),
             [V("S6", "Jupiter aspecting the Moon (5th, 7th or 9th aspect)", "cancel"),
              V("S9", "the Moon aspected by Jupiter or Venus, the Moon conjunct a benefic, and a full Moon by paksha bala, are practitioner rules without a verse behind them in these three texts.", "note")]),
        item("strong-moon", "Strong Moon: own sign / exaltation, or high paksha bala (Shukla 11 to Krishna 5)", ANY(dig(1, ["own", "exalted"]), tithi(11, 20)),
             [V("S6", "A bright, waxing Moon, or the Moon in its own sign or exaltation", "cancel"),
              V("S10", "High Paksha Bala The Moon is strong and bright (Shukla Paksha 11 to Krishna Paksha 05).", "cancel")]),
        item("moon-kendra-jup", "Moon in a kendra and aspected by Jupiter", ALL(inH(1, K), asp(4, 1)),
             [V("S7", "If the Moon is placed in a Kendra (1st, 4th, 7th, 10th) and Jupiter aspects the Moon, Kemadruma is cancelled.", "cancel")]),
        item("venus-jup-kendra", "Venus aspected by Jupiter from a kendra", ALL(asp(4, 5), inH(4, K)),
             [V("S7", "If Venus is aspected by Jupiter from a Kendra, Kemadruma gets cancelled.", "cancel")]),
        item("full-moon-lagna", "Full Moon in the Lagna with a benefic", ALL(inH(1, [1]), tithi(15, 15), same(1, BEN3)),
             [V("S7", "If the Full Moon is conjoined with benefic planets and placed in Lagna, Kemadruma is cancelled.", "cancel"),
              V("S8", "A full Moon occupying the Lagna in conjunction with a benefic planet.", "cancel")]),
        item("moon-exalted-10", "Moon exalted in the 10th and aspected by a benefic", ALL(inH(1, [10]), dig(1, ["exalted"]), asp(BEN3, 1)),
             [V("S8", "The Moon exalted in the tenth house and aspected by a benefic.", "cancel")]),
    ],
    "not_encoded": [
        {"text": "Moon in the Navamsa in exaltation or 'the house of a very friendly planet', aspected by Jupiter (S8 g)", "reason": "'very friendly' is not defined by the source and the aspect frame (D1 or D9) is not stated."},
        {"text": "All planets aspecting the Moon (S8 c; S10 'Planets aspect the Moon')", "reason": "Sources differ between 'all planets' and 'planets'; not applied to avoid guessing."},
    ],
    "timing": {"dasha": [1], "views": [V("S6", "Like other Moon yogas, Kemadruma is felt most: in the Moon’s own dasa (10 years in the Vimshottari system) and Moon bhuktis; during long transits of Saturn over the natal Moon, such as Sade Sati")]},
    "app_overlap": "Also checked by the app's core yoga rules and the encyclopedia (GDYE); this section applies the web cancellation list with each source's stance.",
})

# 3. Gaja Kesari ----------------------------------------------------------------
RULES.append({
    "id": "WR-GAJAKESARI", "name": "Gaja Kesari Yoga", "kind": "yoga", "tone": "good", "aliases": ["Gajakesari", "Gaja Kesari", "Gaja-Kesari"],
    "area": "Status, wisdom, reputation",
    "formation": {"text": "Jupiter in the 1st, 4th, 7th or 10th sign counted from the Moon.", "c": inH(4, K, 1),
                  "views": [V("S19", "This yoga forms when Jupiter is in the same house as the Moon, or in the 4th, 7th, or 10th house from the Moon"),
                            V("S69", "Gaja Kesari yoga forms when Jupiter stands in a kendra, an angle, counted from the Moon: the 1st, 4th, 7th, or 10th sign")]},
    "variants": [
        item("bphs-strict", "BPHS 36.3-4 (stricter): Jupiter in a kendra from Lagna or Moon, joined or aspected by another benefic, not debilitated, combust or in an enemy sign",
             ALL(ANY(inH(4, K, "lagna"), inH(4, K, 1)), ca([1, 3, 5], 4), NOT(dig(4, ["debilitated"])), NOT(combust(4)), NOT(dig(4, ["rel-1", "rel-2"]))),
             [V("S17", "at 36.3-4 Jupiter must be in an angle from the ascendant or from the Moon, must be conjunct or aspected by another benefic, and must at the same time avoid debilitation, combustion and an inimical sign.")],
             interp="'Another benefic' = Moon, Mercury or Venus."),
    ],
    "strength": [
        item("jup-dignified", "Jupiter in own sign or exalted", dig(4, STRONG), [V("S18", "Jupiter in its own signs (Sagittarius, Pisces) or in Cancer (exaltation): This is the clearest amplifier.", "support")]),
        item("moon-dignified", "Moon in own sign or exalted", dig(1, ["own", "exalted"]), [V("S18", "Moon in its own sign (Cancer) or exaltation (Taurus): A strong Moon is a better receiver.", "support")]),
        item("1st-10th", "Jupiter 1st or 10th from the Moon", inH(4, [1, 10], 1), [V("S18", "The kendra involved being the 1st or 10th from Moon: These two angles tend to deliver more tangible worldly results than the 4th or 7th", "support")]),
        item("benefic-aspect", "Venus or Mercury aspects Jupiter", asp([3, 5], 4), [V("S17", "Aspects from other benefics (Venus, Mercury) onto the Jupiter-Moon configuration further strengthen it.", "support")]),
        item("waxing", "Moon waxing", tithi(1, 15), [V("S69", "For the Moon: is it bright, waxing rather than newly dark?", "support")]),
    ],
    "cancel": [
        item("jup-debilitated", "Jupiter debilitated (Capricorn)", dig(4, ["debilitated"]),
             [V("S16", "Debilitation without Neecha Bhanga (cancellation of debilitation) is another clear cancellation.", "cancel"),
              V("S69", "The yoga still forms, since the rule only counts the angle from the Moon, but a debilitated Jupiter, in sidereal Capricorn, gives a muted version of the promise.", "reduce")]),
        item("jup-combust", "Jupiter combust", combust(4),
             [V("S16", "Combustion is the most commonly overlooked killer.", "cancel"),
              V("S17", "Cancelling factors include: ... Jupiter being combust or retrograde in 6/8/12", "cancel"),
              V("S19", "If either planet is weak, combust, or affected by malefics, the yoga’s power drops or disappears.", "reduce")]),
        item("jup-enemy", "Jupiter in an enemy sign", dig(4, ["rel-1", "rel-2"]),
             [V("S16", "Where the yoga breaks down is Guru in enemy or debilitation signs.", "cancel"),
              V("S19", "Jupiter is weak (debilitated, combust—very close to the Sun, retrograde, or in enemy sign).", "reduce")]),
        item("moon-near-sun", "Moon within 5° of the Sun", sep(1, 0, 5),
             [V("S17", "Cancelling factors include: the Moon being weak (within five degrees of the Sun", "cancel")]),
        item("moon-debilitated", "Moon debilitated (Scorpio)", dig(1, ["debilitated"]),
             [V("S17", "debilitated in Scorpio without neechabhanga", "cancel"),
              V("S19", "The Moon is weak (debilitated, waning, very close to Rahu/Ketu, or afflicted by Saturn or Mars).", "reduce")]),
        item("node-contact", "Jupiter or the Moon in the same sign as Rahu or Ketu", ANY(same(4, [7, 8]), same(1, [7, 8])),
             [V("S17", "close conjunction of either planet with Rahu or Ketu", "cancel"),
              V("S16", "Heavy affliction by Rahu (especially conjunction) distorts Guru's significations", "reduce")]),
        item("dusthana", "Jupiter or the Moon in the 6th, 8th or 12th from the Lagna", ANY(inH(4, DUS), inH(1, DUS)),
             [V("S19", "Either planet is in the 6th, 8th, or 12th house (called dusthana houses).", "reduce"),
              V("S18", "Combustion of Jupiter or placement in the 6th, 8th, or 12th from the Ascendant (while still in a kendra from Moon) also reduces real-world impact significantly.", "reduce")]),
    ],
    "timing": {"dasha": [4, 1], "views": [V("S18", "Jupiter Mahadasha: The most direct trigger."), V("S17", "Most often in the second half of life, particularly during Jupiter or Moon Mahadashas.")],
               "notes": [{"text": "Retrograde Jupiter: not a cancellation, recognition tends to come later.", "c": retro(4), "views": [V("S18", "Jupiter retrograde: Not a cancellation, but retrograde Jupiter often produces delayed recognition — the influence arrives, but later than expected.")]}]},
    "app_overlap": "Also detected by the app's core rules and GDYE. This section adds the web cancellation views (some sites cancel, others only weaken).",
})

# 4. Neecha Bhanga ---------------------------------------------------------------
NB_F = [
    item("F1a", "Lord of the debilitation sign in a kendra from the Lagna or the Moon (Phaladeepika 7.26)", ANY(inH("Xdisp", K), inH("Xdisp", K, 1)),
         [V("S21", "The lord of the debilitation sign, or the planet that is exalted in that sign, is in a Kendra house (1st, 4th, 7th, or 10th) from the Ascendant or Moon.", "support"),
          V("S20", "The dispositor (lord of the sign where the planet is debilitated) sits in a kendra (1/4/7/10) from the Lagna or the Moon.", "support"),
          V("S22", "The lord of the sign in which the graha is debilitated occupies a kendra from the Lagna or from the Moon.", "support")]),
    item("F1b", "Planet exalted in that sign in a kendra from the Lagna or the Moon (Phaladeepika 7.26)", ANY(inH("Xexin", K), inH("Xexin", K, 1)),
         [V("S21", "Mars is debilitated in Cancer. The Moon rules Cancer, and Jupiter is exalted there. If the Moon or Jupiter is in a Kendra from the Lagna or Moon, this formulation applies.", "support"),
          V("S22", "The graha that would be exalted in that same sign occupies a kendra from the Lagna or from the Moon.", "support")],
         interp="For the Moon (debilitated in Scorpio) no visible graha is exalted there; S21: 'No planet among the seven visible grahas has a standard exaltation in Scorpio.' The item is then not applicable."),
    item("F2", "Lord of the debilitation sign and lord of the planet's exaltation sign in mutual kendras (Phaladeepika 7.27)", relH("Xdisp", "XexLord", K),
         [V("S21", "The lord of the debilitation sign and the lord of the debilitated planet's own exaltation sign are in Kendra positions from each other.", "support")]),
    item("F3", "Lord of the debilitation sign aspects the debilitated planet (Phaladeepika 7.28)", asp("Xdisp", "X"),
         [V("S21", "verse 28 requires an aspect from the lord of the debilitation sign. It does not say that an aspect from the lord of the planet's exaltation sign is enough.", "support"),
          V("S22", "The debilitated graha is aspected by the lord of its own sign of debilitation.", "support")]),
    item("F4", "Lord of the debilitation sign or of the exaltation sign in a kendra from the Lagna or the Moon (Phaladeepika 7.29)",
         ANY(inH("Xdisp", K), inH("Xdisp", K, 1), inH("XexLord", K), inH("XexLord", K, 1)),
         [V("S21", "The lord of the debilitation sign, or the lord of the debilitated planet's exaltation sign, is in a Kendra from the Ascendant or Moon.", "support"),
          V("S23", "the dispositor, the planet exalted in the debilitation sign, or the lord of the planet’s exaltation sign in a kendra from the Lagna or Moon", "support")]),
    item("F5", "The debilitated planet itself in a kendra from the Lagna or the Moon (Phaladeepika 7.30 note)", ANY(inH("X", K), inH("X", K, 1)),
         [V("S21", "If the debilitated planet occupies the 1st, 4th, 7th, or 10th house from the Ascendant or Moon, this formulation applies.", "support"),
          V("S22", "The debilitated graha occupies a kendra from the Lagna while the Lagna lord is strong.", "support")]),
]
NB_LATER = [
    item("exin-aspect", "Planet exalted in that sign conjunct or aspecting the debilitated planet", ca("Xexin", "X"),
         [V("S22", "The debilitated graha is aspected by the graha that is exalted in that sign.", "support"),
          V("S20", "The debilitated planet is aspected by or conjunct its dispositor, or the planet exalted in that sign.", "support")]),
    item("d9", "Exalted (or own sign) in the Navamsa", d9("X", ["exalted", "own"]),
         [V("S22", "The debilitated graha attains exaltation, or its own sign, in the navāṁśa.", "support"),
          V("S23", "Later practice / contested: ... exalted in the navamsa (D9)", "note")]),
    item("retro", "Debilitated planet retrograde", retro("X"),
         [V("S22", "The debilitated graha is retrograde.", "support"),
          V("S23", "the retrograde reading (Uttara Kalamrita) is flagged separately as contested, since its sources disagree", "note")]),
    item("disp-conj", "Conjunct its dispositor", same("Xdisp", "X"),
         [V("S23", "conjunct its dispositor or a planet exalted in its sign", "note"),
          V("S20", "The debilitated planet is aspected by or conjunct its dispositor", "support")]),
]
RULES.append({
    "id": "WR-NEECHABHANGA", "name": "Neecha Bhanga (cancellation of debilitation)", "kind": "yoga", "tone": "good", "aliases": ["Neecha Bhanga", "Neechabhanga", "Neech Bhang"],
    "area": "The debilitated planet's own significations",
    "each": {"planets": SEVEN, "when": dig("X", ["debilitated"])},
    "formation": {"text": "A debilitated planet with at least one of the five Phaladeepika 7.26-30 formulations true.",
                  "c": ALL(dig("X", ["debilitated"]), ANY(*[f["c"] for f in NB_F])),
                  "views": [V("S21", "The note after verse 30 gives five kinds of Neecha Bhanga. ... Treat them as five source formulations, not five points to add mechanically.")]},
    "variants": [item("later-only", "Cancelled only by later-practice conditions (none of the five formulations true)",
                      ALL(dig("X", ["debilitated"]), NOT(ANY(*[f["c"] for f in NB_F])), ANY(*[f["c"] for f in NB_LATER])),
                      [V("S23", "Later practice / contested: the planet conjunct or aspected by its exaltation lord, exalted in the navamsa (D9), in parivartana with its dispositor, conjunct its dispositor or a planet exalted in its sign, retrograde (contested)", "note")])],
    "grader": {"type": "count", "views": [V("S22", "Two conditions met is a stronger case than one, and every classical commentator treats it that way even though none of them state a scoring rule."),
                                          V("S23", "lists which fire (grouped by source, never summed into a strength score)")]},
    "strength": NB_F + NB_LATER,
    "cancel": [],
    "timing": {"dasha": ["X"], "views": [V("S20", "Like all yogas, Neech Bhang fruits during the dasha and antardasha of the planet involved (and its associated planets), confirmed by transits."),
                                          V("S20", "Struggle usually comes first. The debilitation is real before it’s cancelled, so early-life difficulty in that planet’s area is common; the elevation follows.")]},
    "app_overlap": "The Planet delivery section (GDPD) shows the app engine's own NB1-NB4 checks; this section shows the five Phaladeepika formulations and later-practice conditions source by source.",
})

# 5. Viparita Raja Yoga ----------------------------------------------------------
VRY_NAMES = {6: "Harsha", 8: "Sarala", 12: "Vimala"}
RULES.append({
    "id": "WR-VIPARITA", "name": "Viparita Raja Yoga (Harsha / Sarala / Vimala)", "kind": "yoga", "tone": "good", "aliases": ["Viparita", "Vipreet", "Harsha", "Sarala", "Vimala"],
    "area": "Rise through adversity",
    "each": {"lords": [6, 8, 12], "names": VRY_NAMES},
    "formation": {"text": "Lord of the 6th, 8th or 12th placed in the 6th, 8th or 12th house.", "c": inH("X", DUS),
                  "views": [V("S24", "the lord of the 6th, 8th or 12th house sits in one of those same three houses"),
                            V("S27", "6th lord in the 8th or 12th house = Harsha Yoga 2. 8th lord in the 6th or 12th house = Sarala Yoga 3. 12th lord in the 6th or 8th house = Vimala Yoga")]},
    "variants": [
        item("phaladeepika", "Phaladeepika condition: the 6th house under a natural malefic (occupation or aspect)", ALL(inH("X", DUS), ANY(occ([6], "lagna", MAL), aspH(MAL, 6))),
             [V("S26", "provided that the sixth house comes under the influence of at least a natural malefic planet either by occupancy or by aspect.")]),
        item("rajadhirajeshwara", "Uttara Kalamrita 4: 8th lord in 6/12, 6th lord in 8/12 and 12th lord in 6/8 together (Rajadhirajeshwara)",
             ALL(inH(L(8), [6, 12]), inH(L(6), [8, 12]), inH(L(12), [6, 8])),
             [V("S26", "The lord of the eighth is either in the sixth or twelfth house, the lord of the sixth is in the eighth or twelfth house and the lord of the twelfth house is in the sixth or eighth house then a powerful Vipreet Rajyoga known as Rajadhirajeshwara Yoga results")]),
    ],
    "strength": [
        item("dignified", "Forming planet in own sign or exalted inside the dusthana", dig("X", STRONG),
             [V("S28", "Placement in their own sign or an exaltation sign inside a dusthana house significantly amplifies the effect.", "support"),
              V("S24", "In its own dusthana (6th lord in the 6th, 8th lord in the 8th, 12th lord in the 12th) | The classic form, graded very strong", "support")]),
    ],
    "cancel": [
        item("own-dusthana", "Lord sits in its own dusthana (6th lord in 6th etc.) - is that the yoga?", inH("X", "Xown"),
             [V("S24", "Some definitions count only a lord placed in a different dusthana ... Others include the lord sitting in its own dusthana. Nyovah includes both and grades the own-house case higher.", "note"),
              V("S27", "Classical texts do not count these placements as Vipreet Raj Yoga; they are simply the dusthana lords in their own domains", "cancel")]),
        item("good-lordship", "The forming planet also owns a kendra or trikona", alsoOwns("X", [1, 4, 5, 7, 9, 10]),
             [V("S25", "If the duḥsthāna lord in question also owns a kendra or a trikoṇa, then damaging it damages something you very much do need, and the clean reversal is gone.", "cancel"),
              V("S27", "The yoga-forming planet should not simultaneously be a major kendra or trikona lord for the ascendant", "reduce"),
              V("S28", "If one of the dusthana lords simultaneously rules a kendra or trikona house as a functional benefic for that ascendant, ... part of the yoga logic weakens", "reduce")]),
        item("combust4", "Forming planet within 4° of the Sun", sep("X", 0, 4),
             [V("S28", "Combustion within four degrees of the Sun neutralises the planet's capacity to deliver results.", "cancel")]),
        item("debilitated", "Forming planet debilitated", dig("X", ["debilitated"]),
             [V("S28", "They should not be debilitated unless a neecha-bhanga also exists in the chart.", "reduce")]),
    ],
    "timing": {"dasha": ["X"], "views": [V("S24", "The yoga is expected to show up mainly in the Mahadasha and Antardasha of the planet that forms it"), GENERIC_TIMING]},
    "app_overlap": "The app's core rules and GDYE also list Viparita yogas; the disputed own-house case and the kendra/trikona-lordship objection are shown here.",
})

# 6. Parivartana -----------------------------------------------------------------
RULES.append({
    "id": "WR-PARIVARTANA", "name": "Parivartana (sign exchange): Maha / Khala / Dainya", "kind": "yoga", "tone": "mixed", "aliases": ["Parivartana", "Maha Yoga", "Khala", "Dainya"],
    "area": "The two exchanged houses",
    "each": {"exchange": True},
    "formation": {"text": "Two planets each in the other's sign. Maha: lords of 1, 2, 4, 5, 7, 9, 10, 11; Khala: the 3rd lord with one of those; Dainya: a 6th, 8th or 12th lord involved.",
                  "c": {"t": "exchX"},
                  "views": [V("S63", "28 + 30 + 8 = 66, so every possible exchange falls into exactly one group."),
                            V("S65", "The mutual exchange of signs between lords of favourable bhavas viz the lords of the 2nd, the kendras, the trikonas and the 11th bhava, produce twenty-eight auspicious yogas known as Maha yogas")]},
    "variants": [],
    "strength": [
        item("dignity", "One of the two exchanging planets debilitated (gains less)", ANY(dig("X", ["debilitated"]), dig("Y", ["debilitated"])),
             [V("S63", "A planet that is debilitated in the exchange sign still gains from the link, but less.", "intensify")]),
    ],
    "cancel": [
        item("uk-dusthana", "Exchange between two dusthana lords (6/8/12) with no other planet involved", {"t": "exchDus"},
             [V("S65", "Kalidasa in his Uttara Kalamrita (vide verse IV.22) offers a slightly differing view; he states that mutual exchange of signs between the lords of the 6th, the 8th and the 12th confer good results provided they are not associated with the lords of other bhavas", "reduce"),
              V("S64", "By Phaladeepika it is Dainya; by Uttara Kalamrita the native may be a king.", "note")],
             interp="'Not associated' read as: no other planet in either sign and no other planet aspecting either planet."),
    ],
    "timing": {"dasha": ["X", "Y"], "views": [V("S28", "If a parivartana exists between the 8th and 12th lords, both their dashas become important windows."), GENERIC_TIMING]},
    "app_overlap": "The app's core rules list exchanges in the 'Exchange' category; the Maha/Khala/Dainya split and the Uttara Kalamrita counter-view are added here.",
})

# 7. Kala Sarpa ------------------------------------------------------------------
RULES.append({
    "id": "WR-KALASARPA", "name": "Kala Sarpa Yoga / Kaal Sarp Dosh", "kind": "dosha", "tone": "bad", "aliases": ["Kala Sarpa", "Kaal Sarp", "Kalsarp"],
    "area": "Whole chart (nodal axis)",
    "formation": {"text": "All seven planets (Sun to Saturn) on one side of the Rahu-Ketu axis, by longitude.", "c": {"t": "kalaSarpa"},
                  "views": [V("S11", "All seven classical grahas (Surya, Chandra, Mangal, Budha, Guru, Shukra, Shani) are placed on one side of the Rahu-Ketu axis."),
                            V("S12", "Kaal Sarp is formed when all seven of the classical planets — Sun, Moon, Mars, Mercury, Jupiter, Venus and Saturn — fall on one side of the axis running between Rahu and Ketu.")]},
    "variants": [
        item("partial-6", "Partial: six planets enclosed, one outside", {"t": "kalaSarpaPartial"},
             [V("S11", "Partial Kala Sarpa: six grahas within the semicircle with one outlier graha placed on the opposite side. Strict practitioners refuse to call this Kala Sarpa at all.")]),
    ],
    "grader": {"type": "kalasarpa", "views": [
        V("S14", "A âperfect yoga is when (a) Rahu and Ketu occupy their opposing signs and have no association with any other planet; (b) the sapta grahas, Sun to Saturn, lie exclusively within the Rahu/Ketu axis ... and (c) each of the signs holds at least one of the seven planets."),
        V("S11", "These twelve names are not uniformly attested across sources, and different commentators give different correspondences."),
        V("S13", "Some astrologers also consider the \"ascending\" form (planets moving from Rahu toward Ketu) as more challenging than the \"descending\" form (planets moving from Ketu toward Rahu)."),
        V("S15", "When all planets move from Rahu toward Ketu (clockwise in the South Indian chart), it's called Ascending Kaal Sarp Yoga — considered slightly more favorable")]},
    "strength": [
        item("lum-node", "Sun or Moon in the same sign as a node", ANY(same(0, [7, 8]), same(1, [7, 8])),
             [V("S14", "Are the Sun or Moon associated with the nodes? Even in the absence of an eclipse, the alignment of the nodes on either luminary is negative.", "intensify")]),
        item("mars-sat-aspect", "Mars or Saturn aspects a node", ANY(asp(2, [7, 8]), asp(6, [7, 8])),
             [V("S14", "Do Mars or Saturn aspect the nodes? The influence of malefics has a negative effect, further aggravating the nature of the nodes.", "intensify")]),
    ],
    "cancel": [
        item("jupiter", "Jupiter aspects Rahu or Ketu", ANY(asp(4, 7), asp(4, 8)),
             [V("S11", "Aspect of Guru on the Rahu-Ketu axis, which tempers the yoga substantially.", "reduce"),
              V("S15", "Kaal Sarp Dosh is cancelled (nullified) when: ... Jupiter aspects Rahu or Ketu directly", "cancel"),
              V("S13", "If a strong benefic (Jupiter, Venus) aspects Rahu or Ketu, the malefic effects are significantly reduced", "reduce")]),
        item("planet-on-node", "A planet in the same sign as Rahu or Ketu", ANY(*[same(p, [7, 8]) for p in SEVEN]),
             [V("S15", "Kaal Sarp Dosh is cancelled (nullified) when: any planet is conjunct Rahu or Ketu (breaks the hemming)", "cancel"),
              V("S13", "If any planet is conjunct Rahu or Ketu (in the same sign), some astrologers consider the yoga broken", "cancel"),
              V("S14", "A âpartialâ yoga is when the seven planets gather exclusively on one side or the other of the Rahu/Ketu axis but one (or more) of the planets is in one (or both) of the signs occupied by the nodes.", "reduce")]),
        item("node-exalted", "Rahu in Taurus/Gemini or Ketu in Scorpio/Sagittarius (node 'exaltation' - disputed signs)", ANY(inS(7, [1, 2]), inS(8, [7, 8])),
             [V("S13", "If Rahu or Ketu are in their exaltation signs, the yoga may actually give positive results — though which signs those are is disputed: the commoner reckoning exalts Rahu in Taurus and Ketu in Scorpio, while other authorities name Gemini and Sagittarius instead", "reduce"),
              V("S11", "Dignity of Rahu or Ketu in their own or exalted signs (Rahu in Mithuna or Vrishabha; Ketu in Dhanu or Vrischika, with some variation across sources).", "reduce")]),
        item("lagna-lord", "Lagna lord exalted or in own sign", dig(L(1), STRONG),
             [V("S12", "An exalted or own-sign lagna lord. A strong ascendant lord is read as carrying the chart through the constraint.", "reduce"),
              V("S13", "If the Lagna lord is very strong (exalted, Vargottama, or in own sign), the native has sufficient strength to overcome Kaal Sarp effects", "reduce")]),
        item("benefic-kendra", "Jupiter or Venus strong in the 1st, 4th, 5th, 7th, 9th or 10th", ANY(ALL(inH(4, [1, 4, 5, 7, 9, 10]), dig(4, STRONG)), ALL(inH(5, [1, 4, 5, 7, 9, 10]), dig(5, STRONG))),
             [V("S12", "Jupiter or Venus well placed in the 1st, 4th, 5th, 7th, 9th or 10th is held to substantially reduce the effect.", "reduce")],
             interp="'Well placed' read as own sign, moolatrikona or exaltation."),
        item("upachaya", "Rahu or Ketu in the 3rd, 6th or 11th", ANY(inH(7, [3, 6, 11]), inH(8, [3, 6, 11])),
             [V("S12", "Rahu or Ketu in the 3rd, 6th or 11th. The upachaya houses, where a malefic grows into strength rather than obstruction.", "reduce")]),
        item("any-dignified", "Any planet exalted or in own sign", ANY(*[dig(p, STRONG) for p in SEVEN]),
             [V("S15", "any planet is in exaltation or own sign (strength overcomes the serpent's grip)", "cancel")]),
        item("not-classical", "Not named in BPHS or Phaladeepika", None,
             [V("S15", "Classical texts like Brihat Parashara Hora Shastra and Phaladeepika do not mention it by name", "note")], apply=False),
    ],
    "timing": {"dasha": [7, 8], "transit": "nodalReturn",
               "views": [V("S15", "It activates most strongly during Rahu or Ketu Mahadasha/Antardasha periods, during eclipses (especially those falling on your natal Rahu-Ketu axis), and when transiting Rahu-Ketu return to their natal positions (approximately every 18.6 years).")],
               "notes": [{"text": "Intensity said to fall with age", "c": None, "views": [V("S13", "The yoga's intensity reduces with age — effects are strongest before age 33 and diminish significantly after age 48", "note")]}]},
    "app_overlap": "The app's core rules include a Kala Sarpa check; GDYE has it under the encyclopedia. Classes, direction naming conflicts and cancellations are shown here.",
})

# 8. Guru Chandal -----------------------------------------------------------------
RULES.append({
    "id": "WR-GURUCHANDAL", "name": "Guru Chandal Yoga (Jupiter with Rahu)", "kind": "dosha", "tone": "bad", "aliases": ["Guru Chandal", "Guru Chandala"],
    "area": "Beliefs, teachers, ethics, children",
    "formation": {"text": "Jupiter in the same sign as Rahu.", "c": same(4, 7),
                  "views": [V("S29", "Guru Chandal Yog is Jupiter sharing a sign with Rahu. That is the whole classical condition."),
                            V("S33", "When Jupiter and Rahu occupy the same sign in a natal chart, classical texts call it Guru Chandala Yoga")]},
    "variants": [
        item("rahu-aspect", "Diluted form: Rahu aspects Jupiter (no conjunction)", ALL(NOT(same(4, 7)), asp(7, 4)),
             [V("S30", "Aspect form: Brihaspati aspected by Rahu (the 5th and 9th aspects of Rahu, per some commentators) without conjunction. This is a diluted form, and some practitioners do not consider it Guru Chandal at all.")]),
        item("ketu", "Jupiter with Ketu (several authorities give it a different name and reading)", same(4, 8),
             [V("S29", "With Ketu several authorities give it a different name and a different reading altogether - Rahu amplifies, Ketu subtracts.")]),
    ],
    "grader": {"type": "orb", "a": 4, "b": 7, "bands": [
        {"s": "S29", "q": "beyond about twelve degrees most astrologers read it as loose", "cuts": [[12, "close (≤12°)"], [999, "loose (>12°)"]]},
        {"s": "S33", "q": "Within 5 degrees, the conjunction is tight ... Between 5 and 15 degrees in the same sign, the conjunction still functions ... Beyond 15 degrees apart, the conjunction is weak", "cuts": [[5, "tight (≤5°)"], [15, "functioning (5–15°)"], [999, "weak (>15°)"]]}]},
    "strength": [
        item("cap", "Jupiter debilitated in Capricorn", dig(4, ["debilitated"]),
             [V("S33", "In Capricorn (Jupiter's debilitation), the conjunction is most challenging", "intensify")]),
    ],
    "cancel": [
        item("jup-dignified", "Jupiter in own sign (Sagittarius, Pisces) or exalted (Cancer)", dig(4, STRONG),
             [V("S29", "Guru chandal yog cancellation is not a single rule but four softeners the texts accept: Jupiter in its own sign (Sagittarius, Pisces) or exalted (Cancer)", "reduce"),
              V("S30", "strong dignity of Guru in its own or exalted sign", "cancel")]),
        item("wide-gap", "Jupiter more than 12° from Rahu", sep(4, 7, None, 12),
             [V("S29", "the degree gap beyond twelve", "reduce")]),
        item("d9-strong", "Jupiter own or exalted in the Navamsa", d9(4, ["own", "exalted"]),
             [V("S29", "Jupiter’s strength in the Navamsa", "reduce")]),
        item("venus-aspect", "Venus aspects (or joins) the conjunction", ca(5, 4),
             [V("S29", "a benefic aspect on the conjunction (Venus or a strong Moon)", "reduce"),
              V("S30", "Traditional cancellation factors for Guru Chandal include the aspect of Shukra", "cancel")]),
        item("trikona", "Conjunction in the 5th or 9th house", inH(4, [5, 9]),
             [V("S30", "placement of the yoga in a trikona house (5, 9) where its dharmic dimension is structurally supported", "cancel")]),
        item("retro", "Jupiter retrograde", retro(4),
             [V("S30", "a Guru that is retrograde (which some commentators read as allowing the native to work the yoga internally rather than acting it out)", "reduce")]),
    ],
    "timing": {"dashaPairs": [[4, 7], [7, 4]], "dasha": [4, 7],
               "views": [V("S33", "The conjunction's full force is felt during the Jupiter mahadasha with Rahu antardasha, or its mirror — the Rahu mahadasha with Jupiter antardasha.")]},
})

# 9. Grahan dosha -----------------------------------------------------------------
RULES.append({
    "id": "WR-GRAHAN", "name": "Grahan Dosha (Sun or Moon with Rahu/Ketu)", "kind": "dosha", "tone": "bad", "aliases": ["Grahan", "Grahana"],
    "area": "Father / authority (Sun) or mind / mother (Moon)",
    "each": {"planets": [0, 1], "names": {0: "Surya Grahan", 1: "Chandra Grahan"}},
    "formation": {"text": "The Sun or the Moon in the same sign as Rahu or Ketu.", "c": same("X", [7, 8]),
                  "views": [V("S31", "Grahan Dosha is formed when the Sun or Moon is conjoined with Rahu or Ketu in the same sign")]},
    "variants": [item("orb10", "Closer-orb tradition: within 10° of the node", ANY(sep("X", 7, 10), sep("X", 8, 10)),
                      [V("S31", "Some traditions specify a closer orb requirement (within 8° or 10° of exact conjunction), while others accept same-sign placement as sufficient.")])],
    "grader": {"type": "orbNode", "bands": [{"s": "S31", "q": "A close conjunction (within 5° to 8° of exact same-degree placement) produces the strongest dosha effects. A wider conjunction (10° to 15° apart but still in the same sign) produces weaker effects.",
                                             "cuts": [[8, "strongest (≤8°)"], [15, "weaker (8–15°)"], [999, "minimal (>15°)"]]}]},
    "strength": [item("dusthana", "In the 6th, 8th or 12th house", inH("X", DUS), [V("S31", "Grahan Dosha occurring in trikona houses (1st, 5th, 9th) is generally considered weaker in destructive effect than the same conjunction in dussthana houses (6th, 8th, 12th).", "intensify")])],
    "cancel": [
        item("jupiter", "Jupiter aspects the luminary", asp(4, "X"),
             [V("S31", "Jupiter aspecting the Sun (in Surya Grahan Dosha) or the Moon (in Chandra Grahan Dosha) substantially cancels or mitigates the dosha’s effects.", "reduce")]),
        item("dignified", "Luminary in own sign or exalted", dig("X", ["own", "exalted", "moola"]),
             [V("S31", "The Sun placed in Leo (own sign) or Aries (exaltation) substantially reduces Surya Grahan Dosha effects ... The Moon placed in Cancer (own sign) or Taurus (exaltation, deepest at 3°) substantially reduces Chandra Grahan Dosha effects.", "reduce")]),
        item("trikona", "In the 1st, 5th or 9th house", inH("X", [1, 5, 9]),
             [V("S31", "Grahan Dosha occurring in trikona houses (1st, 5th, 9th) is generally considered weaker in destructive effect", "reduce")]),
    ],
    "timing": {"dasha": ["X", 7, 8], "views": [V("S31", "Grahan Dosha typically fructifies during dasha periods involving the planets in the configuration.")]},
})

# 10. Vish yoga -------------------------------------------------------------------
RULES.append({
    "id": "WR-VISH", "name": "Vish Yoga (Saturn with the Moon)", "kind": "dosha", "tone": "bad", "aliases": ["Vish Yoga", "Visha"],
    "area": "Mind, emotional life, mother",
    "formation": {"text": "Saturn and the Moon in the same sign.", "c": same(6, 1),
                  "views": [V("S57", "Saturn and Moon placed in the same sign constitute Vish Yoga regardless of the exact degree separation"),
                            V("S58", "Formation: Moon and Saturn are conjunct in the same sign, or Saturn occupies the Moon's 8th house.")]},
    "variants": [item("sat-8-moon", "Saturn in the 8th from the Moon", inH(6, [8], 1), [V("S58", "or Saturn occupies the Moon's 8th house.")]),
                 item("sat-aspect", "Saturn aspects the Moon", ALL(NOT(same(6, 1)), asp(6, 1)), [V("S57", "Vish Yoga ... is formed when Saturn and Moon are conjoined in the same sign, or when Saturn closely aspects the Moon.")])],
    "grader": {"type": "orb", "a": 6, "b": 1, "bands": [{"s": "S57", "q": "A close conjunction (within 5° to 10° of exact same-degree placement) produces the strongest effects. A wider conjunction (15° to 25° apart but still in the same sign) produces meaningfully weaker effects.",
                                                           "cuts": [[10, "strongest (≤10°)"], [15, "strong (10–15°)"], [999, "weaker (>15°)"]]}]},
    "strength": [],
    "cancel": [
        item("jupiter", "Jupiter aspects the Moon", asp(4, 1),
             [V("S57", "Jupiter aspecting the Moon or the sign containing the Saturn-Moon conjunction substantially cancels or mitigates Vish Yoga.", "reduce"),
              V("S58", "Jupiter aspecting the Moon dramatically reduces the Vish Yoga's psychological weight", "reduce")]),
        item("moon-dignified", "Moon in own sign or exalted", dig(1, ["own", "exalted", "moola"]),
             [V("S57", "The Moon placed in Cancer (own sign) or Taurus (exaltation, deepest at 3°) substantially reduces Vish Yoga effects", "reduce")]),
        item("sat-dignified", "Saturn in own sign or exalted", dig(6, STRONG),
             [V("S57", "Saturn placed in Capricorn or Aquarius (own signs) or Libra (exaltation, deepest at 20°) also reduces Vish Yoga effects.", "reduce"),
              V("S58", "Saturn in own sign or exaltation (Capricorn, Aquarius, Libra) functions more functionally, with less emotional toxicity", "reduce")]),
        item("good-houses", "Moon and Saturn in the 9th, 10th or 11th", ALL(inH(1, [9, 10, 11]), inH(6, [9, 10, 11])),
             [V("S58", "If both Moon and Saturn are in favorable houses (11th, 9th, 10th), material circumstances offset the psychological weight", "reduce")]),
    ],
    "timing": {"dasha": [1, 6], "views": [GENERIC_TIMING]},
})

# 11. Angarak ---------------------------------------------------------------------
RULES.append({
    "id": "WR-ANGARAK", "name": "Angarak Dosha (Mars with Rahu)", "kind": "dosha", "tone": "bad", "aliases": ["Angarak", "Angaraka"],
    "area": "Temper, accidents, conflict",
    "formation": {"text": "Mars and Rahu in the same house.", "c": same(2, 7), "views": [V("S58", "Formation: Mars and Rahu occupy the same house.")]},
    "variants": [], "strength": [],
    "cancel": [
        item("mars-own", "Mars in its own sign (Aries or Scorpio)", dig(2, ["own", "moola"]),
             [V("S58", "Two conditions cancel Angarak Dosha, transforming explosive energy into directed power: 1. Mars in its own sign (Aries or Scorpio)", "cancel")]),
        item("jupiter", "Jupiter aspects Mars", asp(4, 2), [V("S58", "2. Jupiter aspects Mars: Jupiter's wisdom casts a purifying light on the Angarak combination.", "cancel")]),
    ],
    "timing": {"dasha": [2, 7], "views": [GENERIC_TIMING]},
})

# 12. Shrapit ---------------------------------------------------------------------
RULES.append({
    "id": "WR-SHRAPIT", "name": "Shrapit Dosha (Saturn with Rahu)", "kind": "dosha", "tone": "bad", "aliases": ["Shrapit"],
    "area": "Delays, burdens",
    "formation": {"text": "Saturn with Rahu (same sign).", "c": same(6, 7),
                  "views": [V("S32", "Shrapit Dosha is formed by Shani (Saturn) with Rahu. Its name carries the idea of a curse, but the configuration does not show that anyone has cursed you.")]},
    "variants": [], "strength": [],
    "cancel": [
        item("sat-well", "Saturn well placed (own sign or exalted)", dig(6, STRONG), [V("S32", "A well-placed Guru in Guru Chandal, or a well-placed Shani in Shrapit, changes how the pairing is read.", "reduce")],
             interp="'Well placed' read as own sign, moolatrikona or exaltation."),
        item("jupiter", "Jupiter aspects the pair", asp(4, 6), [V("S32", "Guru's drishti on a difficult yuti is also commonly counted as support.", "reduce")]),
    ],
    "timing": {"dasha": [6, 7], "views": [GENERIC_TIMING]},
})

# 13. Pitra dosha -----------------------------------------------------------------
PITRA_IND = [
    item("sun-rahu", "Sun with Rahu", same(0, 7), [V("S66", "the Sun-Rahu conjunction, especially in the first, fifth, ninth or tenth house, considered the strongest signal", "support")]),
    item("sat-sun", "Saturn conjunct or aspecting the Sun", ca(6, 0), [V("S66", "Saturn conjunct, aspecting or exchanging with the Sun", "support")]),
    item("rahu-9", "Rahu in the 9th", inH(7, [9]), [V("S66", "Rahu in the ninth house", "support")]),
    item("l9-weak", "9th lord debilitated, combust or in 6/8/12", ANY(dig(L(9), ["debilitated"]), combust(L(9)), inH(L(9), DUS)), [V("S66", "the ninth lord debilitated, combust or placed in the sixth, eighth or twelfth house", "support")]),
    item("mal-9", "Two or more malefics in the 9th without a benefic aspect", ALL(occ([9], "lagna", MAL, 2), NOT(aspH(BEN3, 9))), [V("S66", "several malefics in the ninth house without a benefic aspect", "support")],
         interp="'Several' read as two or more."),
]
RULES.append({
    "id": "WR-PITRA", "name": "Pitra Dosha (ancestral affliction)", "kind": "dosha", "tone": "bad", "aliases": ["Pitra", "Pitru"],
    "area": "Father, lineage, fortune",
    "formation": {"text": "At least one recorded indicator: Sun-Rahu, Saturn on the Sun, Rahu in the 9th, a weak 9th lord, or malefics in the 9th.",
                  "c": ANY(*[i["c"] for i in PITRA_IND]),
                  "views": [V("S12", "It is indicated by affliction to the Sun, to the ninth house, or to the ninth lord, most often through conjunction with or aspect from Rahu, Ketu or Saturn."),
                            V("S67", "the named dosha itself is a practice-level assembly of classical chart ingredients rather than a verse-defined condition.")]},
    "variants": [item("two-indicators", "Several indicators coincide (some schools require this)", {"t": "countTrue", "items": [i["c"] for i in PITRA_IND], "min": 2},
                      [V("S66", "Some schools confirm the dosha only when several indicators coincide")])],
    "grader": {"type": "count", "views": [V("S66", "Some schools confirm the dosha only when several indicators coincide")]},
    "strength": PITRA_IND,
    "cancel": [
        item("jupiter", "Jupiter aspects the 9th house or the Sun", ANY(aspH(4, 9), asp(4, 0)), [V("S66", "Jupiter's aspect on the ninth house or the Sun; benefics in the ninth house; the Sun in its own sign, Leo, or exalted in Aries ... Any of these is said to weaken or void the dosha.", "reduce"), V("S12", "Jupiter aspecting the ninth house or the Sun. Jupiter's aspect is protective here as elsewhere.", "reduce")]),
        item("benefic-9", "A benefic in the 9th", occ([9], "lagna", BEN3), [V("S66", "benefics in the ninth house", "reduce")]),
        item("sun-dignified", "Sun in Leo or Aries", dig(0, STRONG), [V("S66", "the Sun in its own sign, Leo, or exalted in Aries", "reduce"), V("S12", "An exalted or own-sign Sun. The Sun in Simha or Mesha is not easily afflicted.", "reduce")]),
        item("l9-strong", "9th lord strong and unafflicted", ALL(dig(L(9), STRONG), NOT(ca([6, 7, 8], L(9)))), [V("S12", "A strong, unafflicted ninth lord. If the lord of the ninth is well placed and free of malefic influence, the affliction is read as substantially reduced.", "reduce")],
             interp="Strong = own/moolatrikona/exalted; unafflicted = Saturn, Rahu and Ketu neither join nor aspect it."),
    ],
    "timing": {"dasha": [0, 7, L(9)], "views": [GENERIC_TIMING]},
})

# 14. Shakata ---------------------------------------------------------------------
RULES.append({
    "id": "WR-SHAKATA", "name": "Shakata (Sakata) Yoga", "kind": "dosha", "tone": "bad", "aliases": ["Shakata", "Sakata", "Shakat"],
    "area": "Fluctuating fortune",
    "formation": {"text": "The Moon in the 6th, 8th or 12th sign counted from Jupiter.", "c": relH(4, 1, DUS),
                  "views": [V("S47", "If the Moon is in the 6th, 8th or 12th sign from Jupiter, Sakata yoga is formed."),
                            V("S48", "Shakat Yoga forms when the Moon is placed in the 6th, 8th, or 12th house from Jupiter's position.")]},
    "variants": [
        item("vaidyanatha", "Moon in the 6th or 8th from Jupiter only", relH(4, 1, [6, 8]),
             [V("S49", "According to Indian sage Vaidyanatha Dikshita, the Sakata Yoga arises when the Moon is found in the 6th or the 8th House from Jupiter in a Natal Chart.")]),
        item("jup-from-moon", "Jupiter in the 6th, 8th or 12th from the Moon", relH(1, 4, DUS), [V("S50", "Jupiter in 6th, 8th, or 12th from Moon.")]),
    ],
    "strength": [item("both-weak", "Jupiter and the Moon both weak (debilitated or Moon waning)", ALL(ANY(dig(4, ["debilitated"]), combust(4)), ANY(dig(1, ["debilitated"]), tithi(16, 30))),
                      [V("S47", "Stronger when both are weak and the Moon is dark or afflicted.", "intensify")])],
    "cancel": [
        item("moon-kendra", "Moon in a kendra from the Lagna", inH(1, K),
             [V("S47", "Cancelled when the Moon is in a kendra (1st, 4th, 7th, 10th) from the lagna — a rule given in the classical texts.", "cancel"),
              V("S48", "If the Moon is also placed in a kendra house (1st, 4th, 7th, or 10th) from the ascendant, the Shakat Yoga is cancelled.", "cancel"),
              V("S49", "The Sakata Yoga does not arise if the Moon is in a Kendra from the Ascendant even if he is in the 6th or the 8th from Jupiter.", "cancel")]),
        item("jup-kendra", "Jupiter in a kendra from the Lagna", inH(4, K), [V("S50", "Cancelled if Jupiter is in kendra from Lagna (even if in dusthana from Moon).", "cancel")]),
        item("moon-dignity", "Moon exalted, in its own sign or in a sign of Jupiter", ANY(dig(1, ["own", "exalted", "moola"]), inS(1, [8, 11])),
             [V("S49", "The Moon is in exaltation or in his own House or posited in the Houses owned by Jupiter though placed in the 6th or the 8th House from Jupiter. This planetary position not only nullifies the adverse effects of Sakata Yoga, but also generates the favourable Mukuta Yoga", "cancel"),
              V("S47", "Weaker when Jupiter or the Moon is in its own or exaltation sign, or the Moon is bright and waxing.", "reduce")]),
        item("mars-aspect", "Mars aspects the Moon", asp(2, 1), [V("S49", "If the Moon posited in the 6th or the 8th from Jupiter is aspected by Mars the Sakata Yoga gets cancelled.", "cancel")]),
        item("moon-rahu", "Moon with Rahu", same(1, 7), [V("S49", "If the Moon is conjunct with Rahu or is aspected by Jupiter when he is placed in the 6th or the 8th House from Jupiter Sakata Yoga gets nullified.", "cancel")]),
        item("full-moon", "Full Moon", tithi(15, 15), [V("S49", "The Full Moon in the 6th or the 8th House from Jupiter does not give rise to Sakata Yoga.", "cancel")]),
        item("jup-stronger", "Jupiter stronger than the Moon in Shadbala", {"t": "shadbalaGt", "a": 4, "b": 1},
             [V("S49", "Jupiter acquiring greater strength in Shadbala than the Moon would result in the cancellation of the Sakata yoga.", "cancel")], interp="Uses the app's own Shadbala ratio."),
        item("benefic-moon", "Mercury, Jupiter or Venus joins or aspects the Moon", ca(BEN3, 1), [V("S48", "If Jupiter, Venus, or Mercury aspects or conjoins the Moon, the yoga's negative effects are reduced.", "reduce")]),
    ],
    "timing": {"dasha": [1, 4], "views": [V("S47", "Felt mainly in Moon or Jupiter periods."), V("S48", "its effects are most prominently felt during Jupiter Mahadasha and Antardasha, and during Moon Mahadasha and Antardasha.")],
               "notes": [{"text": "One source says the effects last all life, not only in dashas", "c": None, "views": [V("S49", "the malefic effects the yoga generates persist throughout the life.", "note")]}]},
})

# 15. Budha-Aditya ----------------------------------------------------------------
RULES.append({
    "id": "WR-BUDHADITYA", "name": "Budha-Aditya (Nipuna) Yoga", "kind": "yoga", "tone": "good", "aliases": ["Budhaditya", "Budha-Aditya", "Budha Aditya", "Nipuna"],
    "area": "Intelligence, speech, skill",
    "formation": {"text": "Sun and Mercury in the same sign.", "c": same(0, 3),
                  "views": [V("S51", "Budha Aditya (Nipuna) yoga is the Sun and Mercury in the same sign.")]},
    "variants": [item("nipuna-strict", "Nipuna proper: Mercury not combust (more than 14° from the Sun, 12° if retrograde)", ALL(same(0, 3), {"t": "notCombustSS", "p": 3}),
                      [V("S52", "Nipuna Yoga specifically requires that the Sun-Mercury combination avoid combustion")])],
    "grader": {"type": "orb", "a": 3, "b": 0, "bands": [{"s": "S52", "q": "Mercury within 5 degrees of the Sun is severely combust; Mercury 5-10 degrees is moderately combust; Mercury 10-14 degrees is mildly combust with partial function preserved; Mercury more than 14 degrees is not combust by most readings.",
                                                           "cuts": [[5, "severely combust (<5°)"], [10, "moderately combust (5–10°)"], [14, "mildly combust (10–14°)"], [999, "not combust (>14°)"]]}]},
    "strength": [
        item("merc-dignified", "Mercury in Gemini or Virgo", dig(3, STRONG), [V("S51", "Mercury strong in Gemini or Virgo (own signs; Virgo is also its exaltation), the Sun strong in Leo or Aries.", "support")]),
        item("sun-dignified", "Sun in Leo or Aries", dig(0, STRONG), [V("S51", "the Sun strong in Leo or Aries.", "support")]),
    ],
    "cancel": [
        item("merc-deb", "Mercury debilitated (Pisces) or Sun debilitated (Libra)", ANY(dig(3, ["debilitated"]), dig(0, ["debilitated"])),
             [V("S51", "In Pisces Mercury is debilitated, and in Libra the Sun is debilitated; check for cancellation", "reduce")]),
        item("merc-close", "Mercury within 14° of the Sun (12° if retrograde)", NOT({"t": "notCombustSS", "p": 3}),
             [V("S51", "So a Budha Aditya yoga with Mercury 3 degrees from the Sun is weaker than one with Mercury 18 degrees away.", "reduce"),
              V("S52", "Retrograde Mercury is traditionally considered exempt from combustion even when within these ranges", "note")]),
    ],
    "timing": {"dasha": [0, 3], "views": [V("S51", "judge it by Mercury's distance from the Sun (combustion), the dignity of both planets, the house it falls in and the running dasa."), GENERIC_TIMING]},
})

# 16. Gandanta --------------------------------------------------------------------
RULES.append({
    "id": "WR-GANDANTA", "name": "Gandanta (water-fire junction)", "kind": "condition", "tone": "bad", "aliases": ["Gandanta"],
    "area": "The planet (or Lagna) at the junction",
    "each": {"planets": [0, 1, 2, 3, 4, 5, 6, 7, 8, "asc"]},
    "formation": {"text": "Within 3°20′ either side of the Cancer-Leo, Scorpio-Sagittarius or Pisces-Aries boundary.", "c": {"t": "gandanta", "p": "X", "w": 10 / 3},
                  "views": [V("S41", "A planet is counted as gandanta when it sits within one nakshatra pada, 3 degrees 20 minutes, either side of a junction, the most widely used window"),
                            V("S39", "This guide uses a broad pada-based screen covering the last 3°20' of Cancer, Scorpio, and Pisces and the first 3°20' of Leo, Sagittarius, and Aries.")]},
    "variants": [
        item("48-arcmin", "Narrow: within 48′ of longitude of the junction", {"t": "gandanta", "p": "X", "w": 0.8},
             [V("S42", "Others say true Nakshatra Gandanta is only 48 minutes of celestial longitude on either side of the water/fire juncture.")]),
        item("bphs-ghati", "BPHS core (Moon): within 2 ghatis (48 minutes of time) of the junction", {"t": "gandantaTime", "p": "X", "minutes": 48},
             [V("S39", "Brihat Parashara Hora Shastra defines a narrower classical core by time: the last two ghatis of Ashlesha, Jyeshtha, and Revati and the first two ghatis of Magha, Mula, and Ashwini.")],
             interp="Converted with the planet's own daily speed (the Moon's for a Moon gandanta)."),
    ],
    "grader": {"type": "gandanta", "views": [V("S41", "The effect is usually read as strongest in the degree on either side of the exact point")]},
    "strength": [item("moon-lagna", "It is the Moon or the Lagna", {"t": "isX", "in": [1, "asc"]},
                      [V("S39", "In the classical Nakshatra sense, a \"Gandanta birth\" occurs when the natal Moon falls in the narrow time span around one of the three named Nakshatra junctions.", "intensify")])],
    "cancel": [],
    "not_encoded": [{"text": "Mitigation by Jupiter's aspect / benefic nakshatra (S40)", "reason": "Only source is S40, rejected as internally inconsistent."}],
    "timing": {"dasha": ["X"], "special": "gandantaMoonDasha",
               "views": [V("S41", "Because the water side of every knot is a Mercury nakshatra and the fire side a Ketu nakshatra, a gandanta Moon begins life at the handover from Mercury’s Mahadasha to Ketu’s.")]},
})

# 17. Combustion -----------------------------------------------------------------
RULES.append({
    "id": "WR-COMBUST", "name": "Combustion (Asta) by the Surya Siddhanta distances", "kind": "condition", "tone": "bad", "aliases": ["Combust", "Asta"],
    "area": "The combust planet's significations",
    "each": {"planets": [1, 2, 3, 4, 5, 6]},
    "formation": {"text": "Within Moon 12°, Mars 17°, Mercury 14° (12° retrograde), Jupiter 11°, Venus 10° (8° retrograde), Saturn 15° of the Sun.", "c": {"t": "combustSS", "p": "X", "table": "ss"},
                  "views": [V("S43", "The distances, from Surya Siddhanta, are 12° for the Moon, 14° for Mercury (12° when moving backward), 10° for Venus (8° when moving backward), 17° for Mars, 11° for Jupiter and 15° for Saturn.")]},
    "variants": [item("santhanam", "Santhanam's note to BPHS 7.28-29 (Saturn 16°, retrograde Mars 8°)", {"t": "combustSS", "p": "X", "table": "santhanam"},
                      [V("S43", "R. Santhanam's note to BPHS 7.28-29 prints a similar table (with Saturn at 16° and a retrograde Mars at 8°) without naming a source.")])],
    "grader": {"type": "combust", "views": [V("S45", "Combustion within 3 degrees is very tight and the planet's individual expression is substantially suppressed. From 3 to 8 degrees, the effect is moderate. From 8 degrees to the outer orb limit, it is mild.")]},
    "strength": [],
    "cancel": [
        item("own", "Planet in its own sign", dig("X", ["own", "moola"]), [V("S46", "Planet in own sign while combust: Significantly less damage (inherent strength)", "reduce")]),
        item("exalted", "Planet exalted", dig("X", ["exalted"]), [V("S46", "Planet in exaltation while combust: Mild effects - the planet retains dignity", "reduce"), V("S45", "The exaltation strength offsets much of the combustion effect.", "reduce")]),
        item("retro", "Planet retrograde", retro("X"), [V("S46", "Retrograde planet within combustion range: Some astrologers consider it partially shielded", "reduce")]),
    ],
    "timing": {"dasha": ["X"], "views": [V("S55", "The Dasha of a combust planet gives multiple negative results.")]},
    "app_overlap": "Compared with the app's own combustion flag (planet.combust); a disagreement is shown, not resolved.",
})

# 18. Graha yuddha ---------------------------------------------------------------
RULES.append({
    "id": "WR-YUDDHA", "name": "Graha Yuddha (planetary war)", "kind": "condition", "tone": "mixed", "aliases": ["Graha Yuddha", "Planetary war"],
    "area": "The defeated planet's houses and significations",
    "each": {"pairs": [2, 3, 4, 5, 6]},
    "formation": {"text": "Two of Mars, Mercury, Jupiter, Venus, Saturn within 1° of each other (zodiacal longitude used here - approximate).", "c": {"t": "yuddhaX"},
                  "views": [V("S60", "Planetary war, or Yudda, happens when two of the starry Grahas (Mars, Mercucy, Jupiter, Venus and Saturn) are within one degree of apparent longitude with each other (not zodiacal longitude as is commonly thought).")]},
    "variants": [],
    "grader": {"type": "yuddha", "views": [V("S60", "“At Mars, etc. Venus is the victor whether moving in the north or south and the others are victorious when moving in the north at mutual conjunction.”"),
                                            V("S59", "A third rule places the decision on longitude itself, holding that the planet positioned earlier in the sign, at the lower degree, is the winner."),
                                            V("S68", "Mars is a special exception, being generally the loser in Graha Yuddha, even when it is situated further north")]},
    "strength": [], "cancel": [],
    "timing": {"dasha": ["X", "Y"], "views": [V("S59", "If the losing planet runs a mahadasha or antardasha, the period tends to disappoint relative to what the chart otherwise promises for that planet's significations, house lordships included")]},
    "app_overlap": "The app computes Yuddha Bala inside Shadbala; this section only flags the pair and the competing victory rules.",
})

# 19. Sade Sati / Dhaiya (transit) -----------------------------------------------
RULES.append({
    "id": "WR-SADESATI", "name": "Sade Sati and Dhaiya (Saturn's transit from the Moon)", "kind": "transit", "tone": "bad", "aliases": ["Sade Sati", "Sadhe Sati", "Dhaiya", "Ashtama Shani", "Kantaka Shani"],
    "area": "Whole life (mind, health, career pressure)",
    "formation": {"text": "Transiting Saturn in the 12th, 1st or 2nd from the natal Moon (Sade Sati); in the 4th or 8th (Dhaiya).", "c": {"t": "always"},
                  "views": [V("S37", "These 3 houses are : the 12th, the 1st and the 2nd from the natal Moon."),
                            V("S38", "ढैया (Dhaiya), often called कण्टक शनि (Kantaka Shani), is a separate two-and-a-half-year pressure that occurs when Saturn transits the 4th or 8th house from your Moon.")]},
    "variants": [],
    "strength": [
        item("moon-dusthana", "Natal Moon in the 6th, 8th or 12th", inH(1, DUS), [V("S35", "If moon is in Dusthan (6, 8 & 12), Sade Sati effect will be worse.", "intensify")]),
        item("fiery-lagna", "Ascendant in a fiery sign (Aries, Leo, Sagittarius)", lagnaIn([0, 4, 8]),
             [V("S35", "Simultaneously, Tattwa of Ascendant also be seen. If it belongs to Fiery signs -Aries, Leo or Sagittarius, the Sadhe-sati will be adverse.", "intensify")]),
        item("hard-moon", "Moon in Leo, Cancer, Scorpio or Aries", inS(1, [4, 3, 7, 0]),
             [V("S35", "2 ½ Saturn period and astama sani gives more malefic effects to leo, cancer and scorpio and aries moon signs.", "intensify")]),
        item("cancer-leo-lagna", "Cancer or Leo ascendant", lagnaIn([3, 4]), [V("S34", "Cancer and Leo ascendants experience the most challenging Sade Sati because Saturn rules their most difficult houses.", "intensify")]),
    ],
    "cancel": [
        item("yk-lagna", "Taurus or Libra ascendant (Saturn yogakaraka)", lagnaIn([1, 6]),
             [V("S37", "For Taurus and Libra ascendants for whom Saturn is a yogakaraka, Sadhe-sati is generally not adverse.", "reduce"),
              V("S34", "Taurus and Libra ascendants experience the most productive Sade Sati because Saturn is their Yogakaraka.", "reduce"),
              V("S35", "Further, if Saturn is yogakaraka in the chart, its sade sati or dhaiya will not be so bad even result will be nice, if things are ideally favourable.", "reduce")]),
        item("moon-sign", "Moon sign Taurus, Libra, Capricorn or Aquarius", inS(1, [1, 6, 9, 10]),
             [V("S35", "Transit of Saturn such as 7 ½ Saturn period or astama-sani doesn’t harm people born in Libra and Taurus moon signs because Saturn is the yogakaraka for Libra and Taurus. Transit of Saturn doesn’t harm Capricorn and Aquarius moon signs because Saturn rules Capricorn and Aquarius.", "cancel"),
              V("S36", "Not challenging or productive Sade Sati shows with Taurus, Libra, Capricorn, and Aquarius Moons.", "reduce")]),
        item("moon-nak", "Moon in Pushya, Anuradha or Uttara Bhadrapada (Saturn's nakshatras)", nak(1, [7, 16, 25]),
             [V("S37", "If the moon belongs to Capricorn or Aquarius rashis and Pushya, Anuradha or U.Bhardrapada nakshatras, then Sadhe-sati is not too stressful.", "reduce")]),
        item("hard-moon-star", "Leo, Cancer, Scorpio or Aries Moon born in a nakshatra of Venus or Saturn", ALL(inS(1, [4, 3, 7, 0]), nak(1, [1, 10, 19, 7, 16, 25])),
             [V("S35", "2 ½ Saturn period and astama sani gives more malefic effects to leo, cancer and scorpio and aries moon signs. But if they are born in any of the stars of venus or Saturn, it doesn’t harm much.", "reduce")],
             interp="Venus's nakshatras: Bharani, Purva Phalguni, Purva Ashadha; Saturn's: Pushya, Anuradha, Uttara Bhadrapada."),
    ],
    "timing": {"transit": "sadesati",
               "views": [V("S35", "If one house has 28 below points then when Saturn will transit that house, the period of 2 ½ years will give undesirable experience. The sign having four or more bindus in Saturn's Bhinnashtakavarga will provide good result during Sade sati."),
                         V("S37", "If the dasha is good, Sadhe-sati can’t be too bad. If the dasha and Sadhe-sati both are bad then only the full force of evil Sadhe-sati is felt."),
                         V("S34", "Many experienced astrologers consider Ashtama Shani (Saturn in the 8th from Moon) more acutely painful than Sade Sati’s peak phase")]},
    "not_encoded": [{"text": "Saturn transiting Venus's or its own nakshatras during Sade Sati harms less (S35)", "reason": "Needs per-nakshatra sub-windows of the transit; not built in this version."}],
    "app_overlap": "The app shows the current Sade Sati phase; this section lists every window with the Ashtakavarga grading the sources give.",
})

# 20. Double transit (marriage) ---------------------------------------------------
RULES.append({
    "id": "WR-DOUBLETRANSIT", "name": "Double transit for marriage (Jupiter + Saturn on the 7th)", "kind": "transit", "tone": "good", "aliases": ["Double transit"],
    "area": "Marriage and partnership",
    "formation": {"text": "Transiting Jupiter (occupying or aspecting with 5/7/9) and Saturn (3/7/10) both on the 7th house or its lord, at the same time.", "c": {"t": "always"},
                  "views": [V("S61", "an event of a house tends to happen when Jupiter and Saturn, by transit, both influence that house or its lord at the same time, by occupying it or aspecting it. For marriage, the house is the 7th, and many astrologers also check the 7th from the Moon."),
                            V("S61", "This rule was popularised in modern times by the astrologer K. N. Rao; it is not stated in this form in BPHS.")]},
    "variants": [], "strength": [], "cancel": [],
    "timing": {"transit": "doubleTransit7",
               "views": [V("S61", "It is a filter, not a cause: it narrows a dasha window that is already open, and it does nothing on its own."),
                         V("S61", "the 7th lord, and planets placed in or aspecting the 7th house; Venus, and Jupiter"),
                         V("S62", "Transit Saturn should aspect Lagna Lord and / or 7th House - Transit Jupiter should aspect 7th Lord and / or Lagna - Saturn and Jupiter can reverse their role.")]},
})

# 21. Antardasha relationship ----------------------------------------------------
RULES.append({
    "id": "WR-ANTAR", "name": "Antardasha lord counted from the Mahadasha lord (6/8/12, 2/7, 4/10)", "kind": "dasha", "tone": "mixed", "aliases": [],
    "area": "Quality of each sub-period",
    "formation": {"text": "For every coming antardasha: the house of the antardasha lord counted from the mahadasha lord.", "c": {"t": "always"},
                  "views": [V("S53", "If the Antardasha lord is placed in the 6th, 8th, or 12th house from the Mahadasha lord, expect challenges, hidden enemies, or health issues during that specific window."),
                            V("S56", "When the dasa and the antar-dasa lords are placed in the 6th/ 8th or 12th from each other, these shows enmity, physical troubles, troubles from unknown sources etc."),
                            V("S54", "Antardasha lord in 6th/8th/12th from mahadasha lord causes \"bhiti\", fear, stress, anxiety."),
                            V("S55", "The Antardasha lord in the 6th, 8th, or 12th house from the Mahadasha lord gives negative results.")]},
    "variants": [], "strength": [], "cancel": [],
    "timing": {"special": "antarRel",
               "views": [V("S56", "If the antar lord is a friend to the dasa lord or the Lagna lord and well placed in the sign, then the trouble would be lessened."),
                         V("S54", "Antardasha lord in 2nd/7th from mahadasha lord is a maraka antardasha."),
                         V("S54", "The best antardashas are those in which the antardasha lord is 4th and 10th from mahadasha lord."),
                         V("S53", "If the Antardasha lord is in the 12th house from the Mahadasha lord (the 2-12 relationship), it signifies loss or expenditure related to that period.")]},
})

# 22. Dusthana-lord mahadasha ----------------------------------------------------
RULES.append({
    "id": "WR-DUSDASHA", "name": "Mahadasha of the 6th, 8th or 12th lord", "kind": "dasha", "tone": "bad", "aliases": [],
    "area": "Health, debts, losses during that period",
    "formation": {"text": "Mahadashas of the lords of the 6th, 8th and 12th houses from the Lagna.", "c": {"t": "always"},
                  "views": [V("S56", "The dasa of sixth, eighth or twelfth is troublesome. The trouble is lesser if the lord is well placed in exaltation, mulatrikona, own sign or friend’s sign and would be more if badly placed in its debilitation sign or enemy’s sign."),
                            V("S55", "Lords of the 6th, 8th, and 12th houses give unfavorable results during their periods.")]},
    "variants": [], "strength": [], "cancel": [],
    "timing": {"special": "dusDasha", "views": [V("S53", "If you are running the dasha of the 6th, 8th, or 12th lord, and that planet is also placed in one of those \"dusthana\" houses (6, 8, or 12), the \"evil\" cancels out.")]},
})

# --------------------------------------------------------------------------- validation
NODE_TYPES = {"and", "or", "inH", "inS", "dig", "d9", "same", "asp", "aspH", "ca", "sep", "relH", "occ", "lagnaIn", "tithi", "nak", "retro",
              "combustApp", "alsoOwns", "kalaSarpa", "kalaSarpaPartial", "exchX", "exchDus", "countTrue", "shadbalaGt", "mangalRef", "notCombustSS",
              "gandanta", "gandantaTime", "isX", "combustSS", "yuddhaX", "always"}
EFFECTS = {"cancel", "reduce", "note", "intensify", "support", None}


def walk(c, where, errs):
    if c is None:
        return
    t = c.get("t")
    if t not in NODE_TYPES:
        errs.append(f"{where}: unknown node type {t!r}")
    for k in ("all", "any", "items"):
        for x in c.get(k, []) or []:
            walk(x, where, errs)


def check_views(vs, where, errs):
    if not vs:
        errs.append(f"{where}: no source view")
    for v in vs:
        if v["s"] not in SOURCES:
            errs.append(f"{where}: unknown source {v['s']}")
        if not v.get("q") or len(v["q"]) > 420:
            errs.append(f"{where}: quote missing or too long")
        if v.get("e") not in EFFECTS:
            errs.append(f"{where}: bad effect {v.get('e')}")


def validate():
    errs, ids = [], set()
    for r in RULES:
        if r["id"] in ids:
            errs.append("duplicate " + r["id"])
        ids.add(r["id"])
        walk(r["formation"]["c"], r["id"] + ".formation", errs)
        check_views(r["formation"]["views"], r["id"] + ".formation", errs)
        for grp in ("variants", "strength", "cancel"):
            for it in r.get(grp, []):
                walk(it.get("c"), f"{r['id']}.{grp}.{it['id']}", errs)
                check_views(it["views"], f"{r['id']}.{grp}.{it['id']}", errs)
        check_views(r["timing"]["views"], r["id"] + ".timing", errs)
        for n in r["timing"].get("notes", []):
            check_views(n["views"], r["id"] + ".timing.note", errs)
        if "grader" in r and "views" in r["grader"]:
            check_views(r["grader"]["views"], r["id"] + ".grader", errs)
    used = set()
    def collect(o):
        if isinstance(o, dict):
            if "s" in o and isinstance(o["s"], str) and o["s"] in SOURCES:
                used.add(o["s"])
            for v in o.values():
                collect(v)
        elif isinstance(o, list):
            for v in o:
                collect(v)
    collect(RULES)
    unused = sorted(set(SOURCES) - used - {x["s"] for x in REJECTED}, key=lambda s: int(s[1:]))
    if unused:
        errs.append("sources registered but never cited: " + ", ".join(unused))
    return errs, used


def main():
    errs, used = validate()
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    kinds = {}
    for v in SOURCES.values():
        kinds[v[4]] = kinds.get(v[4], 0) + 1
    n_items = sum(len(r.get(g, [])) for r in RULES for g in ("variants", "strength", "cancel"))
    n_views = 0
    def count(o):
        nonlocal n_views
        if isinstance(o, dict):
            if "s" in o and "q" in o:
                n_views += 1
            for v in o.values():
                count(v)
        elif isinstance(o, list):
            for v in o:
                count(v)
    count(RULES)
    out = {
        "version": 1, "retrieved": RETRIEVED,
        "method": "Web search (public articles, social-media posts, shared documents) on the retrieval date. Each item stores the source "
                  "excerpt it rests on and the effect that source gives it; disagreements are kept as separate views.",
        "sources": {k: {"url": v[0], "site": v[1], "title": v[2], "date": v[3], "kind": v[4]} for k, v in SOURCES.items()},
        "rejected": REJECTED,
        "verified": VERIFIED,
        "rules": RULES,
        "stats": {"rules": len(RULES), "items": n_items, "views": n_views, "sources": len(SOURCES), "sources_cited": len(used),
                  "source_kinds": kinds},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(out["stats"]))


if __name__ == "__main__":
    main()
