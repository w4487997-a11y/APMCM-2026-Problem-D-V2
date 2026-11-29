# V2.2 Final Concentrated Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Correct the audited summary/code defects and scientific-claim boundaries without changing the frozen models, predictions, formal matrices, raw samples, or solver experiments.

**Architecture:** Apply one minimal code fix, then three documentation/compliance packages, followed by one consolidated limitations/provenance package. Regenerate only directly dependent summaries and hashes; raw evidence remains immutable.

**Tech Stack:** Python, JSON, CSV, Markdown, existing repository audit scripts.

**Spec:** `audit/reviews/V2_FINAL_INDEPENDENT_AUDIT_20261129.md`

## Global Constraints

- Do not retrain Q1/Q23 or change any `.joblib` artifact.
- Do not change QUBO/Ising matrices, raw SPQC samples, frozen prediction CSVs, or experiment summaries except the demonstrably wrong generated Q3 energy field and dependent handoff outputs.
- Do not rerun SA or submit SPQC tasks.
- Prefer withdrawal of invalid auxiliary evidence over a new evaluation run.
- Preserve all historical issue IDs and raw audit evidence.
- Do not commit or push until the user separately authorizes integration.

## Review Focus

- The corrected baseline energy must be `-14310`, not the maximum legal Ising energy or the invalid sample `-14306`.
- Removing nested Top-1 claims must cover generators and all generated handoff copies, not only one Markdown file.
- Q3 supplement wording must distinguish post-hoc threshold, in-sample dev quantiles, Pool-12 oracle-informed encoding, local SA, and true SPQC.
- Generalization language must distinguish exact overlap, reverse-orientation relatedness, unlabeled truth, V=0, and strict physical feasibility.
- Any portal-specific 04 export must preserve all 3,703 rows and source order and must never replace the canonical frozen 10-column file.

---

### Task T-A01: Correct Q3 baseline summary generation

**Class / priority / issues:** A / P1 / Q3-E001

**Files:**
- Modify: `v2_2/run_quantum_and_p0_audit.py:245`
- Regenerate: `handoff/final/quantum/q3_primary_spqc_summary.json`
- Regenerate only if their hashes/content depend on the JSON: `handoff/final/FINAL_MANIFEST.json`, `handoff/final/OUTPUT_HASHES.json`
- Verify: `audit/reviews/scripts/verify_q3_energy_consistency.py`

**Interfaces:**
- Consumes the stored baseline matrix and legal Pool-08 spins.
- Produces `v2_baseline_spqc.opt_ising_energy=-14310`; all other raw/sample values remain unchanged.

- [ ] Replace `int(-energy(b_mat, spins08).min())` with the minimum of the signed Ising-energy vector, `int((-energy(b_mat, spins08)).min())`.
- [ ] Run the existing Q3 energy verifier and require: matrix SHA `3cfd...bed8e`, legal minimum `-14310`, minimum raw hardware sample `-14306` illegal.
- [ ] Regenerate only the directly dependent Q3 summary and hash manifests; confirm no matrix, spin, prediction, model, SA or SPQC file changes.
- [ ] Parse the regenerated JSON and assert `opt_ising_energy == -14310` and `min_sample_energy == -14306`.
- [ ] Search formal handoff files for `-14302`; any remaining occurrence must be explicitly labeled historical incorrect evidence, never a formal optimum.

**Paper synchronization:** Replace every formal baseline optimum `-14302` with `-14310`; keep `-14306` as an illegal returned sample.

---

### Task T-B01: Withdraw invalid strict-nested Top-1 evidence

**Class / priority / issues:** B / P1 / Q1-E001

**Files:**
- Modify generator: `v2_2/build_final_handoff.py:107-110,224`
- Modify formal handoff: `handoff/final/FINAL_MANIFEST.json`, `FINAL_MODEL_SPECIFICATION.md`, `FINAL_ACCEPTANCE.md`, `README.md`
- Modify paper handoff: `handoff/final/paper/FINAL_PAPER_HANDOFF.md`, `FINAL_RESULTS_TABLE.csv`, `PAPER_EVIDENCE_INDEX.md`, `SCIENTIFIC_CLAIMS_REGISTER.md`
- Modify comparison copies: `handoff/final/evaluation/v1_v2_v21_final_comparison.csv`, root `README.md`
- Preserve but relabel raw evidence: `handoff/final/evaluation/nested_02_top1_cv_summary.csv`, `nested_top1_and_head_diagnostics.json`

**Interfaces:**
- Consumes the Round-2 root-cause finding.
- Produces a handoff in which no formal claim treats `0.9896→0.7584 (-23.4%)` as strict nested evidence.

- [ ] Remove the invalid `-23.4%` result from formal/canonical decision fields in the generator.
- [ ] Mark the archived nested CSV/JSON as `INVALID_FOR_STRICT_NESTED_CLAIMS` in surrounding manifests/indexes; do not edit their raw numeric content.
- [ ] Retain only independently supported statements: official `V_hat` is primary; 03 risk reranking is a non-independent historical illustration; BaAlFO2 remains a disclosed false-positive case.
- [ ] Run a repository-scoped search across `README.md`, `v2_2/build_final_handoff.py`, and `handoff/final/`; require no unqualified `-23.4%` or strict-nested improvement claim.
- [ ] Confirm model hashes and every official prediction hash are unchanged.

**Low-cost decision:** Withdraw the claim. Do not rerun nested evaluation. A future strict recomputation is optional research, not a delivery dependency.

---

### Task T-B02: Correct Q3 supplement experiment taxonomy

**Class / priority / issues:** B / P1 / Q3-E002, Q3-E003, Q3-R002; depends on Q3-R001

**Files:**
- Modify labels/metadata source: `v2_2/run_q3_prelocked_and_blind12.py:139-168,239-293`
- Modify handoff generator: `v2_2/build_final_handoff.py:136-137,230`
- Modify formal handoff and paper files containing `prelocked_L3_phys`, `prelocked_L3_devq`, `blind12_independent_gap8`, “预锁定”, or “独立盲池”
- Preserve numeric matrices and benchmark CSV values.

**Interfaces:**
- Produces three explicit labels:
  - `prelocked_L3_phys`: post-hoc fixed-threshold Pool-08 sensitivity/encoding experiment.
  - `prelocked_L3_devq`: 02+03 in-sample training-distribution quantile rule, not OOF calibration.
  - `blind12_independent_gap8`: Pool-12 mask-isolated, oracle-informed binary objective, local-SA-only.

- [ ] Change comments and metadata so execution order is not presented as proof of historical pre-registration.
- [ ] State that `blind12...` uses `pool12.scaled` to identify its zero-cost optimum; retain “independent” only for separate matrix/mask isolation.
- [ ] State that all V2.2 supplement metrics are local Kaiwu SA/8-bit precheck and that `spqc_submission_executed=false`.
- [ ] Update final model specification, acceptance, results table, paper handoff, claims register, limitations and README copies consistently.
- [ ] Verify all benchmark numbers remain byte-for-byte or numerically unchanged: 698/3814, 1070/3840, Top-25 0.84, Top-100 rho 0.93082.
- [ ] Verify gap16 primary matrix SHA and energy remain `5835...3099` and `-17796`.

**Paper synchronization:** Restrict these experiments to encoding/ranking sensitivity and local solver feasibility; prohibit independent discovery, quantum advantage or new hardware evidence language.

---

### Task T-C01: Consolidate generalization, physical and provenance limitations

**Class / priority / issues:** C / P1-P2 / Q1-R001..R004, Q1-M001, Q2-R001, Q3-R001, HW-M001, DATA-E001, DATA-R001, DATA-R002

**Files:**
- Modify: `handoff/final/paper/LIMITATIONS.md`, `SCIENTIFIC_CLAIMS_REGISTER.md`, `MATHEMATICAL_FORMULAS.md`, `FINAL_PAPER_HANDOFF.md`
- Modify: `handoff/final/evaluation/pool_truth_boundary.csv`
- Modify provenance metadata/docs: `handoff/final/provenance/element_provenance.json`, `V2_ELEMENT_SOURCE_AND_CONVENTION.md`, `V2_P08_ATOMIC_RADIUS_VERIFICATION.md`
- Regenerate dependent manifest/hash files if applicable.

**Interfaces:**
- Produces one authoritative limitations section rather than duplicated issue-specific prose.

- [ ] Add the exact overlap facts: 07=2175/2704, 08=6525/8112, 04/11/12 exact overlap=0; add 04 reverse orientation=2989/3703 and explain why it is correlation, not exact leakage.
- [ ] Distinguish official `V=0` (19) from strict inequalities (15) and from predicted near-zero `V_hat`; describe LaTiO2N only as surrogate-optimal pending hidden truth/DFT/experiment.
- [ ] Report overall and low-tail metrics side-by-side, including BaAlFO2 and Conformal conditional undercoverage.
- [ ] Disclose Q2/Q3 oracle-informed coarse integer objectives, limited ten-sample hardware evidence, shared gap16 sample batch, and unverified unit debit.
- [ ] Replace external `C:\Users\...` and `file:///c:/...` provenance references with repository-relative paths where the local artifact exists.
- [ ] Replace “P07/P09待最终锁定” with the exact locked columns from `element_provenance.json`; retain P05/P07 paywall limitations and `LOW_RISK_PENDING_OFFICIAL_CONFIRMATION` where scientifically appropriate.
- [ ] Run `verify_final_data_compliance.py` and require the previously audited counts/hashes to remain unchanged.

**Paper synchronization:** This task supplies the final limitation wording and citations; it does not alter models or numerical outputs.

---

### Task T-B03: Verify the authenticated 04 submission schema

**Class / priority / issues:** B / P1 / DATA-M001

**Files:**
- Update after manual check: `audit/submission_format_check.md`
- Preserve canonical source: `handoff/final/predictions/q1_holdout_predictions.csv`
- Create only if required by portal: `handoff/final/predictions/q1_holdout_submission.csv`
- Update manifest/hash files if a new submission view is created.

**Interfaces:**
- Consumes the portal's authenticated filename/header/column requirements.
- Produces a portal-ready view and a recorded submission receipt without exposing credentials.

- [ ] Team leader records required filename, header presence, column order, allowed extra columns and accepted encoding from the authenticated portal.
- [ ] If the existing 10-column CSV is accepted, record that decision and do not create another file.
- [ ] If a minimal view is required, export only specified columns from the canonical file while preserving all 3,703 rows and exact ID order.
- [ ] Verify unique IDs=3,703, all predictions finite/nonnegative, and the first six identity fields match official04.
- [ ] Record the submitted file SHA-256 and platform receipt/status; do not store tokens, cookies or passwords.

**Blocker:** This is the only task requiring external human/platform evidence. It does not authorize any remote Git operation.

---

### Task T-D01: Close no-action and optional items

**Class / priority / issues:** D / P2 / Q1-R003, Q1-N001..N003 and all proposed retraining/re-experiment options

**Files:**
- Update status only in the final issue register after Tasks T-A01..T-C01 are accepted.

- [ ] Record that 69 distinct value columns among 74 nominal features is a disclosed redundancy, not a reason to retrain.
- [ ] Keep Q1/Q23 model split, seeds, weights, predictions and matrices frozen.
- [ ] Do not rerun SA/SPQC, search new penalties, install new dependencies or obtain new external datasets.
- [ ] Mark optional strict-nested recomputation and OOF threshold studies as future work, not release blockers.

---

## Final targeted acceptance gate

- [ ] Run the four independent audit scripts for Q1, Q2, Q3 energy and final data compliance; all must exit 0.
- [ ] Parse `V2_FINAL_ISSUE_REGISTER_20261129.csv`; require 20 unique issue IDs and no malformed rows.
- [ ] Confirm official model, prediction, matrix and raw-spin hashes are unchanged.
- [ ] Confirm formal Q3 baseline=-14310, raw illegal sample=-14306, gap16=-17796.
- [ ] Confirm banned claims are absent or explicitly marked invalid/historical: `-14302` as optimum, strict nested `-23.4%`, independent prelocked discovery, independent Pool-12 discovery, two independent gap16 hardware hits, verified single-task debit, physical global optimum.
- [ ] Confirm Git changes are limited to intended source generator lines, regenerated summaries/manifests, handoff documentation and audit files; do not commit or push without separate authorization.

