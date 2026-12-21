"""Recheck the 112 saved Cypher queries on the project database without an LLM."""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from compare_schema import load_questions
from graphrag import GraphRAGBot, auto_check, include_fighting_groups, is_read_only

ROOT = Path(__file__).resolve().parent.parent


def main():
    load_dotenv(ROOT / ".env")
    questions = {q["id"]: q for q in load_questions()}
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    with GraphDatabase.driver(os.environ["NEO4J_URI"], auth=auth) as driver:
        bot = GraphRAGBot(driver, None, database=os.environ.get("NEO4J_DATABASE", "neo4j"))
        repaired = []
        for filename, key, size in [("test_results_v4", "results", 16), ("schema_pruning", "runs", 96)]:
            data = json.loads((ROOT / "results" / (filename + ".json")).read_text(encoding="utf-8"))[key]
            assert len(data) == size
            assert len({(r["id"], r.get("mode"), r.get("repeat")) for r in data}) == size
            for r in data:
                q = questions[r["id"]]
                assert r["question"] == q["question"]
                cypher = r["cypher"]
                if not is_read_only(cypher):
                    raise ValueError("Unexpected query in saved results")
                rows = bot.run_query(cypher)[1]
                reference = q["reference_rows"]
                expected = r["check"] if key == "runs" else r["auto_check"]["verdict"]
                assert auto_check(rows, reference)["verdict"] == expected, (filename, r["id"])
                fixed, changed = include_fighting_groups(r["question"], cypher)
                if changed:
                    assert auto_check(bot.run_query(fixed)[1], reference)["verdict"] == "match"
                    repaired.append((r["id"], r["mode"], r["repeat"]))
            print(f"{filename}: reproduced all {size} automatic verdicts")
        assert sorted(repaired) == [(10, "full", 1), (10, "full", 3)]
        print("Both repaired Q10 queries return all four participants.")


if __name__ == "__main__":
    main()
