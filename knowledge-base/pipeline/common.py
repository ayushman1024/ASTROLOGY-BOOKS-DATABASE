"""Shared helpers for the MyFuture knowledge-base pipeline.

Everything here is deterministic: the same input file always yields the same
ids, so every stage can be re-run without creating duplicate records
(idempotent import).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
KB = REPO / "knowledge-base"
DATA = KB / "data"
# Full extracted text and OCR output of the books. Git-ignored on purpose:
# the GitHub repository is public and most of the books are copyrighted.
WORK = REPO / "kb_work"
TEXT_DIR = WORK / "text"          # <doc_id>.jsonl, one line per page (text layer)
OCR_DIR = WORK / "ocr"            # <doc_id>.jsonl, one line per OCR'd page
SQLITE = WORK / "kb.sqlite"

SOURCE_ROOTS = ["#Articles", "Books by Authors", "Classics books", "Good books",
                "Nadi jyotish", "Birth-detail-collections", "kb_sources"]

for d in (DATA, WORK, TEXT_DIR, OCR_DIR):
    d.mkdir(parents=True, exist_ok=True)


def sha1_file(p: Path, block: int = 1 << 20) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def slug(s: str, n: int = 48) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:n] or "doc"


def doc_id_for(rel_path: str) -> str:
    """Stable id derived from the repository-relative path."""
    h = hashlib.sha1(rel_path.encode("utf-8")).hexdigest()[:8]
    return f"{slug(Path(rel_path).stem, 40)}-{h}"


def stable_id(*parts) -> str:
    return hashlib.sha1("\u241f".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]


def read_jsonl(p: Path):
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(p: Path, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, p)


def dump_json(p: Path, obj, indent=1):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.write("\n")
    os.replace(tmp, p)


# --------------------------------------------------------------- scripts ---
DEVA = re.compile(r"[\u0900-\u097F]")
LATIN = re.compile(r"[A-Za-z]")
ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
TELUGU = re.compile(r"[\u0C00-\u0C7F]")
TAMIL = re.compile(r"[\u0B80-\u0BFF]")

HI_MARKERS = ["है", "हैं", " का ", " की ", " के ", " में ", " और ", " से ", " को ", "होता", "होती", "करता", "यदि", "तो "]
MR_MARKERS = ["आहे", "आहेत", "आणि", "च्या", "चा ", "ची ", "मध्ये", "नाही", "होतो", "होते", "असतो", "असेल", "करतो", "हे ", "त्या"]
SA_MARKERS = ["॥", "भवेत्", "स्यात्", "यदि", "च ", "तु ", "तथा", "सदा", "नरः", "भवति", "युक्ते", "गते", "स्थिते", "ः ", "ं "]


def script_counts(text: str) -> dict:
    return {
        "devanagari": len(DEVA.findall(text)),
        "latin": len(LATIN.findall(text)),
        "arabic": len(ARABIC.findall(text)),
        "telugu": len(TELUGU.findall(text)),
        "tamil": len(TAMIL.findall(text)),
    }


def detect_language(text: str) -> dict:
    """Heuristic script + language detection.

    Returns {"script": ..., "lang": ..., "langs": [...], "method": "heuristic"}.
    Devanagari is split into Sanskrit / Hindi / Marathi with marker words;
    the result is a best guess and is labelled as such everywhere it is shown.
    """
    c = script_counts(text)
    total = sum(c.values())
    if total < 20:
        return {"script": "none", "lang": "und", "langs": [], "method": "heuristic"}
    langs = []
    script = max(c, key=c.get)
    if c["latin"] / total > 0.15:
        langs.append("en")
    if c["devanagari"] / total > 0.10:
        t = " " + text + " "
        hi = sum(t.count(m) for m in HI_MARKERS)
        mr = sum(t.count(m) for m in MR_MARKERS)
        sa = sum(t.count(m) for m in SA_MARKERS)
        # Sanskrit verse lines carry dandas and visargas but no Hindi/Marathi copulas
        scores = {"hi": hi, "mr": mr * 1.15, "sa": sa * 0.6}
        best = max(scores, key=scores.get)
        if scores[best] == 0:
            best = "hi"
        langs.append(best)
        if best != "sa" and sa > 8 and t.count("॥") >= 2:
            langs.append("sa")
    if c["arabic"] / total > 0.10:
        langs.append("ur")
    if c["telugu"] / total > 0.10:
        langs.append("te")
    if c["tamil"] / total > 0.10:
        langs.append("ta")
    lang = langs[0] if langs else "und"
    if len(langs) > 1:
        lang = "mixed"
    return {"script": script, "lang": lang, "langs": langs, "method": "heuristic"}


# ---------------------------------------------------- transliteration -----
# Devanagari -> IAST (used for search folding and for IAST display fields).
_V = {"अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū", "ऋ": "ṛ", "ॠ": "ṝ", "ऌ": "ḷ",
      "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e"}
_M = {"ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū", "ृ": "ṛ", "ॄ": "ṝ", "ॢ": "ḷ", "े": "e",
      "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e"}
_C = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ṅ", "च": "c", "छ": "ch", "ज": "j", "झ": "jh",
      "ञ": "ñ", "ट": "ṭ", "ठ": "ṭh", "ड": "ḍ", "ढ": "ḍh", "ण": "ṇ", "त": "t", "थ": "th", "द": "d",
      "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
      "ल": "l", "ळ": "ḷ", "व": "v", "श": "ś", "ष": "ṣ", "स": "s", "ह": "h", "क़": "q", "ख़": "x",
      "ग़": "ġ", "ज़": "z", "ड़": "ṛ", "ढ़": "ṛh", "फ़": "f", "य़": "y"}
_O = {"ं": "ṃ", "ः": "ḥ", "ँ": "m̐", "ऽ": "'", "्": "", "।": ".", "॥": "..", "़": "",
      "०": "0", "१": "1", "२": "2", "३": "3", "४": "4", "५": "5", "६": "6", "७": "7", "८": "8", "९": "9"}


def deva_to_iast(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    out = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        nxt = s[i + 1] if i + 1 < n else ""
        if ch + nxt in _C:  # precomposed nukta forms
            ch, i = ch + nxt, i + 1
            nxt = s[i + 1] if i + 1 < n else ""
        if ch in _C:
            out.append(_C[ch])
            if nxt == "्":
                i += 2
                continue
            if nxt in _M:
                out.append(_M[nxt])
                i += 2
                continue
            out.append("a")
            i += 1
            continue
        if ch in _V:
            out.append(_V[ch])
        elif ch in _O:
            out.append(_O[ch])
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def fold(s: str) -> str:
    """Search folding: Devanagari -> IAST -> ASCII, lower case, collapse common
    spelling variants (aa/a, ee/i, sh/s, w/v, double letters) and drop
    hyphens/spaces inside compounds. Keeps the original untouched elsewhere."""
    if not s:
        return ""
    if DEVA.search(s):
        s = deva_to_iast(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("ṁ", "m")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = s.replace("sh", "s").replace("ch", "c").replace("w", "v").replace("ph", "f")
    s = s.replace("aa", "a").replace("ee", "i").replace("oo", "u").replace("ii", "i").replace("uu", "u")
    s = re.sub(r"(.)\1+", r"\1", s)
    # final inherent vowel: "yoga"/"yog", "rashi"/"rash" -> fold trailing 'a'
    s = " ".join(w[:-1] if len(w) > 3 and w.endswith("a") else w for w in s.split())
    return re.sub(r"\s+", " ", s).strip()


def fold_compact(s: str) -> str:
    return fold(s).replace(" ", "")


def skeleton(s: str) -> str:
    """Loosest matching key used only for synonym lookup: compact fold with
    the short vowel 'a' removed (absorbs schwa deletion and compound spacing:
    Gajakesari = Gaja-Kesari = गजकेसरी) and 'ri' -> 'r' (ṛ written as ri)."""
    k = fold_compact(s).replace("ri", "r")
    # anusvara is written m or n depending on the next consonant: unify
    k = re.sub(r"m(?=[^aeiouypbmv])", "n", k)
    return k.replace("a", "")


if __name__ == "__main__":
    for t in ["गजकेसरी योग", "Gajakesari Yoga", "Gaja-Kesari Yoga", "Gaja Kesari Yog", "बृहस्पति", "Brihaspati", "Bṛhaspati"]:
        print(t, "->", fold(t), "|", fold_compact(t))
    print(detect_language("यदि लग्ने गुरुः स्यात् ॥ १ ॥ धनवान् भवेत् ॥ २ ॥ चन्द्रात् केन्द्रगते जीवे गजकेसरी नाम योगः ॥"))
    print(detect_language("गुरु केंद्र में हो तो जातक धनवान होता है और उसको सुख मिलता है।"))
    print(detect_language("गुरु केंद्रात असेल तर जातक धनवान होतो आणि त्याला सुख मिळते. हे फळ आहे."))
