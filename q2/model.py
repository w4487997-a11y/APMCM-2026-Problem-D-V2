"""Build the formal Q2 matrix from a versioned V2 manifest-bound prediction pool."""

import csv
import json
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / 'handoff' / 'v2' / 'manifest.json'
FILES = {'07': '07_castelli_q2_pool.csv', '11': '11_castelli_q2_pool_blind.csv'}
IDENTITY = ('id', 'formula', 'A', 'B', 'X', 'a_eq_b')
TOL = 1e-8


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


@dataclass
class Pool:
    code: str
    rows: list
    axes: tuple
    cells: dict
    raw: np.ndarray
    scaled: np.ndarray
    legal: np.ndarray
    version: str
    provenance: dict


def load_pool(code, manifest_path=DEFAULT_MANIFEST):
    manifest_path = Path(manifest_path).resolve()
    manifest = json.loads(manifest_path.read_bytes())
    output = manifest['outputs'][code]
    data = ROOT / '2026 APMCM Problem D/date'
    official_path = data / FILES[code]
    full_path = data / FILES['07']
    prediction = ROOT / manifest['export_root'] / output['file']
    for path, expected in ((official_path, manifest['inputs'][code]['sha256']),
                           (full_path, manifest['inputs']['07']['sha256']),
                           (prediction, output['sha256'])):
        if digest(path) != expected:
            raise ValueError(f'Frozen input hash differs: {path.name}')
    rows, official = read_rows(prediction), read_rows(official_path)
    axes = tuple(sorted({r[name] for r in read_rows(full_path)}) for name in ('A', 'B'))
    versions = {r['model_version'] for r in rows}
    if len(versions) != 1 or any(len(axis) != 52 for axis in axes) or axes[0] != axes[1]:
        raise ValueError('Expected a single model version and the two complete 52-element axes')
    version = versions.pop()
    if manifest['model_training'][version]['train_splits'] != ['02', '03']:
        raise ValueError('Q2 needs the model fitted on 02 and 03')
    if len(rows) != len(official) or len(rows) != {'07': 2704, '11': 529}[code]:
        raise ValueError('Candidate count disagrees with the official pool')
    axis_indices = tuple({value: i for i, value in enumerate(axis)} for axis in axes)
    raw = np.zeros(tuple(map(len, axes)))
    legal = np.zeros(raw.shape, dtype=bool)
    cells = {}
    ids = set()
    for score, source in zip(rows, official):
        v = float(score['V_hat'])
        ij = tuple(index[score[site]] for site, index in zip(('A', 'B'), axis_indices))
        if (any(score[k] != source[k] for k in IDENTITY) or score['X'] != 'NO2'
                or (score['pool'], score['source_pool']) != (code, code) or not np.isfinite(v)
                or v < 0 or ij in cells or int(score['id']) in ids):
            raise ValueError(f'Invalid or duplicate frozen Q2 candidate: {score["id"]}')
        ids.add(int(score['id']))
        cells[ij] = score
        raw[ij], legal[ij] = v, True
    minimum, maximum = float(raw[legal].min()), float(raw[legal].max())
    scaled = np.full(raw.shape, 2.0)
    scaled[legal] = (raw[legal] - minimum) / (maximum - minimum) if maximum > minimum else 0.0
    provenance = {path.relative_to(ROOT).as_posix(): digest(path) for path in
                  dict.fromkeys((official_path, full_path, prediction, manifest_path))}
    return Pool(code, rows, axes, cells, raw, scaled, legal, version, provenance)


def make_qubo(cost, penalty):
    """Store each quadratic term once in the upper triangle."""
    n_a, n_b = cost.shape
    q = np.zeros((n_a + n_b, n_a + n_b))
    for block in (slice(0, n_a), slice(n_a, n_a + n_b)):
        size = block.stop - block.start
        q[block, block] = np.triu(np.full((size, size), 2 * penalty), 1) - penalty * np.eye(size)
    q[:n_a, n_a:] = cost
    return q, 2 * penalty


def one_hot(coordinates, shape):
    coords = np.asarray(coordinates, dtype=np.int64)
    bits = np.zeros((len(coords), sum(shape)), dtype=np.int8)
    bits[np.arange(len(coords)), coords[:, 0]] = 1
    bits[np.arange(len(coords)), shape[0] + coords[:, 1]] = 1
    return bits


def energy(matrix, states):
    return np.einsum('...i,ij,...j->...', states, matrix, states, optimize=True)


def toy_audit():
    states = np.asarray(list(product((0, 1), repeat=4)), dtype=np.int8)
    passed = []
    for case, cost, best in (('full', [[.1, .8], [.4, .6]], (0, 0)),
                             ('masked_original_winner', [[2., .8], [.4, .6]], (1, 0))):
        cost = np.array(cost)
        q, offset = make_qubo(cost, 2.0)
        direct = np.array([sum(cost[i, j] * x[i] * x[2 + j] for i, j in product(range(2), repeat=2))
                           + 2 * (sum(x[:2]) - 1) ** 2 + 2 * (sum(x[2:]) - 1) ** 2 for x in states])
        matrix = energy(q, states) + offset
        if not np.allclose(matrix, direct, rtol=0, atol=TOL) or not np.array_equal(
                states[np.argmin(matrix)], one_hot([best], (2, 2))[0]):
            raise ValueError(f'Toy audit failed: {case}')
        passed.append({'case': case, 'states_checked': 16, 'winning_pair_indices': best,
                       'maximum_residual': float(np.max(abs(matrix - direct)))})
    return passed


def export_qubo(pool, out, q, offset, coordinates, bits):
    raw, scaled = pool.raw[pool.legal], pool.scaled[pool.legal]
    reconstructed = energy(q, bits) + offset
    if not np.allclose(reconstructed, scaled, rtol=0, atol=TOL) or not np.array_equal(
            raw == raw.min(), np.isclose(reconstructed, reconstructed.min(), rtol=0, atol=TOL)):
        raise ValueError('Floating QUBO changes legal energies or the set of optima')
    best = int(np.argmin(raw))
    order = sorted(range(len(coordinates)), key=lambda i: (raw[i], int(pool.cells[coordinates[i]]['id'])))
    oracle = []
    for rank, i in enumerate(order, 1):
        row = pool.cells[coordinates[i]]
        oracle.append({'rank': rank, **row, 'scaled_cost': scaled[i], 'qubo_energy': reconstructed[i]})
    write_csv(out / 'q2_oracle.csv', oracle)
    axis_names = ('A', 'B')
    names = [[f'{site}_{symbol}' for symbol in elements] for site, elements in zip(axis_names, pool.axes)]
    mapping = [{'variable': name, 'assignments': {site: symbol}, 'role': 'decision'}
               for site, group, symbols in zip(axis_names, names, pool.axes) for name, symbol in zip(group, symbols)]
    groups = [{'name': name, 'size': len(group), 'variables': group, 'constraint': 'one_hot'}
              for name, group in zip(axis_names, names)]
    scaling = {'axes': [{'name': name, 'candidates': values} for name, values in zip(axis_names, pool.axes)],
               'method': 'lookup', 'raw_sense': 'minimize', 'recovery': 'raw_cost_lookup',
               'rule': 'min-max on legal cells; zero if constant; illegal cells use 2 and raw placeholder 0',
               'min_v_hat': float(raw.min()), 'max_v_hat': float(raw.max())}
    reference = {'decision': bits[best].tolist(), 'full_energy': float(scaled[best]),
                 'raw_material_cost': float(raw[best]), 'method': 'enumeration of legal rows'}
    penalties = {'lambda_A': 2.0, 'lambda_B': 2.0, 'illegal_cost': 2.0}
    np.savez_compressed(out / 'q2_qubo.npz', Q=q, offset=offset, raw_cost=pool.raw, scaled_cost=pool.scaled,
                        legal_mask=pool.legal, variable_names=np.array(names[0] + names[1]),
                        schema_version='0.1', problem_id=f'Q2_pool_{pool.code}', encoding_type='factorized_one_hot',
                        variable_mapping=json.dumps(mapping), group_sizes=json.dumps(groups),
                        scaling_parameters=json.dumps(scaling), penalty_parameters=json.dumps(penalties),
                        reference_optimum=json.dumps(reference), ext_pool=pool.code, ext_model_version=pool.version)
    write_json(out / 'q2_mapping.json', {'pool': pool.code, 'X': 'NO2', 'model_version': pool.version,
                                         'variables': mapping, 'groups': groups, 'scaling': scaling,
                                         'penalties': penalties, 'source_sha256': pool.provenance})
    write_json(out / 'q2_energy_audit.json', {'status': 'PASS', 'pool': pool.code, 'toy': toy_audit(),
              'checked_legal_states': len(coordinates), 'retained_a_eq_b': int(np.trace(pool.legal)),
              'maximum_absolute_residual': float(max(abs(reconstructed - scaled))), 'absolute_tolerance': TOL,
              'optimum_ids': [int(pool.cells[coordinates[i]]['id']) for i in order if raw[i] == raw.min()],
              'minimum_illegal_energy_lower_bound': 2, 'minimum_legal_energy': float(scaled.min()),
              'nonzero_qubo_couplings': int(np.count_nonzero(np.triu(q, 1)))})
