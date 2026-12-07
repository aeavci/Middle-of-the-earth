# INF 528 - Assignment 4: The Lord of the Rings Knowledge Graph

Topic 8: *The Lord of the Rings - The Fellowship and Middle-earth*.
Group: Mirza Muhammed Kalidağ (25411003), Adam NAJI (86401113), Arif Erdem Avcı (26411008).
Repository: https://github.com/aeavci/Middle-of-the-earth
Statement: INF 528 Assignment 4 (course handout, not included in the repository). Deadline: **Monday 7 December 2026, 23:59**. Presentation: **Tuesday 8 December 2026** (10 min).

The project follows the formula of the assignment, *LPG + Ontology + Inference = Knowledge Graph*. On top of the graph it adds a GraphRAG (Text2Cypher) chatbot:
`user question -> LLM (Text2Cypher) -> Neo4j -> LLM (grounded answer)`.

## Status

| Part | Status |
|---|---|
| Task 1 - text, entity/relationship list, LPG in Cypher | done |
| Task 2 - RDFS ontology, rdflib-neo4j, INSTANCE_OF, domain/range check, inference rule | done, verified end to end (`results/build_kg_output.txt`) |
| Task 3 - GraphRAG chatbot, Colab notebook, 12 test questions | done: run in Colab with Gemini on 6 Dec 2026 (`results/test_results.json`). Our verdict: v1 9 correct / 2 incomplete / 1 wrong, v2 10 / 2 / 0. Repeat run of v1 and v2 on 7 Dec (`results/test_results_run2.json`): v1 10 / 1 / 1, v2 9 / 3 / 0. Prompt v3 (one fix per error of v1 and v2), run in Colab on 7 Dec (`results/test_results_v3.json`): 12 / 0 / 0 |
| Cypher export file | done: `export/lotr_kg_export.cypher` (tested: it rebuilds the same graph) |
| Report (PDF) and slides (PPTX) | done with the real results (report: 4 pages + appendix). Still to check: the AI-use note (yellow field) |
| GitHub repository | https://github.com/aeavci/Middle-of-the-earth |

## Project structure

```
Middle-of-the-earth/
├── README.md
├── requirements.txt
├── .env.example                      template for the Neo4j connection settings
├── text/
│   ├── source_texts.md               the two Wikipedia articles used (about 5 pages)
│   └── entity_relationship_list.md   flat list: 18 nodes, 23 relationships
├── cypher/
│   ├── 01_lpg.cypher                 Task 1: CREATE statements of the LPG
│   ├── 02_instance_of.cypher         Task 2: link each node to its class
│   ├── 03_domain_range_check.cypher  Task 2: domain/range check
│   └── 04_inference.cypher           Task 2: rule R1, COMPANION_OF {inferred: true}
├── ontology/
│   ├── build_ontology.py             builds the RDFS ontology with rdflib
│   ├── lotr_ontology.ttl             the ontology (Turtle, 47 triples)
│   └── load_ontology.py              loads the .ttl into Neo4j with rdflib-neo4j
├── scripts/
│   ├── build_kg.py                   runs all of Tasks 1-2 in order (01 -> ontology -> 02 -> 03 -> 04 -> 03)
│   ├── export_cypher.py              writes export/lotr_kg_export.cypher from the database
│   └── make_figures.py               figures of the report and slides
├── export/
│   └── lotr_kg_export.cypher         DELIVERABLE: Cypher export (LPG + ontology + INSTANCE_OF + inferred)
├── chatbot/
│   ├── GraphRAG_chatbot.ipynb        DELIVERABLE: Colab notebook (self-contained)
│   ├── graphrag.py                   the chatbot (prompts, safety, retry, provenance)
│   ├── test_questions.py             12 test questions + reference queries + test runner
│   ├── selftest.py                   offline test of the pipeline (no LLM needed)
│   └── build_notebook.py             regenerates the notebook from the .py files
├── results/
│   ├── build_kg_output.txt           full output of scripts/build_kg.py
│   ├── test_results.json / .md       Colab run with Gemini of prompts v1 and v2 (6 Dec 2026)
│   ├── test_results_run2.json / .md  repeat run of v1 and v2 (7 Dec 2026), report Appendix A6
│   ├── test_results_v3.json / .md    Colab run with Gemini of prompt v3 (7 Dec 2026)
│   └── manual_review.json            our verdict on each answer of every run (correct / incomplete / wrong)
├── report/
│   ├── report.md                     report source (edit this)
│   ├── build_report.py               report.md + results -> report.pdf
│   ├── report.pdf                    DELIVERABLE
│   ├── schema.txt                    schema given to the LLM (Appendix A2)
│   ├── figures/                      before_after.png, ontology.png, pipeline.png
│   └── notes_task1_task2.md          first notes for Tasks 1-2 (now in the report)
└── slides/
    ├── build_slides.py               builds the deck (reads the results too)
    ├── LOTR_KG_presentation.pptx     DELIVERABLE: 10 slides with speaker notes
    ├── LOTR_KG_presentation.pdf      the same slides as PDF
    └── speaker_notes.md              the speaker notes of every slide, split between the three speakers
```

## The model in short

- **LPG (Task 1).** Labels `Character`, `Group`, `Place`, `Artifact`. The race of a character is a string property (`race: 'Hobbit'`). Relationship types: `MEMBER_OF`, `LEADS`, `HEIR_OF`, `GARDENER_OF`, `CREATED`, `FORGED_IN`, `POSSESSED`, `BEARS`, `TRIED_TO_TAKE`, `LIVES_IN`, `ROUTE_TO {order}`.
- **Ontology (Task 2).** Classes `Character`, `Group`, `Place`, `Artifact`. `Hobbit`, `Man`, `Elf`, `Dwarf`, `Wizard` are `rdfs:subClassOf Character`. Domain and range are declared for `MEMBER_OF`, `LIVES_IN`, `ROUTE_TO`, `BEARS` and `COMPANION_OF`. Namespace: `http://example.org/lotr#`.
- **INSTANCE_OF.** Each node points to its most specific class (Frodo to `Hobbit`).
- **Inference rule R1.** Two members of the same group are companions. `(a)-[:MEMBER_OF]->(g)<-[:MEMBER_OF]-(b)` creates `(a)-[:COMPANION_OF {inferred: true}]->(b)`. The relationship is symmetric, so it is stored once per pair (36 pairs) and must be queried without direction.
- **Whole KG.** 32 nodes and 92 relationships: 23 LPG, 15 ontology, 18 INSTANCE_OF, 36 inferred.
- **Chatbot (Task 3).** The schema is read from Neo4j. Three prompt versions: v1 has the schema only; v2 adds the exact names, the relationship meanings, rules, two examples, `COMPANION_OF` made undirected by the code, and one retry with the error; v3 fixes the errors seen in the v1/v2 run (entity questions return relationships too, comparisons return every value, kinds come from the ontology, the LLM may answer `NONE`, unknown relationship types are refused by the code). Queries are read-only (checked, plus a READ transaction). Every answer ends with its provenance (explicit / inferred), computed by the code.

## How to run

### 1. Python environment (Python 3.9 or later)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the Neo4j settings (Aura: `neo4j+s://...` URI and password).

### 2. Build the Knowledge Graph (Tasks 1-2)

```bash
python scripts/build_kg.py --reset     # deletes the database content, then runs every step
```

Expected output (see `results/build_kg_output.txt`): 18 nodes and 23 relationships, `IMPORTED 47 TRIPLES`, 18 INSTANCE_OF links, 0 domain/range violations, Gimli 0 companions before the rule and 8 after, 36 inferred relationships.
The steps can also be run by hand in the Aura Query tab: `cypher/01_lpg.cypher`, `python ontology/load_ontology.py`, `02`, `03`, `04`, `03`.

Shortcut: on an empty database, `export/lotr_kg_export.cypher` alone rebuilds the whole KG.

### 3. Chatbot in Google Colab (Task 3)

1. Open https://colab.research.google.com, then *File -> Upload notebook* and select `chatbot/GraphRAG_chatbot.ipynb`, or open it straight from GitHub: https://colab.research.google.com/github/aeavci/Middle-of-the-earth/blob/main/chatbot/GraphRAG_chatbot.ipynb
2. In the *Secrets* panel (key icon on the left), add `NEO4J_URI`, `NEO4J_USERNAME` and `NEO4J_PASSWORD`, and switch on *Notebook access* for each.
3. *Runtime -> Run all*. The default LLM is Gemini through Colab's built-in `google.colab.ai`, which needs no API key. The model list is printed; set `MODEL` to choose one. If the database is empty, the notebook rebuilds the graph from the embedded export.
4. The test cell runs the 12 questions with prompt v3 (`TEST_VERSIONS`; v1 and v2 were run on 6 Dec), then downloads `test_results_v3.json` and `test_results_v3.md`. Put both in `results/`. The report and slides merge them with `test_results.json`.

To use an API instead, set `PROVIDER = "anthropic"`, `"openai"` or `"gemini"` and add the key to the Secrets panel. `"manual"` prints each prompt so it can be pasted into a chat interface.

### 4. Report and slides

```bash
python report/build_report.py     # -> report/report.pdf (uses Microsoft Edge or Chrome to print)
python slides/build_slides.py     # -> slides/LOTR_KG_presentation.pptx
```

Both read `results/test_results.json` and our verdicts in `results/manual_review.json` (edit that file if you disagree with a verdict, then rebuild). Without results, the test sections show a yellow placeholder. The group names, the GitHub link and the AI-use note are edited in `report/report.md` and on the first slide.

### 5. Offline checks (no LLM)

```bash
python chatbot/selftest.py        # reference queries, safety check, repair, retry, provenance
python scripts/export_cypher.py   # regenerate the export from the database
python scripts/make_figures.py    # regenerate the figures
python chatbot/build_notebook.py  # regenerate the notebook after editing graphrag.py / test_questions.py
```

## Sources

- Wikipedia, *The Fellowship of the Ring* and *Company of the Ring* (revisions listed in `text/source_texts.md`), CC BY-SA 4.0.
- Course INF 528: L08 *Knowledge Graphs*, L09 *Ontologies*, L13 *Combining LLMs with Knowledge Graphs*.
- rdflib-neo4j: https://github.com/neo4j-labs/rdflib-neo4j
- Colab AI (`google.colab.ai`): https://medium.com/google-colab/introducing-google-colab-ai-the-easiest-way-to-use-generative-ai-in-colab-no-setup-required-eee01230e0cf
