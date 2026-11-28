# Changelog (`APMCM-2026-Problem-D-V2`)

## [v2.1.0] - 2026-11-28 (`feat/v2.1-targeted-optimization`)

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
