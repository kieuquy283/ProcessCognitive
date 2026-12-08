# StudentBench E1B.2–E1B.3 development audit — 04/12/2026

## Evidence actually read

The audit read the private `annotation_work/e1b/A-development.json`, `B-development.json`, `development-comparison.csv`, `development-audit.json`, `development/batch_manifest.json`, and **all 40** `development-*.prompt.txt` files. Those prompts contain the 200 selected current student utterances and their prior tutor/task context. The program checked prompt-file hashes and ordered IDs, judge source/rubric/prompt/batch hashes, comparison labels/secondary labels/confidence, and recalculated raw agreement and κ. It did **not** read the 80 locked holdout prompts or original source sheet. It also consulted the prior private 21-case disagreement review as background; the new script independently verifies the 21 disagreement count but does not replace that review.

## E1B.2: 179 consensus items

Reproduced baseline: 179/200 primary matches (89.5%), Cohen κ = 0.8584285569825059, and 167/200 matching behavioral labels. The 179 consensus primaries consist of 67 `EXPLANATION_REQUEST`, 62 `REASONING_PRESENTATION`, 17 `INTERACTION_MANAGEMENT`, 15 `VERIFICATION`, 12 `UNCLEAR`, 3 `REVISION`, and 3 `ANSWER_REQUEST`; none are `OUT_OF_SCOPE`.

Every consensus item received the same set of screening checks. **101/179** were flagged for contextual review; 88 had at least one label/content flag and 13 only a literal assessment-reference flag. These flags deliberately overinclude possible conflicts and are not relabels. The strongest issue is inconsistent treatment of bare answers: 19 consensus `REASONING_PRESENTATION` items have a very short choice/result/word without an explicit step by the screening rule, while other consensus bare answers were `UNCLEAR`. Four further consensus `REASONING_PRESENTATION` items are short equations that require context to distinguish a step from a bare result. One consensus reasoning item also ends with an explicit check question. A pasted task question labeled `ANSWER_REQUEST`, a few short `INTERACTION_MANAGEMENT` acknowledgments, and possible `REVISION` cases need additional context decisions. Targeted current-utterance and preceding-tutor checks support treating these as real boundary questions, but the researcher-decision cells remain blank.

The private `annotation_work/e1b/development-consensus-review-v0.4.csv` is the **179-row case-ID table** with original labels, confidence, flags, and blank decision fields. The adjacent `development-consensus-findings-v0.4-PRIVATE.md` gives case IDs by finding and records the targeted context observations. Both are excluded from Git by `.gitignore`. Neither raw chats nor per-item labels are committed. The 78 no-flag rows were screened, not independently human-adjudicated.

## E1B.3: codebook v0.4 draft

`docs/StudentBench_E1B_codebook_v0.4_DRAFT.md` defines all six behaviors, `UNCLEAR` and `OUT_OF_SCOPE`, primary/secondary precedence, admissible prior context, copied questions, bare answers, mathematical steps, tutor/interface trouble, and development-only examples paraphrased without student text. It follows the stricter threshold proposed in the 21-case audit: a bare choice or result alone does not establish `REASONING_PRESENTATION`. This **differs from** the earlier boundary proposal in `docs/StudentBench_E1B_codebook_revision_proposal_2026-12-04_NOT_FROZEN.md`, which expanded that label to include bare attempts. The disagreement is now explicit and can be resolved by researcher review; the older proposal was not overwritten.

The v0.4 codebook is **draft, not approved or frozen**. The screening is complete across 179/179 consensus records, but a full researcher adjudication of flagged and no-flag edge cases remains open. The assessment-reference issue in original prompts also remains. No revised judge run, new κ, human-gold accuracy, or holdout result is claimed.

## Reproduction and next gate

Run from the repository root, with the private pilot directory supplied explicitly:

```powershell
python experiments/behavioral_context/e1b_consensus_audit.py --pilot <private-annotation_work/e1b> --out <private-annotation_work/e1b/development-consensus-review-v0.4.csv>
python -m unittest experiments.behavioral_context.tests.test_e1b_consensus_audit experiments.behavioral_context.tests.test_e1b_local -v
```

The script refuses to overwrite an existing review and requires its output under ignored `annotation_work/`. Before any holdout access: finish and document case-level review, privately remove assessment references, obtain protocol approval, freeze and hash rubric/prompt/inputs/model settings, rerun both judges independently on all 200 development utterances, and report the new metrics separately from the pilot baseline.
