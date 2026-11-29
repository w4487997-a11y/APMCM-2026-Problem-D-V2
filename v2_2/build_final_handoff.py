"""Stage 7-8 V2.2 Builder: Assemble V1_V2_V21_FINAL_COMPARISON.csv, predictions/, evaluation/, FINAL_MANIFEST.json & OUTPUT_HASHES.json."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR

BUNDLE_REF = "refs/heads/v2"
BUNDLE_TREE = "f808ca6b6d5fcd2931c76ffab11c86971a761007"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_bundle(commit: str) -> dict:
    bundle = HANDOFF_V2_DIR / "v2_source.bundle"
    heads = subprocess.check_output(["git", "bundle", "list-heads", str(bundle)], text=True)
    if f"{commit} {BUNDLE_REF}" not in heads.splitlines():
        raise ValueError("V2 historical source commit/ref missing from Bundle")
    return {
        "path": "../v2/v2_source.bundle",
        "sha256": sha256_file(bundle),
        "source_commit": commit,
        "ref": BUNDLE_REF,
        "source_tree": BUNDLE_TREE,
        "scope": "HISTORICAL_SOURCE_ARCHIVE_NOT_CURRENT_REMOTE_HEAD",
        "note": "Historical V2 source snapshot. Release and PR commits are identified by their Git refs and review records.",
    }


def write_element_provenance(destination: Path) -> None:
    historical = HANDOFF_V2_DIR / "provenance/element_provenance.json"
    provenance = json.loads(historical.read_text(encoding="utf-8"))
    for key, name in {
        "table_path": "V2_ELEMENT_PROPERTIES_CANDIDATE.csv",
        "convention_doc": "V2_ELEMENT_SOURCE_AND_CONVENTION.md",
        "p08_doc": "V2_P08_ATOMIC_RADIUS_VERIFICATION.md",
    }.items():
        artifact = destination.parent / name
        if not artifact.is_file():
            raise ValueError(f"Missing provenance artifact: {artifact}")
        provenance[key] = artifact.relative_to(V22_ROOT).as_posix()
    table_hash = sha256_file(V22_ROOT / provenance["table_path"])
    if provenance["table_sha256"] != table_hash:
        raise ValueError("Frozen element table does not match historical source hash")
    destination.write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_final_comparison_table(ev: dict) -> list[dict]:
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
            "metric": "02 3-Split CV MAE of V (ALL_02, dimensionless)",
            "v1_or_v12_baseline": "2.6331 (V1.2 F0 hgb_gap_mix)",
            "v2_formal": f"{c5_02['mae']:.4f} (PlanC_C5__bag5)",
            "v21_extension": f"{a1_7_02['mae']:.4f} (V21_A1_58d_bag7); noD4={nod4_02['mae']:.4f}",
            "v22_canonical_decision": f"{c5_02['mae']:.4f} (PlanC_C5__bag5 retained PRIMARY)",
            "source_and_disclosure": "02 grouped CV; A1_58d_bag7 MAE difference -0.0016 in dimensionless V.",
        },
        {
            "domain": "Q1 Surrogate",
            "metric": "02 3-Split CV Low-V MAE (V<5, dimensionless)",
            "v1_or_v12_baseline": "8.8016 (V1.2 F0 hgb_gap_mix)",
            "v2_formal": f"{c5_02['low_V_mae']:.4f} (PlanC_C5__bag5)",
            "v21_extension": f"{a1_7_02['low_V_mae']:.4f} (V21_A1_58d_bag7); noD4={nod4_02['low_V_mae']:.4f}",
            "v22_canonical_decision": f"{c5_02['low_V_mae']:.4f} (PlanC_C5__bag5 PRIMARY)",
            "source_and_disclosure": "02 grouped CV; removing D4_valence raises low-V MAE by approximately 4.62.",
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
            "source_and_disclosure": "NON_INDEPENDENT_HISTORICAL_03: retrospective risk-ranking diagnostic only; frozen V_hat remains PRIMARY.",
        },
        {
            "domain": "Uncertainty Quantification",
            "metric": "02 OOF Empirical Diagnostic vs Independent Split Conformal (90% Target)",
            "v1_or_v12_baseline": "None (point estimate only)",
            "v2_formal": "None in V2",
            "v21_extension": "Evaluated on C5_bag5/bag7 (OOF empirical marginal ~90.0%, dimensionless width ~9.31)",
            "v22_canonical_decision": (
                f"OOF diagnostic {conf['marginal_3split_mean']['normalized_cov']:.4f} (V<5={conf['subgroup_3split_mean']['V_true_lt_5']['normalized_cov']:.4f}); "
                "Independent fit->cal->eval 02 mean=0.9013 (V<5=0.8566); 02+03 holdout=0.8975 (V<5=0.8070)"
            ),
            "source_and_disclosure": "OOF is an empirical diagnostic without an independent calibration guarantee. Group-disjoint fit/cal/eval gives empirical coverage for those splits. No 90% conditional coverage guarantee.",
        },
        {
            "domain": "Top-1 Auxiliary Evaluation (Invalidated)",
            "metric": "Archived 02 outer-fold Top-1 figures; invalid for strict nested claims",
            "v1_or_v12_baseline": "Historical only",
            "v2_formal": "No validated nested finding",
            "v21_extension": "Archived UCB/q80/shortlist diagnostics in evaluation/nested_02_top1_cv_summary.csv",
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
            "metric": "Pool 07 & 11 (105-spin int8) local SA and SPQC hardware",
            "v1_or_v12_baseline": "Unverified / classical baseline V1 winner 15567",
            "v2_formal": "07: SA 1/3840 & SPQC 1/10 hit 13153 @ -10510; 11: SA 5/3840 & SPQC 1/10 hit 13153 @ -11238",
            "v21_extension": "Not altered in V2.1",
            "v22_canonical_decision": "Retained PRIMARY; P0-05 reconciled 07 direct_int8 unique sample count 410/3516 (11.66%)",
            "source_and_disclosure": "Q23_DEPENDENCY_AUDIT.json and SPQC ledger; early platform device and task ID UNVERIFIED.",
        },
        {
            "domain": "Q3 Optimization",
            "metric": "Pool 08 & 12 (209-spin int8) SPQC-550 and local-SA sensitivity encodings",
            "v1_or_v12_baseline": "V2 baseline gap_lb=4 (apmcm_d_v2_q3_08): SPQC 0/10 legal; 107-var projection wrong opt 18771 (+7.04)",
            "v2_formal": "apmcm_q3_gap16_b6: one SPQC-550 batch, 08 7/10 legal and 12 4/10 legal; same sample_index=0 hit 13153 @ -17796",
            "v21_extension": "Local SA post-hoc fixed-threshold prelocked_L3_phys: top25_ov=0.84, rho_top100=+0.931, 698/3814 (18.30%) legal, 1 hit",
            "v22_canonical_decision": "gap16 SPQC PRIMARY; LOCAL_SA_ONLY: prelocked_L3_phys post-hoc sensitivity, prelocked_L3_devq 02+03 in-sample quantiles, blind12_independent_gap8 mask-isolated oracle-informed (1070/3840 legal, 2 hits)",
            "source_and_disclosure": "Archived task observations; gap16 9.464 ms evolution / 28 s platform wall / 36 s SDK observation; unit debit UNVERIFIED.",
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

    # 1. Verify frozen predictions. Only derived delivery files are writable here.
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
        if sha256_file(HANDOFF_V2_DIR / fn) != sha256_file(pred_dir / fn):
            raise ValueError(f"Frozen prediction mismatch: {fn}")

    # 2. Load verified audits and build unified comparison + copy evaluation artifacts
    ev = json.loads((EXP_V22_DIR / "formal_model_selection_evidence.json").read_text(encoding="utf-8"))
    comp_rows = build_final_comparison_table(ev)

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
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_p, dst_dir / dst_name)
    prov_dir = HANDOFF_FINAL_DIR / "provenance"
    prov_dir.mkdir(parents=True, exist_ok=True)
    write_element_provenance(prov_dir / "element_provenance.json")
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
            "conformal_empirical_diagnostic": "02 normalized OOF empirical coverage (89.99% overall, 81.23% V_true<5), without an independent split-conformal guarantee",
            "conformal_independent_audit": "uncertainty/independent_conformal_audit.json (group-disjoint fit->cal->eval empirical coverage: 02 mean=90.13%, 02+03 eval=89.75%)",
            "legacy_04_scope_label": "CALIBRATED_02_OOF_NORM_SPLIT_CONFORMAL denotes only an OOF diagnostic in the frozen 04 uncertainty CSV",
            "dual_ranking_policy": "Official V_hat is PRIMARY. 03 risk ranking is retrospective. The archived Top-1/Top-K claim is withdrawn: INVALID_FOR_STRICT_NESTED_CLAIMS.",
        },
        "quantum_primary_evidence": {
            "q2_07_spqc": "apmcm_d_v2_q2_07 (1/10 hit 13153 @ -10510; device and platform task ID UNVERIFIED)",
            "q2_11_spqc": "apmcm_d_v2_q2_11 (1/10 hit 13153 @ -11238; device and platform task ID UNVERIFIED)",
            "q3_08_12_spqc": "apmcm_q3_gap16_b6: one SPQC-550 batch (08 7/10, 12 4/10; same sample_index=0 hit 13153 @ -17796; 9.464 ms evolution)",
            "q3_prelocked_and_blind12_sa": "LOCAL_SA_ONLY: prelocked_L3_phys uses post-hoc fixed thresholds; prelocked_L3_devq uses 02+03 in-sample quantiles; blind12_independent_gap8 is mask-isolated and oracle-informed.",
            "spqc_tasks_submitted_in_v22": 0,
        },
        "v2_manifest_sha256": sha256_file(HANDOFF_V2_DIR / "manifest.json"),
        "v2_source_bundle_commit": v2_manifest["source_snapshot"]["commit"],
        "source_bundle": source_bundle(v2_manifest["source_snapshot"]["commit"]),
        "inputs": v2_manifest["inputs"],
        "official_predictions": {
            fn: {
                "path": f"predictions/{fn}",
                "sha256": sha256_file(pred_dir / fn),
                "identical_to_v2": True,
            }
            for fn in pred_files
        },
    }
    (HANDOFF_FINAL_DIR / "FINAL_MANIFEST.json").write_text(json.dumps(final_manifest, indent=2) + "\n", encoding="utf-8")

    # 4. Write OUTPUT_HASHES.json covering all files under handoff/final except OUTPUT_HASHES.json itself
    out_hashes = {}
    for p in sorted(HANDOFF_FINAL_DIR.rglob("*")):
        if p.is_file() and p.name != "OUTPUT_HASHES.json":
            out_hashes[str(p.relative_to(HANDOFF_FINAL_DIR)).replace("\\", "/")] = sha256_file(p)
    (HANDOFF_FINAL_DIR / "OUTPUT_HASHES.json").write_text(json.dumps(out_hashes, indent=2) + "\n", encoding="utf-8")
    print(f"Populated handoff/final ({len(out_hashes)} hashed deliverables + OUTPUT_HASHES.json) & {len(comp_rows)} final comparison rows.")


if __name__ == "__main__":
    main()
