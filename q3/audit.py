"""Reconstruct Q3 legal energies, integer bounds, and archived solver decodes."""

import argparse
import json
from pathlib import Path

import numpy as np

from q2.model import ROOT, TOL, digest, read_rows


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit(out, kw=None):
    manifest = json.loads((out / 'run_manifest.json').read_bytes())
    for base, key in ((ROOT, 'inputs_sha256'), (ROOT, 'source_sha256'), (out, 'artifacts_sha256')):
        for name, expected in manifest[key].items():
            require(digest(base / name) == expected, f'SHA-256 mismatch: {name}')
    source_path = next(
        ROOT / name for name in manifest['inputs_sha256']
        if name.endswith('/q3_pool_predictions.csv') or name.endswith('/q3_blind_predictions.csv')
    )
    source = sorted(read_rows(source_path), key=lambda r: (float(r['V_hat']), int(r['id'])))
    lookup = {(r['A'], r['B'], r['X']): r for r in source}
    oracle = read_rows(out / 'q3_oracle.csv')
    require(len(source) == len(lookup) and [r['id'] for r in source] == [r['id'] for r in oracle], 'Oracle order differs')
    with np.load(out / 'q3_qubo.npz', allow_pickle=False) as data:
        a, x, b, q, mask, cost, raw = (data[k] for k in ('ax_A', 'ax_X', 'B', 'Q', 'legal_mask', 'scaled_cost', 'raw_cost'))
        offset = float(data['offset'])
    n_u, n_b = len(a), len(b)
    require((n_u, n_b) == (156, 52) and q.shape == (208, 208) and offset == 4, 'Q3 shape or offset differs')
    lo, hi = float(source[0]['V_hat']), float(source[-1]['V_hat'])
    legal_count = 0
    for i, j in np.ndindex(mask.shape):
        row = lookup.get((a[i], b[j], x[i]))
        require(bool(row) == bool(mask[i, j]), 'Wrong legal mask entry')
        legal_count += bool(row)
        if row:
            value = float(row['V_hat'])
            scaled = (value - lo) / (hi - lo) if hi > lo else 0
            require(raw[i, j] == value and cost[i, j] == scaled, 'Wrong lookup or scaled cost')
        else:
            require(cost[i, j] == 2, 'Wrong illegal one-hot cost')
    require(legal_count == len(source) and np.array_equal(q[:n_u, n_u:], cost) and not np.any(np.tril(q, -1)),
            'QUBO cross block disagrees with the table')
    for block in (q[:n_u, :n_u], q[n_u:, n_u:]):
        require(np.all(block.diagonal() == -2) and np.all(block[np.triu_indices(len(block), 1)] == 4), 'Wrong squared penalty')
    u, bv = np.where(mask)
    states = np.full((len(u), 209), -1.)
    states[np.arange(len(u)), u] = 1
    states[np.arange(len(u)), n_u + bv] = 1
    states[:, -1] = 1
    with np.load(out / 'ising_float.npz', allow_pickle=False) as data:
        j_float = data['J']
        reference = -((states @ j_float) * states).sum(1) + float(data['bias']) + float(data['qubo_offset'])
    require(np.allclose(reference, cost[mask], atol=TOL, rtol=0), 'Float Ising energy mismatch')
    with np.load(out / 'ising_int8.npz', allow_pickle=False) as data:
        direct = data['direct']
        adapted = data['recommended']
        quantum = data['quantized_cost']
        q_integer = data['matched_qubo']
        quantized_energy = -((states @ adapted) * states).sum(1) / float(data['recommended_scale']) + float(data['bias']) + float(data['offset'])
        integer_offset = float(data['offset'])
    text = np.loadtxt(out / 'ising_hardware_int8.csv', delimiter=',', dtype=int)
    require(np.array_equal(text, adapted) and np.array_equal(text, text.T) and not np.any(text.diagonal()) and
            -128 <= text.min() <= text.max() <= 127, 'Malformed int8 hardware matrix')
    fits_sdk = None
    if kw is not None:
        fits_sdk = bool(np.array_equal(text, kw.preprocess.adjust_ising_matrix_precision(text.astype(float), bit_width=8)))
        require(fits_sdk, 'Kaiwu adjusted the recommended integer matrix')
    require(np.array_equal(quantized_energy, quantum[mask]) and np.array_equal(quantum[mask] == 0, cost[mask] == 0),
            'Integer optimum or legal energies differ')
    precision = json.loads((out / 'precision_selection.json').read_bytes())
    expected_cost = np.where(mask, np.ceil(precision['level'] * cost), 1)
    require(np.array_equal(expected_cost, quantum), 'Integer cost lookup differs')
    q_recovered = np.triu(-text[:-1, :-1], 1).astype(float)
    q_recovered[np.diag_indices(208)] = -(text[:-1, -1] - text[:-1, :-1].sum(1)) / 2
    require(np.array_equal(q_recovered, q_integer) and integer_offset == 1.5, 'Integer binary coefficients differ')
    require(np.array_equal(q_recovered[:n_u, n_u:], quantum - 3), 'Balance-term cross block differs')
    for block, diag, coupling in ((q_recovered[:n_u, :n_u], 2.5, 1), (q_recovered[n_u:, n_u:], -1, 8)):
        require(np.all(block.diagonal() == diag) and np.all(block[np.triu_indices(len(block), 1)] == coupling),
                'Integer one-hot penalty coefficients differ')
    zeros = int((quantum == 0).sum())
    twice_bound = min(2, min((m - 1) ** 2 + 8 * (bcount - 1) ** 2 - 6 * (m - 1) * (bcount - 1) + 2 * max(0, m * bcount - zeros)
                          for m in range(n_u + 1) for bcount in range(n_b + 1) if (m, bcount) != (1, 1)))
    require(twice_bound > 0 and twice_bound / 2 == precision['certified_illegal_lower_bound'], 'Illegality certificate differs')
    decoded = read_rows(out / 'decoded_samples.csv')
    report = json.loads((out / 'solver_summary.json').read_bytes())['configurations']
    result = {}
    for name, matrix in (('float', j_float), ('direct_int8', direct), ('certified_int8', adapted)):
        with np.load(out / f'samples_raw/{name}.npz', allow_pickle=False) as data:
            spins, sdk, seed, idx = (data[k] for k in ('spins', 'sdk_energy', 'seed', 'sample_index'))
        require(np.isin(spins, (-1, 1)).all() and np.allclose(-((spins @ matrix.astype(float)) * spins).sum(1), sdk, rtol=0, atol=TOL),
                f'Archived SDK energy mismatch: {name}')
        records = (row for row in decoded if row['configuration'] == name)
        legal = hits = 0
        for s, e, runid, j, row in zip(spins, sdk, seed, idx, records, strict=True):
            require((int(row['seed']), int(row['sample_index']), float(row['ising_energy'])) == (runid, j, e), 'SDK row order differs')
            left = np.flatnonzero(s[:n_u] == s[-1])
            right = np.flatnonzero(s[n_u:-1] == s[-1])
            expected = lookup.get((a[left[0]], b[right[0]], x[left[0]])) if len(left) == len(right) == 1 else None
            require(bool(expected) == (row['legal'] == 'True'), 'SDK legality differs')
            if expected:
                legal += 1
                hits += float(expected['V_hat']) == lo
                require(all(expected[k] == row[k] for k in ('id', 'A', 'B', 'X'))
                        and float(expected['V_hat']) == float(row['V_hat']), 'SDK material decode differs')
        checked = report[name]
        require((len(spins), legal, hits) == (checked['raw_samples'], checked['legal_samples'], checked['oracle_hits']),
                'SDK summary differs')
        result[name] = {'checked_raw_samples': len(spins), 'legal': legal, 'hits': hits}
    return {'status': 'PASS', 'pool': manifest['pool'], 'model_version': manifest['model_version'],
            'checked_legal_states': legal_count, 'sdk_int8_preflight': fits_sdk,
            'integer_illegal_lower_bound': twice_bound / 2,
            'oracle': {k: source[0][k] for k in ('id', 'formula', 'A', 'B', 'X', 'V_hat')}, 'samples': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    args = parser.parse_args()
    try:
        import kaiwu as kw
    except ImportError:
        kw = None
    print(json.dumps(audit(args.result.resolve(), kw), indent=2))


if __name__ == '__main__':
    main()
