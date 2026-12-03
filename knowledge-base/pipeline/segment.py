"""Phase 4a: split every extracted / OCR'd document into citable passages.

A passage is the smallest unit that can be cited: a verse/stanza/sloka (or a
numbered rule, or a yoga entry) when the book has that structure, otherwise a
paragraph block of ~1200 characters. Every passage keeps:
  doc_id, chapter, chapter_title, verse label, page_start/page_end (physical
  PDF page or block number), text (verbatim), original Devanagari lines kept
  separately, text source (text-layer / ocr), OCR confidence, a garble score,
  language, lexicon entity tags, planets, houses, subject.

Output: kb_work/passages/<doc_id>.jsonl  (full text - git-ignored)
        knowledge-base/data/passages_stats.json (counts only - committed)
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, TEXT_DIR, OCR_DIR, WORK, detect_language, script_counts, dump_json  # noqa: E402
from tagger import tag, planet_ids  # noqa: E402
from sources import meta_for  # noqa: E402

PASS_DIR = WORK / "passages"
PASS_DIR.mkdir(parents=True, exist_ok=True)

ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
WORDNUM = {w: i + 1 for i, w in enumerate("ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE".split())}


def roman(s):
    s = s.upper()
    if not s or any(c not in ROMAN for c in s):
        return None
    tot = 0
    for i, c in enumerate(s):
        v = ROMAN[c]
        tot += -v if i + 1 < len(s) and ROMAN[s[i + 1]] > v else v
    return tot


RX_CHAPTER = re.compile(
    r"^\s*(?:CHAPTER|Chapter|CHAP\.|Chap\.|Ch\.|ADHYAYA|Adhyaya|SANKETA|Sanketa|KANDA|Kanda|अध्याय)\s*[-:.]?\s*"
    r"([IVXLC]+|\d{1,3}|ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|TEN|ELEVEN|TWELVE)\b\.?\s*[-:.–]?\s*(.{0,80})$")
RX_VERSE_WORD = re.compile(
    r"^\s*,?\s*(?:Stanzas?|S[lIi1][o0][kl][a-z]{0,2}s?|Shlokas?|Verses?|St\.)\s*[-·.~:]*\s*(?:[IVX]+\s*-\s*)?"
    r"([0-9lItSsOoZ?]{1,3}(?:\s*(?:-|–|to|&|and|,)\s*[0-9lItSsOoZ?]{1,3})?)(?![A-Za-z])\s*(?:½|1/2|Y\.a)?\s*[:.\-–)·]?\s*")
OCR_DIGIT = str.maketrans({"l": "1", "I": "1", "i": "1", "t": "1", "S": "5", "s": "5", "O": "0", "o": "0", "Z": "2", "?": "7"})


def norm_label(lbl):
    lbl = re.sub(r"\s+", "", lbl).replace("to", "-").replace("–", "-").replace("&", "-").replace("and", "-").replace(",", "-")
    return lbl.translate(OCR_DIGIT)
RX_VERSE_NUM = re.compile(r"^\s*(\d{1,3}(?:\s*[-–]\s*\d{1,3})?)\s*[.)]\s+(?=[A-Z\"'‘“(\[])")
RX_TRAIL = re.compile(r"\((\d{1,3}(?:\s*[-–]\s*\d{1,3})?)\)\s*$")
RX_YOGA_HEAD = re.compile(r"^\s*([0-9lt]{1,3}(?:\s*(?:&|to)\s*[0-9lt]{1,3})?)\s*[.,]\s+([A-Z][A-Za-z.\-' ]{1,45}?Yogas?)\b[^A-Za-z]{0,20}$")
RX_DEVA = re.compile(r"[\u0900-\u097F]")
DOT_LEADER = re.compile(r"\.{4,}|…{2,}|\.{3}\s*\d{1,4}\s*$")


def first_num(label):
    m = re.match(r"\d+", label or "")
    return int(m.group()) if m else None


def last_num(label):
    nums = re.findall(r"\d+", label or "")
    return int(nums[-1]) if nums else None


def garble_score(text, min_tokens=8):
    """Share of Latin tokens that look like OCR garbage (0 good .. 1 bad)."""
    toks = re.findall(r"\S+", text)
    lat = [t for t in toks if re.search(r"[A-Za-z]", t)]
    if len(lat) < min_tokens:
        return 0.0
    bad = 0
    for t in lat:
        core = t.strip(".,;:!?\"'()[]-–—“”‘’")
        if not core:
            continue
        if re.search(r"[~\\{}<>|^¥§@#*=_]", core) or re.search(r"[a-z][A-Z]{2,}|[0-9][a-z]{1,2}[0-9]", core):
            bad += 1
        elif len(core) > 3 and core.isalpha() and not re.search(r"[aeiouyAEIOUY]", core):
            bad += 1
        elif re.search(r"[A-Za-z][0-9]|[0-9][A-Za-z]", core) and not re.fullmatch(r"\d+(st|nd|rd|th|s)", core, re.I):
            bad += 1
    return round(bad / len(lat), 3)


def load_pages(row):
    pages = [json.loads(l) for l in open(TEXT_DIR / f"{row['doc_id']}.jsonl", encoding="utf-8")]
    ocr = {}
    p = OCR_DIR / f"{row['doc_id']}.jsonl"
    if p.exists():
        for l in open(p, encoding="utf-8"):
            r = json.loads(l)
            if r.get("text"):
                ocr[r["page"]] = r
    out = []
    for pg in pages:
        flagged = pg["scanned"] or "text-layer-unreliable" in pg["flags"]
        if flagged and pg["page"] in ocr:
            o = ocr[pg["page"]]
            out.append({"page": pg["page"], "text": o["text"], "src": "ocr", "conf": o.get("mean_conf")})
        elif flagged:
            out.append({"page": pg["page"], "text": "", "src": "pending-ocr", "conf": None})
        else:
            out.append({"page": pg["page"], "text": pg["text"], "src": "text-layer", "conf": None})
    return out


def clean_lines(text):
    lines = []
    text = re.sub(r"[ \t]+(?=(?:Stanza|Sloka|Shloka)\s*\d{1,3}\s*:)", "\n", text)
    for ln in text.replace("\t", " ").split("\n"):
        s = re.sub(r"[ \u00a0]+", " ", ln).strip()
        if not s:
            lines.append("")
            continue
        if re.fullmatch(r"[\d\s\-–—|•·]{1,8}", s):  # bare page numbers / rules
            continue
        lines.append(s)
    return lines


def segment_doc(row, meta):
    pages = load_pages(row)
    unit = row.get("unit", "page")
    is_raman300 = meta.get("key") == "RAMAN-300"
    trailing_mode = False
    sample = "\n".join(p["text"] for p in pages[: min(60, len(pages))])
    lead = len(re.findall(r"(?m)^\s*\d{1,3}\s*[.)]\s+[A-Z]", sample)) + len(re.findall(r"(?m)^\s*(?:Stanza|S[lt]oka)", sample))
    trail = len(re.findall(r"(?m)\(\d{1,3}\)\s*$", sample))
    if trail > max(15, lead * 1.5):
        trailing_mode = True

    passages = []
    cur = None
    chapter, chapter_title, last_verse, chap_auto = None, None, 0, 0

    def flush():
        nonlocal cur
        if cur and cur["lines"]:
            txt = "\n".join(cur["lines"]).strip()
            if len(re.sub(r"\s", "", txt)) >= 25:
                cur["text"] = txt
                passages.append(cur)
        cur = None

    def start(verse, page, src, conf, kind):
        nonlocal cur
        flush()
        cur = {"chapter": chapter, "chapter_title": chapter_title, "section": chap_auto, "verse": verse, "kind": kind,
               "page_start": page, "page_end": page, "src": {src}, "conf": [conf] if conf else [], "lines": []}

    for pg in pages:
        lines = clean_lines(pg["text"])
        for i, ln in enumerate(lines):
            if cur:
                cur["page_end"] = pg["page"]
                cur["src"].add(pg["src"])
                if pg["conf"] and (not cur["conf"] or cur["conf"][-1] != pg["conf"]):
                    cur["conf"].append(pg["conf"])
            if not ln:
                if cur and cur["kind"] == "block" and sum(len(x) for x in cur["lines"]) > 1200:
                    flush()
                continue
            if DOT_LEADER.search(ln):  # table-of-contents line
                continue
            m = RX_CHAPTER.match(ln)
            if m and len(ln) < 100:
                tok = m.group(1)
                n = int(tok) if tok.isdigit() else WORDNUM.get(tok.upper()) or roman(tok)
                if n:
                    flush()
                    chapter = n
                    t = m.group(2).strip(" .:-–")
                    if not t:
                        nxt = next((x for x in lines[i + 1:i + 3] if x), "")
                        t = nxt if 2 < len(nxt) < 70 and not RX_VERSE_NUM.match(nxt) else ""
                    chapter_title = t or None
                    last_verse = 0
                    chap_auto += 1
                    continue
            if is_raman300:
                cand = ln
                if re.fullmatch(r"[0-9lt]{1,3}\s*[.,]", ln) and i + 1 < len(lines):
                    cand = ln + " " + lines[i + 1]
                mh = RX_YOGA_HEAD.match(cand)
                if mh:
                    lbl = norm_label(mh.group(1))
                    fn = first_num(lbl)
                    if fn and last_verse < fn <= last_verse + 40:
                        last_verse = last_num(lbl) or fn
                        start(lbl, pg["page"], pg["src"], pg["conf"], "yoga-entry")
                        cur["yoga_name"] = re.sub(r"\s+", " ", mh.group(2)).strip()
                        cur["lines"].append(ln)
                        if cand != ln:
                            lines[i + 1] = ""
                        continue
            elif not trailing_mode:
                mv = RX_VERSE_WORD.match(ln) or RX_VERSE_NUM.match(ln)
                if mv:
                    label = norm_label(mv.group(1))
                    fn = first_num(label)
                    ok = fn is not None and (last_verse < fn <= last_verse + 12)
                    if not ok and fn == 1 and last_verse >= 3:
                        # numbering restarted without a readable chapter heading:
                        # open a new *section*; do not invent a chapter number
                        chap_auto += 1
                        chapter, chapter_title = None, None
                        ok = True
                    if ok:
                        last_verse = last_num(label) or fn
                        start(label, pg["page"], pg["src"], pg["conf"], "verse")
                        cur["lines"].append(ln)
                        continue
            if cur is None:
                start(None, pg["page"], pg["src"], pg["conf"], "block")
            cur["lines"].append(ln)
            if trailing_mode:
                mt = RX_TRAIL.search(ln)
                if mt:
                    label = re.sub(r"\s+", "", mt.group(1)).replace("–", "-")
                    fn = first_num(label)
                    if fn and last_verse < fn <= last_verse + 12 or fn == 1:
                        last_verse = last_num(label) or fn
                        cur["verse"], cur["kind"] = label, "verse"
                        flush()
            elif cur["kind"] == "block" and sum(len(x) for x in cur["lines"]) > 1800 and ln.endswith((".", "।", "॥")):
                flush()
    flush()

    out = []
    for k, p in enumerate(passages):
        text = p["text"]
        deva_lines = [l for l in text.split("\n") if RX_DEVA.search(l) and script_counts(l)["devanagari"] > script_counts(l)["latin"]]
        lat_lines = [l for l in text.split("\n") if l not in deva_lines]
        t = tag(text)
        sc = script_counts(text)
        rec = {
            "pid": f"{row['doc_id']}#{k + 1:05d}", "doc_id": row["doc_id"], "seq": k + 1,
            "source_key": meta.get("key"), "path": row["path"],
            "chapter": p["chapter"], "chapter_title": p["chapter_title"], "section": p["section"],
            "verse": p["verse"], "kind": p["kind"],
            "yoga_name": p.get("yoga_name"),
            "page_start": p["page_start"], "page_end": p["page_end"], "unit": unit,
            "text_source": "+".join(sorted(p["src"])), "ocr_conf": round(sum(p["conf"]) / len(p["conf"]), 1) if p["conf"] else None,
            "garble": garble_score("\n".join(lat_lines)),
            "lang": detect_language(text)["lang"], "script": "devanagari" if sc["devanagari"] > sc["latin"] else "latin",
            "original_deva": "\n".join(deva_lines) or None,
            "text": text,
            "entities": t["entities"], "planets": planet_ids(t), "houses": t["houses"], "house_lords": t["house_lords"],
        }
        rec["subject"] = classify(rec)
        out.append(rec)
    return out


SUBJECT_RULES = [
    ("ashtakavarga", r"ashtaka ?varga|ashtakvarg|bindu|bhinnashtak|sarvashtak|prastar"),
    ("dasha", r"\bdasa|\bdasha|antardasa|bhukti|mahadasa|vimsottari|vimshottari"),
    ("varga", r"navamsa|navamsha|drekkana|dreshkana|hora\b|trimsamsa|dwadasamsa|saptamsa|dasamsa|shashtiamsa|varga"),
    ("longevity", r"longevity|ayurdaya|span of life|balarishta|arishta|death"),
    ("female", r"female|woman|women|stri |widow|husband"),
    ("remedy", r"remed|propitiat|gem|mantra|japa|charity|worship"),
    ("upagraha", r"gulika|mandi|dhuma|vyatipata|parivesha|indrachapa|upaketu|upagraha"),
    ("arudha", r"arudha|upapada|pada lagna"),
    ("strength", r"shadbala|strength|sthana bala|dig bala|kala bala|cheshta"),
    ("avastha", r"avastha|baladi|jagrat|deepta|lajjita|garvita"),
    ("aspect", r"\baspect|drishti"),
    ("nakshatra", r"nakshatra|asterism|constellation"),
    ("wealth", r"wealth|riches|poverty|dhana yoga"),
    ("spirituality", r"ascetic|sanyas|renunciat|pravrajya|moksha"),
    ("karakatva", r"karaka|signif"),
    ("sign-nature", r"rasi description|signs? (?:are|is) (?:movable|fixed|dual)|nature of signs"),
    ("planet-nature", r"nature of planets|planetary characters|graha characters"),
    ("prashna", r"prasna|prashna|query|querist|horary"),
    ("muhurta", r"muhurt|auspicious time|election"),
    ("transit", r"transit|gochar"),
]


def classify(rec):
    if rec.get("kind") == "yoga-entry" or "yoga" in rec["entities"] or re.search(r"\byoga\b", rec["text"][:400], re.I):
        if re.search(r"\byoga\b", rec["text"], re.I) or "yoga" in rec["entities"]:
            return "yoga"
    title = (rec.get("chapter_title") or "").lower()
    body = rec["text"].lower()
    for subj, rx in SUBJECT_RULES:
        if re.search(rx, title):
            return subj
    for subj, rx in SUBJECT_RULES:
        if len(re.findall(rx, body)) >= 2:
            return subj
    if rec["house_lords"]:
        return "house-lord"
    if rec["houses"]:
        return "house"
    if rec["planets"]:
        return "planet-nature"
    return "general"


def main(only=None):
    inv = json.load(open(DATA / "inventory" / "source_inventory.json"))["files"]
    stats = {}
    t0 = time.time()
    for row in inv:
        if row.get("processing_status") != "text-extracted" or row["category"] == "birth-chart-data":
            continue
        if row["file_type"] in ("jpg", "jpeg", "png", "bmp", "gif", "txt"):
            continue
        if only and only not in row["path"]:
            continue
        meta = meta_for(row["path"], row)
        try:
            ps = segment_doc(row, meta)
        except Exception as e:
            stats[row["doc_id"]] = {"path": row["path"], "error": f"{type(e).__name__}: {e}"}
            print("ERR", row["path"], e)
            continue
        with open(PASS_DIR / f"{row['doc_id']}.jsonl", "w", encoding="utf-8") as f:
            for r in ps:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        verses = sum(1 for p in ps if p["kind"] in ("verse", "yoga-entry"))
        pend = sum(1 for p in ps if "pending-ocr" in p["text_source"])
        stats[row["doc_id"]] = {"path": row["path"], "source_key": meta.get("key"), "passages": len(ps),
                                "verse_passages": verses, "chapters": len({p["chapter"] for p in ps if p["chapter"] is not None}),
                                "low_quality": sum(1 for p in ps if p["garble"] > 0.25),
                                "ocr_passages": sum(1 for p in ps if "ocr" in p["text_source"]),
                                "subjects": dict(sorted({s: sum(1 for p in ps if p["subject"] == s) for s in {p["subject"] for p in ps}}.items()))}
        print(f"{row['path'][:70]:70s} passages={len(ps):5d} verses={verses:5d}", flush=True)
    old = {}
    sp = DATA / "passages_stats.json"
    if only and sp.exists():
        old = json.load(open(sp)).get("docs", {})
    old.update(stats)
    dump_json(sp, {"generated_by": "knowledge-base/pipeline/segment.py", "docs": old,
                   "total_passages": sum(v.get("passages", 0) for v in old.values())})
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
