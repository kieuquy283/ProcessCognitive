# Behavioral representations of provisional annotations

Represented 100/100 selected sessions with 2342 learner utterances. Status COMPLETE_REPRESENTATIONS. Used 20 shuffled controls per session and 2,000 session bootstrap replicates.

Primary labels drive the sequences. Secondary labels remain in the annotation table and are excluded from these representations. R1 measures 14 labels, six groups, diversity and unresolved rates. R2 uses adjacent eligible learner utterances and retains unresolved states. Entropies use base-two logarithms. R1 entropy is normalized over confirmed labels, with unresolved rates reported separately. R3 uses directed ordered co-occurrences at cumulative learner-turn distances 1, 2, 3 and 5, with 1/distance weights divided by the number of eligible pairs. Adjacency and nonadjacency remain separate. R3 includes strengths, PageRank, density, reciprocity and entropy. PageRank damping is .85, tolerance 1e-12 and maximum iterations 1000. Density and reciprocity exclude self-loops. Window-one R3 is derived from the extended R2 adjacency matrix and adds no independent ordered observations. Larger windows include nonadjacent pairs. Status nodes explicitly preserve unresolved classification, so network summaries can also reflect annotation uncertainty. These edges do not establish causal or semantic dependency. Retained prior annotation outputs may induce serial consistency. Shuffle contrasts can therefore reflect annotation artifacts as well as learner ordering.

Twenty within-session permutations preserve the full state composition. R1 invariance, adjacent R2/R3 count agreement and window pair counts are asserted for every represented session. Paired contrasts compare real order with each session mean over shuffled controls. Two thousand bootstrap draws resample sessions within wave, domain and length stratum. Reported intervals are pointwise and exploratory. Intervals describe selected order summaries conditional on unvalidated labels and the observed session shuffle means, with no additional resampling of within-session shuffle replicates. They establish neither predictive value nor educational effectiveness. No learning-outcome prediction model, independent label-quality assessment, holdout access or score-driven feature selection is performed. Pretest and posttest are attached only after annotation for future analyses.

| Domain | Metric | Sessions | Real mean | Shuffle mean | Difference | CI lower | CI upper |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | r2_coarse_conditional_entropy | 100 | 0.7827 | 0.7759 | 0.0068 | -0.0348 | 0.0517 |
| gre_quant | r2_coarse_conditional_entropy | 50 | 0.8653 | 0.8411 | 0.0242 | -0.0227 | 0.0718 |
| gre_verbal | r2_coarse_conditional_entropy | 50 | 0.7001 | 0.7106 | -0.0105 | -0.0816 | 0.0638 |
| ALL | r2_coarse_self_rate | 100 | 0.5067 | 0.4740 | 0.0327 | 0.0071 | 0.0595 |
| gre_quant | r2_coarse_self_rate | 50 | 0.5223 | 0.4943 | 0.0280 | -0.0045 | 0.0618 |
| gre_verbal | r2_coarse_self_rate | 50 | 0.4911 | 0.4536 | 0.0374 | -0.0034 | 0.0820 |
| ALL | r2_fine_conditional_entropy | 100 | 0.8440 | 0.8835 | -0.0395 | -0.0915 | 0.0122 |
| gre_quant | r2_fine_conditional_entropy | 50 | 0.9774 | 1.0406 | -0.0632 | -0.1222 | -0.0023 |
| gre_verbal | r2_fine_conditional_entropy | 50 | 0.7107 | 0.7264 | -0.0157 | -0.1027 | 0.0763 |
| ALL | r2_fine_self_rate | 100 | 0.3739 | 0.3318 | 0.0420 | 0.0170 | 0.0673 |
| gre_quant | r2_fine_self_rate | 50 | 0.3430 | 0.3113 | 0.0317 | 0.0030 | 0.0596 |
| gre_verbal | r2_fine_self_rate | 50 | 0.4047 | 0.3524 | 0.0523 | 0.0143 | 0.0929 |
| ALL | r2_status_conditional_entropy | 100 | 1.0646 | 1.1183 | -0.0537 | -0.0879 | -0.0187 |
| gre_quant | r2_status_conditional_entropy | 50 | 1.1893 | 1.2351 | -0.0458 | -0.0916 | -0.0033 |
| gre_verbal | r2_status_conditional_entropy | 50 | 0.9399 | 1.0015 | -0.0616 | -0.1134 | -0.0065 |
| ALL | r2_status_self_rate | 100 | 0.3347 | 0.3018 | 0.0329 | 0.0109 | 0.0546 |
| gre_quant | r2_status_self_rate | 50 | 0.2936 | 0.2733 | 0.0203 | -0.0034 | 0.0425 |
| gre_verbal | r2_status_self_rate | 50 | 0.3759 | 0.3304 | 0.0455 | 0.0101 | 0.0802 |
| ALL | r3_w2_density | 100 | 0.4613 | 0.4938 | -0.0325 | -0.0518 | -0.0129 |
| gre_quant | r3_w2_density | 50 | 0.4649 | 0.4783 | -0.0135 | -0.0288 | 0.0034 |
| gre_verbal | r3_w2_density | 50 | 0.4577 | 0.5092 | -0.0515 | -0.0875 | -0.0142 |
| ALL | r3_w3_density | 100 | 0.5292 | 0.5630 | -0.0337 | -0.0554 | -0.0131 |
| gre_quant | r3_w3_density | 50 | 0.5368 | 0.5532 | -0.0164 | -0.0326 | -0.0005 |
| gre_verbal | r3_w3_density | 50 | 0.5217 | 0.5727 | -0.0511 | -0.0925 | -0.0111 |
| ALL | r3_w5_density | 100 | 0.6111 | 0.6403 | -0.0292 | -0.0493 | -0.0088 |
| gre_quant | r3_w5_density | 50 | 0.6190 | 0.6380 | -0.0190 | -0.0370 | -0.0018 |
| gre_verbal | r3_w5_density | 50 | 0.6033 | 0.6427 | -0.0394 | -0.0800 | -0.0025 |
| ALL | r3_w5_edge_entropy | 100 | 3.5115 | 3.5796 | -0.0680 | -0.1069 | -0.0345 |
| gre_quant | r3_w5_edge_entropy | 50 | 3.8016 | 3.8388 | -0.0371 | -0.0680 | -0.0086 |
| gre_verbal | r3_w5_edge_entropy | 50 | 3.2214 | 3.3204 | -0.0990 | -0.1663 | -0.0372 |
| ALL | r3_w5_reciprocity | 100 | 0.6208 | 0.6485 | -0.0277 | -0.0637 | 0.0070 |
| gre_quant | r3_w5_reciprocity | 50 | 0.6734 | 0.6719 | 0.0015 | -0.0249 | 0.0291 |
| gre_verbal | r3_w5_reciprocity | 50 | 0.5682 | 0.6251 | -0.0569 | -0.1220 | 0.0104 |
