# Changelog (`APMCM-2026-Problem-D-V2`)

## [v2.2.0] - 2026-11-29 (`main` — Sole Formal Final Release)

> **Release Policy**: Promotes V2.2 Final Integration to `main` (`v2.2.0`) as the **sole formal competition delivery** with `handoff/final/` as the single official entrypoint (`47` SHA-256 verified deliverables). Preserves all `v2.0.0` (`6e05421`), `v2.1.0` (`355735e` / `4ca52a8`), and `V1.2` commits, tags, model weights, and historical archives cleanly for provenance and ablation comparison (no longer co-equal official releases). V1 repository remains strictly read-only.

### Added & Remediated (`v2_2/` & `handoff/final/`)
- **Formula & Unit Reconciliation**: Corrected `MATHEMATICAL_FORMULAS.md` to exact `H(d) = [max(0, d) / 0.5]^2 = 4 * [max(0, d)]^2` and `ZERO_GAP_PENALTY = 7.84`, with threshold endpoint, multi-property, and four-property `exact_violation` / `assemble_violation` unit-test parity.
- **Single-Point Top-1 Reliability (`run_nested_top1_and_conformal.py`)**: Added head-level failure/calibration diagnostics (`02 seed=42`: `AP=0.8024, AUC=0.9591, Brier=0.0152, ECE=0.0125`; 16 severe FPs breakdown `8` metal-clf / `5` vbm-cbm / `3` wide-narrow gap) and strict 15-outer-fold nested `(A,B)`-grouped CV proving `Shortlist_nested_selected` cuts mean Top-1 regret by **`-23.4%`** (`0.9896 -> 0.7584`) with zero Top-50 overlap loss (`0.744 == 0.744`), while demoting `1449 BaAlO2F` (`V_true=46.24`) on retrospective `03` and preserving `13153 LaTiO2N` #1 across all 5 unlabeled pools.
- **Epistemic & Truth Boundaries**: Disclosed exact `02+03` overlaps (`07: 2,175/2,704`, `08: 6,525/8,112`, `04/11/12: 0`, `13153 LaTiO2N` unlabeled) in `pool_truth_boundary.csv`; separated `02` OOF empirical risk diagnostics (`89.99%` marginal / `81.23%` `V_true<5`) from disjoint `fit -> cal -> eval` Split Conformal (`independent_conformal_audit.json`: `02` 3-seed mean `90.13%` / `V_true<5=85.66%`; `02+03` holdout `89.75%` / `V_true<5=80.70%` + 7-anion coverages).
- **Pre-Locked Q3 Rank Fidelity, Independent Blind `12` & SPQC Ledger**:
  - Added complete 4-task `spqc_hardware_ledger.csv` (with `NULL_UNEXPOSED_BY_SDK_1_4_3` and `apmcm_q3_gap16_b6` shared-batch disclosure) and `timing_and_cost_breakdown.csv`.
  - Built strictly dev-locked (`02+03`) multi-level benchmark (`run_q3_prelocked_and_blind12.py`) and matched fixed-budget Kaiwu SA runner (`kaiwu_q3_fair_benchmark.py`): `prelocked_L3_phys` lifts `top25_overlap` to **`0.84`** & `spearman_top100` to **`+0.9308`** with **`698/3,814` (`18.30%`)** SA legality & `1` hit (`regret=0.0531 eV`); `blind12_independent_gap8` strictly excludes all `6,525` out-of-pool cells and achieves **`1,070/3,840` (`27.86%`)** SA legality & `2` hits (`13153 LaTiO2N`); `direct_int8_linear` with matched temperature scale (`1.5747`) remains `0/3,840` legal. No paid SPQC jobs were submitted (`spqc_submission_executed = false`).
- **Self-Contained Provenance & Portability**: Closed element provenance inside `handoff/final/provenance/`, removed directory-name & sibling `../independent_audit/` coupling, verified standalone random-directory isolated execution (`v2_2.final_acceptance` + `tests` + `v2_2.test_final_integration`).

---

## [v2.1.0] - 2026-11-28 (`feat/v2.1-targeted-optimization` — Historical Archive)

> **Release Policy**: Preserves `main` (`v2.0.0`, commit `6e0542127e198cab216499f30b8cbe41103e22d3`) as the frozen formal competition delivery (`PlanC_C5__bag5`, `handoff/v2/`, and executed Q2/Q3 SPQC tasks), while publishing all V2.1 targeted optimization research, factorial feature/ensemble audit, conformal uncertainty calibration, Q3 multi-level/oracle-free SA benchmarks, and SPQC preflight package on the dedicated branch `feat/v2.1-targeted-optimization`.

### Added
- **`v2_1/` package**:
  - `track2_redundancy.py`: Spearman collinearity audit over 71 continuous features (identifying 34 pairs `|r| >= 0.90` and anion expansion redundancy).
  - `track1_track2_cache.py`: 16-worker `02` 3-split OOF cache & `2×2×2` controlled factorial ablation (`A1 58d` vs `C5 74d` × `single/bag3/bag5/bag7` × `max_features ∈ {0.85, 1.0}`, plus `D4_valence` ablation & paired `(A,B)`-cluster bootstrap).
  - `track1_reliability_analysis.py` & `track1_model_variants.py` & `track1_posthoc_03.py`: wide-gap band shrinkage diagnosis, risk signals (`v_std`, `abs_C5_minus_A1`), 5-fold normalized split conformal calibration, `ExtraTrees`/`deep_leaf3`/`tailw2` ablations, and `02`-locked historical `03` + unlabeled `04/07/08` stability checks.
  - `track3_quantum_audit.py`, `track3_advanced_opt.py`, `track3_kaiwu_sa_eval.py`, `track3_scale_and_license.py`, `track3_sa_occupancy_diag.py`, `track3_spqc_preflight.py`: deep audit of V2 `gap=4` vs `gap=16`, full `gap >= 16` search (`118` configs), algebraic proof of `int8` sparse Top-50 level limit (`L_max = 4`), strictly oracle-free fixed-threshold encodings (`v_cap <= 0.25`), 12,800-sample multi-batch Kaiwu SA benchmarks, and `08/12` SPQC preflight package (no paid SPQC jobs submitted).
  - `test_v2_1.py` & `verify_v2_1_protection.py`: isolated verification tests (incl. pre-cast `int8` overflow guard & V1/V2 SHA-256 read-only audit).
- **`experiments/v2_1/` & Release Documentation**:
  - `V2_1_RESEARCH_SUMMARY.md`, `TOP1_RELIABILITY_REPORT.md`, `FEATURE_MARGINAL_CONTRIBUTION.md`, `QUANTUM_STABILITY_REPORT.md`, `V2_VS_V2_1_COMPARISON.csv`, `FAILED_EXPERIMENTS.md`, `V2_1_REPRODUCIBILITY.md`, `VERSION_ISOLATION_VERIFICATION.md`, `PAPER_SUPPLEMENT_FOR_WRITERS.md`, and `V2_1_PAPER_HANDOFF.md`.

### Security & Size Hygiene
- Verified zero leaked API keys, GitHub PATs, Kaiwu `sdk_code`, SPQC credentials, or OSS signed URLs across tracked/untracked files and Git commit history.
- Excluded regenerable `77.43 MB` intermediate array cache `experiments/v2_1/01_top1_reliability/oof_member_cache_02.npz` via `.gitignore` (preserving `oof_member_cache_meta.json`, all evaluated CSV/JSON evidence, `track1_extra_model_oof_02.npz`, and all 15 verified Q3 `.csv` matrices).

---

## [v2.0.0] - 2026-11-28 (`main` @ `6e0542127e198cab216499f30b8cbe41103e22d3`)
- Formal V2 unified delivery (`PlanC_C5__bag5` Q1 + `q23_v2_planc_c5_bag5` Q2/Q3 + locked 56-element property table + SPQC real-hardware Q2 `07/11` & Q3 `08/12` `apmcm_q3_gap16_b6` verified hits on ID `13153 LaTiO2N`).
