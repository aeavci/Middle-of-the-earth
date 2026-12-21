"""Final project, Task 4 - Test runner.

The 16 questions, gold answers and reference queries are in evaluation/test_set.json (written by
part A and B). The chatbot's rows are compared with those of the reference query automatically
(graphrag.auto_check). This only helps the error analysis: the final verdict on each answer
(correct / incomplete / wrong) is decided by a person, against the gold answer.

The 12 questions of Assignment 4 were written for the old graph (32 nodes). They are in the git
history of this file; their results stay in results/test_results*.json.
"""
import datetime
import json
import re
import time

from compare_schema import load_questions
from graphrag import auto_check

QUESTIONS = [{**q, "reference": q["reference_cypher"], "expected": q["provenance"]} for q in load_questions()]


class ReferenceLLM:
    """Stand-in for an LLM, with no AI at all: answers a Text2Cypher prompt
    with the reference query of the question and an answer prompt with the
    raw rows. Only used to test the Neo4j side of the pipeline offline."""

    def __init__(self):
        self.by_question = {q["question"]: q["reference"] for q in QUESTIONS}

    def __call__(self, prompt):
        if "Database result (" in prompt:
            rows = re.search(r"Database result \(\d+ rows, JSON\): (.*)\n", prompt).group(1)
            return f"[reference mode, no LLM] Rows: {rows[:300]}"
        question = re.findall(r"^Question: (.*)$", prompt, re.M)[-1].strip()
        return self.by_question.get(question) or "MATCH (n:Character {name: 'nobody'}) RETURN n.name AS name"


def run_tests(bot, versions=("v4",), questions=QUESTIONS, pause=0.0, done=None):
    """done: results of a run that stopped early (LLM not reachable); its answers are kept as they are
    and only the missing questions are asked."""
    results = list(done or [])
    answered = {(r["version"], r["id"]) for r in results}
    for version in versions:
        for q in questions:
            if (version, q["id"]) in answered:
                continue
            ref_rows = bot.run_query(q["reference"])[1] if q["reference"] else []
            t0 = time.time()
            try:
                res = bot.ask(q["question"], version=version)
            except Exception as e:  # noqa: BLE001  keep the answers we already have (e.g. LLM quota reached)
                print(f"[{version}] stopped at Q{q['id']}: {type(e).__name__}: {str(e)[:200]}")
                return results
            res.update({"id": q["id"], "type": q["type"], "gold_answer": q["gold_answer"],
                        "expected_provenance": q["expected"],
                        # more detail than the gold answer is allowed, so more origins are too
                        "provenance_ok": q["expected"] in res["provenance"]["kind"].split(" + "),
                        "reference": q["reference"], "reference_rows": ref_rows,
                        "seconds": round(time.time() - t0, 1)})
            if q["reference"]:
                res["auto_check"] = auto_check(res["rows"], ref_rows)
            else:
                res["auto_check"] = {"verdict": "manual", "coverage": None, "missing": []}
            print(f"[{version}] Q{q['id']:>2} {res['auto_check']['verdict']:<8} "
                  f"attempts={len(res['attempts'])} rows={len(res['rows'])}  {q['question']}")
            results.append(res)
            time.sleep(pause)
    return results


def summary(results):
    lines = ["| Prompt | Questions | Auto-check match | Partial | Miss | Query errors (final) | Retries used |",
             "|---|---|---|---|---|---|---|"]
    for v in sorted({r["version"] for r in results}):
        rs = [r for r in results if r["version"] == v]
        count = lambda verdict: sum(r["auto_check"]["verdict"] == verdict for r in rs)  # noqa: E731
        lines.append(f"| {v} | {len(rs)} | {count('match')} | {count('partial')} | {count('miss')} | "
                     f"{sum(bool(r['error']) for r in rs)} | {sum(len(r['attempts']) > 1 for r in rs)} |")
    return "\n".join(lines)


def _cell(text, limit=None):
    text = str(text).replace("|", "\\|").replace("\n", " ")
    return text if limit is None or len(text) <= limit else text[:limit] + " ..."


def save_results(results, meta, json_path="test_results.json", md_path="test_results.md"):
    payload = {"meta": meta, "results": results}
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    lines = [f"# Test results - {meta.get('provider')} / {meta.get('model') or 'default model'} - "
             f"{meta.get('date')}", "", summary(results), "",
             "| # | Prompt | Type | Question | Gold answer | Chatbot answer | Provenance (expected) | Auto-check | "
             "Attempts | Generated Cypher (final) | Raw result |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        rows = json.dumps(r["rows"], ensure_ascii=False)
        lines.append("| " + " | ".join([
            str(r["id"]), r["version"], r["type"], _cell(r["question"]), _cell(r["gold_answer"]), _cell(r["answer"]),
            f"{r['provenance']['kind']} ({r['expected_provenance']})", r["auto_check"]["verdict"],
            str(len(r["attempts"])), "`" + _cell(r["cypher"]) + "`", _cell(rows, 250)]) + " |")
    lines += ["", "## Queries that failed or were corrected", ""]
    for r in results:
        noted = any(a.get("note") for a in r["attempts"])
        if len(r["attempts"]) > 1 or r["error"] or r["auto_check"]["verdict"] in ("partial", "miss") or noted:
            lines.append(f"- [{r['version']}] Q{r['id']} {r['question']} - auto-check: {r['auto_check']['verdict']}"
                         + (f", missing {r['auto_check']['missing']}" if r['auto_check']['missing'] else ""))
            for i, a in enumerate(r["attempts"], 1):
                outcome = f"error: {_cell(a['error'], 200)}" if a["error"] else a.get("note") or f"{a['rows']} rows"
                lines.append(f"  - attempt {i}: `{_cell(a['cypher'] or a['llm_cypher'])}` -> {outcome}")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Saved {json_path} and {md_path}")


def load_results(paths):
    """Merge the result files of several runs (v1 and v2 on one day, v3 on another).
    A version found in a later file replaces the same version of an earlier file."""
    runs, by_version = [], {}
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        versions = sorted({r["version"] for r in data["results"]})
        runs.append({**data["meta"], "versions": versions})
        for v in versions:
            by_version[v] = [r for r in data["results"] if r["version"] == v]
    providers = sorted({m["provider"] for m in runs})
    models = sorted({m.get("model") or "" for m in runs})
    meta = {"provider": "+".join(providers), "model": "+".join(models) or None,
            "date": "; ".join(f"{m['date']} ({', '.join(m['versions'])})" for m in runs), "runs": runs}
    return {"meta": meta, "results": [r for v in sorted(by_version) for r in by_version[v]]}


def make_meta(provider, model):
    return {"provider": provider, "model": model,
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
