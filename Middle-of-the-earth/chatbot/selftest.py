"""Offline self-test of the chatbot pipeline (no LLM, no API key needed).

Checks the Neo4j side of Task 3 against the database of the .env file:
  - the reference query of every test question runs and returns what is expected
  - the whole flow runs with the ReferenceLLM stand-in (both prompt versions)
  - the safety check, the query cleaning, the retry loop and the provenance work

Usage: python chatbot/selftest.py   (after scripts/build_kg.py)
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import graphrag as g  # noqa: E402
from test_questions import QUESTIONS, ReferenceLLM, run_tests, summary  # noqa: E402

EXPECTED = {  # values that each reference result must contain (lower case)
    1: {"aragorn", "man", "strider", "fellowship of the ring"},
    2: {"one ring", "ring of power", "mordor", "sauron", "bilbo baggins", "frodo baggins", "boromir"},
    3: {"gardener_of", "companion_of"},
    4: {"true"},
    5: {"the shire", "rivendell", "moria", "lothlórien", "mordor"},
    6: {"bilbo baggins", "one ring", "mordor", "possessed", "forged_in"},
    7: {"aragorn", "boromir", "frodo baggins", "gandalf", "legolas", "merry brandybuck", "pippin took",
        "samwise gamgee"},
    8: {"frodo baggins", "samwise gamgee", "merry brandybuck", "pippin took"},
    9: {"hobbit", "4", "man", "2"},
    10: {"frodo baggins", "gandalf", "8"},
    11: {"hobbit", "5", "man", "2", "elf", "dwarf", "wizard", "character", "1"},
}
failures = []


def check(cond, label):
    print(("  ok    " if cond else "  FAIL  ") + label)
    if not cond:
        failures.append(label)


def main():
    load_dotenv(HERE.parent / ".env")
    driver = GraphDatabase.driver(os.environ["NEO4J_URI"],
                                  auth=(os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"]))
    db = os.environ.get("NEO4J_DATABASE", "neo4j")
    bot = g.GraphRAGBot(driver, g.make_llm("reference"), database=db)

    print("Schema given to the LLM:\n" + bot.schema + "\n\nEntities:\n" + bot.entities + "\n")

    print("1. Reference queries")
    for q in QUESTIONS:
        if not q["reference"]:
            continue
        rows = bot.run_query(q["reference"])[1]
        got = g.flatten_values(rows)
        check(EXPECTED[q["id"]] <= got, f"Q{q['id']} {q['question']}  ->  {rows}")
        if q["id"] == 7:
            check(len(rows) == 8, "Gimli has 8 companions")

    print("\n2. Helpers")
    check(g.clean_cypher("```cypher\nMATCH (n) RETURN n;\n```") == "MATCH (n) RETURN n", "clean_cypher removes fences")
    check(g.clean_cypher("Here is the query: MATCH (n) RETURN n") == "MATCH (n) RETURN n", "clean_cypher removes prose")
    check(not g.is_read_only("MATCH (n) DETACH DELETE n"), "write query rejected")
    check(g.is_read_only("MATCH (n {name: 'SET piece'}) RETURN n"), "keyword inside a string is accepted")
    prov = g.provenance("MATCH (a)-[:COMPANION_OF]-(b) RETURN b.name", [], bot.all_types, bot.inferred_rules)
    check(prov["kind"] == "inferred", "provenance of a COMPANION_OF query = inferred")
    prov = g.provenance("MATCH (a)-[:MEMBER_OF]->(b) RETURN b.name", [], bot.all_types, bot.inferred_rules)
    check(prov["kind"] == "explicit", "provenance of a MEMBER_OF query = explicit")
    raw, _ = bot.run_query("MATCH (:Character {name: 'Samwise Gamgee'})-[r]-(:Character {name: 'Frodo Baggins'}) RETURN r")
    prov = g.provenance("MATCH (a)-[r]-(b) RETURN r", raw, bot.all_types, bot.inferred_rules)
    check(prov["kind"] == "explicit + inferred", "provenance read from returned relationships = explicit + inferred")
    check(g.auto_check([{"x": "Gandalf"}], [{"y": "gandalf"}])["verdict"] == "match", "auto_check match")

    print("\n3. Fixes (fake LLMs that write a wrong query first)")
    directed = "MATCH (c:Character {name: 'Gimli'})-[:COMPANION_OF]->(x) RETURN x.name AS companion"
    replies = iter([directed, "Gimli has four companions."])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Who are Gimli's companions?", "v1")
    check(len(res["rows"]) == 4 and len(res["attempts"]) == 1,
          "v1: directed COMPANION_OF silently returns only 4 of the 8 companions")
    replies = iter([directed, "Gimli has eight companions."])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Who are Gimli's companions?", "v2")
    check(len(res["rows"]) == 8 and res["attempts"][0]["repaired"], "v2: direction removed by the code -> 8 rows")
    check(res["provenance"]["kind"] == "inferred", "answer marked as inferred")
    check(g.undirect_symmetric("MATCH (a)<-[r:COMPANION_OF {inferred: true}]-(b) RETURN b")[0]
          == "MATCH (a)-[r:COMPANION_OF {inferred: true}]-(b) RETURN b", "undirect_symmetric on <-[...]-")
    replies = iter(["MATCH (c:Character {name: 'Sam'})-[r]-(f:Character {name: 'Frodo'}) RETURN type(r) AS rel",
                    "MATCH (c:Character {name: 'Samwise Gamgee'})-[r]-(f:Character {name: 'Frodo Baggins'}) "
                    "RETURN type(r) AS rel", "Sam is Frodo's gardener and companion."])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Sam and Frodo?", "v2")
    check(res["attempts"][0]["rows"] == 0 and len(res["rows"]) == 2, "v2: wrong names -> 0 rows -> retry fixes it")
    check(res["provenance"]["kind"] == "explicit + inferred", "type(r) values give explicit + inferred")
    replies = iter(["MATCH (n) DETACH DELETE n", "MATCH (n:Character) RETURN count(n) AS n", "11"])
    bot3 = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db)
    res = bot3.ask("Delete everything", version="v2")
    check(res["attempts"][0]["error"] is not None and res["rows"] == [{"n": 11}], "write query blocked, then retried")
    replies = iter(["MATCH (n:Character RETURN n", "MATCH (n:Character) RETURN n.name AS name LIMIT 1", "ok"])
    bot4 = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db)
    res = bot4.ask("Name one character", version="v2")
    check("SyntaxError" in (res["attempts"][0]["error"] or "") and len(res["rows"]) == 1,
          "syntax error sent back to the LLM, then fixed")

    print("\n4. Prompt v3 (fixes for the errors of the Colab run)")
    types = bot.all_types
    check(g.unknown_relationship_types("MATCH (c)-[r:KILLED]->(b {name: 'Boromir'}) RETURN c", types)
          == ["KILLED"], "unknown relationship type found: KILLED")
    check(g.unknown_relationship_types(
        "MATCH p = (a:Place)-[:ROUTE_TO*]->(b:Place) RETURN [n IN nodes(p) | n.name] AS route", types) == [],
        "ROUTE_TO* and a list comprehension are not reported")
    check(g.unknown_relationship_types(
        "MATCH (n)-[:INSTANCE_OF]->(k:Class)-[:subClassOf*0..]->(:Class {label: 'Character'}) RETURN k", types)
        == [], "ontology relationship types are known")
    check(g.unknown_relationship_types("MATCH (a)-[r:MEMBER_OF|LEADS]->(g:Group) RETURN a", types) == [],
          "alternatives MEMBER_OF|LEADS are known")
    check(g.is_none_reply("NONE") and g.is_none_reply("```\nNONE\n```") and not g.is_none_reply("MATCH (n) RETURN n"),
          "NONE replies are recognised")
    check("Example 4" in bot.text2cypher_prompt("x", "v3"), "prompt v3 formats (braces escaped)")

    killed = "MATCH (c:Character)-[:KILLED]->(b:Character {name: 'Boromir'}) RETURN c.name AS killer"
    replies = iter([killed, "NONE"])  # only two LLM calls: no answer call is needed
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Who killed Boromir?", "v3")
    check(res["attempts"][0].get("note", "").startswith("not run") and res["attempts"][1]["llm_cypher"] == "NONE"
          and res["answer"] == g.NOT_IN_GRAPH and res["provenance"]["kind"] == "none",
          "v3: invented KILLED is not run, the retry answers NONE -> 'not in the graph', provenance none")
    replies = iter([killed, killed])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Who killed Boromir?", "v3")
    check(len(res["attempts"]) == 2 and res["answer"] == g.NOT_IN_GRAPH, "v3: KILLED twice -> 'not in the graph'")
    nobody = "MATCH (c:Character {name: 'nobody'}) RETURN c.name AS name"
    replies = iter([nobody, nobody, "The graph does not contain this."])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Who is nobody?", "v3")
    check(len(res["attempts"]) == 2 and res["attempts"][1].get("note", "").startswith("same query")
          and res["provenance"]["kind"] == "none", "v3: a retry that repeats the query is not run again")
    replies = iter(["MATCH (x {name: 'Aragorn'}) OPTIONAL MATCH (x)-[r]-(y) WHERE NOT y:Resource "
                    "RETURN properties(x) AS properties, type(r) AS relation, r.inferred AS inferred, "
                    "y.name AS related_to", "Aragorn ..."])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask("Who is Aragorn?", "v3")
    ref1 = bot.run_query(QUESTIONS[0]["reference"])[1]
    check(len(res["rows"]) == 9 and g.auto_check(res["rows"], ref1)["verdict"] == "match"
          and res["provenance"]["kind"] == "explicit + inferred",
          "v3 entity pattern (Example 3) on Aragorn: membership + 8 companions, explicit + inferred")
    replies = iter([QUESTIONS[10]["reference"], "11 characters ..."])
    res = g.GraphRAGBot(driver, lambda prompt: next(replies), database=db).ask(QUESTIONS[10]["question"], "v3")
    check(res["provenance"]["kind"] == "explicit" and set(res["provenance"]["explicit_types"])
          == {"INSTANCE_OF", "subClassOf"}, "ontology query: provenance explicit (INSTANCE_OF, subClassOf)")
    raw, _ = bot.run_query("MATCH (x {name: 'Gimli'})-[r]-(y:Character) "
                           "RETURN collect({relation: type(r), inferred: r.inferred}) AS links")
    check(g.provenance("MATCH (x)-[r]-(y) RETURN collect(r)", raw, types, bot.inferred_rules)["kind"]
          == "inferred", "provenance also reads type names and inferred flags inside maps")

    print("\n5. Whole test run with the ReferenceLLM stand-in")
    results = run_tests(bot, versions=("v1", "v2", "v3"))
    print(summary(results))
    check(all(r["auto_check"]["verdict"] in ("match", "manual") for r in results), "all reference answers match")
    for r in results:
        if r["version"] in ("v2", "v3"):
            check(r["provenance"]["kind"] in r["accepted_provenance"],
                  f"[{r['version']}] Q{r['id']} provenance {r['provenance']['kind']} "
                  f"(expected {r['expected_provenance']})")
    print("\nExample turn:")
    g.show(next(r for r in results if r["id"] == 7 and r["version"] == "v2"))

    driver.close()
    print(f"\n{'ALL CHECKS PASSED' if not failures else f'{len(failures)} FAILED: ' + '; '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
