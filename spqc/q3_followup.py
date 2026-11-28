"""Submit or decode a certified follow-up matrix without editing the frozen Q3 results."""

import argparse
import json
import re
from pathlib import Path

import numpy as np

from spqc.spqc_runner import (
    POOL_SPECS, V2_ROOT, decode_pool_from_files, file_sha256,
    poll_pool, preflight_pool, submit_pool, write_json_atomic,
)


FOLLOWUP = V2_ROOT / 'experiments/q3/hardware_followup'
MATRIX = 'ising_hardware_int8.csv'


def stage_copy(source, dest):
    if dest.exists():
        if file_sha256(dest) != file_sha256(source):
            raise ValueError(f'Staged copy differs from {source.name}: {dest}')
    else:
        with dest.open('xb') as handle:
            handle.write(source.read_bytes())


def followup_spec(code, candidate, directory, task, summary):
    spec = POOL_SPECS[code].copy()
    source = spec['dir']
    directory.mkdir(exist_ok=True)
    if candidate != directory:
        stage_copy(candidate / MATRIX, directory / MATRIX)
    for key in ('qubo_npz', 'mapping_json', 'oracle_csv'):
        stage_copy(source / spec[key], directory / spec[key])
    j = np.loadtxt(directory / MATRIX, delimiter=',', dtype=np.int64)
    npz = directory / 'ising_int8.npz'
    if npz.exists():
        with np.load(npz, allow_pickle=False) as data:
            np.testing.assert_array_equal(data['recommended'], j)
    else:
        np.savez_compressed(npz, recommended=j.astype(np.int8))
    axes = directory / 'ising_mapping.json'
    ising = {'reference_index': summary[code]['reference_spin'], 'energy': '-s.T @ J @ s',
             'optimum_ising_energy': summary[code]['optimum_ising_energy']}
    if axes.exists():
        if json.loads(axes.read_text(encoding='utf-8')) != ising:
            raise ValueError(f'Staged Ising mapping differs in {directory}')
    else:
        write_json_atomic(axes, ising)
    return {**spec, 'dir': directory, 'task_name': task,
            'expected_matrix_sha256': summary['matrix_sha256'],
            'oracle_ising_energy': summary[code]['optimum_ising_energy']}


def run(action, name, task):
    if not re.fullmatch(r'[a-z0-9_]{5,24}', task):
        raise ValueError('SPQC task name must have 5–24 lowercase letters, digits or underscores')
    candidate = (FOLLOWUP / name).resolve()
    if candidate.parent != FOLLOWUP.resolve():
        raise ValueError('Candidate must be an immediate subdirectory of the Q3 follow-up')
    summary = json.loads((candidate / 'certificate.json').read_text(encoding='utf-8'))
    if file_sha256(candidate / MATRIX) != summary['matrix_sha256']:
        raise ValueError('Candidate matrix differs from its certificate')
    if not summary['same_matrix_and_mapping']:
        raise ValueError('The candidate was not certified with the same 08 and 12 axes and matrix')
    task_dir = candidate / task
    task_dir.mkdir(exist_ok=True)
    saved = {code: POOL_SPECS[code] for code in ('08', '12')}
    try:
        for code in saved:
            POOL_SPECS[code] = followup_spec(code, candidate, task_dir / f'pool_{code}', task, summary)
        if action == 'preflight':
            return {code: preflight_pool(code, check_remote=False) for code in saved}
        if action == 'submit':
            return submit_pool('08')
        if action == 'poll':
            return poll_pool('08')
        return {code: decode_pool_from_files(code, source_pool='08') for code in saved}
    finally:
        POOL_SPECS.update(saved)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('preflight', 'submit', 'poll', 'decode'))
    parser.add_argument('--candidate', required=True)
    parser.add_argument('--task', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.action, args.candidate, args.task), ensure_ascii=False, indent=2))
