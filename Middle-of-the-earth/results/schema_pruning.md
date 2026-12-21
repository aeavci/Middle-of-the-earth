# Schema pruning: full schema against pruned schema

Provider: colab, model: google/gemini-3.8-flash, 2026-12-21 15:16. Prompt v4, 3 run(s) per question and mode, median per question, then the mean of the medians. Token counts: tiktoken estimate (schema tokens are always an estimate).

`match` = the result contains every value of the reference query (automatic check, not the final verdict).
The pruned mode needed a second attempt, with the full schema, in 0 of 48 runs; its cost is included in the totals.

| Q | Type | schema tokens full -> pruned | prompt tokens full -> pruned | query s full -> pruned | total tokens full -> pruned | total s full -> pruned | match full | match pruned |
|---|---|---|---|---|---|---|---|---|
| 1 | Entity information | 1896 -> 288 (-85%) | 3077 -> 1470 (-52%) | 4.98 -> 3.22 (-35%) | 4089 -> 2485 (-39%) | 13.59 -> 11.02 (-19%) | 3/3 | 3/3 |
| 2 | Entity information | 1896 -> 122 (-94%) | 3077 -> 1304 (-58%) | 7.78 -> 4.45 (-43%) | 3687 -> 1912 (-48%) | 13.94 -> 9.60 (-31%) | 3/3 | 3/3 |
| 3 | Entity information | 1896 -> 158 (-92%) | 3082 -> 1345 (-56%) | 10.33 -> 4.40 (-57%) | 3945 -> 2209 (-44%) | 15.16 -> 9.63 (-36%) | 3/3 | 3/3 |
| 4 | Relationship | 1896 -> 491 (-74%) | 3083 -> 1679 (-46%) | 3.31 -> 3.32 (+0%) | 3554 -> 2150 (-40%) | 7.39 -> 7.08 (-4%) | 3/3 | 3/3 |
| 5 | Relationship | 1896 -> 503 (-73%) | 3080 -> 1688 (-45%) | 3.63 -> 4.19 (+15%) | 3476 -> 2084 (-40%) | 6.84 -> 9.74 (+42%) | 0/3 | 0/3 |
| 6 | Relationship | 1896 -> 131 (-93%) | 3080 -> 1316 (-57%) | 52.47 -> 16.40 (-69%) | 3526 -> 1762 (-50%) | 116.76 -> 20.25 (-83%) | 3/3 | 2/3 |
| 7 | Path-finding | 1896 -> 141 (-93%) | 3085 -> 1331 (-57%) | 4.38 -> 8.40 (+92%) | 3496 -> 1742 (-50%) | 7.68 -> 12.50 (+63%) | 3/3 | 3/3 |
| 8 | Path-finding | 1896 -> 150 (-92%) | 3085 -> 1340 (-57%) | 30.49 -> 11.33 (-63%) | 6819 -> 1769 (-74%) | 52.83 -> 15.11 (-71%) | 3/3 | 3/3 |
| 9 | Path-finding | 1896 -> 142 (-93%) | 3083 -> 1330 (-57%) | 4.79 -> 3.61 (-25%) | 3479 -> 1726 (-50%) | 8.51 -> 7.32 (-14%) | 3/3 | 3/3 |
| 10 | Listing | 1896 -> 110 (-94%) | 3081 -> 1296 (-58%) | 41.14 -> 26.97 (-34%) | 3412 -> 1649 (-52%) | 111.78 -> 31.01 (-72%) | 1/3 | 3/3 |
| 11 | Listing | 1896 -> 120 (-94%) | 3078 -> 1303 (-58%) | 10.55 -> 7.98 (-24%) | 3417 -> 1642 (-52%) | 15.31 -> 10.83 (-29%) | 3/3 | 3/3 |
| 12 | Listing | 1896 -> 158 (-92%) | 3077 -> 1339 (-56%) | 4.89 -> 4.02 (-18%) | 3453 -> 1715 (-50%) | 8.53 -> 7.22 (-15%) | 3/3 | 3/3 |
| 13 | Comparison | 1896 -> 158 (-92%) | 3083 -> 1345 (-56%) | 12.23 -> 10.07 (-18%) | 3474 -> 1731 (-50%) | 16.06 -> 13.73 (-15%) | 3/3 | 3/3 |
| 14 | Comparison | 1896 -> 139 (-93%) | 3083 -> 1327 (-57%) | 15.17 -> 10.33 (-32%) | 3499 -> 1729 (-51%) | 18.33 -> 13.89 (-24%) | 3/3 | 3/3 |
| 15 | Comparison | 1896 -> 377 (-80%) | 3087 -> 1568 (-49%) | 36.08 -> 16.59 (-54%) | 3515 -> 1998 (-43%) | 39.12 -> 20.90 (-47%) | 3/3 | 3/3 |
| 16 | Wikidata | 1896 -> 214 (-89%) | 3087 -> 1406 (-54%) | 5.18 -> 5.75 (+11%) | 3511 -> 1830 (-48%) | 8.63 -> 8.92 (+3%) | 0/3 | 0/3 |
| **mean** | | 1896 -> 213 (-89%) | 3082 -> 1399 (-55%) | 15.46 -> 8.82 (-43%) | 3772 -> 1883 (-50%) | 28.78 -> 13.05 (-55%) | 40/48 | 41/48 |

## Notes on timing and answer accuracy

- **Timeout-adjusted timing:** Four full-schema runs hit Colab's 60 s API timeout with retry pauses (Q6 runs 1 and 3: 68 s and 228 s; Q10 runs 2 and 3: 228 s and 68 s), inflating the raw `total s` mean above (`28.78 s -> 13.05 s`, `-55%`). Removing those failed-call wait pauses yields a corrected mean of **`20.71 s -> 13.05 s` (`-37%`)**. Across the 16 per-question medians, the **median** answer time is **`14.55 s -> 10.92 s` (`-25%`)** (and median query time is **`9.05 s -> 6.87 s` (`-24%`)**), both completely unaffected by those 4 timeouts.
- **Answer accuracy across all 96 runs:** **46/48** correct for full schema vs **48/48** correct for pruned schema. The only 2 real errors are Q10 full-schema runs 1 and 3 (which matched `:Character` only and missed `:Group` `Rohirrim`). The other 13 `partial` auto-check flags (Q5 ×6, Q16 ×6, Q6 pruned run 3) are false alarms caused by extra columns in the reference queries; all 13 answers and provenance notes are correct.
