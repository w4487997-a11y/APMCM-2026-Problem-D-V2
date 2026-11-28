"""Check saved Q2 artifacts with independently evaluated energies and decodes."""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

import numpy as np


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(root, out, kw=None):
    summary = json.loads((out / 'run_manifest.json').read_bytes())
    for base, hashes in ((root, summary['inputs_sha256']), (root, summary.get('run_source_sha256', {})),
                         (out, summary['artifacts_sha256'])):
        for name, expected in hashes.items():
            require(sha256((base / name).read_bytes()).hexdigest() == expected, f'Hash mismatch: {name}')
    mapping = json.loads((out / 'q2_mapping.json').read_bytes())
    axes = [a['candidates'] for a in mapping['scaling']['axes']]
    n = len(axes[0])
    by_name = [{name: i for i, name in enumerate(axis)} for axis in axes]
    oracle = read(out / 'q2_oracle.csv')
    prediction = next(
        name for name in summary['inputs_sha256']
        if name.endswith('/q2_pool_predictions.csv') or name.endswith('/q2_blind_predictions.csv')
    )
    source = sorted(read(root / prediction), key=lambda row: (float(row['V_hat']), int(row['id'])))
    require([r['id'] for r in oracle] == [r['id'] for r in source], 'Oracle does not match frozen scores')
    expected_keys = {(r['A'], r['B']): r for r in source}
    require(len(expected_keys) == len(source), 'Frozen ordered pairs repeat')
    with np.load(out / 'q2_qubo.npz', allow_pickle=False) as q2:
        q, offset, mask = q2['Q'], float(q2['offset']), q2['legal_mask']
        require(q.shape == (2 * n, 2 * n) and offset == 4 and not np.any(np.tril(q, -1)), 'Invalid QUBO format')
        expected = np.full(mask.shape, 2.)
        low, high = float(source[0]['V_hat']), float(source[-1]['V_hat'])
        for (a, b), r in expected_keys.items():
            i, j = by_name[0][a], by_name[1][b]
            raw = float(r['V_hat'])
            require(mask[i, j] and q2['raw_cost'][i, j] == raw, 'Material lookup differs')
            expected[i, j] = (raw - low) / (high - low) if high > low else 0.
        require(int(mask.sum()) == len(oracle), 'Legal mask contains an extra candidate')
        require(np.array_equal(q[:n, n:], expected), 'Cross-block scale or illegal cost differs')
        for start in (0, n):
            block = q[start:start + n, start:start + n]
            require(np.all(block.diagonal() == -2) and np.all(block[np.triu_indices(n, 1)] == 4), 'Incorrect one-hot expansion')
    with np.load(out / 'ising_float.npz', allow_pickle=False) as f, np.load(out / 'ising_int8.npz', allow_pickle=False) as i:
        matrices = {'float': f['J'], 'direct_int8': i['direct'].astype(float),
                    'certified_int8': i['recommended'].astype(float)}
    hardware = np.loadtxt(out / 'ising_hardware_int8.csv', delimiter=',', dtype=int)
    require(np.array_equal(hardware, matrices['certified_int8']) and np.array_equal(hardware, hardware.T)
            and not np.any(hardware.diagonal()) and -128 <= hardware.min() <= hardware.max() <= 127,
            'Invalid hardware CSV transport')
    fits_sdk = None
    if kw is not None:
        fits_sdk = bool(np.array_equal(hardware, kw.preprocess.adjust_ising_matrix_precision(hardware.astype(float), bit_width=8)))
        require(fits_sdk, 'Kaiwu adjusted the Q2 recommended integer matrix')
    legal = np.argwhere(mask)
    states = np.full((len(legal), 2 * n + 1), -1.)
    states[:, -1] = 1
    states[np.arange(len(legal)), legal[:, 0]] = 1
    states[np.arange(len(legal)), n + legal[:, 1]] = 1
    fj = matrices['float']
    float_energy = -((states @ fj) * states).sum(axis=1)
    require(np.allclose(float_energy - float_energy.min(), expected[mask], rtol=0, atol=1e-8),
            'Floating comparison fails on a legal state')
    h_energy = -((states @ hardware) * states).sum(axis=1)
    require(np.array_equal(h_energy == h_energy.min(), expected[mask] == 0), 'Integer optimum set changes')
    precision = json.loads((out / 'precision_selection.json').read_bytes())
    selected = precision['selected']
    levels = int(selected['configuration'].split('_')[1])
    integer_cost = np.where(mask, np.ceil(levels * expected), 1)
    zero_bits = -np.ones(2 * n + 1)
    zero_bits[-1] = 1
    recovered_pair = -hardware[:-1, :-1]
    recovered_diagonal = -(hardware[:-1, :-1] @ zero_bits[:-1] + hardware[:-1, -1]) / 2
    require(np.all(recovered_diagonal == -.5) and np.array_equal(recovered_pair[:n, n:], integer_cost)
            and all(np.all(recovered_pair[b:b + n, b:b + n][np.triu_indices(n, 1)] == 1) for b in (0, n)),
            'Global legality certificate does not match stored integer coefficients')
    decoded = read(out / 'decoded_samples.csv')
    solver_summary = json.loads((out / 'solver_summary.json').read_bytes())['summaries']
    result = {}
    for name, j in matrices.items():
        with np.load(out / f'samples_raw/{name}.npz', allow_pickle=False) as archive:
            spins, sdk, seeds, indices = (archive[k].copy() for k in ('spins', 'sdk_energy', 'seed', 'sample_index'))
        require(np.isin(spins, [-1, 1]).all() and np.allclose(-((spins @ j) * spins).sum(axis=1), sdk, rtol=0, atol=1e-8),
                f'Archived spin energy mismatch: {name}')
        selected_rows = [r for r in decoded if r['configuration'] == name]
        legal_count = hits = 0
        for s, value, seed, index, record in zip(spins, sdk, seeds, indices, selected_rows, strict=True):
            require((int(record['seed']), int(record['sample_index']), float(record['ising_energy'])) ==
                    (seed, index, value), 'Archive and decoded rows are misaligned')
            active = np.flatnonzero(s[:-1] == s[-1])
            left, right = active[active < n], active[active >= n]
            row = expected_keys.get((axes[0][left[0]], axes[1][right[0] - n])) if len(left) == len(right) == 1 else None
            require((record['legal'] == 'True') == bool(row), 'Legal decode mismatch')
            if row:
                legal_count += 1
                hits += float(row['V_hat']) == low
                require(row['id'] == record['id'] and float(row['V_hat']) == float(record['V_hat']), 'Material decode mismatch')
        stats = solver_summary[name]
        require((stats['samples'], stats['legal_samples'], stats['oracle_hits']) == (len(spins), legal_count, hits),
                f'Solver totals disagree: {name}')
        result[name] = {'checked_sdk_samples': len(spins), 'legal': legal_count, 'oracle_hits': int(hits)}
    return {'status': 'PASS', 'pool': summary['pool'], 'model_version': summary['model_version'],
            'checked_legal_states': len(oracle), 'sdk_int8_preflight': fits_sdk,
            'q2_optimum': {'id': source[0]['id'], 'A': source[0]['A'], 'B': source[0]['B'], 'V_hat': low},
            'hardware_format': {'shape': list(hardware.shape), 'min_coefficient': int(hardware.min()), 'max_coefficient': int(hardware.max())},
            'sample_checks': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='*', type=Path)
    parser.add_argument('--write-summary', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    dirs = args.directories or [root / 'experiments/q2/pool_07', root / 'experiments/q2/pool_11']
    try:
        import kaiwu as kw
    except ImportError:
        kw = None
    if len(dirs) == 1 and args.write_summary is None:
        res = audit(root, dirs[0].resolve(), kw=kw)
    else:
        res = {json.loads((d / 'run_manifest.json').read_bytes())['pool']: audit(root, d.resolve(), kw=kw) for d in dirs}
    if args.write_summary is not None:
        args.write_summary.write_text(json.dumps(res, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()
