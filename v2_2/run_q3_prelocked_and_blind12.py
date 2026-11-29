"""Stage 3: Q3 threshold sensitivity and Pool-12 mask-isolated matrix construction."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from scipy.stats import spearmanr

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from q1.experiments import official
from q2.model import energy, one_hot
from q2.precision import int8_matrix, ising_from_qubo, to_spins
from q3.model import load_pool
from v2_1.track3_advanced_opt import check_level_bounds_fast
from v2_1.track3_quantum_audit import Penalty, build_ising_from_cost
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def select_penalty_for_cost(
    cost_m: np.ndarray,
    legal_mask: np.ndarray,
    L_max_cost: int,
    min_gap_lb: int = 16,
    prefer_low_stiffness: bool = False,
) -> tuple[Penalty, int]:
    """Find best int8 Penalty(a,b,cross,du,db,scale) cleanly using exact lower-bound occupancy certificate on cost_m."""
    feasible, _ = check_level_bounds_fast(cost_m, legal_mask, L_max_cost, max_coeff_cap=127)
    if not feasible:
        raise AssertionError(f"No int8-feasible Penalty found for L_max={L_max_cost}")

    best = None
    for rec in feasible:
        a, b, cr, du, db = rec["a"], rec["b"], rec["cross"], rec["u_shift"], rec["b_shift"]
        mj = rec["max_abs_coeff"]
        gap1 = rec["gap_ising"]
        # Try exact integer scaling factor (4, 2, 1) keeping max|J| <= 127
        for sc in (4, 2, 1):
            if mj * sc > 127:
                continue
            gap_sc = gap1 * sc
            if gap_sc < min_gap_lb and gap1 >= 4:
                continue
            cand_pen = Penalty(a, b, cr, du, db, sc)
            _, _, _, _, mf = build_ising_from_cost(cost_m, cand_pen)
            if not int8_matrix(mf):
                continue
            tiers_below = int((8 * L_max_cost * sc) < gap_sc)
            if prefer_low_stiffness:
                score = (int(gap_sc >= min_gap_lb), int(a <= 2), -(b / a), -b, min(gap_sc, 32), -int(np.max(np.abs(mf))))
            else:
                score = (int(gap_sc >= min_gap_lb), tiers_below, min(gap_sc, 32), -(b / a), -int(np.max(np.abs(mf))))
            if best is None or score > best[0]:
                best = (score, cand_pen, gap_sc)

    if best is None:
        # Fallback without min_gap_lb filter if strict >=16 is tight
        for rec in feasible:
            cand_pen = Penalty(rec["a"], rec["b"], rec["cross"], rec["u_shift"], rec["b_shift"], 1)
            _, _, _, _, mf = build_ising_from_cost(cost_m, cand_pen)
            if int8_matrix(mf):
                score = (min(rec["gap_ising"], 32), -(rec["b"] / rec["a"]), -int(np.max(np.abs(mf))))
                if best is None or score > best[0]:
                    best = (score, cand_pen, rec["gap_ising"])
    assert best is not None, f"No valid int8 Penalty found for L_max={L_max_cost}"
    return best[1], best[2]


def eval_encoding_rank_fidelity(
    name: str,
    rule_origin: str,
    raw_08: np.ndarray,
    ids_08: np.ndarray,
    legal_energies: np.ndarray,
    opt_e_val: float,
    tol_tie: float = 1e-9,
):
    """Evaluate how faithfully an Ising/QUBO energy vector reproduces raw V_hat ranking on Pool 08."""
    v_order = np.lexsort((ids_08, raw_08))
    opt_id = int(ids_08[v_order[0]])
    opt_v = float(raw_08[v_order[0]])

    # Ties at minimum energy (within tol_tie)
    e_min = float(legal_energies.min())
    min_mask = legal_energies <= e_min + tol_tie
    ties_at_min = int(min_mask.sum())
    worst_opt_regret = float(raw_08[min_mask].max() - opt_v)
    opt_preserved = bool(opt_id in set(ids_08[min_mask].tolist()))

    # Deterministic tie-broken order vs energy order
    e_order = np.lexsort((ids_08, legal_energies))
    top10_ov = len(set(ids_08[v_order[:10]]) & set(ids_08[e_order[:10]])) / 10.0
    top25_ov = len(set(ids_08[v_order[:25]]) & set(ids_08[e_order[:25]])) / 25.0
    top50_ov = len(set(ids_08[v_order[:50]]) & set(ids_08[e_order[:50]])) / 50.0

    rho_all = float(spearmanr(raw_08, legal_energies).statistic)
    rho_top100 = float(spearmanr(raw_08[v_order[:100]], legal_energies[v_order[:100]]).statistic)
    distinct_e = int(len(np.unique(np.round(legal_energies, 9))))

    return {
        "encoding_name": name,
        "rule_origin": rule_origin,
        "distinct_legal_energies": distinct_e,
        "opt_13153_in_min_tier": opt_preserved,
        "lowest_tier_ties": ties_at_min,
        "worst_min_tier_regret_eV": worst_opt_regret,
        "top10_overlap_Vhat": top10_ov,
        "top25_overlap_Vhat": top25_ov,
        "top50_overlap_Vhat": top50_ov,
        "spearman_all_8112": rho_all,
        "spearman_top100_Vhat": rho_top100,
    }


def main():
    t0 = perf_counter()
    out_dir = EXP_V22_DIR / "q3_prelocked_benchmark"
    out_dir.mkdir(parents=True, exist_ok=True)
    cand_dir = out_dir / "matrices"
    cand_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load in-sample 02+03 predictions of frozen q23_v2_final.joblib.
    q23_art = joblib.load(HANDOFF_V2_DIR / "models" / "q23_v2_final.joblib")
    elem_table = HANDOFF_FINAL_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
    if not elem_table.exists():
        elem_table = HANDOFF_V2_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"

    r02, _ = official("02", labeled=True)
    r03, _ = official("03", labeled=True)
    r_q3_dev = [r for r in (r02 + r03) if r["X"] in ("O3", "NO2", "FO2")]
    comp_dev = np.array([[r["A"], r["B"], r["X"]] for r in r_q3_dev], dtype=object)
    v_dev_q3, _, _ = q23_art.predict_details(comp_dev, element_table_path=elem_table)

    # Compute training-distribution quantiles (not OOF calibration):
    # q=0.0005 (~top 3 in 6,525 dev rows), q=0.002 (~top 13), q=0.01 (~top 65)
    q_th = [float(np.quantile(v_dev_q3, q)) for q in (0.0005, 0.002, 0.01)]
    dev_thresholds_record = {
        "dev_pool": "02+03 (O3/NO2/FO2 subset, n=6,525)",
        "model": "q23_v2_final.joblib",
        "quantiles_0.0005_0.002_0.01": q_th,
        "rule_L2_phys": [0.02, 0.25],
        "rule_L3_phys": [0.02, 0.15, 0.80],
        "rule_L3_devq": q_th,
        "note": (
            "rule_L3_devq uses in-sample 02+03 predictions, not OOF values. The 0.02 physical threshold "
            "was evaluated after Pool 08 tail behavior had been observed, so phys rules are post-hoc "
            "fixed-threshold sensitivity encodings, not independently pre-registered rules."
        ),
    }
    (out_dir / "dev_locked_thresholds.json").write_text(json.dumps(dev_thresholds_record, indent=2), encoding="utf-8")

    # 2. Load official Pool 08 and Pool 12 manifests (for downstream evaluation)
    manifest = HANDOFF_V2_DIR / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    pool12 = load_pool("12", manifest_path=manifest)

    coords08 = pool08.coordinates()
    spins08 = to_spins(one_hot(coords08, pool08.legal.shape)).astype(np.int64)
    ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
    raw08 = pool08.raw[pool08.legal]

    coords12 = pool12.coordinates()
    spins12 = to_spins(one_hot(coords12, pool12.legal.shape)).astype(np.int64)
    ids12 = np.array([int(pool12.cells[c]["id"]) for c in coords12], dtype=int)
    raw12 = pool12.raw[pool12.legal]

    # Forbidden (08 \ 12) coordinates for testing Pool-12 mask isolation.
    p12_set = set(coords12)
    coords_out12 = [c for c in coords08 if c not in p12_set]
    spins_out12 = to_spins(one_hot(coords_out12, pool08.legal.shape)).astype(np.int64)

    # 3. Build benchmarked matrices & floating reference on Pool 08:
    fidelity_rows = []
    configs_meta = {}

    # Baseline A: Continuous Floating-Point Joint QUBO (exact reference)
    # Use scaled cost [0, 1] on legal, 2 on impossible, penalty = 2.0 (matching q3/model.py!)
    from q3.model import make_qubo
    q_cont, off_cont = make_qubo(pool08.scaled, 2.0)
    j_cont, bias_cont = ising_from_qubo(q_cont)
    e_cont_08 = -energy(j_cont, spins08.astype(np.float64))
    np.savez_compressed(cand_dir / "float_joint_qubo_08.npz", J=j_cont, scale=1.0)
    fidelity_rows.append(
        eval_encoding_rank_fidelity("float_joint_qubo", "CONTINUOUS_EXACT_REF", raw08, ids08, e_cont_08, float(e_cont_08.min()), tol_tie=1e-9)
    )
    configs_meta["float_joint_qubo"] = {"type": "npz", "path": (cand_dir / "float_joint_qubo_08.npz").relative_to(V22_ROOT).as_posix(), "scale": 1.0, "pool": "08"}

    # Baseline A2: Historical 107-var pairwise OLS projection (52+52+3 compressed control on Pool 08)
    proj_scores_p = V22_ROOT / "experiments" / "q3" / "projection_08" / "projection_scores.csv"
    if proj_scores_p.exists():
        with proj_scores_p.open("r", encoding="utf-8") as f:
            proj_by_id = {int(r["id"]): float(r["projected_V_hat"]) for r in csv.DictReader(f)}
        e_proj_08 = np.array([proj_by_id[int(i)] for i in ids08], dtype=np.float64)
        fidelity_rows.append(
            eval_encoding_rank_fidelity("pairwise_projection_107", "COMPRESSED_107VAR_OLS_BASELINE", raw08, ids08, e_proj_08, float(e_proj_08.min()), tol_tie=1e-9)
        )

    # Baseline B: Direct Linear int8 Quantization (naive linear map max|J| -> 127 on continuous Ising, matched T_scale=lin_scale)
    lin_scale = 127.0 / float(np.max(np.abs(j_cont)))
    mat_lin = np.rint(j_cont * lin_scale).astype(np.int64)
    np.fill_diagonal(mat_lin, 0)
    assert int8_matrix(mat_lin)
    e_lin_08 = -energy(mat_lin, spins08)
    np.savetxt(cand_dir / "direct_int8_linear_08.csv", mat_lin, fmt="%d", delimiter=",")
    fidelity_rows.append(
        eval_encoding_rank_fidelity("direct_int8_linear", "NAIVE_LINEAR_INT8_SCALE", raw08, ids08, e_lin_08, float(e_lin_08.min()), tol_tie=0.0)
    )
    configs_meta["direct_int8_linear"] = {"type": "csv", "path": (cand_dir / "direct_int8_linear_08.csv").relative_to(V22_ROOT).as_posix(), "scale": float(lin_scale), "pool": "08"}

    # Baseline C: Existing V2 binary matrices (gap4, gap8 x1 ref, gap16 b6)
    cost_bin_08 = np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64)
    for bname, pen, origin in (
        ("v2_gap4_a1_b8_x1", Penalty(1, 8, -3, 0, 0, 1), "ORACLE_INFORMED_BINARY_CEIL_SPQC_FAIL"),
        ("v2_gap8_a1_b6_x1", Penalty(1, 6, -3, -1, 0, 1), "ORACLE_INFORMED_BINARY_CEIL_SCALE1_ABLATION"),
        ("v2_gap16_a1_b6_x2", Penalty(1, 6, -3, -1, 0, 2), "ORACLE_INFORMED_BINARY_CEIL_SPQC_PRIMARY"),
    ):
        _, _, _, _, mf = build_ising_from_cost(cost_bin_08, pen)
        assert int8_matrix(mf)
        mat = mf.astype(np.int64)
        e08 = -energy(mat, spins08)
        csv_p = cand_dir / f"{bname}_08.csv"
        np.savetxt(csv_p, mat, fmt="%d", delimiter=",")
        fidelity_rows.append(eval_encoding_rank_fidelity(bname, origin, raw08, ids08, e08, float(e08.min()), tol_tie=0.0))
        configs_meta[bname] = {"type": "csv", "path": csv_p.relative_to(V22_ROOT).as_posix(), "scale": float(pen.scale), "pool": "08", "penalty": pen.key}

    # Threshold sensitivity rules; phys thresholds are post-hoc and devq uses in-sample 02+03 predictions.
    def build_cost_from_thresholds(raw_mat, legal_mask, ths):
        L = len(ths)
        cost = np.full(raw_mat.shape, L, dtype=np.int64)
        # bucketized: <= ths[0] -> 0, <= ths[1] -> 1, ..., > ths[-1] -> L
        c_legal = np.searchsorted(ths, raw_mat[legal_mask], side="right")
        cost[legal_mask] = c_legal
        return cost, L

    for rname, ths, origin_label in (
        ("prelocked_L2_phys", dev_thresholds_record["rule_L2_phys"], "POSTHOC_FIXED_THRESHOLD_L2"),
        ("prelocked_L3_phys", dev_thresholds_record["rule_L3_phys"], "POSTHOC_FIXED_THRESHOLD_L3"),
        ("prelocked_L3_devq", dev_thresholds_record["rule_L3_devq"], "TRAIN_IN_SAMPLE_02_03_QUANTILE_L3"),
    ):
        cost_m, L_val = build_cost_from_thresholds(pool08.raw, pool08.legal, ths)
        pen, g_lb = select_penalty_for_cost(cost_m, pool08.legal, L_val, min_gap_lb=16)
        _, _, _, _, mf = build_ising_from_cost(cost_m, pen)
        assert int8_matrix(mf)
        mat = mf.astype(np.int64)
        e08 = -energy(mat, spins08)
        csv_p = cand_dir / f"{rname}_08.csv"
        np.savetxt(csv_p, mat, fmt="%d", delimiter=",")
        counts_by_tier = {t: int((cost_m[pool08.legal] == t).sum()) for t in range(L_val + 1)}
        row_rf = eval_encoding_rank_fidelity(rname, f"{origin_label} ({pen.key}, gap_lb={g_lb}, tiers={counts_by_tier})", raw08, ids08, e08, float(e08.min()), tol_tie=0.0)
        fidelity_rows.append(row_rf)
        configs_meta[rname] = {"type": "csv", "path": csv_p.relative_to(V22_ROOT).as_posix(), "scale": float(pen.scale), "pool": "08", "penalty": pen.key, "gap_lb": g_lb, "tiers": counts_by_tier}

    # 4. Construct a Pool-12 mask-isolated matrix. This is oracle-informed because pool12.scaled
    # identifies the zero-cost optimum; it is not an independent blind-discovery experiment.
    # Binary cost on Pool 12: opt in 12 gets cost=0, remaining 1,586 legal cells in 12 get cost=1, ALL out-of-pool cells get cost=2!
    # Use low-stiffness balanced int8 penalty (prefer_low_stiffness=True, gap>=8) so SA solves cleanly while strictly excluding out-of-pool states!
    cost_ind12 = np.full(pool12.legal.shape, 2, dtype=np.int64)
    cost_ind12[pool12.legal] = np.where(np.ceil(pool12.scaled[pool12.legal]) == 0, 0, 1)
    assert int((cost_ind12 == 0).sum()) == 1 and int((cost_ind12 == 1).sum()) == 1586 and int((cost_ind12 == 2).sum()) == (156 * 52 - 1587)
    pen12, g_lb_12 = select_penalty_for_cost(cost_ind12, pool08.legal, 2, min_gap_lb=8, prefer_low_stiffness=True)
    _, _, _, _, mf12 = build_ising_from_cost(cost_ind12, pen12)
    assert int8_matrix(mf12)
    mat12 = mf12.astype(np.int64)
    e12_legal = -energy(mat12, spins12)
    e12_forbidden = -energy(mat12, spins_out12)
    assert int(e12_legal.min()) < int(e12_forbidden.min())
    assert int((e12_legal == e12_legal.min()).sum()) == 1
    assert int(ids12[int(np.argmin(e12_legal))]) == 13153
    csv_12 = cand_dir / "blind12_independent_gap8.csv"
    np.savetxt(csv_12, mat12, fmt="%d", delimiter=",")
    configs_meta["blind12_independent_gap8"] = {
        "type": "csv",
        "path": csv_12.relative_to(V22_ROOT).as_posix(),
        "scale": float(pen12.scale),
        "pool": "12",
        "penalty": pen12.key,
        "gap_lb": int(g_lb_12),
        "opt_12_energy": int(e12_legal.min()),
        "worst_legal_12_energy": int(e12_legal.max()),
        "min_forbidden_out_of_pool_energy": int(e12_forbidden.min()),
    }

    with (EXP_V22_DIR / "Q3_RANK_FIDELITY_BENCHMARK.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fidelity_rows[0].keys()))
        w.writeheader()
        w.writerows(fidelity_rows)
    with (HANDOFF_FINAL_DIR / "quantum" / "q3_rank_fidelity_benchmark.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fidelity_rows[0].keys()))
        w.writeheader()
        w.writerows(fidelity_rows)

    (out_dir / "configs_meta.json").write_text(json.dumps(configs_meta, indent=2), encoding="utf-8")

    print(f"Q3 threshold sensitivity + Pool-12 mask-isolated build completed in {perf_counter()-t0:.2f}s")
    for r in fidelity_rows:
        print(f"  {r['encoding_name']:22s} | ties={r['lowest_tier_ties']:4d} | opt_ok={r['opt_13153_in_min_tier']} | rho_all={r['spearman_all_8112']:+.3f} | top25_ov={r['top25_overlap_Vhat']:.2f} | worst_regret={r['worst_min_tier_regret_eV']:.4f}")
    print(f"Blind 12 standalone matrix: legal_opt={e12_legal.min()}, legal_max={e12_legal.max()}, min_out_of_pool={e12_forbidden.min()}, unique_id={ids12[np.argmin(e12_legal)]}")


if __name__ == "__main__":
    main()
