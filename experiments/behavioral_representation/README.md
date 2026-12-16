# Behavioral representations R1–R3

Python 3.10, CLI only. Frozen methods in protocol.md. All dataset and label outputs must remain under ignored annotation_work/. This code has no keyword classifier and no configured automatic LLM backend. Annotation decisions are semantic inputs, recorded with context hashes.

## Run with existing E1T data

From the repository root of research/behavioral-representations, install requirements and run tests.

```powershell
python -m pip install -r experiments/behavioral_representation/requirements.txt
python -m unittest discover -s experiments/behavioral_representation -p test_*.py -v
```

Set paths for your checkout. In the current isolated worktree, both source and output are sibling directories.

```powershell
$sourcePath = '../e1t_wang100'
$outputPath = '../behavioral_full_new_run'
python experiments/behavioral_representation/run.py prepare --source $sourcePath --out $outputPath
python experiments/behavioral_representation/run.py status --out $outputPath
python experiments/behavioral_representation/run.py build --out $outputPath --legacy --name historical_final --shuffles 20
python experiments/behavioral_representation/validate.py "$outputPath/historical_final"
python experiments/behavioral_representation/plots.py "$outputPath/historical_final"
python experiments/behavioral_representation/demo.py --out $outputPath --artifact historical_final
```

prepare refuses existing checkpoints. build refuses existing artifact directories. Stop on any command error. Dataset recovery, if needed, uses experiments/taxonomy_transfer/recover.py with a new E1T-compatible source directory and the pinned revision. Recovery recreates E1 inputs but does not create the private reference labels or source codebook; obtain those from the preserved local E1T package. Original historical annotation CSV must match its provenance hash.

## Resume full permitted-context annotation

```powershell
python experiments/behavioral_representation/run.py next --out $outputPath
```

Read next_batch.json. One earliest pending turn is supplied, with all preceding permitted dialogue and shown task. Assessment-bearing messages are conservatively quarantined. No future turn or score columns are supplied. The current text still needs semantic review for embedded outcome information; do not use that information if present. Model metadata must be actual metadata, or null if unavailable.

Save a JSON array of decisions. Required fields are utterance_id, context_sha, fit_status, primary_label, alternative_labels (array), secondary_labels (array), evidence, reason and full_context_reviewed (true only after reading). Optional model_id and reasoning_effort must be verified or null. EXACT_FIT has a Wang primary, AMBIGUOUS has no primary and at least two candidates, NO_FIT and INSUFFICIENT_CONTEXT have neither primary nor candidates. Codebook is frozen by hash. Import the saved file, then repeat next.

```powershell
python experiments/behavioral_representation/run.py ingest --out $outputPath --decisions 'private_decisions.json'
python experiments/behavioral_representation/run.py status --out $outputPath
python experiments/behavioral_representation/run.py build --out $outputPath --name full_context_final --shuffles 20
python experiments/behavioral_representation/validate.py "$outputPath/full_context_final"
```

Only complete sessions produce features. Incomplete/sealed sessions remain visible in cohort_status.csv and combined_all_sessions.csv without imputing missing features. Historical labels are never imported into this checkpoint as full-context labels. Holdout cannot be selected by next. A protocol-approved held-out release requires a separate implementation after original review and freeze conditions are met; there is no bypass flag.

## Deterministic rerun and demo

```powershell
python experiments/behavioral_representation/run.py build --out $outputPath --legacy --name historical_check --shuffles 20
python experiments/behavioral_representation/validate.py "$outputPath/historical_final" --compare "$outputPath/historical_check"
```

The comparator checks CSV values exactly. It also verifies file hashes, state counts, valid pairs, row probabilities, lag weights, permutations and ngrams. Snapshot summaries include code hashes, input hashes, protocol and seed. The CLI demo reads precomputed artifacts without printing dialogue, IDs or scores. For the current completed run use --out ../behavioral_full --artifact historical_final. Four static figures cover R1 groups, R2 expanded transitions, R3 density and observed/shuffled transition entropy. No claim about predictive or educational effectiveness follows from those plots.

The root report generator consumes historical_final and full_context_final after both exist.

```powershell
python experiments/behavioral_representation/plots.py "$outputPath/full_context_final"
python experiments/behavioral_representation/report.py --out $outputPath --report reports/StudentBench_R1_R2_R3_report.md
```

If checkpoint.sqlite is backed up, close active writer connections first. Keep decisions/ archives and provenance with the backup. Never publish the SQLite file, session CSVs, source trajectories or annotation files.
