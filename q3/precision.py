"""Prepare int8 Q3 matrices with a certificate over all occupancy counts."""

import numpy as np

from q2.model import energy, make_qubo, write_csv, write_json
from q2.precision import direct_int8, int8_matrix, ising_from_qubo, legal_rank_metrics, to_spins


def shifted_qubo(cost):
    # D = sum C_ij u_i b_j + .5(m-1)^2 + 4(n-1)^2 - 3(m-1)(n-1).
    n_u, n_b = cost.shape
    q, _ = make_qubo(cost - 3., .5)
    q[n_u:, n_u:] = np.triu(np.full((n_b, n_b), 8.), 1) - 4 * np.eye(n_b)
    q[np.diag_indices(len(q))] += 3
    return q, 1.5


def illegal_count_bound(shape, zero_cost_cells, illegal_onehot_cost):
    m, n = np.ogrid[:shape[0] + 1, :shape[1] + 1]
    total = .5 * (m - 1) ** 2 + 4 * (n - 1) ** 2 - 3 * (m - 1) * (n - 1) + np.maximum(0, m * n - zero_cost_cells)
    total[1, 1] = np.inf
    return float(min(total.min(), illegal_onehot_cost))


def prepare(kw, pool, j_float, bits, ids, out):
    raw = pool.raw[pool.legal]
    spins = to_spins(bits)
    direct, scale = direct_int8(kw, j_float)
    scan = []
    for penalty in (1.01, 1.25, 1.5, 2., 4., 8.):
        if penalty == 2.:
            matrix, factor = direct, scale
        else:
            trial, _ = ising_from_qubo(make_qubo(pool.scaled, penalty)[0])
            matrix, factor = direct_int8(kw, trial)
        scan.append(legal_rank_metrics(matrix, spins, raw, ids, 'direct', penalty, factor, False,
                                       pool.legal.shape, pool.legal))
    for beta in (9, 99):
        cost = pool.scaled.copy()
        cost[pool.legal] = np.log1p(beta * cost[pool.legal]) / np.log1p(beta)
        trial, _ = ising_from_qubo(make_qubo(cost, 2.)[0])
        matrix, factor = direct_int8(kw, trial)
        scan.append(legal_rank_metrics(matrix, spins, raw, ids, f'log_b{beta}_direct', 2., factor, False,
                                       pool.legal.shape, pool.legal))
    fits, bounds = [], []
    for level in range(1, 9):
        c = np.ones_like(pool.scaled)
        c[pool.legal] = np.ceil(level * pool.scaled[pool.legal])
        q, offset = shifted_qubo(c)
        j, bias = ising_from_qubo(q)
        hardware = 8 * j
        lower = illegal_count_bound(pool.legal.shape, int((c == 0).sum()), 1.)
        valid = int8_matrix(hardware)
        bounds.append({'levels': level, 'min_coefficient': float(hardware.min()), 'max_coefficient': float(hardware.max()),
                       'int8': valid, 'illegal_lower_bound_qubo_units': lower})
        if not valid or lower <= 0:
            continue
        if not np.array_equal(-energy(hardware, spins) / 8 + bias + offset, c[pool.legal]):
            raise ValueError('Exact integer QUBO-to-Ising conversion mismatch')
        hardware = hardware.astype(np.int8)
        rank = legal_rank_metrics(hardware, spins, raw, ids, f'count_shift_ceil_{level}', .5, 8., True,
                                  pool.legal.shape, pool.legal)
        if not rank['same_optimum_set'] or rank['illegal_probe_beats_legal']:
            raise ValueError('The recommended integer matrix lost the frozen optimum')
        fits.append((level, hardware, q, c, bias, offset, rank, lower))
        scan.append(rank)
    if not fits:
        raise ValueError('No certified int8 model fits the coefficient range')
    level, matrix, iq, cost, bias, offset, result, lower = fits[-1]
    write_csv(out / 'precision_sweep.csv', scan)
    np.savez_compressed(out / 'ising_int8.npz', direct=direct, direct_scale=scale, recommended=matrix,
                        matched_qubo=iq, quantized_cost=cost, recommended_scale=8., bias=bias, offset=offset)
    np.savetxt(out / 'ising_hardware_int8.csv', matrix, fmt='%d', delimiter=',')
    write_json(out / 'precision_selection.json', {'selected': result, 'level': level, 'lambda_U': .5, 'lambda_B': 4.,
               'balance_term': '-3*(m-1)*(n-1)', 'illegal_onehot_cost': 1., 'certified_illegal_lower_bound': lower,
               'coefficient_trials': bounds, 'cim_job_executed': False})
    return direct, scale, matrix
