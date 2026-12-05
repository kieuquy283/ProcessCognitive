# E1B–E2–E4–E5: LLM-only silver reference protocol (v0.1)

**Evidence tier: LLM-only silver. NOT human gold; NOT proof of construct validity.**
**Effective: 2026-12-02.** This is a proposed, not yet applied-to-280-rows, method.
It supersedes the human-only *resource requirement* for this research branch,
but does NOT recast prior exploratory lexical rules as validated labels.

## Grounded sources
- StudentBench official dataset: https://huggingface.co/datasets/handshake-ai-research/studentbench
- StudyChat (LAK 2026): https://doi.org/10.1145/3785022.3785029
- When Humans and LLMs Disagree (EMNLP 2026): https://aclanthology.org/2026.emnlp-main.499/
- Reliable but Design-Sensitive (UncertaiNLP 2026): https://aclanthology.org/2026.uncertainlp-main.20/
- Rubric-conditioned large language model labeling (2026): https://www.sciencedirect.com/science/article/pii/S0747563226000853
These works motivate caution: inter-LLM agreement, repeated-run stability and prompt stability do not establish human construct validity.

## Inputs and frozen source
- Use the **revised** 280-turn E1 pilot: 200 development, 80 locked holdout, no shared source sessions.
- Expected source-key checksum (from existing experiment report): \`0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af\`.
- Source text / tutor history / GRE task only from causally PRIOR trajectory positions; never show pretest, posttest, correctness or outcome predictions to the judges.
- The raw A/B sheets were produced in ephemeral private CI storage and NOT published. To actually run annotation they must be regenerated from pinned source in private storage and checksum-verified. No claim of completed LLM labeling until raw A/B judged CSV exists and passes manifest verification.
- Model API credentials and source utterances must never enter public GitHub commits or artifacts. Sending text to third-party LLMs requires license/consent/data-governance review.

## Candidate ontology (researcher-locked, NOT human-validated)
ANSWER_REQUEST; EXPLANATION_REQUEST; REASONING_PRESENTATION; VERIFICATION; REVISION; INTERACTION_MANAGEMENT.
UNCLEAR and OUT_OF_SCOPE are dispositions; keep them separate in all metrics.
Researcher may freeze an *operational definition* for LLM-to-LLM comparisons,
without describing it as an externally validated coding scheme.

## E1B — independent judges
1. Freeze the exact rubric (codebook hash), prompt template (hash), example selection, model IDs, model versions, decoding parameters and source revision BEFORE running test slices.
2. Judge A: independent model family (e.g. GPT). Judge B: different family (e.g. Gemini). Both see the SAME permitted task/context and output a structured schema; A cannot see B.
3. On 200 development turns: one original run each. Random 50-turn stability rerun for each judge (same sampling), plus prompt-variant audit on 50 turns with balanced class examples. Use temperature 0 where supported; do not assume perfect determinism.
4. Report raw agreement, Cohen kappa and per-label confusion, abstain/UNCLEAR rate, within-judge repeated-run and prompt-perturbation stability; bootstrap by source session if estimating CIs.
5. For disagreement: request independent Judge C (different model family if available) or record \`DISAGREEMENT\` and abstain in the main silver reference. **Never** use outcome scores to break ties. Never present A/B/C consensus as human truth.
6. Study the disagreements, revise codebook ONLY on development turns, then freeze the final protocol. The 80 locked holdout should only be analyzed once.
7. Silver labels should retain: label_A, label_B, optional label_C, judge version/config hash, consensus/abstain decision, and disagreement indicator. Keep label provenance in private files.

## E2 — compare context with independent LLM silver reference
- Frozen independent Judge C (or A/B consensus decided *before* the experimental ablation) constructs a full-context **silver reference** from fixed examples/rubric. It must NOT see model-under-test predictions.
- Under test: same base model (ideally from a different family from C), same prompt rubric, four input contexts:
  C0 student utterance, C1 + last AI response, C2 + prior dialogue,
  C3 + GRE task already shown.
- For every condition, run on identical source turns. Report **agreement with silver reference**, per-class match, macro-F1 **vs silver**, and abstention. These are *proxy agreement metrics*, NOT human-label accuracy or proof context objectively helps.
- Compare with self-consistency across prompts and, if possible, a **public external human-annotated dataset** as a separate construct/transfer check. If taxonomy differs, do not pool unmatched labels or call external agreement a StudentBench gold score.
- Avoid circularity: C3 judge and C3 evaluation model must be independent; C3 matching C3 reference partly reflects shared information. Add C0-reference sensitivity and cross-judge swaps.

## E4 — behavioral-sequence analysis
- Label **all student turns of full sessions**, not the sparse 280-unit pilot, using the protocol frozen on E1B development.
- Keep chronological order by \`trajectory_position\`, never sort by reversible timestamps.
- Report label-frequency, transition/n-gram enrichments and 1,000+ within-session order permutations preserving each session's label counts; correct multiple comparisons via BH.
- Repeat analysis separately with A labels, B labels, high-agreement-only sessions and disagreement-as-state to expose sensitivity; state dependence of error may create spurious patterns.

## E5 — outcome prediction (associational)
- GRE Quant/Verbal independently if feasible; holdout sessions untouched until preregistered final evaluation.
- M0: pretest, tasks, tutor, practice and observed interaction volume, M1=M0 + silver label proportions, M2=M1 + silver ordered-transition features; M2-null shuffled order, all models same sessions and source cutoff.
- Tune everything using train-only/grouped nested folds; if labels are generated by model prompts that are selected, selection belongs entirely in development. Report MAE, RMSE, R² and paired uncertainty by session.
- E5 with silver labels tests **predictive utility of algorithmically defined interaction categories**, not validity of human cognition or causal effect.
- Repeat with A-only, B-only, agreement-only, and possible abstention-as-state. A positive result robust across judges is more defensible; a null result does not falsify the theoretical construct.

## Stop/go and claim language
- Failure to match two judged source datasets / frozen rubric: STOP.
- Large disagreement or prompt sensitivity: simplify ontology or use explicit abstention before scaling.
- An adequate methods/results phrase: "LLM-derived silver behavior labels showed X within-judge stability and Y inter-judge agreement; adding their session proportions/transitions changed out-of-fold MAE by Z."
- Never write: "human annotation accuracy", "ground truth", "validated educational cognition" or "student behavior causes higher scores" without independent evidence.

## Immediate operational blocker
Current connected workflow includes data extraction and unit tests but NO installed model API action or configured provider credentials is visible in this conversation. This repo addition **does not call any model or claim labels have been produced**. Actual labeling requires connecting model inference or running the private scripts in an authorized environment.
