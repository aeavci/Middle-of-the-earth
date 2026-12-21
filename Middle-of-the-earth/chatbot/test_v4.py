"""Offline tests of prompt v4: no Neo4j, no LLM. Usage: python chatbot/test_v4.py

ExportGraph reads export/lotr_kg_export.cypher and answers the fixed queries of pruning.py in
Python, so entity linking, pruning, provenance and the retry logic are tested on the real data.
The Cypher itself is not run here.
"""
import re
import sys
from pathlib import Path

from neo4j import graph as ng

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import graphrag as g  # noqa: E402
import pruning as pr  # noqa: E402
from compare_schema import comparison_table, load_questions, prompt_sizes, run_comparison  # noqa: E402

failures = []


def check(cond, label):
    print(("  ok    " if cond else "  FAIL  ") + label)
    if not cond:
        failures.append(label)


def parse_props(text):
    out = {}
    for k, v in re.findall(r"(\w+): (\[(?:'(?:[^'\\]|\\.)*'(?:, )?)*\]|'(?:[^'\\]|\\.)*'|[\w.]+)", text or ""):
        strings = [re.sub(r"\\(.)", r"\1", s) for s in re.findall(r"'((?:[^'\\]|\\.)*)'", v)]
        out[k] = (strings if v[0] == "[" else strings[0] if v[0] == "'"
                  else v == "true" if v in ("true", "false") else int(v))
    return out


class ExportGraph:
    def __init__(self, path=HERE.parent / "export" / "lotr_kg_export.cypher"):
        self.nodes, self.rels = {}, []
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if m := re.match(r"\((\w+):([\w:]+) (\{.*\})\),?$", line):
                self.nodes[m[1]] = {"labels": m[2].split(":"), **parse_props(m[3])}
            elif m := re.match(r"\((\w+)\)-\[:(\w+)\s*(\{.*\})?\]->\((\w+)\),?$", line):
                self.rels.append((self.nodes[m[1]], m[2], parse_props(m[3]), self.nodes[m[4]]))

    def run(self, cypher, **p):
        label = lambda n: next(x for x in n["labels"] if x != "Resource")  # noqa: E731
        lpg = lambda n: "Resource" not in n["labels"]  # noqa: E731
        if cypher == pr.Q_ENTITIES:
            return [{"name": n["name"], "label": label(n), "alias": n.get("alias"), "wd_aliases": n.get("wd_aliases")}
                    for n in self.nodes.values() if lpg(n)]
        if cypher == pr.Q_CLASSES:
            return [{"name": n["label"]} for n in self.nodes.values() if label(n) == "Class"]
        if cypher == pr.Q_NODE_PROPS:
            props = {}
            for n in self.nodes.values():
                props.setdefault(label(n), set()).update(n.keys() - {"labels"})
            return [{"label": k, "props": list(v)} for k, v in props.items()]
        if cypher == pr.Q_REL_PROPS:
            props = {}
            for _, t, rp, _ in self.rels:
                props.setdefault(t, set()).update(rp)
            return [{"type": t, "props": list(v)} for t, v in props.items() if v]
        if cypher == pr.Q_PATTERNS:
            return [{"src": label(a), "type": t, "dst": label(b), "origin": g.origin_of(rp), "n": 1}
                    for a, t, rp, b in self.rels]
        if cypher == pr.Q_RULES:
            rules = {}
            for _, t, rp, _ in self.rels:
                if rp.get("inferred"):
                    rules.setdefault(t, set()).add(rp["rule"])
            return [{"type": t, "rules": list(v)} for t, v in rules.items()]
        lpg_rels = [r for r in self.rels if lpg(r[0]) and lpg(r[3])]
        name = lambda n: n.get("name")  # noqa: E731  (ontology nodes have a label, not a name)
        names = set(p["names"])
        if cypher == pr.Q_TOUCHING:
            return [{"type": t} for t in sorted({t for a, t, _, b in lpg_rels if {a["name"], b["name"]} & names})]
        need = {pr.Q_FACTS_BETWEEN: 2, pr.Q_FACTS_TOUCHING: 1}[cypher]
        return [{"from": name(a), "type": t, "to": name(b), "origin": g.origin_of(rp),
                 "confirmed": rp.get("wikidata_confirmed", False)} for a, t, rp, b in self.rels
                if t in p["types"] and (name(a) in names) + (name(b) in names) >= need]


def make_bot(graph, replies, results=()):
    """A bot with scripted LLM replies and query results. bot.prompts and bot.queries keep the log."""
    bot = g.GraphRAGBot.__new__(g.GraphRAGBot)
    bot.info = pr.GraphInfo(graph.run)
    bot.all_types, bot.inferred_rules = set(bot.info.patterns), bot.info.rules
    bot.prompts, bot.queries = [], []
    replies, results = iter(replies), iter(results)

    def llm(prompt):
        bot.prompts.append(prompt)
        return next(replies)

    def run_query(cypher):
        bot.queries.append(cypher)
        rows = next(results)
        return rows, [{k: g.to_jsonable(v) for k, v in r.items()} for r in rows]
    bot.llm, bot.run_query = llm, run_query
    return bot


def main():
    graph = ExportGraph()
    info = pr.GraphInfo(graph.run)
    questions = load_questions()

    print("1. Entity linking")
    check(len(info.labels) == 88 and len(info.patterns) == 46, "88 names (83 + 5 books), 46 relationship types")
    linked = [n for n in graph.nodes.values() if n.get("wikidata_id")]
    check(len(linked) == 81 and all(n.get("wd_instance_of") and
          "Q81738" in n.get("wd_universe_qids", []) for n in linked),
          "81 linked nodes have P31 and P1080")
    check(all(b.get("category") == "Weapon" for a, t, p, b in graph.rels if t == "WIELDS"),
          "Only weapons are WIELDS targets")
    for text, expected in [
        ("Who is Strider?", ["Aragorn"]), ("Is Sam Frodo's gardener?", ["Samwise Gamgee", "Frodo Baggins"]),
        ("From the Shire to Lothlorien", ["The Shire", "Lothlórien"]),
        ("Who fought in the Battle of Helm's Deep?", ["Battle of Helm's Deep"]),
        ("Helm’s Deep or the Pelennor Fields?", ["Helm's Deep", "Battle of Helm's Deep", "Battle of the Pelennor Fields"]),
        ("Does he appear in Lord of the Rings?", []), ("Who appears in The Lord of the Rings?", ["The Lord of the Rings"]),
        ("Which Hobbits are in the Fellowship?", ["Fellowship of the Ring"]), ("Who had the Ring?", ["One Ring"]),
        ("Who leads the Rohirrim?", ["Rohirrim"]), ("Who is the king?", []),
    ]:
        check(info.link(text) == expected, f"{text} -> {info.link(text)}")
    check(info.unresolved("Who is Tom Bombadil?") == ["tom", "bombadil"], "unknown names are noticed")
    check(all(not info.unresolved(q["question"]) for q in questions), "no unknown name in the test set")

    print("\n2. Pruning keeps what the reference query needs")
    for q in questions:
        s, cypher = info.prune(q["question"]), q["reference_cypher"]
        types = g.relationship_types_in_query(cypher, info.patterns)
        labels = set(re.findall(r"\(\w*:(\w+)", cypher))
        props = set(re.findall(r"\b[a-z]\.(\w+)", cypher)) - {"name", "inferred", "via", "wikidata_id"}
        shown = set(re.findall(r"\(:(\w+)", s["text"]))
        check(s["mode"] == "pruned" and types <= set(s["types"]) and labels <= shown
              and all(re.search(rf"\b{p}\b", s["text"]) for p in props),
              f"Q{q['id']:>2} {len(s['types']):>2} of 46 types [{s['reason']}]")
    check(info.prune("Who is Faramir?")["text"].count("wd_") == 0, "no wd_ property outside Wikidata questions")
    check("wd_aliases" in info.prune("What is Gandalf also called, according to Wikidata?")["text"], "wd_ kept if needed")
    check(info.prune("What is the weather like?")["mode"] == "full", "nothing relevant -> full schema")
    check("'Aragorn'" in info.prune("Who married Tom Bombadil?")["text"], "unknown name -> all entity names kept")

    print("\n3. Routes and paths")
    route_q = "Which route leads from the Shire to Lothlórien?"
    check(info.prune(route_q)["types"] == ["ROUTE_TO", "WITHIN"], "route question: ROUTE_TO (and WITHIN) only")
    for text, expected in [("How can one get from Bree to Mordor?", True), ("Path from Moria to Mordor", True),
                           ("Who led the Fellowship to Mordor?", False), ("How is Bilbo connected to Mordor?", False)]:
        check(info.is_route(text) == expected, f"is_route({text}) = {expected}")
    shortcut = "MATCH p = shortestPath((a:Place {name: 'The Shire'})-[*]-(b:Place {name: 'Lothlórien'})) RETURN p"
    good = questions[7]["reference_cypher"]
    bot = make_bot(graph, [shortcut, good, "The Shire, Bree, ..."], [[{"route": ["The Shire", "Bree"], "hops": 5}]])
    res = bot.ask(route_q)
    check(bot.queries == [good] and res["attempts"][0]["note"].startswith("not run: a route"),
          "shortest path over any type is refused, the retry uses ROUTE_TO")
    check(res["provenance"]["kind"] == "explicit", "route: explicit")

    G = ng.Graph()

    def node(i, name):
        return ng.Node(G, str(i), i, ["X"], {"name": name})

    def rel(i, a, t, b, **props):
        r = G.relationship_type(t)(G, str(i), i, props)
        r._start_node, r._end_node = a, b
        return r
    bilbo, ring, sauron = node(1, "Bilbo Baggins"), node(2, "One Ring"), node(3, "Sauron")
    path = ng.Path(bilbo, rel(11, bilbo, "POSSESSED", ring), rel(12, sauron, "CREATED", ring))
    check(g.to_jsonable(path)["_path"] == ["Bilbo Baggins", "-[POSSESSED]->", "One Ring", "<-[CREATED]-", "Sauron"],
          "a path followed backwards keeps its nodes and shows the stored direction")
    check(g.flatten_values(g.to_jsonable(path)) >= {"possessed", "created", "sauron"}, "path types are still compared")

    print("\n4. Provenance per relationship")

    def kind(cypher, rows, question, answer):
        rows_json = [{k: g.to_jsonable(v) for k, v in r.items()} for r in rows]
        return g.provenance_v4(info, g.find_facts(info, cypher, rows), cypher, rows_json, question, answer)
    parent = "MATCH (p:Character)-[:PARENT_OF]->(c:Character {name: '%s'}) RETURN p.name AS parent"
    check(kind(parent % "Boromir", [{"parent": "Denethor"}], "Who is the father of Boromir?", "Denethor.")["kind"]
          == "explicit", "PARENT_OF Denethor -> Boromir: explicit")
    check(kind(parent % "Isildur", [{"parent": "Elendil"}], "Who is the father of Isildur?", "Elendil.")["kind"]
          == "wikidata", "PARENT_OF Elendil -> Isildur: wikidata (same type, other origin)")
    q = "MATCH (a:Character {name: 'Faramir'})-[r]-(b:Character {name: 'Éowyn'}) RETURN type(r) AS relation"
    p = kind(q, [{"relation": "ENGAGED_TO"}, {"relation": "MARRIED_TO"}], "How are Faramir and Éowyn related?",
             "They are engaged and, according to Wikidata, married.")
    check(p["kind"] == "explicit + wikidata" and p["wikidata_types"] == ["MARRIED_TO"], f"mixed answer: {p['text']}")
    facts = [f for f in graph.run(pr.Q_FACTS_TOUCHING, names=["Faramir"], types=list(info.patterns))
             if f["type"] != "APPEARS_IN"]
    rows = [{"properties": {"name": "Faramir", "race": "Man", "title": "Steward of Gondor and Prince of Ithilien",
                            "wd_gender": "male"},
             "relationships": [{"from": f["from"], "relation": f["type"], "to": f["to"],
                                "inferred": f["origin"] == "inferred" or None,
                                "source": "wikidata" if f["origin"] == "wikidata" else None} for f in facts]}]
    q = "MATCH (x:Character {name: 'Faramir'}) OPTIONAL MATCH (x)-[r]-(y) RETURN properties(x) AS properties, 1 AS n"
    check(kind(q, rows, "Who is Faramir?", "Faramir is a Man, son of Denethor.")["kind"] == "explicit",
          "entity question: only the facts named in the answer count")
    check(kind(q, rows, "Who is Faramir?", "Faramir is a Man; according to Wikidata he lives in Ithilien.")["kind"]
          == "explicit + wikidata", "entity question that uses a Wikidata fact")
    p = kind("MATCH (c:Character)-[:LIVES_IN]->(p:Place {name: 'The Shire'}) RETURN count(c) AS n", [{"n": 5}],
             "How many characters live in the Shire?", "5")
    check(p["kind"] == "explicit", "count over a mixed type: origin of the relationships of that place")
    p = kind("MATCH (c:Character {name: 'Bilbo Baggins'})-[r:LIVES_IN]->(p:Place) WHERE r.source = 'wikidata' "
             "RETURN count(p) AS n", [{"n": 2}], "How many homes has Bilbo, according to Wikidata?", "Two.")
    check(p["kind"] == "wikidata", "count filtered on source = 'wikidata'")
    p = kind("MATCH (c:Character {name: 'Gandalf'}) RETURN c.wd_aliases AS aliases", [{"aliases": ["Mithrandir"]}],
             "Other names of Gandalf?", "Mithrandir")
    check(p["kind"] == "wikidata", "Wikidata node property")
    p = kind("MATCH (c:Character {name: 'Gandalf'}) RETURN c.race AS race", [{"race": "Wizard"}], "Race?", "A Wizard")
    check(p["kind"] == "explicit", "own node property")
    p = kind("", [{"p": path}], "How is Bilbo connected to Sauron?", "Through the One Ring.")
    check(p["kind"] == "explicit" and p["explicit_types"] == ["CREATED", "POSSESSED"], "origins read from a path")
    for q in questions:
        p = kind(q["reference_cypher"], q["reference_rows"], q["question"], q["gold_answer"])
        check(p["kind"] == q["provenance"], f"Q{q['id']:>2} {p['kind']:<9} {p['text'][12:130]}")

    print("\n5. Query repairs")
    check(g.add_labels("MATCH (a {name: 'Aragorn'})-[r]-(b { name: \"Helm's Deep\" }) RETURN a", info.labels)[0]
          == "MATCH (a:Character {name: 'Aragorn'})-[r]-(b:Place { name: \"Helm's Deep\" }) RETURN a", "labels added")
    kept = "MATCH (a:Character {name: 'Aragorn'}), (x {name: 'nobody'}) RETURN a"
    check(g.add_labels(kept, info.labels) == (kept, False), "existing labels and unknown names untouched")
    und = lambda c: g.undirect_symmetric(c, g.SYMMETRIC_TYPES_V4)[0]  # noqa: E731
    check(und("(a)-[r:MARRIED_TO|ENGAGED_TO]->(b)") == "(a)-[r:MARRIED_TO|ENGAGED_TO]-(b)", "symmetric types undirected")
    check(und("(a)<-[:ENEMY_OF {source: 'wikidata'}]-(b)") == "(a)-[:ENEMY_OF {source: 'wikidata'}]-(b)", "with a map")
    check(und("(a)-[:MARRIED_TO|PARENT_OF]->(b)") == "(a)-[:MARRIED_TO|PARENT_OF]->(b)", "mixed pattern untouched")

    check(g.undirect_symmetric("(a)<-[r:COMPANION_OF {inferred: true}]-(b)")[0] == "(a)-[r:COMPANION_OF {inferred: true}]-(b)",
          "v2 / v3 repair unchanged")

    limited = "MATCH (c:Character)-[:FOUGHT_IN]->(:Event {name: 'Battle of the Morannon'}) RETURN c.name AS fighter"
    widened, fixed = g.include_fighting_groups("Who fought in the Battle of the Morannon?", limited)
    check(fixed and "Character|Group" in widened, "Unqualified fighter list includes groups")
    check(not g.include_fighting_groups("Which characters fought in the battle?", limited)[1],
          "Keep a character-only question restricted to characters")

    print("\n6. Whole flow")
    q16 = questions[15]
    bot = make_bot(graph, [q16["reference_cypher"], q16["gold_answer"]], [q16["reference_rows"]])
    res = bot.ask(q16["question"])
    check(res["provenance"]["kind"] == "wikidata" and "According to Wikidata" in res["final_answer"], "Q16: wikidata")
    check("From Wikidata in this result: APPEARS_IN" in bot.prompts[1], "the answer prompt names the Wikidata facts")
    check(len(res["usage"]["calls"]) == 2 and res["usage"]["input_tokens"] > 0, "tokens and seconds of both calls")
    bot = make_bot(graph, ["NONE", "NONE"])
    res = bot.ask("Who is the wife of Gimli?")
    check(res["answer"] == g.NOT_IN_GRAPH and len(bot.prompts[1]) > len(bot.prompts[0]),
          "NONE with the pruned schema -> asked again with the full schema -> not in the graph")
    good = "MATCH (c:Character) RETURN count(c) AS n"
    bot = make_bot(graph, ["MATCH (c:Character {name: 'x'}) RETURN c", good, "34"], [[], [{"n": 34}]])
    res = bot.ask("Who is Gimli?")
    check("Your previous query was" in bot.prompts[1] and "wd_aliases" in bot.prompts[1]
          and res["rows"] == [{"n": 34}], "no rows -> retry with the full schema and the problem")
    check(all("{{" not in p and "}}" not in p for p in bot.prompts), "prompt braces are correct")
    replies = [r for _ in range(2) for r in (q16["reference_cypher"], q16["gold_answer"])]
    bot = make_bot(graph, replies, [q16["reference_rows"]] * 3)
    runs = run_comparison(bot, [q16], repeats=1, pause=0)
    check({r["mode"] for r in runs} == {"full", "pruned"} and all(r["check"] == "match" for r in runs)
          and "**mean**" in comparison_table(runs), "full / pruned comparison runs and gives a table")
    llm = g.LLM(lambda prompt: ("ok", (7, 1)))
    check(llm("hi") == "ok" and llm.last["input_tokens"] == 7, "provider token counts are used when reported")

    print("\n7. Prompt size on the test set (token estimate, no LLM)")
    sizes = prompt_sizes(bot, questions)
    for s in sizes:
        f, p = s["full"], s["pruned"]
        print(f"  Q{s['id']:>2} schema {f['schema_tokens']} -> {p['schema_tokens']:>4}   prompt {f['prompt_tokens']} -> "
              f"{p['prompt_tokens']}")
    mean = lambda m, k: sum(s[m][k] for s in sizes) / len(sizes)  # noqa: E731
    for k in ("schema_tokens", "prompt_tokens"):
        print(f"  mean {k}: {mean('full', k):.0f} -> {mean('pruned', k):.0f} "
              f"({100 * (mean('pruned', k) / mean('full', k) - 1):+.0f}%), {g.count_tokens('x')[1]}")

    print(f"\n{'ALL CHECKS PASSED' if not failures else f'{len(failures)} FAILED: ' + '; '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
