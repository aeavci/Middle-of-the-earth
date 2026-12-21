"""Part B, step 2 - Data retrieval: fetch extra facts for every linked node from Wikidata.

Input : wikidata/entity_links.csv (step 1)
Output: wikidata/wikidata_raw.json  {"properties": {qid: {...}}, "relations": [...]}

Three SPARQL queries on https://query.wikidata.org/sparql, each sent ONCE for all
nodes thanks to a VALUES clause (same technique as HW2):

  Query 1 - properties of each node (attributes, become node properties in step 3)
      schema:description (en), skos:altLabel (English aliases, e.g. Mithrandir),
      P31 instance of, P21 sex or gender, P1441 present in work
  Query 3 - P1080 narrative universe, stored by QID for all linked entities.
  Query 2 - relations BETWEEN two of our linked nodes (become relationships in step 3)
      any direct claim ?s wdt:Pxx ?o where both ?s and ?o are in our graph,
      e.g. Faramir -P22 father-> Denethor, Aragorn -P26 spouse-> Arwen.

Query 2 is generic on purpose: we do not guess which properties exist, Wikidata tells us,
and we can then compare its relations with the ones we wrote by hand (agreement).

Run:  python wikidata/02_fetch_wikidata.py
"""
import csv
import json
import os
import time
from pathlib import Path

import requests

DIR = Path(__file__).resolve().parent
ENDPOINT = "https://query.wikidata.org/sparql"
CONTACT = os.environ.get("WIKIDATA_CONTACT", "university student project")
HEADERS = {"User-Agent": f"INF528-MiddleEarth-KG/1.0 ({CONTACT}) python-requests",
           "Accept": "application/sparql-results+json"}


def sparql(query):
    """POST the query (long VALUES lists do not fit in a URL); back off on 429/503."""
    for attempt in range(6):
        r = requests.post(ENDPOINT, data={"query": query}, headers=HEADERS, timeout=120)
        if r.status_code == 200:
            return r.json()["results"]["bindings"]
        retry_after = r.headers.get("Retry-After", "")
        wait = int(retry_after) if retry_after.isdigit() else 5 * 2 ** attempt
        print(f"  endpoint busy (HTTP {r.status_code}), waiting {wait}s ...")
        time.sleep(wait)
    r.raise_for_status()


def value(row, key):
    return row[key]["value"] if key in row else ""


def qid(uri):
    return uri.rsplit("/", 1)[-1]


def split(text):
    return sorted({x for x in text.split("|") if x}) if text else []


QUERY_PROPERTIES = """
SELECT ?item ?description
       (GROUP_CONCAT(DISTINCT ?alias; separator="|")       AS ?aliases)
       (GROUP_CONCAT(DISTINCT ?typeLabel; separator="|")   AS ?instance_of)
       (GROUP_CONCAT(DISTINCT ?genderLabel; separator="|") AS ?gender)
       (GROUP_CONCAT(DISTINCT ?work; separator="|")        AS ?works)
       (GROUP_CONCAT(DISTINCT ?workLabel; separator="|")   AS ?work_labels)
WHERE {
  VALUES ?item { %s }
  OPTIONAL { ?item schema:description ?description FILTER(LANG(?description) = "en") }
  OPTIONAL { ?item skos:altLabel ?alias FILTER(LANG(?alias) = "en") }
  OPTIONAL { ?item wdt:P31 ?type .   ?type rdfs:label ?typeLabel FILTER(LANG(?typeLabel) = "en") }
  OPTIONAL { ?item wdt:P21 ?g .      ?g rdfs:label ?genderLabel FILTER(LANG(?genderLabel) = "en") }
  OPTIONAL { ?item wdt:P1441 ?work . ?work rdfs:label ?workLabel FILTER(LANG(?workLabel) = "en") }
}
GROUP BY ?item ?description
"""

QUERY_UNIVERSE = "SELECT ?item ?universe WHERE { VALUES ?item { %s } ?item wdt:P1080 ?universe . }"


QUERY_RELATIONS = """
SELECT ?s ?prop ?propLabel ?o WHERE {
  VALUES ?s { %s }
  VALUES ?o { %s }
  ?s ?direct ?o .
  ?prop wikibase:directClaim ?direct .
  ?prop rdfs:label ?propLabel FILTER(LANG(?propLabel) = "en")
}
"""


def main():
    with (DIR / "entity_links.csv").open(encoding="utf-8") as f:
        links = [r for r in csv.DictReader(f) if r["qid"]]
    node_of = {r["qid"]: r["node"] for r in links}
    values = " ".join(f"wd:{q}" for q in node_of)
    print(f"{len(node_of)} linked nodes")

    # Query 1 - node properties
    properties = {}
    for row in sparql(QUERY_PROPERTIES % values):
        q = qid(value(row, "item"))
        p = properties.setdefault(q, {"node": node_of[q], "description": "", "aliases": [],
                                      "instance_of": [], "gender": [], "present_in_work": []})
        # a node can come back on several rows (e.g. two descriptions): merge them
        p["description"] = p["description"] or value(row, "description")
        p["aliases"] = sorted(set(p["aliases"]) | set(split(value(row, "aliases"))))
        p["instance_of"] = sorted(set(p["instance_of"]) | set(split(value(row, "instance_of"))))
        p["gender"] = sorted(set(p["gender"]) | set(split(value(row, "gender"))))
        p["present_in_work"] = sorted(set(p["present_in_work"]) | set(split(value(row, "work_labels"))))
        p.setdefault("work_qids", [])
        p["work_qids"] = sorted(set(p["work_qids"]) | {qid(w) for w in split(value(row, "works"))})
    print(f"query 1: properties for {len(properties)} nodes")

    # Query 2 - relations between two linked nodes
    relations = []
    for row in sparql(QUERY_RELATIONS % (values, values)):
        s, o = qid(value(row, "s")), qid(value(row, "o"))
        if s == o:
            continue
        relations.append({"source": node_of[s], "source_qid": s,
                          "property": qid(value(row, "prop")), "property_label": value(row, "propLabel"),
                          "target": node_of[o], "target_qid": o})
    print(f"query 2: {len(relations)} relations between linked nodes")

    # Separate query avoids multiplying multivalued OPTIONAL bindings.
    for row in sparql(QUERY_UNIVERSE % values):
        p = properties[qid(value(row, "item"))]
        p["universe_qids"] = sorted(set(p.get("universe_qids", [])) | {qid(value(row, "universe"))})
    for p in properties.values():
        p.setdefault("universe_qids", [])

    (DIR / "wikidata_raw.json").write_text(
        json.dumps({"properties": properties, "relations": relations}, indent=2, ensure_ascii=False),
        encoding="utf-8")

    # Check of the requirement: at least 2 retrieved facts per linked node
    def facts(p):
        n = sum(bool(p[k]) for k in ("description", "aliases", "instance_of", "gender", "present_in_work", "universe_qids"))
        return n + sum(1 for r in relations if node_of.get(r["source_qid"]) == p["node"])
    low = [p["node"] for p in properties.values() if facts(p) < 2]
    missing = [node_of[q] for q in node_of if q not in properties]
    print("\nNodes with fewer than 2 facts:", low or "none")
    print("Nodes with no result at all:", missing or "none")

    counts = {}
    for r in relations:
        key = f"{r['property']} {r['property_label']}"
        counts[key] = counts.get(key, 0) + 1
    print("\nRelation types found (property: count):")
    for key, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {key:40} {n}")
    works = {}
    for p in properties.values():
        for w in p["present_in_work"]:
            works[w] = works.get(w, 0) + 1
    print("\nWorks (P1441 present in work: nodes):")
    for w, n in sorted(works.items(), key=lambda kv: -kv[1]):
        print(f"  {w:40} {n}")


if __name__ == "__main__":
    main()
