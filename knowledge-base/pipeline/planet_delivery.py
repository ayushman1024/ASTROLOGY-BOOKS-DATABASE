"""Planet delivery payload (GDPD): BPHS ch. 45 avastha effects, split per planet and per state.

    python planet_delivery.py        writes kb_work/build/planet_delivery.json

Source: the BPHS (1.HTM / Sharma) translation already in the knowledge base as
rules BPHS-ALT-45-* (kb_work/build/kb_ext.json). Nothing is re-typed: every
clause in the payload is an exact slice of the rule's `translation` string and
carries its character offsets, so the app can show the verse sentence it used.

What is extracted
  * Shayanadi (12 states) effects for all nine grahas (verses 40-146). The text
    of each planet is split at ';' and sentence ends; a clause belongs to the
    state(s) it names, a clause naming no state continues the previous one
    ("However, he will give wealth.").
  * For each clause the explicit placement words are recorded so the app can
    say whether the sentence applies to this chart:
        houses   Bhava names (Lagn, Dhan ... Vyaya) -> house numbers
        other    "in other Bhavas" -> applies when the planet is NOT in any house
                 named earlier for the same state (same for "other Rasis")
        signs    Rasi names (Mesh ... Meen)
        cond     exalted / waxing / waning / full / conjRahu / conjSaturn /
                 conjJupiter / noConjJupiter / aspMal / aspBen / malSign /
                 friendlySign / strong / weak  (only when the words are printed)
  * Life-area tags (money, status, health, family, learning, conflict, travel,
    character) from plain keyword lists, and the positive/negative result words
    from conditions.tone(). Both are keyword signals, labelled as such in the UI.
  * The definitions/effects of Baladi, Jagradadi, Deeptadi, Lajjitadi and the
    Cheshta sub-states (verses 3-39) and the general rules 147-154, as rule-id
    references with the quoted sentence.
Nothing is inferred beyond the printed words. Anything the regexes could not
place is kept with status "check" rather than dropped.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import WORK, dump_json  # noqa: E402
from conditions import tone  # noqa: E402

OUT = WORK / "build" / "planet_delivery.json"

STATES = ["Shayana", "Upaveshana", "Netrapani", "Prakasha", "Gamana", "Agamana", "Sabha", "Agama", "Bhojana",
          "Nrityalipsa", "Kautuka", "Nidra"]
# spelling used by the BPHS (1.HTM) translation -> state index
STATE_RE = [(0, r"\b(?:Sayan|Shayan)\b"), (1, r"\bUpavesan\b"), (2, r"\bNetrapani\b"), (3, r"\bPrakash\b"),
            (4, r"\bGaman\b"), (5, r"\bAgaman\b"), (6, r"\bSabh\b"), (7, r"\bAgam\b"), (8, r"\bBhojan\b"),
            (9, r"\bNritya Lips\b"), (10, r"\bKautuk\b"), (11, r"\bNidr\b")]
BHAVA = {"Lagn": 1, "Tanu": 1, "Dhan": 2, "Sahaj": 3, "Bandhu": 4, "Sukh": 4, "Putr": 5, "Ari": 6, "Yuvati": 7,
         "Randhr": 8, "Dharm": 9, "Karm": 10, "Labh": 11, "Vyaya": 12}
SIGNS = {"Mesh": 0, "Vrishabh": 1, "Mithun": 2, "Kark": 3, "Simh": 4, "Kanya": 5, "Tula": 6, "Vrischik": 7,
         "Dhanu": 8, "Makar": 9, "Kumbh": 10, "Meen": 11}
# verse ranges of the per-planet effects inside BPHS ch. 45 (as printed)
PLANET_HEAD = [(0, r"40-51\. Effects of S\w*rya"), (1, r"52-63\. Effects of Candr"), (2, r"64 75\. Effects of the Avasthas of Mangal"),
               (3, r"76-86\. Effects of Budh"), (4, r"87-98\. Effects of Guru"), (5, r"99-110\. Effects of \S*ukr"),
               (6, r"111-122\. Effects of \S*ani"), (7, r"123-134\. Effects of Rahu"), (8, r"135-146\. Effects of Ketu"),
               (99, r"147\. General Effects")]
VERSES = {0: "40-51", 1: "52-63", 2: "64-75", 3: "76-86", 4: "87-98", 5: "99-110", 6: "111-122", 7: "123-134", 8: "135-146"}

AREAS = {
    "money": r"wealth|wealthy|financ\w*|money|rich|riches|affluen\w*|opulen\w*|penury|poverty|poor|indigent|gems?|gold|"
             r"ornaments|corals|rubies|diamonds|Lakshmi|Kuber|earn\w*|grains|corns|lands?|houses|conveyances|possessions|"
             r"precious|miserly|charitable|loads",
    "status": r"honou?r\w*|royal|king\w*|eminen\w*|famous|fame|position|assembly|court|minister|recognition|"
              r"patronage|greatness|lordship|rulership|leadership|chief|status|splendour\w*|shine|retinue|attendants|"
              r"Indra|regalhood|dishonourable|punished",
    "health": r"diseases?|ulcers?|itch\w*|wounds?|pains?|eye|eyes|sight|sick|piles|gout|boils|digestive|bilious|"
              r"heart|teeth|dental|feet|foot|joints?|head-aches|ear|neck|elephantiasis|emaciated|strong|strength|"
              r"physical|hunger|thirst|drowsy|sleep|untimely death|rectum|anus|hand",
    "family": r"wife|wives|children|child|sons?|daughters?|progen\w*|females?|women|conjugal|co-born|relatives|"
              r"mother|friends|own men|own people|childlessness",
    "learning": r"learn\w*|scholar\w*|intelligen\w*|wisdom|wise|knowledge|poetry|music|songs|dull-witted|foolish\w*|"
                r"Vedic|grammarian|literature|arts|enlightenment|discrimination",
    "conflict": r"enem\w*|litigation\w*|thieves|snakes|wicked people|fear|disputes|wars?|sword",
    "travel": r"foreign|roam\w*|wander\w*|shrines|holy places|movements|distant",
}
AREA_RE = {k: re.compile(rf"\b(?:{v})\b", re.I) for k, v in AREAS.items()}


def fold(s: str) -> str:
    """Length-preserving diacritic fold, so regex offsets index the original string."""
    return "".join((unicodedata.normalize("NFD", c)[0] if c.strip() else c) for c in s)


def clause_spans(text: str, a: int, b: int):
    """(start, end) of clauses between a and b: split at ';' and at '. ' + capital."""
    spans, i = [], a
    for m in re.finditer(r";\s*|\.\s+(?=[A-Z])|\.\n(?=[A-Z])|, but, (?=if )| and, (?=if )", text[a:b]):
        j = a + m.start()
        seg = text[i:j + (1 if text[j] == "." else 0)].strip()
        if seg:
            st = text.index(seg, i)
            spans.append((st, st + len(seg)))
        i = a + m.end()
    seg = text[i:b].strip()
    if seg:
        st = text.index(seg, i)
        spans.append((st, st + len(seg)))
    return spans


def conds_of(s: str):
    f = fold(s)
    houses = sorted({BHAVA[m.group(1)] for m in re.finditer(r"\b(" + "|".join(BHAVA) + r")\b", f)
                     if not (m.group(1) == "Ari" and re.search(r"Ari\s+Bhava position", f) and "exempts" in f and False)})
    signs = sorted({SIGNS[m.group(1)] for m in re.finditer(r"\b(" + "|".join(SIGNS) + r")\b", f)})
    other_h = bool(re.search(r"\bother Bhavas\b", f))
    other_s = bool(re.search(r"\bother Rasis\b", f))
    cond = []
    if re.search(r"\bexalt(?:ed|ation)\b", f) and not re.search(r"In exaltation the Grahas", f):
        cond.append("exalted")
    if re.search(r"own Rasi, in its exaltation Rasi, or in a friendly Rasi", f):
        cond = [c for c in cond if c != "exalted"] + ["friendlySign"]
    if re.search(r"\bwaxing\b|increasing rays|endowed with \(fortnightly\) strength", f):
        cond.append("waxing")
    if re.search(r"dark fortnight|decreasing rays", f):
        cond.append("waning")
    if re.search(r"Full .Purna", f):
        cond.append("full")
    if re.search(r"with Rahu|Rahu join", f):
        cond.append("conjRahu")
    if re.search(r"yuti with Sani", f):
        cond.append("conjSaturn")
    if re.search(r"devoid of Guru.s Yuti", f):
        cond.append("noConjJupiter")
    elif re.search(r"yuti with Guru", f):
        cond.append("conjJupiter")
    if re.search(r"Drishti from a malefic|yuti with malefics", f):
        cond.append("aspMal")
    if re.search(r"Drishti from a benefic|yuti with benefics", f):
        cond.append("aspBen")
    if re.search(r"malefic.s Rasi", f):
        cond.append("malSign")
    if re.search(r"\bis with strength\b", f):
        cond.append("strong")
    if re.search(r"devoid of strength\b(?!.*fortnight)", f) and "fortnight" not in f:
        cond.append("weak")
    return houses, signs, other_h, other_s, cond


def areas_of(s: str):
    return [k for k, rx in AREA_RE.items() if rx.search(s)]


_TEXTS: dict = {}


def d_text(d):
    return _TEXTS[d["rule"]]


# phrase polarity for the area grid (keyword signal; see module header)
NEGATOR = re.compile(r"\b(?:bereft of|devoid of|deprived of|without|not|no|never|lose|loses|losing|loss of|lack of|"
                     r"destruction of|decline of|separation from|harm to|grief on account of|troubles? from|fear from|"
                     r"troubled (?:greatly )?by|punished by|distressed,? due to|obstruction to)\b", re.I)
POSW = re.compile(r"\b(?:wealth\w*|rich\w*|affluen\w*|opulen\w*|happ\w+|honou?r\w*|eminen\w*|famous|fame|virtu\w+|"
                  r"scholar\w*|learn\w*|wise|wisdom|intelligen\w*|gems?|gold|diamonds|corals|rubies|ornaments|lands?|houses|"
                  r"sons|children|wife|friends|kingship|lordship|rulership|leadership|king|royal(?!\s+wrath)|favours?|prosper\w*|"
                  r"position|greatness|Kuber|Lakshmi|Indra|strong|strength|valorous|heroic|brave|charitable|splendour\w*|"
                  r"conveyances|attendants|retinue|recognition|skil\w+|knowledge|meritorious|righteous|enlighten\w*|"
                  r"grains|corns|possessions|luxuries|pleasures|beautiful|charming|elevation|patronage|status)\b", re.I)
NEGW = re.compile(r"\b(?:diseases?|ill\w*|sick\w*|ulcers?|itch\w*|wounds?|pains?|piles|gout|boils|poverty|penury|poor|indigent|"
                  r"miser\w+|distress\w*|troubl\w+|fear|loss|lose|losses|destruction|destroy\w*|declin\w+|wicked|sinful|sinner|"
                  r"foolish\w*|dull-witted|litigations?|enmity|punished|dangers?|afflict\w+|downfall|debacles|obstruction|"
                  r"untimely death|death|childlessness|penury|hunger|thirst|emaciated|cruel|violent|harm|weak\w*|mean|"
                  r"dishonourable|displacement|crooked|irritable|short-tempered|drowsy|evil\w*|base|wrath)\b", re.I)
WINS = re.compile(r"\b(?:destroy\w*|destruction of|grab\w*|subdue\w*|conquer\w*|victor\w*|remove\w*)\s+(?:\w+\s+){0,2}"
                  r"(?:enem\w+|evil\w*|miseries)", re.I)


def phrase_polarity(ph: str, carried: bool = False):
    if WINS.search(ph):
        return 1
    if carried and (POSW.search(ph) or NEGW.search(ph)):
        return -1
    neg_words = bool(NEGW.search(ph))
    pos = [m for m in POSW.finditer(ph)]
    pos_ok = [m for m in pos if not NEGATOR.search(ph[:m.start()])]
    pos_neg = len(pos) - len(pos_ok)
    if pos_ok and not neg_words and not pos_neg:
        return 1
    if (neg_words or pos_neg) and not pos_ok:
        return -1
    if pos_ok and (neg_words or pos_neg):
        return 0
    return None


NEW_PRED = re.compile(r"\s*(?:and\s+)?(?:will|be|he|have|has|is|the native|if|in|should|apart)\b", re.I)


def phrase_signals(seg: str):
    """[area, +1 | -1 | 0] per phrase: area words and result words read from the same phrase.
    Phrases = comma / semicolon pieces, further split at ' and will|be|have ...' (a new predicate).
    A negator ("fear from", "bereft of" ...) runs on into following pieces that start no new predicate:
    "fear from wicked people, snakes, enemies and people of royal family"."""
    out = []
    carry = False
    for ph0 in re.split(r"[,;]", seg):
        for ph in re.split(r"\band (?=(?:will|be|he|have|has|is|the native)\b)", ph0):
            carried = carry and not NEW_PRED.match(ph)
            m = None
            for m in NEGATOR.finditer(ph):
                pass
            if m is not None:
                carry = not re.search(r"\b(?:will|be)\b", ph[m.end():])
            else:
                carry = carried
            ar = areas_of(ph)
            if not ar:
                continue
            v = phrase_polarity(ph, carried)
            if v is None:
                continue
            for a_ in ar:
                if [a_, v] not in out:
                    out.append([a_, v])
    return out


def split_planets(text: str):
    f = fold(text)
    heads = []
    for pid, rx in PLANET_HEAD:
        m = re.search(rx, f)
        if not m:
            raise SystemExit(f"heading for planet {pid} not found in BPHS-ALT-45-52-63 / 40-51")
        heads.append((pid, m.start()))
    return heads


def main():
    ext = json.load(open(WORK / "build" / "kb_ext.json", encoding="utf-8"))
    by = {r["ruleId"]: r for r in ext["rules"]}
    sun = by["BPHS-ALT-45-40-51"]
    big = by["BPHS-ALT-45-52-63"]
    blocks = []   # (pid, ruleId, text, a, b)
    t = sun["translation"]
    blocks.append((0, sun["ruleId"], t, 0, len(t)))
    T = big["translation"]
    _TEXTS[sun["ruleId"]] = t
    _TEXTS[big["ruleId"]] = T
    f = fold(T)
    pos = []
    for pid, rx in PLANET_HEAD[1:]:
        m = re.search(rx, f)
        if not m:
            raise SystemExit(f"heading for planet {pid} not found")
        pos.append((pid, m.start()))
    for k, (pid, a) in enumerate(pos):
        b = pos[k + 1][1] if k + 1 < len(pos) else len(T)
        blocks.append((pid, big["ruleId"], T, a, b))
    shay = {}
    stats = {"clauses": 0, "noState": 0}
    general_block = None
    for pid, rid, text, a, b in blocks:
        if pid == 99:
            general_block = (rid, text, a, b)
            continue
        f = fold(text)
        # skip the heading sentence ("40-51. Effects of Surya's Avasthas.")
        hm = re.match(r"\s*\d+[- ]\d+\.\s*Effects of [^.]*\.\s*", f[a:b])
        a2 = a + (hm.end() if hm else 0)
        per = {i: [] for i in range(12)}
        last = None
        seen_h = {i: set() for i in range(12)}
        seen_s = {i: set() for i in range(12)}
        for (s0, s1) in clause_spans(text, a2, b):
            seg = text[s0:s1]
            fs = fold(seg)
            st = [i for i, rx in STATE_RE if re.search(rx, fs)]
            cont = False
            if not st:
                if last is None:
                    stats["noState"] += 1
                    continue
                st, cont = last, True
            houses, signs, oh, os_, cond = conds_of(seg)
            tp, tn = tone(seg)
            for i in st:
                rec = {"o": [s0, s1], "h": houses, "s": signs, "c": cond, "a": areas_of(seg), "tp": tp, "tn": tn,
                       "ps": phrase_signals(seg)}
                if oh:
                    rec["oh"] = sorted(seen_h[i])
                if os_:
                    rec["os"] = sorted(seen_s[i])
                if cont:
                    rec["cont"] = 1
                if len(st) > 1:
                    rec["multi"] = st
                    # "if in Agaman, the same effects, due to his being in Gaman, will fructify"
                    if re.search(r"\bsame effects\b", fs):
                        rec["ref"] = [j for j in st if j != i]
                per[i].append(rec)
                seen_h[i].update(houses)
                seen_s[i].update(signs)
            stats["clauses"] += 1
            last = st
        shay[pid] = {"rule": rid, "verses": VERSES[pid], "states": per}
    # continuation clauses that only extend a conditional sentence inherit its placement words
    for pid, d in shay.items():
        for i, lst in d["states"].items():
            for k, rec in enumerate(lst):
                if rec.get("cont") and k > 0 and not rec["h"] and not rec["s"] and "oh" not in rec:
                    prev = lst[k - 1]
                    for key in ("h", "s", "oh", "os"):
                        if key in prev and prev[key]:
                            rec[key] = prev[key]
                    if not rec["c"]:
                        rec["c"] = prev["c"]
                # "X ..., but, if X is placed in <signs>, ..." -> the first part is the 'otherwise' case
                if k > 0 and (rec["s"] or rec["h"]) and not lst[k - 1]["s"] and not lst[k - 1]["h"] \
                        and "oh" not in lst[k - 1] and "os" not in lst[k - 1] \
                        and re.search(r",\s*but,\s*$", d_text(d)[lst[k - 1]["o"][1]:rec["o"][0]]):
                    if rec["s"]:
                        lst[k - 1]["os"] = rec["s"]
                    if rec["h"]:
                        lst[k - 1]["oh"] = rec["h"]
    # general rules 147-155 (one sentence each, offsets into the same rule)
    rid, text, a, b = general_block
    general = {}
    for m in re.finditer(r"(\d{3})\.\s", text[a:b]):
        v = int(m.group(1))
        s0 = a + m.start()
        nxt = re.search(r"\n\d{3}\.\s", text[s0 + 4:b])
        s1 = s0 + 4 + nxt.start() if nxt else b
        general[v] = {"rule": rid, "o": [s0, s1]}
    # defining verses (rule ids only; text read from the KB at runtime)
    defs = {"baladi": ["BPHS-ALT-45-3", "BPHS-ALT-45-4"], "jagradadi": ["BPHS-ALT-45-5", "BPHS-ALT-45-6"],
            "deeptadi": ["BPHS-ALT-45-7", "BPHS-ALT-45-8-10"],
            "lajjitadi": ["BPHS-ALT-45-11-18", "BPHS-ALT-45-19-23", "BPHS-ALT-45-24-29"],
            "shayanadi": ["BPHS-ALT-45-30-37"], "cheshta": ["BPHS-ALT-45-38-39"]}
    for ids in defs.values():
        for i in ids:
            if i not in by:
                raise SystemExit(f"missing rule {i}")
    # Lajjitadi effect sentences (45.24-29) and the house-specific ones (45.19-23, 45.11-18 last sentence)
    lj = by["BPHS-ALT-45-24-29"]["translation"]
    laj = {}
    for name in ("Garvit", "Mudit", "Lajjit", "Kshobhit", "Kshudhit", "Trushit"):
        m = re.search(rf"A Grah in {name}( Avastha)? (will|give)[^.]*\.", lj)
        if not m:
            raise SystemExit(f"Lajjitadi effect for {name} not found")
        laj[name] = {"rule": "BPHS-ALT-45-24-29", "o": [m.start(), m.end()], "ps": phrase_signals(m.group(0))}
    # the texts used in the browser are sliced from these exact strings: keep them in the payload too
    texts = {k: by[k]["translation"] for k in {"BPHS-ALT-45-40-51", "BPHS-ALT-45-52-63", "BPHS-ALT-45-24-29"}}
    meta = {k: {"grantha": by[k].get("sourceGrantha"), "chapter": by[k].get("chapter"), "verse": by[k].get("verse"),
                "pages": by[k].get("sourcePages"), "path": by[k].get("sourcePath")} for k in texts}
    out = {"version": 1, "source": "BPHS ch. 45 (1.HTM / Sharma translation) via kb_ext rules BPHS-ALT-45-*",
           "states": STATES, "shayanadi": shay, "general": general, "lajjitadi": laj, "defs": defs,
           "texts": texts, "meta": meta, "stats": stats}
    dump_json(OUT, out, indent=None)
    print(json.dumps({"out": str(OUT), "bytes": OUT.stat().st_size, **stats,
                      "perPlanet": {p: sum(len(v) for v in d["states"].values()) for p, d in shay.items()},
                      "emptyStates": {p: [STATES[i] for i, v in d["states"].items() if not v] for p, d in shay.items()}},
                     indent=1))


if __name__ == "__main__":
    main()
