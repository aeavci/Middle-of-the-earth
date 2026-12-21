Hi! Part B (Wikidata enrichment + indexing) is done: this ZIP contains every new or changed file. Here is what changed and what you need for part C.

**How to use this ZIP**
Extract it and copy its content into the project folder `Middle-of-the-earth/` of the repo (same paths; existing files are replaced: `evaluation/test_set.*`, `export/lotr_kg_export.cypher`, `requirements.txt`, `scripts/export_cypher.py`). Then commit and push.

**What's in it**
- `wikidata/`: 01 entity linking, 02 SPARQL retrieval, 03 integration into Neo4j, plus their outputs (`entity_links.csv`, `wikidata_raw.json`, `integration_report.md` = node → QID table for the deliverables). 01 and 02 need network access to Wikidata, but their outputs are committed, so you only need to run 03.
- `cypher/05_indexes.cypher` + `scripts/profile_indexes.py` → `results/index_profile.md` (before/after).
- `export/lotr_kg_export.cypher` regenerated: it now contains the Wikidata data and the indexes. On an empty database it rebuilds everything.
- `evaluation/test_set.md/.json`: Q16 (Wikidata) added.

**How to rebuild the graph**
Either run the export on an empty database, or: `scripts/build_kg.py --reset` → `python wikidata/03_integrate.py` → `cypher/05_indexes.cypher`.
Result: 356 explicit, 109 inferred (R1–R3) and 172 Wikidata relationships. 81 of 83 nodes are linked to a QID.

**Schema changes the chatbot must know (`report/schema.txt` is outdated)**
- New label `Work` (5 Tolkien books) and new relationship types `APPEARS_IN`, `ENEMY_OF`, `SIBLING_OF`.
- Some Wikidata relationships use existing types (`PARENT_OF`, `MARRIED_TO`, `LIVES_IN`, `POSSESSED`, `WIELDS`). They carry `source: 'wikidata'` and `property: 'Pxx'`.
- Explicit relationships that Wikidata confirms carry `wikidata_confirmed: true`. They are still explicit facts.
- New node properties: `wikidata_id`, `wd_description`, `wd_aliases`, `wd_instance_of`, `wd_gender`.
- `MEMBER_OF`, `LOCATED_IN`, `FOUGHT_IN`, `ATTENDED`, `TOOK_PLACE_IN` were NOT extended with Wikidata facts, so the rules and the gold answers of Q1–Q15 are unchanged.

**To do in part C**
1. Provenance: 3 types now. Explicit = no `inferred` and no `source`; inferred = `inferred: true`; external = `source = 'wikidata'`. When a fact comes from Wikidata, the answer must say so ("according to Wikidata").
2. Q16: "Which characters of the graph also appear in The Hobbit, according to Wikidata?" Expected: Bilbo Baggins, Elrond, Gandalf, Gollum, Sauron (reference query in the test set).
3. Prompt: force the LLM to always write the node label (`MATCH (c:Character {name: ...})`). Without a label, the index is not used: Q16b in `results/index_profile.md` stays an AllNodesScan (239 db hits) while labelled queries drop to 2–15.
4. Optional: `wd_aliases` can help to resolve names like "Strider" or "Mithrandir".
5. Schema pruning: the Wikidata part made the schema bigger, which is a good case for pruning. For example, `Work`/`APPEARS_IN` are only needed for Wikidata questions.
6. Q1 (Faramir): the graph now also has Wikidata facts (married to Éowyn, lives in Ithilien). Extra details are fine if their provenance is shown. Note that we have `ENGAGED_TO` (explicit) and Wikidata has `MARRIED_TO`: both are true at different times.

**Numbers for the report/slides (my section, I'll write it)**
- Indexing: total db hits over the 16 test queries go from 1520 to 723 (−52%). Times stay at about 1 ms (the graph is small, and Aura rounds to whole ms).
- Wikidata: 80 explicit facts confirmed, 37 new facts added, 4 rejected by domain/range (e.g. Bag End "owned by" Bilbo: a Place, not an Artifact).

**When you're done**, tell me which files you changed or added (notebook, results). I'll update the README, open the PR to the course repo and build the ZIP.
