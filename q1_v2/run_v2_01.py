"""V2-01 runner: unified merged-OOF and per-fold benchmark replay across 3 fixed splits on 02."""

import argparse
import json
import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from statistics import mean, stdev
from tempfile import TemporaryDirectory
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from threadpoolctl import threadpool_limits

from q1.baselines import SEED, composition_encoder, model_templates, sha256, write_table
from q1.experiments import BASELINES, official, write_json, xy
from q1.surrogates import HIST_PARAMS, SPECS, fit_batch
from q1_v2 import V2_01_DIR, V2_ROOT
from q1_v2.evaluation import (
    SUBSPACES,
    cross_split_rank_stability,
    evaluate_pool,
    evaluate_submodels,
    extract_failure_cases,
    fold_scale_diagnostics,
    paired_cluster_bootstrap,
)
from q1_v2.splits import THREE_SPLIT_SEEDS, compute_three_splits, write_three_splits_manifest

CORE_COMPETITORS = ('hgb_direct', 'hgb_gap_mix', 'hgb_gap_expected', 'hgb_gap_hard', 'hgb_gap_soft')
EXTENDED_HGB = (*CORE_COMPETITORS, 'hgb_tail', 'hgb_indirect')
ALL_SPECS = tuple(SPECS.keys())


def _run_sklearn_direct(comp_fit, y_fit, comp_held, name, seed):
    enc = composition_encoder()
    t0 = perf_counter()
    x_fit = enc.fit_transform(comp_fit)
    enc_s = perf_counter() - t0
    model = model_templates()[name]
    if name == 'random_forest':
        model.set_params(random_state=seed)
    t1 = perf_counter()
    model.fit(x_fit, y_fit)
    fit_s = perf_counter() - t1
    t2 = perf_counter()
    pred = model.predict(enc.transform(comp_held))
    pred_s = perf_counter() - t2
    return np.maximum(pred, 0.0), pred, (enc_s, fit_s, pred_s)


def run_v2_01(out_dir, models=ALL_SPECS, n_boot=1000):
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        raise FileExistsError(f'Output directory already exists: {out_dir}')

    # Verify raw 02 data and materialize three fixed split manifests cleanly
    train_rows, train_manifest = official('02', labeled=True)
    _, _, _ = write_three_splits_manifest()
    ids, comp, truth, splits, _, split_diag = compute_three_splits()
    _, targets, _ = xy(train_rows)
    x_col = comp[:, 2]

    fold_rows, merged_rows, submodel_rows, clf_rows, failure_rows, drift_rows = [], [], [], [], [], []
    oof_store = {}  # (model, seed) -> (scores, raw, parts)

    surrogate_models = [m for m in models if m not in BASELINES]
    baseline_models = [m for m in models if m in BASELINES]

    for split_seed in THREE_SPLIT_SEEDS:
        folds = splits[split_seed]
        for name in models:
            oof_store[name, split_seed] = {
                'scores': np.empty(len(ids)),
                'raw': np.empty(len(ids)),
                'parts': {},
            }

        for fold in range(1, 6):
            held = folds == fold
            fit = ~held
            fit_targets = {k: v[fit] for k, v in targets.items()}

            for bname in baseline_models:
                pred, raw, runtime = _run_sklearn_direct(comp[fit], truth[fit], comp[held], bname, SEED)
                oof_store[bname, split_seed]['scores'][held] = pred
                oof_store[bname, split_seed]['raw'][held] = raw
                for sp_name, mask_fn in SUBSPACES.items():
                    sub = mask_fn(x_col[held])
                    ev = evaluate_pool(ids[held][sub], truth[held][sub], targets['gap'][held][sub],
                                       pred[sub], raw[sub])
                    fold_rows.append({'model': bname, 'group_seed': split_seed, 'fold': fold, 'space': sp_name,
                                      'fit_seconds': runtime[1], 'predict_seconds': runtime[2], **ev})

            if surrogate_models:
                fitted, timing = fit_batch(comp[fit], fit_targets, truth[fit], surrogate_models, seed=SEED)
                for sname, mdl in fitted.items():
                    t_p = perf_counter()
                    pred, raw, pred_gap, parts = mdl.predict_details(comp[held])
                    pred_s = perf_counter() - t_p
                    oof_store[sname, split_seed]['scores'][held] = pred
                    oof_store[sname, split_seed]['raw'][held] = raw
                    for hk, hv in parts.items():
                        oof_store[sname, split_seed]['parts'].setdefault(hk, np.empty(len(ids)))[held] = hv
                    if pred_gap is not None:
                        oof_store[sname, split_seed]['parts'].setdefault('_pred_gap', np.empty(len(ids)))[held] = pred_gap
                    for sp_name, mask_fn in SUBSPACES.items():
                        sub = mask_fn(x_col[held])
                        ev = evaluate_pool(ids[held][sub], truth[held][sub], targets['gap'][held][sub],
                                           pred[sub], raw[sub])
                        fold_rows.append({
                            'model': sname, 'group_seed': split_seed, 'fold': fold, 'space': sp_name,
                            'fit_seconds': timing[sname][1], 'predict_seconds': pred_s, **ev,
                        })

        for name in models:
            st = oof_store[name, split_seed]
            scores, raw, parts = st['scores'], st['raw'], st['parts']
            for sp_name, mask_fn in SUBSPACES.items():
                sub = mask_fn(x_col)
                ev = evaluate_pool(ids[sub], truth[sub], targets['gap'][sub], scores[sub], raw[sub])
                merged_rows.append({'model': name, 'group_seed': split_seed, 'space': sp_name, **ev})
            if parts:
                for sp_name, mask_fn in SUBSPACES.items():
                    sub = mask_fn(x_col)
                    sub_targets = {k: v[sub] for k, v in targets.items()}
                    sub_parts = {k: v[sub] for k, v in parts.items()}
                    s_rows, c_row = evaluate_submodels(sub_targets, truth[sub], sub_parts, sub_parts.get('_pred_gap'))
                    for sr in s_rows:
                        submodel_rows.append({'model': name, 'group_seed': split_seed, 'space': sp_name, **sr})
                    if c_row is not None:
                        clf_rows.append({'model': name, 'group_seed': split_seed, 'space': sp_name, **c_row})
            d_list, d_sum = fold_scale_diagnostics(folds, truth, scores)
            for dl in d_list:
                drift_rows.append({'model': name, 'group_seed': split_seed, **dl, **d_sum})
            failure_rows.extend(extract_failure_cases(ids, comp, truth, targets, name, split_seed, scores, parts or None))
        print(f'Completed V2-01 replay for group_seed={split_seed} ({len(models)} models).', flush=True)

    # Multi-split summary comparison + paired bootstrap against hgb_gap_mix
    comp_rows = []
    boot_rows = []
    for name in models:
        for sp_name in SUBSPACES:
            recs = [r for r in merged_rows if r['model'] == name and r['space'] == sp_name]
            f_recs = [r for r in fold_rows if r['model'] == name and r['space'] == sp_name]
            row = {'model': name, 'space': sp_name, 'splits': len(recs)}
            for key in ('mae', 'rmse', 'spearman', 'low_V_mae', 'screening_score',
                        'top_25_overlap_rate', 'top_50_overlap_rate',
                        'top_25_min_true_V', 'top_50_low_v_recall',
                        'top_50_true_zero_gap', 'top_50_max_true_V', 'max_abs_error'):
                vals = [r[key] for r in recs if r[key] is not None]
                row[f'merged_{key}_mean'] = mean(vals) if vals else None
                row[f'merged_{key}_min'] = min(vals) if vals else None
                row[f'merged_{key}_max'] = max(vals) if vals else None
            if f_recs:
                f_scr = [r['screening_score'] for r in f_recs if r['screening_score'] is not None]
                row['per_fold_screening_mean'] = mean(f_scr) if f_scr else None
                row['per_fold_screening_sd'] = stdev(f_scr) if len(f_scr) > 1 else None
            sub_mask = SUBSPACES[sp_name](x_col)
            stab = cross_split_rank_stability(
                ids[sub_mask],
                {s: oof_store[name, s]['scores'][sub_mask] for s in THREE_SPLIT_SEEDS},
            )
            row.update(stab)
            comp_rows.append(row)

        if 'hgb_gap_mix' in models and name != 'hgb_gap_mix':
            for split_seed in THREE_SPLIT_SEEDS:
                for sp_name, mask_fn in SUBSPACES.items():
                    sub = mask_fn(x_col)
                    b_res = paired_cluster_bootstrap(
                        ids[sub], comp[sub, :2], truth[sub], targets['gap'][sub],
                        oof_store['hgb_gap_mix', split_seed]['scores'][sub],
                        oof_store[name, split_seed]['scores'][sub],
                        n_boot=n_boot, seed=SEED,
                    )
                    boot_rows.append({'baseline': 'hgb_gap_mix', 'candidate': name, 'group_seed': split_seed,
                                      'space': sp_name, **b_res})

    git_commit = subprocess.check_output(['git', '-C', str(V2_ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    git_branch = subprocess.check_output(['git', '-C', str(V2_ROOT), 'rev-parse', '--abbrev-ref', 'HEAD'], text=True).strip()

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir.parent, prefix='.v2-01-') as tmp:
        stage = Path(tmp) / 'run'
        stage.mkdir()
        write_table(stage / 'metrics_summary.csv', merged_rows)
        write_table(stage / 'fold_metrics.csv', fold_rows)
        write_table(stage / 'model_comparison.csv', comp_rows)
        if submodel_rows:
            write_table(stage / 'submodel_metrics.csv', submodel_rows)
        if clf_rows:
            write_table(stage / 'classifier_metrics.csv', clf_rows)
        write_table(stage / 'fold_scale_drift.csv', drift_rows)
        if failure_rows:
            write_table(stage / 'failure_cases.csv', failure_rows)
        write_json(stage / 'bootstrap_paired_vs_mix.json', {'results': boot_rows})

        # Write full merged OOF predictions per seed
        oof_rows = []
        for idx in range(len(ids)):
            base_rec = {'id': int(ids[idx]), 'A': comp[idx, 0], 'B': comp[idx, 1], 'X': comp[idx, 2], 'V_true': float(truth[idx])}
            for s in THREE_SPLIT_SEEDS:
                base_rec[f'fold_seed_{s}'] = int(splits[s][idx])
                for mname in models:
                    base_rec[f'V_hat_{mname}_seed{s}'] = float(oof_store[mname, s]['scores'][idx])
            oof_rows.append(base_rec)
        write_table(stage / 'oof_predictions.csv', oof_rows)

        cfg = {
            'stage': 'V2-01',
            'purpose': 'Unified merged-OOF and per-fold historical benchmark replay on 02 across 3 fixed splits (no preset promotion gate).',
            'git_branch': git_branch,
            'git_commit': git_commit,
            'dataset': train_manifest,
            'three_splits': split_diag,
            'models': list(models),
            'seed': SEED,
            'hist_params': HIST_PARAMS,
            'bootstrap_draws': n_boot,
            'python': platform.python_version(),
            'packages': {p: version(p) for p in ('numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl')},
            'external_features_used': False,
        }
        write_json(stage / 'experiment_config.json', cfg)
        output_hashes = {p.name: sha256(p) for p in sorted(stage.iterdir()) if p.is_file()}
        write_json(stage / 'output_hashes.json', output_hashes)
        stage.rename(out_dir)
    print(f'Published V2-01 artifacts to {out_dir}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=V2_01_DIR)
    parser.add_argument('--models', choices=('core_hgb', 'extended_hgb', 'all_12'), default='all_12')
    parser.add_argument('--n-boot', type=int, default=1000)
    args = parser.parse_args()
    selected = {'core_hgb': CORE_COMPETITORS, 'extended_hgb': EXTENDED_HGB, 'all_12': ALL_SPECS}[args.models]
    with threadpool_limits(limits=1):
        run_v2_01(args.out_dir, models=selected, n_boot=args.n_boot)


if __name__ == '__main__':
    main()
