"""Parse "The Complete Encyclopedia of Astrological Yogas" (user PDF) into entries.

    python yoga_encyclopedia.py <pdf>     -> kb_work/yogas/entries.json  (has book text; git-ignored)
                                           knowledge-base/data/reports/yoga_encyclopedia_parse.json (counts only)

Every printed heading becomes an entry with: number, name, part, page, and the
bullets of each labelled section (Formation, Strength Levels, Results, Timing,
Cancellation, ...). Inline one-line entries ("1381. Netra-Sundari - Beautiful
eyes") are kept with their one-line text and flagged as having no formation.
Range headings ("804-850. Forty-Seven ...") are kept as group headings; they
are NOT expanded into invented entries.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, WORK, dump_json  # noqa: E402

OUT = WORK / "yogas"
REPORTS = DATA / "reports"

PART = re.compile(r"^\s*(?:Ready to continue with\s+)?Part\s+(\d+):\s*(.+?)\s*\((\d+)-(\d+)\)")
HEAD = re.compile(r"^\s*(\d{1,4})\.\s+(\S.*?)\s*$")
RANGE = re.compile(r"^\s*(\d{1,4})\s*-\s*(\d{1,4})\.\s+(\S.*?)\s*$")
LABEL = re.compile(r"^\s*([A-Z][A-Za-z0-9 ()/&'\-]{1,48}?):\s*(.*)$")
INLINE_SPLIT = re.compile(r"(?<=\S)\s+(?=\d{3,4}\.\s+[A-Z])")


def load_pages(pdf: str) -> list[str]:
    import pymupdf
    d = pymupdf.open(pdf)
    return [d[i].get_text() for i in range(d.page_count)]


def logical_lines(pages):
    """(page, line) with bullets joined to their text and wrapped lines joined."""
    out = []
    for pno, t in enumerate(pages, 1):
        t = re.sub(r"•\s*\n\s*", "• ", t)
        for raw in t.split("\n"):
            l = raw.strip()
            if not l:
                out.append((pno, ""))
                continue
            out.append((pno, l))
    # join continuation lines: a line that is not a bullet/heading/label continues the previous text line
    joined = []
    for pno, l in out:
        if (joined and l and joined[-1][1] and not l.startswith("•") and not HEAD.match(l) and not RANGE.match(l)
                and not LABEL.match(l) and not PART.match(l)
                and (joined[-1][1].startswith("•") and not joined[-1][1].rstrip().endswith(":"))
                and l[:1].islower() | l[:1].isdigit() | (l[:1] in "(+&-")):
            joined[-1] = (joined[-1][0], joined[-1][1] + " " + l)
        else:
            joined.append((pno, l))
    return joined


def parse(pages):
    lines = logical_lines(pages)
    part = None
    entries, groups = [], []
    cur, sec = None, None
    last_n = 0

    def close():
        nonlocal cur
        if cur:
            entries.append(cur)
        cur = None

    for pno, l in lines:
        if pno < 4 or pno >= 243 or not l:        # TOC / introduction / appendices
            continue
        m = PART.match(l)
        if m:
            close()
            part = {"no": int(m.group(1)), "title": m.group(2).strip(), "lo": int(m.group(3)), "hi": int(m.group(4))}
            last_n = int(m.group(3)) - 1
            continue
        if part is None:
            continue
        m = RANGE.match(l)
        if m and part["lo"] - 5 <= int(m.group(1)) <= part["hi"]:
            close()
            groups.append({"from": int(m.group(1)), "to": int(m.group(2)), "title": m.group(3), "page": pno, "part": part["no"]})
            # a range heading is itself an entry: its text (if any) describes the whole group
            cur = {"n": int(m.group(1)), "nTo": int(m.group(2)), "name": m.group(3).strip(), "title": m.group(3).strip(),
                   "inline": "", "part": part["no"], "partTitle": part["title"], "page": pno, "sections": {},
                   "order": [], "kind": "range"}
            sec = None
            last_n = max(last_n, int(m.group(2)))
            continue
        m = HEAD.match(l)
        if m and int(m.group(1)) < last_n - 3 and int(m.group(1)) <= 30 and cur is not None and not l.startswith("•"):
            # numbered sub-list inside an entry ("1. Full Adhi Yoga: ...", "1. Jupiter-Moon Conjunction (37)")
            own = re.search(r"\((\d{2,4})\)\s*$", m.group(2))
            if own and part["lo"] <= int(own.group(1)) <= part["hi"]:
                parent = cur.get("parentN") or cur["n"]
                close()
                cur = {"n": int(own.group(1)), "name": m.group(2)[:own.start()].strip(), "title": m.group(2).strip(), "inline": "",
                       "part": part["no"], "partTitle": part["title"], "page": pno, "sections": {}, "order": [],
                       "parentN": parent}
                sec = None
            elif sec and sec in cur["sections"] and re.search(r"formation|condition|cancel", sec, re.I):
                # numbered list directly under a label ("Formation (All conditions must be met):" 1. 2. 3.)
                cur["sections"][sec].append(m.group(2).strip())
            else:
                cur["sections"].setdefault("Variants", []).append(m.group(2).strip())
                if "Variants" not in cur["order"]:
                    cur["order"].append("Variants")
            continue
        if m and part["lo"] - 5 <= int(m.group(1)) <= part["hi"] + 5 and not l.startswith("•"):
            last_n = max(last_n, int(m.group(1)))
            close()
            # one line can hold several inline entries
            for chunk in INLINE_SPLIT.split(l):
                mm = HEAD.match(chunk)
                if not mm:
                    continue
                title = mm.group(2)
                name, inline = title, ""
                sp = re.match(r"^(.+?(?:Yoga|Dosha|Sundari|Yog)\b(?:\s*\([^)]*\))?)\s*(?:-|–|—|:)\s*(.+)$", title) or \
                    re.match(r"^(.+?)\s+(?:-|–|—)\s+(.+)$", title)
                if sp:
                    name, inline = sp.group(1).strip(), sp.group(2).strip()
                cur = {"n": int(mm.group(1)), "name": name, "title": title, "inline": inline, "part": part["no"],
                       "partTitle": part["title"], "page": pno, "sections": {}, "order": []}
                if chunk is not INLINE_SPLIT.split(l)[-1]:
                    entries.append(cur)
                    cur = None
            sec = None
            continue
        if cur is None:
            continue
        m = LABEL.match(l)
        if m and not l.startswith("•"):
            sec = m.group(1).strip()
            cur["sections"].setdefault(sec, [])
            cur["order"].append(sec)
            if m.group(2).strip():
                cur["sections"][sec].append(m.group(2).strip())
            continue
        text = l[1:].strip() if l.startswith("•") else l
        if not text:
            continue
        cur["sections"].setdefault(sec or "_body", []).append(text)
    close()
    return entries, groups


FORM_KEY = re.compile(r"^(?:classic\s+|basic\s+)?(?:formation|conditions?)\b", re.I)


def classify(e):
    s = e["sections"]
    f = [x for k, v in s.items() if FORM_KEY.search(k) for x in v]
    if f:
        return "formation-stated"
    if e["inline"]:
        return "name-and-one-line-only"
    if s.get("_body"):
        return "description-without-formation"
    return "heading-only"


def main():
    pdf = sys.argv[1] if len(sys.argv) > 1 else "/tmp/arena-coding-uploads/The Complete Encyclopedia of Astrological Yogas.pdf"
    pages = load_pages(pdf)
    entries, groups = parse(pages)
    for e in entries:
        e["status"] = classify(e)
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump({"source": Path(pdf).name, "pages": len(pages), "entries": entries, "groups": groups},
              open(OUT / "entries.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    nums = [e["n"] for e in entries]
    claimed = 3412
    rep = {"source": Path(pdf).name, "pages": len(pages), "claimed_on_title_page": claimed,
           "entries_parsed": len(entries), "distinct_entry_numbers": len(set(nums)),
           "duplicate_numbers": sorted(n for n, c in Counter(nums).items() if c > 1),
           "range_headings": len(groups),
           "numbers_covered_by_range_headings_without_entries": sum(
               len(set(range(g["from"], g["to"] + 1)) - set(nums)) for g in groups),
           "by_status": Counter(e["status"] for e in entries),
           "by_part": {p: Counter(e["status"] for e in entries if e["part"] == p) for p in sorted({e["part"] for e in entries})},
           "section_labels": Counter(k for e in entries for k in e["sections"]).most_common(40),
           "note": "Only entries whose text states formation conditions can be evaluated. Name-only lines and range "
                   "headings are kept as listed but are not turned into rules."}
    dump_json(REPORTS / "yoga_encyclopedia_parse.json", rep)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("by_part", "section_labels", "duplicate_numbers")}, default=str, indent=1))


if __name__ == "__main__":
    main()
