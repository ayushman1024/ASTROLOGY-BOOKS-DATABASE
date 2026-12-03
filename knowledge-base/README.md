# MyFuture knowledge-base expansion

This folder is the pipeline that turns the books in this repository into
structured, cited knowledge for the existing **MyFuture** app
(`MyFuture1.htm`, v6.53.0). It does not create a new app: it extends the
app's own knowledge base (`GD_KB`, used by `Jy.kb`) and adds multilingual
search to it.

> **Copyright / privacy.** This GitHub repository is **public**. Nothing in
> `knowledge-base/` contains book text: only code, file metadata, IDs, hashes
> and counts. All extracted text, OCR output, the built payloads and the
> patched app go in `kb_work/`, which is git-ignored and never pushed.

## 1. Status (honest summary)

| Phase | State |
|---|---|
| Inventory of repo + Drive | **Done.** 1,468 entries in `data/inventory/source_inventory.{csv,json}`. Each entry records type, size, pages, language, text layer, scanned status, OCR need, category, status and the reason for any failure. |
| App architecture analysis | **Done.** See §3. |
| Text-layer extraction | **Done** for all 227 text-bearing files: 22,895 pages, 27.8 M characters. 0 failures. |
| OCR | **In progress (background, resumable).** 6,842 pages need OCR: scanned pages plus legacy-font (Kruti-Dev-style) pages. Hindi/Sanskrit/Marathi books go first. Progress is in the inventory (`ocr_status`, `ocr_pages_done`, `ocr_mean_conf`) and in `data/logs/ocr_log.jsonl`. |
| Segmentation into citable passages | **Done** for every extracted document: 19,302 passages. |
| Structured rules → app KB | **Done for 14 classical sources.** 6,666 new verse-level rules, 643 passages excluded with reasons. The existing 2,419 rules are untouched. Total: **9,085 rules**. |
| Reference library (RAG corpus) | **Done** from the text layers: 184 documents, 17,410 passages. Optional sidecar file. |
| App integration | **Done and regression-tested.** See §5 and §7. |
| Drive-only scans (3 × "लग्न फलभाग") | **Blocked.** See §8. |

## 2. Layout

```
knowledge-base/
  pipeline/
    common.py         paths, ids, hashing, language detection, Devanagari→IAST, fold()/skeleton()
    lexicon.py        258 multilingual entities (9 grahas, 12 rashis, 27 nakshatras + Abhijit,
                      12 bhavas, 90 yogas, 27 dashas, 20 vargas D1–D60, 60 topics)
    tagger.py         lexicon-based entity / planet / house tagging of passages
    doc_reader.py     pure-Python Word-97 .doc reader (no antiword/LibreOffice available)
    scan.py           phase 1+3a: inventory + text-layer extraction → kb_work/text/
    ocr.py            phase 3b: Tesseract 5 LSTM OCR (hin+san+mar+eng) → kb_work/ocr/
    segment.py        phase 4a: chapters / verses / pages → kb_work/passages/
    sources.py        bibliographic registry (taken from each book's own front matter)
    build_kb.py       phase 5/6: validate, build rules + library, manifest, reports, import log
    integrate_app.py  phase 6/7: inject the extension into the app (and --revert)
  app-integration/kb_ext_module.js   the GDKBX module injected into the app
  tests/app_regression.mjs           original vs patched app, headless (jsdom)
  tests/selftest_compare.mjs         runs the app's own 234-test GDSelfTest on a file
  data/inventory/      source inventory (CSV + JSON)
  data/reports/        build_validation.json, yoga_parallels.json
  data/logs/           import_log.jsonl (one line per build), ocr_log.jsonl
  data/migrations/     0001_kb_ext.json (patch anchors, hashes, sizes, rollback)
  data/kb_ext_manifest.json   ruleId → content hash (idempotency)
  data/passages_stats.json    per-document passage counts
kb_work/  (git-ignored)  text/ ocr/ passages/ build/ app/ tests/
```

## 3. The app as found

* A single offline HTML file (~3.8 MB, ~93 inline scripts) with no backend.
  User data is stored in IndexedDB `MyFutureDB` (store `kv`,
  SCHEMA_VERSION 2), with a localStorage/memory fallback. The knowledge base
  is **not** stored in IndexedDB. It ships inside the HTML as
  `window.GD_KB_GZ` (base64 gzip JSON). `GD_loadKB` inflates it into
  `window.GD_KB` and resolves `window.__kbReady`.
* `Jy.kb` (search engine) indexes `GD_KB.rules` by chapter, subject, planet,
  house and topic. It is used by the Knowledge panel (`renderKnowledgeUI`,
  `kbCard`), the Yoga library (`yogasLibUI`, which takes every
  `subject:'yoga'` record), the encyclopedia yoga scan, and citations in the
  reasoning engine (`citePlanetInHouse`, `citeByTopic`).
* The calculation layer (ephemeris, `Jy.align`, vargas, dashas,
  `ch.yogas`) is separate. **It was not modified.**
* Base KB: 2,419 rules. These are 1,424 BPHS (Santhanam) verses and 995
  entries from the Yoga Encyclopedia, in 27 subjects across 4 verification
  levels.

## 4. Rule schema (extension records)

Extension records use the base schema (`ruleId, subject, subjectDetail,
sourceGrantha, sourceAuthor, chapter, chapterTitle, verse, originalText,
translation, interpretation, conditions, exceptions, planets[], houses[],
topics[], sourceUrl, edition, translator, verification, verificationNote,
copyright`) and add the following fields:

| field | meaning |
|---|---|
| `ext` | `"kb-ext-1"`. Marks the record as coming from the extension. |
| `entities[]` | Lexicon ids, e.g. `yoga:gajakesari`, `graha:jupiter`, `nakshatra:01`. Used for multilingual search. |
| `sourcePath`, `sourcePages[]`, `pageUnit` | Repo file and physical PDF page(s). `block` is used for .doc/.htm files, which have no fixed pages. |
| `chapterDetected` | `true` only when the chapter number was read from a printed heading. Otherwise `chapter` is `§N`: a section opened when the verse numbering restarted. No chapter number is invented. |
| `textSource`, `ocrConfidence`, `garbleScore`, `omittedGarbledLines` | Quality and traceability fields. |
| `formationStatus` (yogas) | `formation-stated`: a Definition was read (B. V. Raman). `formation-in-verse`: the verse names the yoga and states a condition. `yoga-named-no-condition` and `yoga-context`: not used as formation rules. |
| `results`, `remarks` | Raman's "Results" and "Remarks", verbatim. |
| `parallelRuleIds[]` | Rules in other sources that name the same yoga. They are kept separate and never merged. |

Rule ids are deterministic: `<SOURCEKEY>-<chapter or S<section>>-<verse>`,
for example `SARAVALI-30-7` or `RAMAN-300-1-158`. Prefixes cannot collide
with the base `BPHS-*` / `YOGAS-*` ids (asserted at build time).

Sources imported as rules:

| source | rules |
|---|---|
| BPHS (BPHS 1.HTM edition; separate from the Santhanam records) | 1,595 |
| Saravali | 1,399 |
| Prasna Marga Part I (tr. B. V. Raman) | ~897 |
| Phaladeepika (tr. G. S. Kapoor) | ~741 |
| Sarvartha Chintamani (tr. J. N. Bhasin) | ~620 |
| Brihat Jataka | ~391 |
| Sanketanidhi | ~340 |
| Uttara Kalamrita (tr. S. S. Sareen) | ~184 |
| Stri Jataka | ~174 |
| Jataka Parijata (tr. V. Subramanya Sastri) | ~149. The text layer is heavily garbled; OCR is queued. |
| Three Hundred Important Combinations (B. V. Raman) | ~127, 105 of which have a stated Definition |
| Satya Jataka | ~53 |

Exact counts are in `data/reports/build_validation.json`.

## 5. App integration

`integrate_app.py` always starts from the untouched upload
(`kb_work/app/MyFuture1.orig.htm`, sha1 `f3a9fd4c…`). It writes
`kb_work/app/MyFuture1.htm` and `kb_work/app/MyFuture.library.js`.

* **Inserted after the KB loader:**
  * `GD_KB_EXT_GZ`, the compact extension payload (~2.4 MB base64);
  * the `GDKBX` module.

  The module chains onto `window.__kbReady`. It inflates the payload,
  expands per-source fields and builds a **new** `GD_KB` object (base rules
  first, extension rules appended). It then calls `Jy.kb.reindex()`. Because
  `Jy.kb.ready` is chained on the same promise, every consumer sees the
  merged KB.
* **Anchored patches.** Each anchor must match exactly once, or nothing is
  written:
  1. `cited` also accepts `sourcePath` (so verse + translation + edition file counts as cited).
  2. `Jy.kb.search` uses `GDKBX.rank` for text queries (fallback: the original scorer).
  3. Labels are added for the new subjects (prashna, muhurta, transit, general).
  4. Knowledge cards show the full citation (book · chapter.verse · page) and the repo path instead of an empty link.
  5. The search placeholder mentions the supported scripts.
  6. **Yoga cards:** each yoga detected by the existing engine gets a "Classical sources" block with verbatim verses from the library. Detection logic is unchanged.
  7–8. A panel is mounted under the Knowledge base. It has:
     * **Ask the books**: extractive retrieval with citations. It never generates an answer.
     * **Sources** table, with counts and verification levels.
     * **Nakshatra** table: 27 nakshatras plus Abhijit listed separately. Spans are computed and lords come from the app's own `VIM_ORDER`.
* **Multilingual search.** `fold()` is ported verbatim from `common.py`.
  The Devanagari→IAST tables are shipped in the payload, so the browser and
  Python produce identical keys. `skeleton()` absorbs schwa deletion and
  compound spacing, so all of these resolve to the same entity:
  * `गजकेसरी योग` = `Gajakesari` = `Gaja-Kesari` = `Gaja Kesari Yog`
  * `बृहस्पति` = `Guru` = `Jupiter`
  * `शनि` = `Shani` = `Sani` = `Saturn`

  Multi-word queries are resolved to entities (`Guru in 7th house` →
  `graha:jupiter` + `bhava:07`), and records must match all of them.
* **Reference library.** `MyFuture.library.js` is optional. Keep it next to
  the HTML file; the panel's "Load reference library" button loads it.
* **Rollback.** Run `python knowledge-base/pipeline/integrate_app.py
  --revert`, or simply keep using the original upload. Migration record:
  `data/migrations/0001_kb_ext.json`.

## 6. Running the pipeline

```
python3 -m venv /tmp/venv && /tmp/venv/bin/pip install pymupdf pypdf olefile pillow numpy tesserocr
# tessdata_best eng/hin/san/mar/osd -> /tmp/tessdata (from github.com/tesseract-ocr/tessdata_best)
PY=/tmp/venv/bin/python
$PY knowledge-base/pipeline/scan.py            # inventory + text layers (idempotent, sha1-based)
TESSDATA_PREFIX=/tmp/tessdata $PY knowledge-base/pipeline/ocr.py   # resumable; --only, --max-pages, --time-budget
$PY knowledge-base/pipeline/segment.py         # passages (all docs, or pass a path substring)
$PY knowledge-base/pipeline/build_kb.py        # rules + library + manifest + reports + import log
$PY knowledge-base/pipeline/integrate_app.py   # patched app in kb_work/app/
NODE_PATH=<jsdom> node knowledge-base/tests/app_regression.mjs kb_work/app/MyFuture1.orig.htm kb_work/app/MyFuture1.htm kb_work/app/MyFuture.library.js
```

After more OCR pages finish, re-run `segment.py`, `build_kb.py` and
`integrate_app.py`. The import log will show only the added or changed rules.

## 7. Tests

`tests/app_regression.mjs` loads the original and the patched app in jsdom.
Its checks:
* both KBs become ready;
* no new errors;
* all filters (house, planet, subject) return supersets;
* `citePlanetInHouse` and `byId` are unchanged;
* multilingual equivalence.

Last run: all checks true. Rules went from 2,419 to 9,085 (cited 1,424 → ~8,080).
* Devanagari queries: the original returned 0 results for every Devanagari
  query, while the patched app returns 13–500.
* Behaviour change: free-text queries made of several entities now require
  all of them to match. Previously any single word matched. For example,
  "Jupiter 7th house" returned 500 noisy hits before and now returns 121.

`tests/selftest_compare.mjs` runs the app's own `GDSelfTest` (234 tests)
on both files so their outcomes can be compared.

## 8. Known limitations (exact)

* **Drive-only scans.** `कुंभ लग्न फलभाग -१`, `धन लग्न फलभाग -१` and
  `मीन लग्न फलभाग -२` are image-only (Drive `read_file_text` returns empty).
  The sandbox has no route to Google download hosts, and the connector's
  `download_file` returns ~15–17 MB files only as inline base64. To process
  them, put the PDFs in the repo or a private local folder, then run
  `scan.py` and `ocr.py`.
* **Original Sanskrit.** None of the imported classics has Unicode
  Devanagari in its text layer: the verses use legacy font encodings and
  read as Latin garbage. So `originalText` is `null`, and the verse is
  **not** reconstructed or guessed. OCR of those pages (`hin+san`) is
  queued. When its text is good enough it will populate `originalText`.
  OCR is never corrected.
* **Jataka Parijata and Uttara Kalamrita** have noisy text layers. Garbled
  lines are dropped from the display text (counted in
  `omittedGarbledLines`). Passages with garble > 0.20 are excluded.
* **Three Hundred Important Combinations.** 127 of 300 entries were
  segmented, because OCR noise breaks some headings. Missing numbers are
  listed by `segment.py`. Entries without a readable Definition are
  `no-definition-read` and are not used as formation rules.
* **Subject classification** is keyword-based (chapter title first, then
  the body text), so treat `subject` as a navigation aid. The verse wording
  and the citation are authoritative.
* The app contains an external Cloudflare Insights beacon script near the
  end of the file. It was left untouched; it is the only network call in an
  otherwise offline app.
