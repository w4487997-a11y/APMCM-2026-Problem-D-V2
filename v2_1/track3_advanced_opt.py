"""Track 3 Part 2 (Fast Vectorized): Exact int8 multi-level, oracle-free positive-definite, and sparse-tail Q3 encodings."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q2.model import energy, one_hot
from q2.precision import int8_matrix, to_spins
from q3.model import load_pool
from v2_1 import V21_TRACK3_DIR
from v2_1.track3_quantum_audit import Penalty, build_ising_from_cost


def check_level_bounds_fast(cost: np.ndarray, legal: np.ndarray, L: int, max_coeff_cap: int = 127):
    """Exact algebraic search over (a, b, cross, u_shift, b_shift) avoiding inner 8321-grid allocations!"""
    m, n = legal.shape
    sorted_c = np.sort(cost[legal])
    pref = np.concatenate([[0], np.cumsum(sorted_c)])
    min_c = int(sorted_c[0])
    row_sum = cost.sum(axis=1)
    col_sum = cost.sum(axis=0)
    r_min, r_max = int(row_sum.min()), int(row_sum.max())
    c_min, c_max = int(col_sum.min()), int(col_sum.max())

    # Notice: for ANY (m_cnt, n_cnt) != (1,1), counts(m_cnt, n_cnt) + 2*(pref[min(m_cnt*n_cnt, 8112)] - min_c) > 0
    # Wait: the minimum occurs at boundary u in [-1..5] and b in [-1..5] for small quadratic forms, EXCEPT when ab <= cross^2!
    # We vectorize over (m_cnt, n_cnt) ONLY for candidates that pass (0,1), (1,0), (0,0), (2,1), (1,2), (2,2), (3,1), (1,3) AND max|J| <= max_coeff_cap!
    uc, bc = np.ogrid[: m + 1, : n + 1]
    u_g = uc - 1
    b_g = bc - 1
    c_lb_grid = 2 * (pref[np.minimum(uc * bc, len(sorted_c))] - min_c)

    best_cfg = None
    feasible = []

    # Wait: when max_coeff_cap == 127, exact ranges for h_u and h_b constrain u_shift and b_shift directly!
    # M_u_ref = -((-a + u_shift - 2*cross) + (m-1)*a + row_sum + n*cross)
    # To have |M_u_ref| <= cap, we NEED u_shift in [a - 2*cross - (m-1)*a - r_min - n*cross - cap, ...] -> at most ~25 integers!
    for a in range(1, min(20, max_coeff_cap + 1)):
        for b in range(1, min(36, max_coeff_cap + 1)):
            for cross in range(-L - 10, 1):
                if max(a, b, abs(cross), abs(L + cross)) > max_coeff_cap:
                    continue
                if 4 * a + b + 2 * cross <= 0 and pref[3] == min_c:  # quick check (3,2) if many zeros
                    pass
                # Exact feasible interval for u_shift from |h_u| <= max_coeff_cap:
                hu_const = -a - 2 * cross + (m - 1) * a + n * cross
                du_lo = -max_coeff_cap - (hu_const + r_max)
                du_hi = max_coeff_cap - (hu_const + r_min)
                # Exact feasible interval for b_shift from |h_b| <= max_coeff_cap:
                hb_const = -b - 2 * cross + (n - 1) * b + m * cross
                db_lo = -max_coeff_cap - (hb_const + c_max)
                db_hi = max_coeff_cap - (hb_const + c_min)
                if du_lo > du_hi or db_lo > db_hi:
                    continue
                # Further tighten du_hi from (0,1): a - u_shift > 0 -> u_shift <= a - 1
                du_hi = min(du_hi, a - 1)
                # Tighten du_lo from (2,1): a + u_shift + 2*(pref[2] - min_c) > 0 -> u_shift >= 1 - a - 2*(pref[2]-min_c)
                du_lo = max(du_lo, 1 - a - 2 * int(pref[2] - min_c))
                # Same for db from (1,0) & (1,2):
                db_hi = min(db_hi, b - 1)
                db_lo = max(db_lo, 1 - b - 2 * int(pref[2] - min_c))
                if du_lo > du_hi or db_lo > db_hi:
                    continue

                base_grid = a * (u_g ** 2) + b * (b_g ** 2) + 2 * cross * u_g * b_g + c_lb_grid
                for du in range(int(du_lo), int(du_hi) + 1):
                    g1 = base_grid + du * u_g
                    for db in range(int(db_lo), int(db_hi) + 1):
                        # Fast corner check at (0,0) and (2,2)
                        if g1[0, 0] - db <= 0 or g1[2, 2] + db <= 0:
                            continue
                        bound = (g1 + db * b_g) * 4
                        bound[1, 1] = 10 ** 9
                        gap = int(bound.min())
                        if gap <= 0:
                            continue
                        h_u_max = max(abs(hu_const + du + r_min), abs(hu_const + du + r_max))
                        h_b_max = max(abs(hb_const + db + c_min), abs(hb_const + db + c_max))
                        mj = max(a, b, abs(cross), abs(L + cross), int(h_u_max), int(h_b_max))
                        rec = {
                            "key": f"a{a}_b{b}_g{cross}_u{du}_b{db}_x1",
                            "a": a, "b": b, "cross": cross, "u_shift": du, "b_shift": db,
                            "max_abs_coeff": int(mj), "gap_ising": gap,
                            "missing_u": int(bound[0, 1]), "missing_b": int(bound[1, 0]), "empty": int(bound[0, 0]),
                        }
                        if mj <= 127:
                            feasible.append(rec)
                        if best_cfg is None or (mj < best_cfg["max_abs_coeff"]) or (mj == best_cfg["max_abs_coeff"] and gap > best_cfg["gap_ising"]):
                            best_cfg = rec
    return feasible, best_cfg


def main():
    out_dir = V21_TRACK3_DIR
    manifest = _V21_ROOT / "handoff" / "v2" / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    raw08 = pool08.raw[pool08.legal]
    coords08 = pool08.coordinates()
    spins08 = to_spins(one_hot(coords08, pool08.legal.shape))
    ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
    raw_order = np.lexsort((ids08, raw08))
    true_top50 = set(ids08[raw_order[:50]])
    true_opt_id = int(ids08[raw08.argmin()])
    m, n = pool08.legal.shape

    print("=== SEARCH 1: Sparse multi-level (L>=2) int8 feasibility & min achievable max|J| ===")
    sparse_results = []
    min_j_by_L = []
    sparse_finalists = []
    for L in (1, 2, 3, 4, 5):
        top_k = 1 if L == 1 else 50
        cost = np.full(pool08.legal.shape, L, dtype=np.int64)
        if L == 1:
            cost[coords08[raw_order[0]]] = 0
        else:
            top_ids = raw_order[:top_k]
            cuts = np.quantile(raw08[top_ids[1:]], np.linspace(0, 1, L))
            for r_idx in top_ids:
                cost[coords08[r_idx]] = 0 if r_idx == raw_order[0] else min(int(np.searchsorted(cuts[1:-1], raw08[r_idx], side="right")) + 1, L)
        feas, best_cfg = check_level_bounds_fast(cost, pool08.legal, L, max_coeff_cap=600)
        print(f"  L={L} (top_k={top_k}): int8_feasible(<=127)={len(feas)}, min_maxJ_cfg={best_cfg}")
        min_j_by_L.append({"L": L, "top_k": top_k, "int8_feasible_count": len(feas), "min_maxJ_cfg": best_cfg})
        if feas:
            # Find max scaled gap inside 127!
            best_sc = max(feas, key=lambda r: ((127 // r["max_abs_coeff"]) * r["gap_ising"], -r["max_abs_coeff"]))
            sc = 127 // best_sc["max_abs_coeff"]
            pen_sc = Penalty(best_sc["a"], best_sc["b"], best_sc["cross"], best_sc["u_shift"], best_sc["b_shift"], sc)
            if L >= 2:
                sparse_finalists.append((f"v21_sparse_top{top_k}_L{L}_{pen_sc.key}", cost.copy(), pen_sc))
            feas.sort(key=lambda r: (-r["gap_ising"], r["max_abs_coeff"]))
            sparse_results.extend([{**r, "L": L, "top_k": top_k, "max_scaled_gap_in_127": best_sc["gap_ising"] * (127 // best_sc["max_abs_coeff"])} for r in feas[:3]])

    print("\n=== SEARCH 2: Strictly ORACLE-FREE int8 encodings with UNCONDITIONAL gap > 0 ===")
    free_summary = []
    free_matrices = []
    for v_cap in (0.010, 0.015, 0.020, 0.050, 0.100, 0.250):
        for L in (1, 2):
            cost = np.where(pool08.raw <= v_cap, 0, 1).astype(np.int64) if L == 1 else np.minimum(L, np.floor(L * pool08.raw / v_cap)).astype(np.int64)
            zero_cnt = int((cost == 0).sum())
            feas, _ = check_level_bounds_fast(cost, pool08.legal, L, max_coeff_cap=127)
            if not feas:
                print(f"  v_cap={v_cap:<5} L={L} zeros={zero_cnt:3d} -> NO int8 feasible matrix with unconditional gap>0!")
                continue
            # Pick max scaled gap
            best = max(feas, key=lambda r: ((127 // r["max_abs_coeff"]) * r["gap_ising"], -r["max_abs_coeff"]))
            sc = 127 // best["max_abs_coeff"]
            pen = Penalty(best["a"], best["b"], best["cross"], best["u_shift"], best["b_shift"], sc)
            _, _, _, _, mat_f = build_ising_from_cost(cost, pen)
            mat = mat_f.astype(np.int8)
            assert int8_matrix(mat)
            scores = -energy(mat.astype(np.int64), spins08.astype(np.int64))
            order = np.lexsort((ids08, scores))
            min_e = scores[order[0]]
            winners = ids08[scores == min_e]
            top50_ov = len(set(ids08[order[:50]]) & true_top50) / 50.0
            rho = float(spearmanr(raw08, scores).statistic) if len(np.unique(scores)) > 1 else 0.0
            row = {
                "v_cap": v_cap, "L": L, "zero_cnt": zero_cnt, "key": pen.key,
                "max_abs_coeff": int(np.max(np.abs(mat))), "gap_ising": best["gap_ising"] * sc,
                "missing_u": best["missing_u"] * sc, "missing_b": best["missing_b"] * sc, "empty": best["empty"] * sc,
                "same_unique_optimum": bool(len(winners) == 1 and int(winners[0]) == true_opt_id),
                "opt_ties": int(len(winners)),
                "best_v_in_minimizers": float(raw08[scores == min_e].min()),
                "worst_v_in_minimizers": float(raw08[scores == min_e].max()),
                "top50_overlap": top50_ov, "spearman_rho": rho,
            }
            free_summary.append(row)
            free_matrices.append((f"v21_oracle_free_vcap{v_cap}_L{L}_{pen.key}", cost, pen, row))
            print(f"  v_cap={v_cap:<5} L={L} zeros={zero_cnt:3d} | {pen.key:24s} max|J|={row['max_abs_coeff']:3d} gap={row['gap_ising']:2d} sameOpt={str(row['same_unique_optimum']):5s} ties={row['opt_ties']:3d} worstV={row['worst_v_in_minimizers']:.4f} t50={row['top50_overlap']:.2f} rho={row['spearman_rho']:.3f}")

    payload = {
        "min_maxJ_by_level_sparse_top50": min_j_by_L,
        "sparse_int8_feasible_top": sparse_results,
        "oracle_free_int8_unconditional_gap_candidates": free_summary,
    }
    (out_dir / "rank_fidelity_and_oracle_free_audit.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    cand_dir = out_dir / "candidates"
    cand_dir.mkdir(parents=True, exist_ok=True)
    cost_bin = np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64)
    finalists = [
        ("v2_gap16_a1_b6_g-3_u-1_b0_x2", cost_bin, Penalty(1, 6, -3, -1, 0, 2)),
        ("v21_gap32_a1_b9_g-4_u-1_b1_x4", cost_bin, Penalty(1, 9, -4, -1, 1, 4)),
        ("v21_gap24_a1_b9_g-4_u-1_b1_x3", cost_bin, Penalty(1, 9, -4, -1, 1, 3)),
        ("v21_gap16_a1_b9_g-4_u-1_b1_x2", cost_bin, Penalty(1, 9, -4, -1, 1, 2)),
        ("v21_gap32_a1_b9_g-4_u-1_b0_x4", cost_bin, Penalty(1, 9, -4, -1, 0, 4)),
    ]
    finalists.extend(sparse_finalists)
    for cname, cst, pen, _ in free_matrices:
        if any(tag in cname for tag in ("vcap0.01_", "vcap0.015_", "vcap0.02_L2", "vcap0.05_")):
            finalists.append((cname, cst, pen))

    uc, bc = np.ogrid[: m + 1, : n + 1]
    manifest_cands = []
    for cname, cst, pen in finalists:
        _, _, _, _, mat_f = build_ising_from_cost(cst, pen)
        assert int8_matrix(mat_f), f"Not int8 BEFORE cast (overflow detected!): {cname}"
        mat = mat_f.astype(np.int8)
        c_csv = cand_dir / f"{cname}.csv"
        np.savetxt(c_csv, mat, fmt="%d", delimiter=",")
        legal_e = -energy(mat.astype(np.int64), spins08.astype(np.int64))
        sorted_c = np.sort(cst[pool08.legal])
        pref = np.concatenate([[0], np.cumsum(sorted_c)])
        min_c = int(sorted_c[0])
        bound = (pen.counts(uc, bc) + 2 * (pref[np.minimum(uc * bc, len(sorted_c))] - min_c)) * (4 * pen.scale)
        bound[1, 1] = 10 ** 9
        manifest_cands.append({
            "name": cname, "penalty": pen.key, "csv_path": str(c_csv),
            "sha256": hashlib.sha256(c_csv.read_bytes()).hexdigest(),
            "min_coeff": int(mat.min()), "max_coeff": int(mat.max()), "max_abs_coeff": int(np.max(np.abs(mat))),
            "optimum_ising_energy": int(legal_e.min()), "global_illegal_gap_lb": int(bound.min()),
            "missing_u_gap": int(bound[0, 1]), "missing_b_gap": int(bound[1, 0]), "empty_gap": int(bound[0, 0]),
            "double_u_gap": int(bound[2, 1]), "double_b_gap": int(bound[1, 2]),
            "opt_ties": int((legal_e == legal_e.min()).sum()),
        })
    (cand_dir / "candidates_manifest.json").write_text(
        json.dumps(manifest_cands, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nExported {len(manifest_cands)} finalist matrices to {cand_dir}")


if __name__ == "__main__":
    main()
