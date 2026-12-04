"""Turn parsed encyclopedia entries into auto-detectable yoga rules.

Input : kb_work/yogas/entries.json            (yoga_encyclopedia.py)
Output: kb_work/build/yoga_rules.json          (contains book text -> git-ignored, embedded only in the local app)
        knowledge-base/data/reports/yoga_rules_report.json   (counts + failure reasons, no book text)

Per entry:
  formation  - from the labelled Formation section; if none, from unlabelled lines that compile completely
               as conditions (flag basis='unlabelled-lines'); if none, from a heading that is itself a
               condition ("All malefics in 8th house", basis='heading').
  strength   - Strength / Strength Levels lines; each line that compiles becomes an upgrade test
               (Strong / Maha), the rest are shown as text.  Appendix D defaults (Ordinary = Rasi only,
               Strong = also in Navamsa, Maha = several vargas + vargottama) are applied by the engine.
  cancel     - Cancellation lines; compiled ones are evaluated, others shown as "check manually".
  timing     - Timing lines (text) + the planets named in the formation (MD/AD activation by the engine).
  results    - Results lines.
An entry is AUTO-DETECTED only if every condition line of its formation compiles.  Nothing is guessed.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, WORK, dump_json  # noqa: E402
from yoga_compiler import ASTRO, Fail, compile_formation, bullet, norm  # noqa: E402
import yoga_families  # noqa: E402

FORM_KEY = re.compile(r"^(?:classic\s+|basic\s+)?(?:formation|conditions?)\b", re.I)
RES_KEY = re.compile(r"^(?:results?|effects?|career indications|personality traits|physical characteristics)\b", re.I)
TIM_KEY = re.compile(r"timing", re.I)
CAN_KEY = re.compile(r"cancel|bhanga", re.I)
STR_KEY = re.compile(r"^strength", re.I)
RESULT_PREFIX = re.compile(r"^(?:result|results|effect)s?\s*:\s*", re.I)


SUBHEAD = re.compile(r"\(\d{1,4}(?:-\d{1,4})?\)\s*$")


def sec(e, rx):
    """lines of all sections whose label matches rx (sub-headings such as 'Adhi Yoga and Variants (13-17)'
    that the PDF layout pulled into the previous section are dropped)."""
    return [x for k, v in e["sections"].items() if rx.search(k) for x in v if not (SUBHEAD.search(x) and ":" not in x)]


def formation_of(e):
    f = sec(e, FORM_KEY)
    if f:
        return f, "formation-section", []
    body = e["sections"].get("_body", [])
    conds, results = [], []
    for b in body:
        if RESULT_PREFIX.match(b):
            results.append(RESULT_PREFIX.sub("", b))
        elif ASTRO.search(b):
            conds.append(b)
        else:
            results.append(b)
    if conds:
        return conds, "unlabelled-lines", results
    if not e["sections"] and ASTRO.search(e["title"]) and not e.get("inline"):
        return [re.sub(r"\s*\(\d+\)\s*$", "", e["title"])], "heading", []
    return [], None, results


def planets_named(rule):
    """planet ids and house-lords referenced by a compiled rule (for dasha activation)."""
    pl, lords, grp = set(), set(), set()

    def walk(n):
        if isinstance(n, dict):
            if "pl" in n and isinstance(n["pl"], list):
                pl.update(n["pl"])
            if "lord" in n and isinstance(n["lord"], int):
                lords.add(n["lord"])
            if "lords" in n:
                lords.update(n["lords"])
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(rule)
    return sorted(pl), sorted(lords)


def compile_lines(lines, kind, subject0=None):
    out = []
    for l in lines:
        t = norm(l)
        label = None
        m = re.match(r"^(ordinary|basic|strong|strongest|maha[\w -]*|supreme|full|partial|weak)\s*(?:[\w -]{0,30})?:\s*(.+)$", t, re.I)
        if m and kind == "strength":
            label, t = m.group(1), m.group(2)
        node = None
        why = None
        if ASTRO.search(t):
            r, probs, _ = compile_formation([x for x in re.split(r"\s+\+\s+", t) if x], subject0)
            node, why = (r, None) if r else (None, "; ".join(p["why"] for p in probs) or "no condition")
        out.append({"text": l, "label": label, "c": node, "why": why})
    return out


# tone from the book's own group headings (number ranges) and the entry wording
BAD_RANGES = [(36, 36), (851, 900), (1051, 1150), (1954, 2000), (2051, 2180)]
GOOD_RANGES = [(37, 52), (801, 850), (901, 975), (2001, 2050), (2181, 2200)]
GOOD_WORD = re.compile(r"bhanga|cancel|protect|nashana|mochana|release|escape|acquittal|relief|nivritti|deerghayu|long life", re.I)
BAD_WORD = re.compile(r"arishta|dosha|daridra|roga|bandhana|nashta|mrityu|maraka|balarishta|kemadruma|shatru|vilamb|"
                      r"preta|pishacha|rakshasa|unmada|kshaya|vyadhi|insan|disease|death|dies|prison|jail|poverty|loss|"
                      r"humiliat|widow|divorce|impoten|sorrow|suffer|danger|accident|leprosy|blind|deaf|murder|retard|mental|deform|"
                      r"possess|insanity|madness|crime|criminal|thief|theft|enemies|enmity|cruel|ruin|downfall|disgrace|"
                      r"vishakanya|\bsarpa yoga|\bshoola", re.I)


BAD_RESULT_START = re.compile(r"^\W*(?:very |extremely |early |sudden |untimely |violent )*(?:miserable|short life|cruel|harsh|"
                              r"(?:wife|husband|spouse|father|mother|child|children) (?:dies|die)|death|dies|poverty|imprison|jail|disease|illness|loss of|losses|"
                              r"widow|divorce|insan|madness|blind|deaf|suffer|sorrow|misery|humiliat|disgrace|ruin|downfall|danger|accident|"
                              r"no (?:children|wealth|marriage)|denial|delay|childless|separation|enmity|crime|theft|debt)", re.I)


def tone_of(e, results):
    """good/bad from the book's own structure first (group ranges, part), then the entry name,
    then only a clearly negative FIRST result (\"Victory over enemies\" must not count as bad)."""
    n = e["n"]
    if any(a <= n <= b for a, b in GOOD_RANGES) or GOOD_WORD.search(e["name"]):
        return "good"
    if any(a <= n <= b for a, b in BAD_RANGES) or BAD_WORD.search(e["name"]):
        return "bad"
    if e.get("part") in (5, 9):          # Arishta; Bandhana/Roga
        return "bad"
    if results and BAD_RESULT_START.search(results[0]):
        return "bad"
    return "good"

def level_of(label):
    if not label:
        return None
    l = label.lower()
    if l.startswith(("maha", "supreme", "strongest", "full")):
        return "maha"
    if l.startswith("strong"):
        return "strong"
    if l.startswith(("ordinary", "basic", "partial", "weak")):
        return "ordinary"
    return None


OVERRIDES = yoga_families.single_overrides()


def finish_auto(rec, e, rule, notes):
    rec["status"] = "auto-detected"
    rec["c"] = rule
    rec["tone"] = tone_of(e, rec["results"])
    rec["formationNotes"] = notes
    pl, lords = planets_named(rule)
    rec["planets"], rec["lords"] = pl, lords
    # D-chart use: does any condition name a varga other than D1?
    rec["vargas"] = sorted({int(v) for v in re.findall(r'"v": (\d+)', json.dumps(rule)) if int(v) != 1})
    from yoga_compiler import from_members
    ms = [("p", x) for x in pl] + [("l", x) for x in lords]
    subj0 = from_members(ms) if ms else None
    st = compile_lines(sec(e, STR_KEY), "strength", subj0)
    for s_ in st:
        s_["level"] = level_of(s_["label"])
    rec["strength"] = st
    rec["cancel"] = compile_lines(sec(e, CAN_KEY), "cancel", subj0)


def split_alternatives(line):
    """'Sun in 2nd in Leo, Sun in 2nd in Aries (different results)' -> two member lines, but only when every
    comma piece compiles on its own (otherwise the line is one condition)."""
    t = re.sub(r"\s*\([^)]*\)\s*$", "", line)
    parts = [x.strip() for x in t.split(",") if x.strip()]
    if len(parts) > 1 and all(compile_formation([x])[0] for x in parts):
        return parts
    return [line]


def number_index(src, rules, undetectable):
    """every number 1..3412 -> the entry that prints it and what the engine can do with it.
    rows: [from, to, name, page, part, status, ruleIds]; status: rule | none | unreadable | absent."""
    rid = {}
    for r in rules:
        rid.setdefault((r["n"], r.get("nTo")), []).append(r["id"])
    ust = {(u["n"], u.get("nTo")): u["status"] for u in undetectable}
    rows, seen = [], set()
    for e in sorted(src["entries"], key=lambda e: (e["n"], -(e.get("nTo") or e["n"]))):
        k = (e["n"], e.get("nTo"))
        st = "rule" if k in rid else {"no-formation-in-book": "none"}.get(ust.get(k), "unreadable")
        nm = clean_range_name(re.sub(r"\s+", " ", e.get("name") or e["title"]))[:90]
        rows.append([e["n"], e.get("nTo") or e["n"], nm, e["page"], e["part"], st, rid.get(k, [])])
        seen.update(range(e["n"], (e.get("nTo") or e["n"]) + 1))
    miss = sorted(set(range(1, 3413)) - seen)
    spans = []
    for x in miss:
        if spans and spans[-1][1] == x - 1:
            spans[-1][1] = x
        else:
            spans.append([x, x])
    for a, b in spans:
        rows.append([a, b, "", None, None, "absent", []])
    rows.sort(key=lambda r: (r[0], -r[1]))
    return rows


def clean_results(rs):
    """drop layout residue from a range's result list ('etc.', 'specific wealth types:')."""
    return [x for x in (rs or []) if not re.fullmatch(r"\W*etc\.?\W*", x.strip(), re.I) and not x.strip().endswith(":")]


def clean_range_name(nm):
    """range headings run on into their description in the PDF layout ('... Yogas Each planet in 2nd ...')."""
    return re.sub(r"\s+(?:Each|Based on|When|Progressive|Multiple planets|Specific named)\b.*$", "", nm).strip()


def expand_members(rules, undetectable, src):
    """range-variant rules -> one rule per printed line; families -> one rule per printed member."""
    text = (WORK / "yogas" / "encyclopedia.txt").read_text(encoding="utf-8")
    out, fam_report = [], []
    for r in rules:
        if r["basis"] != "range-variant-lines":
            out.append(r)
            continue
        k = 0
        for v in r["variants"]:
            for piece in split_alternatives(v["text"]):
                c_, _, _ = compile_formation([piece])
                if not c_:
                    continue
                k += 1
                m = dict(r, id="%s.%d" % (r["id"], k), name="%s: %s" % (clean_range_name(r["name"]), piece), basis="range-member",
                         c=c_, member=piece, familyText=r["name"], variants=None, formationText=[piece])
                m["planets"], m["lords"] = planets_named(c_)
                m["results"] = clean_results(m["results"])
                out.append(m)
        fam_report.append({"range": r["id"], "members": k, "basis": "printed lines"})
    nab = [r for r in out if r["part"] == 3 and not r.get("nTo") and 351 <= r["n"] <= 386 and r["basis"] != "range-member"]
    byrng = {(u["n"], u.get("nTo")): u for u in undetectable}
    for F in yoga_families.families(nab):
        a, b = F["rng"]
        base = byrng.get((a, b))
        if base is None:
            raise ValueError("range entry %d-%d not found among undetectable entries" % (a, b))
        line = yoga_families.check_quote(text, F["quote"])
        undetectable.remove(base)
        for k, (label, tree, note) in enumerate(F["members"], 1):
            m = {k2: base[k2] for k2 in ("n", "nTo", "part", "partTitle", "page", "group", "results", "timing", "notes")}
            m.update(id="%s.%d" % (base["id"], k), name="%s — %s" % (clean_range_name(base["name"]), label),
                     title=base["title"], basis="range-member", member=label, memberNote=note, familyText=line,
                     formationText=[label])
            if note and note.startswith("printed result: "):
                m["results"] = [note[len("printed result: "):]]
            m["results"] = clean_results(m["results"])
            e_ = {"n": a, "name": base["name"], "part": base["part"], "sections": {}}
            finish_auto(m, e_, tree, [])
            out.append(m)
        fam_report.append({"range": base["id"], "members": len(F["members"]), "basis": "range pattern"})
    return out, fam_report


def main():
    src = json.loads((WORK / "yogas" / "entries.json").read_text(encoding="utf-8"))
    rules, report_fail = [], Counter()
    status = Counter()
    by_part = {}
    undetectable = []
    for e in src["entries"]:
        lines, basis, extra_results = formation_of(e)
        if not lines and not e.get("kind") == "range":
            # the heading may carry the condition: "Surya-Ashtama Yoga - Sun in 8th", "Surya-Putra Yoga (Sun in 5th)"
            t = e["title"]
            cands = ([m.group(1)] if (m := re.search(r"\s[-\u2013\u2014]\s(.+)$", t)) else []) + re.findall(r"\(([^()]*)\)", t)
            for cnd in cands:
                if ASTRO.search(cnd) and compile_formation([cnd])[0]:
                    lines, basis = [cnd], "heading"
                    extra_results = (extra_results or []) + ([e["inline"]] if e.get("inline") and e["inline"] not in cnd else [])
                    break
        rid = "ENC-%04d" % e["n"] + (("-%04d" % e["nTo"]) if e.get("nTo") else "")
        gs = [g for g in src["groups"] if g["from"] <= e["n"] <= g["to"] and not (g["from"] == e["n"] and g["to"] == e.get("nTo"))]
        grp = min(gs, key=lambda g: g["to"] - g["from"]) if gs else None
        rec = {"id": rid, "n": e["n"], "nTo": e.get("nTo"), "name": e["name"], "title": e["title"],
               "group": ("%d–%d %s" % (grp["from"], grp["to"], grp["title"]))[:110] if grp else None,
               "part": e["part"], "partTitle": e["partTitle"], "page": e["page"], "basis": basis,
               "results": (sec(e, RES_KEY) or []) + extra_results + ([e["inline"]] if e.get("inline") else []),
               "timing": sec(e, TIM_KEY), "formationText": lines,
               "notes": [x for k, v in e["sections"].items() if re.search(r"note|principle|warning", k, re.I) for x in v][:6]}
        if not e.get("nTo") and e["n"] in OVERRIDES:
            b_, rule_ = OVERRIDES[e["n"]]
            rec["basis"] = b_
            rec["formationText"] = [rule_["all"][0].get("src", "")] if rule_.get("all") else []
            finish_auto(rec, e, rule_, [])
            status[rec["status"]] += 1
            by_part.setdefault(e["part"], Counter())[rec["status"]] += 1
            rules.append(rec)
            continue
        if not lines:
            rec["status"] = "no-formation-in-book"
            status[rec["status"]] += 1
            undetectable.append(rec)
            by_part.setdefault(e["part"], Counter())[rec["status"]] += 1
            continue
        if e.get("kind") == "range" and basis == "unlabelled-lines" and len(lines) > 1:
            # a range heading followed by one line per numbered yoga: each line is a separate variant
            variants = []
            for l in lines:
                r_, p_, _ = compile_formation([l])
                variants.append({"text": l, "c": r_, "why": "; ".join(p["why"] for p in p_) if not r_ else None})
            ok = [v for v in variants if v["c"]]
            rec["variants"] = variants
            rule = {"t": "or", "any": [v["c"] for v in ok]} if ok else None
            problems = [{"text": v["text"], "why": v["why"]} for v in variants if not v["c"]] if not ok else []
            notes = []
            rec["basis"] = basis = "range-variant-lines"
        else:
            rule, problems, notes = compile_formation(lines)
        if rule is None:
            rec["status"] = "formation-not-machine-readable"
            rec["problems"] = problems
            for p in problems:
                report_fail[re.sub(r"'[^']*'", "'…'", p["why"])] += 1
            undetectable.append(rec)
        else:
            finish_auto(rec, e, rule, notes)
        status[rec["status"]] += 1
        by_part.setdefault(e["part"], Counter())[rec["status"]] += 1
        rules.append(rec) if rec["status"] == "auto-detected" else None
    entries_auto = len(rules)
    rules, fam_report = expand_members(rules, undetectable, src)
    groups = src["groups"]
    covered = {r["n"] for r in rules}
    keep = ("id", "n", "nTo", "name", "part", "page", "basis", "c", "tone", "group", "member", "memberNote", "familyText", "results", "timing", "strength", "cancel",
            "formationNotes", "variants", "planets", "lords", "vargas")
    slim = []
    for r in rules:
        x = {k: r[k] for k in keep if r.get(k) not in (None, [], "")}
        x["strength"] = [{k: v for k, v in s_.items() if k in ("text", "level", "c") and v is not None} for s_ in r.get("strength", [])]
        x["cancel"] = [{k: v for k, v in s_.items() if k in ("text", "c") and v is not None} for s_ in r.get("cancel", [])]
        slim.append(x)
    und = [{"id": u["id"], "n": u["n"], "nTo": u.get("nTo"), "name": u["name"], "part": u["part"], "page": u["page"],
            "status": u["status"], "why": (u.get("problems") or [{}])[0].get("why")} for u in undetectable]
    index = number_index(src, rules, undetectable)
    out = {"source": src["source"], "claimed": 3412, "index": index, "entriesInBook": len(src["entries"]), "rules": slim,
           "undetectable": und, "reasons": [[re.sub(r"'[^']*'", "'…'", k), v] for k, v in report_fail.most_common(12)]}
    dump_json(WORK / "build" / "yoga_rules.json", out)
    nums_listed = {e["n"] for e in src["entries"]} | {n for g in groups for n in range(g["from"], g["to"] + 1)}
    rep = {"source": src["source"], "claimed_on_title_page": 3412,
           "entries_in_book_text": len(src["entries"]),
           "entry_numbers_with_any_text_or_range": len(nums_listed),
           "numbers_1_3412_never_mentioned": len(set(range(1, 3413)) - nums_listed),
           "by_status": dict(status),
           "headed_entries_auto_detected": sum(1 for r in rules if r["basis"] != "range-member"),
           "range_member_rules": sum(1 for r in rules if r["basis"] == "range-member"),
           "detectable_rules_total": len(rules),
           "entries_still_undetectable": len(undetectable),
           "ranges_expanded": fam_report,
           "ranges_not_expanded_reasons": yoga_families.SKIPPED, "by_part": {str(k): dict(v) for k, v in sorted(by_part.items())},
           "auto_detected_using_divisional_charts": sum(1 for r in rules if r["vargas"]),
           "auto_detected_with_compiled_cancellations": sum(1 for r in rules if any(c["c"] for c in r["cancel"])),
           "auto_detected_with_compiled_strength_upgrades": sum(1 for r in rules if any(c["c"] for c in r["strength"])),
           "formation_basis": dict(Counter(r["basis"] for r in rules)),
           "top_failure_reasons": report_fail.most_common(40)}
    dump_json(DATA / "reports" / "yoga_rules_report.json", rep)
    print(json.dumps({k: rep[k] for k in rep if k != "top_failure_reasons"}, indent=1))
    for k, v in report_fail.most_common(40):
        print(v, k)


if __name__ == "__main__":
    main()
