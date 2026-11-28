"""Build and solve both official Q3 candidate domains with Kaiwu against V2 handoff."""

import argparse
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from q2.model import DEFAULT_MANIFEST, ROOT, TOL, digest, energy, write_csv, write_json
from q2.precision import check_kaiwu, from_spins
from q2.run import ANNEALING, SEED_START
from q3.model import export_model, load_pool
from q3.precision import prepare


def samples(kw, pool, configurations, runs, out, *, seed_start=SEED_START):
    base = out / 'samples_raw'
    base.mkdir()
    records, log, summaries = [], [], {}
    raw_optimum = pool.raw[pool.legal].min()
    for name, (matrix, scale) in configurations.items():
        parameters = {**ANNEALING, 'initial_temperature': ANNEALING['initial_temperature'] * scale,
                      'cutoff_temperature': ANNEALING['cutoff_temperature'] * scale}
        archive, entries, run_rows = [], [], []
        for seed in range(seed_start, seed_start + runs):
            annealer = kw.classical.SimulatedAnnealingOptimizer(**parameters, rand_seed=seed)
            matrix_float = matrix.astype(float)
            now = perf_counter()
            spins = np.asarray(annealer.solve(matrix_float, negtail_flip=False, sort_solutions=False))
            solver_seconds = perf_counter() - now
            now = perf_counter()
            sdk = np.asarray(annealer.get_hamiltonian()).reshape(-1)
            if not np.allclose(sdk, -energy(matrix_float, spins), rtol=0, atol=TOL):
                raise ValueError(f'Kaiwu energies failed replay for {name} seed {seed}')
            bits = from_spins(spins)
            n_u = len(pool.ax)
            u_count, b_count = bits[:, :n_u].sum(1), bits[:, n_u:].sum(1)
            run_records = []
            for index, (u, b) in enumerate(zip(u_count, b_count)):
                valid_one_hot = u == b == 1
                row = pool.cells.get((bits[index, :n_u].argmax(), bits[index, n_u:].argmax())) if valid_one_hot else None
                v = float(row['V_hat']) if row else None
                run_records.append({'configuration': name, 'seed': seed, 'sample_index': index, 'ising_energy': float(sdk[index]),
                                    'count_U': int(u), 'count_B': int(b), 'legal': row is not None,
                                    **{k: row[k] if row else None for k in ('id', 'A', 'B', 'X')}, 'V_hat': v,
                                    'gap_to_float_oracle': float(v - raw_optimum) if row else None,
                                    'hit': bool(v == raw_optimum)})
            archive.append((spins, sdk, np.full(len(sdk), seed), np.arange(len(sdk))))
            entries.extend(run_records)
            run_rows.append({'configuration': name, 'seed': seed, 'raw_samples': len(sdk),
                             'legal_samples': sum(r['legal'] for r in run_records), 'oracle_hits': sum(r['hit'] for r in run_records),
                             'sdk_min_energy_legal': run_records[int(np.argmin(sdk))]['legal'],
                             'solve_seconds': solver_seconds, 'verify_decode_seconds': perf_counter() - now})
        arrays = {key: np.concatenate(parts) for key, parts in zip(('spins', 'sdk_energy', 'seed', 'sample_index'), zip(*archive))}
        np.savez_compressed(base / f'{name}.npz', **arrays)
        legal = [r for r in entries if r['legal']]
        hits = sum(r['hit'] for r in entries)
        best = min(legal, key=lambda r: (r['V_hat'], int(r['id']), r['seed'], r['sample_index'])) if legal else None
        summaries[name] = {'parameters': parameters, 'runs': runs, 'raw_samples': len(entries), 'legal_samples': len(legal),
                           'feasible_rate': len(legal) / len(entries), 'oracle_hits': hits, 'hit_rate_all': hits / len(entries),
                           'hit_rate_legal': hits / len(legal) if legal else None,
                           'runs_with_hit': sum(r['oracle_hits'] > 0 for r in run_rows),
                           'runs_with_legal_sdk_minimum': sum(r['sdk_min_energy_legal'] for r in run_rows),
                           'solve_seconds': sum(r['solve_seconds'] for r in run_rows),
                           'verify_decode_seconds': sum(r['verify_decode_seconds'] for r in run_rows),
                           'best_legal_sdk_sample': best}
        records.extend(entries)
        log.extend(run_rows)
        print(f'Pool {pool.code}, {name}: {len(legal)}/{len(entries)} legal, {hits} hits.', flush=True)
    write_csv(out / 'decoded_samples.csv', records)
    write_csv(out / 'solver_runs.csv', log)
    write_json(out / 'solver_summary.json', {'backend': 'Kaiwu local simulated annealing', 'seed_start': seed_start,
               'pool': pool.code, 'configurations': summaries})
    return summaries


def run(code, runs, out, manifest_path=DEFAULT_MANIFEST):
    import kaiwu as kw

    start = perf_counter()
    pool = load_pool(code, manifest_path=manifest_path)
    input_seconds = perf_counter() - start
    start = perf_counter()
    q, offset, bits, ids = export_model(kw, pool, out)
    build_seconds = perf_counter() - start
    start = perf_counter()
    j, _ = check_kaiwu(kw, q, offset, bits, out)
    convert_seconds = perf_counter() - start
    start = perf_counter()
    direct, scale, certified = prepare(kw, pool, j, bits, ids, out)
    precision_seconds = perf_counter() - start
    configurations = {'float': (j, 1.), 'direct_int8': (direct, scale), 'certified_int8': (certified, 8.)}
    summary = samples(kw, pool, configurations, runs, out)
    costs, errors = [], []
    for name, (matrix, _) in configurations.items():
        metric = summary[name]
        mag = abs(matrix[np.triu_indices(len(matrix), 1)].astype(float))
        mag = mag[mag > 0]
        costs.append({'configuration': name, 'logical_variables': 208, 'ising_spins': 209, 'nonzero_ising_couplings': len(mag),
                      'matrix_bytes': matrix.nbytes, 'coefficient_range_ratio': float(mag.max() / mag.min()),
                      'candidate_load_seconds': input_seconds, 'enumerate_build_audit_seconds': build_seconds,
                      'kaiwu_conversion_seconds': convert_seconds, 'all_precision_trials_seconds': precision_seconds,
                      'solver_seconds': metric['solve_seconds'], 'raw_samples': metric['raw_samples'],
                      'verify_decode_seconds': metric['verify_decode_seconds'], 'spqc_occupancy': None, 'spqc_execute_seconds': None})
        best = metric['best_legal_sdk_sample']
        errors.append({'layer': 'sampling', 'configuration': name, 'evidence': 'solver_summary.json',
                       'raw_v_hat_gap': best['gap_to_float_oracle'] if best else None, 'feasible_rate': metric['feasible_rate'],
                       'raw_hit_rate': metric['hit_rate_all']})
    errors.extend({'layer': name, 'configuration': 'Q3', 'evidence': ref, 'raw_v_hat_gap': gap, 'feasible_rate': None, 'raw_hit_rate': None}
                  for name, ref, gap in [('surrogate', 'experiments/q1_v2/v2_08_validation/model_comparison_03.csv', None),
                                      ('mapping', 'q3_energy_audit.json', 0.), ('precision', 'precision_sweep.csv', None)])
    write_csv(out / 'resource_cost.csv', costs)
    write_csv(out / 'error_attribution.csv', errors)
    write_json(out / 'hardware_jobs.json', {'status': 'NOT_SUBMITTED', 'pool': code, 'local_simulation_only': True,
               'matrix': 'ising_hardware_int8.csv',
               'matrix_sha256': digest(out / 'ising_hardware_int8.csv'), 'ising_spins': 209, 'task_id': None, 'device': None,
               'queue_seconds': None, 'reference_spin_index': 208, 'result': None})
    paths = ['q3/model.py', 'q3/precision.py', 'q3/run.py', 'q2/model.py', 'q2/precision.py', 'q2/run.py']
    write_json(out / 'run_manifest.json', {'pool': code, 'model_version': pool.version, 'inputs_sha256': pool.sources,
               'source_sha256': {p: digest(ROOT / p) for p in paths}, 'python': platform.python_version(),
               'dependencies': {name: version(name) for name in ('numpy', 'kaiwu', 'kaiwu-community')},
               'artifacts_sha256': {p.relative_to(out).as_posix(): digest(p) for p in sorted(out.rglob('*')) if p.is_file()}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pool', choices=('08', '12'), default='08')
    parser.add_argument('--runs', type=int, default=30)
    parser.add_argument('--manifest', type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    out = (args.out or ROOT / f'experiments/q3/pool_{args.pool}').resolve()
    if args.runs < 1 or out.exists():
        parser.error('Use a positive run count and a fresh output path.')
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.q3-', dir=out.parent) as temp:
        stage = Path(temp) / 'build'
        stage.mkdir()
        run(args.pool, args.runs, stage, manifest_path=args.manifest)
        stage.rename(out)
    print(f'Q3 experiment saved to {out}.')


if __name__ == '__main__':
    main()
