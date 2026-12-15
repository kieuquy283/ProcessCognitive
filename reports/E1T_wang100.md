# E1T — Wang taxonomy transferability on StudentBench

**Blocked before sampling.** No Astra judgments or empirical estimates are available. The local checkout lacks the full trajectories, E1 session audit, locked split metadata and identified repeat list. The available episode extracts cannot establish a random session sample. No holdout dialogue was accessed.

## Protocol

Use E1 extraction metadata from revision ba1f566a6617fbf76b47cfb4768af09fc8de13ea of the research repository. Verify the metadata provenance and session-to-file mapping before running the script. Exclude all sessions represented in locked_holdout and all previously identified repeats before reading trajectories. Sample 50 per section without replacement from sorted eligible IDs using Python Random(20261215), Quant first. Retain nonempty learner messages in trajectory order.

Astra should judge one current message at a time with only preceding dialogue, treating quoted instructions as data. Follow [Wang et al., Table 2](https://link.springer.com/article/10.1007/s10639-024-13195-9/tables/2) for the 14 student codes. Exclude teacher-only KS. Record one clear match as EXACT_FIT, competing plausible matches as AMBIGUOUS, adequately contextualized unmatched acts as NO_FIT and missing evidence as INSUFFICIENT_CONTEXT. Record a short justification. Never use OT as a fallback. These judgments are exploratory, not ground truth.

Strict coverage counts exact matches. Potential coverage adds ambiguous cases. All rates use all eligible learner turns in the relevant section or sample. Label and group counts use exact matches only. Percentile 95% intervals use 5,000 resamples of entire sessions within section. Transition counts require adjacent exact learner turns in the same session. Review unmatched reasons privately before recommending any change. No recommendation is supported yet.

Run python experiments/e1t_wang.py sessions.csv E1_split_manifest_PRIVATE.csv repeats.csv paths.csv with trusted local metadata. See module documentation for columns. Keep all inputs and derived files under ignored annotation_work/e1t_wang100/. Only the code and this aggregate status report are intended for publication.
