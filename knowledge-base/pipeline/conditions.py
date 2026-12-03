"""Explicit chart-placement conditions read from the wording of a verse.

Only three kinds of condition are extracted, and only when the verse states
them in so many words:

    ph  planet(s) in house(s)          "If Jupiter is in the 9th ..."
    lh  lord of a house in house(s)    "If the 5th lord is in the 2nd ..."
                                       "Bandhu's Lord is in Labh Bhava"
    ps  planet(s) in sign(s)           "Saturn in Aries ..."

A verse is split into sentences. Each sentence that yields at least one
condition becomes a *clause*. All conditions inside a clause must hold
together, and different clauses are alternatives (Saravali-style verse
ranges list several independent statements).

Nothing is inferred:
  * houses counted from the Moon, a karaka, Arudha or anything else
    ("7th from the Moon") are rejected;
  * divisional positions ("in Aries Navamsa") are rejected;
  * aspects, dignity, strength and conjunction are NOT parsed. A clause whose
    sentence mentions them gets x=1 ("further conditions not checked").

Each clause keeps character offsets into the rule's translation string so the
app can quote the exact sentence it matched. All normalisation is
length-preserving so the offsets stay valid.

Tone: positive/negative result words found in the sentence (simple negation
handled) are recorded as tp/tn. This is a keyword signal that the UI labels as
such. It is not an interpretation and not a score.
"""
from __future__ import annotations

import re
import unicodedata

PLANETS = {
    0: r"sun|surya|ravi",
    1: r"moon|candra|candr|chandra|chandr",
    2: r"mars|mangal|mangala|kuja|angarak|angaraka",
    3: r"mercury|budh|budha",
    4: r"jupiter|guru|brihaspati|brhaspati",
    5: r"venus|sukr|sukra|shukra|shukr",
    6: r"saturn|sani|shani",
    7: r"rahu",
    8: r"ketu",
}
P_RE = "|".join(f"(?:{v})" for v in PLANETS.values())
_P_LOOK = [(k, re.compile(rf"^(?:{v})$")) for k, v in PLANETS.items()]

ORDW = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
        "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
# Sanskrit bhava names as used in the BPHS (Sharma/1.HTM) translation; the
# number is the bhava itself, not a guess.
BHAVA = {"tanu": 1, "lagn": 1, "lagna": 1, "dhan": 2, "dhana": 2, "sahaj": 3, "sahaja": 3, "bandhu": 4, "sukh": 4,
         "sukha": 4, "putr": 5, "putra": 5, "ari": 6, "ripu": 6, "yuvati": 7, "kalatr": 7, "kalatra": 7, "randhr": 8,
         "randhra": 8, "dharm": 9, "dharma": 9, "karm": 10, "karma": 10, "labh": 11, "labha": 11, "vyaya": 12, "vyay": 12}
SIGNS = [r"aries|mesha|mesh", r"taurus|vrishabha|vrishabh|vrisha|vrsabha", r"gemini|mithuna|mithun",
         r"cancer|karkataka|karkata|karka|kark", r"leo|simha|simh", r"virgo|kanya", r"libra|tula|thula",
         r"scorpio|vrischika|vrishchika|vrischik|vrishchik", r"sagittarius|dhanus|dhanu", r"capricorn|makara|makar",
         r"aquarius|kumbha|kumbh", r"pisces|meena|meen"]
S_RE = "|".join(f"(?:{v})" for v in SIGNS)
_S_LOOK = [(k, re.compile(rf"^(?:{v})$")) for k, v in enumerate(SIGNS)]

ORD = r"(?:1[012]|[1-9])(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth"
BH = "|".join(sorted(BHAVA, key=len, reverse=True))
# one house reference: "9th", "9th house", "ascendant", "lagna", "Labh Bhava"
HREF = rf"(?:(?:{ORD})(?:\s+(?:house|bhava|bhav))?|ascendant|lagna|lagn|(?:{BH})\s+bhav(?:a)?)"
HLIST = rf"{HREF}(?:\s*(?:,|/|or|or\s+in|and)\s*(?:the\s+)?{HREF})*"
PLIST = rf"(?:{P_RE})(?:\s*(?:,|and|&|,\s*and)\s*(?:the\s+)?(?:{P_RE}))*"
SLIST = rf"(?:{S_RE})(?:\s*(?:,|/|or|or\s+in)\s*(?:{S_RE}))*"
VERB = (r"(?:\s*,?\s*(?:is|be|being|are|were|was|will\s+be|should\s+be|happens\s+to\s+be|happen\s+to\s+be|stands?|"
        r"remains?|placed|posited|situated|located|stationed|resides?|falls?|goes|go|be\s+placed|is\s+placed|"
        r"is\s+posited|be\s+posited))*")
IN = r"\s+(?:in|into)\s+(?:the\s+)?"
OCC = r"\s+(?:is\s+|be\s+)?(?:occupies|occupy|occupying|tenants?|tenanting)\s+(?:the\s+)?"

# what may NOT follow a house/sign reference: counted from something other than the Lagna, or a varga
BAD_AFTER = re.compile(
    r"^\s*(?:house\s+|bhava\s+)?(?:from|to|of|counted|reckoned)\s+(?!(?:the\s+)?(?:lagna|lagn|ascendant)\b)"
    r"|^\s*(?:navamsa|navamsha|amsa|amsha|drekkana|drekana|decanate|dwadasamsa|trimsamsa|hora|varga|bhava\s+chalit|"
    r"saptamsa|dasamsa|shashtiamsa)"
    r"|^\s*(?:\d+\s*/\s*\d+\s+)?(?:part|portion|half|quarter|degrees?|division|years?|months?|days?|ghatis?|watch|"
    r"hours?|dreshkana|pada|quarter)\b", re.I)
# worked examples ("Chart No. 12 ... the Moon is in the 4th") describe one horoscope; they are not rules
EXAMPLE = re.compile(r"\bchart\s*(?:no|number)\b|\bin\s+(?:the\s+)?(?:above|this|following)\s+(?:chart|horoscope|case)\b|"
                     r"\bborn\s+on\b|\blat\.\s*\d|\bballance\s+of\b|\bbalance\s+of\s+\w+'?s?\s+dasa\b|\bnative\s+of\s+chart\b", re.I)
BAD_BEFORE = re.compile(r"(?:sign\s+occupied\s+by|dispositor\s+of|navamsa\s+(?:lord\s+)?of|from)\s+(?:the\s+)?$", re.I)

R_PH = re.compile(rf"\b(?P<p>{PLIST})\b(?:{VERB}(?:{IN})|{OCC})(?P<h>{HLIST})\b", re.I)
R_HP = re.compile(rf"\b(?P<h>{HLIST})\s+(?:house\s+)?(?:is\s+|be\s+)?(?:occupied|tenanted|joined)\s+by\s+(?:the\s+)?(?P<p>{PLIST})\b", re.I)
LORD = (rf"(?:(?:the\s+)?lord\s+of\s+(?:the\s+)?(?P<l1>{HREF})|(?:the\s+)?(?P<l2>{ORD})\s+(?:house\s+)?lord|"
        rf"(?P<l3>{BH}|ascendant|lagna)(?:'s|s)?\s+lord|(?:the\s+)?(?P<l4>ascendant|lagna)\s+lord)")
R_LH = re.compile(rf"\b{LORD}\b(?:{VERB}(?:{IN})|{OCC})(?P<h>{HLIST})\b", re.I)
R_PS = re.compile(rf"\b(?P<p>{PLIST})\b(?:{VERB}(?:{IN})|{OCC})(?P<s>{SLIST})\b", re.I)

EXTRA = re.compile(r"aspect|conjoin|conjunct|conjunction|associat|join|together|with\s+(?:a|the|an)?\s*(?:malefic|benefic|lord|"
                   + P_RE + r")|exalt|debilitat|fall\b|own\s+(?:house|sign|rasi|bhava)|strong|weak|combust|retrograd|"
                   r"navamsa|hemmed|malefic|benefic|friend|enem(?:y|ies)'?s?\s+(?:sign|house|rasi)|moolatrikona|vargottama|"
                   r"waxing|waning|full\s+moon|day\s+birth|night\s+birth|birth\s+(?:by|at|in)\s+(?:day|night)", re.I)

POS = [r"wealth(?:y)?", r"rich(?:es)?", r"opulen(?:t|ce)", r"prosper(?:ous|ity|s)?", r"happ(?:y|iness)", r"fortunate",
       r"famous", r"fame", r"renown(?:ed)?", r"learned", r"virtuous", r"honou?r(?:ed|able|s)?", r"respected", r"kingly",
       r"king\s+or\s+equal\s+to\s+a\s+king", r"equal\s+to\s+a\s+king", r"becomes?\s+a\s+king", r"will\s+be\s+a\s+king", r"success(?:ful)?", r"gains?", r"long[\s-]lived", r"long\s+life", r"healthy", r"good\s+health",
       r"charming", r"handsome", r"beautiful", r"generous", r"intelligen(?:t|ce)", r"wise", r"wisdom", r"comforts?",
       r"conveyances?", r"vehicles?", r"eminen(?:t|ce)", r"affluen(?:t|ce)", r"splendou?r", r"auspicious",
       r"good\s+(?:results|effects)", r"truthful", r"skil(?:l)?ful", r"religious", r"devoted", r"pious", r"liberal",
       r"victor(?:y|ious)", r"authority", r"minister", r"leader"]
NEG = [r"poor", r"poverty", r"indigen(?:t|ce)", r"penury", r"diseases?", r"diseased", r"sick(?:ness|ly)?", r"ill(?:ness|-health)?",
       r"miser(?:y|able)", r"unhapp(?:y|iness)", r"sorrows?(?:ful)?", r"grief", r"griefs", r"distress(?:ed)?", r"troubles?(?:d)?",
       r"loss(?:es)?", r"los(?:e|es|ing)\b", r"enem(?:y|ies)", r"quarrel(?:s|some)?", r"wicked", r"sinful", r"short[\s-]lived",
       r"short\s+life", r"early\s+death", r"death", r"debts?", r"fears?(?:ful)?", r"danger(?:s|ous)?", r"theft", r"thieves",
       r"imprison(?:ed|ment)?", r"accidents?", r"wounds?(?:ed)?", r"widow(?:ed)?", r"barren", r"childless", r"cruel", r"ugly",
       r"defective", r"deformed", r"insan(?:e|ity)", r"ruin(?:ed)?", r"suffer(?:s|ing|ings)?", r"harm(?:ed)?", r"wretched",
       r"evil", r"mean\b", r"base\b", r"despised", r"disgrace", r"destitute", r"bad\s+(?:results|effects)"]
NEGATORS = re.compile(r"(?:\bnot|\bno|\bnever|free\s+from|without|devoid\s+of|bereft\s+of|deprived\s+of|lacks?|lacking)\s+(?:\w+\s+)?$", re.I)
WINS_OVER = re.compile(r"(?:destroy(?:s|er)?|destruction\s+of|conquer(?:s|or)?|victor(?:y|ious)\s+over|overcome|vanquish(?:es)?|"
                       r"defeat(?:s)?|subdue(?:s)?|free\s+from|without|devoid\s+of|no)\s+(?:\w+\s+)?$", re.I)
POS_RE = re.compile(r"\b(?:" + "|".join(POS) + r")\b", re.I)
NEG_RE = re.compile(r"\b(?:" + "|".join(NEG) + r")\b", re.I)


def _norm(t: str) -> str:
    """Lower-case, strip diacritics and fix common OCR digit errors. Length-preserving."""
    out = []
    for c in t:
        b = unicodedata.normalize("NFKD", c)[:1] or c
        b = b.lower()
        if c in "\u2019\u2018\u02bc`":
            b = "'"
        out.append(b if len(b) == 1 else c)
    s = "".join(out)
    for a, b in (("i ith", "11th"), ("l2th", "12th"), ("i2th", "12th"), ("llth", "11th"), ("ilth", "11th"),
                 ("1lth", "11th"), ("l1th", "11th"), ("i1th", "11th"), ("l0th", "10th"), ("i0th", "10th"),
                 ("lst ", "1st "), ("2rd", "3rd")):
        if len(a) == len(b):
            s = s.replace(a, b)
    assert len(s) == len(t)
    return s


def _house(tok: str) -> int | None:
    tok = re.sub(r"\s+(?:house|bhava|bhav)$", "", tok.strip())
    m = re.match(r"^(1[012]|[1-9])(?:st|nd|rd|th)$", tok)
    if m:
        return int(m.group(1))
    if tok in ORDW:
        return ORDW[tok]
    if tok in ("ascendant", "lagna", "lagn"):
        return 1
    return BHAVA.get(tok)


def _houses(lst: str) -> list[int]:
    toks = re.split(r"\s*(?:,|/|\bor\s+in\b|\bor\b|\band\b)\s*(?:the\s+)?", lst)
    hs = [_house(t) for t in toks if t.strip()]
    return sorted(set(h for h in hs if h)) if all(hs) else []


def _planets(lst: str) -> list[int]:
    out = []
    for t in re.split(r"\s*(?:,\s*and|,|and|&)\s*(?:the\s+)?", lst):
        t = t.strip()
        if not t:
            continue
        k = next((k for k, rx in _P_LOOK if rx.match(t)), None)
        if k is None:
            return []
        out.append(k)
    return sorted(set(out))


def _signs(lst: str) -> list[int]:
    out = []
    for t in re.split(r"\s*(?:,|/|\bor\s+in\b|\bor\b)\s*", lst):
        t = t.strip()
        if not t:
            continue
        k = next((k for k, rx in _S_LOOK if rx.match(t)), None)
        if k is None:
            return []
        out.append(k)
    return sorted(set(out))


def _ok_context(s: str, m: re.Match, grp: str) -> bool:
    if BAD_AFTER.search(s[m.end(grp):m.end(grp) + 40]):
        return False
    if BAD_BEFORE.search(s[max(0, m.start() - 40):m.start()]):
        return False
    return True


SENT = re.compile(r"(?<!\bNo\.)(?<!\bno\.)(?<!\bNos\.)(?<!\bviz\.)(?<!\bi\.e\.)(?<!\be\.g\.)(?<!\bSt\.)(?<!\bCh\.)"
                  r"(?<!\bvs\.)(?<!\bcf\.)(?<!\bVol\.)(?<!\bp\.)(?<!\bpp\.)(?<=[.;!?])\s+(?=[A-Z0-9(\"'])|\n{2,}")


def sentences(text: str):
    """(start, end) spans of sentences; splits on . ; ! ? followed by a capital/digit."""
    start = 0
    for m in SENT.finditer(text):
        if m.start() > start:
            yield start, m.start()
        start = m.end()
    if start < len(text):
        yield start, len(text)


def tone(s: str) -> tuple[list[str], list[str]]:
    pos, neg = [], []
    for m in POS_RE.finditer(s):
        w = m.group(0)
        (neg if NEGATORS.search(s[max(0, m.start() - 30):m.start()]) else pos).append(w)
    for m in NEG_RE.finditer(s):
        w = m.group(0)
        pre = s[max(0, m.start() - 40):m.start()]
        wm = WINS_OVER.search(pre)
        if wm:
            pos.append(re.sub(r"\s+", " ", wm.group(0) + w))
        elif not NEGATORS.search(pre):
            neg.append(w)
    dedup = lambda xs: sorted(set(x.lower() for x in xs))
    return dedup(pos), dedup(neg)


def extract(text: str | None) -> list[dict]:
    """Clauses: {c: [conditions], o: [start, end], x: 0|1, tp: [...], tn: [...]}"""
    if not text:
        return []
    low = _norm(text)
    clauses = []
    for a, b in sentences(text):
        s = low[a:b]
        if len(s) < 12 or EXAMPLE.search(s):
            continue
        conds, spans = [], []
        for m in R_LH.finditer(s):
            l = next((m.group(g) for g in ("l1", "l2", "l3", "l4") if m.group(g)), None)
            lh = _house(l) if l else None
            hs = _houses(m.group("h"))
            if lh and hs and _ok_context(s, m, "h") and not BAD_AFTER.search(s[m.end(next(g for g in ("l1", "l2", "l3", "l4") if m.group(g))):][:30]):
                conds.append({"k": "lh", "l": lh, "h": hs, "t": [a + m.start(), a + m.end()]})
                spans.append((m.start(), m.end()))
        def free(m):
            return not any(m.start() < e and m.end() > st for st, e in spans)
        for rx in (R_PH, R_HP):
            for m in rx.finditer(s):
                if not free(m):
                    continue
                # "lord of the 9th, Jupiter, is in the 7th" -> the planet clause is fine, but a planet that
                # is only the *possessor* ("Jupiter's lord in ...") is not a placement
                if re.search(r"'s\s*$", s[m.start("p"):m.end("p")]) or re.match(r"\s*'s\b", s[m.end("p"):]):
                    continue
                ps, hs = _planets(m.group("p")), _houses(m.group("h"))
                if ps and hs and _ok_context(s, m, "h"):
                    conds.append({"k": "ph", "p": ps, "h": hs, "t": [a + m.start(), a + m.end()]})
                    spans.append((m.start(), m.end()))
        for m in R_PS.finditer(s):
            if not free(m):
                continue
            ps, ss = _planets(m.group("p")), _signs(m.group("s"))
            if ps and ss and _ok_context(s, m, "s"):
                conds.append({"k": "ps", "p": ps, "s": ss, "t": [a + m.start(), a + m.end()]})
                spans.append((m.start(), m.end()))
        uniq = {}
        for c in conds:
            uniq.setdefault(describe(c), c)
        conds = list(uniq.values())
        if not conds:
            continue
        # a statement with more than four placements is a table or a list, not a rule
        if len(conds) > 4:
            continue
        rest = s
        for st, e in sorted(spans, reverse=True):
            rest = rest[:st] + " " * (e - st) + rest[e:]
        tp, tn = tone(s)
        clauses.append({"c": conds, "o": [a, b], "x": 1 if EXTRA.search(rest) else 0, "tp": tp, "tn": tn})
    # identical condition sets (e.g. a heading "JUPITER IN THE 9th" and the sentence under it): keep the fuller one
    best = {}
    for cl in clauses:
        sig = "|".join(sorted(describe(c) for c in cl["c"]))
        if sig not in best or (cl["o"][1] - cl["o"][0]) > (best[sig]["o"][1] - best[sig]["o"][0]):
            best[sig] = cl
    return sorted(best.values(), key=lambda cl: cl["o"][0])


def describe(c: dict) -> str:
    PL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    SG = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn",
          "Aquarius", "Pisces"]
    hs = lambda xs: "/".join(map(str, xs))
    if c["k"] == "ph":
        return f"{'+'.join(PL[p] for p in c['p'])} in house {hs(c['h'])}"
    if c["k"] == "lh":
        return f"lord of {c['l']} in house {hs(c['h'])}"
    return f"{'+'.join(PL[p] for p in c['p'])} in {'/'.join(SG[s] for s in c['s'])}"


if __name__ == "__main__":
    T = [
        ("If the 5th lord is in the 2nd, the native will have many sons and wealth, be honourable.", ["lord of 5 in house 2"]),
        ("If Jupiter is in the ascendant or in the 7th house, and be aspected by benefics, longevity increases.", ["Jupiter in house 1/7"]),
        ("If the Moon is in the 7th as the 7th lord is in the 12th and Venus is weak, no felicity.", ["lord of 7 in house 12", "Moon in house 7"]),
        ("If the Moon is in the 7th/8th from a malefic, predict early death.", []),
        ("17-22. JUPITER IN THE 9th IN ASPECT TO TWO PLANETS. If Jupiter is in the 9th and is in aspect to Mars, one will be learned.", ["Jupiter in house 9"]),
        ("If Lagn\u2019s Lord is a benefic, while Bandhu\u2019s Lord is in Labh Bhava, the native will obtain conveyances.", ["lord of 4 in house 11"]),
        ("Saturn in Aries Navamsa makes one poor.", []),
        ("If Saturn is in Aries, the native will be poor and wicked.", ["Saturn in Aries"]),
        ("If Vyatipata is in the I Ith, the native will be opulent.", []),
        ("Mars and Saturn in the 8th cause danger. If the 9th house is occupied by Jupiter one is fortunate.", ["Mars+Saturn in house 8", "Jupiter in house 9"]),
        ("If Jupiter is in the 4th from the Moon, Gajakesari Yoga.", []),
        ("The lord of the 10th placed in the 10th makes one a king.", ["lord of 10 in house 10"]),
        ("One Rupa is obtained by Budh in the first 1/3 part of day time.", []),
        ("In Chart No. 121, the Moon is in the 4th aspected by Jupiter.", []),
        ("Should Leo be the 5th house as Saturn, the Moon and Jupiter are in the llth, the native will be affluent.", ["Moon+Jupiter+Saturn in house 11"]),
    ]
    bad = 0
    for text, want in T:
        got = [describe(c) for cl in extract(text) for c in cl["c"]]
        ok = sorted(got) == sorted(want)
        bad += not ok
        print("ok " if ok else "BAD", got, "| want", want)
    print("tone:", tone("he will be wealthy, not wicked, free from diseases, will destroy enemies, bereft of sons and poor"))
    assert bad == 0, f"{bad} self-test failures"
    print("conditions self-test OK")
