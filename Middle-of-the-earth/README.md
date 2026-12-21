# INF 528 · The Lord of the Rings GraphRAG system

Mirza Muhammed Kalidağ (25411003), Adam Naji (86401113) and Arif Erdem Avcı (26411008)
Galatasaray University, Advanced Topics in Computer Engineering

- [Group repository](https://github.com/aeavci/Middle-of-the-earth) and [team pull request #2](https://github.com/aeavci/Middle-of-the-earth/pull/2)
- [Course repository](https://github.com/turhansultan/INF528) · The course pull request is pending an initial commit on the course repository.

The project expands our Assignment 4 graph across the trilogy. Cypher creates 83 story nodes and 181 facts. An RDFS ontology and three inference rules add class membership and derived relationships. The chatbot translates questions into Cypher, runs the query and cites the sources behind each answer.

## Start in Colab

1. Open [the notebook](chatbot/GraphRAG_chatbot.ipynb) in Google Colab. It embeds the Python modules, test set, Cypher export and optional migration.
2. Use a dedicated empty Neo4j database. Set `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` and `NEO4J_DATABASE` in Colab Secrets and enable notebook access. The default Gemini provider uses `google.colab.ai`. Check the available models in section 2.
3. Run through section 4 for the three examples, then jump to section 8 for interactive questions. Sections 5–7 run 16 evaluation questions and 96 benchmark trials and download the results. These can take substantial time.
4. Section 3 loads the graph only if the database is empty. For our earlier 145-node snapshot, first make a backup. Set `UPGRADE_PREVIOUS_EXPORT = True` in section 3 to apply [the one-time migration](cypher/06_snapshot_update.cypher), then return it to False. A fresh import needs no migration.

## Run locally

From this directory, use Python 3.12 and Neo4j 5.26 or a compatible Aura instance. The offline tests need no database or model. The tokenizer may download its vocabulary on first use.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python chatbot/test_v4.py
```

Copy `.env.example` to `.env` for a new installation and fill in the four Neo4j settings. Keep credentials private. To load the complete snapshot into an empty database and verify it, run

```bash
python scripts/load_export.py
python chatbot/selftest.py
python chatbot/replay.py
```

Alternatively, rebuild from the sources on a dedicated empty database. The integration step replaces project enrichment. Profiling temporarily drops and restores the six project name indexes.

```bash
python scripts/build_kg.py
python wikidata/03_integrate.py
python scripts/profile_indexes.py
python chatbot/selftest.py
python chatbot/replay.py
```

The archived snapshot keeps the build reproducible. To refresh external data separately, run `python wikidata/01_link_entities.py`, review the linking table and overrides, then run `python wikidata/02_fetch_wikidata.py` before integration. Live Wikidata results may change. After intentional graph changes, regenerate the export with `python scripts/export_cypher.py` and the notebook with `python chatbot/build_notebook.py`.

## Files and results

| Directory | Contents |
|---|---|
| [text](text/) | Five source extracts and a fact inventory with source tags. Daggers identify interpretations or background knowledge. |
| [cypher](cypher/) and [ontology](ontology/) | CREATE statements, 18 RDFS classes, 39 properties, validation, three rules and indexes. R2 feeds R3. |
| [wikidata](wikidata/) | [QID table](wikidata/entity_links.csv), search, SPARQL, integration and [per-node coverage](wikidata/integration_report.md). All 81 linked nodes have P31 and P1080. Two unmatched nodes have documented reasons. |
| [export](export/lotr_kg_export.cypher) | 145 nodes and 637 edges, including 356 explicit, 109 inferred and 172 from Wikidata. |
| [chatbot](chatbot/) | Notebook, schema pruning, query generation, answer generation, provenance and tests. |
| [evaluation](evaluation/evaluation_v4.md) | Gold answers, answer review, error analysis and limitations. |
| [results](results/) | Original Colab and Aura measurements, [new local index plans](results/index_recheck.md) and [validation notes](results/validation.md). |
| [scripts](scripts/) | Build, export, import, profiling and graph visualization. |
| [Report](report/report.pdf) and [slides](slides/LOTR_KG_final_presentation.pdf) | Five-page report plus references and appendices, presentation PDF and PowerPoint with speaker notes. |

The original Colab run scored 16/16 against the gold answers. The test questions informed prompt development. In the separate schema benchmark, two full-schema runs omitted the Rohirrim. Pruning reduced estimated total tokens by 50% and median answer time from 14.5 to 10.9 seconds. The original Aura index comparison reduced database hits by 62%. A local repeat on the corrected export reduced hits by 58%. See the validation notes for the distinction between archived model outputs and replayed queries.

To regenerate the report and slides on macOS with Google Chrome installed, run `python report/build_report.py`, `python slides/build_slides_v4.py` and `python slides/export_pdf.py`.
