"""V2-03 controlled single-factor positive-classifier ablations on F0 (Plan B) and F2-A / F2-C (Plan C)."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from threadpoolctl import threadpool_limits

from q1.surrogates import NON_GAP, SEED
from q1_v2 import V2_EXP_DIR
from q1_v2.opt_harness import (
    assemble_violation,
    build_base_design,
    fit_predict_classifier_head,
    make_hgb_regressor,
    run_ablation_suite,
)

V2_03_OUT_DIR = V2_EXP_DIR / 'v2_03_classifier'

CLF_VARIANTS = [
    {'tag': 'base', 'clf_params': None, 'pos_weight': 1.0, 'calibration': None},
    {'tag': 'C1_platt', 'clf_params': None, 'pos_weight': 1.0, 'calibration': 'platt'},
    {'tag': 'C2_isotonic', 'clf_params': None, 'pos_weight': 1.0, 'calibration': 'isotonic'},
    {
        'tag': 'C3_leaf5',
        'clf_params': {'min_samples_leaf': 5, 'max_leaf_nodes': 63, 'max_iter': 300, 'learning_rate': 0.05, 'l2_regularization': 0.5},
        'pos_weight': 1.0,
        'calibration': None,
    },
    {
        'tag': 'C4_leaf10',
        'clf_params': {'min_samples_leaf': 10, 'max_leaf_nodes': 31, 'max_iter': 250, 'learning_rate': 0.06, 'l2_regularization': 1.0},
        'pos_weight': 1.0,
        'calibration': None,
    },
    {'tag': 'C5_posw4', 'clf_params': None, 'pos_weight': 4.0, 'calibration': None},
    {'tag': 'C6_posw4_platt', 'clf_params': None, 'pos_weight': 4.0, 'calibration': 'platt'},
    {
        'tag': 'C7_leaf5_platt',
        'clf_params': {'min_samples_leaf': 5, 'max_leaf_nodes': 63, 'max_iter': 300, 'learning_rate': 0.05, 'l2_regularization': 0.5},
        'pos_weight': 1.0,
        'calibration': 'platt',
    },
    {
        'tag': 'C8_leaf5_posw4_platt',
        'clf_params': {'min_samples_leaf': 5, 'max_leaf_nodes': 63, 'max_iter': 300, 'learning_rate': 0.05, 'l2_regularization': 0.5},
        'pos_weight': 4.0,
        'calibration': 'platt',
    },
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
        for var in CLF_VARIANTS:
            exp_name = f'{base_name}__{var["tag"]}'
            specs.append({
                'name': exp_name,
                'base_name': base_name,
                'phys_group': phys_group,
                'use_categorical': use_cat,
                'tag': var['tag'],
                'clf_params': var['clf_params'],
                'pos_weight': var['pos_weight'],
                'calibration': var['calibration'],
            })
            if var['tag'] != 'base':
                baseline_pairs.append((f'{base_name}__base', exp_name))
    return specs, baseline_pairs


def _get_or_fit_locked_heads(base_name, phys_group, use_categorical, split_seed, fold, fit, held, ctx):
    cache_key = ('v2_03_locked_reg', base_name, split_seed, fold)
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
    reg_parts = {}
    for head in (*NON_GAP, 'gap_positive'):
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
        if head == 'gap_positive':
            mdl.fit(x_fit[pos_fit], targets['gap'][fit][pos_fit])
        else:
            mdl.fit(x_fit, targets[head][fit])
        reg_parts[head] = mdl.predict(x_held)
    reg_s = perf_counter() - t0
    bundle = {
        'x_fit': x_fit,
        'x_held': x_held,
        'cat_mask': cat_mask,
        'reg_parts': reg_parts,
        'reg_seconds': reg_s,
    }
    ctx['fold_cache'][cache_key] = bundle
    return bundle


def run_v2_03_fold(spec, split_seed, fold, fit, held, ctx):
    bundle = _get_or_fit_locked_heads(
        spec['base_name'], spec['phys_group'], spec['use_categorical'], split_seed, fold, fit, held, ctx
    )
    t0 = perf_counter()
    p_held = fit_predict_classifier_head(
        bundle['x_fit'],
        ctx['targets']['gap'][fit] > 0.0,
        ctx['groups'][fit],
        bundle['x_held'],
        cat_mask=bundle['cat_mask'],
        seed=SEED,
        clf_params=spec['clf_params'],
        pos_weight=spec['pos_weight'],
        calibration=spec['calibration'],
        inner_splits=5,
    )
    clf_s = perf_counter() - t0
    parts = {k: v.copy() for k, v in bundle['reg_parts'].items()}
    parts['positive'] = p_held
    pred, raw = assemble_violation(parts, mode='standard')
    return pred, raw, parts, bundle['reg_seconds'] + clf_s, 0.0


def run_v2_03(out_dir=V2_03_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000, allow_overwrite=False):
    if not acknowledge_exploratory_compliance:
        raise PermissionError('V2-03 includes F2-A/F2-C comparisons alongside F0; pass --acknowledge-exploratory-compliance.')
    specs, baseline_pairs = build_specs()
    return run_ablation_suite(
        stage_name='V2-03',
        out_dir=out_dir or V2_03_OUT_DIR,
        experiment_specs=specs,
        run_fold_fn=run_v2_03_fold,
        baseline_pairs=baseline_pairs,
        compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        extra_config={
            'design_note': 'Single-factor positive classifier ablations holding e_form, vbm, cbm, gap_positive strictly locked per base.',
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
        run_v2_03(
            out_dir=args.out_dir or V2_03_OUT_DIR,
            acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
            n_boot=args.n_boot,
            allow_overwrite=args.overwrite,
        )


if __name__ == '__main__':
    main()
