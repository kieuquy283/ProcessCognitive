# StudentBench E1B development pilot update — 04/12/2026

## Evidence and scope

The four private files `A-development.json`, `B-development.json`, `development-audit.json`, and `development-comparison.csv` were found in the local E1B research workspace and read directly. The source-key checksum is `0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af`. Both runs identify phase `development`, 200 labels, the same batch-manifest hash, rubric hash, and prompt hash; the 40 prompt-file hashes and the 200 ordered IDs check out. Recalculation from the two JSON files matches the audit and comparison CSV. Judge A records `gpt-6-astra`; Judge B records `gemini-4-hydrogen`. This verifies local run provenance, not independent provider attestation. The 80-item holdout was not opened.

| Measure | Directly recalculated from private A/B files |
|---|---:|
| Matching primary labels | 179/200 (89.5%) |
| Disagreements | 21/200 (10.5%) |
| Cohen's κ, including UNCLEAR/OUT_OF_SCOPE | 0.8584285569825059 |
| Same behavioral label from both judges | 167/200 (83.5%) |
| Judge A dispositions | 16/200 (8.0%) |
| Judge B dispositions | 19/200 (9.5%) |
| REASONING_PRESENTATION ↔ VERIFICATION disagreements | 4 |

The user previously supplied these same headline numbers; this report additionally confirms them by direct file checks. Agreement is between two LLMs on silver labels. It is not accuracy against human labels, human gold, a holdout result, or evidence that the behavioral construct is valid.

## Development disagreement review

All 21 differing rows were checked against each judge's label and evidence and the permitted current utterance; prior tutor context was consulted where relevant. The private `development-disagreement-review.csv` has one row per case, issue type, proposed boundary, and a provisional primary decision; final adjudication fields remain blank. It includes no student text. The most recurrent behavioral boundary is REASONING_PRESENTATION ↔ VERIFICATION (4 cases: three with A presenting/B checking, one in the reverse direction). The four cases include a tentative answer posed as a question, a bare answer choice, an explanation followed by an explicit check, and a declarative answer summary. They support an explicit-check rule and an explicit answer-attempt rule; they do not by themselves establish a gold label.

Other disagreements concern revision plus confirmation (1), requests for analysis versus a final answer (1), interface/navigation versus explanation or uncertainty, copied task text, generic help, affect-only text, off-task demands, and answer attempts without reasoning. Proposed boundaries are in `docs/StudentBench_E1B_codebook_revision_proposal_2026-12-04_NOT_FROZEN.md`. No original label was silently changed; no revised agreement number is claimed.

## Blinding audit and decision

The prompt batch contains no explicit post-test mention in the 200 development records scanned. It does contain literal pre-test references in prior dialogue for 34/200 records, including 10/200 in the last AI response. At least some refer to past missed items or an earlier answer, so the original claim of fully hiding pre-test performance from both judges is too strong, despite the absence of score columns. Five of the 21 disputed records are among those 34. These counts detect literal `pretest`/`pre-test` mentions; they are not a complete semantic privacy audit.

The existing batch preparation now stops on explicit pre/post-test references in selected prompt content. The original 89.5% and κ remain reproducible **for the original prompt set**. The protocol is **not frozen**: privately clean assessment references, document the 21 decisions, rerun both judges independently on the same 200 development items under a versioned rubric/prompt, recompute reliability, and freeze hashes/configuration before exporting the 80-item holdout. A new prompt hash means the original and revised agreement estimates should be shown as separate runs.

## Slide-ready copy

**Slide title:** E1B pilot: strong inter-LLM agreement on development, protocol revision pending

**Main line:** “Hai LLM gán nhãn độc lập trùng nhãn chính ở 179/200 phát ngôn development (89,5%; Cohen κ = 0,858, gồm UNCLEAR/OUT_OF_SCOPE).”

**Supporting lines:** “167/200 mẫu có cùng một nhãn hành vi (silver consensus). Có 21 bất đồng, gồm 4 ở ranh giới trình bày lập luận ↔ yêu cầu kiểm tra. Rà soát prompt phát hiện tham chiếu pre-test trong ngữ cảnh của 34/200 mẫu; cần làm sạch và chạy lại development trước khi khóa protocol.”

**Footer:** “Nguồn: đối chiếu trực tiếp bốn tệp E1B development riêng tư, 04/12/2026. Đồng thuận giữa model ≠ độ chính xác với nhãn người; chưa đánh giá holdout.”
