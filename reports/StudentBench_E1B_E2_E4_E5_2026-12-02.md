# StudentBench E1B–E2–E4–E5 checkpoint — 2026-12-02

**Scope:** GRE Quant StudentBench development sessions. **Evidence status:** E4/E5 were run on real data with **UNVALIDATED transparent keyword proxies**; E1B human reliability and E2 human-reference Macro-F1 remain **BLOCKED** (not silently fabricated). The original [KLTN.pdf] thesis objective concerns observable student behaviors and order-vs-bag analysis; posttest prediction is an optional external validation, not an intervention or causal study.

## Data and reproducibility

- Full source E0: 2,139/2,139 AI-tutoring sessions passed score, count and source-event-order QA ([run](https://github.com/kieuquy283/ProcessCognitive/actions/runs/45780218406)).
- Revised E1 input: 2,136 eligible sessions; 52,601 student turns; 182 posttest-suffix sessions safely retained, 3 ambiguous sessions excluded.
- Frozen sampling manifest for 280 **unlabeled** real turns: 200 development / 80 locked holdout, source sample SHA256 \`0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af\`. The source text A/B annotation sheets are private and **not** stored in this public repo.
- Run \`46902398555\`: 806 GRE Quant sessions loaded; 172 holdout sessions not evaluated; 634 original development sessions, of which **633** passed the revised causal filter (563 without crossing, 70 safely censored, one quarantined).
- HF requested revision \`304c8d63c726e72b60510bba3a44454fc0726721\`; full 35,498-file checksum **NOT VERIFIED**.

## E1B — interim coverage of weak proxies; human ontology reliability blocked

A transparent lexical-rule probe labeled **18,365 development student turns**:

| Rule-derived class (NOT human labels) | Count |
|---|---:|
| UNCLEAR | 12,967 |
| EXPLANATION_REQUEST | 2,467 |
| INTERACTION_MANAGEMENT | 1,722 |
| REASONING_PRESENTATION | 909 |
| ANSWER_REQUEST | 115 |
| VERIFICATION | 101 |
| REVISION | 84 |

**70.61%** of utterances are uncovered by *these particular keyword rules*. This does not mean those utterances truly lack behavior or that the six-class ontology is invalid. It means lexical rules cannot stand in for validated annotation. Candidate codebook remains **NOT APPROVED**; no two human annotators, Cohen κ, Krippendorff α, or expert adjudication results exist.

## E2 — pre-registered context ablation tooling only

Implemented \`experiments/behavioral_context/e2_human_gold_ablation.py\` with compulsory sample checksum, approved+frozen codebook, independently human-adjudicated reference, session-disjoint 200/80 partition, and 4 conditions: C0 current text; C1 + last AI reply; C2 + dialogue history; C3 + previously displayed GRE question. Uses TF-IDF/logistic regression baseline, dev GroupKFold hyperparameter selection, session-cluster bootstrap on held-out Macro-F1. **E2 empirical human-gold classification cannot be reported without actual gold annotations.** Local software tests 9/9 passed on synthetic fixtures, not empirical F1.

## E4 — exploratory within-session weak-proxy permutation

633 complete source student-message sequences (17,732 adjacent transitions) were compared to **100 within-session count-preserving permutations**. Forty-nine directed pair tests received BH FDR correction. Among reported leading pairs, minimal q-BH was **0.097**, so **none reached q<0.05** in this limited-permutation experiment. For example, \`REASONING_PRESENTATION -> REASONING_PRESENTATION\`: 160 observed, null mean 104.72, enrichment 1.528, raw p=0.00990 but q=0.097. This is **not** evidence for genuine cognitive state transitions. More permutations and gold labels are required.

## E5 — real-data developmental ML, weak proxies only

Matched 4-fold heldout-within-development OOF Ridge models with inner CV, pretest and event-frequency baseline, no posttest-timed event suffix, original 172-session holdout **not used**.

| Model | MAE ↓ | RMSE ↓ | R² ↑ |
|---|---:|---:|---:|
| M0 baseline + source event bag | 3.1180 | 3.9994 | 0.5591 |
| M1 M0 + weak proxy label proportions | **3.1161** | 4.0050 | 0.5578 |
| M2 M1 + weak proxy ordered transitions | 3.2013 | 4.0907 | 0.5387 |
| M2-null M1 + shuffled proxy transitions | 3.2089 | 4.0733 | 0.5426 |

Paired OOF bootstrap MAE reduction (positive = improvement):
- M0 -> M1: **+0.00196**, CI95 **[-0.04128, +0.04055]**.
- M1 -> M2: **-0.08528**, CI95 **[-0.15191, -0.02184]**.
- M2-null -> M2: **+0.00755**, CI95 **[-0.06121, +0.08261]**.

No reliable improvement from these weak-proxy frequencies; adding weak-proxy transitions worsens development MAE in this tested configuration; ordered transitions do not reliably outperform shuffled. The null result does **NOT** falsify student behavioral modeling using human-validated semantic labels.

**Source of truth:** [successful workflow #46902398555](https://github.com/kieuquy283/ProcessCognitive/actions/runs/46902398555) and [aggregate artifact](https://github.com/kieuquy283/ProcessCognitive/actions/runs/46902398555/artifacts/15617790567). Source code: \`experiments/behavioral_context/weak_behavior_outcomes.py\`.

## Scientific decision / uncompleted gates

1. **E1B:** obtain two independent human labels on the fixed 200 development units, resolve overlapping definitions and approve the codebook before opening the 80-unit holdout. A high weak-rule abstention rate supports prioritizing context, not changing the ontology without human evidence.
2. **E2:** run C0–C3 only with human adjudicated reference. Do not compare against self-generated labels to claim F1.
3. **E4:** label **complete contiguous sessions** with a model independently validated against human labels; rerun permutation null with enough draws, report BH correction and baseline against platform event order.
4. **E5:** repeat M0→M1→M2 with validated behavior labels on development, then once on pre-registered holdout; report separate Quant/Verbal results where feasible.
5. Keep academic thesis RQ3 focused on information gained from order vs bag; learning posttest associations are an extension, never causal evidence.

## Related published methods
- [StudyChat (LAK 2026)](https://doi.org/10.1145/3785022.3785029) — contextual dialogue acts and human–LLM reliability.
- [Schorr et al., human–LLM disagreements (EMNLP 2026)](https://aclanthology.org/2026.emnlp-main.499/) — similar LLM–LLM κ does not imply agreement with humans.
- [TurnStyle (CHI 2026)](https://doi.org/10.1145/3772318.3790459) — ordered behavioral transitions vs outcome controls.
