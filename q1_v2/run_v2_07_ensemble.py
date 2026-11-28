"""V2-07 within-fold multi-seed feature-subsampling HGB bagging and ensemble stability validation."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

from q1.surrogates import SEED
from q1_v2 import V2_EXP_DIR
from q1_v2.opt_harness import (
    assemble_violation,
    clip_probs,
    make_hgb_classifier,
    make_hgb_regressor,
    probs_to_logit,
    run_ablation_suite,
)
from q1_v2.run_v2_06_combo import CLF_LEAF5, GAP_LEAF10, LEAF5_PARAMS, _get_designs

V2_07_OUT_DIR = V2_EXP_DIR / 'v2_07_ensemble'
ENSEMBLE_SEEDS_5 = (42, 1729, 31415, 2026, 777)
ENSEMBLE_SEEDS_3 = (42, 1729, 31415)


def build_specs():
    specs = [
        # Single-seed controls from V2-06B
        {
            'name': 'PlanC_C5__single',
            'phys_group': 'C', 'ext_mode': 'D4_p09_val', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N2', 'bag_seeds': (SEED,), 'max_features': 1.0,
        },
        {
            'name': 'PlanC_C8N6__single',
            'phys_group': 'C', 'ext_mode': 'D4_p09_val', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N6', 'bag_seeds': (SEED,), 'max_features': 1.0,
        },
        {
            'name': 'PlanB_B2__single',
            'phys_group': None, 'ext_mode': 'none', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N2', 'gap_mode': 'base', 'bag_seeds': (SEED,), 'max_features': 1.0,
        },
        # Bagged Plan C champions
        {
            'name': 'PlanC_C5__bag5',
            'phys_group': 'C', 'ext_mode': 'D4_p09_val', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N2', 'bag_seeds': ENSEMBLE_SEEDS_5, 'max_features': 0.85,
        },
        {
            'name': 'PlanC_C8N6__bag5',
            'phys_group': 'C', 'ext_mode': 'D4_p09_val', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N6', 'bag_seeds': ENSEMBLE_SEEDS_5, 'max_features': 0.85,
        },
        {
            'name': 'PlanC_C5_C8N6_blend__bag5',
            'phys_group': 'C', 'ext_mode': 'D4_p09_val', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'blend_N2_N6', 'bag_seeds': ENSEMBLE_SEEDS_5, 'max_features': 0.85,
        },
        {
            'name': 'PlanC_C6_cal__bag3_reg5',
            'phys_group': 'C', 'ext_mode': 'D4_p09_val', 'use_categorical': True,
            'clf_mode': 'C8_platt', 'band_mode': 'N2', 'bag_seeds': ENSEMBLE_SEEDS_5, 'clf_seeds': ENSEMBLE_SEEDS_3, 'max_features': 0.85,
        },
        {
            'name': 'PlanC_D1__bag5',
            'phys_group': 'C', 'ext_mode': 'D_all_ext', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N2', 'bag_seeds': ENSEMBLE_SEEDS_5, 'max_features': 0.85,
        },
        # Bagged Plan B (zero external data) champions
        {
            'name': 'PlanB_B2__bag5',
            'phys_group': None, 'ext_mode': 'none', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N2', 'gap_mode': 'base', 'bag_seeds': ENSEMBLE_SEEDS_5, 'max_features': 0.85,
        },
        {
            'name': 'PlanB_B5_C3__bag5',
            'phys_group': None, 'ext_mode': 'D1_stoich_te_reg', 'use_categorical': True,
            'clf_mode': 'C3', 'band_mode': 'N2', 'gap_mode': 'G2', 'bag_seeds': ENSEMBLE_SEEDS_5, 'max_features': 0.85,
        },
        {
            'name': 'PlanB_B5_cal__bag3_reg5',
            'phys_group': None, 'ext_mode': 'D1_stoich_te_reg', 'use_categorical': True,
            'clf_mode': 'C8_platt', 'band_mode': 'N2', 'gap_mode': 'G2', 'bag_seeds': ENSEMBLE_SEEDS_5, 'clf_seeds': ENSEMBLE_SEEDS_3, 'max_features': 0.85,
        },
    ]
    baseline_pairs = [
        ('PlanC_C5__single', 'PlanC_C5__bag5'),
        ('PlanC_C8N6__single', 'PlanC_C8N6__bag5'),
        ('PlanC_C5__single', 'PlanC_C5_C8N6_blend__bag5'),
        ('PlanC_C8N6__single', 'PlanC_C5_C8N6_blend__bag5'),
        ('PlanC_C5__single', 'PlanC_C6_cal__bag3_reg5'),
        ('PlanC_C5__single', 'PlanC_D1__bag5'),
        ('PlanB_B2__single', 'PlanB_B2__bag5'),
        ('PlanB_B2__single', 'PlanB_B5_C3__bag5'),
        ('PlanB_B2__single', 'PlanB_B5_cal__bag3_reg5'),
        ('PlanB_B2__bag5', 'PlanC_C5__bag5'),
        ('PlanB_B2__bag5', 'PlanC_C5_C8N6_blend__bag5'),
    ]
    return specs, baseline_pairs


def _bag_regressors(cache_key, x_fit, y_fit, x_held, cat_mask, params, seeds, max_features, ctx):
    if cache_key in ctx['fold_cache']:
        return ctx['fold_cache'][cache_key]
    preds = []
    for s in seeds:
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=s, max_features=max_features, **params)
        mdl.fit(x_fit, y_fit)
        preds.append(mdl.predict(x_held))
    out = np.mean(preds, axis=0)
    ctx['fold_cache'][cache_key] = out
    return out


def _bag_classifier(cache_key, clf_mode, x_fit, y_bin_fit, groups_fit, x_held, cat_mask, seeds, max_features, ctx):
    if cache_key in ctx['fold_cache']:
        return ctx['fold_cache'][cache_key]
    params = dict(CLF_LEAF5)
    if clf_mode == 'C3':
        preds = []
        for s in seeds:
            mdl = make_hgb_classifier(cat_mask=cat_mask, seed=s, max_features=max_features, **params)
            mdl.fit(x_fit, y_bin_fit)
            preds.append(mdl.predict_proba(x_held)[:, 1])
        out = np.mean(preds, axis=0)
    elif clf_mode == 'C8_platt':
        sw = np.where(y_bin_fit, 4.0, 1.0)
        k = min(5, int(len(np.unique(groups_fit))))
        gkf = GroupKFold(n_splits=k)
        oof_p = np.empty(len(y_bin_fit), dtype=np.float64)
        for tr_i, va_i in gkf.split(x_fit, y_bin_fit, groups_fit):
            in_preds = []
            for s in seeds:
                m_in = make_hgb_classifier(cat_mask=cat_mask, seed=s, max_features=max_features, **params)
                m_in.fit(x_fit[tr_i], y_bin_fit[tr_i], sample_weight=sw[tr_i])
                in_preds.append(m_in.predict_proba(x_fit[va_i])[:, 1])
            oof_p[va_i] = np.mean(in_preds, axis=0)
        held_preds = []
        for s in seeds:
            m_full = make_hgb_classifier(cat_mask=cat_mask, seed=s, max_features=max_features, **params)
            m_full.fit(x_fit, y_bin_fit, sample_weight=sw)
            held_preds.append(m_full.predict_proba(x_held)[:, 1])
        raw_held = np.mean(held_preds, axis=0)
        cal = LogisticRegression(C=1e6, solver='lbfgs', max_iter=1000)
        cal.fit(probs_to_logit(oof_p)[:, None], y_bin_fit.astype(int))
        out = clip_probs(cal.predict_proba(probs_to_logit(raw_held)[:, None])[:, 1])
    else:
        raise ValueError(f'Unknown clf_mode: {clf_mode}')
    ctx['fold_cache'][cache_key] = out
    return out


def run_v2_07_fold(spec, split_seed, fold, fit, held, ctx):
    x_clf_f, x_clf_h, cat_clf, x_reg_f, x_reg_h, cat_reg = _get_designs(
        spec['phys_group'], spec['ext_mode'], split_seed, fold, fit, held, ctx
    )
    targets = ctx['targets']
    pos_fit = targets['gap'][fit] > 0.0
    zero_fit = ~pos_fit

    bag_seeds = tuple(spec['bag_seeds'])
    clf_seeds = tuple(spec.get('clf_seeds', bag_seeds))
    mf = float(spec['max_features'])
    clf_tag = (spec['phys_group'], 'D1_stoich' if spec['ext_mode'] == 'D1_stoich_te_reg' else spec['ext_mode'], split_seed, fold, clf_seeds, mf)
    reg_tag = (spec['phys_group'], spec['ext_mode'], split_seed, fold, bag_seeds, mf)

    t0 = perf_counter()
    p = _bag_classifier(
        ('v207_clf', spec['clf_mode'], clf_tag), spec['clf_mode'],
        x_clf_f, pos_fit, ctx['groups'][fit], x_clf_h, cat_clf, clf_seeds, mf, ctx,
    )
    gap_mode = spec.get('gap_mode', 'G2')
    gap_params = {} if gap_mode == 'base' else GAP_LEAF10
    gap_pos = _bag_regressors(
        ('v207_gap', gap_mode, reg_tag), x_reg_f[pos_fit], targets['gap'][fit][pos_fit],
        x_reg_h, cat_reg, gap_params, bag_seeds, mf, ctx,
    )
    e_form = _bag_regressors(
        ('v207_eform', reg_tag), x_reg_f, targets['e_form'][fit],
        x_reg_h, cat_reg, LEAF5_PARAMS, bag_seeds, mf, ctx,
    )

    band_mode = spec['band_mode']
    if band_mode in ('N2', 'blend_N2_N6'):
        vb0 = _bag_regressors(('v207_vb0', reg_tag), x_reg_f[zero_fit], targets['vbm'][fit][zero_fit], x_reg_h, cat_reg, {}, bag_seeds, mf, ctx)
        cb0 = _bag_regressors(('v207_cb0', reg_tag), x_reg_f[zero_fit], targets['cbm'][fit][zero_fit], x_reg_h, cat_reg, {}, bag_seeds, mf, ctx)
        vb1 = _bag_regressors(('v207_vb1', reg_tag), x_reg_f[pos_fit], targets['vbm'][fit][pos_fit], x_reg_h, cat_reg, LEAF5_PARAMS, bag_seeds, mf, ctx)
        cb1 = _bag_regressors(('v207_cb1', reg_tag), x_reg_f[pos_fit], targets['cbm'][fit][pos_fit], x_reg_h, cat_reg, LEAF5_PARAMS, bag_seeds, mf, ctx)
        vbm_n2 = (1.0 - p) * vb0 + p * vb1
        cbm_n2 = (1.0 - p) * cb0 + p * cb1
    if band_mode in ('N6', 'blend_N2_N6'):
        vbm_n6 = _bag_regressors(('v207_vbm_n6', reg_tag), x_reg_f, targets['vbm'][fit], x_reg_h, cat_reg, LEAF5_PARAMS, bag_seeds, mf, ctx)
        cbm_n6 = _bag_regressors(('v207_cbm_n6', reg_tag), x_reg_f, targets['cbm'][fit], x_reg_h, cat_reg, LEAF5_PARAMS, bag_seeds, mf, ctx)

    if band_mode == 'N2':
        vbm, cbm = vbm_n2, cbm_n2
    elif band_mode == 'N6':
        vbm, cbm = vbm_n6, cbm_n6
    elif band_mode == 'blend_N2_N6':
        vbm = 0.5 * (vbm_n2 + vbm_n6)
        cbm = 0.5 * (cbm_n2 + cbm_n6)
    else:
        raise ValueError(f'Unknown band_mode: {band_mode}')

    elapsed = perf_counter() - t0
    parts = {
        'positive': p.copy(),
        'gap_positive': gap_pos.copy(),
        'e_form': e_form.copy(),
        'vbm': vbm.copy(),
        'cbm': cbm.copy(),
    }
    pred, raw = assemble_violation(parts, mode='standard')
    return pred, raw, parts, elapsed, 0.0


def run_v2_07(out_dir=V2_07_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000, allow_overwrite=False):
    if not acknowledge_exploratory_compliance:
        raise PermissionError('V2-07 includes Plan C ensemble comparisons alongside Plan B; pass --acknowledge-exploratory-compliance.')
    specs, baseline_pairs = build_specs()
    return run_ablation_suite(
        stage_name='V2-07',
        out_dir=out_dir or V2_07_OUT_DIR,
        experiment_specs=specs,
        run_fold_fn=run_v2_07_fold,
        baseline_pairs=baseline_pairs,
        compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        extra_config={
            'design_note': 'Within-fold multi-seed feature-subsampled (max_features=0.85) HGB bagging & N2/N6 band blend stability validation across Plan B and Plan C.',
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
        run_v2_07(
            out_dir=args.out_dir or V2_07_OUT_DIR,
            acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
            n_boot=args.n_boot,
            allow_overwrite=args.overwrite,
        )


if __name__ == '__main__':
    main()
