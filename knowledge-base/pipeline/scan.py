"""Phase 1 + 3a: file inventory and text-layer extraction.

For every file under the source folders this records type, size, language,
selectable-text / scanned-image status, OCR need, page count and category,
and extracts the embedded text layer page by page into kb_work/text/.

Re-running is cheap and idempotent: a file whose SHA-1 has not changed is not
re-extracted. Nothing is silently skipped - every file gets an inventory row
with an explicit status and, when it cannot be processed, the exact reason.

usage: python scan.py [--force]
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import (REPO, DATA, TEXT_DIR, SOURCE_ROOTS, doc_id_for, sha1_file,  # noqa: E402
                    detect_language, write_jsonl, read_jsonl, dump_json, script_counts)

INV_DIR = DATA / "inventory"
INV_DIR.mkdir(parents=True, exist_ok=True)

COMMON_EN = set("""the of and to in a is that for it as with be by on not this are or his from at
which but have an they he all was were planet planets house houses lord sign signs moon sun
will one there their when if its native birth chart period yoga results jupiter saturn mars
venus mercury rahu ketu lagna ascendant good bad strong weak death wealth wife son children
dasa dasha year years who has been more than other also into can may should would""".split())

CATEGORY_RULES = [
    ("ashtakavarga", r"ashtak|astak"),
    ("dasha", r"dasa|dasha|dashas|chara ?dash|vimsottari|udu|conditional"),
    ("yoga", r"yoga|combinations|raj-bhanga|raja|neecha|parivartana"),
    ("varga", r"navamsa|navamsha|dasamsa|dashamsha|d10|d-12|d60|shast|varga|drekk|hora chart|dwadas|divisional|saptavarga|padmachakra"),
    ("prashna", r"prash|prasna|horary|arudhaphala|chappanna"),
    ("muhurta", r"muhurt"),
    ("nadi", r"nadi|naadi|bhrigu|bhrighu|sukar|sukra ?nadi|dhruva|deva-?keral|chandrakala|meena"),
    ("kp", r"\bk\.?p\b|krishnamurti|cuspal|sub lord|kcil|stellar|4 step|sub sub"),
    ("jaimini", r"jaimini|arudha|chara dasa|karaka"),
    ("remedy", r"remed|lal ?kit"),
    ("vastu", r"vastu"),
    ("nakshatra", r"nakshatra|gandanth"),
    ("rashi", r"rasi|rashi|lagn|ascendant"),
    ("bhava", r"house|bhava|bhavartha"),
    ("graha", r"planet|graha|shukra|saturn|nodes|vakri|yuddha|debilitated|neecha"),
    ("siddhanta/astronomy", r"siddhanta|siromani|shiromani|surya"),
    ("mundane/samhita", r"samhita|sukra niti|earthquake"),
    ("female-horoscopy", r"strijataka|stri"),
    ("medical", r"cancer|medical|disease"),
    ("classical-general", r"bphs|parashara|jataka|saravali|phaladeep|kalamrita|chintamani|sanketanidhi|alank|nirnay|gayatri|sugam|tattvam|raghav"),
    ("general/textbook", r"astrology|jyotish|horoscope|predict|lesson|textbook|vedic"),
]


def categorize(rel: str) -> str:
    low = rel.lower()
    if low.endswith((".cht", ".jhd")) or "birth-detail" in low:
        return "birth-chart-data"
    for cat, rx in CATEGORY_RULES:
        if re.search(rx, Path(low).name):
            return cat
    for cat, rx in CATEGORY_RULES:
        if re.search(rx, low):
            return cat
    return "uncategorised"


def en_word_ratio(text: str) -> float:
    words = re.findall(r"[A-Za-z]{2,}", text.lower())
    if len(words) < 15:
        return 1.0
    return sum(1 for w in words if w in COMMON_EN) / len(words)


def page_record(doc_id, pno, text, n_images, img_area_ratio):
    sc = script_counts(text)
    chars = len(text.strip())
    lang = detect_language(text)
    flags = []
    # Legacy (Kruti Dev / Chanakya etc.) Hindi fonts put Devanagari glyphs on
    # Latin code points; the text layer then reads as Latin gibberish.
    if sc["latin"] > 200 and sc["devanagari"] == 0 and en_word_ratio(text) < 0.06:
        flags.append("text-layer-unreliable")
    if "\ufffd" in text and text.count("\ufffd") > 20:
        flags.append("replacement-chars")
    scanned = (chars < 40 and n_images > 0) or (img_area_ratio > 0.7 and chars < 200)
    return {"doc_id": doc_id, "page": pno, "chars": chars, "images": n_images,
            "img_area": round(img_area_ratio, 3), "scanned": scanned,
            "lang": lang["lang"], "langs": lang["langs"], "script": lang["script"],
            "flags": flags, "text": text}


def extract_pdf(path: Path, doc_id: str):
    import pymupdf
    doc = pymupdf.open(path)
    if doc.needs_pass:
        raise PermissionError("password-protected PDF")
    meta = doc.metadata or {}
    pages = []
    for i, pg in enumerate(doc):
        try:
            text = pg.get_text("text")
        except Exception as e:  # damaged page
            text = ""
        imgs = pg.get_images(full=True)
        area = 0.0
        try:
            pa = abs(pg.rect)
            for info in pg.get_image_info():
                b = info.get("bbox")
                if b:
                    area += abs(pymupdf.Rect(b) & pg.rect)
            area = min(1.0, area / pa) if pa else 0.0
        except Exception:
            area = 0.0
        pages.append(page_record(doc_id, i + 1, text, len(imgs), area))
    info = {"page_count": doc.page_count, "pdf_title": meta.get("title") or None,
            "pdf_author": meta.get("author") or None, "pdf_producer": meta.get("producer") or None}
    doc.close()
    return pages, info


def split_pseudo_pages(text: str, doc_id: str, size=3500):
    """Word/HTML files have no fixed pages; use form feeds when present,
    otherwise ~3500-character blocks (recorded as 'block' not 'page')."""
    chunks = [c for c in text.split("\f")] if "\f" in text else []
    if not chunks or max(len(c) for c in chunks) > 20000:
        chunks, cur = [], ""
        for para in text.split("\n"):
            if len(cur) + len(para) > size and cur:
                chunks.append(cur)
                cur = ""
            cur += para + "\n"
        if cur.strip():
            chunks.append(cur)
    return [page_record(doc_id, i + 1, c, 0, 0.0) for i, c in enumerate(chunks)]


def html_to_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>|</li>", "\n", raw)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"[ \t]+", " ", html.unescape(raw))


def extract_any(path: Path, doc_id: str):
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_pdf(path, doc_id)
    if ext == ".doc":
        from doc_reader import read_doc
        r = read_doc(str(path))
        return split_pseudo_pages(r["text"], doc_id), {"page_count": None, "doc_format": r["format"]}
    if ext in (".htm", ".html"):
        raw = path.read_bytes()
        enc = "utf-8"
        m = re.search(rb'charset=["\']?([A-Za-z0-9_-]+)', raw[:3000])
        if m:
            enc = m.group(1).decode()
        try:
            txt = raw.decode(enc, "replace")
        except LookupError:
            txt = raw.decode("utf-8", "replace")
        return split_pseudo_pages(html_to_text(txt), doc_id), {"page_count": None}
    if ext == ".pptx":
        z = zipfile.ZipFile(path)
        slides = sorted([n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml", n)],
                        key=lambda n: int(re.findall(r"\d+", n)[0]))
        pages = []
        for i, n in enumerate(slides):
            xml = z.read(n).decode("utf-8", "replace")
            t = "\n".join(html.unescape(x) for x in re.findall(r"<a:t>([^<]*)</a:t>", xml))
            pages.append(page_record(doc_id, i + 1, t, 0, 0.0))
        return pages, {"page_count": len(slides)}
    if ext in (".txt", ".md"):
        t = path.read_text("utf-8", "replace")
        return split_pseudo_pages(t, doc_id), {"page_count": None}
    if ext in (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"):
        return [page_record(doc_id, 1, "", 1, 1.0)], {"page_count": 1}
    return None, None


NOT_TEXT = {".cht": "Kala birth-chart data file (binary chart record, no book text)",
            ".jhd": "Jagannatha Hora birth-data file (birth details, no book text)",
            ".tmp": "temporary file left by Jagannatha Hora",
            ".com": "Jagannatha Hora birth-data file with a .com extension (not an executable book)",
            ".ds_store": "macOS folder metadata"}


def walk():
    for root in SOURCE_ROOTS:
        base = REPO / root
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file():
                yield p


def main(force=False):
    t0 = time.time()
    prev = {r["path"]: r for r in (json.load(open(INV_DIR / "source_inventory.json"))["files"]
                                     if (INV_DIR / "source_inventory.json").exists() else [])}
    rows = []
    for p in walk():
        rel = str(p.relative_to(REPO))
        ext = p.suffix.lower() if p.suffix else p.name.lower()
        doc_id = doc_id_for(rel)
        size = p.stat().st_size
        row = {"doc_id": doc_id, "file_name": p.name, "path": rel, "location": "github",
               "file_type": ext.lstrip("."), "size_bytes": size, "category": categorize(rel)}
        if ext in NOT_TEXT or p.name == ".DS_Store":
            row.update({"processing_status": "not-applicable",
                        "reason": NOT_TEXT.get(ext, NOT_TEXT[".ds_store"]),
                        "extraction_status": "n/a", "language": "n/a", "has_text_layer": False,
                        "has_scanned_images": False, "ocr_required": False, "pages": None,
                        "data_quality": "n/a"})
            rows.append(row)
            continue
        sha = sha1_file(p)
        row["sha1"] = sha
        out = TEXT_DIR / f"{doc_id}.jsonl"
        old = prev.get(rel)
        if not force and old and old.get("sha1") == sha and out.exists() and old.get("extraction_status") not in (None, "error"):
            rows.append(old)
            continue
        try:
            pages, info = extract_any(p, doc_id)
            if pages is None:
                row.update({"processing_status": "skipped", "reason": f"unsupported file type .{ext}",
                            "extraction_status": "unsupported"})
                rows.append(row)
                continue
        except PermissionError as e:
            row.update({"processing_status": "failed", "reason": str(e), "extraction_status": "error"})
            rows.append(row)
            continue
        except Exception as e:
            row.update({"processing_status": "failed", "reason": f"{type(e).__name__}: {e}",
                        "extraction_status": "error"})
            rows.append(row)
            continue
        write_jsonl(out, pages)
        n = len(pages)
        scanned = sum(1 for x in pages if x["scanned"])
        unreliable = sum(1 for x in pages if "text-layer-unreliable" in x["flags"])
        textp = sum(1 for x in pages if x["chars"] >= 40 and not x["scanned"])
        langs = {}
        for x in pages:
            for l in x["langs"]:
                langs[l] = langs.get(l, 0) + 1
        lang_list = sorted(langs, key=langs.get, reverse=True)
        quality = "good"
        if unreliable > n * 0.3:
            quality = "text layer unreliable (legacy font encoding) - OCR needed"
        elif scanned > n * 0.5:
            quality = "image-only - OCR needed"
        elif scanned:
            quality = "partly scanned"
        row.update({
            "pages": info.get("page_count") or n, "unit": "page" if info.get("page_count") else "block",
            "pdf_title": info.get("pdf_title"), "pdf_author": info.get("pdf_author"),
            "language": "+".join(lang_list) if lang_list else "und",
            "page_languages": langs,
            "has_text_layer": textp > 0, "text_pages": textp,
            "has_scanned_images": scanned > 0, "scanned_pages": scanned,
            "unreliable_text_pages": unreliable,
            "ocr_required": scanned > 0 or unreliable > 0,
            "processing_status": "text-extracted", "extraction_status": "ok",
            "chars": sum(x["chars"] for x in pages), "data_quality": quality,
        })
        rows.append(row)
        print(f"{rel[:70]:70s} pages={n:4d} text={textp:4d} scan={scanned:4d} bad={unreliable:3d} {row['language']}", flush=True)
    save(rows)
    print(f"done in {time.time() - t0:.1f}s, {len(rows)} files")


DRIVE_ONLY = [
    {"doc_id": "drive-yoga-encyclopedia", "file_name": "The Complete Encyclopedia of Astrological Yogas (PDF)",
     "path": "Google Drive (not in GitHub repo)", "location": "google-drive", "drive_file_id": "1wsOnsXh0ndWuigidFTpU0FQmaTYKeRb3",
     "file_type": "pdf", "size_bytes": 5600000, "pages": 249, "language": "en", "has_text_layer": True, "has_scanned_images": False,
     "ocr_required": False, "category": "yoga", "processing_status": "already-in-app",
     "extraction_status": "ok (done earlier; 995 entries are the YOGAS-* records in the app's base KB)",
     "data_quality": "text layer", "drive_status": "read via Drive read_file_text",
     "reason": "Already integrated in the existing MyFuture KB - not re-imported to avoid duplicates."},
] + [
    {"doc_id": f"drive-{k}", "file_name": n, "path": "Google Drive (not in GitHub repo)", "location": "google-drive",
     "drive_file_id": fid, "file_type": "pdf", "size_bytes": sz, "language": "mr/hi (Devanagari; from title)",
     "has_text_layer": False, "has_scanned_images": True, "ocr_required": True, "category": "rashi",
     "processing_status": "blocked", "extraction_status": "not extracted", "ocr_status": "not started",
     "drive_status": "Drive read_file_text returned extraction_status=empty (image-only PDF)",
     "reason": "Image-only scan; needs local OCR. The sandbox has no network route to Google download hosts and the "
               "Drive connector's download_file returns the bytes inline as base64 (~22 MB for this file), which cannot "
               "be written to disk from this environment. To process it: add the PDF to the repo (or a private folder) "
               "and re-run scan.py + ocr.py; it will be OCR'd with hin+san+mar."}
    for k, n, fid, sz in [
        ("kumbha-lagna-1", "कुंभ लग्न फलभाग -१.pdf", "1xFUBGjEfUQHIEC8SvuJ84ly8a6vq56Ck", 16200000),
        ("dhanu-lagna-1", "धन लग्न फलभाग -१.pdf", "10WeyRjzL0WkVkCFJubxescCmFQwbcHdf", 15000000),
        ("meena-lagna-2", "मीन लग्न फलभाग -२.pdf", "1SZbkbin0CkUfwO7Xa1g93pC9bToUiUJY", 17300000)]
] + [
    {"doc_id": "drive-repo-zip", "file_name": "ASTROLOGY-BOOKS-DATABASE repository ZIP", "path": "Google Drive (not in GitHub repo)",
     "location": "google-drive", "drive_file_id": "1_S7TBYHe0cjyHtO_L4K5wv1zgrivSrbU", "file_type": "zip",
     "processing_status": "not-applicable", "reason": "Archive of the same repository; per instructions not modified and not "
     "treated as a separate project. Its contents are processed from the GitHub checkout.", "category": "archive"},
]


def ocr_progress(row):
    from common import OCR_DIR
    p = OCR_DIR / f"{row['doc_id']}.jsonl"
    if not row.get("ocr_required") or row.get("location") != "github":
        return
    need = (row.get("scanned_pages") or 0) + (row.get("unreliable_text_pages") or 0)
    if not p.exists():
        row["ocr_status"], row["ocr_pages_done"] = "queued", 0
        return
    recs = [json.loads(l) for l in open(p, encoding="utf-8")]
    ok = [r for r in recs if r.get("text") and r.get("mean_conf") is not None]
    row["ocr_pages_done"] = len({r["page"] for r in recs})
    row["ocr_mean_conf"] = round(sum(r["mean_conf"] for r in ok) / len(ok), 1) if ok else None
    row["ocr_errors"] = sum(1 for r in recs if r.get("error"))
    row["ocr_status"] = "complete" if row["ocr_pages_done"] >= need else "in-progress"


FIELDS = ["doc_id", "file_name", "path", "location", "file_type", "size_bytes", "pages", "unit", "language",
          "has_text_layer", "text_pages", "has_scanned_images", "scanned_pages", "unreliable_text_pages",
          "ocr_required", "category", "processing_status", "extraction_status", "ocr_status", "ocr_pages_done",
          "ocr_mean_conf", "data_quality", "reason", "sha1", "drive_file_id", "drive_status"]


def save(rows):
    rows = [r for r in rows if r.get("location") == "github"] + DRIVE_ONLY
    for r in rows:
        ocr_progress(r)
    rows = sorted(rows, key=lambda r: (r.get("location") != "github", r["path"]))
    dump_json(INV_DIR / "source_inventory.json", {"generated_by": "knowledge-base/pipeline/scan.py",
                                                  "count": len(rows), "files": rows})
    with open(INV_DIR / "source_inventory.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


if __name__ == "__main__":
    main(force="--force" in sys.argv)
