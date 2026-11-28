"""Certify Q3 count penalties and validate finalists on fresh local SA seeds."""

import argparse
import csv
import json
import re
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np

from q2.model import digest, energy, one_hot
from q2.precision import from_spins, int8_matrix, ising_from_qubo, to_spins
from q2.run import ANNEALING
from q3.model import load_pool


@dataclass(frozen=True)
class Penalty:
    a: int
    b: int
    cross: int
    u_shift: int
    b_shift: int
    scale: int = 1

    @property
    def key(self):
        return f'a{self.a}_b{self.b}_g{self.cross}_u{self.u_shift}_b{self.b_shift}_x{self.scale}'

    def counts(self, m, n):
        u, b = m - 1, n - 1
        return self.a * u**2 + self.b * b**2 + 2 * self.cross * u * b + self.u_shift * u + self.b_shift * b


BASELINE = Penalty(1, 8, -3, 0, 0)
FINALISTS = (BASELINE, Penalty(1, 2, -2, -1, -2), Penalty(1, 4, -2, -1, -1),
             Penalty(1, 6, -3, -1, 0, 2), Penalty(1, 10, -4, -1, 1, 2))
SEEDS = range(20270101, 20270161)
LOG_ROW = re.compile(
    r'^A(\d+)_B\s*(-?\d+)_G(-?\d+)_DU(-?\d+)_DB\s*(-?\d+)\s+\|J\|=\s*(\d+) '
    r'gap=(\d+).*?leg=\s*(\d+).*?hit=\s*(\d+).*?top10=\s*(\d+)/(\d+).*?t10h=\s*(\d+)'
)


def certify(kw, pool, penalty):
    # The recorded level-one cost is zero only at the frozen proxy optimum.
    cost = np.where(pool.legal, np.ceil(pool.scaled), 1).astype(np.int64)
    m, n = cost.shape
    if np.count_nonzero(cost == 0) != 1:
        raise ValueError('Expected one zero-cost assignment')
    q = np.zeros((m + n, m + n))
    q[:m, :m] = np.triu(np.full((m, m), penalty.a), 1)
    q[m:, m:] = np.triu(np.full((n, n), penalty.b), 1)
    q[:m, m:] = cost + penalty.cross
    q[np.arange(m), np.arange(m)] = (-penalty.a + penalty.u_shift) / 2 - penalty.cross
    q[np.arange(m, m + n), np.arange(m, m + n)] = (-penalty.b + penalty.b_shift) / 2 - penalty.cross
    offset = float(penalty.counts(0, 0)) / 2
    j, bias = ising_from_qubo(q)
    sdk_j, sdk_bias = kw.core.qubo_matrix_to_ising_matrix(q.copy(), decimal=False)
    if not np.array_equal(j, sdk_j) or bias != sdk_bias:
        raise ValueError('Kaiwu converter and independent conversion disagree')
    matrix = j * (8 * penalty.scale)
    if not int8_matrix(matrix) or not np.array_equal(kw.preprocess.adjust_ising_matrix_precision(matrix, bit_width=8), matrix):
        raise ValueError(f'Kaiwu int8 preflight failed for {penalty.key}')
    matrix = matrix.astype(np.int8)
    bits = one_hot(pool.coordinates(), pool.legal.shape)
    spins = to_spins(bits)
    legal_energies = -energy(matrix.astype(np.int64), spins.astype(np.int64))
    restored = legal_energies / (8 * penalty.scale) + bias + offset
    if not np.array_equal(restored, cost[pool.legal]) or not np.array_equal(from_spins(-spins), bits):
        raise ValueError('Legal enumeration or reference-spin check failed')
    winners = np.flatnonzero(legal_energies == legal_energies.min())
    raw = pool.raw[pool.legal]
    if len(winners) != 1 or winners[0] != raw.argmin():
        raise ValueError('The quantized matrix changes the unique proxy optimum')
    # At most one of the m*n active pair terms can be zero, the others cost one.
    u_counts, b_counts = np.ogrid[:m + 1, :n + 1]
    bound = (penalty.counts(u_counts, b_counts) + 2 * np.maximum(u_counts * b_counts - 1, 0)) * (4 * penalty.scale)
    bound[1, 1] = int(bound.max()) + 1
    gap = min(int(bound.min()), 8 * penalty.scale) if not pool.legal.all() else int(bound.min())
    if gap <= 0:
        raise ValueError('An illegal occupancy has a nonpositive lower bound')
    optimal_cell = tuple(pool.coordinates()[winners[0]])
    return matrix, {
        'legal_candidates': len(raw), 'count_cases': int(bound.size), 'reference_spin': m + n,
        'minimum_coefficient': int(matrix.min()), 'maximum_coefficient': int(matrix.max()),
        'unique_optimum_id': int(pool.cells[optimal_cell]['id']), 'optimum_cell': list(map(int, optimal_cell)),
        'optimum_raw_v_hat': float(raw[winners[0]]), 'optimum_ising_energy': float(legal_energies.min()),
        'illegal_energy_gap_lower_bound': gap, 'lowest_bound_occupancy': list(map(int, np.unravel_index(bound.argmin(), bound.shape))),
        'missing_u_gap': int(bound[0, 1]), 'missing_b_gap': int(bound[1, 0]), 'empty_gap': int(bound[0, 0]),
        'source_hashes': pool.sources,
    }


def decode(pool, certificate, matrix, spins):
    bits = from_spins(spins)
    left, right = np.split(bits, [len(pool.ax)], axis=1)
    ii, jj = left.argmax(axis=1), right.argmax(axis=1)
    legal = (left.sum(1) == 1) & (right.sum(1) == 1) & pool.legal[ii, jj]
    cell = certificate['optimum_cell']
    optimum = legal & (ii == cell[0]) & (jj == cell[1])
    energies = -energy(matrix.astype(np.int64), spins.astype(np.int64))
    if np.any(energies < certificate['optimum_ising_energy']):
        raise ValueError('A returned state contradicts the certificate')
    return energies, legal, optimum


def validate(kw, pool, cert, matrix, out):
    params = {**ANNEALING, 'initial_temperature': 64., 'cutoff_temperature': .008}
    raw_path, table = out / 'raw_validation.npz', out / 'validation_by_seed.csv'
    if raw_path.exists():
        with np.load(raw_path, allow_pickle=False) as raw:
            if not np.array_equal(raw['seeds'], list(SEEDS)) or raw['spins'].shape != (len(SEEDS), params['size_limit'], len(matrix)):
                raise ValueError(f'Unexpected validation archive shape or seeds in {raw_path}')
            by_seed = []
            for seed, spins, stored_energy in zip(SEEDS, raw['spins'], raw['energies'], strict=True):
                e, legal, hit = decode(pool, cert, matrix, spins)
                np.testing.assert_array_equal(e, stored_energy)
                by_seed.append(validation_row(seed, e, legal, hit))
        if table.exists():
            with table.open(encoding='utf-8', newline='') as handle:
                if [{k: int(v) for k, v in row.items()} for row in csv.DictReader(handle)] != by_seed:
                    raise ValueError(f'Validation CSV does not match the raw archive in {out}')
        else:
            write_rows(table, by_seed)
        return summarize_validation(by_seed, params)
    if table.exists():
        raise ValueError(f'Validation CSV without raw samples in {out}')
    samples, energies, by_seed = [], [], []
    for seed in SEEDS:
        worker = kw.classical.SimulatedAnnealingOptimizer(**params, rand_seed=seed)
        spins = np.asarray(worker.solve(matrix.astype(float), negtail_flip=False, sort_solutions=False))
        e, legal, hit = decode(pool, cert, matrix, spins)
        if len(spins) != params['size_limit'] or not np.array_equal(e, np.asarray(worker.get_hamiltonian()).reshape(-1)):
            raise ValueError('Unexpected sample count or SDK energy disagreement')
        samples.append(spins.astype(np.int8))
        energies.append(e)
        by_seed.append(validation_row(seed, e, legal, hit))
    np.savez_compressed(raw_path, spins=np.stack(samples), energies=np.stack(energies), seeds=list(SEEDS))
    write_rows(table, by_seed)
    return summarize_validation(by_seed, params)


def validation_row(seed, e, legal, hit):
    rank = np.argsort(e, kind='stable')[:10]
    return {'seed': seed, 'samples': len(e), 'legal': int(legal.sum()), 'hits': int(hit.sum()),
            'top10_legal': int(legal[rank].sum()), 'top10_hits': int(hit[rank].sum())}


def summarize_validation(by_seed, params):
    fields = ('samples', 'legal', 'hits', 'top10_legal', 'top10_hits')
    stats = {field: sum(r[field] for r in by_seed) for field in fields}
    return {**stats, 'runs': len(SEEDS), 'top10_samples': 10 * len(SEEDS),
            'runs_with_hit': sum(r['hits'] > 0 for r in by_seed),
            'runs_with_top10_legal': sum(r['top10_legal'] > 0 for r in by_seed), 'parameters': params}


def write_rows(path, rows):
    with path.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(out, log, resume):
    import kaiwu as kw

    out.mkdir(parents=True, exist_ok=resume)
    pool08, pool12 = load_pool('08'), load_pool('12')
    logged = []
    for line in log.read_text(encoding='utf-8').splitlines():
        match = LOG_ROW.match(line)
        if not match:
            continue
        a, b, g, du, db, max_j, gap, legal, hits, top_legal, top_n, top_hits = map(int, match.groups())
        penalty = Penalty(a, b, g, du, db)
        _, cert = certify(kw, pool08, penalty)
        if max_j != max(abs(cert['minimum_coefficient']), abs(cert['maximum_coefficient'])) or gap != cert['illegal_energy_gap_lower_bound']:
            raise ValueError(f'Task log does not match the reconstructed matrix for {penalty.key}')
        logged.append({'configuration': penalty.key, 'max_abs_j': max_j, 'invalid_gap': gap, 'legal': legal,
                       'hits': hits, 'top10_legal': top_legal, 'top10_samples': top_n, 'top10_hits': top_hits})
    log_copy = out / 'task_1880.log'
    if log_copy.exists() and digest(log_copy) != digest(log):
        raise ValueError('Archived task log differs from the requested input')
    if not (out / 'task_1880_summary.csv').exists():
        write_rows(out / 'task_1880_summary.csv', logged)
    if not log_copy.exists():
        log_copy.write_bytes(log.read_bytes())
    results = {'historical_metric_rows': len(logged), 'historical_log_sha256': digest(log), 'kaiwu_version': version('kaiwu'), 'configurations': {}}
    for penalty in FINALISTS:
        folder = out / penalty.key
        folder.mkdir(exist_ok=resume)
        matrix, cert = certify(kw, pool08, penalty)
        blind_matrix, blind_cert = certify(kw, pool12, penalty)
        share = np.array_equal(matrix, blind_matrix) and (pool08.ax, pool08.b) == (pool12.ax, pool12.b)
        mat = folder / 'ising_hardware_int8.csv'
        if mat.exists():
            np.testing.assert_array_equal(np.loadtxt(mat, delimiter=',', dtype=np.int64), matrix)
        else:
            np.savetxt(mat, matrix, fmt='%d', delimiter=',')
        summary = {'08': cert, '12': blind_cert, 'same_matrix_and_mapping': share, 'matrix_sha256': digest(mat),
                   'validation': validate(kw, pool08, cert, matrix, folder)}
        (folder / 'certificate.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        results['configurations'][penalty.key] = summary
        print(penalty.key, summary['validation'], flush=True)
    (out / 'summary.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--historical-log', type=Path, required=True)
    parser.add_argument('--resume', action='store_true', help='Verify and reuse any completed validation archives')
    args = parser.parse_args()
    run(args.out, args.historical_log, args.resume)
