# Validation of the final export

The saved Colab answers, schema benchmark and Aura index measurements are the original 21 December 2026 runs. The following checks use Neo4j Community 5.26.0 locally, Python 3.12 and the corrected graph. Replaying a query tests the database result without asking a model for a new answer.

## Changes since the measurements

- A batch SPARQL query retrieved P1080 for the 81 linked QIDs. Each returned Q81738, Tolkien’s legendarium. All 81 also have P31. The linking ID is excluded from the two-property test.
- P520 now maps non-weapon equipment to POSSESSED. The Phial of Galadriel retains the P520 source. The confirmation table reports the type and direction of the stored edge.
- For a simple unqualified battle participant listing, the chatbot now includes groups when the generated name query restricts the match to characters. Explicit requests for characters stay restricted.

## Reproduction checks

1. The Cypher source and ontology build produced 140 nodes and 465 edges. Integration added five works and 172 edges. The final export reloaded with the same node and relationship properties. The one-time upgrade from the earlier export yielded the same graph.
2. All 301 edges governed by the ontology passed domain and range checks. R1 generated 39, R2 generated 27 and R3 generated 43 inferred edges. Of the latter, 23 require R2.
3. All 16 reference queries returned their expected rows. The notebook connected and ran the three demonstration questions with the reference provider.
4. Replaying all 16 saved evaluation queries and the 96 benchmark queries reproduced their original automatic verdicts. Applying the new repair to the two failed Q10 queries separately returned all four expected names. The original scores remain unchanged.
5. The corrected schema adds a field. Using tiktoken 0.14.0 with o200k_base, the mean estimated schema size went from 1,926 to 214 tokens with pruning. The corresponding prompt sizes were 3,112 and 1,401. The original model run used 1,896 and 213 schema tokens. No new model timings or accuracy measurements are claimed.
6. The [local index repeat](index_recheck.md) records EXPLAIN and PROFILE separately. Both showed index seeks for 14 of 16 questions after indexing. The total fell from 1,259 to 535 database hits. Values of 0.0 ms are below timer resolution. The original [Aura results](index_profile.md) were 1,281 and 484 hits. Both totals exclude the extra unlabelled control Q16b.

Use `python chatbot/test_v4.py` for offline tests and `python chatbot/selftest.py` for database checks. Run `python chatbot/replay.py` to reproduce the 112 query checks and test the two repairs. Run `python scripts/profile_indexes.py` on a dedicated copy to regenerate index_recheck.json and index_recheck.md.
