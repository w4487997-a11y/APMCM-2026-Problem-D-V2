"""V2-06 Part A: Controlled single-group derived feature ablations (Plan B internal & Plan C periodic table)."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from threadpoolctl import threadpool_limits

from q1.surrogates import NON_GAP, SEED
from q1_v2 import V2_EXP_DIR
from q1_v2.features_v2_06 import (
    build_grouped_oof_pair_encodings,
    build_p09_valence_matrix,
    build_site_contrast_matrix,
    build_stoich_formula_matrix,
    load_extended_element_table,
)
from q1_v2.opt_harness import (
    assemble_violation,
    build_base_design,
    fit_predict_classifier_head,
    make_hgb_regressor,
    run_ablation_suite,
)

V2_06A_OUT_DIR = V2_EXP_DIR / 'v2_06_derived_features'


def build_specs():
    """Define strictly separated Plan B (zero external data) and Plan C derived feature ablations."""
    specs = [
        # Plan B (zero external data)
        {'name': 'F0__base', 'base': 'F0', 'use_categorical': True, 'phys_group': None, 'stoich': False, 'contrasts': False, 'p09_val': False, 'pair_te': False},
        {'name': 'F0__D1_stoich', 'base': 'F0', 'use_categorical': True, 'phys_group': None, 'stoich': True, 'contrasts': False, 'p09_val': False, 'pair_te': False},
        {'name': 'F0__D2_pair_te', 'base': 'F0', 'use_categorical': True, 'phys_group': None, 'stoich': False, 'contrasts': False, 'p09_val': False, 'pair_te': True},
        {'name': 'F0__D1D2_planb_all', 'base': 'F0', 'use_categorical': True, 'phys_group': None, 'stoich': True, 'contrasts': False, 'p09_val': False, 'pair_te': True},
        # Plan C on F2-A (best Screening base in V2-02)
        {'name': 'F2-A__base', 'base': 'F2-A', 'use_categorical': True, 'phys_group': 'A', 'stoich': False, 'contrasts': False, 'p09_val': False, 'pair_te': False},
        {'name': 'F2-A__D1_stoich', 'base': 'F2-A', 'use_categorical': True, 'phys_group': 'A', 'stoich': True, 'contrasts': False, 'p09_val': False, 'pair_te': False},
        {'name': 'F2-A__D3_contrasts', 'base': 'F2-A', 'use_categorical': True, 'phys_group': 'A', 'stoich': False, 'contrasts': True, 'p09_val': False, 'pair_te': False},
        {'name': 'F2-A__D4_p09_valence', 'base': 'F2-A', 'use_categorical': True, 'phys_group': 'A', 'stoich': True, 'contrasts': False, 'p09_val': True, 'pair_te': False},
        {'name': 'F2-A__D_all_ext', 'base': 'F2-A', 'use_categorical': True, 'phys_group': 'A', 'stoich': True, 'contrasts': True, 'p09_val': True, 'pair_te': False},
        {'name': 'F2-A__D_all_plus_te', 'base': 'F2-A', 'use_categorical': True, 'phys_group': 'A', 'stoich': True, 'contrasts': True, 'p09_val': True, 'pair_te': True},
        # Plan C on F2-C (lowest global MAE base in V2-02)
        {'name': 'F2-C__base', 'base': 'F2-C', 'use_categorical': True, 'phys_group': 'C', 'stoich': False, 'contrasts': False, 'p09_val': False, 'pair_te': False},
        {'name': 'F2-C__D3_contrasts', 'base': 'F2-C', 'use_categorical': True, 'phys_group': 'C', 'stoich': False, 'contrasts': True, 'p09_val': False, 'pair_te': False},
        {'name': 'F2-C__D4_p09_valence', 'base': 'F2-C', 'use_categorical': True, 'phys_group': 'C', 'stoich': True, 'contrasts': False, 'p09_val': True, 'pair_te': False},
        {'name': 'F2-C__D_all_ext', 'base': 'F2-C', 'use_categorical': True, 'phys_group': 'C', 'stoich': True, 'contrasts': True, 'p09_val': True, 'pair_te': False},
        {'name': 'F2-C__D_all_plus_te', 'base': 'F2-C', 'use_categorical': True, 'phys_group': 'C', 'stoich': True, 'contrasts': True, 'p09_val': True, 'pair_te': True},
    ]
    baseline_pairs = [
        ('F0__base', 'F0__D1_stoich'),
        ('F0__base', 'F0__D2_pair_te'),
        ('F0__base', 'F0__D1D2_planb_all'),
        ('F2-A__base', 'F2-A__D1_stoich'),
        ('F2-A__base', 'F2-A__D3_contrasts'),
        ('F2-A__base', 'F2-A__D4_p09_valence'),
        ('F2-A__base', 'F2-A__D_all_ext'),
        ('F2-A__base', 'F2-A__D_all_plus_te'),
        ('F2-C__base', 'F2-C__D3_contrasts'),
        ('F2-C__base', 'F2-C__D4_p09_valence'),
        ('F2-C__base', 'F2-C__D_all_ext'),
        ('F2-C__base', 'F2-C__D_all_plus_te'),
    ]
    return specs, baseline_pairs


def _get_extra_blocks(spec, split_seed, fold, fit, held, ctx):
    cache = ctx['fold_cache']
    if spec['stoich'] and 'stoich_all' not in cache:
        cache['stoich_all'] = build_stoich_formula_matrix(ctx['comp'])
    if (spec['contrasts'] or spec['p09_val']) and 'ext_table' not in cache:
        cache['ext_table'] = load_extended_element_table()
    if spec['p09_val'] and 'p09_val_all' not in cache:
        cache['p09_val_all'] = build_p09_valence_matrix(ctx['comp'], cache['ext_table'])
    if spec['contrasts']:
        cname = f"contrasts_{spec['phys_group']}"
        if cname not in cache:
            cache[cname] = build_site_contrast_matrix(ctx['comp'], spec['phys_group'], cache['ext_table'])

    parts_fit = []
    parts_held = []
    if spec['stoich']:
        parts_fit.append(cache['stoich_all'][fit])
        parts_held.append(cache['stoich_all'][held])
    if spec['contrasts']:
        cname = f"contrasts_{spec['phys_group']}"
        parts_fit.append(cache[cname][fit])
        parts_held.append(cache[cname][held])
    if spec['p09_val']:
        parts_fit.append(cache['p09_val_all'][fit])
        parts_held.append(cache['p09_val_all'][held])
    if spec['pair_te']:
        te_key = ('pair_te', split_seed, fold)
        if te_key not in cache:
            cache[te_key] = build_grouped_oof_pair_encodings(
                ctx['comp'][fit],
                {k: v[fit] for k, v in ctx['targets'].items()},
                ctx['groups'][fit],
                ctx['comp'][held],
            )
        te_fit, te_held = cache[te_key]
        parts_fit.append(te_fit)
        parts_held.append(te_held)

    if not parts_fit:
        return None, None
    return np.hstack(parts_fit), np.hstack(parts_held)


def run_v2_06a_fold(spec, split_seed, fold, fit, held, ctx):
    comp = ctx['comp']
    targets = ctx['targets']
    x_phys = ctx['phys_cache'][spec['phys_group']] if spec['phys_group'] else None
    extra_fit, extra_held = _get_extra_blocks(spec, split_seed, fold, fit, held, ctx)
    x_fit, x_held, cat_mask = build_base_design(
        comp[fit], comp[held],
        None if x_phys is None else x_phys[fit],
        None if x_phys is None else x_phys[held],
        use_categorical=spec['use_categorical'],
        extra_fit=extra_fit,
        extra_held=extra_held,
    )
    pos_fit = targets['gap'][fit] > 0.0
    t0 = perf_counter()
    parts = {}
    for head in NON_GAP:
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
        mdl.fit(x_fit, targets[head][fit])
        parts[head] = mdl.predict(x_held)
    mdl_gp = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
    mdl_gp.fit(x_fit[pos_fit], targets['gap'][fit][pos_fit])
    parts['gap_positive'] = mdl_gp.predict(x_held)
    parts['positive'] = fit_predict_classifier_head(
        x_fit, pos_fit, ctx['groups'][fit], x_held, cat_mask=cat_mask, seed=SEED
    )
    fit_s = perf_counter() - t0
    pred, raw = assemble_violation(parts, mode='standard')
    return pred, raw, parts, fit_s, 0.0


def run_v2_06a(out_dir=V2_06A_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000, allow_overwrite=False):
    if not acknowledge_exploratory_compliance:
        raise PermissionError('V2-06A includes Plan C external derived features alongside Plan B; pass --acknowledge-exploratory-compliance.')
    specs, baseline_pairs = build_specs()
    return run_ablation_suite(
        stage_name='V2-06A',
        out_dir=out_dir or V2_06A_OUT_DIR,
        experiment_specs=specs,
        run_fold_fn=run_v2_06a_fold,
        baseline_pairs=baseline_pairs,
        compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        extra_config={
            'design_note': 'Controlled derived features (Plan B stoichiometry & leak-free grouped A|X,B|X OOF encoding vs Plan C site contrasts, Goldschmidt tolerance, P09 electron counts & unit-cell electron parity) with locked base model params.',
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
        run_v2_06a(
            out_dir=args.out_dir or V2_06A_OUT_DIR,
            acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
            n_boot=args.n_boot,
            allow_overwrite=args.overwrite,
        )


if __name__ == '__main__':
    main()
