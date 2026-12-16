# Hybrid BGE annotation experiment

Status PROVISIONAL_COMPLETE. Evaluated 1238/1238 turns. Completed sessions 50/50. All labels are unvalidated provisional decisions.

```text
    domain  sessions  eligible  evaluated  pending  EXACT_FIT  AMBIGUOUS  NO_FIT  INSUFFICIENT_CONTEXT  exact_fit_rate  ambiguous_rate  no_fit_rate  insufficient_context_rate  mean_turns  median_turns  minimum_turns  maximum_turns  strict_coverage  potential_coverage
       ALL        50      1238       1238        0       1044         16     172                     6        0.843296        0.012924     0.138934                   0.004847       24.76          19.0              3             98         0.843296            0.856220
 gre_quant        25       759        759        0        646         15      97                     1        0.851120        0.019763     0.127800                   0.001318       30.36          24.0              4             98         0.851120            0.870883
gre_verbal        25       479        479        0        398          1      75                     5        0.830898        0.002088     0.156576                   0.010438       19.16          17.0              3             59         0.830898            0.832985
```

Coverage denominators include evaluated turns only. Pending turns remain explicit. EXACT_FIT primary labels alone enter label distributions. Session-stratified percentile bootstrap resamples sessions within domain and length stratum. Intervals describe sampling variation conditional on machine labels and exclude annotation error. Quant-minus-Verbal comparisons are exploratory. No confirmatory significance, accuracy, agreement, learning-effect or causal claims are made.

The sample balances domains and length strata and excludes teacher sessions, holdouts and published repeats. Results do not estimate natural StudentBench frequencies. Session IDs do not establish independent individuals. Partial completion may bias distributions. Mixed teacher protocols, unsupported semantic classes, lossy context pooling, assessment redaction and a single generative source limit semantic validity. Routing sources are selected by difficulty and are not independent annotators. Review CSVs await qualitative analysis. Taxonomy extensions require further evidence.

Adjacent pairs 1188; pairs affected by unresolved or pending states 308. Such states remain in sequence. Fine and coarse matrices never join across removed turns or sessions. Raw dialogue and detailed labels remain private. Runtime, source and artifact hashes are recorded in provenance.json.

## Observed distributions

| domain | sessions | evaluated | pending | strict | potential | no_fit | ambiguous | insufficient |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | 50 | 1238 | 0 | 84.33% | 85.62% | 13.89% | 1.29% | 0.48% |
| gre_quant | 25 | 759 | 0 | 85.11% | 87.09% | 12.78% | 1.98% | 0.13% |
| gre_verbal | 25 | 479 | 0 | 83.09% | 83.30% | 15.66% | 0.21% | 1.04% |

| label | count | percent | CI95 | sessions |
| --- | --- | --- | --- | --- |
| CQ | 11 | 0.89% | 0.50% to 1.31% | 11 |
| PQ | 134 | 10.82% | 6.99% to 15.19% | 31 |
| REQ | 41 | 3.31% | 1.90% to 4.96% | 19 |
| EVQ | 86 | 6.95% | 4.77% to 9.26% | 27 |
| A | 9 | 0.73% | 0.17% to 1.36% | 6 |
| FB | 50 | 4.04% | 2.13% to 6.71% | 22 |
| C | 354 | 28.59% | 20.83% to 35.93% | 36 |
| P | 79 | 6.38% | 4.01% to 9.23% | 18 |
| RE | 113 | 9.13% | 5.71% to 13.40% | 23 |
| AP | 44 | 3.55% | 1.98% to 5.72% | 21 |
| RFQ | 0 | 0.00% | 0.00% to 0.00% | 0 |
| RF | 49 | 3.96% | 2.39% to 5.80% | 22 |
| RFN | 72 | 5.82% | 3.81% to 7.99% | 24 |
| OT | 2 | 0.16% | 0.00% to 0.40% | 2 |

Annotation sources {"HYDROGEN": 1235, "SEMANTIC": 3}.

Incremental CLI usage counters {"input_tokens": 1902694, "output_tokens": 488700, "thinking_tokens": 362745, "cache_read_tokens": 37363226, "total_tokens": 2391394}. Cache-read and thinking counters are retained separately and are not added to the CLI total-token field. These counters are not billed-dollar estimates.

The classifier uses BAAI/bge-base-en-v1.5 with 768-dimensional ONNX embeddings and 3072 concatenated features, two balanced LogisticRegression heads and 2922 inherited provisional teachers. Label probability 0.85, fit probability 0.85, label margin 0.2, fit margin 0.2, nearest similarity 0.85, five-neighbor agreement 0.8 and minimum label support 20 were fixed before target routing. Gates were not calibrated as accuracy estimates. Hybrid routing does not demonstrate improved accuracy. Training teachers and sampled target sessions are disjoint.

Wang T0 is retained provisionally. Frequencies and coverage alone cannot justify adding categories, extending definitions or claiming transfer validity. NO_FIT and AMBIGUOUS inventories support a later qualitative review. Independent label assessment remains outstanding.

Sources include [Wang et al.](https://doi.org/10.1007/s10639-024-13195-9), [StudentBench pinned revision](https://huggingface.co/datasets/handshake-ai-research/studentbench/tree/304c8d63c726e72b60510bba3a44454fc0726721), and [BGE-base model card](https://huggingface.co/BAAI/bge-base-en-v1.5).
