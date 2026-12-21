# Index profiling: before / after range indexes on name

Median server time over 20 runs (result_available_after + result_consumed_after).
db hits = sum of the db hits of every operator in the PROFILE plan.

| Q | Type | db hits before | db hits after | change | start operator before | start operator after | ms before | ms after |
|---|---|---|---|---|---|---|---|---|
| 1 | Entity information | 76 | 9 | -88% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 2 | Entity information | 26 | 13 | -50% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 3 | Entity information | 24 | 13 | -46% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 4 | Relationship | 80 | 2 | -98% | NodeByLabelScan | MultiNodeIndexSeek | 1.0 | 1.0 |
| 5 | Relationship | 268 | 4 | -99% | NodeByLabelScan | MultiNodeIndexSeek | 1.0 | 1.0 |
| 6 | Relationship | 76 | 14 | -82% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 7 | Path-finding | 104 | 51 | -51% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 8 | Path-finding | 118 | 65 | -45% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 9 | Path-finding | 84 | 31 | -63% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 10 | Listing | 25 | 14 | -44% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 11 | Listing | 70 | 17 | -76% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 12 | Listing | 67 | 67 | +0% | NodeByLabelScan | NodeByLabelScan | 1.0 | 1.0 |
| 13 | Comparison | 63 | 63 | +0% | NodeByLabelScan | NodeByLabelScan | 1.0 | 1.0 |
| 14 | Comparison | 108 | 45 | -58% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 15 | Comparison | 23 | 16 | -30% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 16 | Wikidata | 69 | 60 | -13% | NodeByLabelScan | NodeIndexSeek | 1.0 | 1.0 |
| 16b | No label (LLM style) | 239 | 239 | +0% | AllNodesScan | AllNodesScan | 1.0 | 1.0 |
| **total** | | **1520** | **723** | **-52%** | | | | |
