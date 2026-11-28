"""Run Q2 build, Kaiwu local solving, and same-pool precision audits against V2 handoff."""

import argparse
import platform
from importlib.metadata import version
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from q2.model import DEFAULT_MANIFEST, ROOT, TOL, digest, energy, export_qubo, load_pool, make_qubo, one_hot, write_csv, write_json
from q2.precision import check_kaiwu, from_spins, quantization, to_spins


SEED_START = 20261127
ANNEALING = {'initial_temperature': 8., 'cutoff_temperature': .001, 'alpha': .96,
             'iterations_per_t': 100, 'size_limit': 128, 'process_num': 1}


def decode_run(kw, pool, name, matrix, seed, parameters, best_v):
    worker = kw.classical.SimulatedAnnealingOptimizer(**parameters, rand_seed=seed)
    started = perf_counter()
    spins = np.asarray(worker.solve(matrix.astype(float), negtail_flip=False, sort_solutions=False))
    seconds = perf_counter() - started
    checking = perf_counter()
    sdk = np.asarray(worker.get_hamiltonian()).reshape(-1)
    independent = -energy(matrix.astype(float), spins)
    if spins.shape[1] != len(matrix) or not np.allclose(sdk, independent, rtol=0, atol=TOL):
        raise ValueError(f'SDK returned inconsistent energies for {name}, seed {seed}')
    decisions = from_spins(spins)
    split = len(pool.axes[0])
    starts, ends = decisions[:, :split], decisions[:, split:]
    rows = []
    for i, (a, b) in enumerate(zip(starts, ends)):
        ij = int(np.argmax(a)), int(np.argmax(b))
        one_hot_valid = int(a.sum()) == int(b.sum()) == 1
        score = pool.cells.get(ij) if one_hot_valid else None
        candidate = float(score['V_hat']) if score else None
        rows.append({'pool': pool.code, 'configuration': name, 'seed': seed, 'sample_index': i,
                     'ising_energy': float(sdk[i]), 'count_A': int(a.sum()), 'count_B': int(b.sum()),
                     'one_hot': one_hot_valid, 'legal': score is not None, 'id': score['id'] if score else None,
                     'A': score['A'] if score else None, 'B': score['B'] if score else None,
                     'X': 'NO2' if score else None, 'V_hat': candidate,
                     'gap_to_float_oracle': candidate - best_v if score else None,
                     'hit_float_oracle': candidate == best_v})
    best_sample = rows[int(np.argmin(sdk))]
    legal = [r for r in rows if r['legal']]
    stats = {'pool': pool.code, 'configuration': name, 'seed': seed, 'seconds': seconds,
             'verification_decode_seconds': perf_counter() - checking,
             'samples': len(rows), 'legal_samples': len(legal), 'hits': sum(r['hit_float_oracle'] for r in rows),
             'sdk_min_energy_sample_index': best_sample['sample_index'], 'sdk_min_energy_legal': best_sample['legal'],
             'sdk_min_energy_v_hat': best_sample['V_hat'], 'min_v_hat_among_legal': min((r['V_hat'] for r in legal), default=None)}
    return spins.astype(np.int8), sdk, rows, stats


def solve(kw, pool, matrices, direct_scale, runs, out):
    archives = out / 'samples_raw'
    archives.mkdir()
    summaries, all_rows, all_runs, config = {}, [], [], {}
    for name, matrix in matrices.items():
        scale = {'float': 1., 'direct_int8': direct_scale, 'certified_int8': 8.}[name]
        params = {**ANNEALING, 'initial_temperature': ANNEALING['initial_temperature'] * scale,
                  'cutoff_temperature': ANNEALING['cutoff_temperature'] * scale}
        config[name] = params
        samples, energies, records, by_run = [], [], [], []
        for seed in range(SEED_START, SEED_START + runs):
            raw, sdk_energy, decisions, run = decode_run(kw, pool, name, matrix, seed, params,
                                                         float(pool.raw[pool.legal].min()))
            samples.append(raw)
            energies.extend(sdk_energy)
            records.extend(decisions)
            by_run.append(run)
        all_rows.extend(records)
        all_runs.extend(by_run)
        np.savez_compressed(archives / f'{name}.npz', spins=np.concatenate(samples), sdk_energy=energies,
                            seed=np.asarray([r['seed'] for r in records]), sample_index=[r['sample_index'] for r in records])
        legal = [r for r in records if r['legal']]
        hits = sum(r['hit_float_oracle'] for r in records)
        chosen = min(legal, key=lambda r: (r['V_hat'], int(r['id']), r['seed'], r['sample_index'])) if legal else None
        summaries[name] = {'runs': runs, 'samples': len(records), 'legal_samples': len(legal),
                           'feasibility_rate': len(legal) / len(records), 'oracle_hits': hits,
                           'oracle_hit_rate_all': hits / len(records), 'oracle_hit_rate_legal': hits / len(legal) if legal else None,
                           'runs_with_hit': sum(r['hits'] > 0 for r in by_run),
                           'runs_with_legal_sdk_min_energy': sum(r['sdk_min_energy_legal'] for r in by_run),
                           'local_solve_seconds_total': sum(r['seconds'] for r in by_run),
                           'verification_decode_seconds_total': sum(r['verification_decode_seconds'] for r in by_run),
                           'best_legal_sdk_sample': chosen}
        print(f'Pool {pool.code} {name}: {len(legal)}/{len(records)} legal, {hits} oracle hits.', flush=True)
    write_csv(out / 'decoded_samples.csv', all_rows)
    write_csv(out / 'solver_runs.csv', all_runs)
    write_json(out / 'solver_summary.json', {'backend': 'Kaiwu local simulated annealing', 'pool': pool.code,
               'seed_start': SEED_START, 'parameters': config, 'summaries': summaries})
    return summaries


def write_costs(out, matrices, summaries, timing):
    cost, errors = [], []
    for name, matrix in matrices.items():
        s = summaries[name]
        couplings = np.abs(matrix[np.triu_indices(len(matrix), 1)].astype(float))
        couplings = couplings[couplings > 0]
        cost.append({'configuration': name, 'logical_variables': len(matrix) - 1, 'ising_spins': len(matrix),
                     'coefficient_domain': 'float64' if name == 'float' else 'int8',
                     'matrix_storage_bytes_uncompressed': matrix.nbytes, 'nonzero_ising_couplings': len(couplings),
                     'max_over_min_nonzero_coefficient': float(couplings.max() / couplings.min()),
                     **timing,
                     'runs': s['runs'], 'raw_samples': s['samples'], 'local_solve_seconds': s['local_solve_seconds_total'],
                     'local_verification_decode_seconds': s['verification_decode_seconds_total'],
                     'spqc_physical_occupancy': 'NA', 'spqc_submit_queue_execute_seconds': 'NA'})
        best = s['best_legal_sdk_sample']
        errors.append({'layer': 'sampling', 'configuration': name, 'evidence': 'solver_summary.json', 'rows': s['samples'],
                       'raw_v_hat_gap': best['gap_to_float_oracle'] if best else None,
                       'feasibility_rate': s['feasibility_rate'], 'raw_sample_hit_rate': s['oracle_hit_rate_all']})
    errors.extend({'layer': layer, 'configuration': 'Q2', 'evidence': link, 'rows': None,
                   'raw_v_hat_gap': gap, 'feasibility_rate': None, 'raw_sample_hit_rate': None}
                  for layer, link, gap in [('proxy', 'experiments/q1_v2/v2_08_validation/model_comparison_03.csv', None),
                                           ('mapping', 'q2_energy_audit.json', 0.),
                                           ('precision', 'precision_sweep.csv', None)])
    write_csv(out / 'resource_cost.csv', cost)
    write_csv(out / 'error_attribution.csv', errors)


def run(pool_code, out, runs, manifest_path=DEFAULT_MANIFEST):
    import kaiwu as kw

    started = perf_counter()
    pool = load_pool(pool_code, manifest_path=manifest_path)
    indices = [tuple(row) for row in np.argwhere(pool.legal)]
    ids = np.asarray([int(pool.cells[ij]['id']) for ij in indices])
    bits = one_hot(indices, pool.legal.shape)
    prepare_seconds = perf_counter() - started
    enum_start = perf_counter()
    ranking = np.lexsort((ids, pool.raw[pool.legal]))
    enum_seconds = perf_counter() - enum_start
    build_start = perf_counter()
    q, offset = make_qubo(pool.scaled, 2.)
    export_qubo(pool, out, q, offset, indices, bits)
    build_seconds = perf_counter() - build_start
    convert_start = perf_counter()
    states = np.array(list(product((0, 1), repeat=4)), dtype=np.int8)
    toy, toy_offset = make_qubo(np.array([[2., .8], [.4, .6]]), 2.)
    toy_j, toy_bias = kw.core.qubo_matrix_to_ising_matrix(toy.copy(), decimal=False)
    probe = np.vstack((to_spins(states), -to_spins(states)))
    toy_errors = abs(-energy(toy_j, probe) + toy_bias + toy_offset - np.tile(energy(toy, states) + toy_offset, 2))
    if max(toy_errors) > TOL:
        raise ValueError('Small-model QUBO-to-Ising audit failed')
    j, _ = check_kaiwu(kw, q, offset, bits, out)
    convert_seconds = perf_counter() - convert_start
    quant_start = perf_counter()
    direct, direct_scale, certified = quantization(kw, pool, bits, ids, j, out)
    quant_seconds = perf_counter() - quant_start
    matrices = {'float': j, 'direct_int8': direct, 'certified_int8': certified}
    summaries = solve(kw, pool, matrices, direct_scale, runs, out)
    write_costs(out, matrices, summaries, {'candidate_input_seconds': prepare_seconds, 'candidate_sort_seconds': enum_seconds,
                'qubo_build_audit_export_seconds': build_seconds, 'sdk_conversion_audit_export_seconds': convert_seconds,
                'precision_scan_all_configs_seconds': quant_seconds})
    write_json(out / 'hardware_jobs.json', {'status': 'NOT_SUBMITTED', 'pool': pool.code,
               'local_simulation_only': True, 'matrix': 'ising_hardware_int8.csv',
               'matrix_sha256': digest(out / 'ising_hardware_int8.csv'), 'logical_variables': 104, 'spins': 105,
               'task_id': None, 'physical_occupancy': None, 'queue_seconds': None, 'official_result': None})
    write_json(out / 'run_manifest.json', {'pool': pool.code, 'inputs_sha256': pool.provenance, 'model_version': pool.version,
               'legal_candidate_count': len(indices), 'oracle_id': int(ids[ranking[0]]), 'toy_ising_states': len(probe),
               'toy_max_ising_residual': float(max(toy_errors)), 'python': platform.python_version(),
               'run_source_sha256': {f'q2/{name}': digest(ROOT / 'q2' / name) for name in ('model.py', 'precision.py', 'run.py')},
               'dependencies': {name: version(name) for name in ('numpy', 'kaiwu', 'kaiwu-community')},
               'solver_runs_per_configuration': runs, 'artifacts_sha256': {p.relative_to(out).as_posix(): digest(p)
                    for p in sorted(out.rglob('*')) if p.is_file()}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pool', choices=('07', '11'), default='07')
    parser.add_argument('--runs', type=int, default=30)
    parser.add_argument('--manifest', type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    out = (args.out or ROOT / f'experiments/q2/pool_{args.pool}').resolve()
    if args.runs < 1 or out.exists():
        parser.error('Use a positive run count and a fresh output directory.')
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.q2-', dir=out.parent) as tmp:
        build = Path(tmp) / 'build'
        build.mkdir()
        run(args.pool, build, args.runs, manifest_path=args.manifest)
        build.rename(out)
    print(f'Q2 experiment saved to {out}.')


if __name__ == '__main__':
    main()
