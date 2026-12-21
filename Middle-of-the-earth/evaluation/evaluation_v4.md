# Evaluation of the chatbot (prompt v4)

Run in Google Colab on 2026-12-21 with `google/gemini-3.8-flash` (`google.colab.ai`) on the benchmark graph
(145 nodes, 637 relationships). Answers: `results/test_results_v4.json`. Verdict per question:
`evaluation/review_v4.json` (compared with the gold answers and graph).

## Accuracy

| Type | Questions | Correct |
|---|---|---|
| Entity information | 3 | 3 |
| Relationship | 3 | 3 |
| Path-finding (4-5 steps) | 3 | 3 |
| Listing | 3 | 3 |
| Comparison | 3 | 3 |
| Wikidata | 1 | 1 |
| **Total** | **16** | **16 (100%)** |

The expected provenance is in all 16 answers. The test checks inclusion. Q1–Q4 also list other sources for additional facts. The Wikidata answer says "According to Wikidata".

**Limits of this number.** The prompt and the keywords of the schema pruning were written by someone who knew
the 16 questions, so they are not an independent test. Each question was asked once in this run. The
schema comparison below asked each one 6 more times and did find an error.

## Error analysis

**Real error: Q10 "Who fought in the Battle of Helm's Deep?" with the full schema, 2 of 3 runs.**
The answer names Aragorn, Gandalf and Théoden and leaves out the Rohirrim.

- Generated: `MATCH (c:Character)-[:FOUGHT_IN]->(...)`. Correct: `MATCH (fighter:Character|Group)-[:FOUGHT_IN]->(...)`.
- Cause: Text2Cypher. The LLM read "who" as "which character"; the Rohirrim are a `Group`. The graph and
  the answer step are right: the answer repeats the rows it got.
- Nothing warns the user: the query is valid and returns rows, so there is no error and no retry.
- With the pruned schema the query was right in 3 of 3 runs. A likely reason is that the pruned schema is
  short and its FOUGHT_IN line, `(:Character|Group)-[:FOUGHT_IN]->(:Event)`, stands out. 3 runs do not prove it.

**False alarms of the automatic check** (rows compared with the reference query; the answers are correct):

| Question | Flag | Reason |
|---|---|---|
| Q5 | partial, every run | the reference query also returns `inferred = false` |
| Q16 | partial, every run | the reference query also returns the Wikidata id |
| Q6 | partial, 1 pruned run | the query did not return the column `inferred`; the answer still says "inferred" |

**Service problem.** Gemini sometimes gave no reply. Each call now stops after 60 s and is tried up to 4 times.
Q10 of the accuracy run needed 4 tries.

## Follow-up on the corrected export

The current code widens simple, unrestricted battle participant listings to include groups. Both failed Q10 queries returned the missing group after repair. See [validation](../results/validation.md) for the query replay and data changes. The original model results below remain unchanged.

## Schema pruning

16 questions x 2 schemas x 3 runs = 96 runs. Median of the 3 runs per question, then over the questions.
Token counts are estimates (tiktoken), because `google.colab.ai` does not report them.

| Mean over 16 questions | Full schema | Pruned schema | Change |
|---|---|---|---|
| Schema tokens | 1,896 | 213 | -89% |
| Text2Cypher prompt tokens | 3,082 | 1,399 | -55% |
| All tokens of a question | 3,772 | 1,883 | -50% |
| Time to write the query | 15.5 s | 8.8 s | -43% |
| Time of the whole answer (*) | 20.7 s | 13.0 s | -37% |
| Runs with a correct answer (**) | 46 of 48 | 48 of 48 | |

The times are much less certain than the tokens. The speed of Gemini varied from 2.5 s to 60 s for the same kind of call,
and a few slow questions (Q6, Q8, Q10, Q15) pull the mean up. **With the median question instead of the mean, the saving is
24%** for the query (9.1 s to 6.9 s) and 25% for the whole answer (14.5 s to 10.9 s). The query was faster with pruning for
12 of the 16 questions and not for Q4, Q5, Q7 and Q16. Q8 with the full schema needed a second attempt in all 3 runs.

(*) Corrected: `total_seconds` of this run also counted the calls without a reply and the pauses after them. They were
removed for the 4 runs concerned, all with the full schema: Q6 runs 1 and 3, Q10 runs 2 and 3. Uncorrected mean: 28.8 s to
13.0 s (-55%). The code now leaves this time out by itself.

(**) Automatic check for all 96 runs; each flagged answer was checked against the gold set.
