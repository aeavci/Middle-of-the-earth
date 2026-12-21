"""Part B, step 3 - Integration: write the Wikidata facts into the Neo4j Knowledge Graph.

Input : wikidata/entity_links.csv (step 1), wikidata/wikidata_raw.json (step 2)
Output: the graph in Neo4j (NEO4J_* settings in .env, as for scripts/build_kg.py)
        wikidata/integration_report.md  (linking table + what was added / confirmed)

Run it AFTER scripts/build_kg.py (LPG + ontology + inference rules).

Three provenance types after this step:
  explicit  relationships we wrote by hand          (no inferred, no source property)
  inferred  relationships created by rules R1-R3    (inferred: true)
  external  relationships imported from Wikidata    (source: "wikidata", property: "Pxx")

What is written:
  1. Node properties   wikidata_id, wd_description, wd_aliases, wd_instance_of, wd_gender, wd_universe_qids
  2. Work nodes        (:Work {source: "wikidata"}) for the main Tolkien books, and
                       (node)-[:APPEARS_IN {source: "wikidata", property: "P1441"}]->(work)
  3. Relationships     a Wikidata relation between two of our nodes is mapped (MAPPING below):
     - if we already have the same fact (explicit), nothing is duplicated: the explicit
       relationship gets wikidata_confirmed: true  -> agreement between our graph and Wikidata
     - otherwise, mode "add": a new relationship tagged source: "wikidata",
       only if both ends have the labels the ontology expects (domain / range);
       mode "confirm": nothing is added. Used for MEMBER_OF, LOCATED_IN, FOUGHT_IN,
       ATTENDED, TOOK_PLACE_IN, PART_OF: they feed rules R1-R3 and the test set,
       so external facts must not change what the rules infer.
     - properties not in MAPPING (ethnic group, shares border, ...) are reported only:
       a bigger schema costs tokens and accuracy in Text2Cypher.

The script can be run again: it first removes everything a previous run added.

Run:  python wikidata/03_integrate.py
"""
import csv
import json
import os
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

DIR = Path(__file__).resolve().parent
ROOT = DIR.parent

CHAR, PLACE, GROUP, ART, EVENT = "Character", "Place", "Group", "Artifact", "Event"
FAMILY = ["PARENT_OF", "MARRIED_TO", "SISTER_OF", "SIBLING_OF", "NIECE_OF",
          "DESCENDANT_OF", "HEIR_OF", "ENGAGED_TO"]

# property: (type to add or confirm, flip direction?, symmetric?, mode,
#            explicit types that count as "same fact", allowed source labels, allowed target labels)
MAPPING = {
    "P22":   ("PARENT_OF",  True,  False, "add",     ["PARENT_OF"], [CHAR], [CHAR]),      # father
    "P25":   ("PARENT_OF",  True,  False, "add",     ["PARENT_OF"], [CHAR], [CHAR]),      # mother
    "P40":   ("PARENT_OF",  False, False, "add",     ["PARENT_OF"], [CHAR], [CHAR]),      # child
    "P26":   ("MARRIED_TO", False, True,  "add",     ["MARRIED_TO"], [CHAR], [CHAR]),     # spouse
    "P3373": ("SIBLING_OF", False, True,  "add",     ["SISTER_OF", "SIBLING_OF"], [CHAR], [CHAR]),
    "P1038": ("RELATIVE_OF", False, True, "add",     FAMILY + ["RELATIVE_OF"], [CHAR], [CHAR]),
    "P7047": ("ENEMY_OF",   False, True,  "add",     ["ENEMY_OF", "FOUGHT_AGAINST", "KILLED"],
              [CHAR, GROUP], [CHAR, GROUP]),                                              # enemy
    "P157":  ("KILLED",     True,  False, "add",     ["KILLED"], [CHAR], [CHAR]),         # killed by
    "P127":  ("POSSESSED",  True,  False, "add",     ["POSSESSED", "WIELDS", "BEARS"], [CHAR], [ART]),  # owned by
    "P1830": ("POSSESSED",  False, False, "add",     ["POSSESSED", "WIELDS", "BEARS"], [CHAR], [ART]),  # owner of
    "P520":  ("WIELDS",     False, False, "add",     ["WIELDS", "POSSESSED"], [CHAR], [ART]),           # armament
    "P551":  ("LIVES_IN",   False, False, "add",     ["LIVES_IN"], [CHAR], [PLACE]),      # residence
    # confirm only: these types feed the inference rules or the test set
    "P463":  ("MEMBER_OF",  False, False, "confirm", ["MEMBER_OF"], [], []),              # member of
    "P706":  ("LOCATED_IN", False, False, "confirm", ["LOCATED_IN"], [], []),             # located in physical feature
    "P131":  ("LOCATED_IN", False, False, "confirm", ["LOCATED_IN"], [], []),             # located in admin. entity
    "P276":  ("LOCATED_IN", False, False, "confirm", ["LOCATED_IN", "TOOK_PLACE_IN"], [], []),  # location
    "P710":  ("FOUGHT_IN",  True,  False, "confirm", ["FOUGHT_IN", "ATTENDED"], [], []),  # participant
    "P1344": ("FOUGHT_IN",  False, False, "confirm", ["FOUGHT_IN", "ATTENDED"], [], []),  # participant in
    "P607":  ("FOUGHT_IN",  False, False, "confirm", ["FOUGHT_IN"], [], []),              # participated in conflict
    "P361":  ("PART_OF",    False, False, "confirm", ["PART_OF", "LOCATED_IN", "MEMBER_OF"], [], []),  # part of
    "P527":  ("PART_OF",    True,  False, "confirm", ["PART_OF", "LOCATED_IN", "MEMBER_OF"], [], []),  # has part
}

# Works kept as :Work nodes (P1441 present in work). Film, game and TV items are left out.
WORKS = ["The Hobbit", "The Lord of the Rings", "The Silmarillion",
         "Unfinished Tales", "Appendices of The Lord of the Rings"]

NODE = "(n {name: $name}) WHERE NOT n:Resource"


def labels_ok(labels, allowed):
    return not allowed or any(l in labels for l in allowed)


def main():
    load_dotenv(ROOT / ".env")
    uri = os.environ["NEO4J_URI"]
    auth = (os.environ.get("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    db = os.environ.get("NEO4J_DATABASE", "neo4j")

    with (DIR / "entity_links.csv").open(encoding="utf-8") as f:
        links = list(csv.DictReader(f))
    raw = json.loads((DIR / "wikidata_raw.json").read_text(encoding="utf-8"))

    with GraphDatabase.driver(uri, auth=auth) as driver:
        driver.verify_connectivity()
        q = lambda cypher, **p: driver.execute_query(cypher, p, database_=db).records

        expected = {r["qid"]: r["node"] for r in links if r["qid"]}
        if {k: p["node"] for k, p in raw["properties"].items()} != expected:
            raise ValueError("Linking table and SPARQL snapshot disagree")
        if q("MATCH (n) WHERE NOT n:Work RETURN count(n) AS n")[0]["n"] != 140:
            raise ValueError("Use a dedicated project database after building the story graph and ontology")
        weapons = {r["name"] for r in q("MATCH (n:Artifact)-[:INSTANCE_OF]->(:Class)"
                   "-[:subClassOf*0..]->(:Class {label: 'Weapon'}) RETURN n.name AS name")}

        # 0. Undo a previous run
        q("MATCH ()-[r {source: 'wikidata'}]->() DELETE r")
        q("MATCH (w:Work) DETACH DELETE w")
        q("MATCH ()-[r]->() WHERE r.wikidata_confirmed IS NOT NULL "
          "REMOVE r.wikidata_confirmed, r.wikidata_property")
        q("MATCH (n) WHERE n.wikidata_id IS NOT NULL REMOVE n.wikidata_id, n.wd_description, "
          "n.wd_aliases, n.wd_instance_of, n.wd_gender, n.wd_universe_qids")

        # 1. Node properties
        missing = []
        for qid, p in raw["properties"].items():
            rec = q(f"MATCH {NODE} SET n.wikidata_id = $qid, n.wd_description = $d, "
                    "n.wd_aliases = $a, n.wd_instance_of = $i, n.wd_gender = $g, n.wd_universe_qids = $u RETURN labels(n) AS l",
                    name=p["node"], qid=qid, d=p["description"] or None, a=p["aliases"] or None,
                    i=p["instance_of"] or None, u=p.get("universe_qids") or None,
                    g=(p["gender"][0] if p["gender"] else None))
            if not rec:
                missing.append(p["node"])
        labels = {r["name"]: r["l"] for r in q(
            "MATCH (n) WHERE n.wikidata_id IS NOT NULL RETURN n.name AS name, labels(n) AS l")}
        print(f"1. properties set on {len(labels)} nodes" + (f", not found in Neo4j: {missing}" if missing else ""))

        # 2. Works and APPEARS_IN
        appears = 0
        for p in raw["properties"].values():
            for w in p["present_in_work"]:
                if w in WORKS:
                    q("MERGE (w:Work {name: $w}) SET w.source = 'wikidata' "
                      f"WITH w MATCH {NODE} "
                      "MERGE (n)-[r:APPEARS_IN]->(w) SET r.source = 'wikidata', r.property = 'P1441'",
                      w=w, name=p["node"])
                    appears += 1
        print(f"2. {len(WORKS)} Work nodes, {appears} APPEARS_IN relationships")

        # 3. Relationships
        stats = Counter()
        detail = []
        seen = set()
        for rel in raw["relations"]:
            prop = rel["property"]
            if prop not in MAPPING:
                stats[("not integrated", f"{prop} {rel['property_label']}")] += 1
                continue
            rtype, flip, sym, mode, same, src_ok, dst_ok = MAPPING[prop]
            a, b = (rel["target"], rel["source"]) if flip else (rel["source"], rel["target"])
            if sym and a > b:
                a, b = b, a                       # one relationship per pair
            key = (rtype, a, b)  # Deduplicate before normalizing non-weapon equipment.
            # P520 covers equipment. Reserve WIELDS for instances of Weapon.
            if prop == "P520" and b not in weapons:
                rtype = "POSSESSED"
            if key in seen:                       # e.g. P22 father and P40 child give the same fact
                continue
            seen.add(key)

            # same fact already in our graph? (explicit only: no inferred, no source)
            types = "|".join(same)
            pattern = "-[r:%s]-" % types if sym or rtype in ("ENEMY_OF", "RELATIVE_OF") else "-[r:%s]->" % types
            confirmed = q(f"MATCH (x {{name: $a}}){pattern}(y {{name: $b}}) "
                          "WHERE r.inferred IS NULL AND r.source IS NULL "
                          "SET r.wikidata_confirmed = true, "
                          "r.wikidata_property = coalesce(r.wikidata_property, []) + $prop "
                          "RETURN type(r) AS actual, startNode(r).name AS first_name, endNode(r).name AS last_name", a=a, b=b, prop=prop)
            if confirmed:
                for record in confirmed:
                    actual = record["actual"]
                    stats[("confirmed", actual)] += 1
                    detail.append(f"| confirmed | {record['first_name']} | {actual} | {record['last_name']} | {prop} {rel['property_label']} |")
            elif mode == "confirm":
                stats[("new in Wikidata, not added (rule input)", rtype)] += 1
            elif not (labels_ok(labels.get(a, []), src_ok) and labels_ok(labels.get(b, []), dst_ok)):
                stats[("rejected (domain/range)", rtype)] += 1
                detail.append(f"| rejected (domain/range) | {a} | {rtype} | {b} | {prop} {rel['property_label']} |")
            else:
                q(f"MATCH (x {{name: $a}}), (y {{name: $b}}) WHERE NOT x:Resource AND NOT y:Resource "
                  f"MERGE (x)-[r:{rtype} {{source: 'wikidata'}}]->(y) "
                  "SET r.property = $prop, r.property_label = $label",
                  a=a, b=b, prop=prop, label=rel["property_label"])
                stats[("added", rtype)] += 1
                detail.append(f"| added | {a} | {rtype} | {b} | {prop} {rel['property_label']} |")

        print("3. relationships:")
        for (status, t), n in sorted(stats.items()):
            print(f"   {status:42} {t:45} {n}")

        coverage = q("MATCH (n) WHERE n.wikidata_id IS NOT NULL "
                     "OPTIONAL MATCH (n)-[r {source:'wikidata'}]-() "
                     "RETURN n.name AS name, n.wikidata_id AS qid, "
                     "size([key IN keys(n) WHERE key STARTS WITH 'wd_' AND n[key] <> []]) AS fields, "
                     "count(DISTINCT r) AS edges ORDER BY n.name")
        if len(coverage) != len(expected) or any(r["fields"] + r["edges"] < 2 for r in coverage):
            raise ValueError("Incomplete enrichment. Check per-node fields and source-tagged edges.")
        totals = q("MATCH ()-[r]->() RETURN CASE WHEN r.source = 'wikidata' THEN 'external (wikidata)' "
                   "WHEN r.inferred THEN 'inferred' ELSE 'explicit (incl. ontology)' END AS provenance, "
                   "count(*) AS n ORDER BY provenance")
        print("\nRelationships by provenance:")
        for r in totals:
            print(f"   {r['provenance']:28} {r['n']}")

    # Report
    lines = ["# Wikidata integration report", "",
             "## Entity linking table", "",
             "| Node | Label | QID | Wikidata label | Method | Note |", "|---|---|---|---|---|---|"]
    for r in links:
        lines.append(f"| {r['node']} | {r['label']} | {r['qid'] or '-'} | {r['wikidata_label']} | "
                     f"{r['method'] if r['qid'] else 'not linked'} | {r['note']} |")
    lines += ["", "## Relationships", "", "| Status | Type | Count |", "|---|---|---|"]
    lines += [f"| {s} | {t} | {n} |" for (s, t), n in sorted(stats.items())]
    lines += ["", "## Detail", "", "| Status | From | Type | To | Wikidata property |", "|---|---|---|---|---|"]
    lines += sorted(detail)
    lines += ["", "## Enrichment by linked node", "",
              "Fields count populated wd_ properties, excluding the linking QID. Edges count incident relationships "
              "with source wikidata. Confirmations use the stored graph type. A mapped Wikidata property may "
              "support a broader or narrower concept than the stored type.", "",
              "| Node | QID | Fields | Edges | Total |", "|---|---|---:|---:|---:|"]
    lines += [f"| {r['name']} | {r['qid']} | {r['fields']} | {r['edges']} | {r['fields'] + r['edges']} |"
              for r in coverage]
    (DIR / "integration_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nwritten: wikidata/integration_report.md")


if __name__ == "__main__":
    main()
