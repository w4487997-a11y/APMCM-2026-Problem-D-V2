"""Deterministic generator for Pool Truth Boundaries, SPQC Hardware Ledger, Provenance Closure, and Timing Breakdown."""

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

from q1.experiments import official
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_pool_truth_boundary():
    l02, _ = official("02", labeled=True)
    l03, _ = official("03", labeled=True)
    ids02 = {int(r["id"]) for r in l02}
    ids03 = {int(r["id"]) for r in l03}
    rows = [
        {
            "pool_code": "02",
            "role": "Q1/Q23 Training Pool",
            "total_rows": len(l02),
            "in_02_train": len(l02),
            "in_03_val": 0,
            "overlap_with_02_or_03": len(l02),
            "unlabeled_unknown_rows": 0,
            "contains_13153_LaTiO2N": False,
            "used_for_q1_fit": True,
            "used_for_q23_fit": True,
            "scientific_claim_boundary": "Independent 5-fold (A,B)-grouped CV source for Q1 ablation, nested Top-1 CV, and calibration diagnostics.",
        },
        {
            "pool_code": "03",
            "role": "Historical Validation / Q23 Retrain Addition",
            "total_rows": len(l03),
            "in_02_train": 0,
            "in_03_val": len(l03),
            "overlap_with_02_or_03": len(l03),
            "unlabeled_unknown_rows": 0,
            "contains_13153_LaTiO2N": False,
            "used_for_q1_fit": False,
            "used_for_q23_fit": True,
            "scientific_claim_boundary": "NON_INDEPENDENT_HISTORICAL_03: participated in V2 model selection; retrospective check only.",
        },
    ]
    specs = [
        ("04", "Q1 Holdout Prediction Pool", True, False, False, "100% unseen without public labels; surrogate predictions + empirical risk diagnostics."),
        ("07", "Q2 Primary Pool (NO2)", False, True, True, "2,175/2,704 rows overlap public 02+03 training labels (1,608 in 02 + 567 in 03); remaining 529 unseen = Pool 11; 13153 LaTiO2N unlabeled surrogate optimum."),
        ("11", "Q2 Blind Subset (NO2 outside 02+03)", False, False, False, "0/529 overlap with 02+03; 13153 LaTiO2N is surrogate-optimal candidate pending DFT/experimental verification."),
        ("08", "Q3 Primary Pool (O3/NO2/FO2)", False, True, True, "6,525/8,112 rows overlap public 02+03 training labels (4,824 in 02 + 1,701 in 03); remaining 1,587 unseen = Pool 12; 13153 LaTiO2N unlabeled surrogate optimum."),
        ("12", "Q3 Blind Subset (O3/NO2/FO2 outside 02+03)", False, False, False, "0/1,587 overlap with 02+03; 13153 LaTiO2N is surrogate-optimal candidate pending DFT/experimental verification."),
    ]
    for pcode, role, _, _, partial_tr, note in specs:
        prows, _ = official(pcode, labeled=False)
        pids = {int(r["id"]) for r in prows}
        in02 = len(pids & ids02)
        in03 = len(pids & ids03)
        in_both = len(pids & (ids02 | ids03))
        rows.append({
            "pool_code": pcode,
            "role": role,
            "total_rows": len(prows),
            "in_02_train": in02,
            "in_03_val": in03,
            "overlap_with_02_or_03": in_both,
            "unlabeled_unknown_rows": len(prows) - in_both,
            "contains_13153_LaTiO2N": 13153 in pids,
            "used_for_q1_fit": False,
            "used_for_q23_fit": partial_tr,
            "scientific_claim_boundary": note,
        })
    return rows


def build_spqc_ledger() -> list[dict]:
    rows = []
    # 1-3: Original V2 Q2 07, Q2 11, Q3 baseline 08
    for label, sub_path, spins, hits_note in (
        ("Q2 Pool 07 (certified_int8)", V22_ROOT / "experiments" / "q2" / "pool_07" / "hardware_jobs.json", 105, "1/10 legal, sample_index=0 hit 13153 @ -10510"),
        ("Q2 Blind 11 (certified_int8)", V22_ROOT / "experiments" / "q2" / "pool_11" / "hardware_jobs.json", 105, "1/10 legal, sample_index=0 hit 13153 @ -11238"),
        ("Q3 Baseline 08 (gap_lb=4)", V22_ROOT / "experiments" / "q3" / "pool_08" / "hardware_jobs.json", 209, "0/10 legal (min energy -14306 trapped at (0,1)); shared task note=null"),
    ):
        d = json.loads(sub_path.read_text(encoding="utf-8"))
        res = d.get("official_result") or d.get("result")
        rows.append({
            "task_order": len(rows) + 1,
            "task_name": d["task_name"],
            "pool_evaluated": d["pool"],
            "role": label,
            "platform_task_id": d["task_id"] if d["task_id"] is not None else "NULL_UNEXPOSED_BY_SDK_1_4_3",
            "device": d["device"] if d["device"] is not None else "NULL_UNEXPOSED_BY_SDK_1_4_3",
            "spins": spins,
            "matrix_sha256": d["matrix_sha256"],
            "checkpoint_pkl": res["checkpoint_pkl"],
            "oss_result_base_url": res["oss_result_base_url"],
            "submitted_at": d["submitted_at"],
            "completed_at": d["completed_at"],
            "end_to_end_poll_seconds": d["end_to_end_poll_seconds"],
            "sdk_time_consume_raw": d["sdk_time_consume_raw"],
            "platform_single_evolution_ms": "NULL_UNVERIFIED",
            "raw_samples": res["raw_samples"],
            "legal_samples": res["legal_samples"],
            "oracle_hits": res["oracle_hits"],
            "shared_batch_disclosure": hits_note,
            "account_quota_note": "Submitted in V2 initial SPQC batch; unit debit not separately archived.",
        })

    # 4: apmcm_q3_gap16_b6 (single submission decoded on both 08 and 12)
    f_dir = V22_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6"
    ct = json.loads((f_dir / "cloud_task.json").read_text(encoding="utf-8"))
    f_ind = json.loads((V22_ROOT / "experiments" / "q3" / "hardware_followup" / "independent_verification.json").read_text(encoding="utf-8"))
    rows.append({
        "task_order": 4,
        "task_name": ct["task_name"],
        "pool_evaluated": "08 & 12 (shared 10-sample batch)",
        "role": "Q3 Primary Followup (gap_lb=16, a1_b6_g-3_u-1_b0_x2)",
        "platform_task_id": ct["task_id"],
        "device": ct["device"],
        "spins": 209,
        "matrix_sha256": f_ind["hardware"]["08"]["matrix_sha256"],
        "checkpoint_pkl": "apmcm_q3_gap16_b6_a27dc0e5e46eb780428b69103f14ba25_results.pkl",
        "oss_result_base_url": ct["task_url"],
        "submitted_at": ct["platform_created_at"],
        "completed_at": ct["platform_finished_at"],
        "end_to_end_poll_seconds": "28s platform (15:54:49->15:55:17); 36s SDK (15:55:25)",
        "sdk_time_consume_raw": "See platform single evolution",
        "platform_single_evolution_ms": ct["platform_single_evolution_ms"],
        "raw_samples": "10 (shared)",
        "legal_samples": "08: 7/10; 12: 4/10",
        "oracle_hits": "08: 1/10; 12: 1/10 (same sample_index=0)",
        "shared_batch_disclosure": "Single cloud task apmcm_q3_gap16_b6 produces identical 10 spin vectors; pool 08 mask yields 7/10 legal, pool 12 mask yields 4/10 legal, both hit 13153 via sample_index=0 @ -17796.",
        "account_quota_note": f"Observed console optimization balance {ct['observed_optimization_balance_before']} -> {ct['observed_optimization_balance_after']} (sampling after={ct['observed_sampling_balance_after']}); single_task_debit_verified=null.",
    })
    return rows


def build_timing_breakdown() -> list[dict]:
    rows = []
    # Archived resource_cost.csv for Q2 07, 11 and Q3 08, 12
    for label, pth in (
        ("Q2_07", V22_ROOT / "experiments" / "q2" / "pool_07" / "resource_cost.csv"),
        ("Q2_11", V22_ROOT / "experiments" / "q2" / "pool_11" / "resource_cost.csv"),
        ("Q3_08_gap4", V22_ROOT / "experiments" / "q3" / "pool_08" / "resource_cost.csv"),
        ("Q3_12_gap4", V22_ROOT / "experiments" / "q3" / "pool_12" / "resource_cost.csv"),
    ):
        with pth.open(encoding="utf-8", newline="") as f:
            rc_rows = list(csv.DictReader(f))
        for r in rc_rows:
            if r["configuration"] in ("float", "direct_int8", "certified_int8"):
                rows.append({
                    "stage_scope": label,
                    "configuration": r["configuration"],
                    "spins": r["ising_spins"],
                    "nonzero_couplings": r["nonzero_ising_couplings"],
                    "matrix_bytes": r.get("matrix_bytes") or r.get("matrix_storage_bytes_uncompressed", ""),
                    "candidate_load_s": r.get("candidate_load_seconds") or r.get("candidate_input_seconds", ""),
                    "enumerate_build_audit_s": r.get("enumerate_build_audit_seconds") or r.get("qubo_build_audit_export_seconds", ""),
                    "kaiwu_conversion_s": r.get("kaiwu_conversion_seconds") or r.get("sdk_conversion_audit_export_seconds", ""),
                    "precision_trials_s": r.get("all_precision_trials_seconds") or r.get("precision_scan_all_configs_seconds", ""),
                    "sa_solve_s": r.get("solver_seconds") or r.get("local_solve_seconds", ""),
                    "nominal_or_raw_samples": r.get("raw_samples", ""),
                    "verify_decode_s": r.get("verify_decode_seconds") or r.get("local_verification_decode_seconds", ""),
                    "spqc_wall_poll_s": "",
                    "spqc_single_evolution_ms": "",
                    "note": "From archived resource_cost.csv (note Q2 07 direct_int8 returned 3,516 deduplicated unique samples vs 3,840 nominal).",
                })
    # Add SPQC row summaries
    rows.append({
        "stage_scope": "Q3_08_12_SPQC_gap16",
        "configuration": "a1_b6_g-3_u-1_b0_x2",
        "spins": 209,
        "nonzero_couplings": "",
        "matrix_bytes": (V22_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6" / "pool_08" / "ising_hardware_int8.csv").stat().st_size,
        "candidate_load_s": "",
        "enumerate_build_audit_s": "",
        "kaiwu_conversion_s": "",
        "precision_trials_s": "",
        "sa_solve_s": "",
        "nominal_or_raw_samples": 10,
        "verify_decode_s": "",
        "spqc_wall_poll_s": "28 (platform) / 36 (SDK)",
        "spqc_single_evolution_ms": 9.464,
        "note": "Platform task 84480e66fc1a4e279ee0c4127e45d9a6; console balance 159->155 (unit debit unverified).",
    })
    return rows


def sync_provenance_closure():
    prov_dir = HANDOFF_FINAL_DIR / "provenance"
    prov_dir.mkdir(parents=True, exist_ok=True)
    # Copy csv & json from handoff/v2/provenance
    for fn in ("V2_ELEMENT_PROPERTIES_CANDIDATE.csv", "element_provenance.json"):
        shutil.copy2(HANDOFF_V2_DIR / "provenance" / fn, prov_dir / fn)
    # Copy supporting markdown docs into repo if present locally
    sib = V22_ROOT.parent / "independent_audit"
    copied_docs = []
    for doc in ("V2_ELEMENT_SOURCE_AND_CONVENTION.md", "V2_P08_ATOMIC_RADIUS_VERIFICATION.md"):
        src = sib / doc
        if src.exists():
            shutil.copy2(src, prov_dir / doc)
            copied_docs.append(doc)
    # Write self-contained repo-relative provenance index
    ep = json.loads((prov_dir / "element_provenance.json").read_text(encoding="utf-8"))
    ep["table_path"] = "handoff/final/provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
    ep["convention_doc"] = "handoff/final/provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md" if (prov_dir / "V2_ELEMENT_SOURCE_AND_CONVENTION.md").exists() else "MISSING"
    ep["p08_doc"] = "handoff/final/provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md" if (prov_dir / "V2_P08_ATOMIC_RADIUS_VERIFICATION.md").exists() else "MISSING"
    ep["table_sha256_verified"] = sha256_file(prov_dir / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv")
    (prov_dir / "element_provenance.json").write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
    return copied_docs


def main():
    EXP_V22_DIR.mkdir(parents=True, exist_ok=True)
    eval_dir = HANDOFF_FINAL_DIR / "evaluation"
    q_dir = HANDOFF_FINAL_DIR / "quantum"
    eval_dir.mkdir(parents=True, exist_ok=True)
    q_dir.mkdir(parents=True, exist_ok=True)

    pool_rows = build_pool_truth_boundary()
    spqc_rows = build_spqc_ledger()
    timing_rows = build_timing_breakdown()
    copied_docs = sync_provenance_closure()

    def write_csv(path: Path, data: list[dict]):
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)

    write_csv(EXP_V22_DIR / "POOL_TRUTH_BOUNDARY.csv", pool_rows)
    write_csv(eval_dir / "pool_truth_boundary.csv", pool_rows)
    write_csv(EXP_V22_DIR / "SPQC_HARDWARE_LEDGER.csv", spqc_rows)
    write_csv(q_dir / "spqc_hardware_ledger.csv", spqc_rows)
    write_csv(EXP_V22_DIR / "TIMING_AND_COST_BREAKDOWN.csv", timing_rows)
    write_csv(q_dir / "timing_and_cost_breakdown.csv", timing_rows)

    print(f"Ledgers generated: {len(pool_rows)} pools, {len(spqc_rows)} SPQC tasks, {len(timing_rows)} timing rows, provenance docs copied={copied_docs}")


if __name__ == "__main__":
    main()
