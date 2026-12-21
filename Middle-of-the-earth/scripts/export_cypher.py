"""Export the whole Knowledge Graph from Neo4j as a readable Cypher file.

Writes export/lotr_kg_export.cypher: every node and relationship of the
database as CREATE statements, in four sections (LPG, ontology loaded with
rdflib-neo4j, INSTANCE_OF links, relationships created by the inference rules).
Unlike apoc.export.cypher.all it needs no plugin (works on Aura) and keeps
readable variable names. Running the file on an empty database rebuilds the
same graph.

Usage: python scripts/export_cypher.py   (after scripts/build_kg.py)
"""
import datetime
import os
import re
import unicodedata
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "export" / "lotr_kg_export.cypher"
LABEL_ORDER = ["Character", "Group", "Place", "Artifact", "Event", "Work", "Class", "Property"]
KEY_ORDER = ["name", "label", "uri", "race", "category", "alias", "title", "type", "size", "comment",
             "journey", "order", "period", "inferred", "rule", "via",
             "wikidata_id", "wd_description", "wd_aliases", "wd_instance_of", "wd_gender", "wd_universe_qids",
             "source", "property", "property_label", "wikidata_confirmed", "wikidata_property"]


def literal(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "[" + ", ".join(literal(x) for x in v) + "]"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"


def props_map(props):
    if not props:
        return ""
    keys = sorted(props, key=lambda k: (KEY_ORDER.index(k) if k in KEY_ORDER else 99, k))
    return " {" + ", ".join(f"{k}: {literal(props[k])}" for k in keys) + "}"


def var_name(labels, props, used):
    base = props.get("name") or props.get("label") or "n"
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_")
    if "Class" in labels:
        base = "class_" + base
    elif "Property" in labels:
        base = "prop_" + base.lower()
    name, i = base, 2
    while name in used:
        name, i = f"{base}_{i}", i + 1
    used.add(name)
    return name


def main():
    load_dotenv(ROOT / ".env")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    driver = GraphDatabase.driver(os.environ["NEO4J_URI"],
                                  auth=(os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"]))
    nodes = driver.execute_query(
        "MATCH (n) RETURN elementId(n) AS id, labels(n) AS labels, properties(n) AS props",
        database_=database).records
    rels = driver.execute_query(
        "MATCH (a)-[r]->(b) RETURN elementId(a) AS a, elementId(b) AS b, type(r) AS type, "
        "properties(r) AS props, a:Resource AS a_res, b:Resource AS b_res", database_=database).records
    driver.close()

    def main_label(labels):
        return next((l for l in LABEL_ORDER if l in labels), labels[0])

    def creation_order(element_id):  # '4:<db id>:17' -> 17
        tail = element_id.rsplit(":", 1)[-1]
        return int(tail) if tail.isdigit() else 0

    nodes = sorted(nodes, key=lambda n: (LABEL_ORDER.index(main_label(n["labels"])), creation_order(n["id"])))
    used, var = set(), {}
    for n in nodes:
        var[n["id"]] = var_name(n["labels"], n["props"], used)

    def node_line(n):
        labels = ":".join(["Resource", main_label(n["labels"])] if "Resource" in n["labels"] else n["labels"])
        return f"  ({var[n['id']]}:{labels}{props_map(n['props'])})"

    def rel_line(r):
        return f"  ({var[r['a']]})-[:{r['type']}{props_map(r['props'])}]->({var[r['b']]})"

    work_nodes = [n for n in nodes if "Work" in n["labels"]]
    lpg_nodes = [n for n in nodes if "Resource" not in n["labels"] and "Work" not in n["labels"]]
    onto_nodes = [n for n in nodes if "Resource" in n["labels"]]
    inferred = [r for r in rels if r["props"].get("inferred") is True]
    wikidata = [r for r in rels if r["props"].get("source") == "wikidata"]
    instance_of = [r for r in rels if r["type"] == "INSTANCE_OF"]
    ontology = [r for r in rels if r["a_res"] and r["b_res"]]
    lpg = [r for r in rels if r not in inferred and r not in instance_of and r not in ontology
           and r not in wikidata]
    sort_rels = lambda rs: sorted(rs, key=lambda r: (r["type"], var[r["a"]], var[r["b"]]))  # noqa: E731

    sections = [
        (f"1. LPG nodes (Task 1): {len(lpg_nodes)}", [node_line(n) for n in lpg_nodes]),
        (f"2. Ontology nodes (Task 2, loaded from ontology/lotr_ontology.ttl with rdflib-neo4j): "
         f"{len(onto_nodes)}", [node_line(n) for n in onto_nodes]),
        (f"3. LPG relationships (Task 1, explicit): {len(lpg)}", [rel_line(r) for r in sort_rels(lpg)]),
        (f"4. Ontology relationships (subClassOf, domain, range): {len(ontology)}",
         [rel_line(r) for r in sort_rels(ontology)]),
        (f"5. INSTANCE_OF links (Task 2, cypher/02_instance_of.cypher): {len(instance_of)}",
         [rel_line(r) for r in sort_rels(instance_of)]),
        (f"6. Inferred relationships (Task 2, rules R1-R3 in cypher/04_inference.cypher, inferred: true): "
         f"{len(inferred)}", [rel_line(r) for r in sort_rels(inferred)]),
        (f"7. Wikidata Work nodes (wikidata/03_integrate.py, source: 'wikidata'): {len(work_nodes)}",
         [node_line(n) for n in work_nodes]),
        (f"8. Wikidata relationships (wikidata/03_integrate.py, source: 'wikidata'): {len(wikidata)}",
         [rel_line(r) for r in sort_rels(wikidata)]),
    ]
    sections = [(t, l) for t, l in sections if l]
    out = [
        "// The Lord of the Rings Knowledge Graph - full Cypher export",
        f"// Exported from Neo4j by scripts/export_cypher.py on {datetime.date.today().isoformat()}.",
        f"// {len(nodes)} nodes, {len(rels)} relationships = LPG + ontology + INSTANCE_OF + inference"
        " + Wikidata enrichment.",
        "// Wikidata node properties (wikidata_id, wd_*) are on the LPG nodes; range indexes at the end.",
        "// Run only on an empty, dedicated database.",
        "// Statement 1 is the constraint created by rdflib-neo4j; statement 2 is a single CREATE",
        "// (the variables only exist inside one statement).",
        "",
        "CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS FOR (r:Resource) REQUIRE r.uri IS UNIQUE;",
        "",
        "CREATE",
    ]
    body = []
    for title, lines in sections:
        body.append(f"  // {title}")
        body += [l + "," for l in lines]
    body[-1] = body[-1].rstrip(",")
    out += body + [";", ""]
    index_file = ROOT / "cypher" / "05_indexes.cypher"
    if index_file.exists():
        out += ["// Range indexes (cypher/05_indexes.cypher)"]
        out += re.findall(r"^CREATE RANGE INDEX[^;]+;", index_file.read_text(encoding="utf-8"), re.M)
        out += [""]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUT} ({len(nodes)} nodes, {len(rels)} relationships: {len(lpg)} LPG, "
          f"{len(ontology)} ontology, {len(instance_of)} INSTANCE_OF, {len(inferred)} inferred, "
          f"{len(wikidata)} Wikidata)")


if __name__ == "__main__":
    main()
