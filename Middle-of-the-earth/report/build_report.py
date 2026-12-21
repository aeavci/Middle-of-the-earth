"""Build report/report.pdf from report/report.md (INF 528 Final Project).

Fills <!-- RESULTS:... --> and <!-- INCLUDE:... --> markers from the final-project
outputs in results/, evaluation/, wikidata/, ontology/, and chatbot/, converts
Markdown to HTML, and prints to PDF with headless Chrome/Edge.

Usage:
  python report/build_report.py
  python report/build_report.py --html-only
"""
import argparse
import csv
import html
import json
import re
import shutil
import statistics as st
import subprocess
import tempfile
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "chatbot"))
import graphrag  # noqa: E402

# Seconds lost on failed Colab API calls (60 s timeout + 8/16/24 s backoff) in the
# original schema_pruning.json run before graphrag.py subtracted lost_seconds.
LOST = {(6, "full", 1): 68, (6, "full", 3): 228, (10, "full", 2): 228, (10, "full", 3): 68}

REPRESENTATIVE = [
    (8, "explicit, 5-step route"),
    (6, "inferred via chained rules R2 → R3"),
    (16, "external Wikidata source"),
]

CSS = """
@page { size: A4; margin: 14mm 15mm 14mm 15mm;
        @bottom-center { content: counter(page); font: 8pt 'Helvetica Neue', Arial, sans-serif; color: #56636B; } }
body { font-family: 'Helvetica Neue', 'Segoe UI', Arial, sans-serif; font-size: 9.0pt; line-height: 1.32; color: #1E1E1E; }
h1 { font-family: Georgia, serif; font-size: 14.5pt; margin: 0 0 3pt 0; color: #1F3A2E; }
h2 { font-family: Georgia, serif; page-break-after: avoid; font-size: 11.0pt; color: #1F3A2E;
     margin: 8.5pt 0 3.5pt 0; border-bottom: 1px solid #C9D6CE; padding-bottom: 1.5pt; }
h3 { font-size: 9.5pt; color: #2F5241; margin: 6pt 0 2.5pt 0; page-break-after: avoid; }
p { margin: 2.5pt 0 4.5pt 0; text-align: justify; }
ul, ol { margin: 2pt 0 4.5pt 0; padding-left: 15pt; } li { margin: 1.5pt 0; }
code { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 7.9pt; background: #EEF3EF;
       padding: 0 2.5px; border-radius: 2px; color: #1F3A2E; }
pre { background: #F4F7F5; border-left: 3px solid #4E7D5B; padding: 4pt 7pt; margin: 3.5pt 0 5pt 0;
      white-space: pre-wrap; word-break: break-word; font-size: 7.6pt; line-height: 1.28; }
pre code { background: none; padding: 0; font-size: 7.6pt; color: #1E1E1E; }
table { border-collapse: collapse; width: 100%; margin: 3.5pt 0 6pt 0; font-size: 8.1pt; page-break-inside: auto; }
th { background: #1F3A2E; color: #FFFFFF; text-align: left; font-weight: 600; }
th, td { border: 1px solid #CBD5CF; padding: 2.2pt 4.5pt; vertical-align: top; }
tbody tr:nth-child(even) td { background: #F5F8F6; }
tr { page-break-inside: avoid; }
img { max-width: 96%; display: block; margin: 4pt auto 0 auto; }
img[src$="graph_v4.png"] { max-width: 58%; }
img[src$="pipeline_v4.png"] { max-width: 94%; }
img[src$="perf_v4.png"] { max-width: 98%; }
.caption { font-size: 8.0pt; color: #56636B; text-align: center; margin: 2pt 0 6pt 0; font-style: italic; }
.title-block { border-bottom: 2px solid #1F3A2E; margin-bottom: 7pt; padding-bottom: 5pt; }
.subtitle { font-size: 10.5pt; color: #4E7D5B; margin: 0; font-style: italic; }
.meta { font-size: 8.4pt; color: #444; margin: 2.5pt 0 0 0; text-align: left; }
.kpi-row { display: flex; gap: 7pt; margin: 4pt 0 6pt 0; }
.kpi { flex: 1; background: #EEF3EF; border-top: 2.5px solid #1F3A2E; border-radius: 3px; padding: 4pt 6pt; text-align: center; }
.kpi.gold { border-top-color: #B8901C; }
.kpi .big { font-size: 11.8pt; font-weight: 700; color: #1F3A2E; line-height: 1.15; white-space: nowrap; }
.kpi .lbl { font-size: 7.4pt; color: #56636B; margin-top: 1pt; }
.test { border: 1px solid #CBD5CF; border-left: 3px solid #4E7D5B; border-radius: 3px;
        padding: 3.5pt 7pt; margin: 4pt 0; break-inside: avoid; background: #FAFDFB; }
.test p { margin: 1.5pt 0; text-align: left; }
.test pre { margin: 2.5pt 0; padding: 3pt 6pt; }
.badge { display: inline-block; padding: 0.5pt 4pt; border-radius: 2px; font-size: 7.2pt; font-weight: 700; color: #fff; }
.badge.explicit { background: #1F3A2E; }
.badge.inferred { background: #B8901C; }
.badge.wikidata { background: #5B4AA8; }
.v-correct { color: #1a7f37; font-weight: 600; }
.v-incomplete { color: #9a6700; font-weight: 600; }
.v-wrong { color: #b42318; font-weight: 600; }
.small table { font-size: 7.4pt; }
.small code { font-size: 7.0pt; }
.page-break { page-break-before: always; }
@page wide { size: A4 landscape; margin: 11mm 11mm 13mm 11mm; }
.landscape { page: wide; }
.landscape table { table-layout: fixed; font-size: 7.1pt; }
.landscape th:nth-child(1) { width: 2.8%; }
.landscape th:nth-child(2) { width: 8.0%; }
.landscape th:nth-child(3) { width: 13.0%; }
.landscape th:nth-child(4) { width: 14.5%; }
.landscape th:nth-child(5) { width: 23.0%; }
.landscape th:nth-child(6) { width: 22.5%; }
.landscape th:nth-child(7) { width: 9.2%; }
.landscape th:nth-child(8) { width: 7.0%; }
.landscape td { word-break: break-word; }
.two-col { column-count: 2; column-gap: 12pt; }
.two-col table { font-size: 7.2pt; }
.note-box { background: #FBF6E6; border: 1px solid #DFC983; border-left: 3px solid #B8901C;
            padding: 4pt 7pt; margin: 4pt 0 5pt 0; font-size: 8.3pt; }
"""


def esc(text):
    return html.escape(str(text))


def short_json(rows, limit=130):
    text = json.dumps(rows, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + " ..."


def build_eval_sections():
    data = json.loads((ROOT / "results" / "test_results_v4.json").read_text(encoding="utf-8"))
    review = json.loads((ROOT / "evaluation" / "review_v4.json").read_text(encoding="utf-8"))["verdicts"]["v4"]
    results = data["results"]
    by_id = {r["id"]: r for r in results}

    # Summary by question type
    types_order = []
    for r in results:
        if r["type"] not in types_order:
            types_order.append(r["type"])
    rows = [
        "<table><thead><tr><th>Question type</th><th>Questions</th><th>Correct</th>"
        "<th>Expected source present</th><th>Example question</th></tr></thead><tbody>"
    ]
    examples = {
        "Entity information": 1, "Relationship": 6, "Path-finding": 8,
        "Listing": 11, "Comparison": 14, "Wikidata": 16,
    }
    tot_c = tot_p = 0
    for t in types_order:
        rs = [r for r in results if r["type"] == t]
        c = sum(review[str(r["id"])]["verdict"] == "correct" for r in rs)
        p = sum(bool(r["provenance_ok"]) for r in rs)
        tot_c += c
        tot_p += p
        ex = by_id[examples[t]]["question"]
        rows.append(
            f"<tr><td><strong>{esc(t)}</strong></td><td>{len(rs)}</td>"
            f"<td><span class='v-correct'>{c} / {len(rs)}</span></td>"
            f"<td>{p} / {len(rs)}</td><td>{esc(ex)}</td></tr>"
        )
    rows.append(
        f"<tr><td><strong>Total</strong></td><td><strong>{len(results)}</strong></td>"
        f"<td><strong><span class='v-correct'>{tot_c} / {len(results)} ({100*tot_c//len(results)}%)</span></strong></td>"
        f"<td><strong>{tot_p} / {len(results)}</strong></td>"
        f"<td>Model: <code>{esc(data['meta']['model'])}</code> (Colab)</td></tr></tbody></table>"
    )

    # 3 Representative traces (Explicit, Inferred, Wikidata)
    traces = []
    for qid, tag in REPRESENTATIVE:
        r = by_id[qid]
        kind = r["provenance"]["kind"]
        badge_cls = "wikidata" if "wikidata" in kind else ("inferred" if "inferred" in kind else "explicit")
        traces.append(
            f"<div class='test'>"
            f"<p><span class='badge {badge_cls}'>{esc(kind.upper())}</span> "
            f"<strong>Q{qid} ({esc(r['type'])}, {esc(tag)}):</strong> <em>{esc(r['question'])}</em></p>"
            f"<pre><code>{esc(r['cypher'])}</code></pre>"
            f"<p><strong>Neo4j result ({len(r['rows'])} row{'s' if len(r['rows']) != 1 else ''}):</strong> "
            f"<code>{esc(short_json(r['rows'], 150))}</code><br>"
            f"<strong>Answer:</strong> {esc(r['answer'])}<br>"
            f"<em>{esc(r['provenance']['text'])}</em></p></div>"
        )

    # Appendix A: Full 16-question table (wrapper <div class="landscape"> is in report.md)
    full = [
        "<table><thead><tr><th>#</th><th>Type</th><th>Question</th>"
        "<th>Gold answer</th><th>Generated Cypher</th><th>Chatbot answer</th>"
        "<th>Provenance</th><th>Verdict</th></tr></thead><tbody>"
    ]
    for r in sorted(results, key=lambda x: x["id"]):
        v = review[str(r["id"])]["verdict"]
        ac = r["auto_check"]["verdict"]
        full.append(
            f"<tr><td>{r['id']}</td><td>{esc(r['type'])}</td><td>{esc(r['question'])}</td>"
            f"<td>{esc(r['gold_answer'])}</td><td><code>{esc(r['cypher'])}</code></td>"
            f"<td>{esc(r['answer'])}</td>"
            f"<td>{esc(r['provenance']['kind'])}<br><small>(exp: {esc(r['expected_provenance'])})</small></td>"
            f"<td><span class='v-{v}'>{esc(v)}</span><br><small>auto: {esc(ac)}</small></td></tr>"
        )
    full.append("</tbody></table>")

    return {"eval_summary": "\n".join(rows), "representative": "\n".join(traces), "full_table": "\n".join(full)}


def build_perf_sections():
    idx = json.loads((ROOT / "results" / "index_profile.json").read_text(encoding="utf-8"))
    sp = json.loads((ROOT / "results" / "schema_pruning.json").read_text(encoding="utf-8"))["runs"]

    # Summary pruning table for Section 5
    def stats_for(key):
        out = {}
        for mode in ("full", "pruned"):
            per_q = []
            for q in range(1, 17):
                rs = [r for r in sp if r["id"] == q and r["mode"] == mode]
                vals = [r[key] - (LOST.get((q, mode, r["repeat"]), 0) if key == "total_seconds" else 0) for r in rs]
                per_q.append(st.median(vals))
            out[mode] = (st.mean(per_q), st.median(per_q))
        return out

    s_tok = stats_for("schema_tokens")
    p_tok = stats_for("prompt_tokens")
    t_tok = stats_for("total_tokens")
    q_sec = stats_for("query_seconds")
    t_sec = stats_for("total_seconds")

    def pct(a, b):
        return f"{100 * (b - a) / a:+.0f}%"

    pruning_summary = f"""<table>
<thead><tr><th>Metric (16 questions × 2 modes × 3 runs = 96 runs)</th><th>Full schema</th><th>Pruned schema</th><th>Change</th></tr></thead>
<tbody>
<tr><td>Schema tokens (tiktoken estimate, mean of 16)</td><td>{s_tok['full'][0]:,.0f}</td><td>{s_tok['pruned'][0]:,.0f}</td><td><strong>{pct(s_tok['full'][0], s_tok['pruned'][0])}</strong></td></tr>
<tr><td>Text2Cypher prompt tokens (mean of 16)</td><td>{p_tok['full'][0]:,.0f}</td><td>{p_tok['pruned'][0]:,.0f}</td><td><strong>{pct(p_tok['full'][0], p_tok['pruned'][0])}</strong></td></tr>
<tr><td>Total tokens per question: query + retry + answer (mean)</td><td>{t_tok['full'][0]:,.0f}</td><td>{t_tok['pruned'][0]:,.0f}</td><td><strong>{pct(t_tok['full'][0], t_tok['pruned'][0])}</strong></td></tr>
<tr><td>Query generation time — median / mean</td><td>{q_sec['full'][1]:.1f} s / {q_sec['full'][0]:.1f} s</td><td>{q_sec['pruned'][1]:.1f} s / {q_sec['pruned'][0]:.1f} s</td><td><strong>{pct(q_sec['full'][1], q_sec['pruned'][1])}</strong> / {pct(q_sec['full'][0], q_sec['pruned'][0])}</td></tr>
<tr><td>Whole-answer time — median / timeout-adjusted mean (*)</td><td>{t_sec['full'][1]:.1f} s / {t_sec['full'][0]:.1f} s</td><td>{t_sec['pruned'][1]:.1f} s / {t_sec['pruned'][0]:.1f} s</td><td><strong>{pct(t_sec['full'][1], t_sec['pruned'][1])}</strong> / {pct(t_sec['full'][0], t_sec['pruned'][0])}</td></tr>
<tr><td>Correct answers (review of saved responses)</td><td>46 / 48 (96%)</td><td><strong>48 / 48 (100%)</strong></td><td>+2 runs</td></tr>
<tr><td>Fallback retries needed</td><td>3 / 48 (Q8 ×3)</td><td><strong>0 / 48</strong></td><td>−3 retries</td></tr>
</tbody></table>"""

    # Appendix C1: Indexing full table
    idx_rows = [
        "<div class='small'><table><thead><tr><th>Q</th><th>Type</th><th>db hits before</th>"
        "<th>db hits after</th><th>Change</th><th>PROFILE start operator (before → after)</th>"
        "<th>Median ms</th></tr></thead><tbody>"
    ]
    b16 = a16 = 0
    for q in [str(i) for i in range(1, 17)] + ["16b"]:
        r = idx[q]
        b, a = r["before"]["db_hits"], r["after"]["db_hits"]
        if q != "16b":
            b16 += b
            a16 += a
        op_b = ", ".join(r["before"]["operators"])
        op_a = ", ".join(r["after"]["operators"])
        idx_rows.append(
            f"<tr><td>{q}</td><td>{esc(r['type'])}</td><td>{b}</td><td>{a}</td>"
            f"<td>{pct(b, a)}</td><td><code>{esc(op_b)}</code> → <code>{esc(op_a)}</code></td>"
            f"<td>{r['before']['median_ms']:.1f} → {r['after']['median_ms']:.1f}</td></tr>"
        )
        if q == "16":
            idx_rows.append(
                f"<tr><td colspan='2'><strong>Subtotal: 16 test queries (Q1–Q16)</strong></td>"
                f"<td><strong>{b16:,}</strong></td><td><strong>{a16:,}</strong></td>"
                f"<td><strong>{pct(b16, a16)}</strong></td><td colspan='2'>14/16 queries switched to index seeks</td></tr>"
            )
    b17, a17 = b16 + idx["16b"]["before"]["db_hits"], a16 + idx["16b"]["after"]["db_hits"]
    idx_rows.append(
        f"<tr><td colspan='2'><strong>Total incl. synthetic unlabelled Q16b (17 rows)</strong></td>"
        f"<td><strong>{b17:,}</strong></td><td><strong>{a17:,}</strong></td>"
        f"<td><strong>{pct(b17, a17)}</strong></td><td colspan='2'>Q16b stays AllNodesScan (no label)</td></tr></tbody></table></div>"
    )

    # Appendix C2: Per-question schema pruning table
    sp_rows = [
        "<div class='small'><table><thead><tr><th>Q</th><th>Type</th><th>Schema tok (F → P)</th>"
        "<th>Prompt tok (F → P)</th><th>Total tok (F → P)</th><th>Query s (F → P)</th>"
        "<th>Total s adj. (F → P)</th><th>Correct (F / P)</th></tr></thead><tbody>"
    ]
    for q in range(1, 17):
        rf = [r for r in sp if r["id"] == q and r["mode"] == "full"]
        rp = [r for r in sp if r["id"] == q and r["mode"] == "pruned"]
        m_sf, m_sp = st.median(r["schema_tokens"] for r in rf), st.median(r["schema_tokens"] for r in rp)
        m_pf, m_pp = st.median(r["prompt_tokens"] for r in rf), st.median(r["prompt_tokens"] for r in rp)
        m_tf, m_tp = st.median(r["total_tokens"] for r in rf), st.median(r["total_tokens"] for r in rp)
        m_qf, m_qp = st.median(r["query_seconds"] for r in rf), st.median(r["query_seconds"] for r in rp)
        m_af = st.median(r["total_seconds"] - LOST.get((q, "full", r["repeat"]), 0) for r in rf)
        m_ap = st.median(r["total_seconds"] for r in rp)
        cf = sum(not (q == 10 and r["check"] != "match") for r in rf)
        cp = 3
        sp_rows.append(
            f"<tr><td>{q}</td><td>{esc(rf[0]['type'])}</td>"
            f"<td>{m_sf:.0f} → {m_sp:.0f} ({pct(m_sf, m_sp)})</td>"
            f"<td>{m_pf:.0f} → {m_pp:.0f} ({pct(m_pf, m_pp)})</td>"
            f"<td>{m_tf:.0f} → {m_tp:.0f} ({pct(m_tf, m_tp)})</td>"
            f"<td>{m_qf:.1f} → {m_qp:.1f}</td>"
            f"<td>{m_af:.1f} → {m_ap:.1f}</td>"
            f"<td>{cf}/3 / {cp}/3</td></tr>"
        )
    sp_rows.append("</tbody></table></div>")

    return {
        "pruning_summary": pruning_summary,
        "index_table": "\n".join(idx_rows),
        "pruning_table": "\n".join(sp_rows),
    }


def build_wikidata_table():
    with (ROOT / "wikidata" / "entity_links.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = [
        "<div class='small'><table><thead><tr><th>#</th><th>Node</th><th>Label</th><th>Wikidata QID</th>"
        "<th>Wikidata Label</th><th>Method</th><th>Disambiguation / Notes</th></tr></thead><tbody>"
    ]
    for i, r in enumerate(rows, 1):
        qid = r["qid"] or "—"
        method = r["method"] if r["qid"] else "not linked"
        note = r["note"]
        out.append(
            f"<tr><td>{i}</td><td>{esc(r['node'])}</td><td>{esc(r['label'])}</td>"
            f"<td><code>{esc(qid)}</code></td><td>{esc(r['wikidata_label'])}</td>"
            f"<td>{esc(method)}</td><td>{esc(note)}</td></tr>"
        )
    out.append("</tbody></table></div>")
    return "\n".join(out)


def build_prompts_include():
    def clean_braces(s):
        return s.replace("{{", "{").replace("}}", "}")
    blocks = [
        ("Text2Cypher Prompt v4 (`T2C_V4`)", clean_braces(graphrag.T2C_V4)),
        ("Grounded-Answer Prompt v4 (`ANSWER_V4`)", clean_braces(graphrag.ANSWER_V4)),
    ]
    return "\n".join(f"### {title}\n\n```text\n{txt.strip()}\n```\n" for title, txt in blocks)


def find_browser():
    for p in [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("msedge"),
    ]:
        if p and Path(p).exists():
            return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument("--out", default=str(HERE / "report.pdf"))
    args = ap.parse_args()

    text = (HERE / "report.md").read_text(encoding="utf-8")
    text = re.sub(r"\A<!--.*?-->\s*", "", text, flags=re.S)

    markers = {}
    markers.update(build_eval_sections())
    markers.update(build_perf_sections())
    markers["wikidata_links"] = build_wikidata_table()
    markers["prompts_v4"] = build_prompts_include()

    for key, val in markers.items():
        text = text.replace(f"<!-- INSERT:{key} -->", val)

    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    page = (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<title>INF 528 Final Project — The Lord of the Rings GraphRAG System</title>"
        f"<style>{CSS}</style></head><body>{body}</body></html>"
    )
    out_html = HERE / "report.html"
    out_html.write_text(page, encoding="utf-8")
    print(f"Wrote {out_html}")
    if args.html_only:
        return

    browser = find_browser()
    if not browser:
        sys.exit("No Chrome/Edge found: open report.html in a browser and print to PDF.")
    out_pdf = Path(args.out).resolve()
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [browser, "--headless=new", f"--user-data-dir={profile}", "--no-first-run", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={out_pdf}", out_html.resolve().as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120,
        )
    print(f"Wrote {out_pdf}")


if __name__ == "__main__":
    main()
