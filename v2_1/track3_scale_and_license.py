"""Track 3 Part 4: Verify Kaiwu 209-spin license/SDK + test scale & sparse L=2/L=3 temperature sensitivity on SA."""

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

from q2.model import energy
from q2.precision import from_spins, int8_matrix
from q2.run import ANNEALING
from q3.model import load_pool
from v2_1 import V21_TRACK3_DIR
from v2_1.track3_quantum_audit import Penalty, build_ising_from_cost


def main():
    manifest = _V21_ROOT / "handoff" / "v2" / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    pool12 = load_pool("12", manifest_path=manifest)
    raw08 = pool08.raw[pool08.legal]
    coords08 = pool08.coordinates()
    ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
    raw_order = np.lexsort((ids08, raw08))
    opt_idx08 = coords08[int(raw08.argmin())]
    opt_idx12 = pool12.coordinates()[int(pool12.raw[pool12.legal].argmin())]

    # Verify Kaiwu 209-spin license cleanly (non-network, non-quota)
    kw.license.verify_license(209)
    print("Kaiwu verify_license(209): OK", flush=True)

    # Test 1: Scale sensitivity on oracle-free vcap=0.02 L=2 (a1_b9_g-5_u-1_b-1_x{1,2,3,5,10})
    cost_free = np.minimum(2, np.floor(2 * pool08.raw / 0.02)).astype(np.int64)
    # Test 2: Also check sparse L=2 with moderate max|J| (e.g. a3_b28_g-11_u1_b5 at x1, x2, x4) and sparse L=2 with low b? Wait: find best sparse L=2 with smallest b!
    cost_sp2 = np.full(pool08.legal.shape, 2, dtype=np.int64)
    top_ids = raw_order[:50]
    for r_idx in top_ids:
        cost_sp2[coords08[r_idx]] = 0 if r_idx == raw_order[0] else 1

    # Test 2: Also check sparse L=2 with lowest feasible b (from already-run Track 3 audit)
    test_cases = [
        ("v2_gap16_ref_x2", np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64), Penalty(1, 6, -3, -1, 0, 2)),
        ("v2_gap8_ref_x1", np.where(pool08.legal, np.ceil(pool08.scaled), 1).astype(np.int64), Penalty(1, 6, -3, -1, 0, 1)),
        ("free_v002_L2_x1", cost_free, Penalty(1, 9, -5, -1, -1, 1)),
        ("free_v002_L2_x2", cost_free, Penalty(1, 9, -5, -1, -1, 2)),
        ("free_v002_L2_x3", cost_free, Penalty(1, 9, -5, -1, -1, 3)),
        ("free_v002_L2_x5", cost_free, Penalty(1, 9, -5, -1, -1, 5)),
        ("free_v002_L2_x10", cost_free, Penalty(1, 9, -5, -1, -1, 10)),
        ("sparse_top50_L2_x1", cost_sp2, Penalty(3, 28, -11, 1, 5, 1)),
        ("sparse_top50_L2_x2", cost_sp2, Penalty(3, 28, -11, 1, 5, 2)),
        ("sparse_top50_L2_x4", cost_sp2, Penalty(3, 28, -11, 1, 5, 4)),
    ]

    # Benchmark 3 batches x 20 seeds = 60 runs (7,680 samples) each
    params = {**ANNEALING, "initial_temperature": 64.0, "cutoff_temperature": 0.008}
    rows = []
    for cname, cst, pen in test_cases:
        _, _, _, _, mat_f = build_ising_from_cost(cst, pen)
        assert int8_matrix(mat_f), f"Overflow before int8 cast: {cname}"
        mat = mat_f.astype(np.int8)
        sdk_ok = bool(np.array_equal(kw.preprocess.adjust_ising_matrix_precision(mat.copy(), bit_width=8), mat))
        leg08 = hit08 = t10leg = t10hit = tot = 0
        for s_off in range(60):
            worker = kw.classical.SimulatedAnnealingOptimizer(**params, rand_seed=20280001 + s_off)
            spins = np.asarray(worker.solve(mat.astype(float), negtail_flip=False, sort_solutions=False))
            e = -energy(mat.astype(np.int64), spins.astype(np.int64))
            bits = from_spins(spins)
            left, right = np.split(bits, [156], axis=1)
            ii, jj = left.argmax(axis=1), right.argmax(axis=1)
            oh = (left.sum(1) == 1) & (right.sum(1) == 1)
            l08 = oh & pool08.legal[ii, jj]
            h08 = l08 & (ii == opt_idx08[0]) & (jj == opt_idx08[1])
            rank = np.argsort(e, kind="stable")[:10]
            tot += len(e)
            leg08 += int(l08.sum())
            hit08 += int(h08.sum())
            t10leg += int(l08[rank].sum())
            t10hit += int(h08[rank].sum())
        rec = {
            "name": cname, "penalty": pen.key, "sdk_ok": sdk_ok, "max_abs_j": int(np.max(np.abs(mat))),
            "samples": tot, "legal_rate": leg08 / tot, "hits": hit08,
            "top10_legal_rate": t10leg / 600.0, "top10_hits": t10hit,
        }
        rows.append(rec)
        print(f"  {cname:24s} | maxJ={rec['max_abs_j']:3d} | leg={rec['legal_rate']:.3f} top10leg={rec['top10_legal_rate']:.3f} hits={rec['hits']:2d} (top10={rec['top10_hits']:2d})", flush=True)

    with (V21_TRACK3_DIR / "kaiwu_scale_sensitivity.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
