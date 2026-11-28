"""Independent replay & integrity auditor for the formal Q1 V2 delivery in handoff/q1_v2."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from audit.init_check import COMPOSITION
from q1.baselines import sha256
from q1.experiments import composition, official, write_json
from q1_v2 import ELEMENT_TABLE_SHA256, V2_ROOT
from q1_v2.delivery_v2 import (
    BACKUP_MODEL_VERSION,
    EXPECTED_BACKUP_SHA256,
    EXPECTED_PRIMARY_SHA256,
    PRIMARY_MODEL_VERSION,
    Q1_V2_FIELDS,
    Q1_V2_HANDOFF_DIR,
)
from q1_v2.v2_08_pipeline import simulated_missing_element_table


def _require(cond, msg):
    if not cond:
        raise ValueError(msg)


def _read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        return tuple(reader.fieldnames or ()), list(reader)


def audit_q1_v2(handoff_dir=Q1_V2_HANDOFF_DIR, *, verify_source_hashes=True):
    """Independently check Q1 V2 handoff manifest, hashes, full 04 replay parity, B2 isolation, and V1.2 non-interference."""
    handoff_dir = Path(handoff_dir).resolve()
    _require(handoff_dir.is_dir(), f'Missing handoff dir: {handoff_dir}')

    manifest = json.loads((handoff_dir / 'manifest.json').read_text(encoding='utf-8'))
    output_hashes = json.loads((handoff_dir / 'output_hashes.json').read_text(encoding='utf-8'))

    for rel, expected in output_hashes.items():
        path = handoff_dir / rel
        _require(path.is_file(), f'Missing packaged file: {rel}')
        _require(sha256(path) == expected, f'output_hashes mismatch: {rel}')
    for rel, expected in manifest['artifacts_sha256'].items():
        _require(sha256(handoff_dir / rel) == expected, f'manifest artifact hash mismatch: {rel}')

    # Verify V1.2 handoff files remain aligned inside this worktree
    v12_manifest = V2_ROOT / 'handoff' / 'v1_2' / 'manifest.json'
    top_manifest = V2_ROOT / 'handoff' / 'manifest.json'
    _require(v12_manifest.read_bytes() == top_manifest.read_bytes(), 'Top-level V1.2 handoff manifest was altered')

    # Verify frozen 02-only model binaries & element copy
    c5_path = handoff_dir / manifest['primary_model']['model_file']
    b2_path = handoff_dir / manifest['backup_model']['model_file']
    el_copy = handoff_dir / manifest['provenance_files']['element_table_copy']
    _require(sha256(c5_path) == EXPECTED_PRIMARY_SHA256, 'Primary C5 binary SHA-256 mismatch')
    _require(sha256(b2_path) == EXPECTED_BACKUP_SHA256, 'Backup B2 binary SHA-256 mismatch')
    _require(sha256(el_copy) == ELEMENT_TABLE_SHA256, 'Copied element table SHA-256 mismatch')

    rows_04, info_04 = official('04', labeled=False)
    _require(info_04 == manifest['inputs']['04'], 'Official 04 input info mismatch')
    comp_04 = composition(rows_04)

    with threadpool_limits(limits=1):
        c5_art = joblib.load(c5_path)
        _require(c5_art.train_splits == ['02'], f'Primary C5 must be 02-only, got {c5_art.train_splits}')
        c5_replay, c5_raw, c5_parts = c5_art.predict_details(comp_04, element_table_path=el_copy)

        with simulated_missing_element_table():
            b2_art = joblib.load(b2_path)
            _require(b2_art.train_splits == ['02'], f'Backup B2 must be 02-only, got {b2_art.train_splits}')
            b2_replay, b2_raw, b2_parts = b2_art.predict_details(comp_04)

    def _check_table(csv_name, expected_version, replay_scores, detail_name, raw_arr, parts):
        cols, exported = _read_csv(handoff_dir / csv_name)
        _require(cols == Q1_V2_FIELDS, f'Wrong schema in {csv_name}: {cols}')
        _require(len(exported) == len(rows_04) == 3703, f'Wrong length in {csv_name}: {len(exported)}')

        dcols, det = _read_csv(handoff_dir / detail_name)
        _require(len(det) == len(rows_04) == 3703, f'Wrong length in {detail_name}')

        max_diff = 0.0
        for idx, (exp_row, orig_row, det_row) in enumerate(zip(exported, rows_04, det)):
            _require(all(exp_row[k] == orig_row[k] for k in COMPOSITION), f'Composition/order altered at {csv_name} row {idx}')
            _require(exp_row['pool'] == '04' and exp_row['source_pool'] == '04', f'Wrong pool alias at {csv_name} row {idx}')
            _require(exp_row['model_version'] == expected_version, f'Wrong model_version at {csv_name} row {idx}')
            val = float(exp_row['V_hat'])
            _require(np.isfinite(val) and val >= 0.0, f'Invalid score at {csv_name} row {idx}')
            _require(exp_row['V_hat'] == format(float(replay_scores[idx]), '.17g'), f'Exact formatted V_hat mismatch at {csv_name} row {idx}')
            max_diff = max(max_diff, abs(val - float(replay_scores[idx])))
            _require(det_row['id'] == orig_row['id'] and det_row['V_hat'] == exp_row['V_hat'], f'Detail table mismatch at row {idx}')
            _require(abs(float(det_row['V_hat_raw']) - float(raw_arr[idx])) <= 1e-12, f'Raw score mismatch at row {idx}')
            _require(abs(float(det_row['pred_e_form']) - float(parts['e_form'][idx])) <= 1e-12, f'e_form mismatch at row {idx}')
        return max_diff

    c5_diff = _check_table('q1_holdout_predictions.csv', PRIMARY_MODEL_VERSION, c5_replay, 'q1_holdout_details_c5.csv', c5_raw, c5_parts)
    b2_diff = _check_table('q1_holdout_predictions_b2_backup.csv', BACKUP_MODEL_VERSION, b2_replay, 'q1_holdout_details_b2_backup.csv', b2_raw, b2_parts)

    # Check source bundle
    snap = manifest['source_snapshot']
    bundle = handoff_dir / snap['file']
    _require(sha256(bundle) == snap['bundle_sha256'], 'Source bundle SHA-256 mismatch')
    heads = subprocess.check_output(['git', 'bundle', 'list-heads', str(bundle)], text=True).strip()
    _require(heads == f'{snap["commit"]} refs/heads/{snap["branch"]}', f'Unexpected bundle head: {heads}')
    if verify_source_hashes:
        for rel, expected in snap['files'].items():
            _require(sha256(V2_ROOT / rel) == expected, f'Workspace code modified vs bundle: {rel}')

    report = {
        'status': 'PASS',
        'handoff_dir': str(handoff_dir),
        'files_verified': len(output_hashes),
        'primary_04_replay_max_diff': c5_diff,
        'backup_b2_04_replay_max_diff': b2_diff,
        'backup_b2_missing_table_isolation': 'PASS',
        'v12_non_interference': 'PASS',
        'source_bundle_commit': snap['commit'],
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--handoff-dir', type=Path, default=Q1_V2_HANDOFF_DIR)
    parser.add_argument('--write-report', type=Path)
    args = parser.parse_args()
    report = audit_q1_v2(args.handoff_dir)
    if args.write_report is not None:
        write_json(args.write_report, report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
