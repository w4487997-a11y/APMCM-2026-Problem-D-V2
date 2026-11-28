"""Track 3 Part 3: Kaiwu SDK preflight + multi-batch local SimulatedAnnealingOptimizer benchmark (NO paid SPQC jobs)."""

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


def main():
    cand_dir = V21_TRACK3_DIR / "candidates"
    cands = json.loads((cand_dir / "candidates_manifest.json").read_text(encoding="utf-8"))
    manifest = _V21_ROOT / "handoff" / "v2" / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    pool12 = load_pool("12", manifest_path=manifest)
    raw08 = pool08.raw[pool08.legal]
    opt_idx08 = pool08.coordinates()[int(raw08.argmin())]
    raw12 = pool12.raw[pool12.legal]
    opt_idx12 = pool12.coordinates()[int(raw12.argmin())]

    # 5 independent batches x 20 seeds each = 100 SA runs (12,800 samples) per candidate matrix!
    N_BATCHES = 5
    SEEDS_PER_BATCH = 20
    BASE_SEED = 20271001
    params = {**ANNEALING, "initial_temperature": 64.0, "cutoff_temperature": 0.008}

    overall_rows = []
    batch_rows = []

    for c in cands:
        name = c["name"]
        mat = np.loadtxt(c["csv_path"], delimiter=",", dtype=np.int64)
        # Official Kaiwu 8-bit precheck
        sdk_adj = np.asarray(kw.preprocess.adjust_ising_matrix_precision(mat.copy(), bit_width=8))
        sdk_precheck_pass = bool(int8_matrix(mat) and np.array_equal(sdk_adj, mat))
        opt_e = float(c["optimum_ising_energy"])

        b_leg08, b_hit08, b_t10leg08, b_t10hit08, b_leg12, b_hit12 = [], [], [], [], [], []
        for b_idx in range(N_BATCHES):
            leg08 = hit08 = t10leg08 = t10hit08 = leg12 = hit12 = tot = 0
            for s_off in range(SEEDS_PER_BATCH):
                seed = BASE_SEED + b_idx * 100 + s_off
                worker = kw.classical.SimulatedAnnealingOptimizer(**params, rand_seed=seed)
                spins = np.asarray(worker.solve(mat.astype(float), negtail_flip=False, sort_solutions=False))
                e = -energy(mat, spins.astype(np.int64))
                sdk_e = np.asarray(worker.get_hamiltonian()).reshape(-1)
                np.testing.assert_array_equal(e, sdk_e)

                bits = from_spins(spins)
                left, right = np.split(bits, [156], axis=1)
                ii, jj = left.argmax(axis=1), right.argmax(axis=1)
                one_hot_ok = (left.sum(1) == 1) & (right.sum(1) == 1)
                l08 = one_hot_ok & pool08.legal[ii, jj]
                h08 = l08 & (ii == opt_idx08[0]) & (jj == opt_idx08[1])
                l12 = one_hot_ok & pool12.legal[ii, jj]
                h12 = l12 & (ii == opt_idx12[0]) & (jj == opt_idx12[1])

                rank = np.argsort(e, kind="stable")[:10]
                tot += len(e)
                leg08 += int(l08.sum())
                hit08 += int(h08.sum())
                t10leg08 += int(l08[rank].sum())
                t10hit08 += int(h08[rank].sum())
                leg12 += int(l12.sum())
                hit12 += int(h12.sum())

            b_leg08.append(leg08 / tot)
            b_hit08.append(hit08)
            b_t10leg08.append(t10leg08 / (10 * SEEDS_PER_BATCH))
            b_t10hit08.append(t10hit08)
            b_leg12.append(leg12 / tot)
            b_hit12.append(hit12)
            batch_rows.append({
                "name": name, "batch": b_idx + 1, "samples": tot,
                "pool08_legal": leg08, "pool08_legal_rate": leg08 / tot, "pool08_hits": hit08,
                "pool08_top10_legal_rate": t10leg08 / (10 * SEEDS_PER_BATCH), "pool08_top10_hits": t10hit08,
                "pool12_legal": leg12, "pool12_legal_rate": leg12 / tot, "pool12_hits": hit12,
            })

        rec = {
            "name": name,
            "penalty": c["penalty"],
            "sdk_precheck_pass": sdk_precheck_pass,
            "max_abs_coeff": c["max_abs_coeff"],
            "gap_lb": c["global_illegal_gap_lb"],
            "missing_u_gap": c["missing_u_gap"],
            "missing_b_gap": c["missing_b_gap"],
            "empty_gap": c["empty_gap"],
            "opt_ties": c["opt_ties"],
            "total_samples": N_BATCHES * SEEDS_PER_BATCH * params["size_limit"],
            "p08_legal_rate_mean": float(np.mean(b_leg08)),
            "p08_legal_rate_std": float(np.std(b_leg08, ddof=1)),
            "p08_total_hits": int(sum(b_hit08)),
            "p08_hits_per_batch_mean": float(np.mean(b_hit08)),
            "p08_hits_batches_nonzero": int(sum(x > 0 for x in b_hit08)),
            "p08_top10_legal_rate_mean": float(np.mean(b_t10leg08)),
            "p08_top10_legal_rate_std": float(np.std(b_t10leg08, ddof=1)),
            "p12_legal_rate_mean": float(np.mean(b_leg12)),
            "p12_total_hits": int(sum(b_hit12)),
        }
        overall_rows.append(rec)
        print(
            f"  {name:34s} | sdk={sdk_precheck_pass} gap={c['global_illegal_gap_lb']:2d} maxJ={c['max_abs_coeff']:3d} "
            f"| leg={rec['p08_legal_rate_mean']:.3f}±{rec['p08_legal_rate_std']:.3f} "
            f"top10leg={rec['p08_top10_legal_rate_mean']:.3f}±{rec['p08_top10_legal_rate_std']:.3f} "
            f"hits={rec['p08_total_hits']} ({rec['p08_hits_batches_nonzero']}/5 batches) "
            f"| p12_leg={rec['p12_legal_rate_mean']:.3f} p12_hits={rec['p12_total_hits']}"
        )

    with (V21_TRACK3_DIR / "kaiwu_sa_multibatch_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(overall_rows[0].keys()))
        w.writeheader()
        w.writerows(overall_rows)
    with (V21_TRACK3_DIR / "kaiwu_sa_multibatch_batches.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(batch_rows[0].keys()))
        w.writeheader()
        w.writerows(batch_rows)


if __name__ == "__main__":
    main()
