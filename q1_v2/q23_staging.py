"""Retrain Q2/Q3 staging models (C5__bag5 primary + A1__single ranking control) on 02+03 and audit candidate pools."""

import argparse
import csv
import json
import platform
import shutil
from importlib.metadata import version
from pathlib import Path
from statistics import correlation, median
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from audit.init_check import COMPOSITION
from q1.baselines import sha256, write_table
from q1.delivery import checked_union
from q1.experiments import composition, official, write_json, xy
from q1.metrics import average_ranks
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256, V2_EXP_DIR, V2_ROOT
from q1_v2.v2_08_pipeline import FROZEN_V2_SPECS, fit_v2_surrogate


Q23_STAGING_DIR = V2_EXP_DIR / 'v2_09_q23_staging'
V12_HANDOFF_DIR = V2_ROOT / 'handoff' / 'v1_2'
STAGING_FIELDS = (*COMPOSITION, 'V_hat', 'pool', 'model_version', 'source_pool')

Q23_MODEL_SPECS = {
    'PlanC_C5__bag5': {
        **next(s for s in FROZEN_V2_SPECS if s['name'] == 'PlanC_C5__bag5'),
        'delivery_version': 'q23_v2_planc_c5_bag5',
        'short_key': 'c5',
    },
    'A1__F2A_D4_C3_G2_N2_N7': {
        **next(s for s in FROZEN_V2_SPECS if s['name'] == 'A1__F2A_D4_C3_G2_N2_N7'),
        'delivery_version': 'q23_v2_planc_a1_single',
        'short_key': 'a1',
    },
}

POOL_FILES = {
    '07': 'q2_pool_predictions.csv',
    '11': 'q2_blind_predictions.csv',
    '08': 'q3_pool_predictions.csv',
    '12': 'q3_blind_predictions.csv',
}


def _stratified_joint_sample(n02, targets_joint, truth_joint, n_total=400):
    rng = np.random.default_rng(20261128)
    idx_02 = np.arange(n02)
    idx_03 = np.arange(n02, len(truth_joint))
    low_pos = np.where((truth_joint < 5.0) & (targets_joint['gap'] > 0.0))[0]
    wide_pos = np.where(targets_joint['gap'] > 5.0)[0]
    picks = [
        rng.choice(idx_02, size=min(120, len(idx_02)), replace=False),
        rng.choice(idx_03, size=min(120, len(idx_03)), replace=False),
        rng.choice(low_pos, size=min(100, len(low_pos)), replace=False),
        rng.choice(wide_pos, size=min(60, len(wide_pos)), replace=False),
    ]
    return np.unique(np.concatenate(picks))[:n_total]


def _load_v12_pool_rows():
    v12 = {}
    for code, fname in POOL_FILES.items():
        with (V12_HANDOFF_DIR / fname).open(encoding='utf-8-sig', newline='') as handle:
            v12[code] = list(csv.DictReader(handle))
    return v12


def _export_staged_handoff(stage_root, art, model_path, model_sha, pools_raw, pools_info, union_unique, union_pred, union_raw, union_parts, joint_manifest):
    stage_root.mkdir(parents=True, exist_ok=True)
    by_id_pred = dict(zip(union_unique, union_pred))
    by_id_raw = dict(zip(union_unique, union_raw))
    by_id_parts = {
        k: dict(zip(union_unique, union_parts[k]))
        for k in ('positive', 'gap_positive', 'e_form', 'vbm', 'cbm')
    }

    outputs_meta = {}
    combined = []
    for code, source_rows in pools_raw.items():
        scored = []
        for r in source_rows:
            rid = r['id']
            scored.append({
                **{k: r[k] for k in COMPOSITION},
                'V_hat': format(float(by_id_pred[rid]), '.17g'),
                'pool': code,
                'model_version': art.version,
                'source_pool': code,
            })
        fname = POOL_FILES[code]
        write_table(stage_root / fname, scored)
        combined.extend(scored)

        ordered = sorted(scored, key=lambda row: (float(row['V_hat']), int(row['id'])))
        vals = [float(row['V_hat']) for row in ordered]
        outputs_meta[code] = {
            'file': fname,
            'sha256': sha256(stage_root / fname),
            'rows': len(source_rows),
            'min_score': vals[0],
            'max_score': vals[-1],
            'first_to_second_gap': vals[1] - vals[0],
            'tied_minima': vals.count(vals[0]),
            'top25_boundary_ties': vals.count(vals[24]),
            'top50_boundary_ties': vals.count(vals[49]),
            'raw_negative_count': sum(float(by_id_raw[r['id']]) < 0.0 for r in source_rows),
            'lowest_5': [{k: row[k] for k in ('id', 'formula', 'A', 'B', 'X', 'V_hat')} for row in ordered[:5]],
        }

    write_table(stage_root / 'candidate_predictions.csv', combined)

    detail_rows = []
    for rid, r in union_unique.items():
        detail_rows.append({
            **{k: r[k] for k in COMPOSITION},
            'model_version': art.version,
            'V_hat': format(float(by_id_pred[rid]), '.17g'),
            'V_hat_raw': format(float(by_id_raw[rid]), '.17g'),
            'pred_positive': format(float(by_id_parts['positive'][rid]), '.17g'),
            'pred_gap_positive': format(float(by_id_parts['gap_positive'][rid]), '.17g'),
            'pred_e_form': format(float(by_id_parts['e_form'][rid]), '.17g'),
            'pred_vbm': format(float(by_id_parts['vbm'][rid]), '.17g'),
            'pred_cbm': format(float(by_id_parts['cbm'][rid]), '.17g'),
        })
    write_table(stage_root / 'submodel_details_union.csv', detail_rows)

    export_rel = stage_root.relative_to(V2_ROOT).as_posix()
    manifest = {
        'handoff_version': f'q23_staging_{art.version}',
        'staging_only': True,
        'export_root': export_rel,
        'primary_pools': {'Q2': '07', 'Q3': '08'},
        'blind_alternatives': {'Q2': '11', 'Q3': '12'},
        'inputs': {
            '02': joint_manifest['02'],
            '03': joint_manifest['03'],
            **pools_info,
        },
        'score_columns': STAGING_FIELDS,
        'model_training': {
            art.version: {
                'version': art.version,
                'name': art.name,
                'route': art.route,
                'compliance_status': art.compliance_status,
                'train_splits': list(art.train_splits),
                'joint_rows': joint_manifest['joint_rows'],
                'seeds': list(art.seeds),
                'max_features': art.max_features,
                'feature_count': len(art.feature_names),
                'model_file': model_path.relative_to(V2_ROOT).as_posix(),
                'model_sha256': model_sha,
                'element_table_sha256': art.element_table_sha256,
                'timings': art.timings,
            }
        },
        'outputs': outputs_meta,
        'combined_output': {
            'file': 'candidate_predictions.csv',
            'rows': len(combined),
            'sha256': sha256(stage_root / 'candidate_predictions.csv'),
        },
        'submodel_details': {
            'file': 'submodel_details_union.csv',
            'rows': len(detail_rows),
            'sha256': sha256(stage_root / 'submodel_details_union.csv'),
        },
    }
    write_json(stage_root / 'manifest.json', manifest)
    return manifest


def _analyze_pools_and_forensics(
    pools_raw,
    known_split_by_id,
    known_rows_by_id,
    seen_pairs_0203,
    union_preds,
    union_parts,
    v12_pools,
):
    c5_by_id = union_preds['c5']
    a1_by_id = union_preds['a1']
    c5_parts = union_parts['c5']
    a1_parts = union_parts['a1']

    summary = {}
    forensics_rows = []
    for code, source_rows in pools_raw.items():
        ids_int = np.array([int(r['id']) for r in source_rows])
        v12_rows = v12_pools[code]
        if [r['id'] for r in v12_rows] != [r['id'] for r in source_rows]:
            raise ValueError(f'V1.2 pool {code} alignment mismatch')
        v12_by_id = {r['id']: float(r['V_hat']) for r in v12_rows}

        scores = {
            'C5': np.array([float(c5_by_id[r['id']]) for r in source_rows]),
            'A1': np.array([float(a1_by_id[r['id']]) for r in source_rows]),
            'V12': np.array([float(v12_by_id[r['id']]) for r in source_rows]),
        }
        orders = {m: np.lexsort((ids_int, arr)) for m, arr in scores.items()}
        rank_lookup = {m: {source_rows[idx]['id']: r_i + 1 for r_i, idx in enumerate(ord_arr)} for m, ord_arr in orders.items()}

        def _overlap_stats(m1, m2):
            sp = correlation(average_ranks(scores[m1].tolist()), average_ranks(scores[m2].tolist()))
            return {
                'spearman': round(float(sp), 6),
                'top10_overlap': len(set(orders[m1][:10].tolist()) & set(orders[m2][:10].tolist())),
                'top25_overlap': len(set(orders[m1][:25].tolist()) & set(orders[m2][:25].tolist())),
                'top50_overlap': len(set(orders[m1][:50].tolist()) & set(orders[m2][:50].tolist())),
            }

        split_counts = {'in_02': 0, 'in_03': 0, 'in_04_unlabeled': 0}
        seen_pair_count = 0
        for r in source_rows:
            sp_tag = known_split_by_id.get(r['id'], '04')
            if sp_tag == '02':
                split_counts['in_02'] += 1
            elif sp_tag == '03':
                split_counts['in_03'] += 1
            else:
                split_counts['in_04_unlabeled'] += 1
            if (r['A'], r['B']) in seen_pairs_0203:
                seen_pair_count += 1

        def _top_list(model_key, n_top=15):
            out = []
            for rank_num, row_idx in enumerate(orders[model_key][:n_top], start=1):
                r = source_rows[row_idx]
                rid = r['id']
                known_r = known_rows_by_id.get(rid)
                out.append({
                    'rank': rank_num,
                    'id': rid,
                    'formula': r['formula'],
                    'A': r['A'],
                    'B': r['B'],
                    'X': r['X'],
                    'source_split': known_split_by_id.get(rid, '04'),
                    'ab_seen_in_0203': (r['A'], r['B']) in seen_pairs_0203,
                    'true_V_if_0203': float(known_r['V']) if known_r is not None else None,
                    'true_gap_if_0203': float(known_r['gap']) if known_r is not None else None,
                    'V_hat_C5': round(float(c5_by_id[rid]), 6),
                    'V_hat_A1': round(float(a1_by_id[rid]), 6),
                    'V_hat_V12': round(float(v12_by_id[rid]), 6),
                    'rank_C5': rank_lookup['C5'][rid],
                    'rank_A1': rank_lookup['A1'][rid],
                    'rank_V12': rank_lookup['V12'][rid],
                    'C5_pred_positive': round(float(c5_parts['positive'][rid]), 4),
                    'C5_pred_gap_pos': round(float(c5_parts['gap_positive'][rid]), 4),
                    'C5_pred_e_form': round(float(c5_parts['e_form'][rid]), 4),
                    'C5_pred_vbm': round(float(c5_parts['vbm'][rid]), 4),
                    'C5_pred_cbm': round(float(c5_parts['cbm'][rid]), 4),
                    'A1_pred_positive': round(float(a1_parts['positive'][rid]), 4),
                    'A1_pred_gap_pos': round(float(a1_parts['gap_positive'][rid]), 4),
                })
            return out

        def _al_f_list(model_key, n_top=50):
            hits = []
            for rank_num, row_idx in enumerate(orders[model_key][:n_top], start=1):
                r = source_rows[row_idx]
                if r['B'] == 'Al' and 'F' in r['X']:
                    rid = r['id']
                    known_r = known_rows_by_id.get(rid)
                    hits.append({
                        'rank': rank_num,
                        'id': rid,
                        'formula': r['formula'],
                        'source_split': known_split_by_id.get(rid, '04'),
                        'true_V_if_0203': float(known_r['V']) if known_r is not None else None,
                        'V_hat': round(float(scores[model_key][row_idx]), 6),
                    })
            return hits

        c5_top25 = _top_list('C5', n_top=25)
        for item in c5_top25:
            forensics_rows.append({'pool': code, **item})

        summary[code] = {
            'rows': len(source_rows),
            'split_composition': split_counts,
            'ab_pairs_seen_in_0203_rows': seen_pair_count,
            'pairwise_rank_agreement': {
                'C5_vs_A1': _overlap_stats('C5', 'A1'),
                'C5_vs_V12': _overlap_stats('C5', 'V12'),
                'A1_vs_V12': _overlap_stats('A1', 'V12'),
            },
            'counts_V_hat_lt_5': {m: int((scores[m] < 5.0).sum()) for m in ('C5', 'A1', 'V12')},
            'al_fluoro_in_top50': {m: _al_f_list(m, 50) for m in ('C5', 'A1', 'V12')},
            'top15_C5': c5_top25[:15],
            'top15_A1': _top_list('A1', n_top=15),
            'top10_V12': _top_list('V12', n_top=10),
        }
    return summary, forensics_rows


def build_q23_staging(out_dir=Q23_STAGING_DIR, overwrite=False):
    """Retrain C5 and A1 on 02+03, verify reload parity, score 07/11/08/12, and run forensic pool checks."""
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        if not overwrite:
            raise FileExistsError(f'Q2/Q3 staging dir already exists: {out_dir}')
        shutil.rmtree(out_dir)

    rows_02, info_02 = official('02', labeled=True)
    rows_03, info_03 = official('03', labeled=True)
    pairs_02 = {(r['A'], r['B']) for r in rows_02}
    pairs_03 = {(r['A'], r['B']) for r in rows_03}
    if pairs_02 & pairs_03:
        raise ValueError('02 and 03 are expected to have disjoint (A, B) pairs')

    joint_rows = rows_02 + rows_03
    comp_joint, targets_joint, truth_joint = xy(joint_rows)
    seen_pairs = pairs_02 | pairs_03
    known_split_by_id = {r['id']: '02' for r in rows_02}
    known_split_by_id.update({r['id']: '03' for r in rows_03})
    known_rows_by_id = {r['id']: r for r in joint_rows}

    joint_manifest = {
        '02': info_02,
        '03': info_03,
        'joint_rows': len(joint_rows),
        'joint_unique_ab_pairs': len(seen_pairs),
    }

    pools_raw, pools_info = {}, {}
    for code in ('07', '11', '08', '12'):
        pools_raw[code], pools_info[code] = official(code, labeled=False)
    union_unique = checked_union(pools_raw.values())
    union_comp = composition(list(union_unique.values()))

    sample_idx = _stratified_joint_sample(len(rows_02), targets_joint, truth_joint, n_total=400)
    sample_comp = comp_joint[sample_idx]

    with TemporaryDirectory(dir=out_dir.parent, prefix='.q23-stage-') as tmp:
        stage = Path(tmp) / 'stage'
        models_dir = stage / 'models'
        models_dir.mkdir(parents=True, exist_ok=True)

        reload_checks = {}
        union_preds = {}
        union_parts = {}
        manifests = {}

        for spec_name, cfg in Q23_MODEL_SPECS.items():
            spec_copy = dict(cfg)
            spec_copy['version'] = cfg['delivery_version']
            print(f'[Q23 STAGE] Fitting {spec_name} ({cfg["delivery_version"]}) on 02+03 (rows={len(joint_rows)})...', flush=True)
            with threadpool_limits(limits=1):
                art = fit_v2_surrogate(spec_copy, comp_joint, targets_joint, joint_manifest)
                art.train_splits = ['02', '03']
                art.train_manifest = joint_manifest
                pred_mem, _, parts_mem = art.predict_details(sample_comp)

            model_path = models_dir / f'{cfg["delivery_version"]}.joblib'
            joblib.dump(art, model_path, compress=3)
            model_sha = sha256(model_path)

            with threadpool_limits(limits=1):
                art_reloaded = joblib.load(model_path)
                if art_reloaded.train_splits != ['02', '03']:
                    raise ValueError(f'Reloaded {cfg["delivery_version"]} train_splits mismatch')
                pred_disk, _, parts_disk = art_reloaded.predict_details(sample_comp)
                v_diff = float(np.max(np.abs(pred_mem - pred_disk)))
                ef_diff = float(np.max(np.abs(parts_mem['e_form'] - parts_disk['e_form'])))
                p_diff = float(np.max(np.abs(parts_mem['positive'] - parts_disk['positive'])))
                if v_diff > 0.0 or ef_diff > 0.0 or p_diff > 0.0:
                    raise ValueError(f'Reload parity mismatch for {cfg["delivery_version"]}: {v_diff}, {ef_diff}, {p_diff}')
                reload_checks[cfg['delivery_version']] = {
                    'sample_rows': len(sample_idx),
                    'max_v_diff': v_diff,
                    'max_e_form_diff': ef_diff,
                    'max_positive_diff': p_diff,
                    'fit_seconds': art.timings['total_fit_seconds'],
                    'model_sha256': model_sha,
                    'size_bytes': model_path.stat().st_size,
                }

                t0 = perf_counter()
                u_pred, u_raw, u_parts = art_reloaded.predict_details(union_comp)
                pred_sec = round(perf_counter() - t0, 4)
            if not np.isfinite(u_pred).all() or (u_pred < 0.0).any() or not np.isfinite(u_raw).all():
                raise ValueError(f'Non-finite or negative pool scores for {cfg["delivery_version"]}')

            # Map back relative to permanent out_dir
            perm_model_path = out_dir / 'models' / model_path.name
            handoff_dir = stage / f'handoff_staging_{cfg["short_key"]}'
            # Temporarily patch export_root relative path cleanly to point to final out_dir
            manifest_obj = _export_staged_handoff(
                handoff_dir,
                art_reloaded,
                model_path,
                model_sha,
                pools_raw,
                pools_info,
                union_unique,
                u_pred,
                u_raw,
                u_parts,
                joint_manifest,
            )
            # Rewrite paths inside manifest so they point to permanent out_dir relative to V2_ROOT
            perm_export_rel = (out_dir / f'handoff_staging_{cfg["short_key"]}').relative_to(V2_ROOT).as_posix()
            manifest_obj['export_root'] = perm_export_rel
            manifest_obj['model_training'][art_reloaded.version]['model_file'] = perm_model_path.relative_to(V2_ROOT).as_posix()
            manifest_obj['union_predict_seconds'] = pred_sec
            write_json(handoff_dir / 'manifest.json', manifest_obj)
            manifests[cfg['short_key']] = manifest_obj

            union_preds[cfg['short_key']] = dict(zip(union_unique, u_pred))
            union_parts[cfg['short_key']] = {
                k: dict(zip(union_unique, u_parts[k]))
                for k in ('positive', 'gap_positive', 'e_form', 'vbm', 'cbm')
            }

        v12_pools = _load_v12_pool_rows()
        comparison, forensics_rows = _analyze_pools_and_forensics(
            pools_raw,
            known_split_by_id,
            known_rows_by_id,
            seen_pairs,
            union_preds,
            union_parts,
            v12_pools,
        )
        write_json(stage / 'candidate_pool_comparison.json', comparison)
        write_table(stage / 'q23_top25_forensics.csv', forensics_rows)
        write_json(
            stage / 'retrain_summary.json',
            {
                'stage': 'V2-09 Q2/Q3 Staging Retrain (02+03)',
                'joint_manifest': joint_manifest,
                'element_table_sha256': ELEMENT_TABLE_SHA256,
                'reload_checks': reload_checks,
                'python': platform.python_version(),
                'packages': {name: version(name) for name in ('numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl')},
            },
        )
        stage.rename(out_dir)

    print(f'[Q23 STAGE] Completed 02+03 retrain & pool scoring into {out_dir}.', flush=True)
    return out_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=Q23_STAGING_DIR)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    build_q23_staging(out_dir=args.out_dir, overwrite=args.overwrite)


if __name__ == '__main__':
    main()
