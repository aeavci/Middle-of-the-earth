"""Part B, step 4 - Indexing: compare query cost BEFORE and AFTER the range indexes.

Benchmark = the 16 reference queries of evaluation/test_set.json (all 5 question types
+ the Wikidata question), plus one extra query written WITHOUT a label, the way an LLM
sometimes writes it, to show when an index cannot help.

For each query and each phase (before = our indexes dropped, after = cypher/05_indexes.cypher):
  - EXPLAIN once:  logical plan operators without executing the query
  - PROFILE once:  total db hits (sum over the plan) and the operators that find the
                   start nodes (NodeByLabelScan / AllNodesScan / NodeIndexSeek ...)
  - run N times:   server time (result_available_after + result_consumed_after, ms),
                   median reported. On a graph this small, times are close to noise:
                   db hits are the stable, meaningful measure.

Output: results/index_recheck.md and results/index_recheck.json
Run:    python scripts/profile_indexes.py            (N = 20)
"""
import json
import os
import re
import statistics
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
INDEX_FILE = ROOT / "cypher" / "05_indexes.cypher"
N_RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 20
SEEK_OPS = ("NodeByLabelScan", "AllNodesScan", "NodeIndexSeek", "NodeUniqueIndexSeek",
            "MultiNodeIndexSeek", "AssertingMultiNodeIndexSeek",
            "NodeIndexScan", "NodeIndexContainsScan", "DirectedRelationshipTypeScan",
            "UndirectedRelationshipTypeScan")

EXTRA = {"id": "16b", "type": "No label (LLM style)",
         "question": "Who is Faramir? (query written without a label)",
         "reference_cypher": "MATCH (c {name: 'Faramir'}) OPTIONAL MATCH (p)-[:PARENT_OF]->(c) "
                             "RETURN c.race AS race, c.title AS title, p.name AS parent"}


def plan_stats(plan):
    """Total db hits of a profiled plan and the list of scan/seek operators used."""
    get = (lambda p, k, d=None: p.get(k, d)) if isinstance(plan, dict) else \
          (lambda p, k, d=None: getattr(p, {"dbHits": "db_hits", "operatorType": "operator_type"}.get(k, k), d))
    hits, ops, stack = 0, [], [plan]
    while stack:
        p = stack.pop()
        hits += get(p, "dbHits", 0) or 0
        op = (get(p, "operatorType", "") or "").split("@")[0]
        if op.startswith(SEEK_OPS) or "IndexSeek" in op:
            ops.append(op)
        stack.extend(get(p, "children", []) or [])
    return hits, sorted(set(ops))


def main():
    load_dotenv(ROOT / ".env")
    uri = os.environ["NEO4J_URI"]
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    db = os.environ.get("NEO4J_DATABASE", "neo4j")

    tests = json.loads((ROOT / "evaluation" / "test_set.json").read_text(encoding="utf-8"))["questions"]
    queries = [t for t in tests if t.get("reference_cypher")] + [EXTRA]
    index_text = INDEX_FILE.read_text(encoding="utf-8")
    create = [s.strip() for s in re.findall(r"^CREATE RANGE INDEX[^;]+;", index_text, re.M)]
    names = re.findall(r"CREATE RANGE INDEX (\w+)", index_text)

    results = {}
    if N_RUNS < 1:
        raise ValueError("Choose at least one timing run")
    with GraphDatabase.driver(uri, auth=auth) as driver:
        driver.verify_connectivity()

        def run(cypher):
            return driver.execute_query(cypher, database_=db)

        if run("MATCH (n) RETURN count(n) AS n").records[0]["n"] != 145:
            raise ValueError("Benchmark only the dedicated project database")
        for phase in ("before", "after"):
            if phase == "before":
                for name in names:
                    run(f"DROP INDEX {name} IF EXISTS")
            else:
                for stmt in create:
                    run(stmt.rstrip(";"))
                run("CALL db.awaitIndexes(300)")
            print(f"\n=== {phase} indexes ===")
            for t in queries:
                explain_ops = plan_stats(run("EXPLAIN " + t["reference_cypher"]).summary.plan)[1]
                summary = run("PROFILE " + t["reference_cypher"]).summary
                hits, ops = plan_stats(summary.profile)
                times = []
                for _ in range(N_RUNS):
                    s = run(t["reference_cypher"]).summary
                    times.append((s.result_available_after or 0) + (s.result_consumed_after or 0))
                results.setdefault(str(t["id"]), {"type": t["type"], "question": t["question"]})[phase] = {
                    "db_hits": hits, "operators": ops, "explain_operators": explain_ops,
                    "median_ms": statistics.median(times)}
                print(f"  Q{t['id']:>3}  db hits {hits:6}  {', '.join(ops):45}  {statistics.median(times):.1f} ms")

    # Report
    rows = ["# Index profiling: before / after range indexes on name", "",
            f"Median server time over {N_RUNS} runs (result_available_after + result_consumed_after).",
            "EXPLAIN lists the planned starts. PROFILE supplies measured db hits and actual starts.", "",
            "| Q | Type | db hits before | db hits after | change | EXPLAIN before | EXPLAIN after | PROFILE before | PROFILE after | ms before | ms after |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    tot_b = tot_a = 0
    for qid, r in results.items():
        if qid == "16b":
            rows.append(f"| **Q1–Q16** | | **{tot_b}** | **{tot_a}** | **{100*(tot_a/tot_b-1):+.0f}%** | | | | | | |")
        b, a = r["before"], r["after"]
        tot_b, tot_a = tot_b + b["db_hits"], tot_a + a["db_hits"]
        change = f"{(a['db_hits'] - b['db_hits']) / b['db_hits'] * 100:+.0f}%" if b["db_hits"] else "-"
        rows.append(f"| {qid} | {r['type']} | {b['db_hits']} | {a['db_hits']} | {change} | "
                    f"{', '.join(b['explain_operators'])} | {', '.join(a['explain_operators'])} | "
                    f"{', '.join(b['operators'])} | {', '.join(a['operators'])} | "
                    f"{b['median_ms']:.1f} | {a['median_ms']:.1f} |")
    rows.append(f"| **All 17** | | **{tot_b}** | **{tot_a}** | "
                f"**{(tot_a - tot_b) / tot_b * 100:+.0f}%** | | | | | | |")
    (ROOT / "results" / "index_recheck.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (ROOT / "results" / "index_recheck.json").write_text(json.dumps(results, indent=1, ensure_ascii=False),
                                                       encoding="utf-8")
    print(f"\nTotal db hits: before {tot_b}, after {tot_a}")
    print("written: results/index_recheck.md, results/index_recheck.json")


if __name__ == "__main__":
    main()
