"""Part B, step 1 - Entity linking: find the Wikidata QID of every node of the LPG.

Input : cypher/01_lpg.cypher (the node names are read from the CREATE statements,
        so the script needs no Neo4j connection).
Output: wikidata/entity_links.csv   one row per node, with the chosen QID and why
        wikidata/candidates.json    every candidate seen, for the manual check

Method (explained in the report, section "Entity linking"):
  1. Search    wbsearchentities returns up to 7 candidate items for the node name.
  2. Filter    a candidate is kept as "in universe" if one of its claims
               P1080 (from narrative universe), P1441 (present in work) or
               P361 (part of) points to an item whose English label mentions
               Tolkien's world (Middle-earth, The Lord of the Rings, The Hobbit, ...).
               Weaker signal: its English description mentions it.
  3. Choose    the best-ranked "universe" candidate, else the best "description"
               candidate, else nothing (method = manual).
  4. Override  wikidata/manual_overrides.csv (node,qid,reason) wins over the automatic
               choice. Every manual decision is written there with its reason:
               this file IS the record of how ambiguities were resolved.

Run:  python wikidata/01_link_entities.py
"""
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
LPG_FILE = ROOT / "cypher" / "01_lpg.cypher"
OUT_DIR = ROOT / "wikidata"
API = "https://www.wikidata.org/w/api.php"
# Wikidata asks every script to send a descriptive User-Agent.
# Its policy also asks for a contact: set WIKIDATA_CONTACT (e-mail or URL) to add one.
CONTACT = os.environ.get("WIKIDATA_CONTACT", "university student project")
HEADERS = {"User-Agent": f"INF528-MiddleEarth-KG/1.0 ({CONTACT}) python-requests"}
PAUSE = 1.0                      # seconds between two calls (Wikidata rate limit)
CACHE_FILE = Path(__file__).resolve().parent / "search_cache.json"

LABELS = "Character|Place|Group|Artifact|Event"
UNIVERSE_PROPS = ["P1080", "P1441", "P361"]          # narrative universe, present in work, part of
# Second pass: nodes whose name is not found (or is found at the wrong level) by a
# plain search get other search terms and a deeper search (50 results instead of 7).
# Balrog: a plain search finds "Balrogs", the species (Q716204), but our node is ONE
# individual, the Balrog of Moria: linking it to the species would import the wrong facts.
ALT_NAMES = {
    "Balrog": ["Durin's Bane"],
    "Ents": ["Ent", "Ents", "Onodrim"],
    "Moria": ["Khazad-dûm", "Moria"],
    "Bree": ["Bree"],
    "Fangorn Forest": ["Fangorn", "Fangorn Forest"],
    "Sting": ["Sting"],
    "Three Hunters": ["Three Hunters"],
    "Council of Elrond": ["The Council of Elrond", "Council of Elrond"],
    "Scouring of the Shire": ["The Scouring of the Shire", "Scouring of the Shire"],
}
DEEP_LIMIT = 50
KEYWORDS = ["tolkien", "middle-earth", "lord of the rings", "hobbit",
            "silmarillion", "legendarium", "arda"]


def read_nodes():
    """Return [(label, name)] for every node created in 01_lpg.cypher."""
    text = LPG_FILE.read_text(encoding="utf-8")
    pattern = rf"\(\w+:({LABELS}) \{{name: '((?:[^'\\]|\\.)*)'"
    return [(label, name.replace("\\'", "'")) for label, name in re.findall(pattern, text)]


def api(params):
    """One call to the Wikidata API: polite pause, maxlag, and back-off on 429/503."""
    params = {**params, "format": "json", "maxlag": 5}
    for attempt in range(6):
        r = requests.get(API, params=params, headers=HEADERS, timeout=30)
        if r.status_code == 200 and "error" not in r.json():
            time.sleep(PAUSE)
            return r.json()
        # 429 Too Many Requests / 503 maxlag: wait as long as the server asks, else back off
        retry_after = r.headers.get("Retry-After", "")
        wait = int(retry_after) if retry_after.isdigit() else 5 * 2 ** attempt
        print(f"    server busy (HTTP {r.status_code}), waiting {wait}s ...")
        time.sleep(wait)
    r.raise_for_status()
    raise RuntimeError(r.json().get("error"))


def search(name, cache, limit=7):
    """Search results are cached on disk, so an interrupted run resumes where it stopped."""
    key = name if limit == 7 else f"{name}|{limit}"
    if key in cache:
        return cache[key]
    data = api({"action": "wbsearchentities", "search": name, "language": "en",
                "type": "item", "limit": limit})
    cache[key] = [hit["id"] for hit in data.get("search", [])]
    CACHE_FILE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    return cache[key]


def search_node(name, cache):
    """Plain search, or the alternative terms of ALT_NAMES (deep search, merged in order)."""
    if name not in ALT_NAMES:
        return search(name, cache)
    merged = []
    for term in ALT_NAMES[name]:
        merged += [q for q in search(term, cache, DEEP_LIMIT) if q not in merged]
    return merged


def get_entities(qids, props="labels|descriptions|claims"):
    """wbgetentities accepts at most 50 ids per call."""
    out = {}
    for i in range(0, len(qids), 50):
        data = api({"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]),
                    "props": props, "languages": "en"})
        out.update(data.get("entities", {}))
    return out


def claim_targets(entity, prop):
    """QIDs that a claim of `prop` points to."""
    targets = []
    for claim in entity.get("claims", {}).get(prop, []):
        value = claim["mainsnak"].get("datavalue", {}).get("value")
        if isinstance(value, dict) and "id" in value:
            targets.append(value["id"])
    return targets


def en(entity, field):
    return entity.get(field, {}).get("en", {}).get("value", "")


def mentions_tolkien(text):
    text = text.lower()
    return any(k in text for k in KEYWORDS)


def main():
    nodes = read_nodes()
    print(f"{len(nodes)} nodes read from {LPG_FILE.name}")

    # 1. Search candidates for every node
    cache = json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}
    candidates = {}
    for label, name in nodes:
        candidates[name] = search_node(name, cache)
        print(f"  {name:32} {len(candidates[name])} candidates")

    # 2. Details of every candidate, then the labels of their universe/work targets
    all_qids = sorted({q for qs in candidates.values() for q in qs})
    entities = get_entities(all_qids)
    targets = sorted({t for e in entities.values() for p in UNIVERSE_PROPS for t in claim_targets(e, p)})
    target_labels = {q: en(e, "labels") for q, e in get_entities(targets, props="labels").items()}

    # 3. Score the candidates and choose
    overrides = {}
    override_file = OUT_DIR / "manual_overrides.csv"
    if override_file.exists():
        with override_file.open(encoding="utf-8") as f:
            overrides = {row["node"]: row for row in csv.DictReader(f)}

    rows, dump = [], {}
    for label, name in nodes:
        scored = []
        for rank, qid in enumerate(candidates[name]):
            e = entities.get(qid, {})
            universe = [target_labels.get(t, t) for p in UNIVERSE_PROPS for t in claim_targets(e, p)]
            signal = ("universe" if any(mentions_tolkien(u) for u in universe)
                      else "description" if mentions_tolkien(en(e, "descriptions"))
                      else "none")
            scored.append({"rank": rank, "qid": qid, "label": en(e, "labels"),
                           "description": en(e, "descriptions"), "signal": signal,
                           "universe": universe})
        dump[name] = scored

        strong = [c for c in scored if c["signal"] == "universe"]
        weak = [c for c in scored if c["signal"] == "description"]
        chosen = (strong or weak or [None])[0]
        method = "auto-universe" if strong else "auto-description" if weak else "manual"
        if name in ALT_NAMES and chosen:
            method += " (alt. search)"
        note = ""
        if len(strong) > 1:
            note = "ambiguous: " + ", ".join(f"{c['qid']} ({c['label']})" for c in strong[1:])
        if name in overrides:                          # a manual decision wins
            o = overrides[name]
            chosen = next((c for c in scored if c["qid"] == o["qid"]),
                          {"qid": o["qid"], "label": "", "description": ""})
            method, note = "manual", o["reason"]
        rows.append({"node": name, "label": label,
                     "qid": chosen["qid"] if chosen else "",
                     "wikidata_label": chosen["label"] if chosen else "",
                     "wikidata_description": chosen["description"] if chosen else "",
                     "method": method, "note": note})

    # 4. Write the outputs
    with (OUT_DIR / "entity_links.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (OUT_DIR / "candidates.json").write_text(json.dumps(dump, indent=2, ensure_ascii=False),
                                             encoding="utf-8")

    counts = {}
    for r in rows:
        key = r["method"] if r["qid"] else "not linked"
        counts[key] = counts.get(key, 0) + 1
    print("\nSummary:", counts)
    print("To check by hand:")
    for r in rows:
        if r["method"] != "auto-universe" or r["note"]:
            print(f"  {r['node']:32} {r['qid'] or '-':12} {r['method']:16} {r['note']}")


if __name__ == "__main__":
    sys.exit(main())
