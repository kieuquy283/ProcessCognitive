# Hybrid BGE annotation experiment

Status PROVISIONAL_COMPLETE. Evaluated 2342/2342 turns. Completed sessions 100/100. All labels are unvalidated provisional decisions.

```text
    domain  sessions  eligible  evaluated  pending  EXACT_FIT  AMBIGUOUS  NO_FIT  INSUFFICIENT_CONTEXT  exact_fit_rate  ambiguous_rate  no_fit_rate  insufficient_context_rate  mean_turns  median_turns  minimum_turns  maximum_turns  strict_coverage  potential_coverage
       ALL       100      2342       2342        0       1984         43     295                    20        0.847139        0.018360     0.125961                   0.008540       23.42          19.5              3             98         0.847139            0.865500
 gre_quant        50      1423       1423        0       1244         22     147                    10        0.874209        0.015460     0.103303                   0.007027       28.46          25.0              3             98         0.874209            0.889670
gre_verbal        50       919        919        0        740         21     148                    10        0.805223        0.022851     0.161045                   0.010881       18.38          16.5              3             59         0.805223            0.828074
```

Coverage denominators include evaluated turns only. Pending turns remain explicit. EXACT_FIT primary labels alone enter label distributions. Session-stratified percentile bootstrap resamples sessions within wave, domain and length stratum. Reported intervals are pointwise. Zero observed classes have degenerate bootstrap intervals, which do not rule out rare behaviors. Intervals describe sampling variation conditional on machine labels and exclude annotation error. Quant-minus-Verbal comparisons are exploratory. No confirmatory significance, accuracy, agreement, learning-effect or causal claims are made.

The sample balances domains and length strata and excludes teacher sessions, holdouts and published repeats. Results do not estimate natural StudentBench frequencies. Session IDs do not establish independent individuals. Partial completion may bias distributions. Mixed teacher protocols, unsupported semantic classes, lossy context pooling, assessment redaction and a single generative source limit semantic validity. Routing sources are selected by difficulty and are not independent annotators. Resumed conversations retain prior annotation outputs and may induce serial consistency or cross-session anchoring. Observed sequence structure may therefore reflect annotator context as well as learner dialogue. Context redaction is heuristic and cannot guarantee detection of every indirect assessment disclosure. Review CSVs await qualitative analysis. Taxonomy extensions require further evidence.

Adjacent pairs 2242; pairs affected by unresolved or pending states 562. Such states remain in sequence. Fine and coarse matrices never join across removed turns or sessions. Raw dialogue and detailed labels remain private. Runtime, source and artifact hashes are recorded in provenance.json.

## Observed distributions

| domain | sessions | evaluated | pending | strict | potential | no_fit | ambiguous | insufficient |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | 100 | 2342 | 0 | 84.71% | 86.55% | 12.60% | 1.84% | 0.85% |
| gre_quant | 50 | 1423 | 0 | 87.42% | 88.97% | 10.33% | 1.55% | 0.70% |
| gre_verbal | 50 | 919 | 0 | 80.52% | 82.81% | 16.10% | 2.29% | 1.09% |

| label | count | percent | CI95 | sessions |
| --- | --- | --- | --- | --- |
| CQ | 14 | 0.60% | 0.35% to 0.88% | 14 |
| PQ | 236 | 10.08% | 7.67% to 12.64% | 55 |
| REQ | 59 | 2.52% | 1.63% to 3.53% | 30 |
| EVQ | 160 | 6.83% | 5.22% to 8.49% | 51 |
| A | 18 | 0.77% | 0.35% to 1.23% | 12 |
| FB | 112 | 4.78% | 3.14% to 6.70% | 40 |
| C | 689 | 29.42% | 24.14% to 34.39% | 73 |
| P | 168 | 7.17% | 5.32% to 9.27% | 40 |
| RE | 239 | 10.20% | 7.62% to 13.12% | 48 |
| AP | 66 | 2.82% | 1.86% to 4.03% | 37 |
| RFQ | 0 | 0.00% | 0.00% to 0.00% | 0 |
| RF | 92 | 3.93% | 2.77% to 5.15% | 39 |
| RFN | 127 | 5.42% | 4.01% to 6.94% | 50 |
| OT | 4 | 0.17% | 0.00% to 0.37% | 3 |

Micro proportions weight utterances equally. The mean_session_fraction column weights sessions equally. Conditional percentages among confirmed labels are separate CSV fields. Tutor comparisons remain descriptive and may reflect task, session length or sampling composition.

Annotation sources {"HYDROGEN": 2333, "SEMANTIC": 9}.

Incremental CLI usage counters {"input_tokens": 3451585, "output_tokens": 954969, "thinking_tokens": 713002, "cache_read_tokens": 63465507, "total_tokens": 4406554}. Cache-read and thinking counters are retained separately and are not added to the CLI total-token field. These counters are not billed-dollar estimates.

The classifier uses BAAI/bge-base-en-v1.5 with 768-dimensional ONNX embeddings and 3072 concatenated features, two balanced LogisticRegression heads and 2922 training utterances with inherited provisional labels. Label probability 0.85, fit probability 0.85, label margin 0.2, fit margin 0.2, nearest similarity 0.85, five-neighbor agreement 0.8 and minimum label support 20 were fixed before target routing. Gates were not calibrated as accuracy estimates. Hybrid routing does not demonstrate improved accuracy. Training teachers and sampled target sessions are disjoint.

Requested generation model gemini-4-hydrogen-medium. Actual model verification is recorded from CLI init events in provenance. Generation temperature, seed and reasoning effort were not exposed. Sampling seeds [20261217, 20261218]; bootstrap seed 20261217.

Wang T0 is retained provisionally. Frequencies and coverage alone cannot justify adding categories, extending definitions or claiming transfer validity. NO_FIT and AMBIGUOUS inventories support a later qualitative review. Independent label assessment remains outstanding.

Sources include [Wang et al.](https://doi.org/10.1007/s10639-024-13195-9), [StudentBench pinned revision](https://huggingface.co/datasets/handshake-ai-research/studentbench/tree/304c8d63c726e72b60510bba3a44454fc0726721), and [BGE-base model card](https://huggingface.co/BAAI/bge-base-en-v1.5).
