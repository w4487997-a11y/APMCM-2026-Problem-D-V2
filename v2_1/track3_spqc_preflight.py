"""Track 3 Part 5: SPQC 08/12 candidate preflight, Hamming-1 barrier audit, and authorization proposal (NO hardware submission)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import kaiwu as kw
import numpy as np

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q2.model import energy, one_hot
from q2.precision import int8_matrix, to_spins
from q3.model import load_pool
from v2_1 import V21_TRACK3_DIR


def decode_top_spqc_diagnostics() -> dict:
    """Summarize exact occupancies observed in historical V2 gap=4 and gap=16 SPQC runs."""
    out = {}
    paths = {
        "v2_baseline_gap4_p08": _V21_ROOT / "experiments" / "q3" / "pool_08" / "spqc_hardware" / "decoded_spqc_samples.csv",
        "v2_followup_gap16_p08": _V21_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6" / "pool_08" / "spqc_hardware" / "decoded_spqc_samples.csv",
        "v2_followup_gap16_p12": _V21_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6" / "pool_12" / "spqc_hardware" / "decoded_spqc_samples.csv",
    }
    for key, p in paths.items():
        with p.open("r", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        occ_hist: dict[str, int] = {}
        legal_cnt = 0
        hit_cnt = 0
        for r in rows:
            occ = f"({r['count_group1']},{r['count_group2']})@{int(float(r['ising_energy']))}"
            occ_hist[occ] = occ_hist.get(occ, 0) + 1
            if r["legal"] == "True":
                legal_cnt += 1
            if r["hit_oracle"] == "True":
                hit_cnt += 1
        out[key] = {
            "samples": len(rows),
            "legal": legal_cnt,
            "hits": hit_cnt,
            "occupancy_energy_hist": occ_hist,
        }
    return out


def hamming1_flip_spectrum(mat: np.ndarray, ref_spin_vec: np.ndarray) -> dict:
    """Compute exact energy changes for flipping a single variable spin from opt state."""
    base_e = float(-ref_spin_vec @ mat.astype(np.int64) @ ref_spin_vec)
    # Flip U (0..155) and B (156..207) separately; split active (=+1 vs ref) vs inactive (=-1 vs ref)
    u_active_idx = [i for i in range(156) if ref_spin_vec[i] == ref_spin_vec[208]]
    b_active_idx = [i for i in range(156, 208) if ref_spin_vec[i] == ref_spin_vec[208]]
    assert len(u_active_idx) == 1 and len(b_active_idx) == 1
    u0, b0 = u_active_idx[0], b_active_idx[0]

    def delta_flip(idx: int) -> int:
        s2 = ref_spin_vec.copy()
        s2[idx] = -s2[idx]
        return int(round(float(-s2 @ mat.astype(np.int64) @ s2) - base_e))

    u_add_deltas = [delta_flip(i) for i in range(156) if i != u0]
    b_add_deltas = [delta_flip(i) for i in range(156, 208) if i != b0]
    return {
        "opt_to_empty_u_0_1": delta_flip(u0),
        "opt_to_empty_b_1_0": delta_flip(b0),
        "opt_to_add_u_2_1_min": int(min(u_add_deltas)),
        "opt_to_add_u_2_1_max": int(max(u_add_deltas)),
        "opt_to_add_b_1_2_min": int(min(b_add_deltas)),
        "opt_to_add_b_1_2_max": int(max(b_add_deltas)),
    }


def main():
    kw.license.verify_license(209)
    manifest = _V21_ROOT / "handoff" / "v2" / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    pool12 = load_pool("12", manifest_path=manifest)

    coords08 = pool08.coordinates()
    spins08 = to_spins(one_hot(coords08, pool08.legal.shape)).astype(np.int64)
    ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
    raw08 = pool08.raw[pool08.legal]
    opt08_pos = int(raw08.argmin())
    opt08_id = int(ids08[opt08_pos])

    coords12 = pool12.coordinates()
    spins12 = to_spins(one_hot(coords12, pool12.legal.shape)).astype(np.int64)
    ids12 = np.array([int(pool12.cells[c]["id"]) for c in coords12], dtype=int)
    raw12 = pool12.raw[pool12.legal]
    opt12_pos = int(raw12.argmin())
    opt12_id = int(ids12[opt12_pos])

    cand_dir = V21_TRACK3_DIR / "candidates"
    cands = json.loads((cand_dir / "candidates_manifest.json").read_text(encoding="utf-8"))

    # Inspect SDK precision behavior for int64 vs int8 dtype (diagnosing scale_sensitivity sdk_ok difference)
    key_cands = [
        "v2_gap16_a1_b6_g-3_u-1_b0_x2",
        "v21_gap32_a1_b9_g-4_u-1_b1_x4",
        "v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4",
        "v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1",
        "v21_sparse_top50_L4_a4_b33_g-14_u1_b5_x1",
        "v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10",
        "v21_oracle_free_vcap0.05_L2_a3_b28_g-11_u0_b7_x4",
    ]
    cand_map = {c["name"]: c for c in cands}

    rows = []
    preflight_details = []
    for name in key_cands:
        c = cand_map[name]
        mat64 = np.loadtxt(c["csv_path"], delimiter=",", dtype=np.int64)
        mat8 = mat64.astype(np.int8)
        bw_info = kw.preprocess.calculate_ising_matrix_bit_width(mat64.copy(), bit_width=8)
        adj64 = np.asarray(kw.preprocess.adjust_ising_matrix_precision(mat64.copy(), bit_width=8))
        adj8 = np.asarray(kw.preprocess.adjust_ising_matrix_precision(mat8.copy(), bit_width=8))
        sdk_ok_int64 = bool(int8_matrix(mat64) and np.array_equal(adj64, mat64))
        sdk_ok_int8 = bool(int8_matrix(mat8) and np.array_equal(adj8, mat8))

        e08 = -energy(mat64, spins08)
        e12 = -energy(mat64, spins12)
        min08, min12 = int(e08.min()), int(e12.min())
        win08 = ids08[e08 == min08]
        win12 = ids12[e12 == min12]
        same08 = bool(len(win08) == 1 and int(win08[0]) == opt08_id)
        same12 = bool(len(win12) == 1 and int(win12[0]) == opt12_id)

        # Energy tiers above opt in 08
        uniq08, cnt08 = np.unique(e08 - min08, return_counts=True)
        top_tiers = [(int(u), int(cnt)) for u, cnt in zip(uniq08[:5], cnt08[:5])]

        h_fields_u = np.abs(mat64[-1, :156])
        h_fields_b = np.abs(mat64[-1, 156:208])
        flip_spec = hamming1_flip_spectrum(mat64, spins08[opt08_pos])

        rec = {
            "name": name,
            "penalty": c["penalty"],
            "sha256": c["sha256"],
            "min_coeff": int(mat64.min()),
            "max_coeff": int(mat64.max()),
            "max_abs_coeff": int(np.max(np.abs(mat64))),
            "kaiwu_multiplier_bit8": float(bw_info["multiplier"]),
            "kaiwu_precision_bit8": int(bw_info["precision"]),
            "sdk_precheck_int64": sdk_ok_int64,
            "sdk_precheck_int8": sdk_ok_int8,
            "pool08_min_e": min08,
            "pool08_opt_ties": int(len(win08)),
            "pool08_same_unique_opt": same08,
            "pool12_min_e": min12,
            "pool12_opt_ties": int(len(win12)),
            "pool12_same_unique_opt": same12,
            "gap_lb": int(c["global_illegal_gap_lb"]),
            "max_abs_hu": int(h_fields_u.max()),
            "max_abs_hb": int(h_fields_b.max()),
            "opt_flip_0_1": flip_spec["opt_to_empty_u_0_1"],
            "opt_flip_1_0": flip_spec["opt_to_empty_b_1_0"],
            "opt_flip_2_1_min": flip_spec["opt_to_add_u_2_1_min"],
            "opt_flip_1_2_min": flip_spec["opt_to_add_b_1_2_min"],
        }
        rows.append(rec)
        preflight_details.append({**rec, "pool08_lowest_energy_tiers": top_tiers, "flip_spectrum": flip_spec})
        print(
            f"{name:44s} | 08_opt={same08} 12_opt={same12} | bw_mult={rec['kaiwu_multiplier_bit8']} "
            f"int64_ok={sdk_ok_int64} int8_ok={sdk_ok_int8} | |h_u|_max={rec['max_abs_hu']} |h_b|_max={rec['max_abs_hb']} | tiers={top_tiers}"
        )

    csv_path = V21_TRACK3_DIR / "08_12_matrix_verification.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Read-only quota reference from V2 followup verification record (do NOT call SPQC remote job creation!)
    spqc_ref = json.loads((_V21_ROOT / "experiments" / "q3" / "hardware_followup" / "independent_verification.json").read_text(encoding="utf-8"))
    proposal = {
        "spqc_submission_executed_in_v2_1": False,
        "authorization_status": "AWAITING_EXPLICIT_USER_AUTHORIZATION",
        "kaiwu_sdk_version": str(getattr(kw, "__version__", "unknown")),
        "license_verified_spins": 209,
        "historical_spqc_followup_quota_reference": spqc_ref.get("cloud_task", {}),
        "historical_spqc_sample_diagnostics": decode_top_spqc_diagnostics(),
        "candidate_preflight_and_barriers": preflight_details,
        "recommended_hardware_submission_package": {
            "primary_candidate": {
                "name": "v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1",
                "task_name_proposed": "apmcm_v21_q3_L3_08",
                "pool": "08 (also shared 209-spin axis for 12 blind subset)",
                "why_selected": (
                    "Highest strictly valid 4-tier Top-50 fidelity (4/5 nonzero SA optimal-hit batches, "
                    "top-10 overlap=100%, gap_lb=20 > V2's 16), cleanly separates cost=0 optimum (-25764) and "
                    "Top-50 tiers (+8, +16) from bulk suboptimal/illegal states (+20..+24) while keeping SA legality=36.8%+/-4.0% and 10/12,800 optimal hits."
                ),
                "caveat": "Sparse Top-50 multi-level cost relies on V_hat quantiles (oracle-informed) inside int8 dynamic range.",
            },
            "ablation_backup_candidate_1": {
                "name": "v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4",
                "task_name_proposed": "apmcm_v21_q3_L2_08",
                "why_selected": (
                    "Tests pure illegal-gap enlargement (gap_lb=32 vs V2 16) with unique optimum (-27304) separated from Top-2..50 (+32) "
                    "and rest (+64), 5/5 SA batches hitting optimum (10/12,800), top-10 SA legality=45.6%+/-10.9%."
                ),
            },
            "ablation_backup_candidate_2_oracle_free": {
                "name": "v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10",
                "task_name_proposed": "apmcm_v21_q3_free02",
                "why_selected": (
                    "Tests strictly oracle-free fixed-threshold encoding (V_cap=0.02 eV/atom) with maximum gap_lb=80 and highest SA optimal hits "
                    "(32/12,800 across 5/5 batches), paired with low broad-sample legality (1.6%)."
                ),
            },
        },
    }
    (V21_TRACK3_DIR / "spqc_preflight_proposal.json").write_text(
        json.dumps(proposal, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {csv_path} and spqc_preflight_proposal.json")


if __name__ == "__main__":
    main()
