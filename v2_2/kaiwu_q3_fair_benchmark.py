"""Stage 3 Kaiwu Fixed-Budget Fair Benchmark Runner (Pool 08 threshold sensitivity and oracle-informed mask-isolated Pool 12 local SA)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from time import perf_counter

import kaiwu as kw
import numpy as np

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from q2.model import energy
from q2.precision import from_spins, int8_matrix
from q2.run import ANNEALING
from q3.model import load_pool
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def main():
    kw.license.verify_license(209)
    bench_dir = EXP_V22_DIR / "q3_prelocked_benchmark"
    meta = json.loads((bench_dir / "configs_meta.json").read_text(encoding="utf-8"))

    manifest = HANDOFF_V2_DIR / "manifest.json"
    pool08 = load_pool("08", manifest_path=manifest)
    pool12 = load_pool("12", manifest_path=manifest)

    runs = 30
    seed_start = 20281101
    rows = []

    for cname, cfg in meta.items():
        pool = pool08 if cfg["pool"] == "08" else pool12
        n_u = len(pool.ax)
        raw_opt = float(pool.raw[pool.legal].min())

        t_load0 = perf_counter()
        cfg_path = Path(cfg["path"])
        if not cfg_path.is_absolute():
            cfg_path = V22_ROOT / cfg_path
        if cfg["type"] == "npz":
            mat = np.load(cfg_path)["J"].astype(np.float64)
            int64_ok, int8_ok = False, False
        else:
            mat_i = np.loadtxt(cfg_path, delimiter=",", dtype=np.int64)
            assert int8_matrix(mat_i)
            mat = mat_i.astype(np.float64)
            r64 = kw.preprocess.adjust_ising_matrix_precision(mat_i, bit_width=8)
            int64_ok = bool(np.array_equal(r64[0] if isinstance(r64, tuple) else r64, mat_i))
            try:
                r8 = kw.preprocess.adjust_ising_matrix_precision(mat_i.astype(np.int8), bit_width=8)
                int8_ok = bool(np.array_equal(r8[0] if isinstance(r8, tuple) else r8, mat_i.astype(np.int8)))
            except Exception:
                int8_ok = False
        precheck_s = perf_counter() - t_load0

        # Scale temperature identically wrt nominal base schedule (T_init=64*scale, T_cut=0.008*scale)
        # Note: for float_joint_qubo scale=1.0, for direct_int8_linear max|J|=127 -> use matrix adaptive scale vs unit schedule:
        scale = float(cfg["scale"])
        params = {
            **ANNEALING,
            "initial_temperature": ANNEALING["initial_temperature"] * scale,
            "cutoff_temperature": ANNEALING["cutoff_temperature"] * scale,
        }

        nominal_samples = runs * 128
        returned_samples = 0
        dedup_unique_samples = 0
        legal_returned = 0
        hits_returned = 0
        runs_with_hit = 0
        best_regrets = []
        solve_s_total = 0.0
        decode_s_total = 0.0
        seen_spins = set()

        for s in range(seed_start, seed_start + runs):
            opt = kw.classical.SimulatedAnnealingOptimizer(**params, rand_seed=s)
            ts0 = perf_counter()
            spins = np.asarray(opt.solve(mat, negtail_flip=False, sort_solutions=False))
            solve_s_total += perf_counter() - ts0

            td0 = perf_counter()
            bits = from_spins(spins)
            u_cnt = bits[:, :n_u].sum(1)
            b_cnt = bits[:, n_u:].sum(1)
            returned_samples += len(spins)
            run_hits = 0
            run_best_v = []
            for idx in range(len(spins)):
                seen_spins.add(spins[idx].tobytes())
                if u_cnt[idx] == 1 and b_cnt[idx] == 1:
                    cell = (int(bits[idx, :n_u].argmax()), int(bits[idx, n_u:].argmax()))
                    cand = pool.cells.get(cell)
                    if cand is not None:
                        legal_returned += 1
                        v_val = float(cand["V_hat"])
                        run_best_v.append(v_val)
                        if int(cand["id"]) == 13153:
                            hits_returned += 1
                            run_hits += 1
            if run_hits > 0:
                runs_with_hit += 1
            if run_best_v:
                best_regrets.append(min(run_best_v) - raw_opt)
            decode_s_total += perf_counter() - td0

        dedup_unique_samples = len(seen_spins)
        row = {
            "config": cname,
            "pool": cfg["pool"],
            "temp_scale": scale,
            "runs": runs,
            "nominal_budget_samples": nominal_samples,
            "returned_samples": returned_samples,
            "dedup_unique_across_runs": dedup_unique_samples,
            "legal_samples_returned": legal_returned,
            "legal_rate_returned": legal_returned / returned_samples,
            "oracle_13153_hits": hits_returned,
            "runs_with_hit": runs_with_hit,
            "mean_per_run_best_regret": float(np.mean(best_regrets)) if best_regrets else None,
            "sdk_int64_ok": int64_ok,
            "sdk_int8_ok": int8_ok,
            "precheck_s": round(precheck_s, 4),
            "sa_solve_s_total": round(solve_s_total, 4),
            "decode_s_total": round(decode_s_total, 4),
        }
        rows.append(row)
        print(
            f"FAIR_SA {cname:26s} (pool {cfg['pool']}) | ret={returned_samples}/{nominal_samples} uniq={dedup_unique_samples} | "
            f"legal={legal_returned} ({100*legal_returned/returned_samples:5.2f}%) | hits={hits_returned} ({runs_with_hit}/{runs} runs) | "
            f"best_regret={row['mean_per_run_best_regret'] if row['mean_per_run_best_regret'] is not None else 'NA'} | int64={int64_ok} int8={int8_ok}"
        )

    out_csv = EXP_V22_DIR / "Q3_KAIWU_FAIR_BUDGET_BENCHMARK.csv"
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with (HANDOFF_FINAL_DIR / "quantum" / "q3_kaiwu_fair_budget_benchmark.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
