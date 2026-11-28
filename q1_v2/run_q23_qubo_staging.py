"""Run Kaiwu SDK QUBO/Ising builds, int8 certification, 30-seed SA solving, and independent audits on Q2/Q3 V2 staging pools."""

import argparse
import csv
import json
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np


V2_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = V2_ROOT.parent
APMCMDQ1_ROOT = WORKSPACE_ROOT / 'apmcmdq1'

TOL = 1e-8
Q2_FILES = {'07': '07_castelli_q2_pool.csv', '11': '11_castelli_q2_pool_blind.csv'}
Q3_FAMILIES = ('O3', 'NO2', 'FO2')
Q3_CASES = {'08': ('08_castelli_q3_pool.csv', 8112), '12': ('12_castelli_q3_pool_blind.csv', 1587)}
IDENTITY = ('id', 'formula', 'A', 'B', 'X', 'a_eq_b')


@dataclass
class StagedQ2Pool:
    code: str
    rows: list
    axes: tuple
    cells: dict
    raw: np.ndarray
    scaled: np.ndarray
    legal: np.ndarray
    version: str
    provenance: dict


@dataclass
class StagedQ3Pool:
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


@contextmanager
def _scoped_apmcmdq1_q23():
    """Temporarily load canonical main q2/q3 runners without leaving sys.path/sys.modules side effects."""
    saved_path = list(sys.path)
    saved_mods = {k: v for k, v in sys.modules.items() if k == 'q2' or k.startswith('q2.') or k == 'q3' or k.startswith('q3.')}
    for k in list(saved_mods):
        sys.modules.pop(k, None)
    sys.path.insert(0, str(APMCMDQ1_ROOT))
    try:
        from q2 import run as q2_run_mod
        from q3 import run as q3_run_mod
        yield q2_run_mod, q3_run_mod
    finally:
        for k in [name for name in list(sys.modules) if name == 'q2' or name.startswith('q2.') or name == 'q3' or name.startswith('q3.')]:
            sys.modules.pop(k, None)
        sys.modules.update(saved_mods)
        sys.path[:] = saved_path


DEFAULT_STAGING_ROOT = V2_ROOT / 'experiments' / 'q1_v2' / 'v2_09_q23_staging'


def _digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _read_rows(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def load_staged_q2_pool(code, manifest_path):
    """Mirror q2.model.load_pool against an isolated V2 staging manifest without touching main handoff."""
    manifest_path = Path(manifest_path).resolve()
    manifest = json.loads(manifest_path.read_bytes())
    output = manifest['outputs'][code]
    data_dir = V2_ROOT / '2026 APMCM Problem D' / 'date'
    official_path = data_dir / Q2_FILES[code]
    full_path = data_dir / Q2_FILES['07']
    prediction_path = V2_ROOT / manifest['export_root'] / output['file']

    for path, expected in (
        (official_path, manifest['inputs'][code]['sha256']),
        (full_path, manifest['inputs']['07']['sha256']),
        (prediction_path, output['sha256']),
    ):
        if _digest(path) != expected:
            raise ValueError(f'Staged Q2 input hash differs: {path.name}')

    rows = _read_rows(prediction_path)
    official_rows = _read_rows(official_path)
    axes = tuple(sorted({r[name] for r in _read_rows(full_path)}) for name in ('A', 'B'))
    versions = {r['model_version'] for r in rows}
    if len(versions) != 1 or any(len(axis) != 52 for axis in axes) or axes[0] != axes[1]:
        raise ValueError('Expected single model version and two complete 52-element axes')
    version_name = versions.pop()
    if manifest['model_training'][version_name]['train_splits'] != ['02', '03']:
        raise ValueError('Q2 needs the surrogate fitted on 02 and 03')
    if len(rows) != len(official_rows) or len(rows) != {'07': 2704, '11': 529}[code]:
        raise ValueError('Candidate count disagrees with official Q2 pool')

    axis_indices = tuple({value: i for i, value in enumerate(axis)} for axis in axes)
    raw = np.zeros(tuple(map(len, axes)))
    legal = np.zeros(raw.shape, dtype=bool)
    cells = {}
    ids = set()
    for score, source in zip(rows, official_rows):
        v = float(score['V_hat'])
        ij = tuple(index[score[site]] for site, index in zip(('A', 'B'), axis_indices))
        if (
            any(score[k] != source[k] for k in IDENTITY)
            or score['X'] != 'NO2'
            or (score['pool'], score['source_pool']) != (code, code)
            or not np.isfinite(v)
            or v < 0
            or ij in cells
            or int(score['id']) in ids
        ):
            raise ValueError(f'Invalid or duplicate staged Q2 candidate: {score["id"]}')
        ids.add(int(score['id']))
        cells[ij] = score
        raw[ij], legal[ij] = v, True

    minimum, maximum = float(raw[legal].min()), float(raw[legal].max())
    scaled = np.full(raw.shape, 2.0)
    scaled[legal] = (raw[legal] - minimum) / (maximum - minimum) if maximum > minimum else 0.0
    provenance = {
        path.relative_to(V2_ROOT).as_posix(): _digest(path)
        for path in dict.fromkeys((official_path, full_path, prediction_path, manifest_path))
    }
    return StagedQ2Pool(code, rows, axes, cells, raw, scaled, legal, version_name, provenance)


def load_staged_q3_pool(code, manifest_path):
    """Mirror q3.model.load_pool against an isolated V2 staging manifest without touching main handoff."""
    manifest_path = Path(manifest_path).resolve()
    manifest = json.loads(manifest_path.read_bytes())
    output = manifest['outputs'][code]
    raw_dir = V2_ROOT / '2026 APMCM Problem D' / 'date'
    official_path = raw_dir / Q3_CASES[code][0]
    full_path = raw_dir / Q3_CASES['08'][0]
    prediction_path = V2_ROOT / manifest['export_root'] / output['file']

    inputs = {
        official_path: manifest['inputs'][code]['sha256'],
        full_path: manifest['inputs']['08']['sha256'],
        prediction_path: output['sha256'],
    }
    for path, sha in inputs.items():
        if _digest(path) != sha:
            raise ValueError(f'Staged Q3 input SHA-256 mismatch: {path.name}')

    official_rows = _read_rows(official_path)
    scores = _read_rows(prediction_path)
    if len(scores) != len(official_rows) or len(scores) != Q3_CASES[code][1]:
        raise ValueError('Unexpected Q3 pool size')

    full = official_rows if code == '08' else _read_rows(full_path)
    a, b = (tuple(sorted({r[s] for r in full})) for s in ('A', 'B'))
    ax = tuple((ai, xi) for ai in a for xi in Q3_FAMILIES)
    versions = {r['model_version'] for r in scores}
    if len(ax) != 156 or len(b) != 52 or a != b or len(versions) != 1:
        raise ValueError('Invalid Q3 model version or elemental axes')
    model_name = versions.pop()
    if manifest['model_training'][model_name]['train_splits'] != ['02', '03']:
        raise ValueError('Unexpected Q2/Q3 surrogate training splits')

    ax_pos, b_pos = ({value: i for i, value in enumerate(axis)} for axis in (ax, b))
    raw = np.zeros((len(ax), len(b)))
    legal = np.zeros_like(raw, dtype=bool)
    cells, ids = {}, set()
    for source, row in zip(official_rows, scores, strict=True):
        key = ax_pos[row['A'], row['X']], b_pos[row['B']]
        score, identifier = float(row['V_hat']), int(row['id'])
        if (
            any(row[k] != source[k] for k in IDENTITY)
            or (row['pool'], row['source_pool']) != (code, code)
            or not np.isfinite(score)
            or score < 0
            or key in cells
            or identifier in ids
        ):
            raise ValueError(f'Invalid candidate row {identifier}')
        ids.add(identifier)
        cells[key] = row
        raw[key], legal[key] = score, True

    lo, hi = raw[legal].min(), raw[legal].max()
    scaled = np.full_like(raw, 2.0)
    scaled[legal] = (raw[legal] - lo) / (hi - lo) if hi > lo else 0.0
    sources = {
        p.relative_to(V2_ROOT).as_posix(): sha
        for p, sha in {**inputs, manifest_path: _digest(manifest_path)}.items()
    }
    return StagedQ3Pool(code, ax, b, cells, legal, raw, scaled, model_name, sources)


def audit_staged_q2(out, manifest_path, kw=None):
    """Run all q2.audit mathematical, integer-QUBO recovery, Kaiwu preflight, and decode assertions on staging."""
    manifest = json.loads(Path(manifest_path).read_bytes())
    summary = json.loads((out / 'run_manifest.json').read_bytes())
    for base, hashes in (
        (V2_ROOT, summary['inputs_sha256']),
        (APMCMDQ1_ROOT, summary['run_source_sha256']),
        (out, summary['artifacts_sha256']),
    ):
        for name, expected in hashes.items():
            _require(_digest(base / name) == expected, f'Hash mismatch: {name}')

    mapping = json.loads((out / 'q2_mapping.json').read_bytes())
    axes = [a['candidates'] for a in mapping['scaling']['axes']]
    n = len(axes[0])
    by_name = [{name: i for i, name in enumerate(axis)} for axis in axes]
    oracle = _read_rows(out / 'q2_oracle.csv')
    code = summary['pool']
    prediction_rel = f"{manifest['export_root']}/{manifest['outputs'][code]['file']}"
    _require(prediction_rel in summary['inputs_sha256'], f'Missing prediction input provenance: {prediction_rel}')
    source = sorted(_read_rows(V2_ROOT / prediction_rel), key=lambda row: (float(row['V_hat']), int(row['id'])))
    _require([r['id'] for r in oracle] == [r['id'] for r in source], 'Oracle does not match staged scores')
    expected_keys = {(r['A'], r['B']): r for r in source}
    _require(len(expected_keys) == len(source), 'Staged ordered pairs repeat')

    with np.load(out / 'q2_qubo.npz', allow_pickle=False) as q2:
        q, offset, mask = q2['Q'], float(q2['offset']), q2['legal_mask']
        _require(q.shape == (2 * n, 2 * n) and offset == 4 and not np.any(np.tril(q, -1)), 'Invalid QUBO format')
        expected = np.full(mask.shape, 2.0)
        low, high = float(source[0]['V_hat']), float(source[-1]['V_hat'])
        for (a, b), r in expected_keys.items():
            i, j = by_name[0][a], by_name[1][b]
            raw = float(r['V_hat'])
            _require(mask[i, j] and q2['raw_cost'][i, j] == raw, 'Material lookup differs')
            expected[i, j] = (raw - low) / (high - low) if high > low else 0.0
        _require(int(mask.sum()) == len(oracle), 'Legal mask contains an extra candidate')
        _require(np.array_equal(q[:n, n:], expected), 'Cross-block scale or illegal cost differs')
        for start in (0, n):
            block = q[start:start + n, start:start + n]
            _require(np.all(block.diagonal() == -2) and np.all(block[np.triu_indices(n, 1)] == 4), 'Incorrect one-hot expansion')

    with np.load(out / 'ising_float.npz', allow_pickle=False) as f, np.load(out / 'ising_int8.npz', allow_pickle=False) as i_f:
        matrices = {'float': f['J'], 'direct_int8': i_f['direct'].astype(float), 'certified_int8': i_f['recommended'].astype(float)}
    hardware = np.loadtxt(out / 'ising_hardware_int8.csv', delimiter=',', dtype=int)
    _require(
        np.array_equal(hardware, matrices['certified_int8'])
        and np.array_equal(hardware, hardware.T)
        and not np.any(hardware.diagonal())
        and -128 <= hardware.min() <= hardware.max() <= 127,
        'Invalid hardware CSV transport',
    )
    fits_sdk = None
    if kw is not None:
        fits_sdk = bool(np.array_equal(hardware, kw.preprocess.adjust_ising_matrix_precision(hardware.astype(float), bit_width=8)))
        _require(fits_sdk, 'Kaiwu adjusted the Q2 recommended integer matrix')

    legal = np.argwhere(mask)
    states = np.full((len(legal), 2 * n + 1), -1.0)
    states[:, -1] = 1
    states[np.arange(len(legal)), legal[:, 0]] = 1
    states[np.arange(len(legal)), n + legal[:, 1]] = 1
    fj = matrices['float']
    float_energy = -((states @ fj) * states).sum(axis=1)
    _require(np.allclose(float_energy - float_energy.min(), expected[mask], rtol=0, atol=1e-8), 'Floating comparison fails on a legal state')
    h_energy = -((states @ hardware) * states).sum(axis=1)
    _require(np.array_equal(h_energy == h_energy.min(), expected[mask] == 0), 'Integer optimum set changes')

    precision = json.loads((out / 'precision_selection.json').read_bytes())
    selected = precision['selected']
    levels = int(selected['configuration'].split('_')[1])
    integer_cost = np.where(mask, np.ceil(levels * expected), 1)
    zero_bits = -np.ones(2 * n + 1)
    zero_bits[-1] = 1
    recovered_pair = -hardware[:-1, :-1]
    recovered_diagonal = -(hardware[:-1, :-1] @ zero_bits[:-1] + hardware[:-1, -1]) / 2
    _require(
        np.all(recovered_diagonal == -0.5)
        and np.array_equal(recovered_pair[:n, n:], integer_cost)
        and all(np.all(recovered_pair[b:b + n, b:b + n][np.triu_indices(n, 1)] == 1) for b in (0, n)),
        'Q2 legality certificate does not match stored integer coefficients',
    )

    decoded = _read_rows(out / 'decoded_samples.csv')
    solver_summary = json.loads((out / 'solver_summary.json').read_bytes())['summaries']
    result = {}
    for name, j in matrices.items():
        with np.load(out / f'samples_raw/{name}.npz', allow_pickle=False) as archive:
            spins, sdk, seeds, indices = (archive[k].copy() for k in ('spins', 'sdk_energy', 'seed', 'sample_index'))
        _require(np.isin(spins, [-1, 1]).all() and np.allclose(-((spins @ j) * spins).sum(axis=1), sdk, rtol=0, atol=1e-8), f'Archived spin energy mismatch: {name}')
        selected_rows = [r for r in decoded if r['configuration'] == name]
        legal_count = hits = 0
        for s, value, seed, index, record in zip(spins, sdk, seeds, indices, selected_rows, strict=True):
            _require((int(record['seed']), int(record['sample_index']), float(record['ising_energy'])) == (seed, index, value), 'Archive and decoded rows misaligned')
            active = np.flatnonzero(s[:-1] == s[-1])
            left, right = active[active < n], active[active >= n]
            row = expected_keys.get((axes[0][left[0]], axes[1][right[0] - n])) if len(left) == len(right) == 1 else None
            _require((record['legal'] == 'True') == bool(row), 'Legal decode mismatch')
            if row:
                legal_count += 1
                hits += float(row['V_hat']) == low
                _require(row['id'] == record['id'] and float(row['V_hat']) == float(record['V_hat']), 'Material decode mismatch')
        stats = solver_summary[name]
        _require((stats['samples'], stats['legal_samples'], stats['oracle_hits']) == (len(spins), legal_count, hits), f'Solver totals disagree: {name}')
        result[name] = {
            'checked_sdk_samples': len(spins),
            'legal': legal_count,
            'feasibility_rate': legal_count / len(spins),
            'oracle_hits': int(hits),
            'oracle_hit_rate': hits / len(spins),
            'runs_with_hit': stats['runs_with_hit'],
            'runs_with_legal_sdk_min_energy': stats['runs_with_legal_sdk_min_energy'],
            'best_legal_sdk_sample': stats['best_legal_sdk_sample'],
        }

    return {
        'status': 'PASS',
        'pool': code,
        'model_version': summary['model_version'],
        'checked_legal_states': len(oracle),
        'int8_level': levels,
        'sdk_int8_preflight': fits_sdk,
        'q2_optimum': {'id': source[0]['id'], 'formula': source[0]['formula'], 'A': source[0]['A'], 'B': source[0]['B'], 'V_hat': low},
        'sample_checks': result,
    }


def audit_staged_q3(out, manifest_path, kw=None):
    """Run all q3.audit mathematical, shifted integer-QUBO recovery, bound certificate, Kaiwu preflight, and decode checks on staging."""
    manifest_in = json.loads(Path(manifest_path).read_bytes())
    run_manifest = json.loads((out / 'run_manifest.json').read_bytes())
    for base, key in ((V2_ROOT, 'inputs_sha256'), (APMCMDQ1_ROOT, 'source_sha256'), (out, 'artifacts_sha256')):
        for name, expected in run_manifest[key].items():
            _require(_digest(base / name) == expected, f'SHA-256 mismatch: {name}')

    code = run_manifest['pool']
    source_rel = f"{manifest_in['export_root']}/{manifest_in['outputs'][code]['file']}"
    _require(source_rel in run_manifest['inputs_sha256'], f'Missing Q3 prediction input provenance: {source_rel}')
    source = sorted(_read_rows(V2_ROOT / source_rel), key=lambda r: (float(r['V_hat']), int(r['id'])))
    lookup = {(r['A'], r['B'], r['X']): r for r in source}
    oracle = _read_rows(out / 'q3_oracle.csv')
    _require(len(source) == len(lookup) and [r['id'] for r in source] == [r['id'] for r in oracle], 'Oracle order differs')

    with np.load(out / 'q3_qubo.npz', allow_pickle=False) as data:
        a, x, b, q, mask, cost, raw = (data[k] for k in ('ax_A', 'ax_X', 'B', 'Q', 'legal_mask', 'scaled_cost', 'raw_cost'))
        offset = float(data['offset'])
    n_u, n_b = len(a), len(b)
    _require((n_u, n_b) == (156, 52) and q.shape == (208, 208) and offset == 4, 'Q3 shape or offset differs')
    lo, hi = float(source[0]['V_hat']), float(source[-1]['V_hat'])
    legal_count = 0
    for i, j in np.ndindex(mask.shape):
        row = lookup.get((a[i], b[j], x[i]))
        _require(bool(row) == bool(mask[i, j]), 'Wrong legal mask entry')
        legal_count += bool(row)
        if row:
            value = float(row['V_hat'])
            scaled = (value - lo) / (hi - lo) if hi > lo else 0.0
            _require(raw[i, j] == value and cost[i, j] == scaled, 'Wrong lookup or scaled cost')
        else:
            _require(cost[i, j] == 2, 'Wrong illegal one-hot cost')
    _require(legal_count == len(source) and np.array_equal(q[:n_u, n_u:], cost) and not np.any(np.tril(q, -1)), 'QUBO cross block disagrees')
    for block in (q[:n_u, :n_u], q[n_u:, n_u:]):
        _require(np.all(block.diagonal() == -2) and np.all(block[np.triu_indices(len(block), 1)] == 4), 'Wrong squared penalty')

    u, bv = np.where(mask)
    states = np.full((len(u), 209), -1.0)
    states[np.arange(len(u)), u] = 1
    states[np.arange(len(u)), n_u + bv] = 1
    states[:, -1] = 1
    with np.load(out / 'ising_float.npz', allow_pickle=False) as data:
        j_float = data['J']
        reference = -((states @ j_float) * states).sum(1) + float(data['bias']) + float(data['qubo_offset'])
    _require(np.allclose(reference, cost[mask], atol=TOL, rtol=0), 'Float Ising energy mismatch')

    with np.load(out / 'ising_int8.npz', allow_pickle=False) as data:
        direct = data['direct']
        adapted = data['recommended']
        quantum = data['quantized_cost']
        q_integer = data['matched_qubo']
        quantized_energy = -((states @ adapted) * states).sum(1) / float(data['recommended_scale']) + float(data['bias']) + float(data['offset'])
        integer_offset = float(data['offset'])

    text = np.loadtxt(out / 'ising_hardware_int8.csv', delimiter=',', dtype=int)
    _require(
        np.array_equal(text, adapted)
        and np.array_equal(text, text.T)
        and not np.any(text.diagonal())
        and -128 <= text.min() <= text.max() <= 127,
        'Malformed int8 hardware matrix',
    )
    fits_sdk = None
    if kw is not None:
        fits_sdk = bool(np.array_equal(text, kw.preprocess.adjust_ising_matrix_precision(text.astype(float), bit_width=8)))
        _require(fits_sdk, 'Kaiwu adjusted the Q3 recommended integer matrix')
    _require(np.array_equal(quantized_energy, quantum[mask]) and np.array_equal(quantum[mask] == 0, cost[mask] == 0), 'Integer optimum or legal energies differ')

    precision = json.loads((out / 'precision_selection.json').read_bytes())
    expected_cost = np.where(mask, np.ceil(precision['level'] * cost), 1)
    _require(np.array_equal(expected_cost, quantum), 'Integer cost lookup differs')

    q_recovered = np.triu(-text[:-1, :-1], 1).astype(float)
    q_recovered[np.diag_indices(208)] = -(text[:-1, -1] - text[:-1, :-1].sum(1)) / 2
    _require(np.array_equal(q_recovered, q_integer) and integer_offset == 1.5, 'Integer binary coefficients differ')
    _require(np.array_equal(q_recovered[:n_u, n_u:], quantum - 3), 'Balance-term cross block differs')
    for block, diag, coupling in ((q_recovered[:n_u, :n_u], 2.5, 1), (q_recovered[n_u:, n_u:], -1, 8)):
        _require(np.all(block.diagonal() == diag) and np.all(block[np.triu_indices(len(block), 1)] == coupling), 'Integer one-hot penalty coefficients differ')

    zeros = int((quantum == 0).sum())
    twice_bound = min(
        2,
        min(
            (m - 1) ** 2 + 8 * (bcount - 1) ** 2 - 6 * (m - 1) * (bcount - 1) + 2 * max(0, m * bcount - zeros)
            for m in range(n_u + 1)
            for bcount in range(n_b + 1)
            if (m, bcount) != (1, 1)
        ),
    )
    _require(twice_bound > 0 and twice_bound / 2 == precision['certified_illegal_lower_bound'], 'Illegality certificate differs')

    decoded = _read_rows(out / 'decoded_samples.csv')
    report = json.loads((out / 'solver_summary.json').read_bytes())['configurations']
    result = {}
    for name, matrix in (('float', j_float), ('direct_int8', direct), ('certified_int8', adapted)):
        with np.load(out / f'samples_raw/{name}.npz', allow_pickle=False) as data:
            spins, sdk, seed, idx = (data[k] for k in ('spins', 'sdk_energy', 'seed', 'sample_index'))
        _require(np.isin(spins, (-1, 1)).all() and np.allclose(-((spins @ matrix.astype(float)) * spins).sum(1), sdk, rtol=0, atol=TOL), f'Archived SDK energy mismatch: {name}')
        records = (row for row in decoded if row['configuration'] == name)
        legal = hits = 0
        for s, e, runid, j, row in zip(spins, sdk, seed, idx, records, strict=True):
            _require((int(row['seed']), int(row['sample_index']), float(row['ising_energy'])) == (runid, j, e), 'SDK row order differs')
            left = np.flatnonzero(s[:n_u] == s[-1])
            right = np.flatnonzero(s[n_u:-1] == s[-1])
            expected = lookup.get((a[left[0]], b[right[0]], x[left[0]])) if len(left) == len(right) == 1 else None
            _require(bool(expected) == (row['legal'] == 'True'), 'SDK legality differs')
            if expected:
                legal += 1
                hits += float(expected['V_hat']) == lo
                _require(all(expected[k] == row[k] for k in ('id', 'A', 'B', 'X')) and float(expected['V_hat']) == float(row['V_hat']), 'SDK material decode differs')
        checked = report[name]
        _require((len(spins), legal, hits) == (checked['raw_samples'], checked['legal_samples'], checked['oracle_hits']), 'SDK summary differs')
        result[name] = {
            'checked_raw_samples': len(spins),
            'legal': legal,
            'feasible_rate': legal / len(spins),
            'hits': hits,
            'hit_rate_all': hits / len(spins),
            'runs_with_hit': checked['runs_with_hit'],
            'runs_with_legal_sdk_minimum': checked['runs_with_legal_sdk_minimum'],
            'best_legal_sdk_sample': checked['best_legal_sdk_sample'],
        }

    return {
        'status': 'PASS',
        'pool': code,
        'model_version': run_manifest['model_version'],
        'checked_legal_states': legal_count,
        'int8_level': precision['level'],
        'sdk_int8_preflight': fits_sdk,
        'integer_illegal_lower_bound': twice_bound / 2,
        'oracle': {k: source[0][k] for k in ('id', 'formula', 'A', 'B', 'X', 'V_hat')},
        'samples': result,
    }


def run_model_qubo_staging(staging_root, model_key, runs, pools):
    import kaiwu as kw

    staging_root = Path(staging_root).resolve()
    manifest_path = staging_root / f'handoff_staging_{model_key}' / 'manifest.json'
    if not manifest_path.is_file():
        raise FileNotFoundError(f'Missing staged handoff manifest: {manifest_path}')

    audit_results = {}
    with _scoped_apmcmdq1_q23() as (q2_run, q3_run):
        for code in pools:
            if code in ('07', '11'):
                out = staging_root / f'qubo_{model_key}_q2_pool_{code}'
                if out.exists():
                    raise FileExistsError(f'Fresh output directory required: {out}')
                with TemporaryDirectory(prefix=f'.q2-{model_key}-{code}-', dir=staging_root) as tmp:
                    build = Path(tmp) / 'build'
                    build.mkdir()
                    with patch.object(q2_run, 'load_pool', lambda c, mp=manifest_path: load_staged_q2_pool(c, mp)):
                        q2_run.run(code, build, runs)
                    build.rename(out)
                res = audit_staged_q2(out, manifest_path, kw=kw)
                audit_results[f'{model_key}_pool_{code}'] = res
            elif code in ('08', '12'):
                out = staging_root / f'qubo_{model_key}_q3_pool_{code}'
                if out.exists():
                    raise FileExistsError(f'Fresh output directory required: {out}')
                with TemporaryDirectory(prefix=f'.q3-{model_key}-{code}-', dir=staging_root) as tmp:
                    build = Path(tmp) / 'build'
                    build.mkdir()
                    with patch.object(q3_run, 'load_pool', lambda c, mp=manifest_path: load_staged_q3_pool(c, mp)):
                        q3_run.run(code, runs, build)
                    build.rename(out)
                res = audit_staged_q3(out, manifest_path, kw=kw)
                audit_results[f'{model_key}_pool_{code}'] = res
            else:
                raise ValueError(f'Unsupported pool code: {code}')

    return audit_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staging-root', type=Path, default=DEFAULT_STAGING_ROOT)
    parser.add_argument('--models', nargs='+', choices=('c5', 'a1'), default=['c5', 'a1'])
    parser.add_argument('--c5-pools', nargs='+', choices=('07', '11', '08', '12'), default=['07', '11', '08', '12'])
    parser.add_argument('--a1-pools', nargs='+', choices=('07', '11', '08', '12'), default=['08', '12'])
    parser.add_argument('--runs', type=int, default=30)
    args = parser.parse_args()

    all_audits = {}
    for m in args.models:
        pools = args.c5_pools if m == 'c5' else args.a1_pools
        res = run_model_qubo_staging(args.staging_root, m, args.runs, pools)
        all_audits.update(res)

    summary_path = Path(args.staging_root).resolve() / 'qubo_staging_audit_summary.json'
    summary_path.write_text(json.dumps(all_audits, indent=2, default=lambda v: v.item() if hasattr(v, 'item') else v) + '\n', encoding='utf-8')
    print(f'Completed QUBO staging acceptance checks. Saved summary to {summary_path}.', flush=True)


if __name__ == '__main__':
    main()
