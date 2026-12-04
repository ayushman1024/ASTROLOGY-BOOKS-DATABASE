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
| Yoga timeline, chart evidence, prediction journal (`GDYT`) | **Done and tested.** See §5b. |
| Encyclopedia yogas, automatic detection (`GDYE`); Yoga Library removed | **Done and tested: 458 exact formations** (324 headed entries + 134 members of numbered ranges, generated only from patterns the range heading prints). Every number 1–3412 has a status in the app (formed / checked, not formed / formation not exact / no formation printed / not in the PDF). Nothing is guessed. See §5c. |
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
    conditions.py     explicit placement conditions read from verse wording (planet in house,
                      house lord in house, planet in sign), with offsets and keyword tone
    integrate_app.py  phase 6/7: inject the extension into the app (and --revert)
  app-integration/kb_ext_module.js   the GDKBX module injected into the app
  app-integration/yoga_timeline_module.js   GDYT: yoga timeline, chart evidence, journal
  tests/app_regression.mjs           original vs patched app, headless (jsdom)
  tests/selftest_compare.mjs         runs the app's own GDSelfTest suite on a file
  tests/gdyt_test.mjs                GDYT checks on the app's sample chart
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
| `chartClauses[]` | Explicit placement conditions read from the verse wording (see §5b). Each clause has `c` (conditions: `ph` planet in house, `lh` house lord in house, `ps` planet in sign; houses counted from the Lagna only), `o` (character offsets of the sentence), `x` (1 = the sentence also states aspects, dignity, strength etc. that are not checked) and `tp`/`tn` (positive and negative result words: a keyword signal only). |

The app's own 2,419 rules are **not** modified. Their clauses are shipped
separately as `baseClauses` (ruleId → clauses, plus a hash of the
translation they were read from).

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

## 5b. Yoga timeline, chart evidence and prediction journal (`GDYT`)

This part is presentation only. It reads values the app has already computed
(`ch.yogas`, `ch.vim`, `Jy.subPeriods`, `ch.planets[i].house/sign`,
`Jy.houseLord`) and changes no calculation, detection rule or score.

* **Yoga timeline** (top of *Predictions → Yogas and doshas*):
  * A mahadasha bar with yoga and dosha counts.
  * The running MD/AD, with three lists:
    * yogas where both period lords form the yoga;
    * yogas active through the MD lord;
    * yogas touched only through the AD lord.
  * Pattern (Nabhasa-type) yogas, listed as acting throughout life.
  * The next 10 windows where both period lords form a yoga.
  * A per-mahadasha breakdown.

  The timing rule is the one `rateYogas()` already uses. The panel quotes the
  verses that state it: BPHS-ALT 33.94-99, Saravali 41.74, Phaladeepika 20.54
  and Raman 300 #2. It also quotes the recorded exception that Nabhasa yogas
  act throughout life: BPHS-ALT 35.50, Saravali 21.20-21 and Raman 300 #88.
  The test checks that the windows are identical to the app's own
  `y.timing.best` for every yoga.
* **What the books say about this chart** (*Ask* tab, below the existing
  Ask panel):
  * **Life areas** come from the app's `Jy.ask.AREAS` (houses + karakas).
  * **Chart facts:** house signs, occupants and lords, karakas, and how the
    running MD/AD lords link to the area.
  * **Detected yogas** linked to the area by lordship or karaka. The
    "supports"/"opposes" label is the app's own yoga/dosha category. The next
    activation window is shown for each.
  * **Verses** whose explicitly stated placements are *all* true in this
    chart. They are grouped by result wording (supportive, adverse, mixed or
    none), with the matched phrase highlighted. A warning appears when the
    sentence states further conditions that are not checked.

  No probabilities: counts are counts of verses. When a question is asked in
  the existing Ask box, the panel follows the question's life area.
* **Prediction journal:** "+ journal" buttons on verses, yogas and timeline
  windows, plus free entries. Each entry has a date window, an outcome
  (pending / came true / partly / did not happen) and a note. It is stored in
  `MyFutureStorage` slot `gdJournal`, mirrored to localStorage
  `myfuture.gdJournal`, and has JSON export/import (merge by id). The app's
  own backup file only contains its built-in slots, so use the journal's
  Export button. The journal is never read by any rule or calculation.
* **Yoga cards** now separate *Formation and results* verses from
  *Cancellation and weakening* statements. The latter are found by wording
  (cancel, bhanga, nullify, …), must name the yoga in the same sentence, and
  are not evaluated against the chart.

**Condition extraction** (`conditions.py`, run by `build_kb.py`):
* Coverage: 1,254 extension rules (1,960 clauses) and 192 base rules (194
  clauses).
* Rejected on purpose:
  * houses counted from anything but the Lagna ("7th from the Moon");
  * divisional positions ("in Aries Navamsa");
  * time divisions ("first 1/3 part of the day");
  * worked example charts ("Chart No. …").
* The self-test cases run with `python conditions.py`.

## 5c. Encyclopedia yogas: automatic detection (`GDYE`)

Source: *The Complete Encyclopedia of Astrological Yogas*. This is a user upload (249 pages) that is **not committed** (copyright). Its
extracted text and the compiled rules stay in the git-ignored `kb_work/`.

**What the book actually contains.** The title page claims 3,412 yogas. The text
prints **998 headed entries**. The remaining numbers appear only inside range headings such
as "804–850 …" with no individual formation, and 91 numbers in 1–3412 are never
mentioned at all. So 3,412 separately detectable formations do not exist in the
source, and none were invented.

| Status (998 headed entries) | Entries |
|---|---|
| auto-detected (formation compiled exactly) | 328 (324 single entries + 4 ranges whose lines are split into members) |
| formation present but not machine-readable exactly | 213 |
| no formation in the book (results/remedy/range only) | 457 |

Detectable rules in the app: **458** = 324 headed entries + **134 range members**.

**Range members (`yoga_families.py`, basis `range-member`).** Most numbers sit only in range
headings ("2611–2650. Forty Sun-in-Other-Houses Yogas — Each house placement of Sun …"). Where the
range text prints a pattern that splits into exact members, each member is a separate rule:
6–10 Maha Mahapurusha (the printed "Additional Requirements"), 13–17 Adhi variants, 81–90 10th-lord
combinations, 103–120 (the two printed examples), 170–190 and 471–480 lord exchanges, 304–330
dusthana-lord variants, 336–339 / 341–349 remaining Mahapurusha pairs/triples, 387–395 the Nabhasa
patterns repeated in D9, 461–470 two-planet conjunctions in 2nd/11th, 526–540 (Mercury alone in 2nd),
704–725 and 726–750 planets in 2nd, 1160–1170 graded aspect counts on the 12th, 2601–2650 and
2701–2750 Sun/Jupiter by house. Each family's anchor phrase must be found in the extracted book
text or the build fails. Members get no invented number, name or result: the card shows the
range, the printed line and the member's condition. Ranges not expanded, with the reason, are in
`ranges_not_expanded_reasons` of the report (no placement printed, "specific" without a rule,
transit-based, KP cusps).

Also new in this round:
* headings that carry the condition ("Surya-Putra Yoga (Sun in 5th)", "… – Sun in 8th") compile
  with basis `heading` when the entry has no formation section;
* 331–335 and 340 are combinations of other yogas (`yoga` reference nodes, basis `composite`);
* 1155–1159 use an exact count of grahas in the 12th, 1170 an exact count of aspects on it;
* bug fix: "Sun in 2nd in Leo, Sun in 2nd in Aries" was one impossible AND; each comma
  alternative that compiles alone is now its own member;
* bug fix: two house lords that are the same planet (Mars owning the 5th and 10th) no longer
  count as a "conjunction of the lords".

**All 3,412 numbers in the app.** `index[]` in the payload maps every number 1–3412 to the entry
that prints it (`[from, to, name, page, part, status, ruleIds]`). The panel's "All 3412 numbers"
block has a lookup by number or name (formed / checked, not formed / reason it cannot be checked)
and a per-part table. Per number (each counted once, under the best status of the entries that
contain it): 617 covered by exact conditions, 641 formation not exact, 2,063 no formation
printed, 91 not in the PDF.

Reasons per entry are listed in `data/reports/yoga_rules_report.json` and in the panel.

**Pipeline**
```
$PY knowledge-base/pipeline/yoga_encyclopedia.py   # PDF text -> kb_work/yogas/entries.json
$PY knowledge-base/pipeline/yoga_compiler.py       # self-test (16 cases)
$PY knowledge-base/pipeline/yoga_rules.py          # -> kb_work/build/yoga_rules.json + report
$PY knowledge-base/pipeline/integrate_app.py       # embeds it (migration 0003)
```
`yoga_compiler.py` turns each Formation bullet into a condition tree. Any bullet it
cannot read exactly makes the entry *not machine-readable*. A partial rule is
never used, because that would create false positives. Each node keeps its source line (`src`).

**Where it shows in the app** (migration 0004; one cached scan per chart feeds every view):
* **Predictions → Yogas:** the encyclopedia panel is now **first**, with a "new" banner. The
  app's core yogas and the GDYT timeline follow under a "Core yogas" heading. Before 0004
  the panel sat at the bottom, in the place of the app's older "encyclopedia scan", so it
  was easy to miss.
* **Predictions chip bar:** an "Encyclopedia yogas" chip replaces the removed "Yoga library" chip.
* **Chart summary:** a "From the Yoga Encyclopedia — N of 458" row of pills sits under "Notable
  combinations". Favourable yogas are green, difficult ones red, each tagged with Maha/Strong
  and "weakened". Clicking a pill opens Predictions → Yogas.
* **Dashboard:** an "Encyclopedia yogas" chip shows the count and the top three.
* **Copy report as text:** an "ENCYCLOPEDIA YOGAS (AUTOMATIC DETECTION)" section.
* Scores and probabilities are unchanged. They still use only the app's core `ch.yogas`.

`yoga_encyclopedia_module.js` does the following for every chart:
1. Tests all 458 rules in D1.
2. Re-tests each match in 15 vargas (D2–D60) when the formation depends on
   placements. Strength follows the book's Appendix D: Ordinary = Rasi only;
   Strong = Rasi + Navamsa, or the entry's own strength line holds;
   Maha = D1 + D9 + at least one more varga with a vargottama forming planet,
   or the entry's own "Maha" line holds.
3. Applies cancellations:
   * the book's general rule (forming planet debilitated, combust, or
     malefic-afflicted), which gives "weakened";
   * the entry's own compiled cancellation lines, which give "cancelled".
4. Shows fruitful periods: Vimshottari MDs of the forming planets, MD+AD
   windows, and an "active now" pill.
5. Shows a per-line chart proof (✓/✗ plus the facts used), results, timing, remedies
   and variants. It also cites the entry, part, group heading and PDF page.
6. Provides filters by part, level and tone. The undetectable entries are listed at
   the bottom with their reason.

Payload (`<script type="application/json" id="gd-yoga-enc-data">`): `rules[]`
holds `id, n, nTo, name, part, page, group, basis, c, tone, results, timing,
strength[{text,level,c}], cancel[{text,c}], formationNotes, variants, planets,
lords, vargas, member, memberNote, familyText`. `index[]` is described above. `undetectable[]` holds `id, n, nTo, name, part, page, status, why`.
`tone` comes, in order, from:
1. the book's own group heading ranges (for example "Balarishta Bhanga" = good);
2. the entry name;
3. the part (Arishta and Bandhana/Roga default to difficult);
4. only a clearly negative *first* result.
Result wording such as "Victory over enemies" therefore no longer marks Harsha or Gaja Kesari as difficult.

**Yoga Library removed** (the user's request: "not usable"). Migration 0003:
* removes its predictions sub-nav chip and its page-map entry;
* adds `s-yogas-lib` to the app's own `MF_HIDDEN_SECTIONS`, which removes it from the section rail, the index and `activateSection`;
* marks the section `hidden data-gd-removed` and adds a CSS guard;
* stops the per-tick `yogasLibUI()` repaint.

The section markup and `GDesk.yogasLibUI` stay in the file, because a GDSelfTest
check uses them. Nothing is deleted, and `integrate_app.py --revert` restores the
pristine file.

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

`tests/selftest_compare.mjs` runs the app's own `GDSelfTest` suite (50
tests in this build; it takes ~26 min in jsdom) on a file.
* Original: 47/50. Knowledge-base build, the GDYT build and the GDYE build
  (Yoga Library removed): 47/50 each, with identical per-test outcomes.
* The 3 failures are the same in both. They need what jsdom lacks: computed
  CSS colours, `fetch`, and page layout.

`tests/gdye_test.mjs` (27 checks, all true in the last run) covers:
* that the results show in each place listed above, including that clicking a summary pill lands on Yogas;
* the GDYE panel and its filters;
* the Yoga Library being hidden and absent from every navigation path;
* an independent re-implementation of 9 classical entries on 40 generated charts, with 0 disagreements;
* agreement with the app's core detector for the Mahapurusha yogas, Gajakesari and Sunapha;
* record completeness and JS errors;
* range members: the Planet-in-2nd split, and an independent re-implementation of 52 member rules
  (Sun/Jupiter by house, conjunctions in 2nd/11th, graded 12th-house counts, lord exchanges) on the
  40 charts, with 0 disagreements;
* same-planet lords, the 1–3412 index coverage and the lookup.
On the sample chart it found 17 yogas, one of them (Sun in 11th, range 2611–2650) active in the running Sun antardasha.

`tests/gdyt_test.mjs` checks the GDYT module on the app's sample chart:
* the timeline renders, and its windows equal the app's `y.timing.best`;
* every condition behind every verse shown, in all 14 life areas, holds when
  re-checked against the chart;
* journal add, outcome and persistence work;
* the existing Ask answers still work, and the evidence follows the
  question's area.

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
