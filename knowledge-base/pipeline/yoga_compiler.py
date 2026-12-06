"""Compile yoga formation text into machine-checkable conditions.

    from yoga_compiler import compile_formation
    rule, problems = compile_formation(["Ketu, Moon, and Jupiter in Lagna", "All three conjunct"])

A formation (list of bullets) compiles only if EVERY condition-bearing bullet
compiles. Otherwise the yoga is not auto-detected and `problems` says exactly
which bullet failed and why. Bullets that carry no astrological term at all
("Creates drum shape") are kept as notes.

Condition nodes (evaluated by app-integration/yoga_engine_module.js):
  inH   {s, h:[..], from:'lagna'|'moon', q:'all'|'any'|'none', v}
  inS   {s, signs:[..], q, v}
  dig   {s, d:[exalted|own|moola|debilitated|friend|enemy|neutral], q, v}
  strong{s, q, v}      own / exalted / moolatrikona (the app's core definition)
  weak  {s, q}         debilitated or combust
  conj  {s}            all subjects in one sign
  with  {s, o, q}      subject in the same sign as any of o
  asp   {a, b | bh:[houses], neg}   a aspects b (Vedic sign aspects, Jy.ASPECTS)
  mutasp{a, b}
  rel   {a, b, k:[sign distances 0..11]}  e.g. mutual kendras, 6-8
  exch  {a, b}
  combust/retro/vargottama {s, q, neg}
  afflicted {s | h, neg}  conjunct or aspected by a natural malefic
  empty {h:[..], from}   occ {h, n, from}  (at least n of the seven + nodes)
  only  {h:[..], from}   all seven planets (Sun..Saturn) inside these houses
  houses{n}              the seven planets occupy exactly n houses
  consec{n}              the seven planets in n consecutive houses
  rk    {}               the seven planets hemmed between Rahu and Ketu
  paksha{p}  tithi{t}    nak {s, naks:[..]}
  yoga  {name}           another yoga detected in the same chart
  or {any:[..]}  and {all:[..]}
Subjects: {pl:[ids]} | {lord:h} | {grp:'benefic'|'malefic'|'seven'} | {kar:'AK'..}
"""
from __future__ import annotations

import re

PL = {"sun": 0, "surya": 0, "moon": 1, "chandra": 1, "mars": 2, "mangal": 2, "kuja": 2, "mercury": 3, "budha": 3,
      "jupiter": 4, "guru": 4, "venus": 5, "shukra": 5, "saturn": 6, "shani": 6, "rahu": 7, "ketu": 8}
PLR = r"(?:sun|moon|mars|mercury|jupiter|venus|saturn|rahu|ketu)"
SIGNS = ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn",
         "aquarius", "pisces"]
SGR = "(?:" + "|".join(SIGNS) + ")"
SIGN_GROUPS = {"movable": [0, 3, 6, 9], "cardinal": [0, 3, 6, 9], "chara": [0, 3, 6, 9], "fixed": [1, 4, 7, 10],
               "sthira": [1, 4, 7, 10], "dual": [2, 5, 8, 11], "mutable": [2, 5, 8, 11], "common": [2, 5, 8, 11],
               "fire": [0, 4, 8], "fiery": [0, 4, 8], "earth": [1, 5, 9], "earthy": [1, 5, 9], "air": [2, 6, 10],
               "airy": [2, 6, 10], "water": [3, 7, 11], "watery": [3, 7, 11], "odd": [0, 2, 4, 6, 8, 10],
               "even": [1, 3, 5, 7, 9, 11], "neuter": [2, 5]}
HOUSE_GROUPS = {"kendra": [1, 4, 7, 10], "kendras": [1, 4, 7, 10], "angle": [1, 4, 7, 10], "angles": [1, 4, 7, 10],
                "quadrant": [1, 4, 7, 10], "quadrants": [1, 4, 7, 10], "angular": [1, 4, 7, 10],
                "trikona": [1, 5, 9], "trikonas": [1, 5, 9], "trine": [1, 5, 9], "trines": [1, 5, 9],
                "dusthana": [6, 8, 12], "dusthanas": [6, 8, 12], "trik": [6, 8, 12], "evil houses": [6, 8, 12],
                "upachaya": [3, 6, 10, 11], "upachayas": [3, 6, 10, 11], "panapara": [2, 5, 8, 11],
                "succedent": [2, 5, 8, 11], "apoklima": [3, 6, 9, 12], "cadent": [3, 6, 9, 12]}
KAR = {"atmakaraka": "AK", "amatyakaraka": "AmK", "bhratrikaraka": "BK", "matrikaraka": "MK", "putrakaraka": "PK",
       "gnatikaraka": "GK", "darakaraka": "DK", "ak": "AK", "amk": "AmK", "dk": "DK", "pk": "PK"}
NAKS = ["ashwini", "bharani", "krittika", "rohini", "mrigashira", "ardra", "punarvasu", "pushya", "ashlesha", "magha",
        "purva phalguni", "uttara phalguni", "hasta", "chitra", "swati", "vishakha", "anuradha", "jyeshtha", "mula",
        "purva ashadha", "uttara ashadha", "shravana", "dhanishta", "shatabhisha", "purva bhadrapada",
        "uttara bhadrapada", "revati"]
VARGA = {"navamsa": 9, "navamsha": 9, "d-9": 9, "d9": 9, "dasamsa": 10, "dashamsha": 10, "d-10": 10, "d10": 10,
         "saptamsa": 7, "d-7": 7, "d7": 7, "dwadasamsa": 12, "d-12": 12, "d12": 12, "shashtyamsa": 60,
         "shashtiamsa": 60, "d-60": 60, "d60": 60, "hora": 2, "d-2": 2, "drekkana": 3, "d-3": 3, "chaturthamsa": 4,
         "d-4": 4, "vimsamsa": 20, "d-20": 20, "chaturvimsamsa": 24, "d-24": 24, "trimsamsa": 30, "d-30": 30,
         "rasi": 1, "rashi": 1, "d-1": 1, "d1": 1}

ASTRO = re.compile(r"\b(?:" + PLR[3:-1] + r"|lagna|ascendant|lord|lords|kendra|trikona|trine|dusthana|houses?|"
                   r"exalt\w*|debilit\w*|own|conjunct\w*|aspect\w*|vargottama|navamsa|d-?\d+|nakshatra|karaka|"
                   r"benefics?|malefics?|signs?|retrograde|combust|\d+(?:st|nd|rd|th)|" + SGR[3:-1] + r")\b", re.I)


class Fail(Exception):
    pass


ORDW = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
        "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}


def norm(t: str) -> str:
    t = t.replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-").replace("°", " deg ")
    t = re.sub(r"\s+", " ", t).strip().strip(".;,")
    return t


def strip_parens(t: str):
    """Remove explanatory parentheses; return (text, explicit planet list from a parenthesis, explicit house list)."""
    plist, hlist = None, None
    def repl(m):
        nonlocal plist, hlist
        inner = m.group(1).lower()
        ps = re.findall(PLR, inner)
        if ps and re.fullmatch(r"(?:\s*(?:,|and|or|&)?\s*" + PLR + r")+\s*", inner):
            plist = [PL[p] for p in ps]
        hs = re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", inner)
        if hs and re.fullmatch(r"[\d\s,\-/&andorthstndrdhouses]+", inner) and all(1 <= int(x) <= 12 for x in hs):
            hlist = sorted({int(x) for x in hs})
        return " "
    t2 = re.sub(r"\(([^()]*)\)", repl, t)
    return re.sub(r"\s+", " ", t2).strip(), plist, hlist


def houses_of(s: str):
    """'2nd or 11th', 'kendra/trikona', '6-8-12', 'houses 1, 2, 3, and 4', 'lagna/10th' -> sorted list or None"""
    s = s.strip().lower()
    if re.fullmatch(r"(?:any|any one|the same|same|one|a single)\s*(?:house|sign|bhava)?", s):
        return "ANY"
    s = re.sub(r"\b(?:the|house|houses|bhava|bhavas|from lagna|from the lagna|from ascendant|any|either|a|position|positions)\b", " ", s)
    s = s.replace("and/or", "or")
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return None
    out = set()
    parts = re.split(r"\s*(?:,|/|\bor\b|\band\b|&|\s-\s|-)\s*", s)
    for p in parts:
        p = p.strip()
        if not p:
            continue
        m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?", p)
        if m and 1 <= int(m.group(1)) <= 12:
            out.add(int(m.group(1)))
            continue
        if p in ORDW:
            out.add(ORDW[p]); continue
        if p in ("lagna", "ascendant", "1st", "first"):
            out.add(1); continue
        if p in HOUSE_GROUPS:
            out |= set(HOUSE_GROUPS[p]); continue
        if p in ("any", "any house", "same", "same house", "one", "one house"):
            return "ANY"
        return None
    return sorted(out) if out else None


def signs_of(s: str):
    s = s.strip().lower()
    s = re.sub(r"\b(?:the|signs?|rasis?)\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    out = set()
    for p in re.split(r"\s*(?:,|/|\bor\b|\band\b|&)\s*", s):
        p = p.strip()
        if not p:
            continue
        if p in SIGNS:
            out.add(SIGNS.index(p)); continue
        if p in SIGN_GROUPS:
            out |= set(SIGN_GROUPS[p]); continue
        return None
    return sorted(out) if out else None


HIST: list = []          # subjects named so far in the formation being compiled
COUNTW = {"both": 2, "all three": 3, "all four": 4, "all five": 5, "two": 2, "three": 3, "four": 4, "five": 5}


def members(sj):
    if not sj:
        return None
    if "pl" in sj and "anyOf" not in sj:
        return [("p", x) for x in sj["pl"]]
    if "lord" in sj:
        return [("l", sj["lord"])]
    if "lords" in sj:
        return [("l", x) for x in sj["lords"]]
    if "mix" in sj:
        return [("p", x) for x in sj["mix"]["pl"]] + [("l", x) for x in sj["mix"]["lords"]]
    if "kar" in sj:
        return [("k", sj["kar"])]
    return None


def from_members(ms):
    pl = [x for k, x in ms if k == "p"]
    lo = [x for k, x in ms if k == "l"]
    if any(k == "k" for k, _ in ms):
        return None
    if pl and lo:
        return {"mix": {"pl": pl, "lords": lo}}
    return {"pl": pl} if pl else ({"lords": lo} if len(lo) > 1 else {"lord": lo[0]})


def backref(word, prev):
    """'both' / 'all three' -> the last subject if it has that many members, else the union of the last
    distinct subjects named in earlier lines (Bheri: '9th lord in kendra; Lagna lord in kendra; Jupiter in
    kendra; All three strong')."""
    n = next((v for k, v in COUNTW.items() if word.startswith(k)), None)
    if prev is not None and (n is None or (members(prev) and len(members(prev)) == n)):
        return prev
    if n is None:
        raise Fail("refers back to a subject ('%s') that the previous line does not name" % word)
    acc = []
    for sj in reversed(HIST):
        ms = members(sj)
        if not ms:
            break
        for m in ms:
            if m not in acc:
                acc.append(m)
        if len(acc) >= n:
            break
    if len(acc) != n:
        raise Fail("'%s' does not match the planets named in the previous lines" % word)
    sj = from_members(list(reversed(acc)))
    if sj is None:
        raise Fail("'%s' refers to karakas mixed with planets" % word)
    return sj


def subject(s: str, prev):
    """Return a subject node or None. prev = previous subject (for 'both', 'all three', 'each', ...)."""
    s = s.strip().lower()
    s = re.sub(r"^(?:the|a|an)\s+", "", s)
    s = re.sub(r"\b(?:all|both)\s*$", "", s).strip()
    if s in ("both", "all three", "all four", "all five", "all", "each", "they", "these", "both planets",
             "all three planets", "all these", "both lords", "these planets", "these lords", "it", "this", "both of them"):
        return backref(s, prev)
    m = re.fullmatch(r"(?:(?:strong|weak|exalted|debilitated)\s+)?(?:the\s+)?(?:lagna|ascendant|1st)\s+lord|lord of (?:the\s+)?(?:lagna|ascendant)", s)
    if m:
        return {"lord": 1}
    m = re.fullmatch(r"(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)\s+lord", s) or re.fullmatch(r"lord of (?:the\s+)?(\d{1,2})(?:st|nd|rd|th)(?: house)?", s)
    if m and 1 <= int(m.group(1)) <= 12:
        return {"lord": int(m.group(1))}
    # lords of several houses: "lords of 1st, 2nd, 5th, 9th, and 11th houses", "5th lord and 11th lord", "lord of 4th and 9th houses"
    m = re.fullmatch(r"(?:the\s+)?lords? of (?:the\s+)?(.+?)(?: houses?)?", s)
    if m:
        hs = houses_of(m.group(1))
        if isinstance(hs, list) and hs:
            return {"lords": hs}
    if re.fullmatch(r"(?:(?:the\s+)?\d{1,2}(?:st|nd|rd|th)\s+lord\s*(?:,|and|&)?\s*)+", s):
        hs = [int(x) for x in re.findall(r"(\d{1,2})(?:st|nd|rd|th)", s)]
        return {"lords": sorted(set(hs))}
    m = re.fullmatch(r"(?:\d{1,2}(?:st|nd|rd|th)\s*(?:,|and|&)\s*)+\d{1,2}(?:st|nd|rd|th) lords", s)
    if m:
        return {"lords": sorted({int(x) for x in re.findall(r"(\d{1,2})(?:st|nd|rd|th)", s)})}
    if s in KAR:
        return {"kar": KAR[s]}
    if re.fullmatch(PLR + r"(?:\s*-\s*" + PLR + r")+", s):
        return {"pl": [PL[x] for x in re.findall(PLR, s)]}
    if s in ("nodes", "the nodes", "rahu/ketu", "rahu or ketu"):
        return {"pl": [7, 8], "anyOf": True}
    m = re.fullmatch(r"(?:the\s+)?lord of (?:the\s+)?(lagna|\d{1,2}(?:st|nd|rd|th))(?: house)? and (?:the\s+)?lord of (?:the\s+)?(\d{1,2}(?:st|nd|rd|th))(?: houses?)?", s)
    if m:
        a = 1 if m.group(1) == "lagna" else int(re.match(r"\d+", m.group(1)).group())
        return {"lords": sorted({a, int(re.match(r"\d+", m.group(2)).group())})}
    m = re.fullmatch(r"(?:all\s+|four\s+|three\s+|two\s+|natural\s+)*(benefics?|malefics?)(?: planets)?", s)
    if m:
        return {"grp": "benefic" if m.group(1).startswith("benefic") else "malefic"}
    if re.fullmatch(r"(?:all\s+)?(?:seven|7)\s+planets|all planets|all the planets", s):
        return {"grp": "seven"}
    # planet lists, possibly mixed with lords: "6th lord, mars, and rahu", "saturn, ketu, moon, and rahu all four"
    toks = [t for t in re.split(r"\s*(?:,|\band\b|&|\+)\s*", s) if t]
    pls, lords = [], []
    for t in toks:
        t = re.sub(r"^(?:the|exalted|strong|weak|debilitated)\s+", "", t.strip())
        t = re.sub(r"\s+(?:all\s+\w+|all|both|together)$", "", t)
        if t in PL:
            pls.append(PL[t]); continue
        mm = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)\s+lord", t) or re.fullmatch(r"lord of (?:the\s+)?(\d{1,2})(?:st|nd|rd|th)", t)
        if mm:
            lords.append(int(mm.group(1))); continue
        if t in ("lagna lord", "ascendant lord"):
            lords.append(1); continue
        if t in KAR:
            return None if len(toks) > 1 and not all(x.strip() in KAR for x in toks) else {"kars": [KAR[x.strip()] for x in toks]}
        return None
    if pls and not lords:
        return {"pl": pls}
    if lords and not pls:
        return {"lords": lords}
    if pls and lords:
        return {"mix": {"pl": pls, "lords": lords}}
    return None


def varga_of(rest: str):
    if re.search(r"(?:navamsa|navamsha|d-?9|dasamsa|d-?10) (?:lagna|ascendant)$", rest):
        return rest, 1
    m = re.search(r"\b(?:in|of)\s+(?:the\s+)?(navamsa|navamsha|d-?\d{1,2}|dasamsa|dashamsha|saptamsa|dwadasamsa|shashtyamsa|shashtiamsa|hora|drekkana|chaturthamsa|vimsamsa|chaturvimsamsa|trimsamsa|rasi|rashi)(?:\s+chart)?\b", rest)
    if not m:
        return rest, 1
    key = m.group(1).replace(" ", "")
    v = VARGA.get(key) or VARGA.get(key.replace("d", "d-")) if key.startswith("d") else VARGA.get(key)
    if v is None:
        raise Fail("divisional chart '%s' not recognised" % key)
    return (rest[:m.start()] + rest[m.end():]).strip(), v


DIG = [(r"exalted|in exaltation|exaltation sign|exaltation|uchcha", ["exalted"]),
       (r"in own (?:sign|house|rasi)s?|own (?:sign|house)s?|in svakshetra|in own", ["own", "moola"]),
       (r"in own or exaltation(?: signs?)?|in own/exaltation(?: signs?)?|own/exaltation|in own/exalted(?: signs?)?|own or exalted|own/exalted|in exaltation or own(?: signs?)?|exalted or own(?: signs?)?|own sign or exaltation|own or exaltation(?: signs?)?",
        ["own", "moola", "exalted"]),
       (r"debilitated|in debilitation|neecha|in fall", ["debilitated"]),
       (r"in moolatrikona|moolatrikona", ["moola"]),
       (r"in (?:a )?friendly signs?|in friend'?s? signs?", ["friend"]),
       (r"in (?:an? )?(?:enemy|inimical) signs?|in enemy'?s? signs?", ["enemy"])]


KEYS = r"(?:in|with|aspected by|aspecting|aspects|conjunct|conjoined|exalted|debilitated|combust|retrograde|vargottama|strong|weak|afflicted|unafflicted|receiving|under)"


def chunks(p: str):
    """'in 5th house in own sign with saturn' -> ['in 5th house', 'in own sign', 'with saturn']"""
    toks = p.split(" ")
    out, cur = [], []
    for i, tk in enumerate(toks):
        rest = " ".join(toks[i:])
        if cur and re.match(KEYS + r"\b", rest) and not re.match(r"in (?:the )?(?:navamsa|navamsha|d-?\d{1,2}|dasamsa|dashamsha|saptamsa|dwadasamsa|shashtyamsa|shashtiamsa|drekkana|chaturthamsa|vimsamsa|chaturvimsamsa|trimsamsa|rasi|rashi)\b", rest) and cur[-1] not in ("or", "and", "/", "by", "of", "from", "is", "are", "be", "or/and"):
            # keep "in conjunction/aspect" etc. together with a preceding "mutual"/"both"
            out.append(" ".join(cur)); cur = []
        cur.append(tk)
    if cur:
        out.append(" ".join(cur))
    return [c.strip() for c in out if c.strip()]


def predicate(rest: str, subj, ctx):
    try:
        return predicate1(rest, subj, ctx)
    except Fail as e:
        r = rest.strip().lower()
        if " or " in r:
            alts = [a.strip() for a in re.split(r"\s+or\s+", r) if a.strip()]
            lead = re.match(r"^(in|with|aspected by)\s", alts[0])
            res = []
            for a in alts:
                try:
                    res.append({"t": "and", "all": predicate1(a, subj, ctx)})
                except Fail:
                    if lead and not re.match(KEYS + r"\b", a):
                        res.append({"t": "and", "all": predicate1(lead.group(1) + " " + a, subj, ctx)})
                    else:
                        raise e
            return [{"t": "or", "any": res}]
        raise


def predicate1(rest: str, subj, ctx):
    """Parse the predicate part. Returns list of condition nodes."""
    r = rest.strip().lower()
    r = re.sub(r"^(?:is|are|be|being|should be|must be|placed|posited|situated|located|occupying|occupy|occupies|sitting|positioned|both|all|together)\s+", "", r)
    r = re.sub(r"\s+(?:simultaneously|together|only|itself|at birth)$", "", r)
    r = re.sub(r"\s+(?:anywhere)$", "", r)
    r, v = varga_of(r)
    out = []
    # combinations joined with " + " / " and " where each half is a predicate ("in own sign in kendra")
    # 1. dignity (+ optional house)
    for rx, d in sorted(DIG, key=lambda x: -len(x[0])):
        m = re.match(r"^(?:" + rx + r")\b\s*(.*)$", r)
        if m:
            out.append({"t": "dig", "s": subj, "d": d, "v": v})
            tail = m.group(1).strip()
            tail = re.sub(r"^(?:and|\+|,)\s*", "", tail)
            if tail:
                out += predicate(tail, subj, ctx)
            return out
    if re.fullmatch(r"(?:in\s+)?(?:mutual 7th|opposition|mutual opposition|opposite each other|7th from each other)", r):
        return [{"t": "rel", "s": subj, "k": [6]}]
    m = re.fullmatch(r"(?:associated|connected) with (.+)", r)
    if m:
        o = subject(m.group(1), None)
        if not o:
            raise Fail("cannot read the associated planet ('%s')" % m.group(1))
        return [{"t": "or", "any": [{"t": "with", "s": subj, "o": o, "q": "all"}, {"t": "asp", "a": o, "b": subj, "q": "any"}]}]
    m = re.fullmatch(r"with (" + PLR + r"|benefic|malefic)'?s? aspect", r)
    if m:
        a = {"pl": [PL[m.group(1)]]} if m.group(1) in PL else {"grp": m.group(1)}
        return [{"t": "asp", "a": a, "b": subj, "q": "any"}]
    if re.fullmatch(r"(?:weak )?in (?:the )?dark (?:paksha|fortnight)|waning", r):
        return [{"t": "paksha", "p": "krishna"}]
    if re.fullmatch(r"(?:strong )?in (?:the )?bright (?:paksha|fortnight)|waxing", r):
        return [{"t": "paksha", "p": "shukla"}]
    if re.fullmatch(r"strong|very strong|powerful|well-placed|strong and well-placed|well placed|strong and unafflicted|strong in (?:own|exaltation)", r):
        return [{"t": "strong", "s": subj, "v": v}]
    if v != 1 and r == "":
        raise Fail("divisional-chart condition without a predicate")
    m = re.match(r"^(?:strong|powerful)\s+(?:and\s+)?(in .+)$", r)
    if m:
        return [{"t": "strong", "s": subj, "v": v}] + predicate(m.group(1), subj, ctx)
    if re.fullmatch(r"weak|very weak|debilitated or combust|combust or debilitated", r):
        return [{"t": "weak", "s": subj, "v": v}]
    if re.fullmatch(r"combust(?: within \d+ deg of sun)?|combust by sun|combust \w+", r):
        return [{"t": "combust", "s": subj}]
    if re.fullmatch(r"retrograde|retro", r):
        return [{"t": "retro", "s": subj}]
    if re.fullmatch(r"vargottama", r):
        return [{"t": "vargottama", "s": subj}]
    if re.fullmatch(r"afflicted|afflicted by malefics|under malefic affliction|with malefic affliction|severely afflicted", r):
        if r.startswith("severely"):
            raise Fail("'severely afflicted' has no stated threshold")
        return [{"t": "afflicted", "s": subj}]
    if re.fullmatch(r"unafflicted|free from affliction|not afflicted|free from malefic influence|without affliction", r):
        return [{"t": "afflicted", "s": subj, "neg": True}]
    # conjunction
    if re.fullmatch(r"(?:all\s+\w+\s+)?(?:conjunct|conjoined|in conjunction|together|joined|in one house|in the same house|in same house|in same sign|in the same sign)(?: in any house| anywhere)?", r):
        return [{"t": "conj", "s": subj}]
    m = re.match(r"^(?:conjunct|conjoined|in conjunction|together)\s+in\s+(.+)$", r)
    if m:
        hs = houses_of(m.group(1))
        out = [{"t": "conj", "s": subj}]
        if isinstance(hs, list):
            return out + [{"t": "inH", "s": subj, "h": hs, "from": "lagna", "q": "all", "v": v}]
        ss = signs_of(m.group(1))
        if ss:
            return out + [{"t": "inS", "s": subj, "signs": ss, "q": "all", "v": v}]
        raise Fail("cannot read the place of conjunction '%s'" % m.group(1))
    m = re.match(r"^(?:conjunct|conjoined|associated|in conjunction|together|joined)\s+with\s+(.+)$", r) or re.match(r"^with\s+(.+)$", r)
    if m:
        o_txt, plist, _ = strip_parens(m.group(1))
        o_txt = re.sub(r"\s+in any house$", "", o_txt)
        mm = re.match(r"^(.+?)\s+in\s+(.+)$", o_txt)
        place = None
        if mm and subject(mm.group(1), None):
            o_txt, place = mm.group(1), mm.group(2)
        o = {"pl": plist} if plist else subject(o_txt, None)
        if not o:
            mm2 = re.fullmatch(r"(?:a\s+|any\s+)?(benefic|malefic)s?", o_txt.strip())
            o = {"grp": mm2.group(1)} if mm2 else None
        if not o:
            raise Fail("cannot read the planet joined with ('%s')" % o_txt)
        res = [{"t": "with", "s": subj, "o": o, "q": "any" if plist or o.get("grp") else "all"}]
        if place:
            res += predicate("in " + place, subj, ctx)
        return res
    # aspects
    m = re.fullmatch(r"(?:in\s+)?mutual aspect|aspecting each other|aspect each other", r)
    if m:
        return [{"t": "mutasp", "s": subj}]
    m = re.match(r"^(?:aspected by|receiving aspect (?:of|from)|under (?:the )?aspect of|with (?:the )?aspect of)\s+(.+?)(\s+only)?$", r)
    if m:
        a_txt, plist, _ = strip_parens(m.group(1))
        a = {"pl": plist} if plist else subject(a_txt, None)
        if not a:
            mm = re.fullmatch(r"(?:a\s+|any\s+)?(benefic|malefic)s?", a_txt.strip())
            a = {"grp": mm.group(1)} if mm else None
        if not a:
            raise Fail("cannot read the aspecting planet ('%s')" % a_txt)
        res = [{"t": "asp", "a": a, "b": subj, "q": "any"}]
        if m.group(2) and a.get("grp") in ("benefic", "malefic"):
            res.append({"t": "asp", "a": {"grp": "malefic" if a["grp"] == "benefic" else "benefic"}, "b": subj, "q": "any", "neg": True})
        return res
    m = re.match(r"^(?:aspects|aspecting|aspect on|casting aspect on)\s+(?:the\s+)?(.+)$", r)
    if m:
        tgt = m.group(1).strip()
        hs = houses_of(tgt)
        if isinstance(hs, list):
            return [{"t": "asp", "a": subj, "bh": hs, "q": "any"}]
        b = subject(tgt, None)
        if b:
            return [{"t": "asp", "a": subj, "b": b, "q": "any"}]
        raise Fail("cannot read the aspect target ('%s')" % tgt)
    if re.fullmatch(r"aspecting|aspects", r):
        raise Fail("aspect without a stated target")
    # relationships between two subjects
    if re.fullmatch(r"(?:in\s+)?mutual kendras?|in kendras? (?:from|to) each other|in mutual kendra positions?|in kendra from each other", r):
        return [{"t": "rel", "s": subj, "k": [0, 3, 6, 9]}]
    if re.fullmatch(r"(?:in\s+)?(?:kendra or trikona|kendra/trikona) from each other|in mutual kendra or trikona", r):
        return [{"t": "rel", "s": subj, "k": [0, 3, 4, 6, 8, 9]}]
    if re.fullmatch(r"(?:in\s+)?mutual trines?|in trikona from each other|in trine (?:to|from) each other", r):
        return [{"t": "rel", "s": subj, "k": [0, 4, 8]}]
    if re.fullmatch(r"(?:in\s+)?(?:a\s+)?6-8 (?:relationship|position|from each other|axis)|in shadashtaka|6th and 8th from each other", r):
        return [{"t": "rel", "s": subj, "k": [5, 7]}]
    if re.fullmatch(r"(?:in\s+)?(?:a\s+)?2-12 (?:relationship|position|from each other)", r):
        return [{"t": "rel", "s": subj, "k": [1, 11]}]
    if re.fullmatch(r"(?:in\s+)?(?:mutual\s+)?(?:exchange|parivartana)(?: of signs| of houses)?|exchange signs|in sign exchange|exchanging signs", r):
        return [{"t": "exch", "s": subj}]
    if re.fullmatch(r"(?:in\s+)?(?:conjunction|conjunct)\s*/\s*aspect\s*/\s*exchange|in conjunction, aspect,? or exchange|in conjunction/aspect/exchange|conjunct or in mutual aspect|in conjunction or mutual aspect|conjunct or aspecting each other|in conjunction or aspect", r):
        alts = [{"t": "conj", "s": subj}, {"t": "mutasp", "s": subj}]
        if "exchange" in r:
            alts.append({"t": "exch", "s": subj})
        return [{"t": "or", "any": alts}]
    # sign / house placement ("in sagittarius in lagna", "in 2nd or 11th from moon", "in kendra from both lagna and moon")
    m = re.match(r"^in\s+(.+)$", r)
    if m:
        body = m.group(1).strip()
        frm = "lagna"
        mm = re.search(r"\s+from\s+(?:the\s+)?(lagna|ascendant|moon|chandra lagna|both lagna and moon|both lagna and the moon|lagna and moon both|lagna and moon)$", body)
        if mm:
            body = body[:mm.start()]
            frm = {"lagna": "lagna", "ascendant": "lagna", "moon": "moon", "chandra lagna": "moon"}.get(mm.group(1), "both")
        elif re.search(r"\s+from\s+", body):
            raise Fail("houses counted from '%s' are not supported" % body.split(" from ", 1)[1])
        # "<sign> in <house>"
        mm = re.match(r"^(.+?)\s+in\s+(.+)$", body)
        if mm:
            ss, hs = signs_of(mm.group(1)), houses_of(mm.group(2))
            if ss and isinstance(hs, list):
                return [{"t": "inS", "s": subj, "signs": ss, "q": "all", "v": v}, {"t": "inH", "s": subj, "h": hs, "from": frm, "q": "all", "v": v}]
            hs2, ss2 = houses_of(mm.group(1)), signs_of(mm.group(2))
            if isinstance(hs2, list) and ss2:
                return [{"t": "inH", "s": subj, "h": hs2, "from": frm, "q": "all", "v": v}, {"t": "inS", "s": subj, "signs": ss2, "q": "all", "v": v}]
        mm = re.fullmatch(r"(" + SGR + r") (?:lagna|ascendant)", body)
        if mm:
            return [{"t": "inS", "s": subj, "signs": [SIGNS.index(mm.group(1))], "q": "all", "v": v}, {"t": "inH", "s": subj, "h": [1], "from": "lagna", "q": "all", "v": v}]
        mm = re.fullmatch(r"(navamsa|navamsha|d-?9|dasamsa|d-?10) (?:lagna|ascendant)", body)
        if mm:
            return [{"t": "inH", "s": subj, "h": [1], "from": "lagna", "q": "all", "v": 9 if mm.group(1).startswith(("nav", "d9", "d-9")) else 10}]
        hs = houses_of(body)
        if hs == "ANY":
            return []
        if isinstance(hs, list):
            if frm == "both":
                return [{"t": "inH", "s": subj, "h": hs, "from": "lagna", "q": "all", "v": v}, {"t": "inH", "s": subj, "h": hs, "from": "moon", "q": "all", "v": v}]
            return [{"t": "inH", "s": subj, "h": hs, "from": frm, "q": "all", "v": v}]
        ss = signs_of(body)
        if ss:
            return [{"t": "inS", "s": subj, "signs": ss, "q": "all", "v": v}]
        mm = re.fullmatch(r"(" + "|".join(NAKS) + r")(?: nakshatra)?", body)
        if mm:
            return [{"t": "nak", "s": subj, "naks": [NAKS.index(mm.group(1))]}]
        raise Fail("cannot read the place '%s'" % body)
    raise Fail("predicate not recognised: '%s'" % r)


VERBS = r"(?:\s+(?:is|are|be|should be|must be|placed|posited|both|all|together|all three|all four|all five|each))*"
SPLIT = re.compile(r"^(?P<s>.+?)(?P<p>\s+(?:in|with|conjunct|conjoined|aspected|aspects|aspecting|exalted|debilitated|combust|retrograde|vargottama|strong|weak|afflicted|unafflicted|own|associated|joined|together|receiving|under|in mutual|in exchange|exchange|mutual)\b.*)$")


def bullet(text: str, prev):
    """Compile one bullet -> (conditions, subject used). Raises Fail."""
    t = norm(text)
    t, plist, hlist = strip_parens(t)
    low = t.lower()
    low = re.sub(r"\s+(?:simultaneously|also|additionally|too|as well)\b", "", low)
    low = re.sub(r"\bweak in (?:the )?dark (paksha|fortnight)", r"in dark \1", low)
    m = re.fullmatch(r"combustion(?: within \d+ (?:deg|degrees)(?: of (?:the )?sun)?)?(?: \(.*\))?", low)
    if m:
        if prev is None:
            raise Fail("'combustion' without a planet")
        return [{"t": "combust", "s": prev}], prev
    low = re.sub(r"^(?:plus|and|also|but|while|additionally|further)\s+", "", low)
    low = re.sub(r"^(?:if|when)\s+", "", low)
    low = re.sub(r"\b(?:any of|one of)\s+", "", low)
    if not low:
        return [], prev
    if re.search(r"\b(?:cusp\s+)?sub-?lord\b|\bsub lord\b", low):
        raise Fail("KP cusp sub-lord conditions are not evaluated by this engine")
    if re.search(r"\bat least\b|\bor more\b|\bmajority\b|\bminimum\b", text.lower()):
        raise Fail("counting quantifier ('at least'/'minimum'/'majority') is not expanded")
    if re.search(r"\bseverely\b|\bspecific\b|\bcertain\b|\bstrongly\b|\bgood strength\b|\bhighest dignity\b|\bpushkara\b|\bamsa\b|\bhora\b|\bstar\b|\bnakshatra lord\b", low):
        raise Fail("vague or unsupported qualifier ('%s')" % re.search(r"severely|specific|certain|strongly|good strength|highest dignity|pushkara|amsa|hora|star|nakshatra lord", low).group())
    # leading adjective before the subject: "Strong Lagna lord in kendra", "Retrograde 12th lord in 6th"
    m = re.match(r"^(strong|retrograde|exalted|combust|debilitated|vargottama)\s+(.+)$", low)
    if m and not re.match(r"^(?:in|and|or|with)\b", m.group(2)):
        adj, restl = m.group(1), m.group(2)
        try:
            c, sj = bullet(restl, prev)
        except Fail:
            # adjective + bare subject ("Exalted Saturn")
            sj = subject(restl, prev)
            if not sj:
                raise
            c = []
        node = {"strong": {"t": "strong", "s": sj, "v": 1}, "retrograde": {"t": "retro", "s": sj},
                "exalted": {"t": "dig", "s": sj, "d": ["exalted"], "v": 1}, "combust": {"t": "combust", "s": sj},
                "debilitated": {"t": "dig", "s": sj, "d": ["debilitated"], "v": 1}, "vargottama": {"t": "vargottama", "s": sj}}[adj]
        return [node] + c, sj
    # a line that only names the planets ("Mercury, Jupiter, and Venus") -> subject for the following lines
    sj = subject(re.sub(r"\s+(?:all|both|together)$", "", low), None) if not re.search(r"\b(?:in|with|aspect|conjunct)\b", low) else None
    if sj and not sj.get("grp"):
        return [], sj
    if re.search(r"\bgulika|mandi|upagraha|dhuma|vyatipata|parivesha|indrachapa|ketu-like\b", low):
        raise Fail("upagraha (Gulika/Mandi etc.) positions are not part of this check")
    m = re.fullmatch(r"planet\(?s?\)? in (?:the )?(\d{1,2})(?:st|nd|rd|th) (?:house )?from (?:the )?moon(?: \(?sun excluded\)?)?", text.lower().strip().rstrip("."))
    if m:
        excl = [0] if "sun excluded" in text.lower() else []
        return [{"t": "occ", "h": [int(m.group(1))], "n": 1, "from": "moon", "excl": excl}], prev
    m = re.fullmatch(r"planets on both sides of (?:the )?moon.*", low)
    if m:
        return [{"t": "occ", "h": [2], "n": 1, "from": "moon"}, {"t": "occ", "h": [12], "n": 1, "from": "moon"}], prev
    m = re.fullmatch(r"(" + PLR + r") (?:not conjoined with any planet|not conjunct any planet|alone|isolated|unaccompanied)(?: \w+)?", low)
    if m:
        return [{"t": "alone", "s": {"pl": [PL[m.group(1)]]}}], {"pl": [PL[m.group(1)]]}
    m = re.fullmatch(r"(" + PLR + r") in (?:the )?same sign in (?:rasi|d-?1) and (?:navamsa|d-?9)", low)
    if m:
        return [{"t": "vargottama", "s": {"pl": [PL[m.group(1)]]}}], {"pl": [PL[m.group(1)]]}
    m = re.fullmatch(r"(.+?) (?:as|is|=) (atmakaraka|amatyakaraka|darakaraka|putrakaraka|bhratrikaraka|matrikaraka|gnatikaraka)(?: \w+)?", low)
    if m and subject(m.group(1), None):
        sj = subject(m.group(1), None)
        return [{"t": "kar", "s": sj, "k": KAR[m.group(2)]}], sj
    m = re.fullmatch(r"(?:the\s+)?(lagna|ascendant|\d{1,2}(?:st|nd|rd|th)(?: house)?) (?:is|in) (" + SGR + r"(?:\s*(?:/|or|,)\s*" + SGR + r")*)", low)
    if m:
        h = houses_of(m.group(1)); ss = signs_of(m.group(2))
        if isinstance(h, list) and ss:
            return [{"t": "hsign", "h": h, "signs": ss}], prev
    m = re.fullmatch(r"(.+?) (?:influencing|influences|influence on) (?:the\s+)?(.+)", low)
    if m:
        sj = subject(re.sub(r"\s+(?:both|all)$", "", m.group(1)), prev)
        hs = houses_of(m.group(2))
        if sj and isinstance(hs, list):
            return [{"t": "inf", "a": sj, "bh": hs, "q": "all"}], sj
    m = re.fullmatch(r"multiple (malefic|benefic) aspects on (?:the\s+)?(.+)", low)
    if m and isinstance(houses_of(m.group(2)), list):
        return [{"t": "asp", "a": {"grp": m.group(1)}, "bh": houses_of(m.group(2)), "q": "any", "min": 2}], prev
    # house-centred lines
    m = re.fullmatch(r"(?:the\s+)?(lagna|\d{1,2}(?:st|nd|rd|th)) house (unafflicted|free from affliction|afflicted)", low)
    if m:
        return [{"t": "afflicted", "h": houses_of(m.group(1)), "neg": m.group(2) != "afflicted"}], prev
    m = re.fullmatch(r"(?:the\s+)?(lagna|\d{1,2}(?:st|nd|rd|th)) house occupied by (benefics|malefics) only", low)
    if m:
        g = m.group(2)[:-1]
        return [{"t": "occ", "h": houses_of(m.group(1)), "n": 1, "from": "lagna", "grp": g, "only": True}], prev
    m = re.fullmatch(r"(?:the\s+)?(lagna|\d{1,2}(?:st|nd|rd|th)) house with (?:multiple|two or more|several) (benefics|malefics|planets)", low)
    if m:
        g = {"benefics": "benefic", "malefics": "malefic"}.get(m.group(2))
        return [{"t": "occ", "h": houses_of(m.group(1)), "n": 2, "from": "lagna", "grp": g}], prev
    m = re.fullmatch(r"(?:the\s+)?((?:\d{1,2}(?:st|nd|rd|th)|lagna)(?:(?:,| and|, and| &) (?:\d{1,2}(?:st|nd|rd|th)))*) houses? (?:are |is |both )?(?:empty|unoccupied|vacant)", low)
    if m:
        return [{"t": "empty", "h": houses_of(m.group(1)), "from": "lagna"}], prev
    m = re.fullmatch(r"no (malefic|benefic) (affliction|aspects?|influence)", low)
    if m:
        if prev is None:
            raise Fail("'%s' without a target in this or the previous line" % low)
        if m.group(1) == "malefic" and m.group(2) == "affliction":
            return [{"t": "afflicted", "s": prev, "neg": True}], prev
        return [{"t": "inf" if m.group(2) == "influence" else "asp", "a": {"grp": m.group(1)}, "b": prev, "q": "any", "neg": True}], prev
    m = re.fullmatch(r"(?:all\s+)?(?:seven|7)\s+planets\s+in\s+(?:only|exactly)\s+(one|two|three|1|2|3) houses?", low)
    if m:
        return [{"t": "houses", "n": {"one": 1, "two": 2, "three": 3}.get(m.group(1)) or int(m.group(1))}], {"grp": "seven"}
    # whole-chart patterns ------------------------------------------------
    m = re.fullmatch(r"(?:all\s+)?(?:seven|7)\s+planets\s+(?:only\s+)?(?:in|occupy|occupying)\s+(?:houses?\s+)?(.+?)(?:\s+only)?", low)
    if m and not re.search(r"sign", m.group(1)):
        hs = houses_of(m.group(1))
        if not isinstance(hs, list) and hlist and re.fullmatch(r"(?:the\s+)?(?:middle|first|last)?\s*(?:\w+\s+)?houses?", m.group(1)):
            hs = hlist
        if isinstance(hs, list):
            return [{"t": "only", "h": hs, "from": "lagna"}], {"grp": "seven"}
        if re.fullmatch(r"first six houses(?: only)?", m.group(1)):
            return [{"t": "only", "h": [1, 2, 3, 4, 5, 6], "from": "lagna"}], {"grp": "seven"}
        if re.fullmatch(r"(four|4|three|3|five|5|six|6|seven|7) consecutive houses", m.group(1)):
            n = {"four": 4, "three": 3, "five": 5, "six": 6, "seven": 7}.get(m.group(1).split()[0], None) or int(m.group(1).split()[0])
            return [{"t": "consec", "n": n}], {"grp": "seven"}
    m = re.fullmatch(r"(?:all\s+)?(?:seven|7)\s+planets\s+(?:in|occupy)\s+(movable|fixed|dual|mutable|common|fiery|earthy|airy|watery|fire|earth|air|water)\s+signs(?:\s+only)?", low)
    if m:
        return [{"t": "inS", "s": {"grp": "seven"}, "signs": SIGN_GROUPS[m.group(1)], "q": "all", "v": 1}], {"grp": "seven"}
    m = re.fullmatch(r"(?:all\s+)?(?:seven|7)\s+planets\s+(?:occupy|in)\s+houses\s+excluding\s+kendras", low)
    if m:
        return [{"t": "only", "h": [2, 3, 5, 6, 8, 9, 11, 12], "from": "lagna"}], {"grp": "seven"}
    m = re.fullmatch(r"(?:all\s+)?(?:seven|7|all)\s+planets\s+(?:hemmed\s+)?between\s+rahu\s+and\s+ketu.*", low)
    if m:
        return [{"t": "rk"}], {"grp": "seven"}
    m = re.fullmatch(r"planets occupy exactly (\d|one|two|three|four|five|six|seven) (?:different )?(?:houses|signs)", low)
    if m:
        n = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}.get(m.group(1)) or int(m.group(1))
        return [{"t": "houses", "n": n}], {"grp": "seven"}
    m = re.fullmatch(r"no planets? in (?:houses? )?(.+?)(?: from (?:the )?(moon|lagna))?", low)
    if m:
        hs = houses_of(m.group(1))
        if isinstance(hs, list):
            return [{"t": "empty", "h": hs, "from": m.group(2) or "lagna"}], prev
        ss = signs_of(m.group(1))
        if ss:
            return [{"t": "inS", "s": {"grp": "seven"}, "signs": ss, "q": "none", "v": 1}], prev
    m = re.fullmatch(r"(?:the\s+)?(lagna|\d{1,2}(?:st|nd|rd|th)) house (?:must be |is |should be )?(?:empty|unoccupied|vacant)|(?:the\s+)?(lagna|\d{1,2}(?:st|nd|rd|th)) (?:must be |is )?empty", low)
    if m:
        h = houses_of(m.group(1) or m.group(2))
        return [{"t": "empty", "h": h, "from": "lagna"}], prev
    m = re.fullmatch(r"(?:multiple|two or more|several|many) planets in (?:the )?(.+)", low)
    if m and isinstance(houses_of(m.group(1)), list):
        return [{"t": "occ", "h": houses_of(m.group(1)), "n": 2, "from": "lagna"}], prev
    m = re.fullmatch(r"(three|four|five|3|4|5)[- ]planets? (?:conjunction )?in (?:the )?(.+)", low)
    if m and isinstance(houses_of(m.group(2)), list):
        n = {"three": 3, "four": 4, "five": 5}.get(m.group(1)) or int(m.group(1))
        return [{"t": "occ", "h": houses_of(m.group(2)), "n": n, "from": "lagna"}], prev
    if re.fullmatch(r"birth (?:on|at|during) (?:a )?new moon(?: day)?|born on (?:a )?new moon|amavasya birth|birth on amavasya", low):
        return [{"t": "tithi", "t2": "amavasya"}], prev
    if re.fullmatch(r"birth (?:on|at|during) (?:a )?full moon(?: day)?|born on (?:a )?full moon|purnima birth|birth on purnima", low):
        return [{"t": "tithi", "t2": "purnima"}], prev
    if re.fullmatch(r"(?:birth in |born in |moon in )?(?:dark|waning|krishna) (?:paksha|fortnight)(?: birth)?", low):
        return [{"t": "paksha", "p": "krishna"}], prev
    if re.fullmatch(r"(?:birth in |born in |moon in )?(?:bright|waxing|shukla) (?:paksha|fortnight)(?: birth)?", low):
        return [{"t": "paksha", "p": "shukla"}], prev
    m = re.fullmatch(r"(?:no|without)\s+(" + PLR + r"|benefic|malefic)\s+(?:aspect|influence)(?:\s+on\s+(.+))?", low)
    if m:
        a = {"pl": [PL[m.group(1)]]} if m.group(1) in PL else {"grp": m.group(1)}
        kind = "inf" if "influence" in low else "asp"
        if m.group(2):
            hs = houses_of(m.group(2))
            if isinstance(hs, list):
                return [{"t": kind, "a": a, "bh": hs, "q": "any", "neg": True}], prev
            b = subject(m.group(2), prev)
            if b:
                return [{"t": kind, "a": a, "b": b, "q": "any", "neg": True}], prev
            raise Fail("cannot read the target of 'no aspect' ('%s')" % m.group(2))
        if prev is None:
            raise Fail("'no %s aspect' without a target in this or the previous line" % m.group(1))
        return [{"t": kind, "a": a, "b": prev, "q": "any", "neg": True}], prev
    m = re.fullmatch(r"(?:the\s+)?(\d{1,2}(?:st|nd|rd|th)|lagna) house (?:aspected by|receives aspect (?:of|from)|with (?:the )?aspect of) (.+?)", low)
    if m:
        a = subject(m.group(2), None) or ({"grp": "benefic"} if "benefic" in m.group(2) else {"grp": "malefic"} if "malefic" in m.group(2) else None)
        if a:
            return [{"t": "asp", "a": a, "bh": houses_of(m.group(1)), "q": "any"}], prev
    m = re.fullmatch(r"(?:the\s+)?(\d{1,2}(?:st|nd|rd|th)|lagna)(?: house)? with (" + PLR + r") aspect", low)
    if m:
        return [{"t": "asp", "a": {"pl": [PL[m.group(2)]]}, "bh": houses_of(m.group(1)), "q": "any"}], prev
    m = re.fullmatch(r"no malefic (?:influence|affliction) (?:on|to) (?:the\s+)?(\d{1,2}(?:st|nd|rd|th)|lagna)(?: house)?", low)
    if m:
        return [{"t": "afflicted", "h": houses_of(m.group(1)), "neg": True}], prev
    m = re.fullmatch(r"(.+?) (?:conditions? (?:met|fulfilled|present)|(?:is |also )?(?:present|exists|formed)(?: in (?:the )?chart)?)(?:\s+.*)?", low)
    if m and re.search(r"\byoga\b", m.group(1)):
        nm = re.sub(r"\s+", " ", m.group(1)).strip()
        if re.search(r"\b(?:very|strong|any|some|powerful|major|multiple|several|good|great)\b", nm) or re.fullmatch(r"(?:a\s+)?raja yoga", nm):
            raise Fail("refers to an unspecified yoga ('%s')" % nm)
        return [{"t": "yoga", "name": nm}], prev
    # "<planet>-<planet> conjunction (in X)"
    m = re.fullmatch(r"(" + PLR + r"(?:\s*-\s*" + PLR + r")+)\s+conjunction(?:\s+in\s+(.+))?", low)
    if m:
        s = {"pl": [PL[x] for x in re.findall(PLR, m.group(1))]}
        res = [{"t": "conj", "s": s}]
        if m.group(2):
            hs = houses_of(m.group(2))
            if not isinstance(hs, list):
                raise Fail("cannot read the place of conjunction '%s'" % m.group(2))
            res.append({"t": "inH", "s": s, "h": hs, "from": "lagna", "q": "all", "v": 1})
        return res, s
    # subject + predicate --------------------------------------------------
    if re.match(r"^(?:placed |posited |situated |also |both |all three |all four |each )?" + KEYS + r"\b", low) and not re.match(r"^in\s+(?:" + PLR + r")\b", low):
        if prev is None and not plist and not HIST:
            raise Fail("condition without a subject, and the previous line names none")
        if plist and low.startswith(("both", "all", "each")):
            subj = {"pl": plist}
        else:
            mm = re.match(r"^(both|all three|all four|all five)\b", low)
            subj = backref(mm.group(1), prev) if mm else prev
        p_txt = re.sub(r"^(?:placed|posited|situated|also|both|all three|all four|each)\s+", "", low)
    else:
        m = SPLIT.match(low)
        if not m:
            raise Fail("no recognisable subject/predicate")
        s_txt, p_txt = m.group("s"), m.group("p")
        s_txt = re.sub(VERBS + r"$", "", s_txt).strip()
        isback = re.fullmatch(r"(?:all\s+|both\s+|the\s+)*(?:three|four|five|two|natural\s+)?\s*(?:benefics?|malefics?|planets|lords|of them|these|they)?(?:\s+planets)?", s_txt)
        if plist and isback:
            subj = {"pl": plist}
        else:
            subj = subject(s_txt, prev)
        if subj is None:
            if re.fullmatch(r"(?:placed|posited|situated|located|occupying|positioned|both|all three|all four|each|also)", s_txt) and prev:
                subj = prev
            else:
                raise Fail("subject not recognised: '%s'" % s_txt)
    conds = []
    for piece in re.split(r"\s+\+\s+|\s+and\s+(?=(?:in|with|aspected|aspects|exalted|debilitated|combust|retrograde|vargottama|strong|unafflicted|afflicted|own)\b)", p_txt.strip()):
        for ch in chunks(piece.strip()):
            conds += predicate(ch, subj, None)
    return conds, subj


def compile_formation(bullets: list[str], subject0=None):
    """-> (rule dict or None, problems list, notes list).  Each top-level condition carries `src`
    (the book line it came from) so the app can show line-by-line evidence.  subject0 = default
    subject for lines without one (used for strength / cancellation lines: the yoga's planets)."""
    conds, problems, notes = [], [], []
    prev = subject0
    HIST.clear()
    if subject0:
        HIST.append(subject0)
    for raw in bullets:
        t = norm(raw)
        if not t:
            continue
        # "Jupiter + Ketu in 5th" -> "Jupiter and Ketu in 5th"
        t = re.sub(r"(?i)\b(" + PLR + r")\s*\+\s*(?=" + PLR + r"\b)", r"\1 and ", t)
        t = re.sub(r"(?i)\b(" + PLR + r")\s*\+\s*(?=" + PLR + r"\b)", r"\1 and ", t)
        if not ASTRO.search(t) and not re.search(r"(?i)\byoga\b.*\b(?:conditions?|present|exists|formed|met)\b", t) and not re.match(r"(?i)^(?:both|all three|all four|all five|each)\b.*\b(?:strong|weak|conjunct|together|exalted|debilitated|combust|retrograde|vargottama|aspect)", t):
            notes.append(t)
            continue
        is_or = bool(re.match(r"^or\b", t, re.I))
        if re.match(r"^or vice versa\b", t, re.I):
            problems.append({"text": t, "why": "'or vice versa' (swapped roles) is not expanded automatically"})
            continue
        body = re.sub(r"^or\s+", "", t, flags=re.I)
        body = re.sub(r"(?i)^(.*\b(?:in|combust|debilitated|exalted|with|aspect\w*|retrograde|vargottama|strong|weak)\b.*?)\s+and\s+(?=(?:the\s+)?(?:\d{1,2}(?:st|nd|rd|th)\s+lord|lagna lord|" + PLR + r")\s+(?:in|is|combust|debilitated|exalted|with|aspect\w*|retrograde|vargottama)\b)", r"\1 + ", body)
        parts = [x for x in re.split(r"\s+\+\s+|,\s+(?=(?:the\s+)?(?:\d{1,2}(?:st|nd|rd|th)\s+lord|lagna lord|" + PLR + r")\s+(?:in|with|aspect|exalted|debilitated|conjunct)\b)", body, flags=re.I) if x.strip()]
        try:
            c, prev2, p_ = [], None, prev
            for part in parts:
                cc, sj = bullet(part, p_)
                c += cc
                if sj is not None:
                    p_ = prev2 = sj
                    if not HIST or HIST[-1] != sj:
                        HIST.append(sj)
        except Fail as e:
            problems.append({"text": t, "why": str(e)})
            continue
        if not c and prev2 is not None:
            prev = prev2
            continue
        if not c:
            problems.append({"text": t, "why": "line gives no checkable condition"})
            continue
        if is_or:
            if not conds:
                problems.append({"text": t, "why": "'OR' line without a previous condition"})
                continue
            last = conds.pop()
            conds.append({"t": "or", "any": [last, {"t": "and", "all": c}], "src": (last.get("src") or "") + " / " + t})
        else:
            node = dict({"t": "and", "all": c} if len(c) != 1 else c[0])
            node["src"] = t
            conds.append(node)
        if prev2 is not None:
            prev = prev2
    if problems or not conds:
        return None, problems, notes
    return {"t": "and", "all": conds}, problems, notes


if __name__ == "__main__":
    import json
    T = [
        ["Ketu, Moon, and Jupiter in Lagna", "All three conjunct"],
        ["Mercury in own sign (Gemini or Virgo) OR exaltation (Virgo)", "Placed in kendra from Lagna"],
        ["12th lord debilitated in dusthana", "11th lord exalted in kendra"],
        ["Moon, Saturn, and Rahu conjunct in any house", "Mercury debilitated or combust", "No Jupiter aspect"],
        ["All seven planets in 4th and 10th houses only"],
        ["5th lord and 11th lord in mutual kendras"],
        ["Lord of 4th and 9th houses in conjunction/aspect/exchange"],
        ["Venus exalted in 7th house (Pisces 7th)"],
        ["All benefics (Jupiter, Venus, Mercury, Moon) in 2nd house"],
        ["Jupiter in Sagittarius in Lagna"],
        ["Saraswati Yoga conditions met", "PLUS all three planets (Mercury, Jupiter, Venus) in own/exaltation"],
        ["No planets in houses 7-8-9-10-11-12"],
        ["Mercury in 8th house with Saturn"],
        ["Venus with malefic (Mars or Saturn)"],
        ["Aspected by benefics only (no malefic aspect)"],
        ["Moon in 12th house in Pisces", "Creates drum shape"],
        ["2nd lord in kendra from Lagna and Moon both"],
    ]
    for b in T:
        r, p, n = compile_formation(b)
        print("OK " if r else "-- ", b, "\n    ", json.dumps(r)[:300] if r else p, n or "")
