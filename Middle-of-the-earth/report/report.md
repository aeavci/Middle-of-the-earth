<!--
Source of the INF 528 Final Project Report.
Build report/report.pdf with:  python report/build_report.py
Main report (Sections 1-6) is sized to 4-5 pages, excluding references, AI-use note, and appendices.
-->

<div class="title-block">
<h1>Scaling the Knowledge Graph: A Full-Scale GraphRAG System</h1>
<p class="subtitle">The Lord of the Rings Knowledge Graph — LPG, RDFS Ontology, Chained Inference, Wikidata Enrichment &amp; Performance Optimization</p>
<p class="meta">INF 528 — Advanced Topics in Computer Engineering · Final Project · December 2026<br>
Group (3-Person Team): Mirza Muhammed Kalidağ (25411003), Adam Naji (86401113), Arif Erdem Avcı (26411008)<br>
Repository: <a href="https://github.com/aeavci/Middle-of-the-earth">github.com/aeavci/Middle-of-the-earth</a></p>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="big">145 / 637</div><div class="lbl">Total Nodes / Relationships</div></div>
  <div class="kpi"><div class="big">109</div><div class="lbl">Inferred (3 Rules, R2→R3)</div></div>
  <div class="kpi gold"><div class="big">81 / 83</div><div class="lbl">Wikidata Linked (+172 Rels)</div></div>
  <div class="kpi gold"><div class="big">16 / 16</div><div class="lbl">Eval Accuracy (100%)</div></div>
  <div class="kpi"><div class="big">−62% / −50%</div><div class="lbl">DB Hits / Total Tokens</div></div>
</div>

## 1. Scaling the Source Texts and Labeled Property Graph (Task 1)

Building directly on our Assignment #4 Knowledge Graph of *The Fellowship of the Ring* (32 total nodes, 92 relationships), this final project scales the system across the main events of *The Lord of the Rings* and implements the full five-stage architecture: **LPG → Ontology & Inference → GraphRAG Chatbot → Evaluation → Performance Optimization**, enriched with **Wikidata**.

We expanded our corpus (`text/source_texts.md`, CC BY-SA 4.0) from two Wikipedia articles to five (*The Fellowship of the Ring*, *Company of the Ring*, *The Two Towers*, *The Return of the King*, and *Aragorn*'s fictional biography; ~10,889 words total), covering Rohan, Gondor, Mordor, major battles, and the end of the War of the Ring. From this expanded text (`text/entity_relationship_list.md`), we constructed the Labeled Property Graph (LPG) using hand-written Cypher `CREATE` statements (`cypher/01_lpg.cypher`): **83 story nodes** across 5 labels—**34 `Character`**, **27 `Place`**, **9 `Group`**, **7 `Artifact`**, and **6 `Event`**—connected by **181 explicit relationships** across 36 types.

Modeling narrative events as first-class `:Event` nodes (e.g., *Battle of Helm's Deep*, *Battle of the Pelennor Fields*, *Council of Elrond*, *War of the Ring*) enables queries over who participated (`FOUGHT_IN`, `ATTENDED`), where events occurred (`TOOK_PLACE_IN`), and event hierarchy (`PART_OF`). To support multi-hop path-finding spanning 4–5+ hops, we encoded the 12-step `Quest of the Ring` route (`ROUTE_TO {journey, order: 1..12}`) from *The Shire* to *Mount Doom*, plus the 1-step *Last voyage* edge from *Grey Havens* to *Undying Lands* (13 `ROUTE_TO` edges total).

![Expanded story graph of 83 nodes and 181 hand-written relationships](figures/graph_v4.png)
<p class="caption">Figure 1 — The hand-built story LPG (83 nodes, 181 explicit relationships; ontology, inferred, and Wikidata layers omitted for readability). Node area scales with degree; Aragorn and Frodo are the central hubs.</p>

## 2. Deepening the Ontology and Chained Inference Layer (Task 2)

**RDFS Ontology.** We retained and scaled the `rdflib` + `rdflib-neo4j` Turtle workflow (`ontology/build_ontology.py` → `ontology/lotr_ontology.ttl`, namespace `http://example.org/lotr#`). The ontology defines **18 `rdfs:Class` nodes organized across 3 hierarchy levels** and **39 `rdf:Property` nodes**, each specifying `rdfs:domain` and `rdfs:range` (57 ontology nodes and 92 ontology relationships: 14 `subClassOf`, 39 `domain`, 39 `range`):

- **Level 1 (4 root classes):** `Agent`, `Event`, `Artifact`, `Place`.
- **Level 2 (8 subclasses):** `Character`, `Group` ⊑ `Agent`; `Battle` ⊑ `Event`; `Weapon` ⊑ `Artifact`; `Realm`, `Settlement`, `Stronghold`, `NaturalPlace` ⊑ `Place`. Introducing `Agent` allows both characters and groups (such as the *Rohirrim*) to serve as the domain of `FOUGHT_IN`, `CAPTURED`, `SERVES`, and `WAS_IN`.
- **Level 3 (6 character races):** `Hobbit`, `Man`, `Elf`, `Dwarf`, `Wizard`, `Ent` ⊑ `Character`.

```turtle
lotr:Character a rdfs:Class ; rdfs:subClassOf lotr:Agent .
lotr:Elf       a rdfs:Class ; rdfs:subClassOf lotr:Character .
lotr:FOUGHT_IN a rdf:Property ; rdfs:domain lotr:Agent ; rdfs:range lotr:Event .
lotr:WAS_IN    a rdf:Property ; rdfs:domain lotr:Agent ; rdfs:range lotr:Place .
```

Every story node is linked by `INSTANCE_OF` (`cypher/02_instance_of.cypher`, **83 links**) to its most specific class (e.g., *Legolas* → `Elf`, *Minas Tirith* → `Settlement`, *Andúril* → `Weapon`; characters without a stated race such as *Sauron* or *Shelob* link directly to `Character`). A closed-world check (`cypher/03_domain_range_check.cypher`) found **zero violations across 301 edges** covered by the 39 declared properties. An earlier import mapped P520 (armament) to `WIELDS` for every artifact. Because the Phial of Galadriel is an Artifact without the Weapon subclass, the corrected import records Sam’s link as `POSSESSED` and retains P520. The other external types (`APPEARS_IN`, `ENEMY_OF`, `SIBLING_OF`) sit outside the story ontology.

**Chained Inference Rules (R1–R3).** `cypher/04_inference.cypher` implements three idempotent (`MERGE`) inference rules that generate **109 inferred relationships**, each tagged with `inferred: true`, `rule`, and `via` (justifying entities):

<table>
<thead><tr><th>Rule</th><th>Logic (Cypher pattern)</th><th>Output Type</th><th>Inferred Count</th><th>Notes</th></tr></thead>
<tbody>
<tr><td><strong>R1</strong></td><td><code>(a:Character)-[:MEMBER_OF]-&gt;(g:Group)&lt;-[:MEMBER_OF]-(b:Character)</code> (<code>a.name &lt; b.name</code>)</td><td><code>COMPANION_OF</code></td><td style="text-align:right"><strong>39</strong></td><td>Symmetric, stored once/pair (36 Fellowship + 3 Rohirrim pairs)</td></tr>
<tr><td><strong>R2</strong></td><td><code>(p:Place)-[:LOCATED_IN*1..]-&gt;(q:Place)</code> (transitive closure)</td><td><code>WITHIN</code></td><td style="text-align:right"><strong>27</strong></td><td>18 direct steps + 9 new multi-hop pairs (e.g., <em>Minas Tirith</em> → <em>Middle-earth</em>)</td></tr>
<tr><td><strong>R3</strong></td><td><code>(x)-[:FOUGHT_IN|ATTENDED]-&gt;(e:Event)-[:TOOK_PLACE_IN]-&gt;(:Place)-[:WITHIN*0..1]-&gt;(q:Place)</code></td><td><code>WAS_IN</code></td><td style="text-align:right"><strong>43</strong></td><td><strong>Chained on R2:</strong> propagates event location upward via <code>WITHIN</code></td></tr>
</tbody></table>

For example, the graph stores explicitly that *Éowyn* `FOUGHT_IN` the *Battle of the Pelennor Fields*, which `TOOK_PLACE_IN` *Minas Tirith*, and *Minas Tirith* is `LOCATED_IN` *Gondor*. Rule **R2** derives `(Minas Tirith)-[:WITHIN]->(Gondor)`, and chained rule **R3** derives `(Éowyn)-[:WAS_IN {inferred: true, via: ['Battle of the Pelennor Fields']}]->(Gondor)`.

## 3. External Knowledge Base Enrichment with Wikidata (Task 6)

To enrich the Knowledge Graph with external facts while preserving strict provenance separation, we built a three-stage Wikidata pipeline (`wikidata/01_link_entities.py`, `02_fetch_wikidata.py`, `03_integrate.py`):

**a. Entity Linking & Disambiguation.** Searching Wikidata for all 83 story nodes linked **81 of 83 nodes (97.6%)** to verified QIDs (`wikidata/entity_links.csv`; complete 83-node table in Appendix B). Automated linking prioritized Tolkien-universe candidates, and four ambiguous or mismatched cases required manual resolution:

| Story Node | Ambiguity / Problem | Resolution |
|---|---|---|
| **Balrog** | Search returns the species *Balrogs* (`Q716204`), not the Moria individual | Manually linked to *Durin's Bane* (`Q2249758`) |
| **Fangorn Forest** | `"Fangorn"` ranks *Treebeard* (`Q754477`) first (same Sindarin name) | Manually linked to the forest item (`Q1417506`) |
| **Scouring of the Shire** | Only Wikidata match (`Q7762658`) is a book chapter, not the event | Left **unlinked** to avoid importing chapter metadata |
| **Three Hunters** | Search returns only unrelated paintings | Left **unlinked** |

**b. SPARQL retrieval and integration.** All **81 linked nodes** have at least two additional properties in the final export. Each has an instance type (P31) and a narrative universe (P1080, Tolkien’s legendarium, Q81738). Undying Lands (Q10380801) illustrates why both matter. It lacks an English description in the snapshot, but Wikidata identifies it as a fictional geographic region in that universe. The coverage table in `wikidata/integration_report.md` excludes the linking QID.

Integration (`03_integrate.py`) added **5 `:Work` nodes** (*The Hobbit*, *The Lord of the Rings*, *The Silmarillion*, *Unfinished Tales*, *Appendices of The Lord of the Rings*) and **172 new relationships** tagged `source: "wikidata"` (plus `property: "Pxx"`): **135 `APPEARS_IN`** edges (`P1441` across all 5 entity types: 70 `Character`, 47 `Place`, 10 `Artifact`, 6 `Group`, 2 `Event`) and **37 inter-entity relationships** (25 `ENEMY_OF`, 5 `LIVES_IN`, 3 `POSSESSED`, 1 `WIELDS`, 1 `MARRIED_TO`, 1 `PARENT_OF`, 1 `SIBLING_OF`). Eighty Wikidata mappings supported **63** of our hand-written explicit relationships, which were annotated with `wikidata_confirmed: true` rather than duplicated. Four statements failed label-level domain/range checks and were rejected (e.g., *Bag End* `P127 owned by` *Bilbo/Frodo/Sam*, since *Bag End* is a `Place`, not an `Artifact`; *Rohirrim* `P551 residence` *Rohan*, since *Rohirrim* is a `Group`). Properties feeding inference rules (`MEMBER_OF`, `LOCATED_IN`, `FOUGHT_IN`, `ATTENDED`, `TOOK_PLACE_IN`, `PART_OF`) were restricted to *confirm-only* mode so external edits cannot perturb rules R1–R3.

The resulting final graph (`export/lotr_kg_export.cypher`) contains **145 nodes** (83 LPG + 57 ontology + 5 `Work`) and **637 relationships** across **three distinct provenance types**: **356 explicit** (181 story + 92 ontology + 83 `INSTANCE_OF`), **109 inferred** (`inferred: true`), and **172 Wikidata** (`source: "wikidata"`).

## 4. GraphRAG Chatbot & Quantitative Evaluation (Tasks 3 & 4)

**Text2Cypher Architecture (Prompt v4).** The self-contained Colab chatbot (`chatbot/graphrag.py`, `chatbot/pruning.py`, `chatbot/GraphRAG_chatbot.ipynb`) runs **Gemini 3.8 Flash** (`google/gemini-3.8-flash`) via Colab's built-in `google.colab.ai` (requiring no LLM API key; Neo4j credentials come exclusively from Colab Secrets). Before calling the LLM, zero-token **schema pruning** selects only the labels, relationship types, and exact entity names relevant to the question. The generated Cypher is sanitized, verified read-only (blocking write clauses and executing inside a `READ_ACCESS` transaction with a 15 s timeout), checked against real graph relationship types, auto-repaired for undirected symmetric relations (`COMPANION_OF`, `MARRIED_TO`, `ENGAGED_TO`, `SIBLING_OF`, `ENEMY_OF`) and missing node labels (`add_labels()`), and retried **once with the full schema** on any error, empty result, or `NONE` reply. Finally, the answer LLM sees only the returned JSON rows, and **Python code**—never the LLM—computes and appends a provenance footer (`EXPLICIT`, `INFERRED`, `WIKIDATA`, or combinations thereof).

![GraphRAG v4 chatbot pipeline with schema pruning and code-computed provenance](figures/pipeline_v4.png)
<p class="caption">Figure 2 — End-to-end Text2Cypher GraphRAG pipeline (prompt v4). Schema pruning and provenance attribution are deterministic Python steps.</p>

**Quantitative Evaluation.** We authored a 16-question test set (`evaluation/test_set.json`) with gold-standard answers and reference Cypher queries: 3 questions for each of the 5 required categories (with path-finding questions spanning **4–5 hops**) plus 1 Wikidata-only question (Q16). Every answer in `results/test_results_v4.json` was compared with its gold answer and graph facts (`evaluation/review_v4.json`):

<!-- INSERT:eval_summary -->

### Representative End-to-End Traces (Three Provenance Types)

<!-- INSERT:representative -->

**Error Analysis.**
1. *Real Text2Cypher error uncovered in multi-run testing (Q10):* During the 96-run schema comparison below, **"Who fought in the Battle of Helm's Deep?"** failed in **2 of 3 full-schema runs**. The LLM interpreted *"who"* as a person (`MATCH (c:Character)-[:FOUGHT_IN]->(...)`), returning *Aragorn, Gandalf, Théoden* while silently dropping the *Rohirrim* (`:Group`). Because the query is syntactically valid and returns non-empty rows, no error or retry triggers. Under the **pruned schema**, Gemini generated `MATCH (fighter:Character|Group)-[:FOUGHT_IN]->(...)` correctly in **3 of 3 runs**, likely because the shortened schema makes `(:Character|Group)-[:FOUGHT_IN]->(:Event)` immediately salient (though 3 runs are not statistical proof).
2. *Automatic check false alarms:* `auto_check` compares raw result values against reference queries and flagged 2 correct answers in the accuracy run (14/16 auto-match vs 16/16 after answer review) and 13 additional correct runs in the 96-run benchmark: **Q5** (reference returns `coalesce(r.inferred, false)` → `false`; bot returns `null`), **Q16** (reference also returns `c.wikidata_id`; question asks for character names only), and **Q6 pruned run 3** (Cypher omitted `r.inferred`, yet both answer text and code-computed provenance correctly stated `"inferred"`).
3. *Service timeouts.* A call could take four attempts, each limited to 60 seconds. The waits between attempts were 8, 16 and 24 seconds. The accuracy run needed all four attempts for Q10.

## 5. Performance Optimization: Indexing & Schema Pruning (Task 5)

**a. Range indexing.** We indexed `name` on Character, Place, Group, Artifact, Event and Work. The original Aura benchmark used 16 reference queries plus a separate unlabelled control. Appendix C reports PROFILE operators and actual database hits. Each server time is the median of 20 executions.

- **Execution plans.** In a separate check on the corrected export, Neo4j Community 5.26.0 produced matching `EXPLAIN` and `PROFILE` start operators before and after indexing (`results/index_recheck.json`). Fourteen queries changed from scans to index seeks. The local total fell from 1,259 to 535 hits (58%). Database versions and execution plans can change the absolute counts.
- **Aura database hits.** Across the 16 test queries (Q1–Q16), total `PROFILE` db hits dropped from **1,281 to 484 (−62%)**. The largest gain occurred on Q5 (*How are Aragorn and Arwen related?*: **268 → 4 hits, −99%**). Q12 and Q13 showed no change (`67 → 67`, `63 → 63`) because neither query filters on an indexed name.
- **Importance of node labels:** A synthetic unlabelled query (`Q16b`, `MATCH (c {name: 'Faramir'})`) remained an `AllNodesScan` (`EstimatedRows` 145.0; **239 → 239 hits**, bringing the 17-row total to `1,520 → 723`, −52%). This directly motivated enforcing explicit node labels in prompt `T2C_V4` and `add_labels()`.
- **Execution time.** The Aura medians stayed near 1 ms in both conditions. The reduction measures database work. These short queries showed no measurable speedup.

![Performance optimization results: Indexing db hits and Schema pruning token reduction](figures/perf_v4.png)
<p class="caption">Figure 3 — Before/after performance comparisons. (A) Range indexes cut PROFILE db hits by 62% across Q1–Q16. (B) Zero-token schema pruning cuts schema tokens by 89% and total tokens per question by 50%.</p>

**b. Schema pruning.** In the archived Colab run, the full v4 schema (8 labels, 46 relationship types, 88 entity names, 18 classes) required **1,896 estimated tokens** (`tiktoken o200k_base`). `chatbot/pruning.py` shrinks this deterministically with **zero LLM calls** by combining: (1) longest-match entity linking over names, aliases, and `wd_aliases`, (2) question-word intent mapping to relationship types, (3) node-touching type grounding when no explicit intent keyword appears, and (4) automatic fallback to the full schema if nothing matches or if attempt 1 fails. We benchmarked full vs. pruned schemas across **96 runs** (16 questions × 2 modes × 3 repeats, alternating mode order; `results/schema_pruning.json`):

<!-- INSERT:pruning_summary -->

<div class="note-box">
<strong>(*) Timing transparency note:</strong> Because <code>google.colab.ai</code> latency fluctuates widely (2.5–60 s) and 4 full-schema runs hit 60 s API timeouts before <code>graphrag.py</code> subtracted <code>lost_seconds</code> (Q6 runs 1 &amp; 3; Q10 runs 2 &amp; 3), the uncorrected raw mean in <code>results/schema_pruning.md</code> is 28.8 s → 13.0 s (−55%). Removing those timeout wait pauses yields <strong>20.7 s → 13.0 s (−37%)</strong>, while the robust <strong>median</strong> across the 16 questions is <strong>14.5 s → 10.9 s (−25%)</strong> regardless of adjustment. Query generation was faster with pruning on 12 of 16 questions (slower/equal on Q4, Q5, Q7, Q16).
</div>

## 6. Discussion, Limitations, and Conclusion

**Findings.** Of the 43 inferred `WAS_IN` relationships, 20 follow directly from event locations and another 23 depend on the place hierarchy. This distinction explains how a question about Gondor can use evidence about a battle at Minas Tirith. All 16 answers included the expected source. Q1–Q4 also included additional facts with other sources. The source check tests inclusion, so it cannot establish that attribution works for every possible question.

**Limits and validation.** The prompt and pruning vocabulary were developed with access to the questions. A held-out test would better measure generalization. The rules ignore chronology, and each fighter count refers to participating nodes, which may include an entire group. Latency and estimated token counts reflect one model. After the Colab run we added P1080, corrected the Phial mapping and repaired simple fighter listings. Replaying the 112 saved queries on the corrected export reproduced every automatic verdict. The two failed Q10 queries returned all four participants after repair. This replay did not generate new model answers.

<div class="page-break"></div>

## References

1. Wikipedia contributors, *The Fellowship of the Ring* (rev. 1389473788), *Company of the Ring* (rev. 1387522663), *The Two Towers* (rev. 1384221949), *The Return of the King* (rev. 1384221951), and *Aragorn* (rev. 1390532276), CC BY-SA 4.0 (archived in `text/source_texts.md`).
2. Wikidata Contributors, *Wikidata Query Service (SPARQL Endpoint)*, `https://query.wikidata.org/sparql`, CC0 1.0 (queries in `wikidata/02_fetch_wikidata.py`, snapshot in `wikidata/wikidata_raw.json`).
3. Neo4j, Inc., *Neo4j Cypher Manual (Indexes, EXPLAIN, and PROFILE)* and Neo4j Labs, *rdflib-neo4j*, `https://github.com/neo4j-labs/rdflib-neo4j`.
4. W3C, *RDF Schema 1.1*, W3C Recommendation, 25 February 2014, `https://www.w3.org/TR/rdf-schema/`.
5. INF 528 Course Lectures, Galatasaray University: *L08 Knowledge Graphs*, *L09 Ontologies*, and *L13 Combining LLMs with Knowledge Graphs*.

## AI-Use Note

LLMs assisted with drafting and reviewing the Cypher inference rules, which Neo4j executes.

<div class="landscape">
<h1>Appendices</h1>
<h2>Appendix A. Complete 16-Question Evaluation Results (Prompt v4)</h2>
<p>All 16 questions from <code>evaluation/test_set.json</code> evaluated in Google Colab (<code>google/gemini-3.8-flash</code>) against the original 145-node / 637-relationship Neo4j Aura graph (<code>results/test_results_v4.json</code>, verified in <code>evaluation/review_v4.json</code>).</p>

<!-- INSERT:full_table -->
</div>

<div class="page-break"></div>

## Appendix B. Complete Wikidata Entity-Linking Table (83 Story Nodes)

All 83 LPG nodes searched against Wikidata (`wikidata/entity_links.csv`): **81 linked** to verified QIDs and **2 intentionally left unlinked** (*Three Hunters*, *Scouring of the Shire*).

<!-- INSERT:wikidata_links -->

<div class="page-break"></div>

## Appendix C. Detailed Performance Optimization Tables

### C.1 Original Aura PROFILE results (`results/index_profile.json`)

<!-- INSERT:index_table -->

### C.2 Schema Pruning: Per-Question Medians over 3 Repeats (`results/schema_pruning.json`)

Values show per-question medians across 3 repeats (`F` = Full schema, `P` = Pruned schema). `Total s adj.` excludes the 4 Colab API timeout waits (68 s / 228 s) noted in Section 5.

<!-- INSERT:pruning_table -->

<div class="page-break"></div>

## Appendix D. Final Chatbot Prompts (`chatbot/graphrag.py`)

<!-- INSERT:prompts_v4 -->
