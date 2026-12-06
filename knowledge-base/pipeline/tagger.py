"""Entity tagging of passages with the multilingual lexicon.

Matching is done on the folded form of the text (common.fold): Devanagari is
transliterated, IAST diacritics are removed and word-final short 'a' dropped,
so 'गजकेसरी योग', 'Gajakesari Yoga' and 'Gaja-kesari yog' all hit the same
entity. Very short or ambiguous English aliases are excluded from tagging
(they remain available for explicit search) to avoid false positives.
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import fold  # noqa: E402
from lexicon import entities  # noqa: E402

# aliases that are ordinary English words or too short/ambiguous to tag on
NO_TAG = {
    "ram", "bull", "lion", "crab", "fish", "balance", "archer", "virgin", "twins", "fall", "friends",
    "enemies", "neutral", "health", "money", "travel", "abroad", "foreign", "aspect", "karma", "dharma",
    "uttara", "bhadra", "hasta", "indu", "soma", "manda", "aya", "ari", "jaya", "kona", "angle", "dasa",
    "dasha", "pada", "al", "ul", "av", "ak", "dk", "amk", "kp", "k.p.", "bindu", "bindus", "rajju", "mala",
    "gada", "hala", "yava", "vapi", "yupa", "shara", "danda", "nauka", "kuta", "chakra", "samudra",
    "pasha", "kedara", "yuga", "gola", "shakti", "nala", "musala", "kamala", "sarpa", "vajra", "chapa",
    "veena", "kusuma", "gauri", "matsya", "kurma", "khadga", "amala", "parvata", "kahala", "adhi",
    "harsha", "sarala", "vimala", "bheri", "lakshmi", "saraswati", "gemstone", "mantra", "charity",
    "ratna", "daana", "shanti", "upaya", "remedial", "disease", "roga", "career", "profession",
    "livelihood", "wealth", "riches", "finance", "education", "learning", "progeny", "children",
    "spouse", "wedding", "marriage", "putra", "suta", "sukha", "bandhu", "sahaja", "tanu", "dhana",
    "kalatra", "randhra", "labha", "vyaya", "rajya", "bhagya", "transit", "transits", "fame",
    "deva guru", "sani", "sun", "moon", "mars", "venus", "saturn", "mercury", "jupiter",
    "horary", "electional", "annual horoscope", "longevity", "ayu", "friends", "own house",
    "exalted", "exaltation", "debilitated", "fall", "combust", "retrograde", "significator",
    "significators", "karaka", "karakas", "renunciation", "moksha", "kendras", "kendra", "trine",
    "trines", "quadrant", "srik", "chatra", "vasi", "vasi yoga", "dama", "ishu", "padma yoga",
}
# Planet aliases that are ordinary words in English text but safe as planet names
PLANET_SAFE_EN = {"sun", "moon", "mars", "venus", "saturn", "mercury", "jupiter", "rahu", "ketu"}


@lru_cache(maxsize=1)
def matchers():
    by_type = {}
    for e in entities():
        names = {e["en"], e["iast"], e["sa"], e["hi"], e["mr"], *e["aliases"]}
        keys = set()
        for n in names:
            if not n:
                continue
            low = n.lower()
            if e["type"] != "graha" and low in NO_TAG:
                continue
            if e["type"] == "graha" and low in NO_TAG and low not in PLANET_SAFE_EN:
                continue
            f = fold(n)
            if len(f.replace(" ", "")) < 3:
                continue
            keys.add(f)
        if not keys:
            continue
        by_type.setdefault(e["type"], []).append((e, sorted(keys, key=len, reverse=True)))
    compiled = {}
    for t, lst in by_type.items():
        alts, owner = [], {}
        for e, keys in lst:
            for k in keys:
                owner.setdefault(k, e)
                alts.append(k)
        alts = sorted(set(alts), key=len, reverse=True)
        rx = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(a) for a in alts) + r")(?![a-z0-9])")
        compiled[t] = (rx, owner)
    return compiled


HOUSE_WORDS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
               "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
RX_HOUSE_NUM = re.compile(r"\b(1[0-2]|[1-9])\s*(?:st|nd|rd|th)?\s*(?:house|bhava|bhav)\b", re.I)
RX_HOUSE_WORD = re.compile(r"\b(" + "|".join(HOUSE_WORDS) + r")\s+(?:house|bhava)\b", re.I)
RX_LORD_OF = re.compile(r"\blords?\s+of\s+(?:the\s+)?(1[0-2]|[1-9])\s*(?:st|nd|rd|th)\b", re.I)
RX_NTH_LORD = re.compile(r"\b(1[0-2]|[1-9])\s*(?:st|nd|rd|th)\s+lord\b", re.I)


def tag(text: str) -> dict:
    f = fold(text)
    out = {}
    for t, (rx, owner) in matchers().items():
        hits = {}
        for m in rx.finditer(f):
            e = owner[m.group(1)]
            hits[e["id"]] = hits.get(e["id"], 0) + 1
        if hits:
            out[t] = hits
    houses = set()
    for m in RX_HOUSE_NUM.finditer(text):
        houses.add(int(m.group(1)))
    for m in RX_HOUSE_WORD.finditer(text):
        houses.add(HOUSE_WORDS[m.group(1).lower()])
    lords = set()
    for rx in (RX_LORD_OF, RX_NTH_LORD):
        for m in rx.finditer(text):
            lords.add(int(m.group(1)))
    for b in out.get("bhava", {}):
        houses.add(int(b.split(":")[1]))
    return {"entities": out, "houses": sorted(houses), "house_lords": sorted(lords)}


def planet_ids(tags) -> list:
    from lexicon import by_type
    idx = {e["id"]: e["index"] for e in by_type("graha")}
    return sorted(idx[k] for k in tags["entities"].get("graha", {}))


if __name__ == "__main__":
    for s in ["If Jupiter is in a kendra from the Moon, Gajakesari Yoga is formed.",
              "गुरु चंद्र से केन्द्र में हो तो गजकेसरी योग होता है।",
              "Should the lord of the 9th be in the 10th house, Dharma-Karmadhipati yoga results.",
              "Putr Bhava lord in Randhr Bhava; Shani in Mesha; Vimshottari dasa of Rahu"]:
        print(tag(s))
