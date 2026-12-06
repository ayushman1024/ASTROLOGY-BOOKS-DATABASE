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
MODULE_PD = KB / "app-integration" / "planet_delivery_module.js"
PD_DATA = WORK / "build" / "planet_delivery.json"
MODULE_WR = KB / "app-integration" / "web_rules_module.js"
WR_DATA = DATA / "web_rules" / "web_rules.json"
MODULE_WB = KB / "app-integration" / "web_bulk_module.js"
WB_DATA = DATA / "web_rules_bulk" / "web_bulk_data.js"
MODULE_RK = KB / "app-integration" / "rank_module.js"
MODULE_PERF = KB / "app-integration" / "perf_module.js"
RK_DATA = DATA / "reference" / "ranking_reference.json"
YOGA_RULES = WORK / "build" / "yoga_rules.json"
ORIG_SHA1 = "f3a9fd4c77c376c60ec7419a832cc203c76e8ff3"
MIG = DATA / "migrations"
MIG.mkdir(parents=True, exist_ok=True)

PER_SOURCE = ("sourceGrantha", "sourceGranthaDevanagari", "sourceAuthor", "translator", "edition", "sourcePath",
              "copyright", "verificationNote", "sourceUrl")
KEEP_EMPTY = {"planets", "houses", "topics"}


def sha1(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def gz_bytes(raw: bytes) -> bytes:
    """gzip, reproducible (mtime 0). 0009: with the optional 'zopfli' package the same gzip format is
    written about 6 % smaller (any gzip reader - browser DecompressionStream, tiny-inflate - reads it)."""
    try:
        import zopfli.gzip
        return zopfli.gzip.compress(raw, numiterations=5)
    except ImportError:
        return gzip.compress(raw, 9, mtime=0)


def b64gz(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(gz_bytes(raw)).decode("ascii")


def gz_text(text: str) -> str:
    """gzip (mtime 0, so the build stays reproducible) + base64 of a data block (migration 0009)."""
    return base64.b64encode(gz_bytes(text.encode("utf-8"))).decode("ascii")


def data_block(block_id: str, text: str, kind: str, compress: bool) -> str:
    """A data block of the extension. kind 'json' (read with JSON.parse) or 'js' (run as a script).
    With compress (0009, default) the text is stored gzip+base64 and decoded on first use by GDZ."""
    if compress:
        return ('<script type="application/x-gzip-b64" id="%s" data-kind="%s">' % (block_id, kind)) + gz_text(text) + '</script>'
    if kind == "json":
        return '<script type="application/json" id="%s">' % block_id + text + '</script>'
    return '<script id="%s">\n' % block_id + text + '\n</script>'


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


def patches(module_js, payload_b64, yt_js, ye_js="", ye_json="", pd_js="", pd_json="", wr_js="", wr_json="", wb_js="", wb_data_js="", rk_js="", rk_json="", rk_vit=None, perf_js=""):
    cz = bool(perf_js)   # 0009: compressed data blocks + deferred optional panels (GDZ)
    ins = (('\n<script id="gd-perf-module">\n' + perf_js + '\n</script>' if cz else '') +
           '\n<script id="gd-kb-ext-payload">window.GD_KB_EXT_GZ = "' + payload_b64 + '";</script>\n'
           '<script id="gd-kb-ext-module">\n' + module_js + '\n</script>\n'
           '<script id="gd-yoga-timeline-module">\n' + yt_js + '\n</script>')
    if ye_js:
        ins += ('\n' + data_block("gd-yoga-enc-data", ye_json, "json", cz) + '\n'
                '<script id="gd-yoga-enc-module">\n' + ye_js + '\n</script>\n'
                '<style id="gd-yoga-lib-removed">#s-yogas-lib{display:none!important}</style>')
    if pd_js:
        ins += ('\n' + data_block("gd-planet-delivery-data", pd_json, "json", cz) + '\n'
                '<script id="gd-planet-delivery-module">\n' + pd_js + '\n</script>')
    if wr_js:
        ins += ('\n' + data_block("gd-web-rules-data", wr_json, "json", cz) + '\n'
                '<script id="gd-web-rules-module">\n' + wr_js + '\n</script>')
    if wb_js:
        ins += ('\n' + data_block("gd-web-bulk-data", wb_data_js, "js", cz) + '\n'
                '<script id="gd-web-bulk-module">\n' + wb_js + '\n</script>')
    if rk_js:
        ins += ('\n' + data_block("gd-rank-data", rk_json, "json", cz) + '\n'
                '<script id="gd-rank-module">\n' + rk_js + '\n</script>')
    if cz:
        # the optional, heavy panels are drawn when the browser is idle, after the app's own panels
        ins += ('\n<script id="gd-perf-defer">\n(function (G) { if (!G) return;\n'
                "  G.deferRender(window.GDWB, 'Loading the web rule library…');\n"
                "  G.deferRender(window.GDWR, 'Loading the web-sourced rules…');\n"
                "  G.deferRender(window.GDPD, 'Loading planet delivery…');\n"
                '})(window.GDZ);\n</script>')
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
        # ---- 0005: planet delivery (GDPD): avasthas incl. Shayanadi, what each graha gives, protection/delay/denial ----
        ("planet delivery section in the Strength tab, after Deeptadi",
         '<div id="deepta"></div></section>',
         '<div id="deepta"></div></section>\n  <section data-tab="strength" id="s-grahaphala"><div class="head"><h2>Planet delivery \u2014 what each graha gives</h2>'
         '<p>All avastha schemes of BPHS ch. 45 (Baladi, Jagradadi, Deeptadi, Lajjitadi, Shayanadi with sub-state), the verse for each '
         'planet\u2019s state, result grades, cited protection / rescue / delay / denial rules and dasha timing.</p></div><div id="gdPlanetDelivery"></div></section>'),
        ("render planet delivery together with the Deeptadi avasthas",
         "function renderDeepta() {\n  const el = $('deepta'); if (!el || !ch) return;",
         "function renderDeepta() {\n  const el = $('deepta'); if (!el || !ch) return;\n"
         "  if (window.GDPD) { try { window.GDPD.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDPD', e); } }"),
        ("page map / report builder: planet delivery section",
         "        { id: 's-deepta', label: 'Deeptadi Avasthas', subs: [] }\n",
         "        { id: 's-deepta', label: 'Deeptadi Avasthas', subs: [] },\n"
         "        { id: 's-grahaphala', label: 'Planet Delivery (Shayanadi & all avasthas, protection, delay, denial)', subs: [] }\n"),
        ("summary page: planet delivery signals under the encyclopedia yogas",
         "    ${window.GDYE ? window.GDYE.summaryHTML(ch, ref) : ''}",
         "    ${window.GDYE ? window.GDYE.summaryHTML(ch, ref) : ''}\n    ${window.GDPD ? window.GDPD.summaryHTML(ch, typeof ref !== 'undefined' ? ref : Date.now()) : ''}"),
        ("text report: planet delivery section",
         "window.GDYE.reportLines(ch, typeof ref !== 'undefined' ? ref : Date.now()).forEach(x => L.push(x)); }",
         "window.GDYE.reportLines(ch, typeof ref !== 'undefined' ? ref : Date.now()).forEach(x => L.push(x)); }\n"
         "  if (window.GDPD) { hr('Planet delivery (BPHS ch. 45 avasthas)'); window.GDPD.reportLines(ch, typeof ref !== 'undefined' ? ref : Date.now()).forEach(x => L.push(x)); }"),
    ] + (patches_0006() if wr_js else []) + (patches_0007() if wb_js else []) + (patches_0008(rk_vit) if rk_js else [])


def patches_0007():
    """0007: web rule library (GDWB) - the bulk rules from open-source databases, a section right after the web-sourced rules."""
    REF = "typeof ref !== 'undefined' ? ref : Date.now()"
    return [
        ("web rule library section after the web-sourced rules",
         '<div id="gdWebRules"></div></section>',
         '<div id="gdWebRules"></div></section>\n  <section data-tab="predictions" id="s-webbulk"><div class="head"><h2>Web rule library \u2014 open-source rule databases applied to this chart</h2>'
         '<p>Thousands of classical rules published in machine-readable form by open-source Jyotish projects (saravali9, VedAstro, VedicJyotish, PyJHora, NakshatraVerse, '
         'astro-skill, ndastro). Each rule that applies shows its reference (book, repository file and licence), strength, cancellations and delivery timeframe. Search and filter below.</p></div>'
         '<div id="gdWebBulk"></div></section>'),
        ("render the web rule library together with the yogas",
         "  if (window.GDWR) { try { window.GDWR.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDWR', e); } }\n",
         "  if (window.GDWR) { try { window.GDWR.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDWR', e); } }\n"
         "  if (window.GDWB) { try { window.GDWB.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDWB', e); } }\n"),
        ("page map / report builder: web rule library section",
         "        { id: 's-webrules', label: 'Web-sourced Rules (reference, strength, cancellations, timing)', subs: [] },\n",
         "        { id: 's-webrules', label: 'Web-sourced Rules (reference, strength, cancellations, timing)', subs: [] },\n"
         "        { id: 's-webbulk', label: 'Web Rule Library (4,000+ open-source rules applied)', subs: [] },\n"),
        ("predictions chip bar: web rule library chip",
         "['s-webrules', 'Web-sourced rules', null], ",
         "['s-webrules', 'Web-sourced rules', null], ['s-webbulk', 'Web rule library', null], "),
        ("summary page: web rule library after the web-sourced rules",
         "    ${window.GDWR ? window.GDWR.summaryHTML(ch, " + REF + ") : ''}",
         "    ${window.GDWR ? window.GDWR.summaryHTML(ch, " + REF + ") : ''}\n    ${window.GDWB ? window.GDWB.summaryHTML(ch, " + REF + ") : ''}"),
        ("text report: web rule library section",
         "window.GDWR.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }",
         "window.GDWR.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }\n"
         "  if (window.GDWB) { hr('Web rule library (open-source rule databases)'); window.GDWB.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }"),
    ]


def patches_0008(vit):
    """0008: chart rankings (GDRK) against a 100,000-chart reference sample - vitality percentile, purusharthas, houses, a ranking line under every yoga."""
    REF = "typeof ref !== 'undefined' ? ref : Date.now()"
    n = sum(vit["c"])
    refh = json.dumps({"lo": vit["lo"], "n": n, "c": vit["c"]}, separators=(",", ":"))
    N = f"{n:,}"
    return [
        ("vitality percentile reads the 100,000-chart distribution (REFQ kept for comparison)",
         "function percentile(v) {\n  if (!REFQ.length) return 50;",
         "/* GDRK (migration 0008): " + N + "-chart reference built by knowledge-base/pipeline/reference_sample.mjs with the\n"
         "   same generator and seed as GD_buildReference(), scored by the current code. REFQ above was frozen from an\n"
         "   earlier version of the scoring code; it is kept unchanged as the fallback. Counts per 0.1 bin from lo/10. */\n"
         "const REFH = " + refh + ";\n"
         "function percentile(v) {\n"
         "  if (REFH && REFH.n) { const k = Math.floor(v * 10 + 1e-9) - REFH.lo; let s = 0; for (let i = 0; i <= Math.min(k, REFH.c.length - 1); i++) s += REFH.c[i]; return Math.max(0, Math.min(100, Math.round(s / REFH.n * 100))); }\n"
         "  if (!REFQ.length) return 50;"),
        ("vitality card: sample size in the headline",
         "of 3,000 randomly generated charts (1900 to 2020, Indian latitudes) scored by this same code.",
         "of " + N + " randomly generated charts (1900 to 2020, Indian latitudes) scored by this same code."),
        ("vitality card: sample size in the explanation",
         "The percentile is against 3,000 charts scored by this same code",
         "The percentile is against " + N + " charts scored by this same code"),
        ("overview: purushartha ranking card under the vitality card",
         "It is not a ranking of people.\"}</p></div>`;",
         "It is not a ranking of people.\"}</p></div>`;\n  if (window.GDRK) { try { h += window.GDRK.overviewHTML(ch); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDRK', e); } }"),
        ("rankings section before Yogas and doshas",
         '<section data-tab="predictions" id="s-yogas">',
         '<section data-tab="predictions" id="s-rank"><div class="head"><h2>Rankings \u2014 this chart against ' + N + ' charts</h2>'
         '<p>Chart vitality, the four purusharthas (Dharma, Artha, Kama, Moksha) and all twelve houses, each as a percentile of ' + N + ' random charts built and scored by this same code: where the chart is winning and where it is weaker.</p></div>'
         '<div id="gdRank"></div></section>\n  <section data-tab="predictions" id="s-yogas">'),
        ("render the rankings together with the yogas",
         "  if (window.GDWB) { try { window.GDWB.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDWB', e); } }\n",
         "  if (window.GDWB) { try { window.GDWB.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDWB', e); } }\n"
         "  if (window.GDRK) { try { window.GDRK.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDRK', e); } }\n"),
        ("yoga ranking summary at the top of Yogas and doshas",
         "$('yogas').innerHTML = ((window.GDYE",
         "$('yogas').innerHTML = (window.GDRK ? window.GDRK.yogaSummaryHTML(ch, ref) : '') + ((window.GDYE"),
        ("ranking line under every core yoga with a strength %",
         '<div class="eff">${esc(y.effect)}</div>${bar}${why}${timing}${meta}</div>`;',
         '<div class="eff">${esc(y.effect)}</div>${bar}${window.GDRK ? window.GDRK.coreLine(y) : \'\'}${why}${timing}${meta}</div>`;'),
        ("ranking line under every pattern yoga",
         "so no strength percentage or period is given.</div>${meta}</div>`;",
         "so no strength percentage or period is given.</div>${window.GDRK ? window.GDRK.coreLine(y) : ''}${meta}</div>`;"),
        ("ranking line in every Yoga Phala deep-reading card",
         '<div class="in" style="padding:10px;display:grid;gap:8px">${r.sections.map(secHTML).join(\'\')}</div></details>`',
         '<div class="in" style="padding:10px;display:grid;gap:8px">${window.GDRK ? window.GDRK.coreLine(r.y) : \'\'}${r.sections.map(secHTML).join(\'\')}</div></details>`'),
        ("page map / report builder: rankings section",
         "        { id: 's-yogas', label: 'Detected Yogas & Doshas', subs: [] },\n",
         "        { id: 's-rank', label: 'Rankings (vitality, purusharthas, houses vs " + N + " charts)', subs: [] },\n"
         "        { id: 's-yogas', label: 'Detected Yogas & Doshas', subs: [] },\n"),
        ("predictions chip bar: rankings chip",
         "['s-yogas', 'Encyclopedia yogas', null], ",
         "['s-rank', 'Rankings', null], ['s-yogas', 'Encyclopedia yogas', null], "),
        ("summary page: purushartha ranking",
         "    ${window.GDWB ? window.GDWB.summaryHTML(ch, " + REF + ") : ''}",
         "    ${window.GDWB ? window.GDWB.summaryHTML(ch, " + REF + ") : ''}\n    ${window.GDRK ? window.GDRK.summaryHTML(ch) : ''}"),
        ("text report: rankings section",
         "window.GDWB.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }",
         "window.GDWB.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }\n"
         "  if (window.GDRK) { hr('Rankings against " + N + " charts'); window.GDRK.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }"),
    ]


def patches_0006():
    """0006: web-sourced rules (GDWR) - a separate section in the Predictions tab, right after the yogas."""
    REF = "typeof ref !== 'undefined' ? ref : Date.now()"
    return [
        ("web-sourced rules section in the Predictions tab, after Yogas and doshas",
         '<div id="yogas"></div></section>',
         '<div id="yogas"></div></section>\n  <section data-tab="predictions" id="s-webrules"><div class="head"><h2>Web-sourced rules \u2014 applied to this chart</h2>'
         '<p>Rules collected from astrology websites, social-media posts and shared documents. Each result shows the rule reference (source and quoted excerpt), '
         'strength, every cancellation condition and the delivery timeframe. Kept separate from the book-based yogas; conflicting views are shown side by side.</p></div>'
         '<div id="gdWebRules"></div></section>'),
        ("render web-sourced rules together with the yogas",
         "function renderYogas() {\n  const cats = {};",
         "function renderYogas() {\n"
         "  if (window.GDWR) { try { window.GDWR.render(ch, Date.now()); } catch (e) { if (window.GDDiag) window.GDDiag.note('GDWR', e); } }\n"
         "  const cats = {};"),
        ("page map / report builder: web-sourced rules section",
         "        { id: 's-yogas', label: 'Detected Yogas & Doshas', subs: [] },\n",
         "        { id: 's-yogas', label: 'Detected Yogas & Doshas', subs: [] },\n"
         "        { id: 's-webrules', label: 'Web-sourced Rules (reference, strength, cancellations, timing)', subs: [] },\n"),
        ("predictions chip bar: web-sourced rules chip",
         "['s-yogas', 'Encyclopedia yogas', null], ",
         "['s-yogas', 'Encyclopedia yogas', null], ['s-webrules', 'Web-sourced rules', null], "),
        ("summary page: web-sourced rules after planet delivery",
         "    ${window.GDPD ? window.GDPD.summaryHTML(ch, " + REF + ") : ''}",
         "    ${window.GDPD ? window.GDPD.summaryHTML(ch, " + REF + ") : ''}\n    ${window.GDWR ? window.GDWR.summaryHTML(ch, " + REF + ") : ''}"),
        ("text report: web-sourced rules section",
         "window.GDPD.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }",
         "window.GDPD.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }\n"
         "  if (window.GDWR) { hr('Web-sourced rules (cited, applied to this chart)'); window.GDWR.reportLines(ch, " + REF + ").forEach(x => L.push(x)); }"),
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
    pd_js = MODULE_PD.read_text("utf-8")
    pd_json = json.dumps(json.load(open(PD_DATA, encoding="utf-8")), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    wr_js = MODULE_WR.read_text("utf-8")
    wr_data = json.load(open(WR_DATA, encoding="utf-8"))
    wr_json = json.dumps(wr_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    wb_js = MODULE_WB.read_text("utf-8")
    wb_data_js = WB_DATA.read_text("utf-8").replace("</", "<\\/")
    wb_stats = json.load(open(DATA / "web_rules_bulk" / "web_bulk_stats.json", encoding="utf-8"))
    rk_js = MODULE_RK.read_text("utf-8") if RK_DATA.exists() else ""
    rk_data = json.load(open(RK_DATA, encoding="utf-8")) if RK_DATA.exists() else None
    rk_json = json.dumps(rk_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") if rk_data else ""
    perf_js = "" if "--no-compress" in sys.argv else MODULE_PERF.read_text("utf-8")
    applied = []
    for desc, old, new in patches(module_js, payload, yt_js, ye_js, ye_json, pd_js, pd_json, wr_js, wr_json, wb_js, wb_data_js,
                                  rk_js, rk_json, rk_data["vitality"] if rk_data else None, perf_js):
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
                       "yoga_encyclopedia_module.js": sha1(ye_js.encode())[:12],
                       "planet_delivery_module.js": sha1(pd_js.encode())[:12],
                       "web_rules_module.js": sha1(wr_js.encode())[:12],
                       "web_bulk_module.js": sha1(wb_js.encode())[:12],
                       "rank_module.js": sha1(rk_js.encode())[:12] if rk_js else None,
                       "perf_module.js": sha1(perf_js.encode())[:12] if perf_js else None},
           "compressed_data_blocks": bool(perf_js),
           "ranking_reference": ({"charts": rk_data["n"], "failed": rk_data["failed"], "payload_bytes": len(rk_json.encode()),
                                  "check_first_3000": rk_data["check_first_3000"]} if rk_data else None),
           "web_bulk_payload_bytes": len(wb_data_js.encode()), "web_bulk_payload_sha1": sha1(WB_DATA.read_bytes())[:12],
           "web_bulk": {k: wb_stats[k] for k in ("rules_total", "distinct_natal_conditions", "by_source", "by_kind", "merged_copies_total", "not_encoded_total")},
           "planet_delivery_payload_bytes": len(pd_json.encode()),
           "web_rules_payload_bytes": len(wr_json.encode()), "web_rules": wr_data["stats"],
           "yoga_encyclopedia_rules": len(yrules["rules"]), "yoga_encyclopedia_payload_bytes": len(ye_json.encode()),
           "includes": ["0001 knowledge-base extension (GDKBX)", "0002 yoga timeline, chart evidence, prediction journal (GDYT)",
                        "0003 encyclopedia yoga engine (GDYE); Yoga Library page removed from navigation",
                        "0004 encyclopedia yogas on the summary, dashboard, text report and predictions chip bar; panel moved to the top of Yogas",
                        "0005 planet delivery (GDPD): Shayanadi + all BPHS ch. 45 avasthas, per-planet verse effects, protection / rescue / delay / denial rules, dasha timing",
                        "0006 web-sourced rules (GDWR): 22 cited practitioner rules from websites / social media / shared documents, applied to the chart with rule reference, strength, cancellations and delivery timeframes, in a separate Predictions section",
                        "0007 web rule library (GDWB): 4,000+ rules from open-source Jyotish rule databases (saravali9, VedAstro, VedicJyotish, PyJHora, NakshatraVerse, astro-skill, ndastro) evaluated on the chart with reference, strength, cancellations and delivery timeframe; separate Predictions section after the web-sourced rules",
                        "0008 chart rankings (GDRK): 100,000-chart reference sample; vitality percentile, purushartha and house rankings, a ranking line under every yoga card"]
                       + (["0009 size and speed (GDZ): data blocks stored gzip+base64 and decoded on first use; web rule library, web rules and planet delivery drawn when the browser is idle; faster KB search (cached folds, memoised entity matches)"] if perf_js else []),
           "patches": applied,
           "rollback": "python knowledge-base/pipeline/integrate_app.py --revert  (or use the untouched original upload)"}
    dump_json(MIG / "0001_kb_ext.json", rec)
    print(json.dumps({k: v for k, v in rec.items() if k != "patches"}, indent=1))


if __name__ == "__main__":
    main()
