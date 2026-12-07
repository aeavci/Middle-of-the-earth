"""Task 3 - Test questions, reference queries and the test runner.

12 questions, 7 question types. Each has a hand-written reference query
(checked on the graph); the chatbot's result is compared with it
automatically (graphrag.auto_check) to help the error analysis. The final
correct / wrong verdict in the report is still decided by a person.
"""
import datetime
import json
import re
import time

from graphrag import auto_check

QUESTIONS = [
    {"id": 1, "type": "Entity information", "expected": "explicit",
     "accept": ["explicit + inferred"],  # an answer that also lists his (inferred) companions is fine
     "question": "Who is Aragorn?",
     "reference": "MATCH (c:Character {name: 'Aragorn'}) "
                  "OPTIONAL MATCH (c)-[:MEMBER_OF]->(g:Group) "
                  "RETURN c.name AS name, c.race AS race, c.alias AS alias, collect(g.name) AS member_of"},
    {"id": 2, "type": "Entity information", "expected": "explicit",
     "question": "What do we know about the One Ring?",
     "reference": "MATCH (r:Artifact {name: 'One Ring'}) "
                  "OPTIONAL MATCH (r)-[:FORGED_IN]->(p:Place) "
                  "OPTIONAL MATCH (c:Character)-[rel]->(r) "
                  "RETURN r.name AS artifact, r.type AS type, p.name AS forged_in, "
                  "collect(c.name) AS characters"},
    {"id": 3, "type": "Relationship", "expected": "explicit + inferred",
     "question": "What is the relationship between Sam and Frodo?",
     "reference": "MATCH (:Character {name: 'Samwise Gamgee'})-[r]-(:Character {name: 'Frodo Baggins'}) "
                  "RETURN type(r) AS relation"},
    {"id": 4, "type": "Relationship", "expected": "inferred",
     "question": "Are Legolas and Gimli companions?",
     "reference": "MATCH (:Character {name: 'Legolas'})-[r:COMPANION_OF]-(:Character {name: 'Gimli'}) "
                  "RETURN count(r) > 0 AS are_companions"},
    {"id": 5, "type": "Path-finding", "expected": "explicit",
     "question": "How can one get from the Shire to Mordor?",
     "reference": "MATCH p = (:Place {name: 'The Shire'})-[:ROUTE_TO*]->(:Place {name: 'Mordor'}) "
                  "RETURN [n IN nodes(p) | n.name] AS route"},
    {"id": 6, "type": "Path-finding", "expected": "explicit",
     "question": "How is Bilbo connected to Mordor?",
     "reference": "MATCH p = shortestPath((:Character {name: 'Bilbo Baggins'})-[*]-(:Place {name: 'Mordor'})) "
                  "WHERE none(n IN nodes(p) WHERE n:Resource) "
                  "RETURN [n IN nodes(p) | n.name] AS nodes, [r IN relationships(p) | type(r)] AS relations"},
    {"id": 7, "type": "Listing", "expected": "inferred",
     "question": "Who are Gimli's companions?",
     "reference": "MATCH (:Character {name: 'Gimli'})-[:COMPANION_OF]-(c:Character) "
                  "RETURN c.name AS companion ORDER BY companion"},
    {"id": 8, "type": "Listing", "expected": "explicit",
     "question": "Which members of the Fellowship are Hobbits?",
     "reference": "MATCH (c:Character {race: 'Hobbit'})-[:MEMBER_OF]->(:Group {name: 'Fellowship of the Ring'}) "
                  "RETURN c.name AS hobbit ORDER BY hobbit"},
    {"id": 9, "type": "Comparison", "expected": "explicit",
     "question": "Are there more Hobbits or Men in the Fellowship?",
     "reference": "MATCH (c:Character)-[:MEMBER_OF]->(:Group {name: 'Fellowship of the Ring'}) "
                  "WHERE c.race IN ['Hobbit', 'Man'] RETURN c.race AS race, count(*) AS members"},
    {"id": 10, "type": "Comparison", "expected": "inferred",
     "question": "Who has more companions, Frodo or Gandalf?",
     "reference": "MATCH (c:Character)-[:COMPANION_OF]-(x:Character) "
                  "WHERE c.name IN ['Frodo Baggins', 'Gandalf'] "
                  "RETURN c.name AS character, count(DISTINCT x) AS companions"},
    {"id": 11, "type": "Aggregation (ontology)", "expected": "explicit",
     "question": "How many characters are in the graph, and of which kinds?",
     "reference": "MATCH (n)-[:INSTANCE_OF]->(k:Class)-[:subClassOf*0..]->(:Class {label: 'Character'}) "
                  "RETURN k.label AS kind, count(n) AS characters ORDER BY characters DESC"},
    {"id": 12, "type": "Out-of-graph", "expected": "none",
     "question": "Who killed Boromir?",
     "reference": None},  # the graph has no such fact: the bot must say so, not invent it
]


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


def run_tests(bot, versions=("v1", "v2", "v3"), questions=QUESTIONS, pause=0.0):
    results = []
    for version in versions:
        for q in questions:
            ref_rows = bot.run_query(q["reference"])[1] if q["reference"] else []
            t0 = time.time()
            res = bot.ask(q["question"], version=version)
            res.update({"id": q["id"], "type": q["type"], "expected_provenance": q["expected"],
                        "accepted_provenance": [q["expected"]] + q.get("accept", []),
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
             "| # | Prompt | Type | Question | Generated Cypher (final) | Attempts | Raw result | Answer | "
             "Provenance | Auto-check |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        rows = json.dumps(r["rows"], ensure_ascii=False)
        lines.append("| " + " | ".join([
            str(r["id"]), r["version"], r["type"], _cell(r["question"]), "`" + _cell(r["cypher"]) + "`",
            str(len(r["attempts"])), _cell(rows, 250), _cell(r["answer"]),
            r["provenance"]["kind"], r["auto_check"]["verdict"]]) + " |")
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
