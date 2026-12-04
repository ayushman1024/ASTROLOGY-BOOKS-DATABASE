"""Members of numbered ranges whose heading PRINTS an exact, enumerable pattern.

Most of the encyclopedia's 3,412 numbers sit inside range headings ("2611-2650. Forty Sun-in-Other-Houses
Yogas") that give no individual formation.  Where the range text itself states a pattern that splits into
exact members ("Each house placement of Sun creates specific ... pattern", "2nd lord exchanges with 5th, 9th,
10th, 11th lords", "Six to Ten Planets Aspecting 12th"), each member is generated here as its own detectable
rule.  Rules:

  * a member is generated ONLY from a pattern printed in the range text (``quote`` must be found in the
    extracted book text, otherwise the build fails) - nothing is invented;
  * members never get a made-up number, name or result: the card shows the range, the printed line and the
    member's own condition; results are the range's printed lines only;
  * where the printed pattern is ambiguous (no house given, "specific", "etc." without a rule) the range is
    NOT expanded - see SKIPPED for the reasons that go into the report.

Single entries whose heading is itself the condition but that need an exact count or a combination of other
yogas (331-335, 340, 1155-1159, 1170) are also defined here.

The book text stays in the git-ignored kb_work/; this file holds only short anchors and the pattern logic.
"""
from __future__ import annotations

import itertools
import re

from yoga_compiler import compile_formation

PLF = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SGF = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius",
       "Capricorn", "Aquarius", "Pisces"]
ORD = {1: "1st", 2: "2nd", 3: "3rd"}
MP = [("Ruchaka", 2), ("Bhadra", 3), ("Hamsa", 4), ("Malavya", 5), ("Sasa", 6)]
STRONG = ["own", "moola", "exalted"]


def o(h):
    return ORD.get(h, "%dth" % h)


def C(*lines):
    """compile printed-style lines with the shared compiler; a member that does not compile is a bug here."""
    r, probs, _ = compile_formation(list(lines))
    if not r:
        raise ValueError("family member does not compile: %r -> %s" % (lines, probs))
    return r


def yoga(name):
    return {"t": "yoga", "name": name + " Yoga", "src": "%s Yoga formed (detected separately)" % name}


def AND(*xs, src=None):
    n = {"t": "and", "all": list(xs)}
    if src:
        n["src"] = src
    return n


def assoc(lords, label):
    """the book's definition for the Parashara raja yogas (76-80): conjunction OR mutual aspect OR exchange."""
    ls = ", ".join(o(h) for h in lords)
    alts = [{"t": "conj", "s": {"lords": lords}, "src": "lords of %s together" % ls},
            {"t": "mutasp", "s": {"lords": lords}, "src": "lords of %s in mutual aspect" % ls}]
    if len(lords) == 2:
        alts.append({"t": "exch", "s": {"lords": lords}, "src": "lords of %s in exchange" % ls})
    return {"t": "and", "all": [{"t": "or", "any": alts, "src": label}]}


def families(nabhasa_rules):
    """-> list of family specs.  nabhasa_rules = compiled Part-3 rules (for the Navamsa-Nabhasa range)."""
    F = []

    # 6-10 Enhanced Maha versions of the five Mahapurusha yogas
    F.append(dict(rng=(6, 10), quote=r"Planet also strong in Navamsa \(D-9\) in own/exaltation", members=[
        ("Maha " + nm, AND(yoga(nm),
                           {"t": "dig", "s": {"pl": [p]}, "d": STRONG, "v": 9, "src": "%s in own/exaltation sign in the Navamsa (D-9)" % PLF[p]},
                           {"t": "dig", "s": {"pl": [p]}, "d": STRONG, "v": 60, "src": "%s in own/exaltation sign in the Shashtyamsa (D-60)" % PLF[p]},
                           {"t": "vargottama", "s": {"pl": [p]}, "src": "%s vargottama (same sign in Rasi and Navamsa)" % PLF[p]}),
         "all four printed 'Additional Requirements'")
        for nm, p in MP]))

    # 13-17 Adhi Yoga, classic + the four printed variants
    def adhi(src, frm="moon", **kw):
        return {"t": "cnt", "pl": [3, 4, 5], "h": [6, 7, 8], "from": frm, "src": src, **kw}
    F.append(dict(rng=(13, 17), quote=r"Minimum requirement: two different houses among 6-7-8 occupied", members=[
        ("Adhi Yoga (classic)", AND(adhi("at least two of Mercury, Jupiter, Venus in the 6th/7th/8th from the Moon, in two different houses", min=2, distinctH=2)), None),
        ("Full Adhi Yoga", AND(adhi("all three benefics occupy all three houses 6-7-8 from the Moon", min=3, distinctH=3)), None),
        ("Strong Adhi Yoga", AND(adhi("classic Adhi Yoga with every participating benefic in own/exaltation sign", min=2, distinctH=2, partDig=STRONG)), None),
        ("Maha Adhi Yoga", AND(adhi("classic Adhi Yoga from the Moon", min=2, distinctH=2),
                               adhi("classic Adhi Yoga from the Lagna", frm="lagna", min=2, distinctH=2)), "from both Lagna and Moon"),
        ("Partial Adhi Yoga", AND(adhi("exactly two of the benefics in 6/7/8 from the Moon, in two different houses", min=2, max=2, distinctH=2)), None),
    ]))

    # 81-90 Enhanced Raja Yogas with the 10th lord (association = the definition printed for 76-80)
    F.append(dict(rng=(81, 90), quote=r"When 10th lord .*participates with any of the above", members=[
        ("%s" % " + ".join(o(h) for h in ls) + " lords", assoc(list(ls), "%s lords associated (conjunction, mutual aspect%s)" %
                                                              (" + ".join(o(h) for h in ls), ", or exchange" if len(ls) == 2 else "")),
         "association = conjunction / mutual aspect / exchange, as defined for 76-80")
        for ls in [(1, 10), (5, 10), (9, 10), (1, 5, 10), (4, 9, 10), (5, 9, 10)]]))

    # 103-120 planetary-combination raja yogas: the two combinations printed as examples
    F.append(dict(rng=(103, 120), quote=r"Sun-Jupiter in 10th, Moon-Venus in Lagna", members=[
        ("Sun-Jupiter in 10th", C("Sun and Jupiter in 10th house"), "printed example"),
        ("Moon-Venus in Lagna", C("Moon and Venus in Lagna"), "printed example")]))

    # 170-190 Exchange raja yogas
    F.append(dict(rng=(170, 190), quote=r"1st-5th, 1st-9th, 5th-9th lord exchanges", members=[
        ("1st-5th lord exchange", C("Lord of 1st house and lord of 5th house in exchange"), None),
        ("1st-9th lord exchange", C("Lord of 1st house and lord of 9th house in exchange"), None),
        ("5th-9th lord exchange", C("Lord of 5th house and lord of 9th house in exchange"), None),
        ("4th-10th lord exchange with strength", AND(C("Lord of 4th house and lord of 10th house in exchange"),
                                                    {"t": "strong", "s": {"lords": [4, 10]}, "src": "both lords strong (own/exaltation sign)"}),
         "'with strength' read as both lords in own/exaltation sign"),
        ("2nd-11th lord exchange with strength", AND(C("Lord of 2nd house and lord of 11th house in exchange"),
                                                    {"t": "strong", "s": {"lords": [2, 11]}, "src": "both lords strong (own/exaltation sign)"}),
         "'with strength' read as both lords in own/exaltation sign")]))

    # 325-330 Vargottama dusthana lords in dusthanas
    F.append(dict(rng=(325, 330), quote=r"Dusthana lords vargottama while in dusthanas", members=[
        ("%s lord vargottama in a dusthana" % o(h), C("%s lord vargottama in 6th, 8th or 12th house" % o(h)), None) for h in (6, 8, 12)]))

    # 331-339 / 340-349 multiple Mahapurusha yogas (each Mahapurusha yoga is detected on its own)
    pairs = list(itertools.combinations(MP, 2))
    printed2 = {("Ruchaka", "Bhadra"), ("Bhadra", "Hamsa"), ("Hamsa", "Malavya"), ("Malavya", "Sasa"), ("Ruchaka", "Sasa")}
    F.append(dict(rng=(336, 339), quote=r"Each pair creates unique synthesis of qualities", members=[
        ("%s + %s" % (a[0], b[0]), AND(yoga(a[0]), yoga(b[0])), "one of the pairs not printed as 331-335")
        for a, b in pairs if (a[0], b[0]) not in printed2 and (b[0], a[0]) not in printed2]))
    triples = list(itertools.combinations(MP, 3))
    F.append(dict(rng=(341, 349), quote=r"Each requires precise birth time and rare planetary alignments", members=[
        ("%s + %s + %s" % (a[0], b[0], c[0]), AND(yoga(a[0]), yoga(b[0]), yoga(c[0])), "one of the triples other than 340")
        for a, b, c in triples if (a[0], b[0], c[0]) != ("Ruchaka", "Bhadra", "Hamsa")]))

    # 387-395 Navamsa-Nabhasa: the same Nabhasa pattern in Rasi AND Navamsa
    F.append(dict(rng=(387, 395), quote=r"Same Nabhasa patterns repeated in Navamsa", members=[
        ("%s in Rasi and Navamsa" % r["name"], AND(r["c"], {"t": "and", "all": [r["c"]], "v": 9,
                                                        "src": "the same %s pattern in the Navamsa (D-9)" % r["name"]}),
         "pattern of entry %s" % r["id"]) for r in nabhasa_rules]))

    # 461-470 Conjunction dhana yogas: two planets together in 2nd or 11th
    F.append(dict(rng=(461, 470), quote=r"Each combination of two planets in 2nd or", members=[
        ("%s-%s in 2nd or 11th" % (PLF[a], PLF[b]), C("%s and %s together in 2nd or 11th house" % (PLF[a], PLF[b])),
         "the seven planets Sun..Saturn, as in the printed examples")
        for a, b in itertools.combinations(range(7), 2)]))

    # 471-480 Exchange dhana yogas
    F.append(dict(rng=(471, 480), quote=r"2nd lord exchanges with 5th, 9th, 10th, 11th lords", members=[
        ("2nd-%s lord exchange" % o(h), C("Lord of 2nd house and lord of %s house in exchange" % o(h)), None) for h in (5, 9, 10, 11)]))

    # 526-540 Metal Nidhis: only the one with a placement printed
    F.append(dict(rng=(526, 540), quote=r"Mercury metal \(Mercury alone in 2nd\)", members=[
        ("Mercury metal nidhi (Mercury alone in 2nd)", AND(C("Mercury in 2nd house"),
                                                          {"t": "alone", "s": {"pl": [3]}, "src": "no other planet with Mercury"}), "the only metal nidhi printed with a placement")]))

    # 726-750 Combined Janma-Dhana: pairs in 2nd, each printed with its own result
    F.append(dict(rng=(726, 750), quote=r"Jupiter \+ Venus: Teaching and arts combined", members=[
        ("Jupiter + Venus in 2nd", C("Jupiter and Venus in 2nd house"), "printed result: teaching and arts combined"),
        ("Mercury + Saturn in 2nd", C("Mercury and Saturn in 2nd house"), "printed result: business and mining"),
        ("Sun + Jupiter in 2nd", C("Sun and Jupiter in 2nd house"), "printed result: government and authority"),
        ("Moon + Venus in 2nd", C("Moon and Venus in 2nd house"), "printed result: public luxury businesses")]))

    # 1160-1170 Six to Ten planets aspecting the 12th (nine grahas; ten is impossible)
    F.append(dict(rng=(1160, 1170), quote=r"Six to Ten Planets Aspecting 12th", members=[
        ("%d planets aspecting the 12th" % k, {"t": "and", "all": [{"t": "asp", "a": {"grp": "nine"}, "bh": [12], "min": k, "max": k,
                                                                  "src": "exactly %d of the nine grahas aspect the 12th house" % k}]},
         "graded by count; nine grahas, so 'ten' cannot occur") for k in (6, 7, 8, 9)]))

    # Sun / Jupiter in Lagna and in the other houses
    F.append(dict(rng=(2601, 2610), quote=r"Ten Surya-in-Lagna Yogas", members=[
        ("Sun in Lagna (not Leo or Aries)", AND(C("Sun in Lagna"), {"t": "inS", "s": {"pl": [0]}, "signs": [4, 0], "neg": True,
                                                                     "src": "sign other than Leo/Aries (those are entries 2605/2610)"}),
         "the book describes only Leo (2605) and Aries (2610) individually")]))
    F.append(dict(rng=(2611, 2650), quote=r"Each house placement of Sun creates specific father karma", members=[
        ("Sun in %s house" % o(h), C("Sun in %s house" % o(h)), None) for h in range(2, 13) if h not in (8, 12)]))
    F.append(dict(rng=(2701, 2710), quote=r"Ten Guru-in-Lagna Yogas", members=[
        ("Jupiter in Lagna (not Sagittarius or Pisces)", AND(C("Jupiter in Lagna"), {"t": "inS", "s": {"pl": [4]}, "signs": [8, 11], "neg": True,
                                                                                      "src": "sign other than Sagittarius/Pisces (those are entries 2705/2710)"}),
         "the book describes only Sagittarius (2705) and Pisces (2710) individually")]))
    F.append(dict(rng=(2711, 2750), quote=r"Forty Guru-in-Other-Houses Yogas", members=[
        ("Jupiter in 2nd house (not Cancer)", AND(C("Jupiter in 2nd house"), {"t": "inS", "s": {"pl": [4]}, "signs": [3], "neg": True,
                                                                               "src": "sign other than Cancer (that is entry 2750)"}), None)]
        + [("Jupiter in %s house" % o(h), C("Jupiter in %s house" % o(h)), None) for h in range(3, 13)]))
    return F


def single_overrides():
    """single entries whose heading is the condition but needs exact counting or other yogas."""
    S = {}
    printed2 = [(331, "Ruchaka", "Bhadra"), (332, "Bhadra", "Hamsa"), (333, "Hamsa", "Malavya"), (334, "Malavya", "Sasa"), (335, "Sasa", "Ruchaka")]
    for n, a, b in printed2:
        S[n] = ("composite", AND(yoga(a), yoga(b)))
    S[340] = ("composite", AND(yoga("Ruchaka"), yoga("Bhadra"), yoga("Hamsa")))
    words = {1155: 1, 1156: 2, 1157: 3, 1158: 4, 1159: 5}
    for n, k in words.items():
        S[n] = ("heading", {"t": "and", "all": [{"t": "occ", "grp": "nine", "h": [12], "n": k, "eq": True, "from": "lagna",
                                                  "src": "exactly %d graha%s in the 12th house (graded series 1155-1159)" % (k, "" if k == 1 else "s")}]})
    S[1170] = ("heading", {"t": "and", "all": [{"t": "asp", "a": {"grp": "nine"}, "bh": [12], "min": 5, "max": 5,
                                                 "src": "exactly five grahas aspect the 12th house"}]})
    return S


SKIPPED = {
    "no placement printed": ["511-525 gem nidhis", "526-540 metal nidhis (except Mercury)", "541-550 elemental nidhis",
                             "581-600 modern industry yogas"],
    "pattern says 'specific' without stating it": ["103-120 (beyond the two examples)", "121-140", "141-160", "191-210",
                                                   "211-230", "231-250", "481-490", "491-500", "2651-2700", "2751-2800",
                                                   "2801-2850", "2851-2900"],
    "transit/time-based, not natal": ["400-405 temporal Nabhasa"],
    "KP cusp sub-lords (not computed by the app)": ["3351-3380", "3381-3400", "3401-3412"],
    "only a title / results, no condition": ["most other ranges (see the undetectable list)"],
}


def check_quote(text, quote):
    m = re.search(quote, text)
    if not m:
        raise ValueError("family anchor not found in the book text: %r" % quote)
    s = text.rfind("\n", 0, m.start()) + 1
    e = text.find("\n", m.end())
    return re.sub(r"\s+", " ", text[s:e if e > 0 else None]).strip()
