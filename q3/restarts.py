"""Extend the blind-pool budget without changing its matrices or temperatures."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import kaiwu as kw
import numpy as np

from q2.model import ROOT, digest, write_json
from q3.model import load_pool
from q3.run import samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--primary', type=Path, default=ROOT / 'experiments/q3/pool_12')
    parser.add_argument('--out', type=Path, default=ROOT / 'experiments/q3/blind_restarts')
    args = parser.parse_args()
    base, out = args.primary.resolve(), args.out.resolve()
    if out.exists():
        parser.error('Use a fresh output path.')
    manifest = json.loads((base / 'run_manifest.json').read_bytes())
    if manifest['pool'] != '12':
        raise ValueError('Expected the independent 12 blind-pool experiment')
    for file in ('ising_float.npz', 'ising_int8.npz'):
        if digest(base / file) != manifest['artifacts_sha256'][file]:
            raise ValueError(f'Frozen matrix changed: {file}')
    with np.load(base / 'ising_float.npz', allow_pickle=False) as f, np.load(base / 'ising_int8.npz', allow_pickle=False) as i:
        config = {'float': (f['J'], 1.), 'certified_int8': (i['recommended'], 8.)}
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.q3-restarts-', dir=out.parent) as tmp:
        work = Path(tmp) / 'results'
        work.mkdir()
        samples(kw, load_pool('12'), config, 120, work, seed_start=20261157)
        write_json(work / 'manifest.json', {'pool': '12', 'model_version': manifest['model_version'],
                   'runs_per_config': 120, 'seed_first': 20261157, 'seed_last': 20261276,
                   'matrix_sha256': {p: manifest['artifacts_sha256'][p] for p in ('ising_float.npz', 'ising_int8.npz')},
                   'artifacts_sha256': {p.relative_to(work).as_posix(): digest(p) for p in sorted(work.rglob('*')) if p.is_file()}})
        work.rename(out)


if __name__ == '__main__':
    main()
