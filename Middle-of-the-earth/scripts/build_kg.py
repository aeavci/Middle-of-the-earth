"""Rebuild the whole Knowledge Graph in one run (Tasks 1 and 2).

Runs, in order, against the Neo4j database given by the NEO4J_* settings
(.env file at the project root, or environment variables / Colab secrets):

  1. cypher/01_lpg.cypher               LPG: 83 nodes, 181 relationships
  2. ontology/load_ontology.py          RDFS ontology loaded with rdflib-neo4j
  3. cypher/02_instance_of.cypher       INSTANCE_OF links
  4. cypher/03_domain_range_check.cypher domain/range check (before inference)
  5. cypher/04_inference.cypher         rules R1, R2, R3 -> COMPANION_OF, WITHIN, WAS_IN {inferred: true}
  6. cypher/03_domain_range_check.cypher domain/range check (after inference)

Usage:
  python scripts/build_kg.py           # refuses to run on a non-empty database
  python scripts/build_kg.py --reset   # deletes everything first (MATCH (n) DETACH DELETE n)

The results of every statement are printed, so the output can be pasted in the report.
"""
import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ontology"))
import load_ontology  # noqa: E402  (ontology/load_ontology.py)


def split_cypher(text):
    """Split a .cypher file into statements.

    Removes // comments and splits on ';', but only outside string literals,
    because the URIs ('http://example.org/lotr#...') contain '//'.
    """
    statements, current = [], []
    i, quote = 0, None
    while i < len(text):
        ch = text[i]
        if quote:
            current.append(ch)
            if ch == "\\" and i + 1 < len(text):
                current.append(text[i + 1])
                i += 1
            elif ch == quote:
                quote = None
        elif ch in ("'", '"', "`"):
            quote = ch
            current.append(ch)
        elif text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif ch == ";":
            statements.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
        i += 1
    statements.append("".join(current).strip())
    return [s for s in statements if s]


def print_result(records, keys):
    if not keys:
        return
    print("   " + " | ".join(keys))
    for rec in records:
        print("   " + " | ".join(str(rec[k]) for k in keys))
    if not records:
        print("   (no rows)")


def run_file(driver, database, name):
    path = ROOT / "cypher" / name
    print(f"\n=== {name} ===")
    for stmt in split_cypher(path.read_text(encoding="utf-8")):
        first_line = " ".join(stmt.split())[:90]
        print(f"\n-> {first_line}{'...' if len(stmt) > 90 else ''}")
        records, summary, keys = driver.execute_query(stmt, database_=database)
        c = summary.counters
        if c.contains_updates:
            print(f"   created {c.nodes_created} nodes, {c.relationships_created} relationships, "
                  f"set {c.properties_set} properties")
        print_result(records, keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reset", action="store_true", help="delete every node first")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    uri = os.environ["NEO4J_URI"]
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    database = os.environ.get("NEO4J_DATABASE", "neo4j")

    with GraphDatabase.driver(uri, auth=auth) as driver:
        driver.verify_connectivity()
        n = driver.execute_query("MATCH (n) RETURN count(n) AS n", database_=database).records[0]["n"]
        if n and not args.reset:
            sys.exit(f"The database already has {n} nodes. Run again with --reset to rebuild it.")
        if args.reset:
            driver.execute_query("MATCH (n) DETACH DELETE n", database_=database)
            print(f"Reset: {n} nodes deleted.")

        run_file(driver, database, "01_lpg.cypher")
        print("\n=== ontology/load_ontology.py (rdflib-neo4j) ===")
        load_ontology.load()
        run_file(driver, database, "02_instance_of.cypher")
        run_file(driver, database, "03_domain_range_check.cypher")
        run_file(driver, database, "04_inference.cypher")
        print("\n(domain/range check again, now with the inferred relationships)")
        run_file(driver, database, "03_domain_range_check.cypher")

        total_n = driver.execute_query("MATCH (n) RETURN count(n) AS n", database_=database).records[0]["n"]
        total_r = driver.execute_query("MATCH ()-[r]->() RETURN count(r) AS n", database_=database).records[0]["n"]
        print(f"\nDone: {total_n} nodes and {total_r} relationships in the database "
              f"(LPG + ontology + INSTANCE_OF + inferred).")


if __name__ == "__main__":
    main()
