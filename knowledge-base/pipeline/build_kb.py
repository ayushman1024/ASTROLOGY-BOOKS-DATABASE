"""Phase 5/6: validate passages and build the knowledge-base extension.

Input : kb_work/passages/*.jsonl, kb_work/app/kb_existing.json (decoded from
        the app's GD_KB_GZ - never modified)
Output: kb_work/build/kb_ext.json          full extension payload (has text; git-ignored)
        kb_work/build/library.json          reference-library passages (has text; git-ignored)
        knowledge-base/data/kb_ext_manifest.json   ruleId -> content hash, counts (committed)
        knowledge-base/data/reports/*.json         validation + parallel-sources reports
        knowledge-base/data/logs/import_log.jsonl  one line per build

Rules
* Existing 2,419 rules are read-only. New ruleIds are prefixed with a source
  key that cannot collide with BPHS-/YOGAS- (asserted).
* Idempotent: ruleIds are deterministic (source, chapter/section, verse);
  re-running yields the same ids; the manifest diff is logged as
  added / changed / unchanged / removed.
* Only verse-level (or numbered yoga-entry) passages with a readable English
  text layer or OCR text become rules. Garbled passages are excluded and
  counted. Nothing is paraphrased: translation = source wording verbatim.
* Yogas: only records whose text carries a formation condition become
  formation rules; parallel definitions of the same yoga from different
  sources are listed side by side (never merged) in reports/yoga_parallels.json.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, WORK, dump_json, fold, skeleton  # noqa: E402
from lexicon import entities  # noqa: E402
import conditions  # noqa: E402
from sources import REGISTRY, meta_for, NOT_STATED  # noqa: E402
import common  # noqa: E402

BUILD = WORK / "build"
BUILD.mkdir(parents=True, exist_ok=True)
REPORTS = DATA / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)
LOGS = DATA / "logs"
LOGS.mkdir(parents=True, exist_ok=True)
PASS_DIR = WORK / "passages"
EXT_VERSION = "kb-ext-1"
MAX_GARBLE = 0.20

ENTITY_TOPIC = {  # lexicon entity -> existing app topic vocabulary
    "topic:marriage": "marriage", "topic:children": "children", "topic:career": "career", "topic:wealth": "wealth",
    "topic:longevity": "longevity", "topic:remedy": "remedy", "topic:spirituality": "spirituality",
    "topic:medical": "health", "topic:female-horoscopy": "female", "topic:ashtakavarga": "ashtakavarga",
    "topic:education": "education", "topic:foreign-travel": "travel", "topic:graha-drishti": "aspect",
    "topic:shadbala": "strength", "topic:muhurta": "muhurta", "topic:prashna": "prashna", "topic:gochara": "transit",
}

NEW_SUBJECT_LABELS = {"prashna": "Prashna (horary)", "muhurta": "Muhurta", "transit": "Transits (gochara)",
                      "general": "General principles"}

VERIFICATION_LEVELS = {
    "source-text-extracted": None,  # already defined by the app
    "ocr-extracted": "Wording read by OCR (Tesseract LSTM) from a scanned page of the named edition. Raw OCR is kept; "
                     "confidence is shown. Not proof-read and not independently verified.",
}


def h(obj) -> str:
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def load_passages(doc_id):
    p = PASS_DIR / f"{doc_id}.jsonl"
    return [json.loads(l) for l in open(p, encoding="utf-8")] if p.exists() else []


RX_DEF = re.compile(r"De?\W?\s?f\w{0,2}n\w{0,6}\s*\.?\s*[-–—]+\s*", re.I)
RX_RES = re.compile(r"\n?R\w{0,2}s\w{0,2}l\w{0,2}ts?\s*\.?\s*[-–—]+\s*", re.I)
RX_REM = re.compile(r"\n?R\w{1,3}(?:ar|ur|em)\w{0,2}ks?\s*\.?\s*[-–—]+\s*", re.I)
RX_CHART = re.compile(r"\n?Ch\w{1,3}t\s+No\.?", re.I)


def split_raman(text):
    """Definition / Results / Remarks of a B.V. Raman yoga entry (verbatim)."""
    t = text
    d = RX_DEF.search(t)
    if not d or d.start() > 160:      # Definition must follow the entry heading
        return None
    rest = t[d.end():]
    nd = RX_DEF.search(rest)          # a second Definition = an unlabelled following entry
    if nd:
        rest = rest[:nd.start()]
    r = RX_RES.search(rest)
    definition = rest[:r.start()] if r else rest
    after = rest[r.end():] if r else ""
    m = RX_REM.search(after)
    results = after[:m.start()] if m else after
    remarks = after[m.end():] if m else ""
    c = RX_CHART.search(remarks)
    if c:
        remarks = remarks[:c.start()]
    j = lambda s: re.sub(r"-\n(?=[a-z])", "", re.sub(r"[ \t]+", " ", s)).replace("\n", " ").strip() or None
    return {"definition": j(definition), "results": j(results), "remarks": j(remarks)}


def drop_garbled_lines(t):
    from segment import garble_score
    keep, dropped = [], 0
    for ln in t.split("\n"):
        toks = ln.split()
        if len(toks) >= 3 and (garble_score(ln, 3) >= 0.5 or
                               sum(1 for c in ln if c in "~\\{}<>|^¥§@#*=_") >= 3):
            dropped += 1
            continue
        keep.append(ln)
    return "\n".join(keep), dropped


def join_lines(t):
    t = re.sub(r"-\n(?=[a-z])", "", t)
    t = re.sub(r"(?<![.:;!?।॥])\n(?!\n)", " ", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def topics_for(p):
    tp = set()
    for t, hits in p["entities"].items():
        for eid in hits:
            if eid in ENTITY_TOPIC:
                tp.add(ENTITY_TOPIC[eid])
            if t == "yoga":
                tp.add("yoga")
            if t == "dasha":
                tp.add("dasha")
            if t == "varga":
                tp.add("varga")
    if p["subject"] in ("yoga", "dasha", "varga", "longevity", "wealth", "female", "remedy", "ashtakavarga"):
        tp.add(p["subject"])
    return sorted(tp)


def make_rule(p, meta, used_ids):
    key = meta["key"]
    chap = p["chapter"] if p["chapter"] is not None else f"S{p['section']}"
    verse = p["verse"] or ""
    base = f"{key}-{chap}-{verse}" if verse else f"{key}-{chap}-p{p['page_start']}"
    rid, k = base, 1
    while rid in used_ids:
        k += 1
        rid = f"{base}-{k}"
    used_ids.add(rid)
    ocr = "ocr" in p["text_source"]
    english = p["text"]
    if p["original_deva"]:
        english = "\n".join(l for l in p["text"].split("\n") if l not in set(p["original_deva"].split("\n")))
    english, n_drop = drop_garbled_lines(english)
    translation = join_lines(english)
    ent_ids = sorted({e for hits in p["entities"].values() for e in hits})
    yoga_names = [e for e in ent_ids if e.startswith("yoga:")]
    rec = {
        "ruleId": rid, "recordId": p["pid"], "ext": EXT_VERSION,
        "subject": p["subject"],
        "subjectDetail": p.get("yoga_name") or p.get("chapter_title") or None,
        "sourceGrantha": meta["grantha"], "sourceGranthaDevanagari": meta.get("deva") or None,
        "sourceAuthor": meta["author"], "translator": meta["translator"], "edition": meta["edition"],
        "chapter": p["chapter"] if p["chapter"] is not None else f"§{p['section']}",
        "chapterDetected": p["chapter"] is not None,
        "chapterTitle": p.get("chapter_title") or (f"Section {p['section']} (verse numbering restarted; no chapter heading read)" if p["chapter"] is None else None),
        "chapterTitleMarathi": None,
        "verse": verse,
        "originalText": p["original_deva"],
        "translation": translation,
        "interpretation": None, "conditions": [], "exceptions": None,
        "planets": p["planets"], "houses": p["houses"], "houseLords": p["house_lords"], "topics": topics_for(p),
        "entities": ent_ids,
        "sourceUrl": "", "sourcePath": p["path"], "sourcePages": sorted({p["page_start"], p["page_end"]}),
        "pageUnit": p["unit"], "textSource": p["text_source"], "ocrConfidence": p["ocr_conf"], "garbleScore": p["garble"],
        "omittedGarbledLines": n_drop,
        "verification": "ocr-extracted" if ocr else "source-text-extracted",
        "verificationNote": ("Verse boundaries, chapter and verse number were detected automatically from the "
                             f"{'OCR text' if ocr else 'text layer'} of this edition; wording is verbatim. "
                             "Check the printed page before relying on the exact verse number."),
        "copyright": f"Translation/commentary © the publisher of this edition ({meta['translator']}). Quoted for personal "
                     "study inside the user's offline app; the source file is not redistributed.",
    }
    if p["subject"] == "yoga":
        rec["sourceText"] = translation
        rec["yogaEntities"] = yoga_names
    if meta["key"] == "RAMAN-300" and p["kind"] == "yoga-entry":
        parts = split_raman(p["text"])
        rec["subject"] = "yoga"
        rec["subjectDetail"] = p.get("yoga_name")
        rec["chapterTitle"] = p.get("yoga_name")
        rec["chapter"] = "Combination"
        rec["entryNumber"] = verse
        if parts and parts["definition"]:
            rec["interpretation"] = parts["definition"]
            rec["conditions"] = [parts["definition"]]
            rec["results"] = parts["results"]
            rec["remarks"] = parts["remarks"]
            rec["formationStatus"] = "formation-stated"
        else:
            rec["formationStatus"] = "no-definition-read"
        rec["sourceText"] = translation
    elif p["subject"] == "yoga":
        # a classical verse naming a yoga: the verse itself is the formation statement
        has_cond = bool(re.search(r"\b(if|should|when|whenever|occup|posited|placed|in the \d|lord of|conjunct|aspect)", translation, re.I))
        rec["formationStatus"] = "formation-in-verse" if (has_cond and yoga_names) else ("yoga-named-no-condition" if yoga_names else "yoga-context")
        if rec["formationStatus"] == "formation-in-verse":
            rec["interpretation"] = translation
            rec["conditions"] = [translation]
    return rec


def eligible(p):
    if p["kind"] not in ("verse", "yoga-entry"):
        return False, "not a numbered verse/entry"
    if "pending-ocr" in p["text_source"]:
        return False, "page awaiting OCR"
    if p["garble"] > MAX_GARBLE:
        return False, f"garbled text layer (score {p['garble']})"
    if p["ocr_conf"] is not None and p["ocr_conf"] < 70:
        return False, f"low OCR confidence ({p['ocr_conf']})"
    if len(re.sub(r"\s", "", p["text"])) < 40:
        return False, "too short"
    return True, ""


def main():
    t0 = time.time()
    existing = json.load(open(WORK / "app" / "kb_existing.json", encoding="utf-8"))
    ex_ids = {r["ruleId"] for r in existing["rules"]}
    ex_prefixes = {i.split("-")[0] for i in ex_ids}
    inv = {r["path"]: r for r in json.load(open(DATA / "inventory" / "source_inventory.json"))["files"]}

    rules, used, sources, skipped = [], set(), [], defaultdict(Counter)
    for path, meta in REGISTRY.items():
        if not meta.get("app"):
            continue
        assert meta["key"].split("-")[0] not in ex_prefixes or meta["key"] == "BPHS-ALT", meta["key"]
        row = inv.get(path)
        if not row:
            skipped[meta["key"]]["file missing from inventory"] += 1
            continue
        m = meta_for(path, row)
        sources.append({"key": m["key"], "grantha": m["grantha"], "granthaDevanagari": m.get("deva") or None,
                        "author": m["author"], "translator": m["translator"], "edition": m["edition"],
                        "sourcePath": path, "sourceUrl": "", "note": m.get("note"),
                        "copyright": "Translation © its publisher; used for personal study in the user's offline app."})
        for p in load_passages(row["doc_id"]):
            ok, why = eligible(p)
            if not ok:
                skipped[m["key"]][re.sub(r" \(.*\)$", "", why)] += 1
                continue
            rec = make_rule(p, m, used)
            if len(re.sub(r"\W", "", rec["translation"] or "")) < 25:
                used.discard(rec["ruleId"])
                skipped[m["key"]]["no readable English left after removing garbled lines"] += 1
                continue
            rules.append(rec)
    assert not (used & ex_ids), "ruleId collision with existing KB"

    # ---- reference library (all documents, all passages; for the sidecar) ----
    lib_docs, lib_pass = [], []
    for path, row in inv.items():
        if row.get("processing_status") != "text-extracted":
            continue
        ps = load_passages(row["doc_id"])
        if not ps:
            continue
        m = meta_for(path, row)
        if m.get("duplicate_of"):
            continue
        lib_docs.append({"doc_id": row["doc_id"], "title": m["grantha"], "author": m["author"], "translator": m["translator"],
                         "path": path, "category": row["category"], "language": row.get("language"), "pages": row.get("pages"),
                         "unit": row.get("unit"), "kind": m["kind"], "ocrPending": row.get("ocr_required", False)})
        for p in ps:
            if "pending-ocr" in p["text_source"] or len(p["text"]) < 40:
                continue
            lib_pass.append({"id": p["pid"], "d": row["doc_id"], "c": p["chapter"], "ct": p["chapter_title"], "v": p["verse"],
                             "p": [p["page_start"], p["page_end"]], "s": p["subject"], "q": p["garble"],
                             "o": p["ocr_conf"], "e": sorted({e for hh in p["entities"].values() for e in hh}),
                             "t": p["text"]})

    # ---- parallels: same yoga named by several sources (kept separate) ----
    par = defaultdict(list)
    for r in existing["rules"] + rules:
        if r.get("subject") != "yoga":
            continue
        ents = r.get("yogaEntities") or []
        if not ents:  # existing records: map by name via lexicon fold
            nm = skeleton(r.get("subjectDetail") or r.get("chapterTitle") or "")
            for e in entities():
                if e["type"] == "yoga" and nm and any(skeleton(a) == nm for a in [e["en"], e["sa"], *e["aliases"]]):
                    ents = [e["id"]]
                    break
        for e in ents:
            par[e].append({"ruleId": r["ruleId"], "source": r["sourceGrantha"], "chapter": r.get("chapter"), "verse": r.get("verse"),
                           "formationStatus": r.get("formationStatus") or ("formation-stated" if r.get("interpretation") else None)})
    parallels = {k: v for k, v in sorted(par.items()) if len({x["source"] for x in v}) > 1}
    for r in rules:
        rel = set()
        for e in r.get("yogaEntities") or []:
            rel |= {x["ruleId"] for x in par.get(e, []) if x["ruleId"] != r["ruleId"]}
        if rel:
            r["parallelRuleIds"] = sorted(rel)[:40]

    # ---- explicit placement conditions read from the verse wording (see conditions.py) ----
    for r in rules:
        cl = conditions.extract(r["translation"])
        if cl:
            r["chartClauses"] = cl
    # the app's own rules are NOT modified: their clauses travel in a separate map keyed by ruleId
    base_clauses = {}
    for r in existing["rules"]:
        cl = conditions.extract(r.get("translation"))
        if cl:
            base_clauses[r["ruleId"]] = {"c": cl, "h": hashlib.sha1((r.get("translation") or "").encode()).hexdigest()[:12]}

    # ---- lexicon + transliteration tables for the in-app multilingual search ----
    lex = [{"id": e["id"], "type": e["type"], "en": e["en"], "sa": e["sa"], "hi": e["hi"], "mr": e["mr"], "iast": e["iast"],
            "aliases": e["aliases"], **({"index": e["index"]} if "index" in e else {}),
            **({"division": e["division"]} if "division" in e else {}), **({"scheme": e["scheme"]} if "scheme" in e else {})}
           for e in entities()]
    translit = {"V": common._V, "M": common._M, "C": common._C, "O": common._O}

    ext = {"version": EXT_VERSION, "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "schemaVersion": 1,
           "baseRuleCount": len(existing["rules"]), "ruleCount": len(rules), "sources": sources,
           "verificationLevels": {k: v for k, v in VERIFICATION_LEVELS.items() if v},
           "subjectLabels": NEW_SUBJECT_LABELS, "lexicon": lex, "translit": translit, "rules": rules,
           "baseClauses": base_clauses}
    json.dump(ext, open(BUILD / "kb_ext.json", "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"version": EXT_VERSION, "docs": lib_docs, "passages": lib_pass},
              open(BUILD / "library.json", "w", encoding="utf-8"), ensure_ascii=False)

    # ---- manifest + import log (idempotency) ----
    man_p = DATA / "kb_ext_manifest.json"
    old = json.load(open(man_p))["rules"] if man_p.exists() else {}
    new = {r["ruleId"]: h({k: v for k, v in r.items() if k not in ("parallelRuleIds",)}) for r in rules}
    added = [i for i in new if i not in old]
    changed = [i for i in new if i in old and old[i] != new[i]]
    removed = [i for i in old if i not in new]
    dump_json(man_p, {"version": EXT_VERSION, "count": len(new), "rules": new})
    by_src = Counter(r["ruleId"].rsplit("-", 2)[0] if False else r["sourceGrantha"] for r in rules)
    log = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ext": EXT_VERSION, "base_rules_untouched": len(existing["rules"]),
           "rules": len(rules), "added": len(added), "changed": len(changed), "unchanged": len(new) - len(added) - len(changed),
           "removed": len(removed), "removed_ids": removed[:50], "by_source": by_src,
           "library_docs": len(lib_docs), "library_passages": len(lib_pass)}
    with open(LOGS / "import_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(log, ensure_ascii=False) + "\n")

    # ---- validation report ----
    subj = Counter(r["subject"] for r in rules)
    form = Counter(r.get("formationStatus") for r in rules if r["subject"] == "yoga")
    rep = {"generated": log["ts"], "rules_built": len(rules), "by_source": by_src, "by_subject": subj,
           "yoga_formation_status": form, "excluded_passages": {k: dict(v) for k, v in skipped.items()},
           "verification": Counter(r["verification"] for r in rules),
           "with_original_devanagari": sum(1 for r in rules if r["originalText"]),
           "chapter_from_heading": sum(1 for r in rules if r["chapterDetected"]),
           "with_planets": sum(1 for r in rules if r["planets"]), "with_houses": sum(1 for r in rules if r["houses"]),
           "yogas_with_parallel_sources": len(parallels),
           "chart_conditions": {
               "ext_rules_with_clauses": sum(1 for r in rules if r.get("chartClauses")),
               "ext_clauses": sum(len(r.get("chartClauses") or []) for r in rules),
               "ext_clauses_with_unchecked_extra_conditions": sum(c["x"] for r in rules for c in r.get("chartClauses") or []),
               "ext_condition_kinds": Counter(k["k"] for r in rules for c in r.get("chartClauses") or [] for k in c["c"]),
               "base_rules_with_clauses": len(base_clauses),
               "base_clauses": sum(len(v["c"]) for v in base_clauses.values()),
               "note": "ph = planet in house, lh = lord of house in house, ps = planet in sign; houses counted from the "
                       "Lagna only. Aspects/dignity/strength are not parsed; x=1 marks clauses whose sentence states them."}, "library": {"docs": len(lib_docs), "passages": len(lib_pass)},
           "checks": {"no_ruleId_collision_with_existing": True, "existing_rules_modified": 0,
                      "all_rules_have_source_path": all(r["sourcePath"] for r in rules),
                      "all_rules_have_page": all(r["sourcePages"] for r in rules),
                      "translations_nonempty": all(r["translation"] for r in rules)}}
    dump_json(REPORTS / "build_validation.json", rep)
    dump_json(REPORTS / "yoga_parallels.json", {"note": "Same yoga named in more than one source. Records are kept "
                                                "separately; differences in formation wording are NOT merged or resolved.",
                                                "yogas": parallels})
    print(json.dumps(log, ensure_ascii=False, default=str)[:1500])
    print(json.dumps({"subjects": subj, "yoga_formation": form}, default=str))
    print(f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
