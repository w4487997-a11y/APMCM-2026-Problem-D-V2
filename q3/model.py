"""Frozen-input Q3 model with independent enumeration and small-state audits against V2 handoff."""

import json
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

from q2.model import (
    DEFAULT_MANIFEST,
    IDENTITY,
    ROOT,
    TOL,
    digest,
    energy,
    make_qubo,
    one_hot,
    read_rows,
    write_csv,
    write_json,
)


FAMILIES = ('O3', 'NO2', 'FO2')
CASES = {'08': ('08_castelli_q3_pool.csv', 8112), '12': ('12_castelli_q3_pool_blind.csv', 1587)}


@dataclass
class Pool:
    code: str
    ax: tuple
    b: tuple
    cells: dict
    legal: np.ndarray
    raw: np.ndarray
    scaled: np.ndarray
    version: str
    sources: dict

    def coordinates(self):
        return [tuple(row) for row in np.argwhere(self.legal)]


def load_pool(code, manifest_path=DEFAULT_MANIFEST):
    manifest_path = Path(manifest_path).resolve()
    manifest = json.loads(manifest_path.read_bytes())
    output = manifest['outputs'][code]
    rawdir = ROOT / '2026 APMCM Problem D/date'
    official_path = rawdir / CASES[code][0]
    full_path = rawdir / CASES['08'][0]
    prediction = ROOT / manifest['export_root'] / output['file']
    inputs = {official_path: manifest['inputs'][code]['sha256'], full_path: manifest['inputs']['08']['sha256'],
              prediction: output['sha256']}
    for path, sha in inputs.items():
        if digest(path) != sha:
            raise ValueError(f'Input SHA-256 mismatch: {path.name}')
    official, scores = read_rows(official_path), read_rows(prediction)
    if len(scores) != len(official) or len(scores) != CASES[code][1]:
        raise ValueError('Unexpected pool size')
    full = official if code == '08' else read_rows(full_path)
    a, b = (tuple(sorted({r[s] for r in full})) for s in ('A', 'B'))
    ax = tuple(product(a, FAMILIES))
    versions = {r['model_version'] for r in scores}
    if len(ax) != 156 or len(b) != 52 or a != b or len(versions) != 1:
        raise ValueError('Invalid model version or elemental axes')
    model = versions.pop()
    if manifest['model_training'][model]['train_splits'] != ['02', '03']:
        raise ValueError('Unexpected Q2/Q3 surrogate training splits')
    ax_position, b_position = ({value: i for i, value in enumerate(axis)} for axis in (ax, b))
    raw = np.zeros((len(ax), len(b)))
    legal = np.zeros_like(raw, dtype=bool)
    cells, ids = {}, set()
    for source, row in zip(official, scores, strict=True):
        key = ax_position[row['A'], row['X']], b_position[row['B']]
        score, identifier = float(row['V_hat']), int(row['id'])
        if (any(row[k] != source[k] for k in IDENTITY) or (row['pool'], row['source_pool']) != (code, code)
                or not np.isfinite(score) or score < 0 or key in cells or identifier in ids):
            raise ValueError(f'Invalid candidate row {identifier}')
        ids.add(identifier)
        cells[key] = row
        raw[key], legal[key] = score, True
    lo, hi = raw[legal].min(), raw[legal].max()
    scaled = np.full_like(raw, 2.0)
    scaled[legal] = (raw[legal] - lo) / (hi - lo) if hi > lo else 0.
    sources = {p.relative_to(ROOT).as_posix(): sha for p, sha in {**inputs, manifest_path: digest(manifest_path)}.items()}
    return Pool(code, ax, b, cells, legal, raw, scaled, model, sources)


def toy_audit(kw):
    shape = (6, 2)
    states = np.asarray(list(product((0, 1), repeat=sum(shape))), dtype=np.int8)
    cost = np.arange(12, dtype=float).reshape(shape) / 11
    results = []
    for case, winner in (('all_legal', (0, 0)), ('mask_first_winner', (0, 1))):
        if case == 'mask_first_winner':
            cost[0, 0] = 2.
        q, offset = make_qubo(cost, 2.)
        left, right = states[:, :6], states[:, 6:]
        reference = ((left @ cost) * right).sum(1) + 2 * (left.sum(1) - 1) ** 2 + 2 * (right.sum(1) - 1) ** 2
        energies = energy(q, states) + offset
        residual = float(np.max(abs(energies - reference)))
        j, bias = kw.core.qubo_matrix_to_ising_matrix(q.copy(), decimal=False)
        spins = np.column_stack((2 * states - 1, np.ones(len(states))))
        both = np.vstack((spins, -spins))
        spin_residual = float(np.max(abs(-energy(j, both) + bias + offset - np.tile(reference, 2))))
        if max(residual, spin_residual) > TOL or not np.array_equal(states[energies.argmin()], one_hot([winner], shape)[0]):
            raise ValueError(f'Q3 toy case failed: {case}')
        results.append({'case': case, 'binary_states': len(states), 'spin_states': len(both),
                        'winning_ax_b': winner, 'winning_a_x_b': (winner[0] // 3, winner[0] % 3, winner[1]),
                        'maximum_qubo_error': residual, 'maximum_ising_error': spin_residual})
    return results


def export_model(kw, pool, out):
    q, offset = make_qubo(pool.scaled, 2.)
    coords = pool.coordinates()
    ids = np.asarray([int(pool.cells[ij]['id']) for ij in coords])
    bits = one_hot(coords, pool.legal.shape)
    reconstructed = energy(q, bits) + offset
    scaled, raw = pool.scaled[pool.legal], pool.raw[pool.legal]
    order = np.lexsort((ids, raw))
    minimum = reconstructed == reconstructed.min()
    if not np.allclose(reconstructed, scaled, rtol=0, atol=TOL) or not np.array_equal(minimum, raw == raw.min()):
        raise ValueError('Floating energies or minimizers disagree with frozen predictions')
    write_csv(out / 'q3_oracle.csv', [{'rank': r, **pool.cells[coords[i]], 'scaled_cost': scaled[i],
              'qubo_energy': reconstructed[i]} for r, i in enumerate(order, 1)])
    mapping = [{'index': i, 'group': 'U', 'A': a, 'X': x} for i, (a, x) in enumerate(pool.ax)]
    mapping += [{'index': i + len(pool.ax), 'group': 'B', 'B': b} for i, b in enumerate(pool.b)]
    write_json(out / 'q3_mapping.json', {'pool': pool.code, 'model_version': pool.version, 'variables': mapping,
               'groups': {'U': 156, 'B': 52}, 'Q': 'upper triangular, E=x.T@Q@x+offset', 'offset': offset,
               'scaling': {'lo': float(raw.min()), 'hi': float(raw.max()), 'illegal': 2., 'illegal_raw_placeholder': 0.}})
    np.savez_compressed(out / 'q3_qubo.npz', Q=q, offset=offset, raw_cost=pool.raw, scaled_cost=pool.scaled,
                        legal_mask=pool.legal, ax_A=[a for a, _ in pool.ax], ax_X=[x for _, x in pool.ax], B=pool.b,
                        schema_version='q3-1', pool=pool.code, model_version=pool.version)
    write_json(out / 'q3_energy_audit.json', {'status': 'PASS', 'toy': toy_audit(kw), 'checked_legal_states': len(coords),
               'retained_a_eq_b': sum(r['A'] == r['B'] for r in pool.cells.values()),
               'max_qubo_residual': float(max(abs(reconstructed - scaled))), 'absolute_tolerance': TOL,
               'nonzero_qubo_couplings': int(np.count_nonzero(np.triu(q, 1))),
               'minimum_illegal_lower_bound': 2., 'optimum_ids': ids[raw == raw.min()].tolist()})
    return q, offset, bits, ids
