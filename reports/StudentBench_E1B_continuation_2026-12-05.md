# StudentBench E1B continuation — 05/12/2026

## Evidence available in this workspace

Checked the requested `research/studentbench-behavioral-e0-e1-20261126` branch and its existing 04/12 reports. The branch was clean before this work. The private `annotation_work/e1b` directory, both original judge JSON files, the 40 development prompts, the consensus and disagreement review CSV files, and the source sheet are absent from this local checkout. A targeted search under the local Codex workspace also found no copies. Therefore the 04/12 audit values below are **previously reported evidence**, not newly recalculated here. No raw StudentBench item or holdout item was read in this continuation.

| Measure | 04/12 baseline, unchanged | Current rerun |
|---|---:|---:|
| Development primary agreement | 179/200 (89.5%) | Not run |
| Disagreement | 21/200 | Not run |
| Cohen's κ including dispositions | 0.8584285569825059 | Not run |
| Consensus behavioral labels | 167/200 | Not run |
| Consensus cases screened / flagged | 179/179 / 101 | No new case review |
| Flagged short REASONING_PRESENTATION cases | 19 | No raw adjudication |
| Prompts with literal assessment reference | 34/200 | No cleaned prompt set |

The 21-case synopsis in the referenced conversation is useful background but is not a substitute for the student utterances and causally prior context. No case-level `researcher_decision` has been asserted here. In particular, none of the 19 short reasoning cases has been converted into `UNCLEAR` merely from a heuristic flag.

## Changes made

- Clarified the v0.4 draft's bare-answer threshold, `REASONING_PRESENTATION`/`VERIFICATION` precedence, evidence required in the private reviewer table, and the order of protocol freeze versus rerun.
- Added `e1b_development_gate.py`. Given the **private** 40 development prompts, it verifies the existing manifest and 200 ordered IDs, inventories assessment references by input field, identifies duplicate record and utterance hashes, checks future trajectory positions when present, and creates a 200-row private reviewer table with blank decisions. It does not infer labels, remove text automatically, or inspect holdout.
- Strengthened `e1b_local.py prepare` to reject additional explicit references to earlier scores or performance, beyond literal pre/post-test terms.
- Added synthetic tests for contamination, duplicates, future context, private table placement, and the stronger preparation gate.

Run the inventory only after restoring the private E1B directory:

```powershell
python experiments/behavioral_context/e1b_development_gate.py --pilot annotation_work/e1b --out annotation_work/e1b/development-context-review-v0.4.csv
```

This review table is a starting inventory. A reviewer must read the raw current utterance, prior tutor reply, earlier dialogue, and task to decide the 101 flagged consensus cases and the 21 disagreements; the 78 unflagged consensus cases also need a documented reconciliation policy. The regex scan can miss semantic performance references, and old prompt records may lack trajectory metadata, so source-sheet checks and a human semantic pass remain required. Any revised prompt set needs new hashes and a full 200-record validation; the old baseline cannot be represented as agreement on changed prompts.

## Freeze and rerun gate

**Not met.** The raw evidence and private source sheet are unavailable here, no sanitized 200-prompt set exists, reviewer decisions remain open, and no fixed v0.4 judge prompt/model configuration was approved. `codex` is installed locally, but `gemini`/`antigravity` CLI is not detected. No model was invoked. Do not call the v0.4 draft frozen or report a new κ, UNCLEAR/OUT_OF_SCOPE rate, model run, or human-gold accuracy. Keep the 80 holdout unopened until the complete development protocol is frozen. All item-level tables, prompts, labels, and model evidence must remain in ignored `annotation_work/`.
