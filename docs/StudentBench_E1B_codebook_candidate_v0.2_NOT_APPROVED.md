# E1B Codebook Candidate v0.2 — NOT APPROVED

**Scope:** one observable, student-authored utterance per \`trajectory_position\`; use current utterance, last AI reply, previous dialogue and actual GRE question shown strictly before the utterance. No access to pretest/posttest, outcome predictions or other labelers' decisions.

**Source E1 280-turn sample:** 200 development / 80 locked holdout; selected-key hash \`0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af\`. This candidate is separate from the approved codebook: \`approved=false\`.

| Proposed function label | Observable definition | Example (synthetic, not student text) |
|---|---|---|
| ANSWER_REQUEST | Explicit request for a complete final answer or solution | "Give me the final answer." |
| EXPLANATION_REQUEST | Requests why/how/clarification or intermediate steps | "Why is the inequality reversed?" |
| REASONING_PRESENTATION | Student explicitly presents their own calculation or explanation | "I think x=4 because..." |
| VERIFICATION | Explicitly asks AI to check the student's answer or reasoning | "Please check these steps." |
| REVISION | Explicitly changes a prior student answer or reasoning | "I was wrong; I change step two..." |
| INTERACTION_MANAGEMENT | Controls conversational/navigation/format action | "Next question, please." |

\`UNCLEAR\` and \`OUT_OF_SCOPE\` are annotation **dispositions**, not validated pedagogical behavior categories. Do not infer engagement, ability, AI dependence or improvement merely from a label.

When two functions overlap (e.g., student reasoning + request to check), each annotator records a *primary observable function*, a secondary candidate and the reason for uncertainty. Precedence may only be finalized after **development-only** disagreement review; examples above do not define mandatory precedence.

## Required independent pilot procedure

1. Two human annotators complete A/B development sheets independently, blinded to scores and each other's labels.
2. Verify row keys and sample hash, then report raw agreement, Cohen κ, Krippendorff α if applicable, disagreement matrix, uncertain proportion and illustrative anonymized disputed cases.
3. Refine ambiguous label boundaries only using 200 development units; document every adjudication and review the finalized ontology with the thesis supervisor.
4. Mark formal codebook \`approved=true\`, \`frozen=true\` with version and approval. Only then inspect the 80-turn locked holdout once.
5. Human-adjudicated gold is the reference for E2; LLM silver and rule-derived proxy labels are **not gold**.

The publicly committed GitHub source contains no real student transcript, participant-level assessment or annotator file. Reference: [StudyChat LAK 2026](https://doi.org/10.1145/3785022.3785029), [human–LLM disagreement EMNLP 2026](https://aclanthology.org/2026.emnlp-main.499/).
