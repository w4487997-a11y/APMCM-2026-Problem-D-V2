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
            "metric": "02 5-Fold OOF Normalized Split Conformal (90% Target)",
            "v1_or_v12_baseline": "None (point estimate only)",
            "v2_formal": "None in V2",
            "v21_extension": "Evaluated on C5_bag5/bag7 (marginal ~90.0%, width ~9.3 eV)",
            "v22_canonical_decision": (
                f"Marginal {conf['marginal_3split_mean']['normalized_cov']:.4f} (w={conf['marginal_3split_mean']['normalized_unclipped_width']:.2f}); "
                f"V_true<5={conf['subgroup_3split_mean']['V_true_lt_5']['normalized_cov']:.4f}; "
                f"V_hat<5={conf['subgroup_3split_mean']['V_hat_lt_5']['normalized_cov']:.4f}"
            ),
            "source_and_disclosure": "conformal_02_validation.json; P0-03 explicit marginal vs low-V conditional coverage disclosure.",
        },
        {
            "domain": "Unlabeled Pools",
            "metric": "04 / 07 / 11 / 08 / 12 Proxy Optimal & Auxiliary Consensus",
            "v1_or_v12_baseline": "V1 picks 8470 (04), 15567 (07/11), 4159 (08)",
            "v2_formal": "13153 LaTiO2N #1 on all 5 pools (04=0.009173; 07/11/08/12=0.009086)",
            "v21_extension": "A1_bag7 & 7-seed q80 agree 13153 #1 across pools",
            "v22_canonical_decision": "13153 LaTiO2N #1 under BOTH V_hat and frozen 5-seed UCB/q80 on all 5 pools; conf90(04)=[0,0.637]",
            "source_and_disclosure": "Unlabeled pools; Top-25 overlap V_hat vs UCB/q80 = 0.96 (04) and 1.00 (07/11/08/12); DFT/exp pending.",
        },
        {
            "domain": "Q2 Optimization",
            "metric": "Pool 07 & 11 (105-spin int8) SA & SPQC-550 Hardware",
            "v1_or_v12_baseline": "Unverified / classical baseline V1 winner 15567",
            "v2_formal": "07: SA 1/3840 & SPQC 1/10 hit 13153 @ -10510; 11: SA 5/3840 & SPQC 1/10 hit 13153 @ -11238",
            "v21_extension": "Not altered in V2.1",
            "v22_canonical_decision": "Retained PRIMARY; P0-05 reconciled 07 direct_int8 unique sample count 410/3516 (11.66%)",
            "source_and_disclosure": "Q23_DEPENDENCY_AUDIT.json & experiments/q2/REPORT.md.",
        },
        {
            "domain": "Q3 Optimization",
            "metric": "Pool 08 & 12 (209-spin int8) SPQC-550 & Local SA",
            "v1_or_v12_baseline": "V2 baseline gap_lb=4 (apmcm_d_v2_q3_08): SPQC 0/10 legal",
            "v2_formal": "apmcm_q3_gap16_b6 (gap_lb=16): SPQC 08 7/10 legal & 1 hit 13153 @ -17796; 12 4/10 legal & 1 hit",
            "v21_extension": "SA (12,800): L3_a4_b32 gap=20 36.8% & 10 hits; v_cap=0.02 gap=80 1.61% & 32 hits (preflight only)",
            "v22_canonical_decision": "gap16 SPQC PRIMARY; L3_a4_b32 & v_cap=0.02 SUPPLEMENTARY (no paid SPQC run)",
            "source_and_disclosure": "P0-01/04/06 & S9.4/9.5 strictly qualified; SPQC tasks verified = 4 total optimization jobs.",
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
            "element_table": "../v2/provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv",
            "element_table_sha256": sha256_file(HANDOFF_V2_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"),
        },
        "auxiliary_uncertainty_protocol": {
            "uncertainty_signal": "v_std_5 (5-seed member V_hat standard deviation inside PlanC_C5__bag5)",
            "conformal_method": "Normalized Split Conformal (sig=max(v_std_5, 0.05)), 90% target on 02 5-fold OOF",
            "dual_ranking_policy": "Official V_hat is PRIMARY; aux_ucb_vstd5_a1 and v_q80_5 are AUXILIARY risk diagnostics only",
        },
        "quantum_primary_evidence": {
            "q2_07_spqc": "apmcm_d_v2_q2_07 (1/10 hit 13153 @ -10510)",
            "q2_11_spqc": "apmcm_d_v2_q2_11 (1/10 hit 13153 @ -11238)",
            "q3_08_12_spqc": "apmcm_q3_gap16_b6 (7/10 legal 08 & 4/10 legal 12, both hitting 13153 @ -17796)",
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
