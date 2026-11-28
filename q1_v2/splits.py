"""Materialize and verify the three fixed 5-fold ordered-(A,B) CV splits on 02."""

import csv
import json
from pathlib import Path

import numpy as np

from audit.init_check import DATA, read_csv
from q1.baselines import FEATURES, FOLD_FILE, SEED, load_inputs, sha256
from q1.v12_supplement import group_assignment
from q1_v2 import V2_CONFIG_DIR

THREE_SPLIT_SEEDS = (42, 1729, 31415)
MANIFEST_CSV = V2_CONFIG_DIR / 'folds_02_three_splits.csv'
MANIFEST_META = V2_CONFIG_DIR / 'folds_02_three_splits_meta.json'


def compute_three_splits():
    """Return validated id, composition, truth, and {seed: fold_array} on 02."""
    ids, comp, truth, fold_42, hashes = load_inputs()
    splits = {42: fold_42}
    for seed in (1729, 31415):
        splits[seed] = group_assignment(comp, seed)

    all_a = set(comp[:, 0])
    all_b = set(comp[:, 1])
    all_x = set(comp[:, 2])
    assert len(all_a) == 52 and len(all_b) == 52 and len(all_x) == 7

    diagnostics = {}
    for seed, folds in splits.items():
        if len(folds) != len(ids) or set(map(int, folds)) != {1, 2, 3, 4, 5}:
            raise ValueError(f'Invalid fold set for seed={seed}')
        seen_pairs = {}
        for row_idx, pair in enumerate(map(tuple, comp[:, :2])):
            f = int(folds[row_idx])
            if seen_pairs.setdefault(pair, f) != f:
                raise ValueError(f'Ordered pair {pair} leaked across folds in seed={seed}')
        missing_train_levels = []
        fold_counts = {}
        for f in range(1, 6):
            fit = folds != f
            held = ~fit
            fold_counts[str(f)] = int(held.sum())
            miss_a = len(all_a - set(comp[fit, 0]))
            miss_b = len(all_b - set(comp[fit, 1]))
            miss_x = len(all_x - set(comp[fit, 2]))
            if miss_a or miss_b or miss_x:
                missing_train_levels.append({'fold': f, 'miss_a': miss_a, 'miss_b': miss_b, 'miss_x': miss_x})
        if missing_train_levels:
            raise ValueError(f'Missing train categories in seed={seed}: {missing_train_levels}')
        diagnostics[str(seed)] = {
            'source': FOLD_FILE.name if seed == 42 else f'q1.v12_supplement.group_assignment(seed={seed})',
            'ordered_pairs': len(seen_pairs),
            'fold_sizes': fold_counts,
            'missing_train_categories': 0,
        }
    return ids, comp, truth, splits, hashes, diagnostics


def write_three_splits_manifest(csv_path=MANIFEST_CSV, meta_path=MANIFEST_META):
    """Persist immutable three-split fold assignment table and checksum metadata."""
    ids, comp, _, splits, hashes, diagnostics = compute_three_splits()
    csv_path = Path(csv_path)
    meta_path = Path(meta_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(('id', *FEATURES, *(f'fold_seed_{s}' for s in THREE_SPLIT_SEEDS)))
        for idx in range(len(ids)):
            writer.writerow((
                int(ids[idx]), comp[idx, 0], comp[idx, 1], comp[idx, 2],
                *(int(splits[s][idx]) for s in THREE_SPLIT_SEEDS),
            ))
    meta = {
        'dataset': '02_castelli_train.csv',
        'rows': int(len(ids)),
        'input_sha256': hashes,
        'three_split_seeds': list(THREE_SPLIT_SEEDS),
        'manifest_csv': csv_path.name,
        'manifest_csv_sha256': sha256(csv_path),
        'split_diagnostics': diagnostics,
        'note': 'Three splits resample the same 1,608 ordered (A,B) pairs (~80% fold overlap); not 15 independent experiments.',
    }
    meta_path.write_text(json.dumps(meta, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return csv_path, meta_path, meta


def load_three_splits_manifest(csv_path=MANIFEST_CSV, meta_path=MANIFEST_META):
    """Read and integrity-verify the persisted three-split manifest."""
    meta = json.loads(Path(meta_path).read_text(encoding='utf-8'))
    if sha256(Path(csv_path)) != meta['manifest_csv_sha256']:
        raise ValueError('Three-split fold manifest SHA-256 mismatch')
    _, rows = read_csv(Path(csv_path))
    ids, comp, _, _, hashes = load_inputs()
    if hashes != meta['input_sha256']:
        raise ValueError('02 training or fold_02 SHA-256 mismatch')
    if len(rows) != len(ids):
        raise ValueError('Three-split manifest row count mismatch')
    splits = {s: np.empty(len(rows), dtype=int) for s in THREE_SPLIT_SEEDS}
    for i, r in enumerate(rows):
        if int(r['id']) != int(ids[i]) or tuple(r[k] for k in FEATURES) != tuple(comp[i]):
            raise ValueError(f'Manifest row alignment mismatch at index {i}')
        for s in THREE_SPLIT_SEEDS:
            splits[s][i] = int(r[f'fold_seed_{s}'])
    return splits, meta
