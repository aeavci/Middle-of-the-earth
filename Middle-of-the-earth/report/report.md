<!--
Source of the report. Build the PDF with:  python report/build_report.py
The RESULTS and INCLUDE markers and the {{model_text}} field are filled from
results/test_results.json (written by the Colab notebook) and the project files.
Edit the text freely; keep the markers.
-->

<div class="title-block">
<h1>Knowledge Graph Construction and GraphRAG Chatbot Simulation</h1>
<p class="subtitle">Topic 8 - <em>The Lord of the Rings: The Fellowship and Middle-earth</em></p>
<p class="meta">INF 528 Advanced Topics in Computer Engineering - Assignment 4 - December 2026<br>
Group: Mirza Muhammed Kalidağ (25411003), Adam NAJI (86401113), Arif Erdem Avcı (26411008)<br>
Code: <a href="https://github.com/aeavci/Middle-of-the-earth">github.com/aeavci/Middle-of-the-earth</a></p>
</div>

## 1. Introduction, topic and LPG construction (Task 1)

A graph can hold all nine members of the Fellowship and still not know that they are companions. We fix that with the formula *Labeled Property Graph (LPG) + Ontology + Inference = Knowledge Graph (KG)* and put a GraphRAG (Text2Cypher) chatbot on top. Our source is two English Wikipedia articles, *The Fellowship of the Ring* and *Company of the Ring* (about 5 pages, revisions pinned in `text/source_texts.md`).

From the text we wrote a flat entity/relationship list (Appendix A1) and turned it into one hand-written Cypher `CREATE` statement (`cypher/01_lpg.cypher`): **18 nodes** with 4 labels (11 `Character`, 1 `Group`, 5 `Place`, 1 `Artifact`) and **23 relationships** of 11 types (`MEMBER_OF`, `LEADS`, `HEIR_OF`, `GARDENER_OF`, `CREATED`, `FORGED_IN`, `POSSESSED`, `BEARS`, `TRIED_TO_TAKE`, `LIVES_IN`, `ROUTE_TO {order}`). Nodes carry `name`, `race`, `alias`, `title`, `type` and `size`; a race is only a string (`race: 'Hobbit'`), with no class or ontology.

**a. Questions the LPG answers directly.** Anything stored as a node property or reachable along stored relationships: *Who are the members of the Fellowship?* (`MEMBER_OF`); *Who bears the One Ring, who created it, where was it forged?* (`BEARS`, `CREATED`, `FORGED_IN`); *Where does Frodo live, what is Sam to Frodo?* (`LIVES_IN`, `GARDENER_OF`); *What is the route from the Shire to Mordor?* (`ROUTE_TO`); *How many Hobbits are in the Fellowship?* (filter on the `race` string).

**b. A relationship that is not written but can be derived.** *Gimli is a companion of Legolas.* Both are `MEMBER_OF` the Fellowship, so they are companions, but no such edge exists. The same holds for each of the 36 pairs of the nine members.

**c. Why the question cannot be answered yet.** *Who are Gimli's companions?* returns no rows, because the graph has no `COMPANION_OF` relationship. Nothing in the graph says that sharing a group makes two characters companions; that rule lives only in the query writer's head. A 2-hop `MEMBER_OF` query can be written by hand, but neither the database nor an LLM reading the schema knows that this is what "companion" means. Likewise, "Hobbit" is a plain string, not a subclass of `Character`: without classes or rules, the LPG stops short of a Knowledge Graph.

## 2. Ontology, inference rule and before/after comparison (Task 2)

**Ontology.** `ontology/build_ontology.py` writes a small RDFS ontology with rdflib (`ontology/lotr_ontology.ttl`, 47 triples, Appendix A3). It has four `rdfs:Class` (`Character`, `Group`, `Place`, `Artifact`), five subclasses (`Hobbit`, `Man`, `Elf`, `Dwarf`, `Wizard` `rdfs:subClassOf Character`), and `rdfs:domain`/`rdfs:range` for five properties. Class and property names are exactly the Neo4j labels and relationship types, so the two layers can be matched. Excerpt:

```turtle
lotr:Hobbit a rdfs:Class ; rdfs:label "Hobbit" ; rdfs:subClassOf lotr:Character .
lotr:COMPANION_OF a rdf:Property ; rdfs:domain lotr:Character ; rdfs:range lotr:Character .
```

**Loading.** We used **rdflib-neo4j** (`ontology/load_ontology.py`, IGNORE strategy for the vocabulary URIs) on Neo4j Aura. It imported 47 triples as `(:Resource:Class)` and `(:Resource:Property)` nodes linked by `subClassOf`, `domain` and `range`. `cypher/02_instance_of.cypher` then links each of the 18 LPG nodes to its most specific class with `INSTANCE_OF` (Frodo to `Hobbit`, the Fellowship to `Group`). Sauron, whose race the texts do not give, is linked to `Character`. Membership of `Character` follows from `subClassOf`, so a query with `[:INSTANCE_OF]->()-[:subClassOf*0..]->(:Class {label:'Character'})` finds all 11 characters.

**Domain/range check.** `cypher/03_domain_range_check.cypher` reads each declared property and its domain and range from the ontology nodes. It then tests every relationship of that type: the start node must be an instance of the domain (subclasses accepted) and the end node an instance of the range.

| Property | Expected | Checked (after R1) | Violations |
|---|---|---|---|
| BEARS | Character → Artifact | 1 | 0 |
| COMPANION_OF | Character → Character | 0 (36) | 0 |
| LIVES_IN | Character → Place | 2 | 0 |
| MEMBER_OF | Character → Group | 9 | 0 |
| ROUTE_TO | Place → Place | 4 | 0 |

**No violations** appeared, before or after the inference rule. To make sure the check can actually fail, we inserted `(One Ring)-[:LIVES_IN]->(The Shire)`; it reported `LIVES_IN: 3 checked, 1 violation ["One Ring -LIVES_IN-> The Shire"]`, and we deleted the edge.

**Inference rule R1** (`cypher/04_inference.cypher`): `(a:Character)-[:MEMBER_OF]->(g:Group)<-[:MEMBER_OF]-(b:Character)` ⇒ `(a)-[:COMPANION_OF {inferred: true, rule, via: g.name}]->(b)`. `COMPANION_OF` is symmetric, so it is stored once per pair (`a.name < b.name`) and queried without direction. R1 created **36 relationships** (9 members, 9·8/2 pairs), all with `inferred: true`. The whole KG has 32 nodes and 92 relationships: 23 LPG, 15 ontology, 18 `INSTANCE_OF`, 36 inferred (`export/lotr_kg_export.cypher`).

![LPG before and KG after](figures/before_after.png)
<p class="caption">Figure 1 - The 18 entities before (Task 1) and after (Task 2) rule R1; the ontology layer is left out for readability.</p>

**Before/after (template of the statement).** *"In the LPG stage I could not answer **'Who are Gimli's companions?'** because **the graph only stored MEMBER_OF links: it had no COMPANION_OF relationship and no rule saying that two members of the same group are companions**. After adding the ontology and the inference rule, the **COMPANION_OF** relationship became part of the graph and I can now answer this question."* The same query returned 0 rows before R1 and 8 companions after it, each marked `inferred: true`. The ontology supplies the vocabulary (`COMPANION_OF`: `Character` → `Character`) and R1 supplies the facts, so the rule that lived in the query writer's head is now part of the graph.

## 3. GraphRAG chatbot design (Task 3)

![GraphRAG pipeline](figures/pipeline.png)
<p class="caption">Figure 2 - Flow of the chatbot (chatbot/graphrag.py, run in the Colab notebook chatbot/GraphRAG_chatbot.ipynb).</p>

To ask the KG questions in plain English, we built a chatbot in a self-contained Google Colab notebook: it embeds the module and the Cypher export, and rebuilds the graph when the Aura database is empty. The LLM is **{{model_text}}**, reached through Colab's built-in `google.colab.ai` module with no API key. Other LLM APIs and a *manual* mode are supported; keys and the Neo4j password come from Colab Secrets, never from the code.

1. **Text2Cypher.** The schema (labels, relationship types, properties, directions) is read from the database with `db.schema.*` procedures and put in the prompt. **v1** gives the schema only (Appendix A4). **v2** adds the exact entity names, the meaning of each relationship (e.g. "`COMPANION_OF` is inferred and symmetric: match it without direction"), rules (read-only, return names not nodes, ignore ontology nodes in paths) and two examples that are not test questions. **v3** adds fixes for the errors of the v1/v2 runs (Section 4): rules and examples for entity questions, comparisons and kinds of entities, and the reply `NONE` when no part of the schema is about the question.
2. **Safety and repair.** The reply is cleaned (code fences and prose removed) and rejected if it contains a write clause. It then runs in a READ transaction with a 15 s timeout. In v2 the code also removes the direction of `COMPANION_OF` patterns and, if the query fails or returns no rows, sends the error back to the LLM for one corrected query. v3 also refuses a query whose relationship types are not in the graph (Neo4j would only warn) and skips a retry that repeats the query.
3. **Grounded answer.** The question, the query and the rows (JSON, up to 50) go to a second prompt that tells the LLM to answer **only** from the rows and to say so when the rows are empty.
4. **Provenance.** The code, not the LLM, appends to every answer whether it comes from explicit or inferred relationships, using the relationship types in the query and the `inferred` properties, type names or `inferred` columns in the result.

Each test question has a hand-written **reference query**, checked by an offline self-test (`chatbot/selftest.py`, which also tests the safety check, repair, retry and provenance); an automatic check compares the chatbot's rows with it, but the verdict is ours.

## 4. Test results and error analysis

<!-- RESULTS:meta -->

<!-- RESULTS:summary -->

**Representative tests** (generated Cypher, raw Neo4j result, final answer). The full table is in Appendix A5.

<!-- RESULTS:representative -->

**Error analysis.** All 59 final queries (v1 and v2 twice, v3 once; v3 answered `NONE` once) were valid, read-only Cypher, and no answer came from Gemini's own knowledge. The slips of v1 and v2 were about intent: some queries did not ask what the user meant.

* **Q10, v1: a wrong answer from a valid query, in both runs.** `ORDER BY ... DESC LIMIT 1` keeps one row of a tie, so the bot said *"Frodo Baggins has more companions"*. Both have 8. Because the answer looks grounded, this error is easy to miss. v2 returned both counts and reported the tie both times.
* **Q11: ontology never used by v1 and v2.** The `race` property duplicates the classes, and the LLM always picked it: in run 1 a bare list of races (no count per kind, Sauron, who has no race, left out), in the repeat the right counts with Sauron as "unspecified".
* **Q1 (and Q2 in the v2 repeat): incomplete entity answers.** v1 returned the node and v2 its properties, in both runs, so the answer misses that Aragorn is a member of the Fellowship. The v2 repeat of Q2 left out the Ring's type.
* **Q12: invented relationship, grounding held.** Three of four answers used `-[:KILLED]->`, which is not in the schema; Neo4j only warns, so 0 rows came back and the bot said the graph does not contain the answer, though Gemini knows it. The v2 repeat matched any relationship *into* Boromir: still "not in the graph", but labelled *inferred*.
* **Direction and names.** Gemini never gave `COMPANION_OF` a direction (Q4, Q7, Q10), so v2's repair never fired. v1 matched names with the fragile `CONTAINS 'Sam'`, v2 with the exact name.

**v3** was written after these runs, with one fix per slip: entity questions return the relationships, comparisons every compared value, kinds come from the class hierarchy, and the LLM may answer `NONE`. In its run all 12 answers were correct: Q1 and Q2 followed every relationship, Q10 reported the 8–8 tie, Q8, Q9 and Q11 used `INSTANCE_OF`/`subClassOf`, and Q12 answered `NONE`, so no query ran. One weak spot: Q5's path query returned names only, so the provenance note could not name the `ROUTE_TO` edges; provenance is only as precise as what the query returns.

## 5. Discussion and limitations

* **Coarse rule.** R1 treats any shared group as permanent companionship: Boromir tries to take the Ring and dies, Gandalf falls in Moria, yet both stay linked to everyone. With one group, R1 forms a clique, hence the 8–8 tie of Q10.
* **RDFS semantics.** In RDFS, `rdfs:domain`/`range` are inference axioms (they would *derive* that the subject of `LIVES_IN` is a `Character`). We used them as closed-world checks, which is closer to SHACL. RDFS cannot state that `COMPANION_OF` is symmetric (`owl:SymmetricProperty`), so symmetry is a storage convention plus the query repair.
* **Scalability of the prompt.** Listing every entity name works for 18 nodes, not for thousands. A real system needs entity linking (a full-text or vector index) before Text2Cypher.
* **Evaluation.** 12 questions, one model; v1 and v2 ran twice, v3 once. Verdicts move between runs (v2: 10, then 9 correct), and v3 was written knowing these questions: its 12/12 shows that the fixes work, not that v3 generalizes.

## 6. Conclusion

We turned a hand-built LPG (18 nodes, 23 relationships) into a KG with an RDFS ontology loaded with rdflib-neo4j, a domain/range check with zero violations and a rule that added 36 inferred `COMPANION_OF` relationships. *"Who are Gimli's companions?"* returns 0 rows in the LPG and 8 in the KG. On top, a GraphRAG chatbot turns questions into Cypher, answers only from the returned rows and states each answer's provenance. With Gemini every query was valid and grounding held, yet no syntax check caught the real errors of v1 and v2 (`race` chosen over the ontology, missing relationships, a tie hidden by `LIMIT 1`). Only reading the answers did, and prompt v3, written from that reading, answered all 12 test questions correctly.

<div class="page-break"></div>

# Appendix

## A1. Entity / relationship list

<!-- INCLUDE:entity_list -->

## A2. Graph schema (as given to the LLM)

<!-- INCLUDE:schema -->

## A3. RDFS ontology (Turtle, `ontology/lotr_ontology.ttl`)

<!-- INCLUDE:ontology -->

## A4. Prompts

<!-- INCLUDE:prompts -->

<div class="landscape">
<h2>A5. Full table of test questions</h2>

<!-- RESULTS:full_table -->
</div>

## A6. Repeat run

<!-- RESULTS:repeat -->

## AI-use note

<span class="todo">[Check and adapt this note to what your group actually did.]</span> We used LLMs in three ways. (1) **As part of the system**: in the chatbot, Gemini (through Colab's `google.colab.ai`) translates questions into Cypher and writes the grounded answers. All its outputs in Section 4 and Appendix A5 are logged exactly as produced. (2) **As a coding and writing assistant**: we used Claude (Anthropic) to help write and debug the Python and Cypher code (the chatbot module, the test harness, the export and figure scripts), to set up a local Neo4j for testing, and to draft and edit parts of this report. We also asked Google's Gemini to review the writing of Sections 1-6 and the slides and to check them against the assignment statement; we kept some of its suggestions after checking that they changed no fact, number or result. The entity/relationship extraction, the modelling choices and the inference rule are our own, and we checked all generated code by running it on the graph (self-test, domain/range check, round-trip of the export). (3) The texts and facts come only from the cited Wikipedia articles. No LLM output was used as a source of facts about Middle-earth.

**References.** Wikipedia contributors, *The Fellowship of the Ring* (rev. 1389473788) and *Company of the Ring* (rev. 1387522663), CC BY-SA 4.0. Neo4j Labs, *rdflib-neo4j*, github.com/neo4j-labs/rdflib-neo4j. W3C, *RDF Schema 1.1* (2014). INF 528 lecture notes L08 (Knowledge Graphs), L09 (Ontologies), L13 (Combining LLMs with Knowledge Graphs).
