"""Build report/report.pdf from report/report.md.

Fills the <!-- RESULTS:... --> markers from results/test_results.json (the
file written by the Colab notebook), the <!-- INCLUDE:... --> markers from the
project files, converts the Markdown to HTML and prints it to PDF with
Microsoft Edge (or Chrome) in headless mode.

Usage:
  python report/build_report.py                      # uses results/test_results.json if present
  python report/build_report.py --results other.json
  python report/build_report.py --html-only          # writes report/report.html only

Without real results (no file, or a file from the offline "reference" mode)
the test sections show a yellow placeholder box instead.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "chatbot"))
import graphrag  # noqa: E402  (for the prompts of Appendix A4)
from test_questions import load_results  # noqa: E402

# v1 and v2 were run in Colab on 6 Dec 2026, v3 in a second run (the notebook writes test_results_v3.json)
DEFAULT_RESULTS = [str(ROOT / "results" / "test_results.json"), str(ROOT / "results" / "test_results_v3.json")]

REPRESENTATIVE = [(6, "explicit relationships"), (4, "inferred relationship"),
                  (3, "explicit + inferred relationships")]
PLACEHOLDER = ('<div class="todo-box">Test results not available yet: run '
               '<code>chatbot/GraphRAG_chatbot.ipynb</code> in Colab, save <code>test_results.json</code> '
               'into <code>results/</code> and run <code>python report/build_report.py</code> again.</div>')

CSS = """
@page { size: A4; margin: 15mm 16mm 15mm 16mm;
        @bottom-center { content: counter(page); font: 8pt 'Segoe UI', Arial, sans-serif; color: #666; } }
body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 9.3pt; line-height: 1.3; color: #191919; }
h1 { font-size: 14.5pt; margin: 0 0 4pt 0; color: #1b4f91; }
h2 { page-break-after: avoid; font-size: 11.5pt; color: #1b4f91; margin: 10pt 0 4pt 0; border-bottom: 1px solid #d6e2f2; padding-bottom: 2pt; }
h3 { font-size: 10pt; margin: 8pt 0 3pt 0; }
p { margin: 3pt 0 5pt 0; text-align: justify; }
ul, ol { margin: 2pt 0 5pt 0; padding-left: 16pt; } li { margin: 1.5pt 0; }
code { font-family: Consolas, 'Cascadia Mono', monospace; font-size: 8.4pt; background: #f4f6f8; padding: 0 2px; border-radius: 2px; }
pre { background: #f4f6f8; border-left: 3px solid #257de0; padding: 4pt 7pt; margin: 4pt 0 6pt 0;
      white-space: pre-wrap; word-break: break-word; font-size: 8pt; line-height: 1.3; }
pre code { background: none; padding: 0; font-size: 8pt; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 7pt 0; font-size: 8.4pt; page-break-inside: auto; }
th { background: #eef4fc; text-align: left; }
th, td { border: 1px solid #d0d7de; padding: 2pt 4pt; vertical-align: top; }
tr { page-break-inside: avoid; }
img { max-width: 90%; display: block; margin: 4pt auto 0 auto; }
img[src$="before_after.png"] { max-width: 72%; } img[src$="pipeline.png"] { max-width: 72%; }
.caption { font-size: 8.3pt; color: #555; text-align: center; margin: 1pt 0 7pt 0; }
.title-block { border-bottom: 2px solid #1b4f91; margin-bottom: 8pt; padding-bottom: 5pt; }
.subtitle { font-size: 11pt; margin: 0; } .meta { font-size: 8.8pt; color: #444; margin: 2pt 0 0 0; text-align: left; }
.todo { background: #fff3bf; padding: 0 2px; }
.v-wrong { color: #b42318; font-weight: 600; } .v-incomplete { color: #9a6700; font-weight: 600; }
.todo-box { background: #fff3bf; border: 1px solid #e0b000; padding: 6pt 8pt; margin: 6pt 0; }
.test { border: 1px solid #d0d7de; border-radius: 4px; padding: 3pt 7pt; margin: 5pt 0; break-inside: avoid; }
.test p { margin: 2pt 0; } .test code.raw { font-size: 7.6pt; }
.small table { font-size: 7.4pt; } .small code { font-size: 7.2pt; }
.summary td:first-child { white-space: nowrap; }
.qtable { table-layout: fixed; margin-bottom: 1pt; } .qtable th:nth-child(1) { width: 2.5%; }
.qtable th:nth-child(2) { width: 13%; } .qtable th:nth-child(3) { width: 37%; } .qtable th:nth-child(4) { width: 15.5%; }
.qtable th, .qtable td { padding: 1.5pt 3pt; } .qtable th:nth-child(n+5), .qtable td:nth-child(n+5) { text-align: center; }
.qtable td:nth-child(n+5) { font-size: 8.4pt; line-height: 1.1; } .qtable .v-correct { color: #1a7f37; }
.legend { font-size: 7.4pt; color: #444; margin: 0 0 6pt 0; }
.page-break { page-break-before: always; }
@page wide { size: A4 landscape; margin: 12mm 12mm 14mm 12mm; }
.landscape { page: wide; }
.landscape table { table-layout: fixed; }
.landscape th:nth-child(1), .landscape th:nth-child(2), .landscape th:nth-child(6) { width: 3.2%; }
.landscape th:nth-child(3) { width: 7%; } .landscape th:nth-child(4) { width: 11%; }
.landscape th:nth-child(5) { width: 26%; } .landscape th:nth-child(7) { width: 16%; }
.landscape th:nth-child(8) { width: 21%; } .landscape th:nth-child(9) { width: 5.5%; } .landscape th:nth-child(10) { width: 7.5%; }
.landscape td { word-break: break-word; } .landscape td:last-child { word-break: normal; }
.draft { position: fixed; top: 40%; left: 5%; font-size: 60pt; color: rgba(220, 0, 0, 0.12); transform: rotate(-30deg); }
"""


def esc(text):
    return html.escape(str(text))


def short_json(rows, limit):
    text = json.dumps(rows, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + " ..."


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def final_query(r):
    """The final query; 'NONE' when the v3 prompt answered that the schema cannot answer."""
    return r["cypher"] or (r["attempts"][-1]["llm_cypher"] if r["attempts"] else "")


def code_note(r):
    """The note of the code on the last attempt (v3: query refused, NONE, retry skipped), or ''."""
    return r["attempts"][-1].get("note", "") if r["attempts"] else ""


MARKS = {"correct": "✓", "incomplete": "◐", "wrong": "✗"}


def verdict_label(v):
    return {"match": "match", "partial": "partial", "miss": "miss", "manual": "manual", "check": "check"}.get(v, v)


def human(review, version, qid, key="verdicts"):
    """Our verdict (correct / incomplete / wrong) from results/manual_review.json; None without a review.
    key 'verdicts' is the main run, 'verdicts_repeat' the repeat run."""
    if review is None:
        return None
    return review.get(key, {}).get(version, {}).get(str(qid), {}).get("verdict", "correct")


def verdict_cell(review, r, key="verdicts"):
    h = human(review, r["version"], r["id"], key)
    auto = verdict_label(r["auto_check"]["verdict"])
    return auto if h is None else f'<span class="v-{h}">{h}</span>'


def verdict_mark(review, r, key="verdicts"):
    """Compact form of our verdict for the per-question table: a mark, explained by the legend below it."""
    h = human(review, r["version"], r["id"], key)
    if h is None:
        return verdict_label(r["auto_check"]["verdict"])
    return f'<span class="v-{h}" title="{h}">{MARKS[h]}</span>'


def prov_ok(r):
    return r["provenance"]["kind"] in r.get("accepted_provenance", [r["expected_provenance"]])


def summary_row(label, rs, review, key):
    checkable = [r for r in rs if r["auto_check"]["verdict"] != "manual"]
    hum = "".join(f"<td>{sum(human(review, r['version'], r['id'], key) == h for r in rs)}</td>"
                  for h in ("correct", "incomplete", "wrong")) if review else ""
    return (f"<tr><td>{label}</td>{hum}"
            f"<td>{sum(r['auto_check']['verdict'] == 'match' for r in checkable)} / {len(checkable)}</td>"
            f"<td>{sum(bool(r['error']) for r in rs)}</td>"
            f"<td>{sum(len(r['attempts']) > 1 for r in rs)}</td>"
            f"<td>{sum(any(a.get('repaired') for a in r['attempts']) for r in rs)}</td>"
            f"<td>{sum(prov_ok(r) for r in rs)} / {len(rs)}</td></tr>")


def repeat_section(data, repeat, review):
    """Appendix A6: the answers of the repeat run that are not correct or whose verdict changed."""
    by = {(r["version"], r["id"]): r for r in data["results"]}
    items = []
    for r in sorted(repeat["results"], key=lambda r: (r["id"], r["version"])):
        h2 = human(review, r["version"], r["id"], "verdicts_repeat")
        first = by.get((r["version"], r["id"]))
        h1 = human(review, r["version"], r["id"]) if first else None
        if h2 == "correct" and h1 == "correct":
            continue
        note = review.get("verdicts_repeat", {}).get(r["version"], {}).get(str(r["id"]), {}).get("note", "")
        items.append(f'<div class="test"><p><strong>[{r["version"]}] Q{r["id"]}</strong> <em>{esc(r["question"])}</em>'
                     f' - run 1: <span class="v-{h1}">{h1}</span>, repeat: <span class="v-{h2}">{h2}</span>'
                     f' (provenance {esc(r["provenance"]["kind"])})</p>'
                     f'<pre><code>{esc(final_query(r))}</code></pre>'
                     f'<p><strong>Raw result ({plural(len(r["rows"]), "row")}):</strong> '
                     f'<code>{esc(short_json(r["rows"], 160))}</code><br>'
                     f'<strong>Answer:</strong> {esc(r["answer"])}<br><em>Our note: {esc(note)}</em></p></div>')
    m = repeat["meta"]
    return (f"<p>Second Colab run of the same notebook, {esc(m.get('date'))} (UTC), prompts "
            f"{', '.join(sorted({r['version'] for r in repeat['results']}))}. All its rows are in "
            "<code>results/test_results_run2.md</code>. Below: every answer of the repeat run that is not correct, "
            "or whose verdict differs from run 1.</p>" + "\n".join(items))


def results_sections(data, review=None, repeat=None):
    meta, results = data["meta"], data["results"]
    by = {(r["version"], r["id"]): r for r in results}
    versions = sorted({r["version"] for r in results})
    latest = versions[-1]  # the final chatbot: its runs are the representative tests
    out = {}
    model = f", model <code>{esc(meta['model'])}</code>" if meta.get("model") else " (default model)"
    out["meta"] = (f"<p><em>Runs of {esc(meta.get('date'))}: provider <code>{esc(meta.get('provider'))}</code>"
                   f"{model}; {len({r['id'] for r in results})} questions. "
                   + (f"Repeat run of {', '.join(sorted({r['version'] for r in repeat['results']}))} on "
                      f"{esc(repeat['meta'].get('date'))} UTC (Appendix A6). " if repeat else "")
                   + ("Verdicts are ours (<code>results/manual_review.json</code>)." if review else "")
                   + "</em></p>")

    head = ("<th>Correct</th><th>Incomplete</th><th>Wrong</th>" if review else "")
    rows = [f"<table class=\"summary\"><tr><th>Prompt</th>{head}<th>Auto-check match</th><th>Query errors</th>"
            "<th>Retries used</th><th>Direction repaired</th><th>Provenance as expected</th></tr>"]
    rep_versions = sorted({r["version"] for r in repeat["results"]}) if repeat else []
    rep_by = {(r["version"], r["id"]): r for r in repeat["results"]} if repeat else {}
    columns = []  # (label, results by (version, id), verdict key), grouped per prompt
    for v in versions:
        columns.append((v, by, "verdicts"))
        if v in rep_versions:
            columns.append((f"{v} repeat", rep_by, "verdicts_repeat"))
    for label, src, key in columns:
        v = label.split()[0]
        rows.append(summary_row(label, [r for (ver, _), r in sorted(src.items(), key=lambda kv: kv[0][1])
                                        if ver == v], review, key))
    rows.append("</table>")
    qrows = [f"<div class=\"small\"><table class=\"qtable\"><tr><th>#</th><th>Type</th><th>Question</th><th>Provenance ({latest})</th>"
             + "".join(f"<th>{label}</th>" for label, _, _ in columns) + "</tr>"]
    for qid in sorted({r["id"] for r in results}):
        any_r = by.get((latest, qid)) or by[(versions[0], qid)]
        qrows.append(f"<tr><td>{qid}</td><td>{esc(any_r['type'])}</td><td>{esc(any_r['question'])}</td>"
                     f"<td>{esc(any_r['provenance']['kind'])}</td>"
                     + "".join(f"<td>{verdict_mark(review, src[(label.split()[0], qid)], key)}</td>"
                               if (label.split()[0], qid) in src else "<td></td>"
                               for label, src, key in columns) + "</tr>")
    qrows.append("</table></div>")
    if review:
        qrows.append(f'<p class="legend">Our verdict per answer: <span class="v-correct">{MARKS["correct"]}</span> correct, '
                     f'<span class="v-incomplete">{MARKS["incomplete"]}</span> incomplete (true, but leaves out facts '
                     f'the graph has), <span class="v-wrong">{MARKS["wrong"]}</span> wrong.</p>')
    out["summary"] = "\n".join(rows) + "\n" + "\n".join(qrows)

    tests = []
    for qid, kind in REPRESENTATIVE:
        r = by.get((latest, qid))
        if not r:
            continue
        tests.append(f'<div class="test"><p><strong>Q{qid} ({esc(r["type"])}, {kind}, prompt {latest}):</strong> '
                     f'<em>{esc(r["question"])}</em></p>'
                     f'<pre><code>{esc(final_query(r))}</code></pre>'
                     f'<p><strong>Raw result ({plural(len(r["rows"]), "row")}'
                     + (f'; {esc(code_note(r))}' if code_note(r) else '') + '):</strong> '
                     f'<code class="raw">{esc(short_json(r["rows"], 100))}</code></p>'
                     f'<p><strong>Answer:</strong> {esc(r["answer"])}<br><em>{esc(r["provenance"]["text"])}</em></p>'
                     f'</div>')
    out["representative"] = "\n".join(tests)

    items = []
    for r in results:
        problems = len(r["attempts"]) > 1 or r["error"] or r["auto_check"]["verdict"] in ("partial", "miss") \
            or any(a.get("repaired") or a.get("note") for a in r["attempts"])
        if not problems:
            continue
        steps = []
        for i, a in enumerate(r["attempts"], 1):
            outcome = f"error: {esc(a['error'][:140])}" if a["error"] else \
                esc(a.get("note") or plural(a["rows"], "row"))
            fix = " (direction of COMPANION_OF removed by the code)" if a.get("repaired") else ""
            query = a["llm_cypher"] if a.get("repaired") or not a["cypher"] else a["cypher"]
            steps.append(f"attempt {i}: <code>{esc(query)}</code>"
                         f" → {outcome}{fix}")
        ac = r["auto_check"]
        missing = f", missing {esc(', '.join(ac['missing'][:6]))}" if ac["missing"] else ""
        items.append(f"<li>[{r['version']}] Q{r['id']} <em>{esc(r['question'])}</em> - auto-check "
                     f"<strong>{ac['verdict']}</strong>{missing}<br>" + "<br>".join(steps) + "</li>")
    out["errors"] = ("<p><strong>Queries that failed, were corrected, or did not fully match the reference "
                     "in this run:</strong></p><ul>" + "\n".join(items) + "</ul>") if items else \
        "<p>In this run no query failed and every result matched its reference.</p>"

    full = ['<div class="small landscape"><table><tr><th>#</th><th>Prompt</th><th>Type</th><th>Question</th>'
            '<th>Generated Cypher (final)</th><th>Att.</th><th>Raw result</th><th>Answer</th><th>Prov.</th>'
            '<th>Check</th></tr>']
    for r in sorted(results, key=lambda r: (r["id"], r["version"])):
        full.append(f"<tr><td>{r['id']}</td><td>{r['version']}</td><td>{esc(r['type'])}</td>"
                    f"<td>{esc(r['question'])}</td><td><code>{esc(final_query(r))}</code>"
                    + (f"<br><em>{esc(code_note(r))}</em>" if code_note(r) else "") + "</td>"
                    f"<td>{len(r['attempts'])}</td><td><code>{esc(short_json(r['rows'], 170))}</code></td>"
                    f"<td>{esc(r['answer'])}</td><td>{esc(r['provenance']['kind'])}</td>"
                    f"<td>{verdict_cell(review, r)}"
                    + (f"<br>auto: {verdict_label(r['auto_check']['verdict'])}" if review else "")
                    + "</td></tr>")
    full.append("</table></div>")
    out["full_table"] = "\n".join(full)
    out["repeat"] = repeat_section(data, repeat, review or {}) if repeat else ""
    return out


def includes():
    ents = (ROOT / "text" / "entity_relationship_list.md").read_text(encoding="utf-8")
    ents = re.sub(r"^# .*\n", "", ents, count=1).replace("\n## ", "\n### ")
    # a group title right above a numbered list ("Personal ties" then "11. ..."): make it a bold line and
    # leave a blank line, or Markdown runs the title and the whole list into one paragraph
    ents = re.sub(r"^([A-Z][^\n|#]*)\n(?=\d+\. )", r"**\1**\n\n", ents, flags=re.M)
    schema = (HERE / "schema.txt").read_text(encoding="utf-8")
    ttl = (ROOT / "ontology" / "lotr_ontology.ttl").read_text(encoding="utf-8")
    prompts = "".join(f"\n**{title}**\n\n```text\n{text.strip()}\n```\n" for title, text in [
        ("Text2Cypher prompt v1 (baseline)", graphrag.T2C_V1),
        ("Text2Cypher prompt v2 (improved; {schema} and {entities} are filled from the database)", graphrag.T2C_V2),
        ("Text2Cypher prompt v3 (final; the changes from v2 are the last sentences of the relationship "
         "meanings, four rules and Examples 3-4)", graphrag.T2C_V3),
        ("Retry message appended to the prompt (v2 and v3)", graphrag.RETRY),
        ("Problem sent with the retry when a query returns no rows (v2, then v3)",
         graphrag.NO_ROWS_PROBLEM["same"] + "\n\n" + graphrag.NO_ROWS_PROBLEM["none"]),
        ("Grounded-answer prompt", graphrag.ANSWER)])
    return {"entity_list": ents, "schema": f"```text\n{schema.strip()}\n```",
            "ontology": f"```turtle\n{ttl.strip()}\n```", "prompts": prompts}


def find_browser():
    for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              shutil.which("msedge"), shutil.which("google-chrome"), shutil.which("chromium")]:
        if p and Path(p).exists():
            return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", default=DEFAULT_RESULTS,
                    help="result files of the notebook; a version in a later file replaces the same version")
    ap.add_argument("--review", default=str(ROOT / "results" / "manual_review.json"),
                    help="our verdict on each answer (correct / incomplete / wrong)")
    ap.add_argument("--repeat", default=str(ROOT / "results" / "test_results_run2.json"),
                    help="a second run of the same prompts, to show how stable the results are (Appendix A6)")
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument("--draft-with-reference", action="store_true",
                    help="layout test only: accept results of the offline reference mode, with a DRAFT mark")
    ap.add_argument("--out", default=str(HERE / "report.pdf"))
    args = ap.parse_args()

    text = (HERE / "report.md").read_text(encoding="utf-8")
    text = re.sub(r"\A<!--.*?-->\s*", "", text, flags=re.S)  # drop the header comment
    data, draft = None, False
    paths = [p for p in args.results if Path(p).exists()]
    if paths:
        data = load_results(paths)
        if "reference" in data["meta"].get("provider", ""):
            draft = args.draft_with_reference
            data = data if draft else None
    review = None
    if data and not draft and Path(args.review).exists():
        review = json.loads(Path(args.review).read_text(encoding="utf-8"))
    repeat = None
    if data and not draft and Path(args.repeat).exists():
        repeat = json.loads(Path(args.repeat).read_text(encoding="utf-8"))
    sections = results_sections(data, review, repeat) if data else {}
    for key in ["meta", "summary", "representative", "errors", "full_table", "repeat"]:
        text = text.replace(f"<!-- RESULTS:{key} -->",
                            sections.get(key, PLACEHOLDER if key in ("summary", "full_table") else ""))
    for key, value in includes().items():
        text = text.replace(f"<!-- INCLUDE:{key} -->", value)
    if data:
        m = data["meta"]
        model_text = f"Gemini ({m.get('model') or 'Colab default model'})" if m.get("provider") == "colab" \
            else f"{m.get('provider')} / {m.get('model') or 'default model'}"
    else:
        model_text = 'Gemini (<span class="todo">model name from the Colab run</span>)'
    text = text.replace("{{model_text}}", model_text)

    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    page = (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>INF 528 - Assignment 4 report"
            f"</title><style>{CSS}</style></head><body>"
            + ('<div class="draft">DRAFT - reference mode</div>' if draft else "") + body + "</body></html>")
    out_html = HERE / "report.html"
    out_html.write_text(page, encoding="utf-8")
    print(f"Wrote {out_html}")
    if args.html_only:
        return
    browser = find_browser()
    if not browser:
        sys.exit("No Edge/Chrome found: open report.html in a browser and print it to PDF.")
    out_pdf = Path(args.out).resolve()
    subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={out_pdf}", out_html.resolve().as_uri()], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    print(f"Wrote {out_pdf}")


if __name__ == "__main__":
    main()
