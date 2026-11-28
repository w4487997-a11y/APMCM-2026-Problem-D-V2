"""V2-05 controlled two-regime (metal vs semiconductor) band-edge decomposition, midgap physics identity, and e_form ablations."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from threadpoolctl import threadpool_limits

from q1.surrogates import SEED
from q1_v2 import V2_EXP_DIR
from q1_v2.opt_harness import (
    assemble_violation,
    build_base_design,
    fit_predict_classifier_head,
    make_hgb_regressor,
    run_ablation_suite,
)

V2_05_OUT_DIR = V2_EXP_DIR / 'v2_05_nongap_regime'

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

NONGAP_VARIANTS = [
    {'tag': 'base', 'kind': 'base'},
    {'tag': 'N1_regime_lin_leaf10', 'kind': 'regime_lin', 'pos_params': LEAF10_PARAMS},
    {'tag': 'N2_regime_lin_leaf5', 'kind': 'regime_lin', 'pos_params': LEAF5_PARAMS},
    {'tag': 'N3_regime_mix_leaf10', 'kind': 'regime_mix', 'pos_params': LEAF10_PARAMS},
    {'tag': 'N4_regime_mix_leaf5', 'kind': 'regime_mix', 'pos_params': LEAF5_PARAMS},
    {'tag': 'N5_midgap_recon_leaf10', 'kind': 'midgap_recon', 'pos_params': LEAF10_PARAMS},
    {'tag': 'N6_cbm_vbm_deep', 'kind': 'pooled_band_deep', 'band_params': LEAF5_PARAMS},
    {'tag': 'N7_eform_deep', 'kind': 'eform_custom', 'eform_params': LEAF5_PARAMS},
    {'tag': 'N8_eform_l1_deep', 'kind': 'eform_custom', 'eform_params': {**LEAF5_PARAMS, 'loss': 'absolute_error'}},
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
        for var in NONGAP_VARIANTS:
            exp_name = f'{base_name}__{var["tag"]}'
            specs.append({
                'name': exp_name,
                'base_name': base_name,
                'phys_group': phys_group,
                'use_categorical': use_cat,
                **var,
            })
            if var['tag'] != 'base':
                baseline_pairs.append((f'{base_name}__base', exp_name))
    return specs, baseline_pairs


def _get_or_fit_locked_gap_and_base(base_name, phys_group, use_categorical, split_seed, fold, fit, held, ctx):
    cache_key = ('v2_05_locked', base_name, split_seed, fold)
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
    pos_fit = targets['gap'][fit] > 0.0
    t0 = perf_counter()

    locked = {}
    locked['positive'] = fit_predict_classifier_head(
        x_fit, pos_fit, ctx['groups'][fit], x_held, cat_mask=cat_mask, seed=SEED
    )
    mdl_gp = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
    mdl_gp.fit(x_fit[pos_fit], targets['gap'][fit][pos_fit])
    locked['gap_positive'] = mdl_gp.predict(x_held)

    for head in ('e_form', 'vbm', 'cbm'):
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
        mdl.fit(x_fit, targets[head][fit])
        locked[head] = mdl.predict(x_held)

    zero_fit = ~pos_fit
    zero_reg = {}
    for head in ('vbm', 'cbm'):
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
        mdl.fit(x_fit[zero_fit], targets[head][fit][zero_fit])
        zero_reg[head] = mdl.predict(x_held)

    locked_s = perf_counter() - t0
    bundle = {
        'x_fit': x_fit,
        'x_held': x_held,
        'cat_mask': cat_mask,
        'pos_fit': pos_fit,
        'locked': locked,
        'zero_reg': zero_reg,
        'locked_seconds': locked_s,
    }
    ctx['fold_cache'][cache_key] = bundle
    return bundle


def run_v2_05_fold(spec, split_seed, fold, fit, held, ctx):
    bundle = _get_or_fit_locked_gap_and_base(
        spec['base_name'], spec['phys_group'], spec['use_categorical'], split_seed, fold, fit, held, ctx
    )
    x_fit = bundle['x_fit']
    x_held = bundle['x_held']
    cat_mask = bundle['cat_mask']
    pos_fit = bundle['pos_fit']
    targets = ctx['targets']

    parts = {
        'positive': bundle['locked']['positive'].copy(),
        'gap_positive': bundle['locked']['gap_positive'].copy(),
        'e_form': bundle['locked']['e_form'].copy(),
        'vbm': bundle['locked']['vbm'].copy(),
        'cbm': bundle['locked']['cbm'].copy(),
    }

    t0 = perf_counter()
    kind = spec['kind']
    asm_mode = 'standard'

    if kind == 'base':
        pass
    elif kind in ('regime_lin', 'regime_mix'):
        p = parts['positive']
        pos_params = spec['pos_params']
        vb0 = bundle['zero_reg']['vbm']
        cb0 = bundle['zero_reg']['cbm']
        mdl_vb1 = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **pos_params)
        mdl_vb1.fit(x_fit[pos_fit], targets['vbm'][fit][pos_fit])
        vb1 = mdl_vb1.predict(x_held)
        mdl_cb1 = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **pos_params)
        mdl_cb1.fit(x_fit[pos_fit], targets['cbm'][fit][pos_fit])
        cb1 = mdl_cb1.predict(x_held)

        parts['vbm'] = (1.0 - p) * vb0 + p * vb1
        parts['cbm'] = (1.0 - p) * cb0 + p * cb1
        if kind == 'regime_mix':
            parts['vbm_zero'] = vb0
            parts['cbm_zero'] = cb0
            parts['vbm_pos'] = vb1
            parts['cbm_pos'] = cb1
            asm_mode = 'regime_mix'
    elif kind == 'midgap_recon':
        p = parts['positive']
        vb0 = bundle['zero_reg']['vbm']
        cb0 = bundle['zero_reg']['cbm']
        mid_fit = 0.5 * (targets['vbm'][fit][pos_fit] + targets['cbm'][fit][pos_fit])
        mdl_mid = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **spec['pos_params'])
        mdl_mid.fit(x_fit[pos_fit], mid_fit)
        mid1 = mdl_mid.predict(x_held)
        gpos = np.maximum(parts['gap_positive'], 0.0)
        vb1 = mid1 + 0.5 * gpos
        cb1 = mid1 - 0.5 * gpos
        parts['vbm'] = (1.0 - p) * vb0 + p * vb1
        parts['cbm'] = (1.0 - p) * cb0 + p * cb1
        parts['vbm_zero'] = vb0
        parts['cbm_zero'] = cb0
        parts['vbm_pos'] = vb1
        parts['cbm_pos'] = cb1
        asm_mode = 'regime_mix'
    elif kind == 'pooled_band_deep':
        for head in ('vbm', 'cbm'):
            mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **spec['band_params'])
            mdl.fit(x_fit, targets[head][fit])
            parts[head] = mdl.predict(x_held)
    elif kind == 'eform_custom':
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **spec['eform_params'])
        mdl.fit(x_fit, targets['e_form'][fit])
        parts['e_form'] = mdl.predict(x_held)
    else:
        raise ValueError(f'Unknown kind: {kind}')

    var_s = perf_counter() - t0
    pred, raw = assemble_violation(parts, mode=asm_mode)
    return pred, raw, parts, bundle['locked_seconds'] + var_s, 0.0


def run_v2_05(out_dir=V2_05_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000, allow_overwrite=False):
    if not acknowledge_exploratory_compliance:
        raise PermissionError('V2-05 includes F2-A/F2-C comparisons alongside F0; pass --acknowledge-exploratory-compliance.')
    specs, baseline_pairs = build_specs()
    return run_ablation_suite(
        stage_name='V2-05',
        out_dir=out_dir or V2_05_OUT_DIR,
        experiment_specs=specs,
        run_fold_fn=run_v2_05_fold,
        baseline_pairs=baseline_pairs,
        compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        extra_config={
            'design_note': 'Single-factor cbm/vbm two-regime decomposition, band-edge midgap physics identity, and e_form tuning with positive/gap_positive locked per base.',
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
        run_v2_05(
            out_dir=args.out_dir or V2_05_OUT_DIR,
            acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
            n_boot=args.n_boot,
            allow_overwrite=args.overwrite,
        )


if __name__ == '__main__':
    main()
