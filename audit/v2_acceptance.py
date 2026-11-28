"""Independent V2 acceptance auditor covering handoff/v2/, V1.2 non-interference, and synced Q2/Q3 experiments."""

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
)
from q1_v2.publish_v2 import EXPECTED_Q23_SHA256, Q23_MODEL_VERSION, V2_HANDOFF_DIR
from q1_v2.v2_08_pipeline import simulated_missing_element_table


def _require(cond, msg):
    if not cond:
        raise ValueError(msg)


def _read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        return tuple(reader.fieldnames or ()), list(reader)


def audit_v2_handoff(release=V2_HANDOFF_DIR, *, check_source_hashes=True):
    """Independently check handoff/v2/ manifest, hashes, full 04+07+08+11+12 model replay, and V1.2 preservation."""
    release = Path(release).resolve()
    _require(release.is_dir(), f'Missing V2 release directory: {release}')
    manifest = json.loads((release / 'manifest.json').read_text(encoding='utf-8'))
    hashes = json.loads((release / 'output_hashes.json').read_text(encoding='utf-8'))

    for rel, expected in hashes.items():
        fpath = release / rel
        _require(fpath.is_file(), f'Missing packaged file: {rel}')
        _require(sha256(fpath) == expected, f'output_hashes mismatch: {rel}')
    for rel, expected in manifest['artifacts_sha256'].items():
        _require(sha256(release / rel) == expected, f'manifest artifact hash mismatch: {rel}')

    # Preserve V1.2 intact inside handoff/v1, handoff/v1_2, handoff/manifest.json
    v12_check = {
        'handoff_v1_manifest_sha256': sha256(V2_ROOT / 'handoff' / 'v1' / 'manifest.json'),
        'handoff_v1_2_manifest_sha256': sha256(V2_ROOT / 'handoff' / 'v1_2' / 'manifest.json'),
        'top_level_v12_manifest_sha256': sha256(V2_ROOT / 'handoff' / 'manifest.json'),
    }
    _require(v12_check == manifest['v12_archive_preserved'], 'V1.2 archive manifests changed after V2 publication')
    _require(
        (V2_ROOT / 'handoff' / 'v1_2' / 'manifest.json').read_bytes() == (V2_ROOT / 'handoff' / 'manifest.json').read_bytes(),
        'Canonical handoff/manifest.json must continue preserving V1.2 archive',
    )

    # Verify model binaries & element table copy
    q1_path = release / 'models' / 'q1_v2_final.joblib'
    b2_path = release / 'models' / 'q1_v2_backup_b2.joblib'
    q23_path = release / 'models' / 'q23_v2_final.joblib'
    el_copy = release / manifest['provenance_files']['element_table_copy']
    _require(sha256(q1_path) == EXPECTED_PRIMARY_SHA256, 'q1_v2_final.joblib SHA-256 mismatch')
    _require(sha256(b2_path) == EXPECTED_BACKUP_SHA256, 'q1_v2_backup_b2.joblib SHA-256 mismatch')
    _require(sha256(q23_path) == EXPECTED_Q23_SHA256, 'q23_v2_final.joblib SHA-256 mismatch')
    _require(sha256(el_copy) == ELEMENT_TABLE_SHA256, 'Copied element table SHA-256 mismatch')

    with threadpool_limits(limits=1):
        q1_art = joblib.load(q1_path)
        _require(q1_art.train_splits == ['02'], f'Q1 must be 02-only, got {q1_art.train_splits}')
        rows_04, info_04 = official('04', labeled=False)
        _require(info_04 == manifest['inputs']['04'], 'Official 04 info mismatch')
        comp_04 = composition(rows_04)
        q1_pred, _, _ = q1_art.predict_details(comp_04, element_table_path=el_copy)

        with simulated_missing_element_table():
            b2_art = joblib.load(b2_path)
            _require(b2_art.train_splits == ['02'], f'Backup B2 must be 02-only, got {b2_art.train_splits}')
            b2_pred, _, _ = b2_art.predict_details(comp_04)

        q23_art = joblib.load(q23_path)
        _require(q23_art.train_splits == ['02', '03'], f'Q23 must be 02+03, got {q23_art.train_splits}')

    def _verify_csv(fname, orig_rows, expected_pool, expected_version, replay_vals):
        cols, exported = _read_csv(release / fname)
        _require(cols == Q1_V2_FIELDS, f'Wrong schema in {fname}: {cols}')
        _require(len(exported) == len(orig_rows), f'Wrong length in {fname}')
        max_diff = 0.0
        for idx, (row, orig) in enumerate(zip(exported, orig_rows)):
            _require(all(row[k] == orig[k] for k in COMPOSITION), f'Metadata/order changed in {fname} at {idx}')
            _require(row['pool'] == row['source_pool'] == expected_pool, f'Pool mismatch in {fname} at {idx}')
            _require(row['model_version'] == expected_version, f'Model version mismatch in {fname} at {idx}')
            val = float(row['V_hat'])
            _require(np.isfinite(val) and val >= 0.0, f'Invalid score in {fname} at {idx}')
            _require(row['V_hat'] == format(float(replay_vals[idx]), '.17g'), f'Exact V_hat string mismatch in {fname} at {idx}')
            max_diff = max(max_diff, abs(val - float(replay_vals[idx])))
        return exported, max_diff

    _, q1_diff = _verify_csv('q1_holdout_predictions.csv', rows_04, '04', PRIMARY_MODEL_VERSION, q1_pred)
    _, b2_diff = _verify_csv('q1_holdout_predictions_b2_backup.csv', rows_04, '04', BACKUP_MODEL_VERSION, b2_pred)

    combined_expected = []
    by_id = {}
    pool_diffs = {}
    with threadpool_limits(limits=1):
        for code in ('07', '08', '11', '12'):
            orig, info = official(code, labeled=False)
            _require(info == manifest['inputs'][code], f'Official {code} input mismatch')
            replay_p = q23_art.predict(composition(orig), element_table_path=el_copy)
            exported, diff = _verify_csv(manifest['outputs'][code]['file'], orig, code, Q23_MODEL_VERSION, replay_p)
            pool_diffs[code] = diff
            combined_expected.extend(exported)
            for row in exported:
                _require(by_id.setdefault(row['id'], row['V_hat']) == row['V_hat'], f'Cross-pool discrepancy for id {row["id"]}')

    _, comb_rows = _read_csv(release / manifest['combined_output']['file'])
    _require(comb_rows == combined_expected and sha256(release / manifest['combined_output']['file']) == manifest['combined_output']['sha256'],
             'Combined candidate_predictions.csv mismatch')

    snap = manifest['source_snapshot']
    bundle = release / snap['file']
    _require(sha256(bundle) == snap['bundle_sha256'], 'V2 source bundle SHA-256 mismatch')
    heads = subprocess.check_output(['git', 'bundle', 'list-heads', str(bundle)], text=True).strip()
    _require(heads == f'{snap["commit"]} refs/heads/{snap["branch"]}', f'Unexpected bundle head: {heads}')
    if check_source_hashes:
        for rel, expected in snap['files'].items():
            _require(sha256(V2_ROOT / rel) == expected, f'Workspace code differs from v2_source.bundle: {rel}')

    return {
        'status': 'PASS',
        'handoff_version': manifest['handoff_version'],
        'files_verified': len(hashes),
        'v12_archive_preserved': 'PASS',
        'q1_04_replay_max_diff': q1_diff,
        'b2_04_replay_max_diff': b2_diff,
        'b2_missing_table_isolation': 'PASS',
        'q23_replay_max_diff': pool_diffs,
        'combined_rows': len(comb_rows),
        'source_bundle_commit': snap['commit'],
    }


def audit_synced_q23():
    """Verify synced experiments/q2 and experiments/q3 independent audit JSONs against V2 manifests."""
    from q2.audit import audit as audit_q2
    try:
        import kaiwu as kw
    except ImportError:
        kw = None

    q2_dirs = {code: V2_ROOT / f'experiments/q2/pool_{code}' for code in ('07', '11')}
    q2_res = {code: audit_q2(V2_ROOT, d, kw=kw) for code, d in q2_dirs.items()}

    from q3.compare import compare_all
    q3_res = compare_all(kw=kw)
    return {'q2': q2_res, 'q3': q3_res}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, default=V2_HANDOFF_DIR)
    parser.add_argument('--check-q23', action='store_true')
    parser.add_argument('--skip-source-check', action='store_true')
    parser.add_argument('--out', type=Path, default=V2_ROOT / 'audit' / 'v2_acceptance.json')
    args = parser.parse_args()

    res = {'handoff_v2': audit_v2_handoff(args.release, check_source_hashes=not args.skip_source_check)}
    if args.check_q23:
        res['q23_experiments'] = audit_synced_q23()
    res['status'] = 'PASS'
    write_json(args.out, res)
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()
