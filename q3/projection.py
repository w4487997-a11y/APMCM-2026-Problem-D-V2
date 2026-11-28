"""Compare the full-grid pairwise least-squares projection with exact Q3."""

import argparse
import json
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from q2.model import ROOT, TOL, digest, energy, write_csv, write_json
from q2.precision import check_kaiwu, direct_int8, from_spins, to_spins
from q2.run import ANNEALING, SEED_START
from q3.model import FAMILIES, load_pool


def project(pool, out, kw):
    start = perf_counter()
    raw = pool.raw.reshape(52, 3, 52).transpose(0, 2, 1)
    ma, mb, mx = raw.mean((1, 2)), raw.mean((0, 2)), raw.mean((0, 1))
    ab = raw.mean(2) - ma[:, None] / 2 - mb[None, :] / 2
    ax = raw.mean(1) - ma[:, None] / 2 - mx[None, :] / 2
    bx = raw.mean(0) - mb[:, None] / 2 - mx[None, :] / 2
    prediction = ab[:, :, None] + ax[:, None, :] + bx[None, :, :] + raw.mean()
    residual = prediction - raw
    if max(float(np.max(abs(residual.mean(axis=i)))) for i in range(3)) > TOL:
        raise ValueError('Projection residual is not orthogonal to all pairwise terms')
    coords = np.array(list(np.ndindex(raw.shape)))
    frozen = [pool.cells[(3 * a + x, b)] for a, b, x in coords]
    ids = np.array([int(row['id']) for row in frozen])
    target, projected = raw.ravel(), prediction.ravel()
    order = np.lexsort((ids, target))
    p_order = np.lexsort((ids, projected))
    dims = (52, 52, 3)
    group_starts = (0, 52, 104)
    q = np.zeros((107, 107))
    span = np.ptp(projected) or 1.
    terms = [(table - table.min()) / span for table in (ab, ax, bx)]
    baseline = min((terms[0][coords[:, 0], coords[:, 1]] + terms[1][coords[:, 0], coords[:, 2]] +
                    terms[2][coords[:, 1], coords[:, 2]]))
    penalty = float(baseline + 2)
    for start_index, size in zip(group_starts, dims):
        end = start_index + size
        q[start_index:end, start_index:end] = np.triu(np.full((size, size), 2 * penalty), 1) - penalty * np.eye(size)
    for (a, b), term in zip(combinations(range(3), 2), terms):
        q[group_starts[a]:group_starts[a] + dims[a], group_starts[b]:group_starts[b] + dims[b]] = term
    bits = np.zeros((len(coords), 107), dtype=np.int8)
    for axis, begin in enumerate(group_starts):
        bits[np.arange(len(coords)), begin + coords[:, axis]] = 1
    offset = 3 * penalty
    values = energy(q, bits) + offset
    if not np.allclose(values - values.min(), (projected - projected.min()) / span, rtol=0, atol=TOL):
        raise ValueError('Projected QUBO mismatch')
    j, _ = check_kaiwu(kw, q, offset, bits, out)
    ji, factor = direct_int8(kw, j)
    ising = -energy(ji.astype(float), to_spins(bits))
    winners = ising == ising.min()
    winner_id = int(p_order[0])
    metrics = {'rows': len(coords), 'logical_variables': 107, 'float_ising_spins': 108,
               'projection_mae': float(np.mean(abs(residual))), 'projection_rmse': float(np.sqrt(np.mean(residual ** 2))),
               'projected_winner_id': int(ids[winner_id]), 'projected_winner_formula': frozen[winner_id]['formula'],
               'projected_winner_original_v_hat': float(target[winner_id]),
               'projected_winner_raw_gap': float(target[winner_id] - target.min()),
               'exact_winner_selected': bool(target[winner_id] == target.min()),
               'coefficient_nonnegative_penalty': penalty, 'lowest_feasible_sum_of_pair_costs': float(baseline),
               'int8_affine_scale': factor, 'int8_legal_optima': int(winners.sum()),
               'int8_best_raw_v_in_optima': float(target[winners].min()), 'int8_worst_raw_v_in_optima': float(target[winners].max()),
               'int8_preserves_projection_optimum_set': bool(np.array_equal(winners, projected == projected.min()))}
    metrics.update({f'top{k}_overlap': len(set(order[:k]) & set(p_order[:k])) / k for k in (10, 25, 50, 100)})
    write_csv(out / 'q3_projection_metrics.csv', [metrics])
    write_csv(out / 'projection_scores.csv', [{**row, 'projected_V_hat': value} for row, value in zip(frozen, projected)])
    np.savez_compressed(out / 'q3_projection_qubo.npz', Q=q, offset=offset, variables_A=[t[0] for t in pool.ax[::3]],
                        variables_B=pool.b, variables_X=FAMILIES, ising_int8=ji, ising_float=j)
    return frozen, raw.ravel(), j, ji, factor, metrics, perf_counter() - start


def solve_projection(kw, frozen, raw, matrices, out):
    log, summary, decoded = [], {}, []
    oracle = float(raw.min())
    for name, (matrix, factor) in matrices.items():
        settings = {**ANNEALING, 'initial_temperature': ANNEALING['initial_temperature'] * factor,
                    'cutoff_temperature': ANNEALING['cutoff_temperature'] * factor}
        histories, evaluated = [], []
        for seed in range(SEED_START, SEED_START + 30):
            solver = kw.classical.SimulatedAnnealingOptimizer(**settings, rand_seed=seed)
            start = perf_counter()
            spins = np.asarray(solver.solve(matrix.astype(float), negtail_flip=False, sort_solutions=False))
            run_time = perf_counter() - start
            sdk = np.asarray(solver.get_hamiltonian()).reshape(-1)
            if not np.allclose(sdk, -energy(matrix.astype(float), spins), rtol=0, atol=TOL):
                raise ValueError(f'Projected SDK energies differ: {name} / {seed}')
            histories.append((spins, sdk, np.full(len(sdk), seed), np.arange(len(sdk))))
            started = perf_counter()
            rows = []
            for index, bits in enumerate(from_spins(spins)):
                a, b, x = np.split(bits, (52, 104))
                valid = bool(a.sum() == b.sum() == x.sum() == 1)
                row = frozen[(a.argmax() * 52 + b.argmax()) * 3 + x.argmax()] if valid else None
                score = float(row['V_hat']) if row else None
                rows.append({'configuration': name, 'seed': seed, 'sample_index': index, 'ising_energy': float(sdk[index]),
                             'legal': valid, **{k: row[k] if valid else None for k in ('id', 'A', 'B', 'X')}, 'raw_V_hat': score})
            evaluated.extend(rows)
            log.append({'configuration': name, 'seed': seed, 'samples': len(rows), 'legal': sum(r['legal'] for r in rows),
                        'oracle_hits': sum(r['raw_V_hat'] == oracle for r in rows), 'solve_seconds': run_time,
                        'verify_decode_seconds': perf_counter() - started})
        legal = [r for r in evaluated if r['legal']]
        best = min(legal, key=lambda r: (r['raw_V_hat'], int(r['id']))) if legal else None
        couplings = abs(matrix[np.triu_indices(len(matrix), 1)].astype(float))
        couplings = couplings[couplings > 0]
        summary[name] = {'config': settings, 'samples': len(evaluated), 'legal': len(legal),
                         'oracle_hits': sum(r['raw_V_hat'] == oracle for r in legal), 'legal_rate': len(legal) / len(evaluated),
                         'best_sample': best, 'nonzero_ising_couplings': len(couplings), 'matrix_bytes': matrix.nbytes,
                         'dynamic_range': float(couplings.max() / couplings.min()),
                         'solve_seconds': sum(r['solve_seconds'] for r in log if r['configuration'] == name)}
        arrays = {k: np.concatenate(v) for k, v in zip(('spins', 'sdk_energy', 'seed', 'sample_index'), zip(*histories))}
        np.savez_compressed(out / f'samples_{name}.npz', **arrays)
        decoded.extend(evaluated)
    write_csv(out / 'solver_runs.csv', log)
    write_csv(out / 'decoded_samples.csv', decoded)
    write_json(out / 'solver_summary.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'experiments/q3/projection_08')
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        parser.error('Use a fresh output path.')
    import kaiwu as kw
    pool = load_pool('08')
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.q3-projection-', dir=out.parent) as scratch:
        stage = Path(scratch) / 'build'
        stage.mkdir()
        frozen, raw, j, ji, scale, metrics, seconds = project(pool, stage, kw)
        results = solve_projection(kw, frozen, raw, {'float': (j, 1.), 'direct_int8': (ji, scale)}, stage)
        write_json(stage / 'run_manifest.json', {'model_version': pool.version, 'input_sha256': pool.sources,
                   'projection': 'pairwise ordinary least squares',
                   'fit_build_audit_seconds': seconds, 'metrics': metrics, 'source_sha256': digest(ROOT / 'q3/projection.py'),
                   'artifacts_sha256': {p.name: digest(p) for p in sorted(stage.iterdir()) if p.is_file()}})
        stage.rename(out)
    print(json.dumps({'metrics': metrics, 'solver': results}, indent=2))


if __name__ == '__main__':
    main()
