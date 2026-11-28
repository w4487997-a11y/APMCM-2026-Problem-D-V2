"""Validate Kaiwu's Ising convention and compare integer coefficient schemes."""

import re
from math import isfinite

import numpy as np

from q2.model import TOL, energy, make_qubo, one_hot, write_csv, write_json


def ising_from_qubo(q):
    diagonal = np.diag(q)
    upper = np.triu(q, 1)
    incident = upper + upper.T
    field = diagonal / 2 + incident.sum(axis=0) / 4
    j = np.zeros((len(q) + 1, len(q) + 1))
    j[:-1, :-1] = -incident / 8
    j[-1, :-1] = j[:-1, -1] = -field / 2
    return j, float(diagonal.sum() / 2 + upper.sum() / 4)


def to_spins(bits):
    return np.column_stack((2 * bits - 1, np.ones(len(bits), dtype=np.int8)))


def from_spins(spins):
    if spins.ndim != 2 or not len(spins) or not np.isin(spins, [-1, 1]).all():
        raise ValueError('Invalid raw spin pool')
    return (spins[:, :-1] * spins[:, -1:] + 1) // 2


def int8_matrix(j):
    return bool(np.array_equal(j, j.T) and not np.any(j.diagonal()) and
                np.equal(j, np.rint(j)).all() and -128 <= j.min() <= j.max() <= 127)


def check_kaiwu(kw, q, offset, bits, out):
    model = kw.core.qubo_matrix_to_qubo_model(q.copy())
    names = model.get_variables()
    indexed = {}
    for name, position in names.items():
        match = re.fullmatch(r'b\[(\d+)\]', name)
        if match is None or int(match[1]) in indexed:
            raise ValueError('Kaiwu returned an unexpected or duplicate variable name')
        indexed[int(match[1])] = position
    if set(indexed) != set(range(len(q))):
        raise ValueError('Kaiwu QUBO matrix import did not retain all indices')
    order = [indexed[i] for i in range(len(q))]
    if not np.allclose(model.get_matrix()[np.ix_(order, order)], q, rtol=0, atol=TOL) or model.get_offset() != 0:
        raise ValueError('Kaiwu QUBO matrix import changed the coefficients or offset')
    j, bias = kw.core.qubo_matrix_to_ising_matrix(q.copy(), decimal=False)
    expected_j, expected_bias = ising_from_qubo(q)
    if not np.allclose(j, expected_j, rtol=0, atol=TOL) or abs(bias - expected_bias) > TOL:
        raise ValueError('Kaiwu converter disagrees with the independently derived Ising problem')
    spins = to_spins(bits)
    ising = -energy(j, spins)
    sdk = np.asarray(kw.common.hamiltonian(j.copy(), spins.copy())).reshape(-1)
    qubo = energy(q, bits) + offset
    recovered = ising + bias + offset
    errors = (abs(qubo - recovered), abs(sdk - ising))
    if max(max(values) for values in errors) > TOL or not np.array_equal(from_spins(-spins), bits):
        raise ValueError('Kaiwu energy or reference-spin check failed')
    np.savez_compressed(out / 'ising_float.npz', J=j, bias=bias, qubo_offset=offset)
    write_json(out / 'ising_mapping.json', {'status': 'PASS', 'matrix_import': 'kaiwu.core.qubo_matrix_to_qubo_model',
              'converter': 'kaiwu.core.qubo_matrix_to_ising_matrix(decimal=False)',
              'energy': '-s.T @ J @ s', 'reference_index': len(q),
              'decision': '(s[i] * s[reference_index] + 1) // 2', 'recover_qubo': 'ising_energy + bias + offset',
              'bias': float(bias), 'offset': offset, 'checks': len(bits),
              'maximum_qubo_residual': float(max(errors[0])), 'maximum_sdk_residual': float(max(errors[1]))})
    write_csv(out / 'ising_equivalence.csv', [dict(case=i, qubo=a, ising=b, recovered=c, kaiwu=d)
              for i, (a, b, c, d) in enumerate(zip(qubo, ising, recovered, sdk))])
    return j, float(bias)


def direct_int8(kw, j):
    adjusted = np.asarray(kw.preprocess.adjust_ising_matrix_precision(j.copy(), bit_width=8))
    if np.array_equal(adjusted, j):
        scale = float(kw.preprocess.calculate_ising_matrix_bit_width(j.copy(), bit_width=8)['multiplier'])
        adjusted = adjusted * scale
    else:
        scale = 127 / np.max(abs(j))
        if not np.array_equal(adjusted, np.rint(j * scale)):
            raise ValueError('Kaiwu direct precision output differs from the validated rounding convention')
    rounded = np.rint(adjusted)
    if not isfinite(scale) or scale <= 0 or not int8_matrix(rounded) or not np.allclose(adjusted, rounded, atol=TOL, rtol=0):
        raise ValueError('Invalid direct int8 matrix')
    return rounded.astype(np.int8), float(scale)


def witnessed_invalid_energies(j, shape, mask):
    n_a, n_b = shape
    probes = [np.zeros(n_a + n_b, dtype=np.int8), *np.eye(n_a + n_b, dtype=np.int8)]
    for start, size in ((0, n_a), (n_a, n_b)):
        first, second = np.triu_indices(size, 1)
        pairs = np.zeros((len(first), n_a + n_b), dtype=np.int8)
        pairs[np.arange(len(first)), start + first] = 1
        pairs[np.arange(len(first)), start + second] = 1
        probes.extend(pairs)
    if not mask.all():
        probes.extend(one_hot(np.argwhere(~mask), shape))
    values = -energy(j.astype(float), to_spins(np.array(probes)))
    index = int(np.argmin(values))
    return float(values[index]), np.flatnonzero(probes[index]).tolist()


def legal_rank_metrics(j, spins, raw, ids, name, penalty, scale, certified, shape, mask):
    scores = -energy(j.astype(float), spins)
    raw_order = np.lexsort((ids, raw))
    order = np.lexsort((ids, scores))
    minimum = scores[order[0]]
    quant_best = scores == minimum
    original_best = raw == raw.min()
    invalid, witness = witnessed_invalid_energies(j, shape, mask)
    return {'configuration': name, 'lambda': penalty, 'scale': scale, 'int8': int8_matrix(j),
            'certified_legal_global_optimum': certified, 'illegal_probe_beats_legal': bool(invalid < minimum),
            'illegal_probe_min_ising_energy': invalid, 'illegal_probe_active_bits': '-'.join(map(str, witness)),
            'legal_min_ising_energy': float(minimum), 'same_optimum_set': bool(np.array_equal(quant_best, original_best)),
            'legal_optima': int(quant_best.sum()), 'distinct_legal_energies': len(np.unique(scores)),
            'best_original_v_in_minimizers': float(raw[quant_best].min()),
            'worst_original_v_in_minimizers': float(raw[quant_best].max()),
            'v_hat_gap_after_id_tiebreak': float(raw[order[0]] - raw.min()),
            'max_abs_coefficient': float(np.abs(j.astype(float)).max()),
            'top10_overlap': len(set(order[:10]) & set(raw_order[:10])) / 10,
            'top25_overlap': len(set(order[:25]) & set(raw_order[:25])) / 25,
            'top50_overlap': len(set(order[:50]) & set(raw_order[:50])) / 50,
            'top50_boundary_ties': int(np.count_nonzero(scores == scores[order[49]]))}


def quantization(kw, pool, bits, ids, j_float, out):
    raw = pool.raw[pool.legal]
    spins = to_spins(bits)
    comparisons = []
    direct, direct_scale = direct_int8(kw, j_float)
    for penalty in (1.01, 1.25, 1.5, 2., 4., 8.):
        if penalty == 2:
            ji, scale = direct, direct_scale
        else:
            ji, scale = direct_int8(kw, ising_from_qubo(make_qubo(pool.scaled, penalty)[0])[0])
        comparisons.append(legal_rank_metrics(ji, spins, raw, ids, 'direct', penalty, scale, False,
                                              pool.legal.shape, pool.legal))
    for beta in (9, 99):
        expanded = pool.scaled.copy()
        expanded[pool.legal] = np.log1p(beta * expanded[pool.legal]) / np.log1p(beta)
        trial = ising_from_qubo(make_qubo(expanded, 2.)[0])[0]
        ji, scale = direct_int8(kw, trial)
        comparisons.append(legal_rank_metrics(ji, spins, raw, ids, f'log_b{beta}_direct', 2., scale, False,
                                              pool.legal.shape, pool.legal))

    fitting = []
    for levels in range(1, 9):
        cost = np.ones(pool.legal.shape)
        cost[pool.legal] = np.ceil(levels * pool.scaled[pool.legal])
        q, offset = make_qubo(cost, .5)
        j, bias = ising_from_qubo(q)
        full = 8 * j
        if not int8_matrix(full):
            continue
        hardware = full.astype(np.int8)
        if not np.array_equal(-energy(full, spins) / 8 + bias + offset, cost[pool.legal]):
            raise ValueError('Integer Ising conversion is not algebraically exact')
        record = legal_rank_metrics(hardware, spins, raw, ids, f'ceil_{levels}', .5, 8., True,
                                    pool.legal.shape, pool.legal)
        if not record['same_optimum_set'] or record['illegal_probe_beats_legal']:
            raise ValueError('Int8 adaptation broke the minimum-energy certificate')
        fitting.append((hardware, record, bias, offset, levels))
        comparisons.append(record)
    if not fitting:
        raise ValueError('No certificate-preserving int8 matrix fits the coefficient range')
    hardware, record, bias, offset, levels = fitting[-1]
    write_csv(out / 'precision_sweep.csv', comparisons)
    np.savez_compressed(out / 'ising_int8.npz', direct=direct, direct_scale=direct_scale, recommended=hardware,
                        recommended_bias=bias, recommended_offset=offset, recommended_scale=8.)
    np.savetxt(out / 'ising_hardware_int8.csv', hardware, fmt='%d', delimiter=',')
    write_json(out / 'precision_selection.json', {'selected': record, 'legal_cost': f'ceil({levels} * scaled_cost)',
               'illegal_cost': 1., 'one_hot_penalty': .5, 'legal_optimization_certificate':
               'Zero-cost legal optima are preserved by upward rounding; invalid energy is at least 0.5 in QUBO units.',
               'integer_ising_conversion': '8 * J derived from the half-integral QUBO without coefficient rounding',
               'cim_job_executed': False})
    return direct, direct_scale, hardware
