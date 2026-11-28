"""Shared leak-free optimization, calibration, smearing, and 3-split evaluation harness for V2-03 through V2-07."""

from pathlib import Path
from statistics import mean, stdev
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OrdinalEncoder

from q1.baselines import sha256, write_table
from q1.experiments import official, write_json, xy
from q1.surrogates import HIST_PARAMS, NON_GAP, SEED, ZERO_GAP_PENALTY, gap_penalty
from q1_v2 import ELEMENT_TABLE_SHA256
from q1_v2.evaluation import (
    SUBSPACES,
    cross_split_rank_stability,
    evaluate_pool,
    evaluate_submodels,
    extract_failure_cases,
    fold_scale_diagnostics,
    paired_cluster_bootstrap,
)
from q1_v2.features import build_phys_matrix, load_verified_element_table
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest

ALLOWED_HGB_BASE = {k: v for k, v in HIST_PARAMS.items() if k != 'categorical_features'}


def ab_pair_keys(comp):
    """Build deterministic string cluster IDs 'A|B' for GroupKFold."""
    comp_arr = np.asarray(comp, dtype=str)
    return np.array([f'{row[0]}|{row[1]}' for row in comp_arr], dtype=object)


def clip_probs(probs, eps=1e-6):
    return np.clip(np.asarray(probs, dtype=np.float64), eps, 1.0 - eps)


def probs_to_logit(probs, eps=1e-6):
    p = clip_probs(probs, eps=eps)
    return np.log(p / (1.0 - p))


def calibration_diagnostics(y_true, p_pred, n_bins=10):
    """Compute ECE (equal-width bins), log-loss, predicted pos mean, and prevalence."""
    y = np.asarray(y_true, dtype=np.float64)
    p = clip_probs(p_pred, eps=1e-7)
    log_loss = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (p >= lo) & (p <= hi if hi == 1.0 else p < hi)
        if np.any(mask):
            ece += (float(mask.sum()) / n) * abs(float(y[mask].mean()) - float(p[mask].mean()))
    return {
        'ece_10bin': float(ece),
        'log_loss': log_loss,
        'pred_pos_mean': float(p.mean()),
        'true_pos_rate': float(y.mean()),
    }


def make_hgb_classifier(cat_mask=None, seed=SEED, **overrides):
    params = dict(ALLOWED_HGB_BASE)
    params.update(overrides)
    return HistGradientBoostingClassifier(random_state=seed, categorical_features=cat_mask, **params)


def make_hgb_regressor(cat_mask=None, seed=SEED, **overrides):
    params = dict(ALLOWED_HGB_BASE)
    params.update(overrides)
    return HistGradientBoostingRegressor(random_state=seed, categorical_features=cat_mask, **params)


def fit_predict_classifier_head(
    x_fit,
    y_fit,
    groups_fit,
    x_held,
    cat_mask=None,
    seed=SEED,
    clf_params=None,
    pos_weight=1.0,
    calibration=None,
    inner_splits=5,
):
    """Fit classifier head inside fit fold only, with optional sample_weight and leak-free grouped inner CV calibration."""
    y_bin = np.asarray(y_fit, dtype=bool)
    params = dict(clf_params or {})
    sw_fit = None
    if pos_weight is not None and float(pos_weight) != 1.0:
        sw_fit = np.where(y_bin, float(pos_weight), 1.0)

    if calibration in ('platt', 'isotonic'):
        uniq = int(len(np.unique(groups_fit)))
        k = min(int(inner_splits), uniq)
        if k < 2:
            raise ValueError(f'Need >=2 distinct (A,B) groups for inner calibration, got {uniq}')
        gkf = GroupKFold(n_splits=k)
        oof_p = np.empty(len(y_bin), dtype=np.float64)
        for tr_idx, va_idx in gkf.split(x_fit, y_bin, groups_fit):
            inner_mdl = make_hgb_classifier(cat_mask=cat_mask, seed=seed, **params)
            if sw_fit is not None:
                inner_mdl.fit(x_fit[tr_idx], y_bin[tr_idx], sample_weight=sw_fit[tr_idx])
            else:
                inner_mdl.fit(x_fit[tr_idx], y_bin[tr_idx])
            oof_p[va_idx] = inner_mdl.predict_proba(x_fit[va_idx])[:, 1]

        full_mdl = make_hgb_classifier(cat_mask=cat_mask, seed=seed, **params)
        if sw_fit is not None:
            full_mdl.fit(x_fit, y_bin, sample_weight=sw_fit)
        else:
            full_mdl.fit(x_fit, y_bin)
        raw_held = full_mdl.predict_proba(x_held)[:, 1]

        if calibration == 'platt':
            z_oof = probs_to_logit(oof_p)[:, None]
            cal = LogisticRegression(C=1e6, solver='lbfgs', max_iter=1000)
            cal.fit(z_oof, y_bin.astype(int))
            return clip_probs(cal.predict_proba(probs_to_logit(raw_held)[:, None])[:, 1])
        iso = IsotonicRegression(y_min=1e-6, y_max=1.0 - 1e-6, out_of_bounds='clip')
        iso.fit(oof_p, y_bin.astype(np.float64))
        return clip_probs(iso.predict(raw_held))

    if calibration is not None:
        raise ValueError(f'Unknown calibration mode: {calibration}')

    full_mdl = make_hgb_classifier(cat_mask=cat_mask, seed=seed, **params)
    if sw_fit is not None:
        full_mdl.fit(x_fit, y_bin, sample_weight=sw_fit)
    else:
        full_mdl.fit(x_fit, y_bin)
    return full_mdl.predict_proba(x_held)[:, 1]


def assemble_violation(parts, mode='standard'):
    """Assemble Q1 violation score & raw uncapped score from submodel prediction dict."""
    f = np.asarray(parts['e_form'], dtype=np.float64)
    p = np.asarray(parts['positive'], dtype=np.float64)
    f_pen = (np.maximum(f - 0.21, 0.0) / 0.5) ** 2

    if 'gap_penalty_positive' in parts:
        g_pen = np.maximum(np.asarray(parts['gap_penalty_positive'], dtype=np.float64), 0.0)
    else:
        pos_gap = np.maximum(np.asarray(parts['gap_positive'], dtype=np.float64), 0.0)
        g_pen = gap_penalty(pos_gap)

    if mode == 'standard':
        vb = np.asarray(parts['vbm'], dtype=np.float64)
        cb = np.asarray(parts['cbm'], dtype=np.float64)
        other = f_pen + (np.maximum(5.73 - vb, 0.0) / 0.5) ** 2 + (np.maximum(cb - 4.50, 0.0) / 0.5) ** 2
        raw = other + (1.0 - p) * ZERO_GAP_PENALTY + p * g_pen
    elif mode == 'regime_mix':
        vb0 = np.asarray(parts['vbm_zero'], dtype=np.float64)
        cb0 = np.asarray(parts['cbm_zero'], dtype=np.float64)
        vb1 = np.asarray(parts['vbm_pos'], dtype=np.float64)
        cb1 = np.asarray(parts['cbm_pos'], dtype=np.float64)
        pen0 = (np.maximum(5.73 - vb0, 0.0) / 0.5) ** 2 + (np.maximum(cb0 - 4.50, 0.0) / 0.5) ** 2
        pen1 = (np.maximum(5.73 - vb1, 0.0) / 0.5) ** 2 + (np.maximum(cb1 - 4.50, 0.0) / 0.5) ** 2
        raw = f_pen + (1.0 - p) * (pen0 + ZERO_GAP_PENALTY) + p * (pen1 + g_pen)
    else:
        raise ValueError(f'Unknown assembly mode: {mode}')

    return np.maximum(raw, 0.0), raw


def build_base_design(
    comp_fit,
    comp_held,
    phys_fit=None,
    phys_held=None,
    use_categorical=True,
    extra_fit=None,
    extra_held=None,
):
    """Build leak-free fit/held matrices and categorical_features mask inside one CV fold."""
    blocks_fit = []
    blocks_held = []
    cat_flags = []

    if use_categorical:
        enc = OrdinalEncoder(handle_unknown='error')
        c_fit = enc.fit_transform(np.asarray(comp_fit, dtype=str)).astype(np.float64)
        c_held = enc.transform(np.asarray(comp_held, dtype=str)).astype(np.float64)
        blocks_fit.append(c_fit)
        blocks_held.append(c_held)
        cat_flags.extend([True] * c_fit.shape[1])

    for arr_fit, arr_held in ((phys_fit, phys_held), (extra_fit, extra_held)):
        if arr_fit is not None:
            a_f = np.asarray(arr_fit, dtype=np.float64)
            a_h = np.asarray(arr_held, dtype=np.float64)
            blocks_fit.append(a_f)
            blocks_held.append(a_h)
            cat_flags.extend([False] * a_f.shape[1])

    x_fit = np.hstack(blocks_fit) if len(blocks_fit) > 1 else blocks_fit[0]
    x_held = np.hstack(blocks_held) if len(blocks_held) > 1 else blocks_held[0]
    cat_mask = tuple(cat_flags) if use_categorical else None
    return x_fit, x_held, cat_mask


def run_ablation_suite(
    stage_name,
    out_dir,
    experiment_specs,
    run_fold_fn,
    baseline_pairs,
    compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
    extra_config=None,
    n_boot=1000,
    allow_overwrite=False,
):
    """Execute 3-split unified evaluation, bootstrap comparison, and atomic artifact publishing.

    experiment_specs: list of dicts with at least {'name': str, 'phys_group': str|None, 'use_categorical': bool, ...}.
    run_fold_fn(spec, split_seed, fold, ctx) -> (pred, raw, parts, fit_seconds, predict_seconds).
    baseline_pairs: list of (baseline_name, candidate_name) tuples for paired cluster bootstrap.
    """
    out_dir = out_dir.resolve()
    if out_dir.exists() and not allow_overwrite:
        raise FileExistsError(f'Output directory already exists: {out_dir}')

    train_rows, train_manifest = official('02', labeled=True)
    splits, split_meta = load_three_splits_manifest()
    comp, targets, truth = xy(train_rows)
    ids = np.array([int(r['id']) for r in train_rows])
    x_col = comp[:, 2]
    groups_all = ab_pair_keys(comp)
    needed_groups = {sp.get('phys_group') for sp in experiment_specs if sp.get('phys_group')}
    table = load_verified_element_table() if needed_groups else None
    phys_cache = {g: build_phys_matrix(comp, g, table=table) for g in sorted(needed_groups)}

    ctx = {
        'comp': comp,
        'targets': targets,
        'truth': truth,
        'ids': ids,
        'x_col': x_col,
        'groups': groups_all,
        'phys_cache': phys_cache,
        'element_table': table,
        'fold_cache': {},
    }

    fold_rows, merged_rows, submodel_rows, clf_rows, clf_cal_rows, drift_rows, failure_rows = (
        [], [], [], [], [], [], []
    )
    oof_store = {}
    t_stage0 = perf_counter()

    for split_seed in THREE_SPLIT_SEEDS:
        folds = splits[split_seed]
        for spec in experiment_specs:
            exp_name = spec['name']
            scores_oof = np.empty(len(ids), dtype=np.float64)
            raw_oof = np.empty(len(ids), dtype=np.float64)
            parts_oof = {}

            for fold in range(1, 6):
                held = folds == fold
                fit = ~held
                pred, raw, parts, fit_s, pred_s = run_fold_fn(spec, split_seed, fold, fit, held, ctx)
                scores_oof[held] = pred
                raw_oof[held] = raw
                for hk, hv in parts.items():
                    parts_oof.setdefault(hk, np.empty(len(ids), dtype=np.float64))[held] = hv
                for sp_name, mask_fn in SUBSPACES.items():
                    sub = mask_fn(x_col[held])
                    ev = evaluate_pool(ids[held][sub], truth[held][sub], targets['gap'][held][sub], pred[sub], raw[sub])
                    fold_rows.append({
                        'model': exp_name,
                        'group_seed': split_seed,
                        'fold': fold,
                        'space': sp_name,
                        'fit_seconds': fit_s,
                        'predict_seconds': pred_s,
                        **ev,
                    })

            oof_store[exp_name, split_seed] = scores_oof
            for sp_name, mask_fn in SUBSPACES.items():
                sub = mask_fn(x_col)
                ev = evaluate_pool(ids[sub], truth[sub], targets['gap'][sub], scores_oof[sub], raw_oof[sub])
                merged_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **ev})
                s_rows, c_row = evaluate_submodels(
                    {k: v[sub] for k, v in targets.items()},
                    truth[sub],
                    {k: v[sub] for k, v in parts_oof.items()},
                )
                for sr in s_rows:
                    submodel_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **sr})
                if c_row is not None:
                    cal = calibration_diagnostics(targets['gap'][sub] > 0.0, parts_oof['positive'][sub])
                    clf_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **c_row, **cal})
                    clf_cal_rows.append({'model': exp_name, 'group_seed': split_seed, 'space': sp_name, **cal})

            d_list, d_sum = fold_scale_diagnostics(folds, truth, scores_oof)
            for dl in d_list:
                drift_rows.append({'model': exp_name, 'group_seed': split_seed, **dl, **d_sum})
            failure_rows.extend(
                extract_failure_cases(ids, comp, truth, targets, exp_name, split_seed, scores_oof, parts_oof)
            )
        print(f'[{stage_name}] Completed group_seed={split_seed} ({len(experiment_specs)} specs).', flush=True)

    comp_rows = []
    for spec in experiment_specs:
        exp_name = spec['name']
        for sp_name in SUBSPACES:
            recs = [r for r in merged_rows if r['model'] == exp_name and r['space'] == sp_name]
            f_recs = [r for r in fold_rows if r['model'] == exp_name and r['space'] == sp_name]
            row = {'model': exp_name, 'space': sp_name, 'splits': len(recs)}
            for key in (
                'mae', 'rmse', 'spearman', 'low_V_mae', 'screening_score',
                'top_25_overlap_rate', 'top_50_overlap_rate',
                'top_25_min_true_V', 'top_50_low_v_recall',
                'top_50_true_zero_gap', 'top_50_max_true_V', 'max_abs_error',
            ):
                vals = [r[key] for r in recs if r[key] is not None]
                row[f'merged_{key}_mean'] = mean(vals) if vals else None
                row[f'merged_{key}_min'] = min(vals) if vals else None
                row[f'merged_{key}_max'] = max(vals) if vals else None
            f_scr = [r['screening_score'] for r in f_recs if r['screening_score'] is not None]
            row['per_fold_screening_mean'] = mean(f_scr) if f_scr else None
            row['per_fold_screening_sd'] = stdev(f_scr) if len(f_scr) > 1 else None
            sub_mask = SUBSPACES[sp_name](x_col)
            stab = cross_split_rank_stability(
                ids[sub_mask],
                {s: oof_store[exp_name, s][sub_mask] for s in THREE_SPLIT_SEEDS},
            )
            row.update(stab)
            comp_rows.append(row)

    boot_rows = []
    for base_name, cand_name in baseline_pairs:
        for split_seed in THREE_SPLIT_SEEDS:
            for sp_name, mask_fn in SUBSPACES.items():
                sub = mask_fn(x_col)
                b_res = paired_cluster_bootstrap(
                    ids[sub],
                    comp[sub, :2],
                    truth[sub],
                    targets['gap'][sub],
                    oof_store[base_name, split_seed][sub],
                    oof_store[cand_name, split_seed][sub],
                    n_boot=n_boot,
                    seed=SEED,
                )
                boot_rows.append({
                    'baseline': base_name,
                    'candidate': cand_name,
                    'group_seed': split_seed,
                    'space': sp_name,
                    **b_res,
                })

    elapsed_s = perf_counter() - t_stage0
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    if out_dir.exists() and allow_overwrite:
        import shutil
        shutil.rmtree(out_dir)

    with TemporaryDirectory(dir=out_dir.parent, prefix=f'.{stage_name.lower()}-') as tmp:
        stage = Path(tmp) / 'run'
        stage.mkdir()
        write_table(stage / 'metrics_summary.csv', merged_rows)
        write_table(stage / 'fold_metrics.csv', fold_rows)
        write_table(stage / 'model_comparison.csv', comp_rows)
        write_table(stage / 'submodel_metrics.csv', submodel_rows)
        write_table(stage / 'classifier_metrics.csv', clf_rows)
        write_table(stage / 'fold_scale_drift.csv', drift_rows)
        write_table(stage / 'failure_cases.csv', failure_rows)
        write_json(stage / 'bootstrap_paired.json', {'results': boot_rows})

        oof_rows = []
        spec_names = [s['name'] for s in experiment_specs]
        for idx in range(len(ids)):
            base_rec = {'id': int(ids[idx]), 'A': comp[idx, 0], 'B': comp[idx, 1], 'X': comp[idx, 2], 'V_true': float(truth[idx])}
            for s in THREE_SPLIT_SEEDS:
                base_rec[f'fold_seed_{s}'] = int(splits[s][idx])
                for mname in spec_names:
                    base_rec[f'V_hat_{mname}_seed{s}'] = float(oof_store[mname, s][idx])
            oof_rows.append(base_rec)
        write_table(stage / 'oof_predictions.csv', oof_rows)

        cfg = {
            'stage': stage_name,
            'external_compliance_status': compliance_status,
            'train': train_manifest,
            'splits_sha256': split_meta['manifest_csv_sha256'],
            'element_table_sha256': ELEMENT_TABLE_SHA256 if needed_groups else None,
            'hist_params_base': ALLOWED_HGB_BASE,
            'experiments': experiment_specs,
            'baseline_pairs': baseline_pairs,
            'bootstrap_draws': n_boot,
            'elapsed_seconds': round(elapsed_s, 2),
        }
        if extra_config:
            cfg.update(extra_config)
        write_json(stage / 'experiment_config.json', cfg)
        output_hashes = {p.name: sha256(p) for p in sorted(stage.iterdir()) if p.is_file()}
        write_json(stage / 'output_hashes.json', output_hashes)
        stage.rename(out_dir)

    print(f'Published {stage_name} ({elapsed_s:.1f}s) -> {out_dir}', flush=True)
    return out_dir

