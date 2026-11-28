"""Quantify 02 3-split submodel bottlenecks, calibration ECE, error slices, and counterfactual swaps."""

import json
import sys
from pathlib import Path
from statistics import mean

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from threadpoolctl import threadpool_limits

from q1.baselines import SEED, write_table
from q1.experiments import official, write_json, xy
from q1.surrogates import SPECS, combine_prediction, fit_batch
from q1_v2 import V2_01_DIR
from q1_v2.evaluation import SUBSPACES, evaluate_pool
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest


def expected_calibration_error(y_true_bin, y_prob, n_bins=10):
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bin_rows = []
    n = len(y_true_bin)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        cnt = int(mask.sum())
        if cnt:
            acc = float(y_true_bin[mask].mean())
            conf = float(y_prob[mask].mean())
            ece += (cnt / n) * abs(acc - conf)
            bin_rows.append({'bin': f'[{lo:.1f},{hi:.1f}]', 'count': cnt, 'pos_rate': acc, 'mean_prob': conf})
    return float(ece), bin_rows


def run_diagnostics(out_dir=V2_01_DIR):
    out_dir = Path(out_dir).resolve()
    train_rows, _ = official('02', labeled=True)
    splits, _ = load_three_splits_manifest()
    comp, targets, truth = xy(train_rows)
    ids = np.array([int(r['id']) for r in train_rows])
    x_col = comp[:, 2]
    mix_spec = SPECS['hgb_gap_mix']

    cf_rows = []
    calib_summary = []
    slice_rows = []
    gap_bin_rows = []
    consistency_rows = []

    for split_seed in THREE_SPLIT_SEEDS:
        folds = splits[split_seed]
        parts = {k: np.empty(len(ids)) for k in ('e_form', 'vbm', 'cbm', 'positive', 'gap_positive')}
        pred_v = np.empty(len(ids))

        for fold in range(1, 6):
            held = folds == fold
            fit = ~held
            mdl, _ = fit_batch(comp[fit], {k: v[fit] for k, v in targets.items()}, truth[fit], ['hgb_gap_mix'], seed=SEED)
            p_v, _, _, f_parts = mdl['hgb_gap_mix'].predict_details(comp[held])
            pred_v[held] = p_v
            for hk, hv in f_parts.items():
                parts[hk][held] = hv

        # 1. Counterfactual single-head and joint swaps on 02 OOF
        truth_pos = (targets['gap'] > 0).astype(float)
        swaps = {
            'baseline_mix': {},
            'swap_q_true': {'positive': truth_pos},
            'swap_gpos_true': {'gap_positive': targets['gap']},
            'swap_cbm_true': {'cbm': targets['cbm']},
            'swap_vbm_true': {'vbm': targets['vbm']},
            'swap_eform_true': {'e_form': targets['e_form']},
            'swap_q_and_gpos': {'positive': truth_pos, 'gap_positive': targets['gap']},
            'swap_q_and_cbm': {'positive': truth_pos, 'cbm': targets['cbm']},
            'swap_q_gpos_cbm': {'positive': truth_pos, 'gap_positive': targets['gap'], 'cbm': targets['cbm']},
        }
        for s_name, ov in swaps.items():
            cand_parts = {**parts, **ov}
            raw, _ = combine_prediction(mix_spec, cand_parts)
            scores = np.maximum(raw, 0.0)
            for sp_name, mask_fn in SUBSPACES.items():
                sub = mask_fn(x_col)
                ev = evaluate_pool(ids[sub], truth[sub], targets['gap'][sub], scores[sub], raw[sub])
                cf_rows.append({
                    'group_seed': split_seed, 'space': sp_name, 'counterfactual': s_name,
                    'mae': ev['mae'], 'low_V_mae': ev['low_V_mae'], 'screening_score': ev['screening_score'],
                    'top_25_overlap_rate': ev['top_25_overlap_rate'], 'top_50_overlap_rate': ev['top_50_overlap_rate'],
                    'top_50_low_v_recall': ev['top_50_low_v_recall'],
                    'top_50_true_zero_gap': ev['top_50_true_zero_gap'], 'top_50_max_true_V': ev['top_50_max_true_V'],
                })

        # 2. Positive classifier calibration & threshold profile
        p = parts['positive']
        ece, bins = expected_calibration_error(truth_pos, p, n_bins=10)
        low_pos = (truth < 5.0) & (targets['gap'] > 0)
        pos_mask = targets['gap'] > 0
        calib_summary.append({
            'group_seed': split_seed, 'ece_10bin': ece,
            'mean_pred_prob': float(p.mean()), 'true_pos_rate': float(truth_pos.mean()),
            'pos_p_median': float(np.median(p[pos_mask])), 'low_v_p_lt_01': int((p[low_pos] < 0.1).sum()),
            'low_v_p_01_to_05': int(((p[low_pos] >= 0.1) & (p[low_pos] < 0.5)).sum()),
            'low_v_p_ge_05': int((p[low_pos] >= 0.5).sum()),
            'zero_gap_p_ge_05': int((p[~pos_mask] >= 0.5).sum()),
            'bins': bins,
        })

        # 3. Non-gap submodel slices: gap==0 vs gap>0 vs V<5
        slices = {
            'all': np.ones(len(ids), dtype=bool),
            'gap_eq_0': targets['gap'] == 0,
            'gap_gt_0': targets['gap'] > 0,
            'V_lt_5': truth < 5.0,
        }
        for sl_name, m in slices.items():
            for key in ('e_form', 'vbm', 'cbm'):
                err = parts[key][m] - targets[key][m]
                slice_rows.append({
                    'group_seed': split_seed, 'slice': sl_name, 'property': key, 'rows': int(m.sum()),
                    'mae_eV': float(np.abs(err).mean()), 'rmse_eV': float(np.sqrt(np.mean(err ** 2))),
                    'signed_bias_eV': float(err.mean()), 'p10_err': float(np.quantile(err, 0.1)),
                    'p90_err': float(np.quantile(err, 0.9)),
                })

        # 4. Positive gap regression by true gap band
        gp_bins = [
            ('0_to_1.4', (targets['gap'] > 0) & (targets['gap'] < 1.4)),
            ('1.4_to_3.1', (targets['gap'] >= 1.4) & (targets['gap'] <= 3.1)),
            ('3.1_to_4.5', (targets['gap'] > 3.1) & (targets['gap'] <= 4.5)),
            ('gt_4.5', targets['gap'] > 4.5),
        ]
        for b_name, bm in gp_bins:
            gp_pred = np.maximum(parts['gap_positive'][bm], 0.0)
            err = gp_pred - targets['gap'][bm]
            in_win = ((gp_pred >= 1.4) & (gp_pred <= 3.1)).mean()
            gap_bin_rows.append({
                'group_seed': split_seed, 'gap_band': b_name, 'rows': int(bm.sum()),
                'true_mean': float(targets['gap'][bm].mean()), 'pred_mean': float(gp_pred.mean()),
                'mae_eV': float(np.abs(err).mean()), 'signed_bias_eV': float(err.mean()),
                'frac_pred_in_1.4_3.1': float(in_win),
            })

        # 5. Band-edge vs gap consistency on positive rows
        vbm_minus_cbm = parts['vbm'][pos_mask] - parts['cbm'][pos_mask]
        gp_clip = np.maximum(parts['gap_positive'][pos_mask], 0.0)
        diff = vbm_minus_cbm - gp_clip
        consistency_rows.append({
            'group_seed': split_seed, 'rows': int(pos_mask.sum()),
            'corr_vbm_cbm_vs_gpos': float(np.corrcoef(vbm_minus_cbm, gp_clip)[0, 1]),
            'mae_vbm_cbm_vs_gpos': float(np.abs(diff).mean()),
            'mae_vbm_cbm_vs_true_gap': float(np.abs(vbm_minus_cbm - targets['gap'][pos_mask]).mean()),
        })

    # Summarize counterfactual swaps across 3 splits
    cf_summary = []
    for sp_name in SUBSPACES:
        for s_name in ('baseline_mix', 'swap_q_true', 'swap_gpos_true', 'swap_cbm_true',
                       'swap_vbm_true', 'swap_eform_true', 'swap_q_and_gpos', 'swap_q_and_cbm', 'swap_q_gpos_cbm'):
            recs = [r for r in cf_rows if r['space'] == sp_name and r['counterfactual'] == s_name]
            cf_summary.append({
                'space': sp_name, 'counterfactual': s_name,
                'mae_mean': mean(r['mae'] for r in recs),
                'low_V_mae_mean': mean(r['low_V_mae'] for r in recs),
                'screening_mean': mean(r['screening_score'] for r in recs),
                'top25_mean': mean(r['top_25_overlap_rate'] for r in recs),
                'top50_mean': mean(r['top_50_overlap_rate'] for r in recs),
                'top50_rec_mean': mean(r['top_50_low_v_recall'] for r in recs),
                'top50_zgap_mean': mean(r['top_50_true_zero_gap'] for r in recs),
            })

    write_table(out_dir / 'counterfactual_02_3split.csv', cf_summary)
    write_table(out_dir / 'nongap_error_slices.csv', slice_rows)
    write_table(out_dir / 'gap_positive_band_errors.csv', gap_bin_rows)
    write_json(out_dir / 'bottleneck_diagnostics.json', {
        'calibration_summary': calib_summary,
        'band_edge_consistency': consistency_rows,
        'counterfactual_summary': cf_summary,
    })

    print('=== 02 3-SPLIT COUNTERFACTUAL ORACLE SUMMARY (ALL_02 / Q2 / Q3) ===')
    for r in cf_summary:
        print(f"{r['space']:14s} {r['counterfactual']:16s} MAE={r['mae_mean']:.4f} LowV={r['low_V_mae_mean']:.3f} Scr={r['screening_mean']:.4f} Rec50={r['top50_rec_mean']:.4f} ZGap50={r['top50_zgap_mean']:.2f}")
    print('=== POSITIVE CLASSIFIER CALIBRATION & LOW-V BINS ===')
    for c in calib_summary:
        print(f"seed={c['group_seed']} ECE={c['ece_10bin']:.5f} prob_mean={c['mean_pred_prob']:.4f} true_pos={c['true_pos_rate']:.4f} | lowV(p<0.1,0.1-0.5,>=0.5)=({c['low_v_p_lt_01']},{c['low_v_p_01_to_05']},{c['low_v_p_ge_05']}) zero_gap_p>=0.5={c['zero_gap_p_ge_05']}")
    print('=== NON-GAP PROPERTY SLICES (seed=42) ===')
    for s in slice_rows:
        if s['group_seed'] == 42 and s['slice'] in ('all', 'gap_eq_0', 'gap_gt_0', 'V_lt_5'):
            print(f"{s['slice']:8s} {s['property']:6s} n={s['rows']:5d} MAE={s['mae_eV']:.4f} bias={s['signed_bias_eV']:+.4f}")
    print('=== GAP_POSITIVE BY BAND (seed=42) ===')
    for b in gap_bin_rows:
        if b['group_seed'] == 42:
            print(f"{b['gap_band']:10s} n={b['rows']:3d} true={b['true_mean']:.2f} pred={b['pred_mean']:.2f} MAE={b['mae_eV']:.3f} bias={b['signed_bias_eV']:+.3f} in_win={b['frac_pred_in_1.4_3.1']:.3f}")
    print('=== BAND EDGE CONSISTENCY ===')
    for cr in consistency_rows:
        print(cr)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        run_diagnostics()
