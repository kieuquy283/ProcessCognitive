# StudentBench E1B steps 1–3: execution audit (08/12/2026)

## Gate 1 — pinned source and 280-turn sample

Branch: `research/studentbench-behavioral-e0-e1-20261126`. Source requested: `handshake-ai-research/studentbench` revision `304c8d63c726e72b60510bba3a44454fc0726721`. The local selective source has 1,139 GRE Quant and 1,000 GRE Verbal AI profiles. The existing E1 extraction reports 2,136 passing sessions, 52,601 eligible student turns, and three sessions rejected for ambiguous posttest timing. The E1 sampling manifest contains 280 distinct turn keys, 200 development and 80 locked holdout, with SHA256 `0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af`. Development and holdout source sessions do not overlap. This is a selective download; the official *full* snapshot digest has not been verified.

The three requested scripts were run again on 08/12. `download_e1_subset.py` requested 8,557 selective files at the pinned revision, but Hugging Face repeatedly returned HTTP 429 during file checks; the refresh was stopped near 85% after more than six minutes. It **did not complete**, so this run cannot independently prove the local files' remote revision or full snapshot integrity. The pre-existing local selective source contained all 2,139 expected AI profiles. `extract_e1_candidates.py` completed on it: 2,139 sessions seen, 2,136 passed, 52,601 student turns, three posttest-boundary failures. The new extraction's session CSV, turn CSV, and aggregate JSON match the previous copies **byte for byte**. `e1_context_pilot.py` completed on the new extraction: 280 keys, 200 development, 80 locked holdout, and the required SHA256. Its sampling summary and split manifest also match previous copies byte for byte. Raw source, split sheet, and all turn text stay under ignored `data/` and `annotation_work/`. No holdout utterance or prompt was exported for E1B.

Private rerun provenance: extraction CSV SHA256 values `e28a1d00254a8078b6780adbf8cd3d4e261a6c68c11a182a77a453c321859023` (sessions) and `11a899332215e794774721c27c86da8f8efab2ce07085affe4896309b763caf7` (turns); fresh split manifest SHA256 `9c9997548706dc0668f6acc93148533db1d471e953f005e2b403a8b7c9f4a93c`. The files are `annotation_work/e1_source_rerun_20261208/` and `annotation_work/e1_fresh_20261208/`.

## Gate 2 — original pilot flags and disagreements

The reported 04/12 pilot baseline remains historical evidence: 179/200 matching primary labels, 101 consensus flags, 19 short bare `REASONING_PRESENTATION` flags, and 21 disagreements. The original `A-development.json`, `B-development.json`, `development-comparison.csv`, `development-consensus-review-v0.4.csv`, and `development-disagreement-review.csv` are absent in this checkout. Accordingly, **the original 101 IDs, the original 19 IDs, the 21 A/B label pairs, and each judge's original evidence cannot be mapped or rechecked**. Neither the 04/12 agreement nor the 34 literally contaminated old prompts was recalculated from those missing files.

Private `annotation_work/e1b/development-boundary-review-v0.4c4-PROVISIONAL.csv` has 200 development IDs with excerpts from the current utterance, prior student/tutor dialogue, task, and a proposed operational label. It was produced from reconstructed source text; all 200 proposals are assistant judgments, context assessment is partial, and **zero** have researcher approval. The proposed labels cannot be called adjudications of the missing 101 or 21 case sets. The separate v0.4c run dated 05/12 has 19 *new* disagreements and does not replace the 21 original pilot disagreements.

## Gate 3 — private clean development export

The source was reconstructed into a private 200-row sheet. Cleaning v0.4c preserved current utterances and omitted 86 prior context messages affecting 57 records; reasons in the private log include assessment, past performance, score/performance, and semantic performance references. These are broader cleaning counts than the historical 34 literal pretest hits. The clean sheet is `annotation_work/e1b/development-source-sheet-CLEAN-v0.4c.csv`, SHA256 `b7510e6d27e483436bb2f5784066362804668e38f2e2cdba7fac47687d278582`.

The private 40-batch export is `annotation_work/e1b/development-v0.4c/`, with manifest SHA256 `5b384d6fdc2aa046ddfd30ccdf2531853163fe8e63ecbb4a9e202fd3029e04cf`. `e1b_clean_development_verify.py` checks all 200 prompt payloads against the clean source sheet, ordered IDs, full batch/file hashes, source keys, split separation, duplicate hashes, prior tutor consistency, and trajectory positions. Result: 200 unique IDs and source keys, zero duplicate full records, eight rows sharing a current-utterance string, zero explicit assessment/performance regex hits, and zero future-context hits. The holdout 80 is not included in prompt files. This technical pass does not establish that every possible semantic performance reference was found or that every redaction preserved sufficient prior context for labeling.

## QA and provenance

- `python -m pytest experiments/behavioral_context/tests -q`: 36 passed.
- Private development validator and the new committed technical gate: pass on 200/200 records and 40/40 prompt files.
- Raw text, case-level labels, reviewer excerpts, judge outputs, and private manifests remain ignored by Git.

## Final gate status

| Gate | Status | Remaining evidence or decision |
|---|---|---|
| Pinned selective source and 280-key sample | **Reproduced locally; remote verification incomplete** | Download refresh hit HTTP 429; official full snapshot digest remains unverified. |
| Original 101 consensus flags and 21 disagreements | **Blocked** | Recover original A/B JSON, comparison and flagged review tables to identify and assess the exact cases. |
| Clean 200-record development batch | **Technical pass; semantic/research review open** | Researcher must inspect redactions and case evidence, approve decisions, then freeze protocol. |
| 80 locked holdout | **Closed** | No prompt export or label evaluation authorized while development review is open. |

No original pilot label was invented, and no historical case was marked reviewed merely because a reconstructed utterance exists.
