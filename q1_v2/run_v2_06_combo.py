"""V2-06 Part B: Incremental combination & attribution of validated mechanisms across Plan B and Plan C."""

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

from q1.surrogates import SEED, gap_penalty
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

V2_06B_OUT_DIR = V2_EXP_DIR / 'v2_06_combo_opt'

CLF_LEAF5 = {'min_samples_leaf': 5, 'max_leaf_nodes': 63, 'max_iter': 300, 'learning_rate': 0.05, 'l2_regularization': 0.5}
GAP_LEAF10 = {'min_samples_leaf': 10, 'max_leaf_nodes': 31, 'max_iter': 250, 'learning_rate': 0.06, 'l2_regularization': 1.0}
LEAF5_PARAMS = {'min_samples_leaf': 5, 'max_leaf_nodes': 63, 'max_iter': 300, 'learning_rate': 0.05, 'l2_regularization': 0.5}


def _spec(name, base_name, phys_group, ext_mode, clf_mode, gap_mode, band_mode, eform_mode):
    return {
        'name': name,
        'base_name': base_name,
        'phys_group': phys_group,
        'use_categorical': True,
        'ext_mode': ext_mode,
        'clf_mode': clf_mode,
        'gap_mode': gap_mode,
        'band_mode': band_mode,
        'eform_mode': eform_mode,
    }


def build_specs():
    specs = [
        # Plan B (zero external periodic-table data)
        _spec('B0__F0_base', 'F0', None, 'none', 'base', 'base', 'base', 'base'),
        _spec('B1__F0_C3', 'F0', None, 'none', 'C3_leaf5', 'base', 'base', 'base'),
        _spec('B2__F0_C3_N2_N7', 'F0', None, 'none', 'C3_leaf5', 'base', 'N2_regime_leaf5', 'N7_deep'),
        _spec('B3__F0_C8_N2_N7', 'F0', None, 'none', 'C8_leaf5_posw4_platt', 'base', 'N2_regime_leaf5', 'N7_deep'),
        _spec('B4__F0_D1_C3_N2_N7_G6smear', 'F0', None, 'D1_stoich', 'C3_leaf5', 'G6_add_smear_base', 'N2_regime_leaf5', 'N7_deep'),
        _spec('B5__F0_PlanB_te_reg_only', 'F0', None, 'D1_stoich_te_reg', 'C8_leaf5_posw4_platt', 'G2_leaf10', 'N2_regime_leaf5', 'N7_deep'),
        # Plan C (F2-C + D4_p09_valence incremental stack)
        _spec('C0__F2C_D4_base', 'F2-C', 'C', 'D4_p09_val', 'base', 'base', 'base', 'base'),
        _spec('C1__F2C_D4_C3', 'F2-C', 'C', 'D4_p09_val', 'C3_leaf5', 'base', 'base', 'base'),
        _spec('C2__F2C_D4_C8', 'F2-C', 'C', 'D4_p09_val', 'C8_leaf5_posw4_platt', 'base', 'base', 'base'),
        _spec('C3__F2C_D4_C3_G2', 'F2-C', 'C', 'D4_p09_val', 'C3_leaf5', 'G2_leaf10', 'base', 'base'),
        _spec('C4__F2C_D4_C3_G2_N2', 'F2-C', 'C', 'D4_p09_val', 'C3_leaf5', 'G2_leaf10', 'N2_regime_leaf5', 'base'),
        _spec('C5__F2C_D4_C3_G2_N2_N7', 'F2-C', 'C', 'D4_p09_val', 'C3_leaf5', 'G2_leaf10', 'N2_regime_leaf5', 'N7_deep'),
        _spec('C6__F2C_D4_C8_G2_N2_N7', 'F2-C', 'C', 'D4_p09_val', 'C8_leaf5_posw4_platt', 'G2_leaf10', 'N2_regime_leaf5', 'N7_deep'),
        _spec('C7__F2C_D4_C3_G7smear_N2_N7', 'F2-C', 'C', 'D4_p09_val', 'C3_leaf5', 'G7_leaf5_add_smear', 'N2_regime_leaf5', 'N7_deep'),
        _spec('C8__F2C_D4_C3_G2_N6deep_N7', 'F2-C', 'C', 'D4_p09_val', 'C3_leaf5', 'G2_leaf10', 'N6_band_deep', 'N7_deep'),
        # Plan C (F2-C + D_all_ext and leaner Group A F2-A + D4)
        _spec('D0__F2C_Dall_base', 'F2-C', 'C', 'D_all_ext', 'base', 'base', 'base', 'base'),
        _spec('D1__F2C_Dall_C3_G2_N2_N7', 'F2-C', 'C', 'D_all_ext', 'C3_leaf5', 'G2_leaf10', 'N2_regime_leaf5', 'N7_deep'),
        _spec('D2__F2C_Dall_C8_G2_N2_N7', 'F2-C', 'C', 'D_all_ext', 'C8_leaf5_posw4_platt', 'G2_leaf10', 'N2_regime_leaf5', 'N7_deep'),
        _spec('A1__F2A_D4_C3_G2_N2_N7', 'F2-A', 'A', 'D4_p09_val', 'C3_leaf5', 'G2_leaf10', 'N2_regime_leaf5', 'N7_deep'),
    ]
    baseline_pairs = [
        ('B0__F0_base', 'B1__F0_C3'),
        ('B0__F0_base', 'B2__F0_C3_N2_N7'),
        ('B0__F0_base', 'B3__F0_C8_N2_N7'),
        ('B0__F0_base', 'B4__F0_D1_C3_N2_N7_G6smear'),
        ('B0__F0_base', 'B5__F0_PlanB_te_reg_only'),
        ('B0__F0_base', 'C5__F2C_D4_C3_G2_N2_N7'),
        ('B0__F0_base', 'C6__F2C_D4_C8_G2_N2_N7'),
        ('B0__F0_base', 'D1__F2C_Dall_C3_G2_N2_N7'),
        ('B0__F0_base', 'D2__F2C_Dall_C8_G2_N2_N7'),
        ('C0__F2C_D4_base', 'C1__F2C_D4_C3'),
        ('C0__F2C_D4_base', 'C2__F2C_D4_C8'),
        ('C0__F2C_D4_base', 'C3__F2C_D4_C3_G2'),
        ('C0__F2C_D4_base', 'C4__F2C_D4_C3_G2_N2'),
        ('C0__F2C_D4_base', 'C5__F2C_D4_C3_G2_N2_N7'),
        ('C0__F2C_D4_base', 'C6__F2C_D4_C8_G2_N2_N7'),
        ('C0__F2C_D4_base', 'C7__F2C_D4_C3_G7smear_N2_N7'),
        ('C0__F2C_D4_base', 'C8__F2C_D4_C3_G2_N6deep_N7'),
        ('C0__F2C_D4_base', 'A1__F2A_D4_C3_G2_N2_N7'),
        ('D0__F2C_Dall_base', 'D1__F2C_Dall_C3_G2_N2_N7'),
        ('D0__F2C_Dall_base', 'D2__F2C_Dall_C8_G2_N2_N7'),
    ]
    return specs, baseline_pairs


def _get_designs(phys_group, ext_mode, split_seed, fold, fit, held, ctx):
    cache = ctx['fold_cache']
    dkey = ('design', phys_group, ext_mode, split_seed, fold)
    if dkey in cache:
        return cache[dkey]

    needs_stoich = ext_mode in ('D1_stoich', 'D1_stoich_te_reg', 'D4_p09_val', 'D_all_ext')
    needs_p09_val = ext_mode in ('D4_p09_val', 'D_all_ext')
    needs_contrasts = ext_mode == 'D_all_ext'
    needs_ext_table = needs_p09_val or needs_contrasts

    if needs_stoich and 'stoich_all' not in cache:
        cache['stoich_all'] = build_stoich_formula_matrix(ctx['comp'])
    if needs_ext_table and 'ext_table' not in cache:
        cache['ext_table'] = load_extended_element_table()
    if needs_p09_val and 'p09_val_all' not in cache:
        cache['p09_val_all'] = build_p09_valence_matrix(ctx['comp'], cache['ext_table'])
    if needs_contrasts:
        if not phys_group:
            raise ValueError('ext_mode=D_all_ext requires a valid phys_group')
        cname = f'contrasts_{phys_group}'
        if cname not in cache:
            cache[cname] = build_site_contrast_matrix(ctx['comp'], phys_group, cache['ext_table'])

    comp = ctx['comp']
    x_phys = ctx['phys_cache'][phys_group] if phys_group else None

    if ext_mode == 'none':
        clf_ex_f = clf_ex_h = reg_ex_f = reg_ex_h = None
    elif ext_mode == 'D1_stoich':
        clf_ex_f = reg_ex_f = cache['stoich_all'][fit]
        clf_ex_h = reg_ex_h = cache['stoich_all'][held]
    elif ext_mode == 'D1_stoich_te_reg':
        clf_ex_f = cache['stoich_all'][fit]
        clf_ex_h = cache['stoich_all'][held]
        te_key = ('pair_te', split_seed, fold)
        if te_key not in cache:
            cache[te_key] = build_grouped_oof_pair_encodings(
                comp[fit], {k: v[fit] for k, v in ctx['targets'].items()}, ctx['groups'][fit], comp[held]
            )
        te_f, te_h = cache[te_key]
        reg_ex_f = np.hstack((clf_ex_f, te_f))
        reg_ex_h = np.hstack((clf_ex_h, te_h))
    elif ext_mode == 'D4_p09_val':
        clf_ex_f = reg_ex_f = np.hstack((cache['stoich_all'][fit], cache['p09_val_all'][fit]))
        clf_ex_h = reg_ex_h = np.hstack((cache['stoich_all'][held], cache['p09_val_all'][held]))
    elif ext_mode == 'D_all_ext':
        cname = f'contrasts_{phys_group}'
        clf_ex_f = reg_ex_f = np.hstack((cache['stoich_all'][fit], cache[cname][fit], cache['p09_val_all'][fit]))
        clf_ex_h = reg_ex_h = np.hstack((cache['stoich_all'][held], cache[cname][held], cache['p09_val_all'][held]))
    else:
        raise ValueError(f'Unknown ext_mode: {ext_mode}')

    x_clf_fit, x_clf_held, cat_clf = build_base_design(
        comp[fit], comp[held],
        None if x_phys is None else x_phys[fit],
        None if x_phys is None else x_phys[held],
        use_categorical=True, extra_fit=clf_ex_f, extra_held=clf_ex_h,
    )
    if reg_ex_f is clf_ex_f:
        x_reg_fit, x_reg_held, cat_reg = x_clf_fit, x_clf_held, cat_clf
    else:
        x_reg_fit, x_reg_held, cat_reg = build_base_design(
            comp[fit], comp[held],
            None if x_phys is None else x_phys[fit],
            None if x_phys is None else x_phys[held],
            use_categorical=True, extra_fit=reg_ex_f, extra_held=reg_ex_h,
        )

    out = (x_clf_fit, x_clf_held, cat_clf, x_reg_fit, x_reg_held, cat_reg)
    cache[dkey] = out
    return out


def _fit_clf_cached(feat_id, clf_mode, x_fit, y_bin_fit, groups_fit, x_held, cat_mask, ctx):
    ckey = ('clf', feat_id, clf_mode)
    if ckey in ctx['fold_cache']:
        return ctx['fold_cache'][ckey]
    if clf_mode == 'base':
        p = fit_predict_classifier_head(x_fit, y_bin_fit, groups_fit, x_held, cat_mask=cat_mask, seed=SEED)
    elif clf_mode == 'C3_leaf5':
        p = fit_predict_classifier_head(x_fit, y_bin_fit, groups_fit, x_held, cat_mask=cat_mask, seed=SEED, clf_params=CLF_LEAF5)
    elif clf_mode == 'C8_leaf5_posw4_platt':
        p = fit_predict_classifier_head(
            x_fit, y_bin_fit, groups_fit, x_held, cat_mask=cat_mask, seed=SEED,
            clf_params=CLF_LEAF5, pos_weight=4.0, calibration='platt',
        )
    else:
        raise ValueError(f'Unknown clf_mode: {clf_mode}')
    ctx['fold_cache'][ckey] = p
    return p


def _fit_gap_cached(reg_feat_id, gap_mode, x_pos, y_pos, groups_pos, x_held, cat_mask, ctx):
    ckey = ('gap', reg_feat_id, gap_mode)
    if ckey in ctx['fold_cache']:
        return ctx['fold_cache'][ckey]
    if gap_mode == 'base':
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED)
        mdl.fit(x_pos, y_pos)
        out = {'gap_positive': mdl.predict(x_held)}
    elif gap_mode == 'G2_leaf10':
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **GAP_LEAF10)
        mdl.fit(x_pos, y_pos)
        out = {'gap_positive': mdl.predict(x_held)}
    elif gap_mode in ('G6_add_smear_base', 'G7_leaf5_add_smear'):
        params = {} if gap_mode == 'G6_add_smear_base' else dict(LEAF5_PARAMS)
        k = min(5, int(len(np.unique(groups_pos))))
        gkf = GroupKFold(n_splits=k)
        oof = np.empty(len(y_pos), dtype=np.float64)
        for tr_i, va_i in gkf.split(x_pos, y_pos, groups_pos):
            m_in = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
            m_in.fit(x_pos[tr_i], y_pos[tr_i])
            oof[va_i] = m_in.predict(x_pos[va_i])
        res = y_pos - oof
        mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
        mdl.fit(x_pos, y_pos)
        g_held = mdl.predict(x_held)
        draws = np.maximum(g_held[:, None] + res[None, :], 0.0)
        out = {'gap_positive': g_held, 'gap_penalty_positive': gap_penalty(draws).mean(axis=1)}
    else:
        raise ValueError(f'Unknown gap_mode: {gap_mode}')
    ctx['fold_cache'][ckey] = out
    return out


def _fit_eform_cached(reg_feat_id, eform_mode, x_fit, y_fit, x_held, cat_mask, ctx):
    ckey = ('eform', reg_feat_id, eform_mode)
    if ckey in ctx['fold_cache']:
        return ctx['fold_cache'][ckey]
    params = {} if eform_mode == 'base' else dict(LEAF5_PARAMS)
    mdl = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **params)
    mdl.fit(x_fit, y_fit)
    pred = mdl.predict(x_held)
    ctx['fold_cache'][ckey] = pred
    return pred


def _fit_band_heads_cached(reg_feat_id, band_mode, x_fit, vbm_fit, cbm_fit, pos_mask, x_held, cat_mask, ctx):
    ckey = ('band_raw', reg_feat_id, band_mode)
    if ckey in ctx['fold_cache']:
        return ctx['fold_cache'][ckey]
    if band_mode == 'base':
        m_v = make_hgb_regressor(cat_mask=cat_mask, seed=SEED).fit(x_fit, vbm_fit)
        m_c = make_hgb_regressor(cat_mask=cat_mask, seed=SEED).fit(x_fit, cbm_fit)
        res = ('single', m_v.predict(x_held), m_c.predict(x_held))
    elif band_mode == 'N6_band_deep':
        m_v = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **LEAF5_PARAMS).fit(x_fit, vbm_fit)
        m_c = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **LEAF5_PARAMS).fit(x_fit, cbm_fit)
        res = ('single', m_v.predict(x_held), m_c.predict(x_held))
    elif band_mode == 'N2_regime_leaf5':
        zero_mask = ~pos_mask
        mv0 = make_hgb_regressor(cat_mask=cat_mask, seed=SEED).fit(x_fit[zero_mask], vbm_fit[zero_mask])
        mc0 = make_hgb_regressor(cat_mask=cat_mask, seed=SEED).fit(x_fit[zero_mask], cbm_fit[zero_mask])
        mv1 = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **LEAF5_PARAMS).fit(x_fit[pos_mask], vbm_fit[pos_mask])
        mc1 = make_hgb_regressor(cat_mask=cat_mask, seed=SEED, **LEAF5_PARAMS).fit(x_fit[pos_mask], cbm_fit[pos_mask])
        res = ('regime', mv0.predict(x_held), mc0.predict(x_held), mv1.predict(x_held), mc1.predict(x_held))
    else:
        raise ValueError(f'Unknown band_mode: {band_mode}')
    ctx['fold_cache'][ckey] = res
    return res


def run_v2_06b_fold(spec, split_seed, fold, fit, held, ctx):
    x_clf_f, x_clf_h, cat_clf, x_reg_f, x_reg_h, cat_reg = _get_designs(
        spec['phys_group'], spec['ext_mode'], split_seed, fold, fit, held, ctx
    )
    targets = ctx['targets']
    pos_fit = targets['gap'][fit] > 0.0
    clf_feat_id = (spec['phys_group'], 'D1_stoich' if spec['ext_mode'] == 'D1_stoich_te_reg' else spec['ext_mode'], split_seed, fold)
    reg_feat_id = (spec['phys_group'], spec['ext_mode'], split_seed, fold)

    t0 = perf_counter()
    p = _fit_clf_cached(clf_feat_id, spec['clf_mode'], x_clf_f, pos_fit, ctx['groups'][fit], x_clf_h, cat_clf, ctx)
    gap_parts = _fit_gap_cached(
        reg_feat_id, spec['gap_mode'], x_reg_f[pos_fit], targets['gap'][fit][pos_fit],
        ctx['groups'][fit][pos_fit], x_reg_h, cat_reg, ctx,
    )
    eform = _fit_eform_cached(reg_feat_id, spec['eform_mode'], x_reg_f, targets['e_form'][fit], x_reg_h, cat_reg, ctx)
    band = _fit_band_heads_cached(
        reg_feat_id, spec['band_mode'], x_reg_f, targets['vbm'][fit], targets['cbm'][fit], pos_fit, x_reg_h, cat_reg, ctx
    )
    elapsed = perf_counter() - t0

    parts = {'positive': p.copy(), 'e_form': eform.copy(), **{k: v.copy() for k, v in gap_parts.items()}}
    if band[0] == 'single':
        parts['vbm'] = band[1].copy()
        parts['cbm'] = band[2].copy()
    else:
        _, vb0, cb0, vb1, cb1 = band
        parts['vbm'] = (1.0 - p) * vb0 + p * vb1
        parts['cbm'] = (1.0 - p) * cb0 + p * cb1

    pred, raw = assemble_violation(parts, mode='standard')
    return pred, raw, parts, elapsed, 0.0


def run_v2_06b(out_dir=V2_06B_OUT_DIR, acknowledge_exploratory_compliance=False, n_boot=1000, allow_overwrite=False):
    if not acknowledge_exploratory_compliance:
        raise PermissionError('V2-06B includes Plan C stacks alongside Plan B; pass --acknowledge-exploratory-compliance.')
    specs, baseline_pairs = build_specs()
    return run_ablation_suite(
        stage_name='V2-06B',
        out_dir=out_dir or V2_06B_OUT_DIR,
        experiment_specs=specs,
        run_fold_fn=run_v2_06b_fold,
        baseline_pairs=baseline_pairs,
        compliance_status='LOW_RISK_PENDING_OFFICIAL_CONFIRMATION',
        extra_config={
            'design_note': 'Incremental combination & additive attribution across validated V2-02..V2-06A mechanisms for Plan B and Plan C.',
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
        run_v2_06b(
            out_dir=args.out_dir or V2_06B_OUT_DIR,
            acknowledge_exploratory_compliance=args.acknowledge_exploratory_compliance,
            n_boot=args.n_boot,
            allow_overwrite=args.overwrite,
        )


if __name__ == '__main__':
    main()
