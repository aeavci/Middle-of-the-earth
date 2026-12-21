"""Final project, Task 5 - Schema pruning: full schema against pruned schema.

Asks every question of evaluation/test_set.json with prompt v4 twice: once with the full schema
in the Text2Cypher prompt, once with the pruned schema (pruning.py). Everything else is the same.
Measured for each question (median over the repeats):

  schema tokens   the schema part of the prompt only
  prompt tokens   the first Text2Cypher prompt (schema + rules + examples + question)
  query seconds   the first LLM call: from the prompt to the Cypher query
  total tokens    every LLM call of the question: query, retry if any, answer (input + output)
  total seconds   the whole answer, with Neo4j
  result          auto_check against the reference query: pruning must not lose correct answers

The two modes are run one after the other, and the first one changes each time, so that a slow
moment of the LLM service does not always hit the same mode.

In Colab:  from compare_schema import run_comparison, save_comparison
           save_comparison(run_comparison(bot, repeats=3), PROVIDER, MODEL)
Locally :  python chatbot/compare_schema.py --provider gemini --model <name> [--repeats 3]
           python chatbot/compare_schema.py --tokens-only      (no LLM: schema and prompt tokens)
           (NEO4J_* settings and API key in .env)
"""
import argparse
import datetime
import json
import os
import statistics
import time
from pathlib import Path

from graphrag import GraphRAGBot, auto_check, count_tokens, make_llm

HERE = Path(__file__).resolve().parent
MODES = ("full", "pruned")


def load_questions(path=None):
    """The test set: next to this file (Colab) or in evaluation/ (repository)."""
    for p in [path] if path else [HERE / "test_set.json", HERE.parent / "evaluation" / "test_set.json"]:
        if Path(p).exists():
            return json.loads(Path(p).read_text(encoding="utf-8"))["questions"]
    raise FileNotFoundError("test_set.json not found")


def prompt_sizes(bot, questions=None):
    """Schema and prompt tokens of both modes. No LLM call."""
    out = []
    for q in questions or load_questions():
        row = {"id": q["id"], "question": q["question"]}
        for mode, schema in (("full", bot.info.full()), ("pruned", bot.info.prune(q["question"]))):
            prompt = bot.text2cypher_prompt(q["question"], "v4", schema["text"])
            row[mode] = {"schema_tokens": count_tokens(schema["text"])[0], "prompt_tokens": count_tokens(prompt)[0],
                         "types": schema["types"], "reason": schema["reason"]}
        out.append(row)
    return out


def run_comparison(bot, questions=None, repeats=3, pause=2.0, done=None):
    """done: runs of a comparison that stopped early; they are kept and only the missing ones are made."""
    questions = questions or load_questions()
    sizes = {s["id"]: s for s in prompt_sizes(bot, questions)}
    runs = list(done or [])
    measured = {(r["id"], r["mode"], r["repeat"]) for r in runs}
    for q in questions:
        reference = bot.run_query(q["reference_cypher"])[1]
        for i in range(repeats):
            for mode in MODES if (q["id"] + i) % 2 else MODES[::-1]:
                if (q["id"], mode, i + 1) in measured:
                    continue
                try:
                    res = bot.ask(q["question"], version="v4", prune=mode == "pruned")
                except Exception as e:  # noqa: BLE001  keep what is measured (e.g. LLM quota reached)
                    print(f"Stopped at Q{q['id']}: {type(e).__name__}: {str(e)[:200]}")
                    return runs
                first, usage = res["usage"]["calls"][0], res["usage"]
                runs.append({
                    "id": q["id"], "type": q["type"], "question": q["question"], "mode": mode, "repeat": i + 1,
                    "schema_tokens": sizes[q["id"]][mode]["schema_tokens"],
                    "prompt_tokens": first["input_tokens"], "query_seconds": first["seconds"],
                    "total_tokens": usage["input_tokens"] + usage["output_tokens"],
                    "total_seconds": usage["total_seconds"], "lost_seconds": usage.get("lost_seconds", 0), "attempts": len(res["attempts"]),
                    "token_count": first["token_count"], "schema": res["schema"]["reason"],
                    "cypher": res["cypher"], "check": auto_check(res["rows"], reference)["verdict"],
                    "answer": res["final_answer"]})
                r = runs[-1]
                print(f"Q{q['id']:>2} {mode:<6} run {i + 1}: {r['prompt_tokens']:>5} prompt tokens, "
                      f"query {r['query_seconds']:.1f} s, total {r['total_seconds']:.1f} s, "
                      f"{r['attempts']} attempt(s), {r['check']}")
                time.sleep(pause)
    return runs


def _median(runs, key):
    return statistics.median(r[key] for r in runs)


def _change(before, after):
    return f"{100 * (after - before) / before:+.0f}%" if before else "-"


def comparison_table(runs):
    by = {}
    for r in runs:
        by.setdefault((r["id"], r["mode"]), []).append(r)
    ids = sorted({r["id"] for r in runs if all((r["id"], m) in by for m in MODES)})
    checks = lambda rs: f"{sum(r['check'] == 'match' for r in rs)}/{len(rs)}"  # noqa: E731
    keys = ("schema_tokens", "prompt_tokens", "query_seconds", "total_tokens", "total_seconds")
    med = {(i, m, k): _median(by[i, m], k) for i in ids for m in MODES for k in keys}
    lines = ["| Q | Type | schema tokens full -> pruned | prompt tokens full -> pruned | query s full -> pruned | "
             "total tokens full -> pruned | total s full -> pruned | match full | match pruned |",
             "|---|---|---|---|---|---|---|---|---|"]

    def cells(value):
        out = []
        for k in keys:
            a, b = value("full", k), value("pruned", k)
            f = "{:.2f}" if k.endswith("seconds") else "{:.0f}"
            out.append(f"{f.format(a)} -> {f.format(b)} ({_change(a, b)})")
        return out
    for i in ids:
        lines.append(f"| {i} | {by[i, 'full'][0]['type']} | " + " | ".join(
            cells(lambda m, k, i=i: med[i, m, k]) + [checks(by[i, "full"]), checks(by[i, "pruned"])]) + " |")
    lines.append("| **mean** | | " + " | ".join(
        cells(lambda m, k: statistics.mean(med[i, m, k] for i in ids))
        + [checks([r for r in runs if r["mode"] == m and r["id"] in ids]) for m in MODES]) + " |")
    return "\n".join(lines)


def save_comparison(runs, provider, model=None, folder="."):
    methods = sorted({r["token_count"] for r in runs})
    if not runs:
        raise ValueError("No completed benchmark questions. Check model access and retry the cell.")
    repeats = max(r["repeat"] for r in runs)
    meta = {"provider": provider, "model": model, "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "repeats": repeats, "token_count": methods}
    widened = sum(r["mode"] == "pruned" and r["attempts"] > 1 for r in runs)
    text = "\n".join([
        "# Schema pruning: full schema against pruned schema", "",
        f"Provider: {provider}, model: {model or 'default'}, {meta['date']}. Prompt v4, {repeats} run(s) per question "
        f"and mode, median per question, then the mean of the medians. Token counts: {', '.join(methods)} "
        "(schema tokens are always an estimate).", "",
        "`match` = the result contains every value of the reference query (automatic check, not the final verdict).",
        f"The pruned mode needed a second attempt, with the full schema, in {widened} of "
        f"{sum(r['mode'] == 'pruned' for r in runs)} runs; its cost is included in the totals.", "",
        comparison_table(runs), ""])
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "schema_pruning.json").write_text(
        json.dumps({"meta": meta, "runs": runs}, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "schema_pruning.md").write_text(text, encoding="utf-8")
    print(f"Saved {folder / 'schema_pruning.json'} and {folder / 'schema_pruning.md'}")


def main():
    from dotenv import load_dotenv
    from neo4j import GraphDatabase
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--provider", default="gemini")
    parser.add_argument("--model")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--tokens-only", action="store_true")
    args = parser.parse_args()
    load_dotenv(HERE.parent / ".env")
    llm = None if args.tokens_only else make_llm(args.provider, args.model, os.environ.get)
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    with GraphDatabase.driver(os.environ["NEO4J_URI"], auth=auth) as driver:
        bot = GraphRAGBot(driver, llm, database=os.environ.get("NEO4J_DATABASE", "neo4j"))
        if args.tokens_only:
            for s in prompt_sizes(bot):
                print(f"Q{s['id']:>2} schema {s['full']['schema_tokens']} -> {s['pruned']['schema_tokens']}, "
                      f"prompt {s['full']['prompt_tokens']} -> {s['pruned']['prompt_tokens']}  "
                      f"[{s['pruned']['reason']}] {s['question']}")
            return
        save_comparison(run_comparison(bot, repeats=args.repeats), args.provider, args.model,
                        HERE.parent / "results")


if __name__ == "__main__":
    main()
