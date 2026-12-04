"""Phase 6/7: integrate the knowledge-base extension into the MyFuture app.

    python integrate_app.py            build kb_work/app/MyFuture1.htm (+ MyFuture.library.js)
    python integrate_app.py --revert   restore kb_work/app/MyFuture1.htm from the pristine backup

* Source of truth for the app is the pristine backup kb_work/app/MyFuture1.orig.htm
  (copied unmodified from the user's upload; sha1 recorded below). The script
  always starts from that file, so running it twice gives the same output.
* The existing GD_KB_GZ payload is not touched. A second payload
  (GD_KB_EXT_GZ) and the GDKBX module are inserted right after the KB loader,
  and a handful of anchored one-line patches hook the search, the cards, the
  yoga cards and the knowledge panel. Every anchor must match exactly once,
  otherwise the script stops without writing anything.
* A migration record (anchors, hashes, sizes) is written to
  knowledge-base/data/migrations/0001_kb_ext.json.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import DATA, WORK, KB, dump_json  # noqa: E402

APP = WORK / "app"
ORIG = APP / "MyFuture1.orig.htm"
OUT = APP / "MyFuture1.htm"
LIB_OUT = APP / "MyFuture.library.js"
MODULE = KB / "app-integration" / "kb_ext_module.js"
MODULE_YT = KB / "app-integration" / "yoga_timeline_module.js"
MODULE_YE = KB / "app-integration" / "yoga_encyclopedia_module.js"
YOGA_RULES = WORK / "build" / "yoga_rules.json"
ORIG_SHA1 = "f3a9fd4c77c376c60ec7419a832cc203c76e8ff3"
MIG = DATA / "migrations"
MIG.mkdir(parents=True, exist_ok=True)

PER_SOURCE = ("sourceGrantha", "sourceGranthaDevanagari", "sourceAuthor", "translator", "edition", "sourcePath",
              "copyright", "verificationNote", "sourceUrl")
KEEP_EMPTY = {"planets", "houses", "topics"}


def sha1(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def b64gz(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode("ascii")


def compact_ext(ext):
    key_of = {s["grantha"]: s["key"] for s in ext["sources"]}
    notes = {}
    rules = []
    for r in ext["rules"]:
        notes.setdefault(r["verification"], r["verificationNote"])
        c = {"sk": key_of[r["sourceGrantha"]]}
        for k, v in r.items():
            if k in PER_SOURCE:
                continue
            if k == "sourceText" and v == r.get("translation"):
                continue
            if k in ("interpretation", "conditions") and r.get("formationStatus") == "formation-in-verse":
                continue
            if (v is None or v == "" or v == []) and k not in KEEP_EMPTY:
                continue
            c[k] = v
        rules.append(c)
    return {k: v for k, v in ext.items() if k != "rules"} | {"rules": rules, "verificationNotes": notes}


def patches(module_js, payload_b64, yt_js, ye_js="", ye_json=""):
    ins = ('\n<script id="gd-kb-ext-payload">window.GD_KB_EXT_GZ = "' + payload_b64 + '";</script>\n'
           '<script id="gd-kb-ext-module">\n' + module_js + '\n</script>\n'
           '<script id="gd-yoga-timeline-module">\n' + yt_js + '\n</script>')
    if ye_js:
        ins += ('\n<script type="application/json" id="gd-yoga-enc-data">' + ye_json + '</script>\n'
                '<script id="gd-yoga-enc-module">\n' + ye_js + '\n</script>\n'
                '<style id="gd-yoga-lib-removed">#s-yogas-lib{display:none!important}</style>')
    return [
        ("insert extension payload + module after the KB loader",
         "  window.__kbReady = window.GD_loadKB();\n})();\n</script>",
         "  window.__kbReady = window.GD_loadKB();\n})();\n</script>" + ins),
        ("records with a repo source path + verse + translation count as cited",
         "r.cited = !!(r.verse && r.translation && r.sourceUrl);",
         "r.cited = !!(r.verse && r.translation && (r.sourceUrl || r.sourcePath));"),
        ("multilingual ranking (falls back to the original scorer if the extension is absent)",
         "  if (terms.length) {\n    const scored = pool.map(r => {",
         "  if (terms.length && root.GDKBX && root.GDKBX.ready) return root.GDKBX.rank(pool, opts.q, opts.limit || 60);\n"
         "  if (terms.length) {\n    const scored = pool.map(r => {"),
        ("labels for the new subjects",
         "subjectLabel: (s) => (SUBJECT_LABELS[s] || s),",
         "subjectLabel: (s) => (SUBJECT_LABELS[s] || (root.GDKBX && root.GDKBX.subjectLabels && root.GDKBX.subjectLabels[s]) || s),"),
        ("knowledge cards: full citation incl. page for extension records",
         "const src = r.cited ? `${r.sourceGrantha} ${r.chapter}.${r.verse}` : `${r.sourceGrantha}`;",
         "const src = (r.ext && window.GDKBX) ? window.GDKBX.cite(r) : (r.cited ? `${r.sourceGrantha} ${r.chapter}.${r.verse}` : `${r.sourceGrantha}`);"),
        ("knowledge cards: show the repo path instead of an empty link",
         '<a href="${esc(r.sourceUrl)}" target="_blank" rel="noopener">${esc(r.sourceUrl)}</a>` : ((',
         '${r.sourceUrl ? `<a href="${esc(r.sourceUrl)}" target="_blank" rel="noopener">${esc(r.sourceUrl)}</a>` : esc(r.sourcePath || \'\')}` : (('),
        ("search box hint mentions the supported scripts",
         "placeholder=\"${( 'word, phrase, verse number…' )}\"",
         "placeholder=\"${( 'word, phrase, verse — English / संस्कृत / हिंदी / मराठी / IAST' )}\""),
        ("classical citations under each detected yoga",
         "<div class=\"hint\">Source: ${esc(y.src || 'Classical texts')}</div></div></details>`;",
         "<div class=\"hint\">Source: ${esc(y.src || 'Classical texts')}</div></div></details>` + (window.GDKBX ? window.GDKBX.yogaCitesHTML(y.name) : '');"),
        ("mount point for the library / nakshatra panel",
         '<div id="kbsec"></div></section>',
         '<div id="kbsec"></div><div id="kbExtSec"></div></section>'),
        ("render the panel together with the knowledge UI",
         "    stEl.textContent = `${st.total} ${w.r} · ${st.cited} ${w.c} · ${st.named} ${w.n} · ${st.chapters} ${w.ch}`;\n  }\n}",
         "    stEl.textContent = `${st.total} ${w.r} · ${st.cited} ${w.c} · ${st.named} ${w.n} · ${st.chapters} ${w.ch}`;\n  }\n"
         "  if (window.GDKBX) window.GDKBX.renderPanel();\n}"),
        # ---- 0002: yoga timeline, chart evidence, prediction journal (GDYT) ----
        ("yoga timeline above the detected yogas; encyclopedia panel = automatic detection (GDYE), old panel as fallback",
         "$('yogas').innerHTML = core + encyclopediaYogaPanel(ch);",
         "$('yogas').innerHTML = ((window.GDYE && window.GDYE.panelHTML(ch, ref, encyclopediaYogaScan)) || encyclopediaYogaPanel(ch))"
         " + '<h3 style=\"margin:18px 0 8px\">Core yogas (the app\u2019s own coded rules)</h3>'"
         " + (window.GDYT ? window.GDYT.timelineHTML(ch, ref) : '') + core;"
         " if (window.GDYT) window.GDYT.bindTimeline(); if (window.GDYE) window.GDYE.bind();"),
        # ---- 0003: encyclopedia yoga engine (GDYE) replaces the Yoga Library page ----
        ("core-yoga note points to the new encyclopedia detection",
         "This is separate from the encyclopedia scan below, which checks supported formation patterns from 995 source headings and ranges. Only explicitly coded patterns are auto-evaluated; unsupported patterns are not guessed.",
         "This is separate from the automatic encyclopedia detection below, which tests every machine-readable formation printed in The Complete Encyclopedia of Astrological Yogas; formations that cannot be read exactly are listed, not guessed."),
        ("Yoga Library removed from the section navigation (user request; data and painter kept)",
         "['s-calib', 'Calibration', null], ['s-yogas-lib', 'Yoga library', null], ",
         "['s-calib', 'Calibration', null], ['s-yogas', 'Encyclopedia yogas', null], "),
        ("Yoga Library removed from the page map (user request)",
         "        { id: 's-yogas-lib', label: 'Classical Yoga Reference Library', subs: [] },\n",
         ""),
        ("Yoga Library section marked removed (hidden; markup kept so --revert is trivial)",
         '<section data-tab="predictions" id="s-yogas-lib">',
         '<section data-tab="predictions" id="s-yogas-lib" hidden data-gd-removed="yoga-library: replaced by automatic encyclopedia detection in Detected Yogas">'),
        ("Yoga Library listed in the app's own hidden-section list (no chip, no route)",
         "window.MF_HIDDEN_SECTIONS = [];",
         "window.MF_HIDDEN_SECTIONS = ['s-yogas-lib'];   /* Yoga Library removed at the user's request (GDYE) */"),
        # ---- 0004: encyclopedia yogas shown wherever the app lists yogas ----
        ("summary page: encyclopedia yogas under 'Notable combinations'",
         "<div class=\"chips\">${ym || '<span class=\"hint\">None detected</span>'}</div></div>",
         "<div class=\"chips\">${ym || '<span class=\"hint\">None detected</span>'}</div></div>\n"
         "    ${window.GDYE ? window.GDYE.summaryHTML(ch, ref) : ''}"),
        ("dashboard: encyclopedia yoga count chip",
         "${chip(( 'Yogas' ), String(yogasGood.length), yogasGood.slice(0,3).map(y=>y.name).join(', '))}",
         "${chip(( 'Yogas' ), String(yogasGood.length), yogasGood.slice(0,3).map(y=>y.name).join(', '))}\n"
         "      ${(() => { const e = window.GDYE && window.GDYE.chipInfo(ch, nowMs); return e ? chip(e[0], e[1], esc(e[2])) : ''; })()}"),
        ("text report: encyclopedia yogas section",
         "hr('Yogas and doshas'); ch.yogas.forEach(y => L.push(`- ${y.name}: ${y.why}`));",
         "hr('Yogas and doshas'); ch.yogas.forEach(y => L.push(`- ${y.name}: ${y.why}`));\n"
         "  if (window.GDYE) { hr('Encyclopedia yogas (automatic detection)'); window.GDYE.reportLines(ch, typeof ref !== 'undefined' ? ref : Date.now()).forEach(x => L.push(x)); }"),
        ("stop repainting the hidden Yoga Library on every tick",
         "      if (typeof yogasLibUI === 'function') yogasLibUI();\n      if (typeof renderTransitStatic",
         "      /* Yoga Library page removed (GDYE) - painter kept for GDesk.yogasLibUI */\n      if (typeof renderTransitStatic"),
        ("mount point for chart evidence + journal in the Ask tab",
         '<div id="ask"></div></section>',
         '<div id="ask"></div></section>\n  <section data-tab="ask" id="s-gdevidence"><div class="head"><h2>What the books say about this chart</h2>'
         '<p>Verses whose stated placements are true for this chart, the detected yogas linked to a life area, and a prediction '
         'journal. Rule-based and cited; no probabilities.</p></div><div id="gdEvidence"></div></section>'),
        ("render chart evidence with the Ask tab",
         "  const clr = $('askClear'); if (clr) clr.addEventListener('click', () => { askTurns = []; renderAskUI(); });",
         "  if (window.GDYT) window.GDYT.renderEvidence(ch, ref);\n"
         "  const clr = $('askClear'); if (clr) clr.addEventListener('click', () => { askTurns = []; renderAskUI(); });"),
        ("evidence follows the life area of the last question",
         "const res = window.Jy.ask.ask(ch, q, ref);",
         "const res = window.Jy.ask.ask(ch, q, ref); if (window.GDYT && res && res.areaKey) window.GDYT.setArea(res.areaKey);"),
    ]


def main():
    orig_b = ORIG.read_bytes()
    if sha1(orig_b) != ORIG_SHA1:
        sys.exit(f"backup {ORIG} does not match the recorded sha1 - refusing to build")
    if "--revert" in sys.argv:
        shutil.copyfile(ORIG, OUT)
        print("restored", OUT, "from pristine backup")
        return
    html = orig_b.decode("utf-8")
    ext = json.load(open(WORK / "build" / "kb_ext.json", encoding="utf-8"))
    payload = b64gz(compact_ext(ext))
    module_js = MODULE.read_text("utf-8")
    yt_js = MODULE_YT.read_text("utf-8")
    ye_js = MODULE_YE.read_text("utf-8")
    yrules = json.load(open(YOGA_RULES, encoding="utf-8"))
    ye_json = json.dumps(yrules, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    applied = []
    for desc, old, new in patches(module_js, payload, yt_js, ye_js, ye_json):
        n = html.count(old)
        if n != 1:
            sys.exit(f"anchor for '{desc}' matched {n} times (expected 1) - nothing written")
        html = html.replace(old, new)
        applied.append({"patch": desc, "anchor_sha1": sha1(old.encode())[:12], "anchor_preview": old[:90]})
    out_b = html.encode("utf-8")
    OUT.write_bytes(out_b)
    lib = json.load(open(WORK / "build" / "library.json", encoding="utf-8"))
    lib_b64 = b64gz(lib)
    LIB_OUT.write_text("/* MyFuture reference library (extracted passages, personal use). Keep next to MyFuture1.htm. */\n"
                       "window.GD_LIBRARY_GZ = \"" + lib_b64 + "\";\n", "utf-8")
    rec = {"id": "0001_kb_ext", "applied": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "base_file": "MyFuture1.htm (user upload)", "base_sha1": ORIG_SHA1, "result_sha1": sha1(out_b),
           "base_bytes": len(orig_b), "result_bytes": len(out_b), "ext_payload_b64_bytes": len(payload),
           "ext_version": ext["version"], "ext_rules": ext["ruleCount"], "base_rules": ext["baseRuleCount"],
           "library_file_bytes": LIB_OUT.stat().st_size,
           "modules": {"kb_ext_module.js": sha1(module_js.encode())[:12], "yoga_timeline_module.js": sha1(yt_js.encode())[:12],
                       "yoga_encyclopedia_module.js": sha1(ye_js.encode())[:12]},
           "yoga_encyclopedia_rules": len(yrules["rules"]), "yoga_encyclopedia_payload_bytes": len(ye_json.encode()),
           "includes": ["0001 knowledge-base extension (GDKBX)", "0002 yoga timeline, chart evidence, prediction journal (GDYT)",
                        "0003 encyclopedia yoga engine (GDYE); Yoga Library page removed from navigation",
                        "0004 encyclopedia yogas on the summary, dashboard, text report and predictions chip bar; panel moved to the top of Yogas"],
           "patches": applied,
           "rollback": "python knowledge-base/pipeline/integrate_app.py --revert  (or use the untouched original upload)"}
    dump_json(MIG / "0001_kb_ext.json", rec)
    print(json.dumps({k: v for k, v in rec.items() if k != "patches"}, indent=1))


if __name__ == "__main__":
    main()
