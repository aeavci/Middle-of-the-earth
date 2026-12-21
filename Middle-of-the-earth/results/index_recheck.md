# Index profiling: before / after range indexes on name

Median server time over 20 runs (result_available_after + result_consumed_after).
EXPLAIN lists the planned starts. PROFILE supplies measured db hits and actual starts.

| Q | Type | db hits before | db hits after | change | EXPLAIN before | EXPLAIN after | PROFILE before | PROFILE after | ms before | ms after |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Entity information | 88 | 21 | -76% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 2 | Entity information | 30 | 17 | -43% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 3 | Entity information | 38 | 27 | -29% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 4 | Relationship | 96 | 28 | -71% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 5 | Relationship | 220 | 19 | -91% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 6 | Relationship | 84 | 26 | -69% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 7 | Path-finding | 89 | 36 | -60% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 8 | Path-finding | 99 | 46 | -54% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 9 | Path-finding | 74 | 21 | -72% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 10 | Listing | 26 | 15 | -42% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 11 | Listing | 74 | 21 | -72% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 12 | Listing | 57 | 57 | +0% | NodeByLabelScan | NodeByLabelScan | NodeByLabelScan | NodeByLabelScan | 0.0 | 0.0 |
| 13 | Comparison | 69 | 69 | +0% | NodeByLabelScan | NodeByLabelScan | NodeByLabelScan | NodeByLabelScan | 0.0 | 0.0 |
| 14 | Comparison | 134 | 69 | -49% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 15 | Comparison | 32 | 23 | -28% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| 16 | Wikidata | 49 | 40 | -18% | NodeByLabelScan | NodeIndexSeek | NodeByLabelScan | NodeIndexSeek | 0.0 | 0.0 |
| **Q1–Q16** | | **1259** | **535** | **-58%** | | | | | | |
| 16b | No label (LLM style) | 309 | 309 | +0% | AllNodesScan | AllNodesScan | AllNodesScan | AllNodesScan | 0.0 | 0.0 |
| **All 17** | | **1568** | **844** | **-46%** | | | | | | |
