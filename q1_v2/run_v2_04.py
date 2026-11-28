"""V2-04 controlled single-factor gap_positive regression, L1/log1p transform, and Duan residual smearing ablations."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

from q1.surrogates import NON_GAP, SEED, gap_penalty
from q1_v2 import V2_EXP_DIR
from q1_v2.opt_harness import (
    assemble_violation,
    build_base_design,
    fit_predict_classifier_head,
    make_hgb_regressor,
    run_ablation_suite,
)

V2_04_OUT_DIR = V2_EXP_DIR / 'v2_04_gap_regression'

LEAF5_PARAMS = {
    'min_samples_leaf': 5,
    'max_leaf_nodes': 63,
    'max_iter': 300,
    'learning_rate': 0.05,
    'l2_regularization': 0.5,
}
LEAF10_PARAMS = {
    'min_samples_leaf': 10,
    'max_leaf_nodes': 31,
    'max_iter': 250,
    'learning_rate': 0.06,
    'l2_regularization': 1.0,
}

GAP_VARIANTS = [
    {'tag': 'base', 'mode': 'std', 'reg_params': None},
    {'tag': 'G1_leaf5', 'mode': 'std', 'reg_params': LEAF5_PARAMS},
    {'tag': 'G2_leaf10', 'mode': 'std', 'reg_params': LEAF10_PARAMS},
    {'tag': 'G3_l1_base', 'mode': 'std', 'reg_params': {'loss': 'absolute_error'}},
    {'tag': 'G4_l1_leaf5', 'mode': 'std', 'reg_params': {**LEAF5_PARAMS, 'loss': 'absolute_error'}},
    {'tag': 'G5_log1p_smear', 'mode': 'log1p_smear', 'reg_params': LEAF5_PARAMS},
    {'tag': 'G6_add_smear_base', 'mode': 'add_smear', 'reg_params': None},
    {'tag': 'G7_leaf5_add_smear', 'mode': 'add_smear', 'reg_params': LEAF5_PARAMS},
    {'tag': 'G8_direct_gpen_base', 'mode': 'direct_gpen', 'reg_params': None},
    {'tag': 'G9_leaf5_hetero_smear', 'mode': 'hetero_smear', 'reg_params': LEAF5_PARAMS},
]

FEATURE_BASES = [
    ('F0', None, True),
    ('F2-A', 'A', True),
    ('F2-C', 'C', True),
]


def build_specs():
    specs = []
    baseline_pairs = []
    for base_name, phys_group, use_cat in FEATURE_BASES:
        for var in GAP_VARIANTS:
            exp_name = f'{base_name}__{var["tag"]}'
            specs.append({
                'name': exp_name,
                'base_name': base_name,
                'phys_group': phys_group,
                'use_categorical': use_cat,
                'tag': var['tag'],
                'mode': var['mode'],
                'reg_params': var['reg_params'],
            })
            if var['tag'] != 'base':
                baseline_pairs.append((f'{base_name}__base', exp_name))
    return specs, baseline_pairs


def _inner_group_oof_reg(x_sub, y_sub, groups_sub, cat_mask=None, reg_params=None, inner_splits=5):
    uniq = int(len(np.unique(groups_sub)))
    k = min(int(inner_splits), uniq)
    gkf = GroupKFold(n_splits=k)
    oof = np.empty(len(y_sub), dtype=np.float64)
    params = dict(reg_params or {})
    for tr_idx, va_idx in gkf.split(x_sub, y_sub, groups_sub):
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl.fit(x_sub[tr_idx], y_sub[tr_idx])
        oof[va_idx] = mdl.predict(x_sub[va_idx])
    return oof


def _fit_predict_gap_head(x_pos, y_pos, groups_pos, x_held, cat_mask, mode, reg_params):
    params = dict(reg_params or {})
    if mode == 'std':
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl.fit(x_pos, y_pos)
        return {'gap_positive': mdl.predict(x_held)}

    if mode == 'log1p_smear':
        z_pos = np.log1p(np.maximum(y_pos, 0.0))
        z_oof = _inner_group_oof_reg(x_pos, z_pos, groups_pos, cat_mask=cat_mask, reg_params=params)
        res_z = z_pos - z_oof
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl.fit(x_pos, z_pos)
        z_held = mdl.predict(x_held)
        g_draws = np.maximum(np.expm1(z_held[:, None] + res_z[None, :]), 0.0)
        return {
            'gap_positive': g_draws.mean(axis=1),
            'gap_penalty_positive': gap_penalty(g_draws).mean(axis=1),
        }

    if mode == 'add_smear':
        g_oof = _inner_group_oof_reg(x_pos, y_pos, groups_pos, cat_mask=cat_mask, reg_params=params)
        res_g = y_pos - g_oof
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl.fit(x_pos, y_pos)
        g_held = mdl.predict(x_held)
        g_draws = np.maximum(g_held[:, None] + res_g[None, :], 0.0)
        return {
            'gap_positive': g_held,
            'gap_penalty_positive': gap_penalty(g_draws).mean(axis=1),
        }

    if mode == 'hetero_smear':
        g_oof = _inner_group_oof_reg(x_pos, y_pos, groups_pos, cat_mask=cat_mask, reg_params=params)
        res_g = y_pos - g_oof
        edges = np.quantile(g_oof, [1.0 / 3.0, 2.0 / 3.0])
        bin_fit = np.digitize(g_oof, edges)
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl.fit(x_pos, y_pos)
        g_held = mdl.predict(x_held)
        bin_held = np.digitize(g_held, edges)
        pen_out = np.empty(len(g_held), dtype=np.float64)
        for b in (0, 1, 2):
            m_h = bin_held == b
            if not np.any(m_h):
                continue
            r_bin = res_g[bin_fit == b]
            if len(r_bin) < 10:
                r_bin = res_g
            draws = np.maximum(g_held[m_h, None] + r_bin[None, :], 0.0)
            pen_out[m_h] = gap_penalty(draws).mean(axis=1)
        return {'gap_positive': g_held, 'gap_penalty_positive': pen_out}

    if mode == 'direct_gpen':
        mdl_g = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl_g.fit(x_pos, y_pos)
        mdl_p = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl_p.fit(x_pos, gap_penalty(y_pos))
        return {
            'gap_positive': mdl_g.predict(x_held),
            'gap_penalty_positive': np.maximum(mdl_p.predict(x_held), 0.0),
        }

    raise ValueError(f'Unknown V2-04 gap mode: {mode}')


def _get_or_fit_locked_heads(base_name, phys_group, use_categorical, split_seed, fold, fit, held, ctx):
    cache_key = ('v2_04_locked', base_name, split_seed, fold)
    if cache_key in ctx['fold_cache']:
        return ctx['fold_cache'][cache_key]

    comp = ctx['comp']
    targets = ctx['targets']
    x_phys = ctx['phys_cache'][phys_group] if phys_group else None
    x_fit, x_held, cat_mask = build_base_design(
        comp[fit], comp[held],
        None if x_phys is None else x_phys[fit],
        None if x_phys is None else x_phys[held],
        use_categorical=use_categorical,
    )
    t0 = perf_counter()
    locked_parts = {}
    for head in NON_GAP:
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
        mdl.fit(x_fit, targets[head][fit])
        locked_parts[head] = mdl.predict(x_held)
    locked_parts['positive'] = fit_predict_classifier_head(
        x_fit, targets['gap'][fit] > 0.0, ctx['groups'][fit], x_held, cat_mask=cat_mask, seed=SEED
    )
    locked_s = perf_counter() - t0
    bundle = {
        'x_fit': x_fit,
        'x_held': x_held,
        'cat_mask': cat_mask,
        'locked_parts': locked_parts,
        'locked_seconds': locked_s,
    }
    ctx['fold_cache'][cache_key] = bundle
    return bundle


def run_v2_04_fold(spec, split_seed, fold, fit, held, ctx):
    bundle = _get_or_fit_locked_heads(
        spec['base_name'], spec['phys_group'], spec['use_categorical'], split_seed, fold, fit, held, ctx
    )
    pos_fit = ctx['targets']['gap'][fit] > 0.0
    t0 = perf_counter()
    gap_parts = _fit_predict_gap_head(
        bundle['x_fit'][pos_fit],
        ctx['targets']['gap'][fit][pos_fit],
        ctx['groups'][fit][pos_fit],
        bundle['x_held'],
        bundle['cat_mask'],
        spec['mode'],
        spec['reg_params'],
    )
    gap_s = perf_counter() - t0
    parts = {k: v.copy() for k, v in bundle['locked_parts'].items()}
    parts.update(gap_parts)
    pred, raw = assemble_violation(parts, mode='standard')
    return pred, raw, parts, bundle['locked_seconds'] + gap_s, 0.0


def run_v2_04(out_dir=V2_04_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000, allow_overwrite=False):
    if not acknowledge_exploratory_compliance:
        raise PermissionError('V2-04 includes F2-A/F2-C comparisons alongside F0; pass --acknowledge-exploratory-compliance.')
    specs, baseline_pairs = build_specs()
    return run_ablation_suite(
        stage_name='V2-04',
        out_dir=out_dir or V2_04_OUT_DIR,
        experiment_specs=specs,
        run_fold_fn=run_v2_04_fold,
        baseline_pairs=baseline_pairs,
        compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        extra_config={
            'design_note': 'Single-factor gap_positive ablations (capacity, L1, log1p smear, additive/heteroscedastic Duan smearing, direct gap_penalty) with other heads locked per base.',
            'feature_bases': [b[0] for b in FEATURE_BASES],
        },
        n_boot=n_boot,
        allow_overwrite=allow_overwrite,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=None)
    parser.add_argument('--acknowledge-exploratory-compliance', action='store_true')
    parser.add_argument('--n-boot', type=int, default=1000)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        run_v2_04(
            out_dir=args.out_dir or V2_04_OUT_DIR,
            acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
            n_boot=args.n_boot,
            allow_overwrite=args.overwrite,
        )


if __name__ == '__main__':
    main()
