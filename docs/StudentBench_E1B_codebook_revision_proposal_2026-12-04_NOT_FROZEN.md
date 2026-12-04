# E1B codebook boundary proposal — development only, NOT FROZEN

This proposal follows inspection of the 21 independent Judge A/B disagreements on the 200 development utterances. It is an operational silver-label rubric, not human-validated behavioral truth. No holdout item informed these rules. The original six labels and two dispositions remain unchanged pending a fresh, independent development run.

## Proposed decision rules

1. **VERIFICATION vs REASONING_PRESENTATION.** Use VERIFICATION when the student explicitly asks the tutor to evaluate a specific answer, inference, or method they just offered. A tentative answer phrased as a question can count if confirmation is clearly sought. Use REASONING_PRESENTATION for a stated answer, inference, calculation, or explanation without a request to check it. This expands the current label to include bare answer attempts; in reporting, describe it as an operational “student answer or reasoning presentation” category. Record the other function as secondary when both are explicit. Do not infer a checking request from conversational context alone.
2. **REVISION vs VERIFICATION.** An explicit correction of the student's earlier answer is REVISION primary, even when followed by a confirmation request; record VERIFICATION secondary. A first tentative answer is not a revision.
3. **EXPLANATION_REQUEST vs ANSWER_REQUEST.** Requests for method, analysis, meaning, or why/how are EXPLANATION_REQUEST. ANSWER_REQUEST requires an explicit request for the final answer or full solution. A copied problem statement alone does not establish either request.
4. **INTERACTION_MANAGEMENT.** Use for navigation, response format, answer controls, and actionable tutor/interface feedback. A question about why the interface permits a particular response is interaction management. An elliptical statement is codable only when its referent and requested action are clear from prior context.
5. **UNCLEAR vs OUT_OF_SCOPE.** UNCLEAR means an on-task utterance has no determinate primary function, including affect-only statements or generic “help” with no specified form. OUT_OF_SCOPE is reserved for content unrelated to the active learning interaction, such as an unrelated factual demand. A platform complaint related to the tutoring exchange is not automatically out of scope.
6. **Mixed answer plus confusion.** A bare “I don't understand” is not automatically an explanation request; use EXPLANATION_REQUEST only when the student asks for clarification or the permitted prior context makes that request unambiguous. Preserve a secondary candidate for mixed utterances.

These boundaries are motivated by observed disagreement types. They are **proposals**, not a retroactive relabeling of the 200 original judgments. The original 89.5% and κ = 0.8584 remain the agreement under the original rubric. New agreement requires both judges to label the same cleaned development prompts independently under a versioned revised rubric.

## Freeze gate before the 80-item holdout

- Inspect the private 21-row disagreement sheet and record a researcher decision and reason for every row. Review the four REASONING_PRESENTATION ↔ VERIFICATION cases first.
- Remove assessment-performance references from development prompt context in private storage; preserve current utterances and source keys. The original prompts contain literal pre-test references in 34/200 development records, including past missed items. Scan the revised prompts again before any model run.
- Version and hash the final rubric, prompt template, input sanitization, model IDs/configuration, source-key set, and split. Because prompt bytes change, rerun **both** judges independently on all 200 development items, then recompute raw agreement, κ including dispositions, abstention, silver consensus coverage, and the complete confusion table. Do not report adjudicated agreement as independent-judge agreement.
- Document unresolved cases and decide whether to abstain or obtain an independent third judge. Keep A/B original runs and revised runs separate.
- Freeze only after these steps and any required research-supervisor review. Do not create the holdout freeze manifest or export holdout prompts before then. Open the 80 holdout items once under the locked protocol.

No real StudentBench utterance, model evidence text, private pilot ID, or per-item label is included here.
