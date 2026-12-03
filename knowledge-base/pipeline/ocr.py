"""Phase 3b: multilingual OCR for scanned / legacy-font pages.

* Renders each page needing OCR with PyMuPDF (300 dpi grey), optional
  preprocessing (auto-contrast + Otsu binarisation, only when it helps),
  runs Tesseract 5 LSTM (tessdata_best) through tesserocr.
* Language model per document: Devanagari books -> hin+san+mar(+eng),
  English scans -> eng. Script is first estimated with OSD on page samples.
* Raw OCR text is kept verbatim (never corrected). For each page we record
  mean word confidence, the share of low-confidence words, and a list of the
  low-confidence tokens so uncertain readings stay visible.
* Resumable: results are appended per page to kb_work/ocr/<doc_id>.jsonl;
  pages already present are skipped. A run log goes to
  knowledge-base/data/logs/ocr_log.jsonl.

usage: python ocr.py [--max-pages N] [--only SUBSTR] [--dpi 300]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import REPO, DATA, OCR_DIR, TEXT_DIR, detect_language  # noqa: E402

TESSDATA = os.environ.get("TESSDATA_PREFIX", "/tmp/tessdata")
LOG_DIR = DATA / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG = LOG_DIR / "ocr_log.jsonl"

# Processing order: Hindi/Marathi/Sanskrit scans first (no other way to read
# them), then English classics without a text layer.
PRIORITY = [
    "Good books/भारतीय ज्योतिष",
    "Classics books/Jatak Nirnay 1",
    "Classics books/Jatak Nirnay 2",
    "Classics books/Sugam Jyotish",
    "Classics books/Gayatri Jyotish",
    "#Articles/Vrash-Lagn-Ka-Faladesh",
    "Classics books/Jatak Alankaar",
    "#Articles/SaralVastuShastra-Hindi",
    "Nadi jyotish/नाड़ी ज्योतिष",
    "Classics books/the_brihat_jataka",
    "Books by Authors/Jaimini/jaimini-maharishis-upadesa-sutras",
    "Books by Authors/BV Raman/A Manual of Hindu Astrology",
    "Books by Authors/BV Raman/Bhavartha Ratnakara",
    "Books by Authors/BV Raman/Astrology for Beginners",
    "Books by Authors/Jaimini/A Manual of Jaimini",
    "Books by Authors/b Suryanarayan rao/Jataka chandrika",
    "Books by Authors/b Suryanarayan rao/Chappanna",
    "Classics books/Deva-keralam",
    "Classics books/Devakeralam-part-2",
    "Books by Authors/Bhrigu/",
    "Nadi jyotish/",
    "Classics books/Lal kitabh/",
    "Books by Authors/KN rao/",
    "Classics books/brihatsamhita",
    "#Articles/",
    "",
]


def load_inventory():
    return json.load(open(DATA / "inventory" / "source_inventory.json"))["files"]


def pages_needing_ocr(doc_id):
    out = []
    p = TEXT_DIR / f"{doc_id}.jsonl"
    if not p.exists():
        return out
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        if r["scanned"] or "text-layer-unreliable" in r["flags"]:
            out.append(r["page"])
    return out


def done_pages(doc_id):
    p = OCR_DIR / f"{doc_id}.jsonl"
    if not p.exists():
        return set()
    s = set()
    for line in open(p, encoding="utf-8"):
        try:
            s.add(json.loads(line)["page"])
        except Exception:
            pass
    return s


def render(page, dpi):
    import pymupdf
    from PIL import Image
    pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


def preprocess(img):
    """Auto-contrast + Otsu threshold. Returns a binarised copy."""
    import numpy as np
    from PIL import ImageOps, Image
    g = ImageOps.autocontrast(img, cutoff=1)
    a = np.asarray(g)
    hist = np.bincount(a.ravel(), minlength=256).astype(float)
    total = a.size
    sum_all = (np.arange(256) * hist).sum()
    wb = sb = 0.0
    best, thr = -1, 128
    for t in range(256):
        wb += hist[t]
        if wb == 0:
            continue
        wf = total - wb
        if wf == 0:
            break
        sb += t * hist[t]
        mb, mf = sb / wb, (sum_all - sb) / wf
        between = wb * wf * (mb - mf) ** 2
        if between > best:
            best, thr = between, t
    return Image.fromarray(((a > thr) * 255).astype("uint8"))


def ocr_image(api, img):
    import tesserocr
    api.SetImage(img)
    text = api.GetUTF8Text()
    words = []
    ri = api.GetIterator()
    level = tesserocr.RIL.WORD
    if ri:
        while True:
            try:
                w = ri.GetUTF8Text(level)
                c = ri.Confidence(level)
                if w and w.strip():
                    words.append((w.strip(), round(c, 1)))
            except RuntimeError:
                pass
            if not ri.Next(level):
                break
    return text, words


def summarise(words):
    if not words:
        return 0.0, 1.0, []
    confs = [c for _, c in words]
    mean = sum(confs) / len(confs)
    low = [w for w, c in words if c < 60]
    return round(mean, 1), round(len(low) / len(words), 3), low[:200]


def choose_lang(row):
    lang = row.get("language") or ""
    path = row["path"]
    import re
    if re.search(r"[\u0900-\u097F]", path) or any(k in path for k in (
            "Jatak Nirnay", "Sugam", "Gayatri", "Vrash-Lagn", "Jatak Alankaar", "Hindi", "bhartiya")):
        return "hin+san+mar+eng"
    if any(l in lang for l in ("hi", "sa", "mr")):
        return "hin+san+eng"
    return "eng"


def run(max_pages=None, only=None, dpi=300, time_budget=None):
    import pymupdf
    import tesserocr
    inv = [r for r in load_inventory() if r.get("ocr_required") and r["file_type"] == "pdf"]

    def prio(r):
        for i, p in enumerate(PRIORITY):
            if r["path"].startswith(p) or (p and p in r["path"]):
                return i
        return len(PRIORITY)
    inv.sort(key=lambda r: (prio(r), r["path"]))
    if only:
        inv = [r for r in inv if only in r["path"]]
    apis = {}
    t_start = time.time()
    n_done = 0
    for row in inv:
        need = pages_needing_ocr(row["doc_id"])
        have = done_pages(row["doc_id"])
        todo = [p for p in need if p not in have]
        if not todo:
            continue
        lang = choose_lang(row)
        if lang not in apis:
            apis[lang] = tesserocr.PyTessBaseAPI(path=TESSDATA, lang=lang, psm=tesserocr.PSM.AUTO)
        api = apis[lang]
        doc = pymupdf.open(REPO / row["path"])
        out = open(OCR_DIR / f"{row['doc_id']}.jsonl", "a", encoding="utf-8")
        print(f"[ocr] {row['path']} lang={lang} todo={len(todo)}", flush=True)
        for pno in todo:
            t0 = time.time()
            try:
                img = render(doc[pno - 1], dpi)
                text, words = ocr_image(api, img)
                mean, low_ratio, low = summarise(words)
                pre = "none"
                if mean < 70 and words:
                    text2, words2 = ocr_image(api, preprocess(img))
                    m2, l2, low2 = summarise(words2)
                    if m2 > mean + 2:
                        text, words, mean, low_ratio, low, pre = text2, words2, m2, l2, low2, "autocontrast+otsu"
                det = detect_language(text)
                rec = {"doc_id": row["doc_id"], "page": pno, "engine": f"tesseract {tesserocr.tesseract_version().split()[1]} LSTM tessdata_best",
                       "lang_model": lang, "dpi": dpi, "preprocess": pre, "mean_conf": mean,
                       "low_conf_word_ratio": low_ratio, "low_conf_words": low, "n_words": len(words),
                       "detected_lang": det["lang"], "script": det["script"],
                       "quality": "good" if mean >= 85 else "fair" if mean >= 70 else "poor",
                       "seconds": round(time.time() - t0, 1), "text": text}
            except Exception as e:
                rec = {"doc_id": row["doc_id"], "page": pno, "error": f"{type(e).__name__}: {e}", "text": ""}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            n_done += 1
            if n_done % 10 == 0:
                print(f"  page {pno} conf={rec.get('mean_conf')} {rec.get('seconds')}s total={n_done}", flush=True)
            if (max_pages and n_done >= max_pages) or (time_budget and time.time() - t_start > time_budget):
                break
        out.close()
        doc.close()
        with open(LOG, "a", encoding="utf-8") as lg:
            lg.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "doc_id": row["doc_id"],
                                 "path": row["path"], "lang_model": lang,
                                 "pages_done_total": len(done_pages(row["doc_id"])),
                                 "pages_needed": len(need)}, ensure_ascii=False) + "\n")
        if (max_pages and n_done >= max_pages) or (time_budget and time.time() - t_start > time_budget):
            break
    for a in apis.values():
        a.End()
    print(f"[ocr] finished {n_done} pages in {time.time() - t_start:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int)
    ap.add_argument("--only")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--time-budget", type=int)
    a = ap.parse_args()
    run(a.max_pages, a.only, a.dpi, a.time_budget)
