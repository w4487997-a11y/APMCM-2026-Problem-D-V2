"""Quick Track 3 diagnostic: why did gap=32 (a1_b9_g-4) fail SA while gap=16/20 (L3) & free_v002 succeeded?"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import kaiwu as kw
import numpy as np

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q2.model import energy
from q2.precision import from_spins
from q2.run import ANNEALING
from q3.model import load_pool
from v2_1 import V21_TRACK3_DIR


def main():
    cand_dir = V21_TRACK3_DIR / "candidates"
    cands = {c["name"]: c for c in json.loads((cand_dir / "candidates_manifest.json").read_text(encoding="utf-8"))}
    params = {**ANNEALING, "initial_temperature": 64.0, "cutoff_temperature": 0.008}
    targets = [
        "v21_gap32_a1_b9_g-4_u-1_b1_x4",
        "v21_gap16_a1_b4_g-2_u-1_b-1_x2",
        "v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1",
        "v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10",
    ]
    out = {}
    for name in targets:
        c = cands[name]
        mat = np.loadtxt(c["csv_path"], delimiter=",", dtype=np.int64)
        opt_e = int(c["optimum_ising_energy"])
        occ = Counter()
        for s in range(10):
            w = kw.classical.SimulatedAnnealingOptimizer(**params, rand_seed=20271001 + s)
            sp = np.asarray(w.solve(mat.astype(float), negtail_flip=False, sort_solutions=False))
            e = -energy(mat, sp.astype(np.int64))
            bits = from_spins(sp)
            u_cnt = bits[:, :156].sum(axis=1)
            b_cnt = bits[:, 156:].sum(axis=1)
            for uc, bc, ev in zip(u_cnt, b_cnt, e):
                occ[f"({int(uc)},{int(bc)})@{int(ev - opt_e)}"] += 1
        out[name] = occ.most_common(8)
        print(f"{name}: top_occ={out[name]}")
    (V21_TRACK3_DIR / "sa_failure_occupancy_diag.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
