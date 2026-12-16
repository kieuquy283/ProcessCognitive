# Hybrid behavioral annotation with BGE and Hydrogen

This is a separate unvalidated annotation method. It does not replace E1T or modify Wang T0. Private outputs stay in annotation_work/hybrid_hydrogen50_v2/. This implementation uses existing behavioral_representation utilities for causal context, SHA256 and Wang codes.

## Data flow

1. Freeze config and T0. Select 25 Quant and 25 Verbal development sessions outside E1/E5 holdout and the published repeat list. In each domain split eligible sessions by length into three equally sized pools and sample 8/9/8. Exclude every teacher-label session from the experiment sample.
2. Preserve teacher provenance. E1T labels used abbreviated context; Sol25 labels used permitted prior context. Teacher labels are provisional silver, not ground truth. Deduplicate by utterance ID, prefer Sol25 on overlaps. Sampling and training must not share sessions.
3. Rules emit candidate signals only. They cannot finalize Wang labels alone. Boundary/conflict signals route to Hydrogen even if the semantic classifier is confident.
4. CPU semantic model uses frozen MiniLM ONNX embeddings plus two Logistic Regression heads for fit status and fine label. Features combine current turn, last permitted AI response, current task and mean embeddings of all permitted earlier messages. Long text is split by characters. This is lossy; encoder tokenization may still truncate chunks, and pooled history does not preserve all ordering information. It is a new representation, not equivalent to full-context LLM judgment.
5. Provisional acceptance requires predicted EXACT_FIT, at least 20 teacher examples for that label, probability >= .85 and top-two margin >= .20. These are fixed engineering thresholds, not calibrated accuracy guarantees. Other statuses and sparse classes go to Hydrogen. Unsupported labels remain declared in semantic_metadata.json.
6. A Hydrogen batch contains at most eight targets from different sessions. Each is the earliest pending Hydrogen target in its session. Full permitted prefix is included on a fresh conversation. When the same group resumes, only unseen preceding messages are appended. No future dialogue, teacher labels, rules or semantic predictions are shown to Hydrogen. Groups are fixed by pending queue length. Start a fresh conversation after the entire group finishes.
7. Validate returned IDs and schema, save logs/usage and checkpoint, then export merged provisional decisions. Pending rows keep empty fit_status, not invented NO_FIT or INSUFFICIENT_CONTEXT.

Assessment-bearing current messages are conservatively withheld from semantic embeddings and Hydrogen, and routed for LLM review of the remaining context. Raw originals remain in private output only. This can produce insufficient context; the filter can also over-remove material and cannot detect every indirect disclosure. It is a context-safety filter, not a behavior-label rule.

## Initial preparation record

Sampling seed 20261217. The current frozen sample has 50 sessions and 1,238 turns, including 759 Quant and 479 Verbal turns. This is observed metadata, not a fabricated workload. Preparation and integrity checks completed. Encoder smoke test uses synthetic text only. Semantic training, routing and Hydrogen labeling are separate commands and have not been performed merely by preparing this directory.

## Commands

From the research worktree root annotation_work/e1t_source/:

```powershell
$outputPath = '../hybrid_hydrogen50_v2'
python -m unittest discover -s experiments/hybrid_hydrogen50 -p test_*.py -v
python experiments/hybrid_hydrogen50/workflow.py doctor --out $outputPath
python experiments/hybrid_hydrogen50/workflow.py validate --out $outputPath
```

For a fresh run, use a new output directory. prepare refuses overwrite.

```powershell
python experiments/hybrid_hydrogen50/workflow.py prepare --source ../behavioral_full --out ../hybrid_hydrogen50_new
```

Install requirements in an isolated virtual environment when reproducing. CPU preparation uses no paid API key, but downloads public model weights when first required. Model artifacts and hashes are recorded in semantic_metadata.json. Timing depends on CPU and disk. The SQLite embedding cache commits each new chunk so expensive embedding work can resume after interruption.

```powershell
python experiments/hybrid_hydrogen50/workflow.py train --out $outputPath
python experiments/hybrid_hydrogen50/workflow.py predict --out $outputPath
python experiments/hybrid_hydrogen50/workflow.py batch --out $outputPath
python experiments/hybrid_hydrogen50/hydrogen.py --out $outputPath
```

The last command is a dry run. No Hydrogen generation is invoked. Training and prediction are not quality evaluation. Teacher results should not be reported as independent reference accuracy.

## Hydrogen execution and supervision

Initial implementation checked agy 1.5.24. The current live run observed agy 1.5.32. It lists gemini-4-hydrogen-medium and supports agy usage --json. Unlike the current online guide, this binary does not support agy login --status. Use actual CLI help and the account quota response. No API key is required when account authentication is active.

Each model call passes useG1Credits=false as a session setting to disable paid-credit fallback. Persistent account settings remain unchanged. The adapter refuses generation when quota cannot be parsed. It checks the Gemini Models group, records the five-hour reset ID and permits at most two windows. It preserves 20% remaining quota and pauses if the weekly limit is empty. It does not automatically wait for reset or spend purchased credits.

```powershell
python experiments/hybrid_hydrogen50/supervise.py --out $outputPath --execute --max-batches 1
```

Inspect the first actual batch before increasing max-batches. To run multiple sequential batches, raise the explicit maximum. Use the same output directory to resume after a reset. A new five-hour window is recorded separately. If the second window ends before all targets finish, report PARTIAL.

The adapter sends a single stream-json prompt through stdin per process, resumes the saved conversation for a fixed session group, and closes stdin after the prompt. This avoids Windows command-line length limits. It reads one result event, applies a file JSON Schema, fixed Hydrogen Medium, plan mode and sandbox. It records cumulative and incremental usage separately. It never uses bypass-permission flags. The prompt forbids tool use. This mode is an agent interface, not a guarantee that every model avoids attempting a tool; permission failures and other non-success results halt execution and preserve logs. Account quota changes include unrelated activity if any. The live model path has been exercised on the first 50-session wave. Server schema compatibility and known completed-ID extras were repaired with original logs preserved. Actual label validity remains independently unassessed.

```powershell
python experiments/hybrid_hydrogen50/workflow.py export --out $outputPath
```

Outputs include sampling_manifest.csv, turns_private.csv, teachers_private.csv, codebook_T0.md, config.json, provenance.json, embedding_cache.sqlite, semantic.joblib, semantic_metadata.json, routing.csv, hydrogen_queue.csv, next_batch.json, hydrogen_decisions.json, quota_windows.json, hydrogen_logs/, annotations_provisional.csv and checkpoint.json, depending on completed stages.

## Completion meaning

PROVISIONAL_COMPLETE means every eligible sampled turn has a machine decision and integrity checks pass. It does not mean independent validation, human ground truth, or proven savings. No claim of 54% routing or 650 turns per window is encoded in the algorithm. Actual routing and quota consumption determine the outcome. No label or threshold is changed to force completion within two windows.

## V2 implementation

The prepared V2 run uses annotation_work/hybrid_hydrogen50_v2 and preserves V1 files and the same 50-session manifest. Run commands from the main checkout with --out annotation_work/hybrid_hydrogen50_v2, or use the relative worktree path above.

V2 checks fit-classifier probability >= .85 and margin >= .20 in addition to the fine-label gates. Five nearest EXACT_FIT teacher vectors must have at least .80 agreement with the proposed label, with maximum cosine similarity >= .85. These are conservative engineering choices. Similarity shares the embedding representation with the classifier and supplies correlated evidence. It is not an independent assessor. Semantic output supports a single primary label only. Multi-function behavior may require Hydrogen even where scores are high. No quality evaluation is claimed.

Context filtering uses whole-word matching so probability is retained. Messages with assessment terms are still withheld conservatively, including possible false positives. Only authorized development text is selected in new SQL preparation. The inherited V1 sample is retained without resampling.

V2 freezes groups of at most eight sessions ordered by pending queue length. Completed sessions remain members of their conversation group until the group is finished. This avoids restarting a conversation every time a session completes. Each call still presents at most one target per session. Actual server-side context retention remains untested. Positive observed quota cost receives a 1.5 safety multiplier before the next call. This cannot guarantee a 20% reserve against variable costs. Unreconciled timeouts block further generation and preserve available output because the server outcome may be unknown. No automatic retry spends quota.

An atomic hydrogen_commit.json journal stores labels and conversation state together. Startup replays it to repair split materialized files. Local checks run before committing labels. Semantic routing and export reject invalid routes or primary labels. Source hashes, routing model/code hashes, and feature fingerprints prevent silent reuse of stale files. Cache chunks remain resumable. CPU training itself resumes from completed teacher_features.npy or recomputes using cached chunks.

## Observed V2 CPU run

The completed routing run accepted one of 1,238 turns provisionally and queued 1,237 for Hydrogen. Quant has 758 pending and one accepted. Verbal has 479 pending and zero accepted. This configuration provided negligible workload reduction. The similarity threshold alone rejected 1,234 turns. The fit probability threshold rejected 1,023 and the fine-label probability rejected 1,119, with overlap among gates. No thresholds were tuned after observing this result. Sixteen tests pass. Re-running predict resumes without duplicate rows. The first eight-target Hydrogen batch was prepared in dry mode with zero generation calls.

Run python experiments/hybrid_hydrogen50/summarize.py --out annotation_work/hybrid_hydrogen50_v2 for aggregate outputs. Private report and full checkpoint remain in that output directory.

## BGE-base comparison

The isolated output directory is annotation_work/hybrid_hydrogen50_bge. It inherits the same teachers and target sessions from V2 and uses BAAI/bge-base-en-v1.5 through FastEmbed with quantized Qdrant/bge-base-en-v1.5-onnx-Q weights. Embedding dimension is 768 and the combined feature vector is 3072. MiniLM output remains preserved. CPU warmup deduplicates chunks and batches them by tokenizer length, committing after each batch. Rules and thresholds remain fixed for this comparison. Cosine score distributions differ between encoders, so acceptance counts under common thresholds cannot establish comparative annotation accuracy. The model is not fine-tuned, while the two LogisticRegression heads are trained on the inherited silver labels.

```powershell
python experiments/hybrid_hydrogen50/workflow.py train --out annotation_work/hybrid_hydrogen50_bge
python experiments/hybrid_hydrogen50/workflow.py predict --out annotation_work/hybrid_hydrogen50_bge
python experiments/hybrid_hydrogen50/workflow.py export --out annotation_work/hybrid_hydrogen50_bge
python experiments/hybrid_hydrogen50/summarize.py --out annotation_work/hybrid_hydrogen50_bge
```

## Authorized Hydrogen completion and statistical analysis

The user authorized full BGE routing and Hydrogen annotation after training on 2026-12-17. Each call sets useG1Credits=false through --settings. This replaces the earlier manual overage attestation requirement. The compatibility flag remains accepted but is not required. This setting is documented at https://antigravity.google/docs/cli/credits/ . The existing two-window quota cap and reserve remain fixed.

After the first live batch succeeds, the supervisor can continue sequentially. Stop and preserve logs on CLI errors, invalid output, unknown server outcomes or exhausted quota. No second assessor or quality validation is claimed. Technical schema and integrity validation remain mandatory for usable outputs.

```powershell
python experiments/hybrid_hydrogen50/supervise.py --out annotation_work/hybrid_hydrogen50_bge --execute --max-batches 1
python experiments/hybrid_hydrogen50/statistics_run.py --out annotation_work/hybrid_hydrogen50_bge --replicates 2000
```

Statistics cover primary EXACT_FIT label and six-group distributions, per-session rates, fit-status coverage, domain contrasts, cluster bootstrap intervals within sampling strata, adjacent transition counts and probabilities, bigrams, trigrams, unresolved inventories, actual token usage and a basic figure. They describe provisional annotations in this selected sample. Bootstrap does not account for semantic labeling error. Full-dataset population estimates, causal conclusions, human-reference accuracy and inter-rater agreement are not supported. Partial outputs retain explicit pending counts.

## Two-wave extension and R1/R2/R3

A second disjoint 50-session development sample uses seed 20261218 and 25 sessions per domain. It excludes all teacher sessions, the first sample, repeats and E1/E5 holdouts. The frozen BGE classifier is reused without retraining. Sampling seed and original classifier training seed are distinct in provenance. New embeddings may be prepared while first-wave annotation runs. Second-wave prediction and annotation begin after the first wave is complete. The quota ledger is shared across waves to retain the existing two-window cap.

The observed second sample has 1,104 eligible turns. The two selected waves together contain 100 sessions and 2,342 eligible turns. continue_wave2.ps1 waits for first-wave annotation and embedding preparation, then runs second-wave routing, Hydrogen, per-wave statistics, pooled statistics and representation construction. Partial results preserve all pending turns. Only fully annotated sessions enter R1/R2/R3. The all-session feature table retains unrepresented sessions with missing features.

```powershell
python experiments/hybrid_hydrogen50/extend_run.py prepare --parent annotation_work/hybrid_hydrogen50_bge --out annotation_work/hybrid_hydrogen50_bge_wave2 --seed 20261218
python experiments/hybrid_hydrogen50/extend_run.py warm --out annotation_work/hybrid_hydrogen50_bge_wave2
python experiments/hybrid_hydrogen50/workflow.py predict --out annotation_work/hybrid_hydrogen50_bge_wave2
python experiments/hybrid_hydrogen50/workflow.py export --out annotation_work/hybrid_hydrogen50_bge_wave2
python experiments/hybrid_hydrogen50/supervise.py --out annotation_work/hybrid_hydrogen50_bge_wave2 --execute --max-batches 500
python experiments/hybrid_hydrogen50/extend_run.py merge --parent annotation_work/hybrid_hydrogen50_bge --second annotation_work/hybrid_hydrogen50_bge_wave2 --out annotation_work/hybrid_bge100
python experiments/hybrid_hydrogen50/statistics_run.py --out annotation_work/hybrid_bge100
python experiments/hybrid_hydrogen50/represent_run.py --source annotation_work/hybrid_bge100 --out annotation_work/hybrid_bge100/representations --shuffles 20
```

R1/R2/R3 directly reuse behavioral_representation/core.py. R3 windows are distances among eligible learner utterances. Twenty seeded within-session permutations preserve all labels and unresolved states. Representation descriptive statistics and 2,000 paired session bootstrap replicates compare selected real-order metrics against the per-session shuffle mean. Pooled bootstraps preserve wave, domain and length strata. These analyses do not establish learning effectiveness, predictive value or independent label validity.

Live CLI integration required an object-root output schema and a primary-label string validated locally because empty enum entries were rejected by the server. Previously committed extra IDs can be discarded, while duplicate or unknown IDs and missing targets remain errors. Original response logs and alignment records are preserved. These are transport repairs, with Wang T0 and semantic gates unchanged.

Resumed annotation conversations retain previous Hydrogen outputs. This may introduce serial consistency and cross-session anchoring. Real-versus-shuffled structure can reflect annotation artifacts as well as learner ordering. The present run does not independently assess this risk or labeling accuracy. Context assessment quarantine is heuristic and cannot guarantee detection of every indirect disclosure.

## Completed 100-session run

Both waves completed with 2,342 provisional annotations and no pending turns. Nine turns were provisionally accepted by the semantic stage and 2,333 were annotated by Hydrogen. All 100 sessions were represented with R1/R2/R3, 20 within-session shuffle controls each and 2,000 session bootstrap replicates. Structural audit passes for all annotation IDs, text, positions, split restrictions and representation/control invariants. This does not validate semantic accuracy.

```powershell
python experiments/hybrid_hydrogen50/audit_run.py --out annotation_work/hybrid_bge100
python experiments/hybrid_hydrogen50/publish_report.py --source annotation_work/hybrid_bge100 --reports annotation_work/reproduced_aggregate_reports
```

The aggregate summary and two detailed reports are under reports/StudentBench_Hybrid100*. Detailed dialogue, annotations, features, matrices, graph data and controls remain private in annotation_work/hybrid_bge100/. Annotation and representation statistics are independently stored in their statistics.json files. Publication writes only aggregate Markdown and aggregate figures and refuses to overwrite an existing summary. Source outcome fields remain separate from behavioral feature names in representations/feature_dictionary.json.

## Fresh BGE reproduction

Private source data, verified split metadata and frozen inherited teacher annotations must be available first. This command prepares a fresh BGE run directly, without needing a manually edited config. Model and seed overrides apply only during preparation. Preparation refuses existing outputs. Under the same upstream files the seed reproduces the first-wave selected session manifest.

```powershell
python experiments/hybrid_hydrogen50/workflow.py prepare --source annotation_work/behavioral_full --out annotation_work/hybrid_bge_reproduction --embedding-model BAAI/bge-base-en-v1.5 --seed 20261217
python experiments/hybrid_hydrogen50/workflow.py train --out annotation_work/hybrid_bge_reproduction
python experiments/hybrid_hydrogen50/workflow.py predict --out annotation_work/hybrid_bge_reproduction
```

Fresh training and embedding require CPU time and public model downloads. For a short video demo, existing frozen outputs support audit, aggregate statistics and representation generation in a fresh output directory without additional Hydrogen calls. Future provider generations need not reproduce identical annotations because generation seed and temperature were not exposed by the CLI.
