"""Recheck the Q3 supplemental samples and export the encoding comparison."""

import json
import numpy as np

from q2.model import ROOT, TOL, digest, read_rows, write_csv, write_json
from q3.audit import audit, require


BASE = ROOT / 'experiments/q3'


def validate_samples(folder, matrix, archive, name, lookup, decode, score_name, count):
    with np.load(folder / archive, allow_pickle=False) as data:
        spins, sdk, seeds, indices = (data[k] for k in ('spins', 'sdk_energy', 'seed', 'sample_index'))
    require(np.isin(spins, (-1, 1)).all() and np.allclose(-((spins @ matrix.astype(float)) * spins).sum(1), sdk, rtol=0, atol=TOL),
            f'Invalid SDK energies for {name}')
    optimum = min(float(r['V_hat']) for r in lookup.values())
    records = (r for r in read_rows(folder / 'decoded_samples.csv') if r['configuration'] == name)
    best, legal, hits = None, 0, 0
    require(len(set(seeds)) == count, 'Solver seed count differs')
    for s, e, seed, index, r in zip(spins, sdk, seeds, indices, records, strict=True):
        require((float(r['ising_energy']), int(r['seed']), int(r['sample_index'])) == (e, seed, index), 'Sample row mismatch')
        key = decode(np.flatnonzero(s[:-1] == s[-1]))
        expected = lookup.get(key)
        require(bool(expected) == (r['legal'] == 'True'), 'Supplemental legality mismatch')
        if expected:
            v = float(expected['V_hat'])
            require(all(r[k] == expected[k] for k in ('A', 'B', 'X', 'id')) and float(r[score_name]) == v, 'Material mapping mismatch')
            hits += int(v == optimum)
            legal += 1
            best = v if best is None else min(best, v)
    return {'samples': len(spins), 'legal': legal, 'oracle_hits': hits, 'best_raw_v_hat': best}


def restarts():
    folder, original = BASE / 'blind_restarts', BASE / 'pool_12'
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    for base, key in ((folder, 'artifacts_sha256'), (original, 'matrix_sha256')):
        for name, checksum in manifest[key].items():
            require(digest(base / name) == checksum, f'Restarts hash changed: {name}')
    with np.load(original / 'q3_qubo.npz', allow_pickle=False) as data:
        a, b, x = data['ax_A'], data['B'], data['ax_X']

    def decode(bits):
        if len(bits) == 2 and bits[0] < 156 <= bits[1]:
            return a[bits[0]], b[bits[1] - 156], x[bits[0]]

    by_material = {(r['A'], r['B'], r['X']): r for r in read_rows(original / 'q3_oracle.csv')}
    with np.load(original / 'ising_int8.npz', allow_pickle=False) as i, np.load(original / 'ising_float.npz', allow_pickle=False) as f:
        stats = {name: validate_samples(folder, matrix, f'samples_raw/{name}.npz', name, by_material, decode, 'V_hat', 120)
                 for name, matrix in (('float', f['J']), ('certified_int8', i['recommended']))}
    for name, row in json.loads((folder / 'solver_summary.json').read_bytes())['configurations'].items():
        require((row['raw_samples'], row['legal_samples'], row['oracle_hits']) ==
                tuple(stats[name][k] for k in ('samples', 'legal', 'oracle_hits')), 'Restart summary mismatch')
    return stats


def projection():
    folder = BASE / 'projection_08'
    manifest = json.loads((folder / 'run_manifest.json').read_bytes())
    for base, key in ((folder, 'artifacts_sha256'), (ROOT, 'input_sha256')):
        for name, checksum in manifest[key].items():
            require(digest(base / name) == checksum, f'Projection hash changed: {name}')
    require(digest(ROOT / 'q3/projection.py') == manifest['source_sha256'], 'Projection source changed')
    with np.load(folder / 'q3_projection_qubo.npz', allow_pickle=False) as matrix:
        a, b, x = (matrix[k] for k in ('variables_A', 'variables_B', 'variables_X'))
        float_j, int_j = matrix['ising_float'], matrix['ising_int8']
    rows = read_rows(folder / 'projection_scores.csv')
    by_material = {(r['A'], r['B'], r['X']): r for r in read_rows(BASE / 'pool_08/q3_oracle.csv')}
    score = {(r['A'], r['B'], r['X']): r for r in rows}
    require(len(score) == len(rows) == len(by_material) == 8112, 'Projection grid size differs')
    require(all(score[k]['V_hat'] == r['V_hat'] for k, r in by_material.items()), 'Projection targets changed')
    grid = np.array([float(score[i, j, k]['V_hat']) for i in a for j in b for k in x]).reshape(52, 52, 3)
    inclusive = (grid.mean(2)[:, :, None] + grid.mean(1)[:, None, :] + grid.mean(0)[None, :, :]
                 - grid.mean((1, 2))[:, None, None] - grid.mean((0, 2))[None, :, None] - grid.mean((0, 1))[None, None, :] + grid.mean())
    actual = np.array([float(score[i, j, k]['projected_V_hat']) for i in a for j in b for k in x]).reshape(52, 52, 3)
    require(np.allclose(actual, inclusive, rtol=0, atol=TOL), 'Independent least-squares projection disagrees')

    def decode(bits):
        if len(bits) == 3 and bits[0] < 52 <= bits[1] < 104 <= bits[2]:
            return a[bits[0]], b[bits[1] - 52], x[bits[2] - 104]

    stats = {name: validate_samples(folder, matrix, f'samples_{name}.npz', name, by_material, decode, 'raw_V_hat', 30)
             for name, matrix in (('float', float_j), ('direct_int8', int_j))}
    summary = json.loads((folder / 'solver_summary.json').read_bytes())
    for name, row in summary.items():
        require((row['samples'], row['legal'], row['oracle_hits']) ==
                tuple(stats[name][k] for k in ('samples', 'legal', 'oracle_hits')), 'Projection summary mismatch')
    bits = np.full((8112, 108), -1.)
    coords = np.array(list(np.ndindex(grid.shape)))
    bits[np.arange(8112), coords[:, 0]] = 1
    bits[np.arange(8112), 52 + coords[:, 1]] = 1
    bits[np.arange(8112), 104 + coords[:, 2]] = 1
    bits[:, -1] = 1
    best_legal = float((-((bits @ int_j) * bits).sum(1)).min())
    empty = -np.ones(108)
    empty[-1] = 1
    empty_energy = float(-empty @ int_j @ empty)
    return stats, summary, manifest['metrics'], {'empty_state_energy': empty_energy, 'legal_minimum_energy': best_legal,
                                               'empty_beats_legal': empty_energy < best_legal}


def compare_all(kw=None):
    exact = {code: audit(BASE / f'pool_{code}', kw) for code in ('08', '12')}
    extra = restarts()
    projected, projection_runs, pmetrics, p_precision = projection()
    out_payload = {'status': 'PASS', 'primary': exact, 'blind_restarts': extra,
                   'projection_samples': projected, 'projection_int8_witness': p_precision}
    write_json(BASE / 'independent_audit.json', out_payload)
    primary = BASE / 'pool_08'
    costs = {r['configuration']: r for r in read_rows(primary / 'resource_cost.csv')}
    stats = json.loads((primary / 'solver_summary.json').read_bytes())['configurations']
    rows = []
    best = float(exact['08']['oracle']['V_hat'])
    for name, row in stats.items():
        sample = row['best_legal_sdk_sample']
        rows.append({'encoding': 'exact_AX_B', 'configuration': name, 'logical_variables': 208, 'ising_spins': 209,
                     'nonzero_ising_couplings': costs[name]['nonzero_ising_couplings'], 'matrix_bytes': costs[name]['matrix_bytes'],
                     'raw_samples': row['raw_samples'], 'legal_samples': row['legal_samples'], 'original_oracle_hits': row['oracle_hits'],
                     'solve_seconds': row['solve_seconds'], 'best_sample_raw_v_hat': sample['V_hat'] if sample else None,
                     'raw_sample_gap': sample['gap_to_float_oracle'] if sample else None, 'projection_mae': 0., 'projection_winner_gap': 0.})
    for name, row in projection_runs.items():
        sample = row['best_sample']
        rows.append({'encoding': 'pairwise_projection', 'configuration': name, 'logical_variables': 107, 'ising_spins': 108,
                     'nonzero_ising_couplings': row['nonzero_ising_couplings'], 'matrix_bytes': row['matrix_bytes'],
                     'raw_samples': row['samples'], 'legal_samples': row['legal'], 'original_oracle_hits': row['oracle_hits'],
                     'solve_seconds': row['solve_seconds'], 'best_sample_raw_v_hat': sample['raw_V_hat'] if sample else None,
                     'raw_sample_gap': sample['raw_V_hat'] - best if sample else None, 'projection_mae': pmetrics['projection_mae'],
                     'projection_winner_gap': pmetrics['projected_winner_raw_gap']})
    write_csv(BASE / 'q3_encoding_comparison.csv', rows)
    return out_payload


def main():
    try:
        import kaiwu as kw
    except ImportError:
        kw = None
    print(json.dumps(compare_all(kw), indent=2))


if __name__ == '__main__':
    main()
