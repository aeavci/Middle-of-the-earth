"""Self-test of the chatbot on the real database. No LLM and no API key needed.

Checks what the offline tests (test_v4.py) cannot check, because it needs Neo4j:
  1. the graph in the database is the one of the export (schema, names, origins, facts)
  2. every reference query of the test set returns the expected rows
  3. the example queries of prompt v4 run and return rows
  4. queries written with a label use the indexes, and labels added by the code too
  5. the whole flow, with the reference queries in place of the LLM

Usage: python chatbot/selftest.py   (after scripts/load_export.py)
"""
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import graphrag as g  # noqa: E402
import pruning as pr  # noqa: E402
from test_questions import QUESTIONS, run_tests, summary  # noqa: E402
from test_v4 import ExportGraph  # noqa: E402

failures = []


def check(cond, label):
    print(("  ok    " if cond else "  FAIL  ") + label)
    if not cond:
        failures.append(label)


def operators(plan):
    yield plan["operatorType"].split("@")[0]
    for child in plan.get("children", []):
        yield from operators(child)


def main():
    load_dotenv(HERE.parent / ".env")
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    with GraphDatabase.driver(os.environ["NEO4J_URI"], auth=auth) as driver:
        bot = g.GraphRAGBot(driver, g.make_llm("reference"), database=db)

        print("1. Database = export")
        export = pr.GraphInfo(ExportGraph().run)
        for attribute in ("labels", "aliases", "classes", "node_props", "rel_props", "patterns", "origins", "rules"):
            a, b = getattr(bot.info, attribute), getattr(export, attribute)
            check((sorted(a) == sorted(b)) if isinstance(a, list) else a == b, attribute)
        params = {"names": ["Faramir", "Éowyn"], "types": sorted(export.patterns)}
        for query in (pr.Q_FACTS_BETWEEN, pr.Q_FACTS_TOUCHING):
            key = lambda rows: sorted(str(sorted(r.items())) for r in rows)  # noqa: E731
            real, expected = bot.info.run(query, **params), ExportGraph().run(query, **params)
            check(key(real) == key(expected), f"facts of Faramir and Éowyn: {len(real)}")

        coverage = driver.execute_query("MATCH (n) WHERE n.wikidata_id IS NOT NULL "
            "AND size(n.wd_instance_of) > 0 AND 'Q81738' IN n.wd_universe_qids RETURN count(n) AS n", database_=db)
        check(coverage.records[0]["n"] == 81, "P31 and P1080 for all linked story nodes")
        domain = (HERE.parent / "cypher" / "03_domain_range_check.cypher").read_text(encoding="utf-8")
        queries = re.sub(r"(?m)^\s*//.*$", "", domain).split(";")
        checks = driver.execute_query(queries[0], database_=db).records
        check(len(checks) == 39 and sum(x["checked"] for x in checks) == 301 and
              not any(x["violations"] for x in checks), "301 edges meet 39 domain and range declarations")
        check(not driver.execute_query(queries[1], database_=db).records, "No unexpected undeclared types")

        print("\n2. Reference queries")
        for q in QUESTIONS:
            rows, gold = bot.run_query(q["reference"])[1], q["reference_rows"]
            keys = gold[0].keys()
            order = lambda rs: sorted(str([r[k] for k in keys]) for r in rs)  # noqa: E731
            check(order(rows) == order(gold), f"Q{q['id']:>2} {q['question']}  ->  {str(rows)[:110]}")

        print("\n3. Example queries of prompt v4")
        prompt = g.T2C_V4.format(schema="", question="")
        for question, cypher in re.findall(r"Question: (.+)\nCypher query: (.+)", prompt):
            rows = bot.run_query(cypher)[1]
            check(bool(rows), f"{question}  ->  {str(rows[0] if rows else None)[:150]}")

        print("\n4. Indexes")
        unlabelled = "MATCH (c {name: 'Aragorn'}) RETURN c.name AS name"
        for cypher, wanted in ((unlabelled, "AllNodesScan"),
                               (g.add_labels(unlabelled, bot.info.labels)[0], "NodeIndexSeek")):
            plan = driver.execute_query("EXPLAIN " + cypher, database_=db).summary.plan
            check(wanted in list(operators(plan)), f"{wanted}: {cypher}")

        print("\n5. Whole flow with the reference queries")
        results = run_tests(bot)
        print(summary(results))
        for r in results:
            check(r["auto_check"]["verdict"] == "match" and r["provenance"]["kind"] == r["expected_provenance"],
                  f"Q{r['id']:>2} {r['provenance']['kind']}")

    print(f"\n{'ALL CHECKS PASSED' if not failures else f'{len(failures)} FAILED: ' + '; '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
