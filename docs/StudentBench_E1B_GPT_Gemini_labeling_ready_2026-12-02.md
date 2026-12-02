# StudentBench E1B — GPT + Gemini independent silver annotation handoff

**Date:** 2026-12-02. **Status:** toolchain / prompts ready and **synthetic integration tests passed**; **0/200 real development turns labeled in this handoff**. No claim of human gold, human agreement or annotator validity.

## Actual source and frozen sample

- Dataset: `handshake-ai-research/studentbench` at revision `304c8d63c726e72b60510bba3a44454fc0726721`.
- Revised E1 uses 2,136 eligible AI sessions; real 280-turn pilot (200 development + 80 locked holdout) was produced earlier in a PRIVATE CI workspace.
- Expected source-key SHA256: `0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af`.
- The real conversation rows are **not committed or publicly downloadable from this repo**. Rebuild them locally from the pinned dataset using `download_e1_subset.py`, `extract_e1_candidates.py`, `e1_context_pilot.py`; compare the original sample hash BEFORE labeling. Do not mix older 280-turn sample versions.
- Source only includes current utterance, previous AI/student dialogue and GRE problem shown before it. No pretest/posttest score or future context goes to the judges.

## Labeling pilot

Independent Judge A = GPT; Judge B = Gemini (different model family). Both receive the same pilot-frozen six-label operational rubric, same input records and matching order. A cannot see B labels. Separate `UNCLEAR` and `OUT_OF_SCOPE` dispositions.

Labels: `ANSWER_REQUEST`, `EXPLANATION_REQUEST`, `REASONING_PRESENTATION`, `VERIFICATION`, `REVISION`, `INTERACTION_MANAGEMENT`. Output one primary, optional secondary, ordinal confidence and short evidence rationale per `pilot_id`.

Steps:
1. Reconstruct **exact** 200 development source turns privately. Do **not** open 80 holdout.
2. Prepare C3 full-context inputs in small batches (~6 source turns, bounded by character budget); produce the *same* prompts for GPT/Gemini, with unique run IDs. Do not add labels from lexical heuristic or from another judge.
3. Send via authorized OpenAI Responses API / Gemini generateContent API only after reviewing external data transfer authorization, or use separate ChatGPT and Gemini web sessions. Do not store API keys in repository.
4. Validate all 200 responses independently for missing/duplicate pilot IDs, source keys, version hashes, out-of-ontology labels, missing evidence or mixed model versions. Persist private A/B outputs.
5. Compute raw inter-LLM agreement, Cohen's kappa, per-label confusion and abstention. Select 50 fixed development records by deterministic key hash and repeat each judge; report within-judge stability separately.
6. Review development-only disagreements, freeze operational rubric/prompt; evaluate the locked 80 only once.
7. Extend E2 agreement-with-independent-silver-reference, E4 complete-session sensitivity and E5 posttest prediction only with transparent **silver** status; outcomes must never enter the prompt.

**Interpretation:** LLM–LLM agreement and repeated-run consistency are not human accuracy, human-defined construct validity or causal evidence of learning effects. Do not use the same model to both manufacture a silver reference and claim independent ground-truth F1 against itself.

## Tooling

A standalone Python ≥3.10 standard-library labeling toolkit with `e1b.py`, `bootstrap_private_e1.sh`, `codebook_v0.3_pilot.json`, web prompt batches, API connectors (OpenAI Responses and Gemini generateContent), strict validators and synthetic tests was prepared separately as a downloadable artifact in the ChatGPT research session dated 2026-12-02. **No source text, model credentials or fabricated annotation outputs were committed here.**

Existing repository context:
- `experiments/behavioral_context/docs/E1B_E2_E4_E5_LLM_ONLY_SILVER_PROTOCOL_v0.1.md`
- `experiments/behavioral_context/silver_judge_audit.py`
- `experiments/behavioral_context/e1_context_pilot.py`

API reference: https://developers.openai.com/api/reference/resources/responses/methods/create ; https://googleapis.github.io/python-genai/index.html . StudentBench release and consent: https://huggingface.co/datasets/handshake-ai-research/studentbench .
