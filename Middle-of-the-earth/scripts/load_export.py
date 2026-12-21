"""Load the whole Knowledge Graph from export/lotr_kg_export.cypher into an EMPTY database and check it.

The quickest way to set up a new Aura instance: LPG, ontology, inferred relationships, Wikidata data
and indexes in one step (scripts/build_kg.py + wikidata/03_integrate.py do the same from the sources).

Usage:  python scripts/load_export.py            # refuses to run on a non-empty database
        python scripts/load_export.py --reset    # deletes every node first
Needs the NEO4J_* settings of .env.
"""
import argparse
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from build_kg import split_cypher

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reset", action="store_true", help="delete every node first")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    text = (ROOT / "export" / "lotr_kg_export.cypher").read_text(encoding="utf-8")
    expected = tuple(int(n) for n in re.search(r"// (\d+) nodes, (\d+) relationships", text).groups())

    with GraphDatabase.driver(os.environ["NEO4J_URI"], auth=auth) as driver:
        def q(cypher):
            return [r.data() for r in driver.execute_query(cypher, database_=database).records]

        nodes = q("MATCH (n) RETURN count(n) AS n")[0]["n"]
        if nodes and not args.reset:
            sys.exit(f"The database already has {nodes} nodes. Run again with --reset to replace them.")
        if nodes:
            q("MATCH (n) DETACH DELETE n")
            print(f"Reset: {nodes} nodes deleted.")
        for statement in split_cypher(text):
            q(statement)
        q("CALL db.awaitIndexes(300)")

        counts = (q("MATCH (n) RETURN count(n) AS n")[0]["n"], q("MATCH ()-[r]->() RETURN count(r) AS n")[0]["n"])
        print(f"{counts[0]} nodes, {counts[1]} relationships (expected {expected[0]} and {expected[1]})")
        for r in q("MATCH ()-[r]->() RETURN CASE WHEN r.source = 'wikidata' THEN 'wikidata' WHEN r.inferred = true "
                   "THEN 'inferred' ELSE 'explicit' END AS origin, count(*) AS n ORDER BY origin"):
            print(f"  {r['origin']:<9} {r['n']}")
        indexes = q("SHOW INDEXES YIELD name, type, state, labelsOrTypes WHERE type = 'RANGE' "
                    "RETURN name, state ORDER BY name")
        for r in indexes:
            print(f"  index {r['name']}: {r['state']}")
        ok = counts == expected and len(indexes) == 7 and all(r["state"] == "ONLINE" for r in indexes)
        print("OK: the database is ready." if ok else "PROBLEM: see the numbers above.")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
