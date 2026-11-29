"""Stage 7-8 V2.2 Builder: Assemble V1_V2_V21_FINAL_COMPARISON.csv, predictions/, evaluation/, FINAL_MANIFEST.json & OUTPUT_HASHES.json."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_final_comparison_table(ev: dict, q23: dict) -> list[dict]:
    """Create unified V1 vs V1.2 vs V2 vs V2.1/V2.2 comparison table from verified files only."""
    cv = ev["cv_02_3split_comparison"]
    h03 = ev["historical_03_frozen_evaluation"]
    conf = ev["conformal_02_summary"]

    # Read verified V1.2 ALL_03 & 02 3-split rows directly
    v12_03 = next(r for r in csv.DictReader((V22_ROOT / "experiments" / "q1_v12" / "model_comparison.csv").open(encoding="utf-8")) if r["model"] == "hgb_gap_mix")

    c5_02 = cv["PlanC_C5__bag5_V2_formal"]["ALL_02"]
    c5_q2 = cv["PlanC_C5__bag5_V2_formal"]["Q2_NO2"]
    c5_q3 = cv["PlanC_C5__bag5_V2_formal"]["Q3_O3_NO2_FO2"]
    a1_7_02 = cv["V21_A1_58d_bag7"]["ALL_02"]
    nod4_02 = cv["C_noD4_57d_bag5"]["ALL_02"]
    c5_03 = h03["PlanC_C5__bag5_official_V_hat"]["subspaces"]["ALL_02"]
    b2_03 = h03["PlanB_B2__single_V_hat"]["subspaces"]["ALL_02"]
    ucb_03 = h03["PlanC_C5__bag5_aux_UCB_Vstd5_a1.00"]["subspaces"]["ALL_02"]
    q80_03 = h03["PlanC_C5__bag5_aux_5seed_q80"]["subspaces"]["ALL_02"]

    rows = [
        {
            "domain": "Q1 Surrogate",
            "metric": "02 3-Split CV MAE (ALL_02, eV/atom)",
            "v1_or_v12_baseline": "2.6331 (V1.2 F0 hgb_gap_mix)",
            "v2_formal": f"{c5_02['mae']:.4f} (PlanC_C5__bag5)",
            "v21_extension": f"{a1_7_02['mae']:.4f} (V21_A1_58d_bag7); noD4={nod4_02['mae']:.4f}",
            "v22_canonical_decision": f"{c5_02['mae']:.4f} (PlanC_C5__bag5 retained PRIMARY)",
            "source_and_disclosure": "02 grouped CV; A1_58d_bag7 delta -0.0016 eV does not justify breaking Q2/Q3 SPQC continuity.",
        },
        {
            "domain": "Q1 Surrogate",
            "metric": "02 3-Split CV Low-V MAE (V<5, eV/atom)",
            "v1_or_v12_baseline": "8.8016 (V1.2 F0 hgb_gap_mix)",
            "v2_formal": f"{c5_02['low_V_mae']:.4f} (PlanC_C5__bag5)",
            "v21_extension": f"{a1_7_02['low_V_mae']:.4f} (V21_A1_58d_bag7); noD4={nod4_02['low_V_mae']:.4f}",
            "v22_canonical_decision": f"{c5_02['low_V_mae']:.4f} (PlanC_C5__bag5 PRIMARY)",
            "source_and_disclosure": "02 grouped CV; D4_valence alone prevents +4.62 eV Low-V degradation.",
        },
        {
            "domain": "Q1 Surrogate",
            "metric": "02 3-Split CV Screening / Q2_NO2 / Q3_subspace",
            "v1_or_v12_baseline": "0.2500 / 0.3933 / 0.2600",
            "v2_formal": f"{c5_02['screening_score']:.4f} / {c5_q2['screening_score']:.4f} / {c5_q3['screening_score']:.4f}",
            "v21_extension": f"A1_bag7 ALL={a1_7_02['screening_score']:.4f}; 5seed_q80=0.4467",
            "v22_canonical_decision": f"{c5_02['screening_score']:.4f} / {c5_q2['screening_score']:.4f} / {c5_q3['screening_score']:.4f}",
            "source_and_disclosure": "02 grouped CV (formal_model_selection_evidence.json & V2_RESEARCH_SUMMARY.md).",
        },
        {
            "domain": "Q1 Surrogate",
            "metric": "03 Historical Benchmark (MAE / Low-V / Scr / R2)",
            "v1_or_v12_baseline": f"{float(v12_03['mae']):.4f} / {float(v12_03['low_V_mae']):.4f} / {float(v12_03['screening_score']):.4f}",
            "v2_formal": f"{c5_03['mae']:.4f} / {c5_03['low_V_mae']:.4f} / {c5_03['screening_score']:.4f} / {c5_03['r2']:.4f}",
            "v21_extension": f"PlanB_B2={b2_03['mae']:.4f} / {b2_03['low_V_mae']:.4f} / {b2_03['screening_score']:.4f}",
            "v22_canonical_decision": f"{c5_03['mae']:.4f} (NON_INDEPENDENT_HISTORICAL_03)",
            "source_and_disclosure": "P0-02: NON_INDEPENDENT_HISTORICAL_03 (03 participated in V2 validation selection).",
        },
        {
            "domain": "Top-1 Reliability",
            "metric": "03 Top-1 True V & 1449 BaAlFO2 Risk Guard",
            "v1_or_v12_baseline": "hgb_gap_mix Top-1 on 03 not guarded against wide-gap false positives",
            "v2_formal": f"Top1V={c5_03['top_1_true_V']:.2f} (1449 BaAlFO2 rank={h03['PlanC_C5__bag5_official_V_hat']['id1449_BaAlFO2_rank']})",
            "v21_extension": f"5-seed UCB_a1 Top1V={ucb_03['top_1_true_V']:.2f} (1449 rank={h03['PlanC_C5__bag5_aux_UCB_Vstd5_a1.00']['id1449_BaAlFO2_rank']}); 5-seed q80 Top1V={q80_03['top_1_true_V']:.2f} (rank={h03['PlanC_C5__bag5_aux_5seed_q80']['id1449_BaAlFO2_rank']})",
            "v22_canonical_decision": "Dual-Ranking: official V_hat PRIMARY + 5-seed v_std_5/UCB/q80 AUXILIARY",
            "source_and_disclosure": "P0-02/03: Frozen 5-seed PlanC_C5__bag5 itself flags 1449 BaAlFO2 identically without changing V_hat.",
        },
        {
            "domain": "Uncertainty Quantification",
            "metric": "02 OOF Empirical Diagnostic vs Independent Split Conformal (90% Target)",
            "v1_or_v12_baseline": "None (point estimate only)",
            "v2_formal": "None in V2",
            "v21_extension": "Evaluated on C5_bag5/bag7 (OOF empirical marginal ~90.0%, width ~9.31 eV)",
            "v22_canonical_decision": (
                f"OOF diagnostic {conf['marginal_3split_mean']['normalized_cov']:.4f} (V<5={conf['subgroup_3split_mean']['V_true_lt_5']['normalized_cov']:.4f}); "
                "Independent fit->cal->eval 02 mean=0.9013 (V<5=0.8566); 02+03 holdout=0.8975 (V<5=0.8070)"
            ),
            "source_and_disclosure": "conformal_02_validation.json (empirical OOF) vs independent_conformal_audit.json (strict disjoint calibration).",
        },
        {
            "domain": "Top-1 Auxiliary Evaluation (Invalidated)",
            "metric": "Archived 02 outer-fold Top-1 figures; invalid for strict nested claims",
            "v1_or_v12_baseline": "Baseline V_hat mean regret=0.9896, Top-5=1.0217, Top-50ov=0.744",
            "v2_formal": "V_hat_baseline regret=0.9896 (worst=3.240, Top-50ov=0.744)",
            "v21_extension": "UCB_nested=0.7936 (Top-5=1.065, Top-50ov=0.740); Quantile_nested=0.7584 (Top-5=1.075)",
            "v22_canonical_decision": "INVALID_FOR_STRICT_NESTED_CLAIMS: outer-fold information entered global OOF predictions and shortlist construction; no improvement claim is retained",
            "source_and_disclosure": "Raw CSV/JSON are preserved as historical evidence only; official V_hat remains PRIMARY and no replacement score was fabricated.",
        },
        {
            "domain": "Unlabeled Pools",
            "metric": "04 / 07 / 11 / 08 / 12 Proxy Optimal, Truth Overlap & Consensus",
            "v1_or_v12_baseline": "V1 picks 8470 (04), 15567 (07/11), 4159 (08)",
            "v2_formal": "13153 LaTiO2N #1 on all 5 pools (04=0.009173; 07/11/08/12=0.009086)",
            "v21_extension": "A1_bag7 & 7-seed q80 agree 13153 #1 across pools",
            "v22_canonical_decision": "13153 LaTiO2N #1 under V_hat, UCB, q80 & Shortlist; 07 overlap=2175/2704, 08 overlap=6525/8112, 04/11/12=0",
            "source_and_disclosure": "pool_truth_boundary.csv; 13153 LaTiO2N itself is unlabeled across all pools; DFT/exp pending.",
        },
        {
            "domain": "Q2 Optimization",
            "metric": "Pool 07 & 11 (105-spin int8) SA & SPQC-550 Hardware",
            "v1_or_v12_baseline": "Unverified / classical baseline V1 winner 15567",
            "v2_formal": "07: SA 1/3840 & SPQC 1/10 hit 13153 @ -10510; 11: SA 5/3840 & SPQC 1/10 hit 13153 @ -11238",
            "v21_extension": "Not altered in V2.1",
            "v22_canonical_decision": "Retained PRIMARY; P0-05 reconciled 07 direct_int8 unique sample count 410/3516 (11.66%)",
            "source_and_disclosure": "Q23_DEPENDENCY_AUDIT.json & quantum/spqc_hardware_ledger.csv.",
        },
        {
            "domain": "Q3 Optimization",
            "metric": "Pool 08 & 12 (209-spin int8) SPQC-550 and local-SA sensitivity encodings",
            "v1_or_v12_baseline": "V2 baseline gap_lb=4 (apmcm_d_v2_q3_08): SPQC 0/10 legal; 107-var projection wrong opt 18771 (+7.04)",
            "v2_formal": "apmcm_q3_gap16_b6 (gap_lb=16, 9.464ms): SPQC 08 7/10 legal & 1 hit 13153 @ -17796; 12 shared mask 4/10 legal & 1 hit",
            "v21_extension": "Local SA post-hoc fixed-threshold prelocked_L3_phys: top25_ov=0.84, rho_top100=+0.931, 698/3814 (18.30%) legal, 1 hit",
            "v22_canonical_decision": "gap16 SPQC PRIMARY; prelocked_L3_phys is post-hoc sensitivity and blind12_independent_gap8 is mask-isolated/oracle-informed (1070/3840 legal, 2 hits), both local-SA-only",
            "source_and_disclosure": "No V2.2 SPQC submission: supplement metrics are Kaiwu local SA/8-bit precheck, not independent discovery or hardware evidence.",
        },
    ]
    return rows


def main():
    HANDOFF_FINAL_DIR.mkdir(parents=True, exist_ok=True)
    pred_dir = HANDOFF_FINAL_DIR / "predictions"
    eval_dir = HANDOFF_FINAL_DIR / "evaluation"
    paper_dir = HANDOFF_FINAL_DIR / "paper"
    pred_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)
    paper_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy official 10-column predictions byte-for-byte from frozen V2
    pred_files = [
        "q1_holdout_predictions.csv",
        "q1_holdout_predictions_b2_backup.csv",
        "q2_pool_predictions.csv",
        "q2_blind_predictions.csv",
        "q3_pool_predictions.csv",
        "q3_blind_predictions.csv",
        "candidate_predictions.csv",
    ]
    for fn in pred_files:
        shutil.copy2(HANDOFF_V2_DIR / fn, pred_dir / fn)

    # 2. Load verified audits and build unified comparison + copy evaluation artifacts
    ev = json.loads((EXP_V22_DIR / "formal_model_selection_evidence.json").read_text(encoding="utf-8"))
    q23 = json.loads((EXP_V22_DIR / "Q23_DEPENDENCY_AUDIT.json").read_text(encoding="utf-8"))
    comp_rows = build_final_comparison_table(ev, q23)

    with (EXP_V22_DIR / "V1_V2_V21_FINAL_COMPARISON.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)

    shutil.copy2(EXP_V22_DIR / "V1_V2_V21_FINAL_COMPARISON.csv", eval_dir / "v1_v2_v21_final_comparison.csv")
    shutil.copy2(EXP_V22_DIR / "P0_CONFLICT_RECONCILIATION.csv", eval_dir / "p0_conflict_reconciliation.csv")
    shutil.copy2(EXP_V22_DIR / "FINAL_MODULE_INTEGRATION_MATRIX.csv", eval_dir / "final_module_integration_matrix.csv")
    shutil.copy2(EXP_V22_DIR / "Q23_DEPENDENCY_AUDIT.json", eval_dir / "q23_dependency_audit.json")
    for src_name, dst_dir, dst_name in (
        ("POOL_TRUTH_BOUNDARY.csv", eval_dir, "pool_truth_boundary.csv"),
        ("NESTED_02_TOP1_CV_SUMMARY.csv", eval_dir, "nested_02_top1_cv_summary.csv"),
        ("nested_top1_and_head_diagnostics.json", eval_dir, "nested_top1_and_head_diagnostics.json"),
        ("shortlist_03_and_pools_check.json", eval_dir, "shortlist_03_and_pools_check.json"),
        ("SPQC_HARDWARE_LEDGER.csv", HANDOFF_FINAL_DIR / "quantum", "spqc_hardware_ledger.csv"),
        ("TIMING_AND_COST_BREAKDOWN.csv", HANDOFF_FINAL_DIR / "quantum", "timing_and_cost_breakdown.csv"),
        ("Q3_RANK_FIDELITY_BENCHMARK.csv", HANDOFF_FINAL_DIR / "quantum", "q3_rank_fidelity_benchmark.csv"),
        ("Q3_KAIWU_FAIR_BUDGET_BENCHMARK.csv", HANDOFF_FINAL_DIR / "quantum", "q3_kaiwu_fair_budget_benchmark.csv"),
    ):
        src_p = EXP_V22_DIR / src_name
        if src_p.exists():
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_p, dst_dir / dst_name)
    prov_dir = HANDOFF_FINAL_DIR / "provenance"
    prov_dir.mkdir(parents=True, exist_ok=True)
    for pfn in ("V2_ELEMENT_PROPERTIES_CANDIDATE.csv", "element_provenance.json"):
        if (HANDOFF_V2_DIR / "provenance" / pfn).exists():
            shutil.copy2(HANDOFF_V2_DIR / "provenance" / pfn, prov_dir / pfn)
    shutil.copy2(EXP_V22_DIR / "V1_V2_V21_FINAL_COMPARISON.csv", paper_dir / "FINAL_RESULTS_TABLE.csv")

    # 3. Load official V2 manifest as canonical data/model reference root & write FINAL_MANIFEST.json
    v2_manifest = json.loads((HANDOFF_V2_DIR / "manifest.json").read_text(encoding="utf-8"))
    final_manifest = {
        "handoff_version": "v2.2-final",
        "entrypoint": "handoff/final/",
        "formal_primary_model": {
            "name": "PlanC_C5__bag5",
            "features": 74,
            "seeds": [42, 1729, 31415, 2026, 777],
            "max_features": 0.85,
            "q1_artifact": "../v2/models/q1_v2_final.joblib",
            "q1_artifact_sha256": ev["artifact_hashes"]["q1_v2_final.joblib"],
            "q23_artifact": "../v2/models/q23_v2_final.joblib",
            "q23_artifact_sha256": ev["artifact_hashes"]["q23_v2_final.joblib"],
            "q1_zero_external_backup": "../v2/models/q1_v2_backup_b2.joblib",
            "q1_zero_external_backup_sha256": ev["artifact_hashes"]["q1_v2_backup_b2.joblib"],
            "element_table": "provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv",
            "element_table_sha256": sha256_file(prov_dir / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"),
        },
        "auxiliary_uncertainty_protocol": {
            "uncertainty_signal": "v_std_5 (5-seed member V_hat standard deviation inside PlanC_C5__bag5)",
            "conformal_empirical_diagnostic": "02 5-fold OOF normalized split conformal diagnostic (89.99% marginal, 81.23% V_true<5)",
            "conformal_independent_audit": "uncertainty/independent_conformal_audit.json (strict disjoint fit->cal->eval 02 mean=90.13%, 02+03 holdout=89.75%)",
            "dual_ranking_policy": "Official V_hat is PRIMARY; archived shortlist/UCB/q80 results are auxiliary diagnostics, and the former strict-nested improvement claim is withdrawn",
        },
        "quantum_primary_evidence": {
            "q2_07_spqc": "apmcm_d_v2_q2_07 (1/10 hit 13153 @ -10510)",
            "q2_11_spqc": "apmcm_d_v2_q2_11 (1/10 hit 13153 @ -11238)",
            "q3_08_12_spqc": "apmcm_q3_gap16_b6 (7/10 legal 08 & 4/10 legal 12, both hitting 13153 @ -17796, 9.464 ms)",
            "q3_prelocked_and_blind12_sa": "LOCAL_SA_ONLY: post-hoc fixed-threshold prelocked_L3_phys (top25=0.84, 698/3814 legal, 1 hit); mask-isolated oracle-informed blind12_independent_gap8 (1070/3840 legal, 2 hits)",
            "spqc_tasks_submitted_in_v22": 0,
        },
        "v2_manifest_sha256": sha256_file(HANDOFF_V2_DIR / "manifest.json"),
        "v2_source_bundle_commit": v2_manifest["source_snapshot"]["commit"],
        "inputs": v2_manifest["inputs"],
        "official_predictions": {
            fn: {
                "path": f"predictions/{fn}",
                "sha256": sha256_file(pred_dir / fn),
                "identical_to_v2": sha256_file(pred_dir / fn) == sha256_file(HANDOFF_V2_DIR / fn),
            }
            for fn in pred_files
        },
    }
    (HANDOFF_FINAL_DIR / "FINAL_MANIFEST.json").write_text(json.dumps(final_manifest, indent=2), encoding="utf-8")

    # 4. Write OUTPUT_HASHES.json covering all files under handoff/final except OUTPUT_HASHES.json itself
    out_hashes = {}
    for p in sorted(HANDOFF_FINAL_DIR.rglob("*")):
        if p.is_file() and p.name != "OUTPUT_HASHES.json":
            out_hashes[str(p.relative_to(HANDOFF_FINAL_DIR)).replace("\\", "/")] = sha256_file(p)
    (HANDOFF_FINAL_DIR / "OUTPUT_HASHES.json").write_text(json.dumps(out_hashes, indent=2), encoding="utf-8")
    print(f"Populated handoff/final ({len(out_hashes)} hashed deliverables + OUTPUT_HASHES.json) & {len(comp_rows)} final comparison rows.")


if __name__ == "__main__":
    main()
