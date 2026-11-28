"""Track 3 Part 1: Exact Q3 208-var/209-spin audit, penalty search, and rank-fidelity encoding study (pure NumPy)."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q2.model import energy, one_hot
from q2.precision import from_spins, int8_matrix, ising_from_qubo, to_spins
from q3.model import load_pool
from v2_1 import V21_TRACK3_DIR


@dataclass(frozen=True)
class Penalty:
    a: int
    b: int
    cross: int
    u_shift: int
    b_shift: int
    scale: int = 1

    @property
    def key(self) -> str:
        return f"a{self.a}_b{self.b}_g{self.cross}_u{self.u_shift}_b{self.b_shift}_x{self.scale}"

    def counts(self, m, n):
        u, b = m - 1, n - 1
        return (
            self.a * (u ** 2)
            + self.b * (b ** 2)
            + 2 * self.cross * u * b
            + self.u_shift * u
            + self.b_shift * b
        )


def build_ising_from_cost(cost: np.ndarray, penalty: Penalty):
    """Build exact QUBO and scaled integer Ising matrix (8 * scale * J_qubo) for arbitrary integer cost >= 0."""
    m, n = cost.shape
    q = np.zeros((m + n, m + n), dtype=np.float64)
    q[:m, :m] = np.triu(np.full((m, m), float(penalty.a)), 1)
    q[m:, m:] = np.triu(np.full((n, n), float(penalty.b)), 1)
    q[:m, m:] = cost.astype(np.float64) + float(penalty.cross)
    q[np.arange(m), np.arange(m)] = (-penalty.a + penalty.u_shift) / 2.0 - penalty.cross
    q[np.arange(m, m + n), np.arange(m, m + n)] = (-penalty.b + penalty.b_shift) / 2.0 - penalty.cross
    offset = float(penalty.counts(0, 0)) / 2.0
    j_float, bias = ising_from_qubo(q)
    matrix_f = j_float * (8.0 * penalty.scale)
    return q, offset, j_float, bias, matrix_f


def audit_existing_v2_gap16(pool08, pool12, out_dir: Path):
    """Verify V2 baseline (gap=4) and gap=16 matrices, spectra, and SPQC/SA empirical failure patterns."""
    rows = []
    specs = [
        ("v2_baseline_gap4", Penalty(1, 8, -3, 0, 0, 1), V2_MATRIX_PATH := _V21_ROOT / "experiments/q3/pool_08/ising_hardware_int8.csv"),
        (
            "v2_followup_gap16",
            Penalty(1, 6, -3, -1, 0, 2),
            _V21_ROOT / "experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/pool_08/ising_hardware_int8.csv",
        ),
    ]
    cost08 = np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64)
    coords08 = pool08.coordinates()
    spins08 = to_spins(one_hot(coords08, pool08.legal.shape))
    raw08 = pool08.raw[pool08.legal]

    for name, pen, mat_path in specs:
        stored = np.loadtxt(mat_path, delimiter=",", dtype=np.int64)
        _, offset, _, bias, matrix_f = build_ising_from_cost(cost08, pen)
        np.testing.assert_array_equal(stored, matrix_f.astype(np.int64))
        legal_e = -energy(stored, spins08.astype(np.int64))
        m, n = cost08.shape
        uc, bc = np.ogrid[: m + 1, : n + 1]
        # Exact analytical minimum cost contribution from (m,n) active pairs assuming at most 1 zero-cost pair:
        bound = (pen.counts(uc, bc) + 2 * np.maximum(uc * bc - 1, 0)) * (4 * pen.scale)
        bound[1, 1] = int(bound.max()) + 1
        min_gap = int(bound.min())
        min_pos = tuple(map(int, np.unravel_index(bound.argmin(), bound.shape)))
        near_traps = []
        for ii in range(min(m + 1, 6)):
            for jj in range(min(n + 1, 6)):
                if (ii, jj) == (1, 1):
                    continue
                if int(bound[ii, jj]) <= min_gap + 16:
                    near_traps.append({"m": ii, "n": jj, "gap_ising": int(bound[ii, jj])})
        rows.append(
            {
                "config": name,
                "penalty": pen.key,
                "matrix_sha256": hashlib.sha256(mat_path.read_bytes()).hexdigest(),
                "min_coeff": int(stored.min()),
                "max_coeff": int(stored.max()),
                "max_abs_coeff": int(np.max(np.abs(stored))),
                "opt_ising_energy": int(legal_e.min()),
                "subopt_ising_energy": int(np.sort(np.unique(legal_e))[1]),
                "legal_opt_to_subopt_gap": int(np.sort(np.unique(legal_e))[1] - legal_e.min()),
                "global_illegal_gap_lb": min_gap,
                "lowest_illegal_occupancy": min_pos,
                "missing_u_gap_0_1": int(bound[0, 1]),
                "missing_b_gap_1_0": int(bound[1, 0]),
                "empty_gap_0_0": int(bound[0, 0]),
                "double_u_gap_2_1": int(bound[2, 1]),
                "double_b_gap_1_2": int(bound[1, 2]),
                "near_traps_m_n_le_5": near_traps,
            }
        )

    # Inspect actual empirical SA raw_validation.npz occupancy breakdown for gap=16 vs baseline
    sa_occ_rows = []
    for key in ("a1_b8_g-3_u0_b0_x1", "a1_b6_g-3_u-1_b0_x2", "a1_b4_g-2_u-1_b-1_x1"):
        cand_dir = _V21_ROOT / "experiments/q3/hardware_followup" / key
        mat = np.loadtxt(cand_dir / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
        npz = np.load(cand_dir / "raw_validation.npz", allow_pickle=False)
        spins = npz["spins"].reshape(-1, npz["spins"].shape[-1])
        bits = from_spins(spins)
        left, right = np.split(bits, [156], axis=1)
        m_cnt = left.sum(axis=1)
        n_cnt = right.sum(axis=1)
        e_all = -energy(mat, spins.astype(np.int64))
        e_min = int(e_all.min())
        # Top-20 lowest energy samples across all 60*128=7680
        near = e_all <= e_min + 32
        occ_counts = {}
        for mm, nn, ee in zip(m_cnt[near], n_cnt[near], e_all[near]):
            tag = f"({int(mm)},{int(nn)})@{int(ee - e_min)}"
            occ_counts[tag] = occ_counts.get(tag, 0) + 1
        sa_occ_rows.append(
            {
                "config": key,
                "total_samples": int(len(e_all)),
                "opt_energy": e_min,
                "count_within_32_of_opt": int(near.sum()),
                "occupancy_offset_hist": dict(sorted(occ_counts.items(), key=lambda kv: -kv[1])[:12]),
            }
        )

    payload = {"matrix_audit": rows, "sa_low_energy_occupancy_audit": sa_occ_rows}
    (out_dir / "existing_gap16_deep_audit.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return payload


def search_extended_penalties(pool08, out_dir: Path):
    """Exhaustively search integer penalty parameters (beyond A=1, DU=-1) within int8 bounds."""
    cost08 = np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64)
    m, n = cost08.shape
    uc, bc = np.ogrid[: m + 1, : n + 1]
    pair_term = 2 * np.maximum(uc * bc - 1, 0)

    # Analytical speedup: compute J extrema cleanly from structure of cost08 (all 0 except one cell = 1 cell)
    # Wait: cost08 has ONE 0 at (i*, j*), all other m*n - 1 cells = 1!
    # So we can construct J once for base and evaluate directly in microseconds, wait: vectorized check is ~5ms per candidate,
    # Wait: precomputing algebraically is EXACT and 1000x faster!
    opt_i, opt_j = np.argwhere(cost08 == 0)[0]
    results = []

    # Algebraic formula for min/max of integer scaled matrix M = 8 * scale * J:
    # Off-diagonal Q: Q_uu = a, Q_bb = b, Q_ub = cost + cross
    # Diagonal Q_ii = (-a + u_shift)/2 - cross, Q_jj = (-b + b_shift)/2 - cross
    # In J_qubo * 8 * scale:
    #   M_uu = -a * scale   (for u != u')
    #   M_bb = -b * scale   (for b != b')
    #   M_ub = -(cost_ub + cross) * scale   -> either -cross*scale (at opt) or -(1+cross)*scale
    #   M_u,ref = -scale * ( (-a + u_shift) + 0.5*( (m-1)*a + sum_j(cost_uj + cross) ) )
    #           = -scale * ( (m/2 - 1.5)*a + 0.5*u_shift + 0.5*(n-2)*cross + 0.5*(n - is_opt_row) )
    #   Wait: let's double check with n_u = 156, n_b = 52!
    for a in range(1, 5):
        for b in range(1, 17):
            for cross in range(-8, 1):
                for u_shift in range(-6, 5):
                    for b_shift in range(-6, 5):
                        for scale in range(1, 5):
                            pen = Penalty(a, b, cross, u_shift, b_shift, scale)
                            bound = (pen.counts(uc, bc) + pair_term) * (4 * scale)
                            bound[1, 1] = 10 ** 9
                            min_gap = int(bound.min())
                            if min_gap < 16:
                                continue
                            # Check max off-diag couplings first
                            m_uu = abs(a * scale)
                            m_bb = abs(b * scale)
                            m_ub = max(abs(cross * scale), abs((1 + cross) * scale))
                            if max(m_uu, m_bb, m_ub) > 127:
                                continue
                            # Check reference spin field exact values (half-integer check too!)
                            # q_diag_u = (-a + u_shift)/2 - cross
                            # inc_u = (m-1)*a + (n - delta_u)*1 + n*cross
                            # field_u = q_diag_u/2 + inc_u/4
                            # M_u_ref = -(field_u/2) * 8 * scale = -scale * (2*q_diag_u + inc_u)
                            #         = -scale * ( (-a + u_shift - 2*cross) + (m-1)*a + n*(1+cross) - delta_u )
                            h_u_nonopt = -scale * ((-a + u_shift - 2 * cross) + (m - 1) * a + n * (1 + cross))
                            h_u_opt = h_u_nonopt + scale
                            h_b_nonopt = -scale * ((-b + b_shift - 2 * cross) + (n - 1) * b + m * (1 + cross))
                            h_b_opt = h_b_nonopt + scale
                            max_abs = max(
                                m_uu,
                                m_bb,
                                m_ub,
                                abs(h_u_nonopt),
                                abs(h_u_opt),
                                abs(h_b_nonopt),
                                abs(h_b_opt),
                            )
                            if max_abs > 127:
                                continue
                            results.append(
                                {
                                    "key": pen.key,
                                    "a": a,
                                    "b": b,
                                    "cross": cross,
                                    "u_shift": u_shift,
                                    "b_shift": b_shift,
                                    "scale": scale,
                                    "max_abs_coeff": int(max_abs),
                                    "illegal_gap_lb": min_gap,
                                    "missing_u_0_1": int(bound[0, 1]),
                                    "missing_b_1_0": int(bound[1, 0]),
                                    "empty_0_0": int(bound[0, 0]),
                                    "double_u_2_1": int(bound[2, 1]),
                                    "double_b_1_2": int(bound[1, 2]),
                                    "gap_over_maxJ": float(min_gap / max_abs),
                                }
                            )

    # Cross-check top candidates explicitly via build_ising_from_cost!
    results.sort(key=lambda r: (-r["illegal_gap_lb"], -min(r["missing_u_0_1"], r["missing_b_1_0"], r["empty_0_0"]), r["max_abs_coeff"]))
    verified = []
    for r in results[:30]:
        pen = Penalty(r["a"], r["b"], r["cross"], r["u_shift"], r["b_shift"], r["scale"])
        _, _, _, _, mat_f = build_ising_from_cost(cost08, pen)
        assert int8_matrix(mat_f), f"Algebraic check mismatch for {pen.key}"
        assert int(np.max(np.abs(mat_f))) == r["max_abs_coeff"]
        verified.append(r)

    csv_path = out_dir / "penalty_search_gap_ge_16.csv"
    if results:
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            w.writeheader()
            w.writerows(results[:200])
    return {"total_feasible_gap_ge_16": len(results), "max_achievable_gap": max((r["illegal_gap_lb"] for r in results), default=0), "top_verified": verified[:15]}


def analyze_rank_fidelity_encodings(pool08, pool12, out_dir: Path):
    """Test oracle-known multi-level encodings vs strictly oracle-free int8 encodings."""
    from scipy.stats import spearmanr

    raw08 = pool08.raw[pool08.legal]
    coords08 = pool08.coordinates()
    spins08 = to_spins(one_hot(coords08, pool08.legal.shape))
    ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
    m, n = pool08.legal.shape
    raw_order = np.lexsort((ids08, raw08))
    true_top10 = set(ids08[raw_order[:10]])
    true_top25 = set(ids08[raw_order[:25]])
    true_top50 = set(ids08[raw_order[:50]])
    true_opt_id = int(ids08[raw08.argmin()])

    def eval_matrix(name, category, uses_oracle, mat, note):
        is_int8 = int8_matrix(mat)
        scores = -energy(mat.astype(np.int64), spins08.astype(np.int64)) if is_int8 else -energy(mat, spins08.astype(np.float64))
        order = np.lexsort((ids08, scores))
        min_e = scores[order[0]]
        winners = ids08[scores == min_e]
        same_opt = (len(winners) == 1) and (int(winners[0]) == true_opt_id)
        # Check empty, missing-u, missing-b, double-u, double-b probes (exact 1-away & 0 probes)
        probes = [np.zeros(m + n, dtype=np.int8), *np.eye(m + n, dtype=np.int8)]
        # sample double-u & double-b probes efficiently
        for s_off, s_len in ((0, m), (m, n)):
            i1, i2 = np.triu_indices(s_len, 1)
            # check up to all pairs via vectorized matmul if needed; exact: 156*155/2 = 12090 + 52*51/2 = 1326
            blk = np.zeros((len(i1), m + n), dtype=np.int8)
            blk[np.arange(len(i1)), s_off + i1] = 1
            blk[np.arange(len(i1)), s_off + i2] = 1
            probes.append(blk)
        probe_arr = np.vstack([p if p.ndim == 2 else p[None, :] for p in [np.array(probes[0]), np.array(probes[1:m+n+1]), probes[-2], probes[-1]]])
        # Also include (1,2) & (2,1) structured near-valid probes around optimum!
        opt_coord = pool08.coordinates()[int(raw08.argmin())]
        near_p = []
        # (u_opt + u_j, b_opt)
        for u2 in range(m):
            if u2 != opt_coord[0]:
                v = np.zeros(m + n, dtype=np.int8)
                v[opt_coord[0]] = 1
                v[u2] = 1
                v[m + opt_coord[1]] = 1
                near_p.append(v)
        for b2 in range(n):
            if b2 != opt_coord[1]:
                v = np.zeros(m + n, dtype=np.int8)
                v[opt_coord[0]] = 1
                v[m + opt_coord[1]] = 1
                v[m + b2] = 1
                near_p.append(v)
        # Also (0, 1) with any b_j (already in eye(m+n)), (1, 0) with any u_i (already in eye(m+n))
        probe_arr = np.vstack([probe_arr, np.array(near_p, dtype=np.int8)])
        inv_e = -energy(mat.astype(np.float64), to_spins(probe_arr).astype(np.float64))
        min_inv = float(inv_e.min())

        top10_ov = len(set(ids08[order[:10]]) & true_top10) / 10.0
        top25_ov = len(set(ids08[order[:25]]) & true_top25) / 25.0
        top50_ov = len(set(ids08[order[:50]]) & true_top50) / 50.0
        rho = float(spearmanr(raw08, scores).statistic) if len(np.unique(scores)) > 1 else 0.0
        return {
            "name": name,
            "category": category,
            "uses_oracle": uses_oracle,
            "int8_valid": bool(is_int8),
            "min_coeff": float(mat.min()),
            "max_coeff": float(mat.max()),
            "max_abs_coeff": float(np.max(np.abs(mat))),
            "distinct_legal_energies": int(len(np.unique(scores))),
            "same_unique_optimum": bool(same_opt),
            "opt_ties_count": int(len(winners)),
            "best_v_in_minimizers": float(raw08[scores == min_e].min()),
            "worst_v_in_minimizers": float(raw08[scores == min_e].max()),
            "legal_min_e": float(min_e),
            "probed_invalid_min_e": min_inv,
            "probed_illegal_minus_legal_gap": float(min_inv - min_e),
            "spearman_rho": rho,
            "top10_overlap": top10_ov,
            "top25_overlap": top25_ov,
            "top50_overlap": top50_ov,
            "note": note,
        }

    records = []
    # 1. Existing Oracle-Known V2 baselines
    for name, pen in [("v2_base_ceil1_gap4", Penalty(1, 8, -3, 0, 0, 1)), ("v2_followup_ceil1_gap16", Penalty(1, 6, -3, -1, 0, 2))]:
        cost = np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64)
        _, _, _, _, mat = build_ising_from_cost(cost, pen)
        records.append(eval_matrix(name, "oracle_known_binary", True, mat.astype(np.int8), "ceil=0 only at known opt, 1 elsewhere"))

    # 2. Category A: Oracle-Known Saturated Tail Multi-Level Encodings (c_ij = L on high-V tail, 0..L on Top-K promising cells!)
    # Crucial algebraic insight: if tail cells all have cost L, then shifting Q by c - L -> mostly 0 in coupling sum except K sparse cells!
    # Wait: let's check both uniform scale penalties with sparse low-V deviations below saturation L!
    # Notice: if c_ij in {0..L} and at most K cells < L, then penalty only needs (m,n) illegal gap > 0 when c_ij >= 0!
    sorted_raw = np.sort(raw08)
    for top_k, levels, pen in [
        (50, 2, Penalty(1, 6, -3, -1, 0, 1)),
        (50, 3, Penalty(1, 6, -3, -1, 0, 1)),
        (100, 3, Penalty(1, 6, -3, -1, 0, 1)),
        (100, 4, Penalty(1, 6, -3, -1, 0, 1)),
        (150, 4, Penalty(1, 6, -3, -1, 0, 1)),
        (50, 3, Penalty(1, 6, -3, -1, 0, 2)),
        (30, 4, Penalty(1, 8, -4, -1, 1, 1)),
    ]:
        # Quantile thresholds strictly separating opt (0) from top-K buckets (1..levels-1) and tail (=levels)
        cost = np.full(pool08.legal.shape, levels, dtype=np.int64)
        # Partition top_k[1:] evenly into levels-1 levels + keep 0 strictly at optimum!
        top_ids = raw_order[:top_k]
        cuts = np.quantile(raw08[top_ids[1:]], np.linspace(0, 1, levels))
        for r_idx in top_ids:
            ij = coords08[r_idx]
            if r_idx == raw_order[0]:
                cost[ij] = 0
            else:
                lv = int(np.searchsorted(cuts[1:-1], raw08[r_idx], side="right")) + 1
                cost[ij] = min(lv, levels)
        _, _, _, _, mat_f = build_ising_from_cost(cost, pen)
        rec = eval_matrix(
            f"oracle_sparse_top{top_k}_L{levels}_{pen.key}",
            "oracle_known_multilevel_sparse",
            True,
            np.rint(mat_f).astype(np.int64) if np.max(np.abs(mat_f)) > 127 else mat_f.astype(np.int8),
            f"0 at opt, 1..{levels-1} inside top-{top_k}, saturated={levels} elsewhere",
        )
        # Compute exact certified lower bound across ALL 8321 (m,n) counts!
        # Since at most 1 cell is 0 and (top_k - 1) cells are in [1..L-1] (actually >=1), ANY pair other than opt has cost >= 1!
        # Wait: because all non-opt cells still have cost >= 1, the bound formula (counts + 2*max(mn-1,0))*(4*scale) STILL holds!!
        uc, bc = np.ogrid[: m + 1, : n + 1]
        bound = (pen.counts(uc, bc) + 2 * np.maximum(uc * bc - 1, 0)) * (4 * pen.scale)
        bound[1, 1] = 10 ** 9
        rec["exact_all_occupancy_gap_lb"] = int(bound.min())
        records.append(rec)

    # 3. Category B: Truly ORACLE-FREE encodings (ZERO knowledge of min(V_hat) or pool optimum!)
    # 3a: direct_int8 & penalty sweeps with raw scaled V_hat
    from q2.model import make_qubo
    for lam in (1.01, 1.5, 2.0, 4.0, 8.0):
        q, _ = make_qubo(pool08.scaled, lam)
        jf, _ = ising_from_qubo(q)
        sc = 127.0 / float(np.max(np.abs(jf)))
        mat = np.rint(jf * sc)
        records.append(eval_matrix(f"oracle_free_direct_lam{lam}", "oracle_free_direct", False, mat, f"linear V_hat, lam={lam}, scale={sc:.4f}"))

    # 3b: Oracle-free monotonic log1p(beta * V_raw) (no min subtraction!) scaled by global max or fixed cap
    for beta in (9.0, 99.0):
        c_log = np.ones_like(pool08.raw)
        c_log[pool08.legal] = np.log1p(beta * pool08.raw[pool08.legal]) / np.log1p(beta * float(raw08.max()))
        for lam in (2.0, 4.0):
            q, _ = make_qubo(c_log, lam)
            jf, _ = ising_from_qubo(q)
            sc = 127.0 / float(np.max(np.abs(jf)))
            mat = np.rint(jf * sc)
            records.append(eval_matrix(f"oracle_free_log1p_b{int(beta)}_lam{lam}", "oracle_free_monotonic", False, mat, f"log1p({int(beta)}*V_raw) normalized by max only"))

    # 3c: Oracle-free FIXED-THRESHOLD Saturated Integer Quantization!
    # Does NOT subtract V_min! Just defines fixed V_hat brackets e.g. V_cap in {0.02, 0.05, 0.10, 0.25, 0.50, 1.0, 2.0, 5.0}
    # c_ij = min(L, floor(L * V_hat / V_cap))  (or round/ceil brackets)
    for v_cap, levels, mode_fn_name, pen in [
        (0.05, 1, "ceil_cut", Penalty(1, 6, -3, -1, 0, 2)),
        (0.10, 1, "ceil_cut", Penalty(1, 6, -3, -1, 0, 2)),
        (0.25, 2, "floor_cap", Penalty(1, 6, -3, -1, 0, 1)),
        (0.50, 2, "floor_cap", Penalty(1, 6, -3, -1, 0, 1)),
        (0.50, 3, "floor_cap", Penalty(1, 6, -3, -1, 0, 1)),
        (1.00, 3, "floor_cap", Penalty(1, 6, -3, -1, 0, 1)),
        (1.00, 4, "floor_cap", Penalty(1, 6, -3, -1, 0, 1)),
        (2.00, 4, "floor_cap", Penalty(1, 6, -3, -1, 0, 1)),
        (0.25, 3, "floor_cap", Penalty(1, 8, -4, -1, 1, 1)),
    ]:
        if mode_fn_name == "ceil_cut":
            # Binary split at fixed physical threshold V_cap (NO V_min!): V<=v_cap -> 0, else 1
            cost = np.where(pool08.raw <= v_cap, 0, 1).astype(np.int64)
        else:
            # Uniform integer buckets in [0, v_cap]: bin k = min(L, floor(L * V_hat / v_cap))
            cost = np.minimum(levels, np.floor(levels * pool08.raw / v_cap)).astype(np.int64)
        _, _, _, _, mat_f = build_ising_from_cost(cost, pen)
        max_c = float(np.max(np.abs(mat_f)))
        rec = eval_matrix(
            f"oracle_free_vcap{v_cap}_L{levels}_{mode_fn_name}_{pen.key}",
            "oracle_free_fixed_cap",
            False,
            mat_f.astype(np.int8) if max_c <= 127 else np.rint(mat_f).astype(np.int64),
            f"Fixed V_hat threshold v_cap={v_cap} without knowing V_min!",
        )
        # Count how many cells landed in c==0 (important: bound formula uses zero_count k!)
        zero_cnt = int((cost == 0).sum())
        rec["zero_cost_cells"] = zero_cnt
        uc, bc = np.ogrid[: m + 1, : n + 1]
        # General exact bound when zero_cnt cells can have cost 0: min cost in (m,n) cells is max(0, m*n - zero_cnt)
        bound = (pen.counts(uc, bc) + 2 * np.maximum(uc * bc - zero_cnt, 0)) * (4 * pen.scale)
        bound[1, 1] = 10 ** 9
        rec["exact_all_occupancy_gap_lb"] = int(bound.min())
        records.append(rec)

    csv_path = out_dir / "rank_fidelity_comparison.csv"
    all_keys = list(dict.fromkeys(k for r in records for k in r.keys()))
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=all_keys)
        w.writeheader()
        for r in records:
            w.writerow(r)
    return records


def main():
    out_dir = V21_TRACK3_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = _V21_ROOT / "handoff" / "v2" / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    pool12 = load_pool("12", manifest_path=manifest)

    print("1. Auditing existing V2 gap=4 and gap=16 matrices & spectra...")
    audit = audit_existing_v2_gap16(pool08, pool12, out_dir)
    for row in audit["matrix_audit"]:
        print(f"  {row['config']}: max|J|={row['max_abs_coeff']}, gap={row['global_illegal_gap_lb']} @ {row['lowest_illegal_occupancy']}, u_gap={row['missing_u_gap_0_1']}, b_gap={row['missing_b_gap_1_0']}")
    for row in audit["sa_low_energy_occupancy_audit"]:
        print(f"  SA {row['config']}: within32={row['count_within_32_of_opt']}, top_occ={list(row['occupancy_offset_hist'].items())[:5]}")

    print("\n2. Exhaustive penalty search (gap >= 16, max|J| <= 127)...")
    psearch = search_extended_penalties(pool08, out_dir)
    print(f"  Total feasible configs (gap>=16): {psearch['total_feasible_gap_ge_16']}, max_gap={psearch['max_achievable_gap']}")
    for row in psearch["top_verified"][:8]:
        print(f"    {row['key']}: gap={row['illegal_gap_lb']}, max|J|={row['max_abs_coeff']}, u={row['missing_u_0_1']}, b={row['missing_b_1_0']}, empty={row['empty_0_0']}, 2u={row['double_u_2_1']}, 2b={row['double_b_1_2']}")

    print("\n3. Analyzing rank-fidelity vs oracle-free integer encodings...")
    rf = analyze_rank_fidelity_encodings(pool08, pool12, out_dir)
    for r in rf:
        print(
            f"  {r['name']:42s} | int8={str(r['int8_valid']):5s} maxJ={r['max_abs_coeff']:6.1f} "
            f"distinctE={r['distinct_legal_energies']:4d} sameOpt={str(r['same_unique_optimum']):5s} "
            f"ties={r['opt_ties_count']:4d} rho={r['spearman_rho']:.3f} t50={r['top50_overlap']:.2f} "
            f"probeGap={r['probed_illegal_minus_legal_gap']:.1f}"
        )


if __name__ == "__main__":
    main()
