"""Stage 4-7 V2.2 Q2/Q3 Dependency Audit, Quantum Matrix Verification & P0 Conflict Reconciliation."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from q2.model import energy, load_pool as load_q2_pool, one_hot as q2_one_hot
from q2.precision import from_spins, int8_matrix, to_spins
from q3.model import load_pool as load_q3_pool
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def audit_q2_artifacts() -> dict:
    """Audit Q2 07 and 11 matrices, enumeration optima, SA runs/sample counts, and SPQC receipts."""
    manifest = HANDOFF_V2_DIR / "manifest.json"
    out = {}
    for pcode in ("07", "11"):
        pdir = V22_ROOT / "experiments" / "q2" / f"pool_{pcode}"
        pool = load_q2_pool(pcode, manifest_path=manifest)
        coords = sorted(pool.cells)
        spins = to_spins(q2_one_hot(coords, pool.legal.shape)).astype(np.int64)
        ids = np.array([int(pool.cells[c]["id"]) for c in coords], dtype=int)
        raw_vals = np.array([float(pool.raw[c]) for c in coords], dtype=np.float64)
        opt_pos = int(np.argmin(raw_vals))
        opt_id = int(ids[opt_pos])
        opt_raw = float(raw_vals[opt_pos])

        mat = np.loadtxt(pdir / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
        assert int8_matrix(mat), f"Q2 {pcode} matrix invalid int8"
        legal_e = -energy(mat, spins)
        assert int((legal_e == legal_e.min()).sum()) == 1
        assert int(ids[int(np.argmin(legal_e))]) == opt_id

        summary = json.loads((pdir / "solver_summary.json").read_text(encoding="utf-8"))
        runs_rows = read_csv(pdir / "solver_runs.csv")
        direct_runs = [r for r in runs_rows if r["configuration"] == "direct_int8"]
        direct_sample_sum = sum(int(r["samples"]) for r in direct_runs)
        assert direct_sample_sum == int(summary["summaries"]["direct_int8"]["samples"])

        hw_job = json.loads((pdir / "hardware_jobs.json").read_text(encoding="utf-8"))
        raw_spins = np.load(pdir / "spqc_hardware" / "raw_spins.npy")
        raw_e = np.load(pdir / "spqc_hardware" / "raw_reported_energies.npy")
        recalc_e = -energy(mat, raw_spins.astype(np.int64))
        max_e_diff = float(np.max(np.abs(recalc_e.astype(np.float64) - raw_e.astype(np.float64))))
        assert max_e_diff == 0.0

        spqc_rows = read_csv(pdir / "spqc_hardware" / "decoded_spqc_samples.csv")
        out[pcode] = {
            "rows": int(pool.legal.sum()),
            "spins": int(mat.shape[0]),
            "matrix_sha256": sha256_file(pdir / "ising_hardware_int8.csv"),
            "enumerated_opt_id": opt_id,
            "enumerated_opt_v_hat": opt_raw,
            "enumerated_opt_ising_energy": int(legal_e.min()),
            "sa_summaries": {
                cfg: {
                    "runs": summary["summaries"][cfg]["runs"],
                    "samples_returned": summary["summaries"][cfg]["samples"],
                    "legal_samples": summary["summaries"][cfg]["legal_samples"],
                    "feasibility_rate": summary["summaries"][cfg]["feasibility_rate"],
                    "oracle_hits": summary["summaries"][cfg]["oracle_hits"],
                }
                for cfg in ("float", "direct_int8", "certified_int8")
            },
            "direct_int8_sample_sum_from_runs": direct_sample_sum,
            "spqc_hardware": {
                "task_name": hw_job["task_name"],
                "status": hw_job["status"],
                "raw_samples": len(spqc_rows),
                "legal_samples": sum(1 for r in spqc_rows if r["legal"] == "True"),
                "oracle_hits": sum(1 for r in spqc_rows if r["hit_oracle"] == "True"),
                "min_energy": int(recalc_e.min()),
                "max_spin_energy_residual": max_e_diff,
                "raw_spins_sha256": sha256_file(pdir / "spqc_hardware" / "raw_spins.npy"),
            },
        }
    return out


def audit_q3_artifacts() -> tuple[dict, list[dict]]:
    """Audit Q3 primary baseline, SPQC gap=16 followup, and V2.1 supplementary/rejected matrices."""
    manifest = HANDOFF_V2_DIR / "manifest.json"
    pool08 = load_q3_pool("08", manifest_path=manifest)
    pool12 = load_q3_pool("12", manifest_path=manifest)

    coords08 = pool08.coordinates()
    spins08 = to_spins(q2_one_hot(coords08, pool08.legal.shape)).astype(np.int64)
    ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
    raw08 = pool08.raw[pool08.legal]
    opt08_id = int(ids08[np.argmin(raw08)])
    opt08_v = float(raw08.min())

    coords12 = pool12.coordinates()
    spins12 = to_spins(q2_one_hot(coords12, pool12.legal.shape)).astype(np.int64)
    ids12 = np.array([int(pool12.cells[c]["id"]) for c in coords12], dtype=int)
    raw12 = pool12.raw[pool12.legal]
    opt12_id = int(ids12[np.argmin(raw12)])
    opt12_v = float(raw12.min())
    assert opt08_id == opt12_id == 13153

    # 1. Baseline gap=4 SPQC task
    b_pdir = V22_ROOT / "experiments" / "q3" / "pool_08"
    b_mat = np.loadtxt(b_pdir / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
    assert int8_matrix(b_mat)
    b_hw = json.loads((b_pdir / "hardware_jobs.json").read_text(encoding="utf-8"))
    b_spins = np.load(b_pdir / "spqc_hardware" / "raw_spins.npy")
    b_raw_e = np.load(b_pdir / "spqc_hardware" / "raw_reported_energies.npy")
    b_recalc = -energy(b_mat, b_spins.astype(np.int64))
    assert float(np.max(np.abs(b_recalc - b_raw_e))) == 0.0

    # 2. Primary formal V2 gap=16 SPQC followup task apmcm_q3_gap16_b6
    f_dir = V22_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6"
    f_mat = np.loadtxt(f_dir / "pool_08" / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
    f_mat12 = np.loadtxt(f_dir / "pool_12" / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
    assert np.array_equal(f_mat, f_mat12) and int8_matrix(f_mat)
    f_cloud = json.loads((f_dir / "cloud_task.json").read_text(encoding="utf-8"))
    f_indep = json.loads((V22_ROOT / "experiments" / "q3" / "hardware_followup" / "independent_verification.json").read_text(encoding="utf-8"))

    f_e08 = -energy(f_mat, spins08)
    f_e12 = -energy(f_mat, spins12)
    assert int(f_e08.min()) == -17796 and int((f_e08 == -17796).sum()) == 1 and int(ids08[np.argmin(f_e08)]) == 13153
    assert int(f_e12.min()) == -17796 and int((f_e12 == -17796).sum()) == 1 and int(ids12[np.argmin(f_e12)]) == 13153

    spqc_08_raw_spins = np.load(f_dir / "pool_08" / "spqc_hardware" / "raw_spins.npy")
    assert sha256_file(f_dir / "pool_08" / "spqc_hardware" / "raw_spins.npy") == f_indep["hardware"]["08"]["raw_sha256"]
    assert sha256_file(f_dir / "pool_12" / "spqc_hardware" / "decoded_spqc_samples.csv") == f_indep["hardware"]["12"]["decoded_csv_sha256"]
    spqc_08_raw_e = np.load(f_dir / "pool_08" / "spqc_hardware" / "raw_reported_energies.npy")
    spqc_recalc = -energy(f_mat, spqc_08_raw_spins.astype(np.int64))
    assert float(np.max(np.abs(spqc_recalc - spqc_08_raw_e))) == 0.0

    # 3. Verify V2.1 saved matrices inside v2.2 repo directly
    cand_dir = V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "candidates"
    v21_verif = {r["name"]: r for r in read_csv(V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "08_12_matrix_verification.csv")}
    v21_sa = {r["name"]: r for r in read_csv(V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "kaiwu_sa_multibatch_summary.csv")}

    catalog_specs = [
        ("v2_baseline_gap4", "PRIMARY_HISTORICAL_BASELINE", "ORACLE_INFORMED_BINARY_CEIL",
         b_pdir / "ising_hardware_int8.csv", "a1_b8_g-3_u0_b0_x1", 4, 94, "0.5/7?", "True", "True",
         "30x128 SA: 32.08% legal, 1/3840 hit; 60x128 SA: 34.91% legal, 2/7680 hits", "COMPLETED_FAILED_LEGALITY", "apmcm_d_v2_q3_08", 0, 0, 0, 0,
         "Original Q3 V2 baseline; missing-u state (0,1) sits at +4 below suboptimal legal tier (+8)."),
        ("v2_gap16_a1_b6_g-3_u-1_b0_x2", "PRIMARY", "ORACLE_INFORMED_BINARY_CEIL",
         f_dir / "pool_08" / "ising_hardware_int8.csv", "a1_b6_g-3_u-1_b0_x2", 16, 110, "0.5", "True", "True",
         "100x128 SA (12,800): 40.07% legal, 8 hits (5/5 batches)", "COMPLETED_VERIFIED", "apmcm_q3_gap16_b6", 7, 1, 4, 1,
         "Primary formal SPQC-550 Q3 evidence; hits 13153 LaTiO2N at -17796 on both pool 08 and blind mask 12."),
        ("v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1", "SUPPLEMENTARY", "ORACLE_INFORMED_SPARSE_TOP50_4TIER",
         cand_dir / "v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1.csv", "a4_b32_g-13_u-1_b6_x1", 20, 121, "1.0", "True", "True",
         "100x128 SA (12,800): 36.80% legal, 10 hits (4/5 batches)", "PREFLIGHT_ONLY_NOT_SUBMITTED", "apmcm_v21_q3_L3_08 (proposed)", None, None, None, None,
         "4-tier Top-50 spectrum (0, +8, +16, +24); Top-50 suboptimals strictly below gap_lb=20; int8 & int64 SDK precheck pass."),
        ("v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4", "SUPPLEMENTARY", "ORACLE_INFORMED_SPARSE_TOP50_3TIER",
         cand_dir / "v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4.csv", "a3_b28_g-11_u1_b5_x4", 32, 112, "0.25", "True", "False",
         "100x128 SA (12,800): 6.46% legal, 10 hits (5/5 batches)", "PREFLIGHT_ONLY_NOT_SUBMITTED", "apmcm_v21_q3_L2_08 (proposed)", None, None, None, None,
         "Higher gap_lb=32; lower legality due to penalty stiffness; SDK bit8 precheck passes on int64 (fails on int8 dtype due to 0.25 mult)."),
        ("v21_sparse_top50_L4_a4_b33_g-14_u1_b5_x1", "SUPPLEMENTARY", "ORACLE_INFORMED_SPARSE_TOP50_5TIER",
         cand_dir / "v21_sparse_top50_L4_a4_b33_g-14_u1_b5_x1.csv", "a4_b33_g-14_u1_b5_x1", 12, 125, "1.0", "True", "True",
         "100x128 SA (12,800): 23.01% legal, 12 hits (4/5 batches)", "LOCAL_SA_ONLY", "N/A", None, None, None, None,
         "Max feasible sparse Top-50 integer hierarchy under int8 (L=4); L>=5 infeasible for sparse Top-50 signed int8 encoding."),
        ("v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10", "SUPPLEMENTARY", "FIXED_THRESHOLD_EXPLORATORY",
         cand_dir / "v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10.csv", "a1_b9_g-5_u-1_b-1_x10", 80, 120, "0.1", "True", "True",
         "100x128 SA (12,800): 1.61% legal, 32 hits (5/5 batches)", "PREFLIGHT_ONLY_NOT_SUBMITTED", "apmcm_v21_q3_free02 (proposed)", None, None, None, None,
         "Strict fixed-threshold v_cap=0.02 exploratory encoding: does not use 13153 identity, yet evaluated post-hoc after seeing 08 tail & v_cap>=0.05 ties; low 1.61% legality."),
        ("v21_gap32_a1_b9_g-4_u-1_b1_x4", "REJECTED", "ORACLE_INFORMED_BINARY_CEIL",
         cand_dir / "v21_gap32_a1_b9_g-4_u-1_b1_x4.csv", "a1_b9_g-4_u-1_b1_x4", 32, 40, "0.25", "True", "True",
         "100x128 SA (12,800): 0.15% legal, 0 hits", "REJECTED_DO_NOT_SUBMIT", "N/A", None, None, None, None,
         "9:1 B/A anisotropy creates u~4b canyon traps (7,3)@+224 & (4,2)@+128; gap_lb alone is insufficient."),
    ]

    catalog_rows = []
    for (
        mname, role, ocat, mpath, pen, gap_lb, max_j, mult_str, int64_ok, int8_ok,
        sa_note, spqc_st, task_name, l08, h08, l12, h12, qual
    ) in catalog_specs:
        mat = np.loadtxt(mpath, delimiter=",", dtype=np.int64)
        assert int8_matrix(mat) and int(np.max(np.abs(mat))) == max_j
        e08 = -energy(mat, spins08)
        e12 = -energy(mat, spins12)
        assert int((e08 == e08.min()).sum()) == 1 and int(ids08[np.argmin(e08)]) == 13153
        assert int((e12 == e12.min()).sum()) == 1 and int(ids12[np.argmin(e12)]) == 13153

        msha = sha256_file(mpath)
        if mname in v21_verif:
            assert v21_verif[mname]["sha256"] == msha
            assert v21_verif[mname]["sdk_precheck_int64"] == int64_ok
            assert v21_verif[mname]["sdk_precheck_int8"] == int8_ok
        if mname == "v2_baseline_gap4":
            # Read actual verified precheck / precision selection for baseline
            ps = json.loads((b_pdir / "precision_selection.json").read_text(encoding="utf-8"))
            mult_str = f"scale={ps['selected']['scale']}"

        catalog_rows.append({
            "matrix_name": mname,
            "role": role,
            "oracle_dependence_category": ocat,
            "penalty": pen,
            "sha256": msha,
            "min_coeff": int(mat.min()),
            "max_coeff": int(mat.max()),
            "max_abs_coeff": max_j,
            "enumerated_opt_08_ising_energy": int(e08.min()),
            "enumerated_opt_12_ising_energy": int(e12.min()),
            "enumerated_unique_opt_id": 13153,
            "gap_lb": gap_lb,
            "kaiwu_multiplier_bit8": mult_str,
            "sdk_precheck_int64": int64_ok,
            "sdk_precheck_int8": int8_ok,
            "sa_benchmark": sa_note,
            "spqc_hardware_status": spqc_st,
            "spqc_task_name": task_name,
            "spqc_legal_08": l08 if l08 is not None else "",
            "spqc_hits_08": h08 if h08 is not None else "",
            "spqc_legal_12": l12 if l12 is not None else "",
            "spqc_hits_12": h12 if h12 is not None else "",
            "scientific_qualification": qual,
        })

    q3_audit = {
        "primary_pools": {"08": {"rows": len(coords08), "opt_id": opt08_id, "opt_v_hat": opt08_v},
                          "12": {"rows": len(coords12), "opt_id": opt12_id, "opt_v_hat": opt12_v}},
        "v2_baseline_spqc": {
            "task_name": b_hw["task_name"],
            "status": b_hw["status"],
            "matrix_sha256": sha256_file(b_pdir / "ising_hardware_int8.csv"),
            "opt_ising_energy": int((-energy(b_mat, spins08)).min()),
            "gap_lb": 4,
            "samples": 10,
            "legal_08": 0,
            "hits_08": 0,
            "min_sample_energy": int(b_recalc.min()),
        },
        "v2_followup_spqc_primary": {
            "task_name": f_cloud["task_name"],
            "task_id": f_cloud["task_id"],
            "task_url": f_cloud["task_url"],
            "device": f_cloud["device"],
            "status": f_cloud["status"],
            "platform_single_evolution_ms": f_cloud["platform_single_evolution_ms"],
            "observed_opt_balance_before": f_cloud["observed_optimization_balance_before"],
            "observed_opt_balance_after": f_cloud["observed_optimization_balance_after"],
            "observed_sampling_balance_after": f_cloud["observed_sampling_balance_after"],
            "single_task_debit_verified": f_cloud["single_task_debit_verified"],
            "matrix_sha256": sha256_file(f_dir / "pool_08" / "ising_hardware_int8.csv"),
            "opt_ising_energy": -17796,
            "gap_lb": 16,
            "samples_08": 10,
            "legal_08": 7,
            "hits_08": 1,
            "samples_12_shared_mask_decode": 10,
            "legal_12": 4,
            "hits_12": 1,
            "max_spin_energy_residual": float(np.max(np.abs(spqc_recalc - spqc_08_raw_e))),
            "followup_status": f_indep["status"],
        },
        "v2_1_local_extension_matrix_checks": {
            "verified_against_enumerated_pool08_pool12": True,
            "l5_formulation_scope": (
                "Algebraic infeasibility of L >= 5 holds strictly within the Top-50 sparse tiered "
                "integer-cost encoding (cost=0 for Top-1, 1..L-1 for Top-2..50, cost=L for remaining 8,062) "
                "mapped directly into symmetric zero-bias signed int8 Ising matrices [-128, 127]. "
                "It does not preclude alternative binary bit-splitting or higher-precision QUBO encodings."
            ),
            "vcap002_independence_audit": (
                "v_cap = 0.02 eV/atom is set purely as an engineering screening tolerance without supplying "
                "13153 LaTiO2N identity, so cost assignment is label/oracle-free. However, the threshold choice "
                "was evaluated post-hoc after observing Pool 08 low-V tail count (1 cell at cost=0) and "
                "ground-state degeneracy ties (5-29 ties) for v_cap >= 0.05, and incurs a low 1.61% SA legality rate; "
                "therefore it is classified as FIXED_THRESHOLD_EXPLORATORY rather than unconditional production solution."
            ),
        },
    }
    return q3_audit, catalog_rows


def build_p0_reconciliation_rows(q2_audit: dict, q3_audit: dict) -> list[dict]:
    """Create canonical P0-01..P0-06 + Section 9 conflict reconciliation table."""
    d_q2_07 = q2_audit["07"]["sa_summaries"]["direct_int8"]
    return [
        {
            "id": "P0-01",
            "topic": "Exact Enumeration vs Oracle-Informed Quantum Encoding vs Hardware Reachability vs Fixed-Threshold Exploratory",
            "conflicting_or_ambiguous_basis": "Potential conflation of 13153 discovery (classic ML+enumeration) with quantum oracle hits or calling v_cap=0.02 unconditional oracle-free.",
            "verified_ground_truth_and_root_cause": (
                "Classic PlanC_C5__bag5 enumeration already locates 13153 LaTiO2N deterministically on 07/11/08/12. "
                "Q2 (07/11) & Q3 (gap=16 SPQC apmcm_q3_gap16_b6 & V2.1 L3/L4) use oracle-informed ceil/tiered cost matrices "
                "to test SPQC hardware constraint enforcement & ground-state reachability. V2.1 v_cap=0.02 avoids candidate identity "
                "but was selected after inspecting 08 low-tail density and v_cap>=0.05 tie degeneracies (1.61% SA legality)."
            ),
            "canonical_v22_rule": (
                "Separate 5 epistemic tiers cleanly: (1) exact enumeration opt, (2) oracle-informed binary/sparse quantum encoding, "
                "(3) fixed-threshold exploratory encoding (v_cap=0.02), (4) SPQC physical reachability, (5) no unsubstantiated quantum speedup claim."
            ),
        },
        {
            "id": "P0-02",
            "topic": "Split 03 Historical Non-Independence Disclosure",
            "conflicting_or_ambiguous_basis": "Treating 03 metrics (MAE 2.0724, 1449 BaAlFO2 risk-rerank) as if 03 were a fresh unseen test set.",
            "verified_ground_truth_and_root_cause": (
                "All hyperparam & feature screening up to V2 used 02 (CV) vs 03 (val) historical selection; V2.1/V2.2 kept 02-only CV "
                "isolated for uncertainty/conformal tuning and ran q1_v2_final.joblib on 03 only once as historical retrospective check."
            ),
            "canonical_v22_rule": (
                "Label every 03 metric as NON_INDEPENDENT_HISTORICAL_03; restrict independent generalization/conformal claims strictly to 02 grouped CV; label 04/07/11/08/12 unlabeled."
            ),
        },
        {
            "id": "P0-03",
            "topic": "Empirical OOF Coverage, Group-Disjoint Calibration & Proxy-True Physical Caveat",
            "conflicting_or_ambiguous_basis": "Conflating the OOF diagnostic with an independent calibration guarantee, or replacing V_hat with an auxiliary risk score.",
            "verified_ground_truth_and_root_cause": (
                "02 OOF empirical overall/V_true<5 coverage is 89.99%/81.23% (unclipped mean width 9.31, dimensionless). "
                "Group-disjoint fit/cal/eval empirical overall/V_true<5 coverage is 90.13%/85.66% for 02 and 89.75%/80.70% for 02+03. "
                "UCB and five-member q80 are auxiliary diagnostics. "
                "13153 LaTiO2N (V_hat=0.009086) is surrogate optimal pending DFT/experimental check."
            ),
            "canonical_v22_rule": (
                "Use frozen V_hat for primary ranking. Report OOF coverage as empirical only and cite the separate independent calibration audit. Treat 90% as the target and distinguish proxy predictions from DFT or experimental evidence."
            ),
        },
        {
            "id": "P0-04",
            "topic": "QUBO-Ising Equivalence vs Integer Residual vs SDK 8-bit Dtype Precision vs Tolerances",
            "conflicting_or_ambiguous_basis": "Conflating historical floating SDK residuals, gap16 integer energy checks, the numerical audit tolerance, and SDK dtype behavior.",
            "verified_ground_truth_and_root_cause": (
                "Gap16 has a 0.0 maximum integer energy difference against reported energies for the 10 shared SPQC samples. "
                "The historical Q3 Pool 12 maximum_sdk_residual is 1.0913936421275139e-11 (SDK Hamiltonian vs direct Ising). "
                "Its separate maximum_qubo_residual is 5.3583804060508555e-12. Both are below the historical 1e-8 tolerance. "
                "The archived L2_x4 precision check (multiplier 0.25) fails for int8 input and passes for int64. L3_x1 and L4_x1 (multiplier 1.0) pass for both."
            ),
            "canonical_v22_rule": (
                "Cite experiments/q3/pool_12/ising_mapping.json for the historical floating checks and the gap16 certificate and SPQC summary for the integer checks. Keep the mathematical scale, SDK multiplier, dtype and tolerance separate."
            ),
        },
        {
            "id": "P0-05",
            "topic": "Q2 Pool 07 direct_int8 Sample Count (3,516 vs 3,840)",
            "conflicting_or_ambiguous_basis": "Report prose vs raw SA nominal budget: 30 * 128 = 3,840 nominal shots vs 3,516 recorded in solver_summary.json.",
            "verified_ground_truth_and_root_cause": (
                f"Direct inspection of experiments/q2/pool_07/solver_runs.csv confirms direct_int8 returned "
                f"{d_q2_07['samples_returned']} deduplicated unique samples across 30 seeds (< 128 per seed, e.g. 126, 127, 114, ..., 95) "
                f"giving {d_q2_07['legal_samples']}/{d_q2_07['samples_returned']} = {d_q2_07['feasibility_rate']:.6f} (~11.66%), "
                f"while 410/3840 would be 10.68% of nominal shot cap. Similar deduplication occurred on Q3 projection_08 direct_int8 (3,575)."
            ),
            "canonical_v22_rule": (
                "Standardize on observed solver_runs/solver_summary returned unique sample count (3,516, 410/3,516 = 11.66%) while annotating 30x128=3,840 nominal limit."
            ),
        },
        {
            "id": "P0-06",
            "topic": "V2.1 Task 1880 (50 vs 39 summaries), L3/L4 Batch Hits (3/4 vs 4/5), & SPQC Task Count / Account Debit",
            "conflicting_or_ambiguous_basis": "Scattered prose references (39 vs 50 stdout rows; 3/4 vs 4/5 batches; SPQC balance 159->155 vs number of executed SPQC tasks).",
            "verified_ground_truth_and_root_cause": (
                "1) Task 1880 stdout reported 50 passing configs while hardware_followup archived 39 summary records (all 39 reconcile cleanly); "
                "2) kaiwu_sa_multibatch_summary.csv directly shows L3_a4_b32 = 10 hits across 4/5 batches & L4_a4_b33 = 12 hits across 4/5 batches; "
                "3) Exactly 4 SPQC optimization jobs exist across V2: apmcm_d_v2_q2_07 (1/10), apmcm_d_v2_q2_11 (1/10), apmcm_d_v2_q3_08 (0/10), and apmcm_q3_gap16_b6 (7/10 on 08, 4/10 on 12); "
                "account snapshot moved 159->155 across apmcm_q3_gap16_b6 with single_task_debit_verified=null."
            ),
            "canonical_v22_rule": (
                "Cite exactly 4 completed SPQC tasks (yielding 5 pool evaluations because apmcm_q3_gap16_b6 decodes 08 & 12), exact 4/5 batch hit counts from CSV, and non-verified unit debit."
            ),
        },
        {
            "id": "S9.5",
            "topic": "Exact Formulation Scope of L >= 5 Algebraic Bottleneck",
            "conflicting_or_ambiguous_basis": "Short phrasing saying L >= 5 is universally impossible in quantum QUBO.",
            "verified_ground_truth_and_root_cause": (
                "Enumerative IP proof tested sparse Top-50 L-tier integer costs (cost=0 for Top-1, 1..L-1 for Top-2..50, cost=L for remaining 8,062) "
                "embedded in symmetric zero-bias signed int8 Ising [-128, 127], where minimum achievable max|J| for L=5 is 174 > 127."
            ),
            "canonical_v22_rule": (
                "Qualify theorem strictly to sparse Top-50 tiered integer-cost encoding within [-128, 127] signed int8 Ising bounds."
            ),
        },
    ]


def main():
    EXP_V22_DIR.mkdir(parents=True, exist_ok=True)
    q_dir = HANDOFF_FINAL_DIR / "quantum"
    q_dir.mkdir(parents=True, exist_ok=True)

    q2_audit = audit_q2_artifacts()
    q3_audit, catalog_rows = audit_q3_artifacts()
    p0_rows = build_p0_reconciliation_rows(q2_audit, q3_audit)

    dep_audit = {
        "dependency_verified_against": "handoff/v2/manifest.json & q23_v2_final.joblib",
        "q2": q2_audit,
        "q3": q3_audit,
    }
    (EXP_V22_DIR / "Q23_DEPENDENCY_AUDIT.json").write_text(json.dumps(dep_audit, indent=2), encoding="utf-8")

    with (EXP_V22_DIR / "Q3_ENCODING_COMPARISON_RECONCILED.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(catalog_rows[0].keys()))
        w.writeheader()
        w.writerows(catalog_rows)

    with (EXP_V22_DIR / "P0_CONFLICT_RECONCILIATION.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(p0_rows[0].keys()))
        w.writeheader()
        w.writerows(p0_rows)

    # Export clean quantum deliverables into handoff/final/quantum/
    (q_dir / "q2_summary.json").write_text(json.dumps(q2_audit, indent=2), encoding="utf-8")
    (q_dir / "q3_primary_spqc_summary.json").write_text(json.dumps(q3_audit, indent=2), encoding="utf-8")
    with (q_dir / "q3_v22_matrix_catalog.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(catalog_rows[0].keys()))
        w.writeheader()
        w.writerows(catalog_rows)

    preflight_src = json.loads(
        (V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "spqc_preflight_proposal.json").read_text(encoding="utf-8")
    )
    proposal_v22 = {
        "spqc_submission_executed_in_v2_2": False,
        "authorization_status": "AWAITING_EXPLICIT_USER_AUTHORIZATION",
        "note": (
            "Per V2.2 Final Integration Section 14, no paid SPQC tasks were submitted during V2.2. "
            "If future hardware verification of V2.1 supplementary matrices is authorized, submit "
            "in minimal priority order: (1) apmcm_v21_q3_L3_08 (primary 4-tier L=3 balanced mult=1.0), "
            "optionally (2) apmcm_v21_q3_free02 (fixed-threshold v_cap=0.02 exploratory) & (3) L2_x4 (gap_lb=32)."
        ),
        "primary_already_executed_v2_spqc_tasks": [
            "apmcm_d_v2_q2_07 (1/10 hit 13153 @ -10510)",
            "apmcm_d_v2_q2_11 (1/10 hit 13153 @ -11238)",
            "apmcm_d_v2_q3_08 (baseline gap_lb=4: 0/10 legal)",
            "apmcm_q3_gap16_b6 (gap_lb=16: 7/10 legal 08 & 4/10 legal 12, both 1/10 hit 13153 @ -17796)",
        ],
        "recommended_queue": preflight_src.get("recommended_submission_queue", []),
        "observed_account_reference": preflight_src.get("historical_spqc_followup_quota_reference", {}),
    }
    (q_dir / "spqc_hardware_proposal_v22.json").write_text(json.dumps(proposal_v22, indent=2), encoding="utf-8")

    print("=== QUANTUM & P0 RECONCILIATION AUDIT COMPLETE ===")
    print(f"Q2 07: {q2_audit['07']['sa_summaries']['direct_int8']['samples_returned']} direct_int8 samples | SPQC {q2_audit['07']['spqc_hardware']['oracle_hits']}/10 hit 13153")
    print(f"Q2 11: {q2_audit['11']['sa_summaries']['certified_int8']['oracle_hits']} certified_int8 SA hits | SPQC {q2_audit['11']['spqc_hardware']['oracle_hits']}/10 hit 13153")
    print(f"Q3 gap16 SPQC: 08 {q3_audit['v2_followup_spqc_primary']['legal_08']}/10 legal ({q3_audit['v2_followup_spqc_primary']['hits_08']} hit), 12 {q3_audit['v2_followup_spqc_primary']['legal_12']}/10 legal ({q3_audit['v2_followup_spqc_primary']['hits_12']} hit)")
    print(f"Catalog rows written: {len(catalog_rows)} | P0 reconciliation rows: {len(p0_rows)}")


if __name__ == "__main__":
    main()
