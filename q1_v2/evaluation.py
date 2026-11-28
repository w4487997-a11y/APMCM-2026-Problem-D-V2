"""Unified Q1 predictive + Q2/Q3 merged-OOF / per-fold screening evaluator for V2."""

from statistics import correlation, mean, stdev
import numpy as np
from sklearn.metrics import average_precision_score, precision_score, recall_score

from q1.baselines import SCREENING_PRIMARY
from q1.metrics import LOW_V_CUTOFF, SCREENING_BUDGETS, average_ranks, evaluate

SUBSPACES = {
    'ALL_02': lambda x: np.ones(len(x), dtype=bool),
    'Q2_NO2': lambda x: x == 'NO2',
    'Q3_O3_NO2_FO2': lambda x: np.isin(x, ('O3', 'NO2', 'FO2')),
}


def _safe_spearman(y_true, y_pred):
    if len(y_true) < 2 or float(np.min(y_true)) == float(np.max(y_true)) or float(np.min(y_pred)) == float(np.max(y_pred)):
        return None
    return float(correlation(average_ranks(list(y_true)), average_ranks(list(y_pred))))


def evaluate_pool(ids, truth, gap, scores, raw_scores=None, budgets=SCREENING_BUDGETS, low_cutoff=LOW_V_CUTOFF):
    """Evaluate Q1 regression accuracy/tails and Q2/Q3 screening + false-positive metrics."""
    ids_arr = np.asarray(ids, dtype=int)
    truth_arr = np.asarray(truth, dtype=float)
    gap_arr = np.asarray(gap, dtype=float)
    scores_arr = np.asarray(scores, dtype=float)
    raw_arr = scores_arr if raw_scores is None else np.asarray(raw_scores, dtype=float)

    base = evaluate(ids_arr.tolist(), truth_arr.tolist(), scores_arr.tolist(), budgets=budgets, low_cutoff=low_cutoff)
    screening = base.pop('screening')
    abs_err = np.abs(scores_arr - truth_arr)
    low_tenth_cut = float(np.quantile(truth_arr, 0.1))
    lower_tenth = truth_arr <= low_tenth_cut
    total_low_v = int((truth_arr < low_cutoff).sum())

    ordered = np.lexsort((ids_arr, scores_arr))
    extra = {}
    for k in budgets:
        keff = min(k, len(scores_arr))
        chosen = ordered[:keff]
        cutoff_val = float(scores_arr[chosen[-1]])
        low_hits = int((truth_arr[chosen] < low_cutoff).sum())
        extra.update({f'top_{k}_{m}': v for m, v in screening[k].items()})
        extra[f'top_{k}_true_zero_gap'] = int((gap_arr[chosen] == 0).sum())
        extra[f'top_{k}_true_low_v'] = low_hits
        extra[f'top_{k}_low_v_recall'] = (low_hits / total_low_v) if total_low_v else None
        extra[f'top_{k}_max_true_V'] = float(truth_arr[chosen].max())
        extra[f'top_{k}_true_V_gt_20'] = int((truth_arr[chosen] > 20.0).sum())
        extra[f'top_{k}_true_V_gt_30'] = int((truth_arr[chosen] > 30.0).sum())
        extra[f'top_{k}_boundary_ties'] = int((scores_arr == cutoff_val).sum())
        extra[f'top_{k}_strict_lt_cutoff'] = int((scores_arr < cutoff_val).sum())

    return {
        **base,
        'max_abs_error': float(abs_err.max()),
        'p95_abs_error': float(np.quantile(abs_err, 0.95)),
        'p99_abs_error': float(np.quantile(abs_err, 0.99)),
        'low_10pct_count': int(lower_tenth.sum()),
        'low_10pct_mae': float(abs_err[lower_tenth].mean()),
        'raw_negative_predictions': int((raw_arr < 0).sum()),
        'screening_score': float(mean(screening[k]['overlap_rate'] for k in SCREENING_PRIMARY)),
        **extra,
    }


def evaluate_submodels(truth_props, truth_v, parts, predicted_gap=None):
    """Evaluate all property sub-heads including unified positive classification diagnostics."""
    pos_mask = np.asarray(truth_props['gap'], dtype=float) > 0.0
    low_v_mask = np.asarray(truth_v, dtype=float) < LOW_V_CUTOFF
    reg_rows = []
    for key in ('e_form', 'vbm', 'cbm'):
        if key not in parts:
            continue
        pred = np.asarray(parts[key], dtype=float)
        y = np.asarray(truth_props[key], dtype=float)
        err = pred - y
        abs_e = np.abs(err)
        reg_rows.append({
            'submodel': key,
            'subset': 'all',
            'rows': int(len(y)),
            'mae_eV': float(abs_e.mean()),
            'rmse_eV': float(np.sqrt(np.mean(err ** 2))),
            'spearman': _safe_spearman(y, pred),
            'signed_bias_eV': float(err.mean()),
            'low_v_mae_eV': float(abs_e[low_v_mask].mean()) if low_v_mask.any() else None,
            'p99_abs_error_eV': float(np.quantile(abs_e, 0.99)),
            'max_abs_error_eV': float(abs_e.max()),
        })

    if predicted_gap is not None or 'gap' in parts:
        raw_g = np.asarray(parts['gap'] if 'gap' in parts else predicted_gap, dtype=float)
        clip_g = np.maximum(raw_g, 0.0)
        y = np.asarray(truth_props['gap'], dtype=float)
        err = clip_g - y
        abs_e = np.abs(err)
        reg_rows.append({
            'submodel': 'gap_clipped',
            'subset': 'all',
            'rows': int(len(y)),
            'mae_eV': float(abs_e.mean()),
            'rmse_eV': float(np.sqrt(np.mean(err ** 2))),
            'spearman': _safe_spearman(y, clip_g),
            'signed_bias_eV': float(err.mean()),
            'low_v_mae_eV': float(abs_e[low_v_mask].mean()) if low_v_mask.any() else None,
            'p99_abs_error_eV': float(np.quantile(abs_e, 0.99)),
            'max_abs_error_eV': float(abs_e.max()),
        })

    if 'gap_positive' in parts:
        gp_raw = np.asarray(parts['gap_positive'], dtype=float)[pos_mask]
        gp_clip = np.maximum(gp_raw, 0.0)
        y_pos = np.asarray(truth_props['gap'], dtype=float)[pos_mask]
        err = gp_clip - y_pos
        abs_e = np.abs(err)
        pos_low_v = low_v_mask[pos_mask]
        reg_rows.append({
            'submodel': 'gap_positive_clipped',
            'subset': 'gap_gt_0',
            'rows': int(pos_mask.sum()),
            'mae_eV': float(abs_e.mean()),
            'rmse_eV': float(np.sqrt(np.mean(err ** 2))),
            'spearman': _safe_spearman(y_pos, gp_clip),
            'signed_bias_eV': float(err.mean()),
            'low_v_mae_eV': float(abs_e[pos_low_v].mean()) if pos_low_v.any() else None,
            'p99_abs_error_eV': float(np.quantile(abs_e, 0.99)),
            'max_abs_error_eV': float(abs_e.max()),
        })

    clf_row = None
    if 'positive' in parts:
        p = np.asarray(parts['positive'], dtype=float)
        hard = p >= 0.5
        low_pos = pos_mask & low_v_mask
        clf_row = {
            'positives': int(pos_mask.sum()),
            'average_precision': float(average_precision_score(pos_mask, p)),
            'brier': float(np.mean((pos_mask.astype(float) - p) ** 2)),
            'hard_precision': float(precision_score(pos_mask, hard, zero_division=0)),
            'hard_recall': float(recall_score(pos_mask, hard, zero_division=0)),
            'true_low_v_rows': int(low_v_mask.sum()),
            'true_low_v_hard_misses': int((low_v_mask & ~hard).sum()),
            'true_low_v_pos_p_mean': float(p[low_pos].mean()) if low_pos.any() else None,
            'true_low_v_pos_p_median': float(np.median(p[low_pos])) if low_pos.any() else None,
        }
    return reg_rows, clf_row


def fold_scale_diagnostics(folds, truth, scores):
    """Measure cross-fold prediction scale shift on OOF low tails."""
    out = []
    for f in sorted(set(map(int, folds))):
        m = np.asarray(folds, dtype=int) == f
        s = np.asarray(scores, dtype=float)[m]
        t = np.asarray(truth, dtype=float)[m]
        low = t < LOW_V_CUTOFF
        out.append({
            'fold': f,
            'rows': int(m.sum()),
            'pred_min': float(s.min()),
            'pred_p01': float(np.quantile(s, 0.01)),
            'pred_median': float(np.median(s)),
            'true_lt_5_pred_mean': float(s[low].mean()) if low.any() else None,
        })
    mins = [r['pred_min'] for r in out]
    p01s = [r['pred_p01'] for r in out]
    return out, {
        'fold_pred_min_sd': float(stdev(mins)) if len(mins) > 1 else 0.0,
        'fold_pred_p01_sd': float(stdev(p01s)) if len(p01s) > 1 else 0.0,
    }


def paired_cluster_bootstrap(ids, ab_pairs, truth, gap, scores_a, scores_b, n_boot=1000, seed=42):
    """Paired (A,B)-cluster bootstrap of (scores_b - scores_a); auxiliary uncertainty only (not a p-value)."""
    rng = np.random.default_rng(seed)
    truth_arr = np.asarray(truth, dtype=float)
    scores_a = np.asarray(scores_a, dtype=float)
    scores_b = np.asarray(scores_b, dtype=float)

    cluster_indices = {}
    for idx, pair in enumerate(ab_pairs):
        cluster_indices.setdefault((str(pair[0]), str(pair[1])), []).append(idx)
    clusters = [
        np.asarray(sorted(idxs, key=lambda idx: int(ids[idx])), dtype=int)
        for idxs in cluster_indices.values()
    ]
    n_clusters = len(clusters)

    def _fast_eval(order_ids, y, pred):
        mae = float(np.abs(pred - y).mean())
        actual_ord = np.lexsort((order_ids, y))
        pred_ord = np.lexsort((order_ids, pred))
        ov25 = len(set(pred_ord[:min(25, len(y))].tolist()) & set(actual_ord[:min(25, len(y))].tolist())) / min(25, len(y))
        k50 = min(50, len(y))
        top50 = pred_ord[:k50]
        ov50 = len(set(top50.tolist()) & set(actual_ord[:k50].tolist())) / k50
        low_total = int((y < LOW_V_CUTOFF).sum())
        rec50 = int((y[top50] < LOW_V_CUTOFF).sum()) / low_total if low_total else 0.0
        return mae, 0.5 * (ov25 + ov50), rec50

    deltas_mae, deltas_scr, deltas_rec50 = [], [], []
    for _ in range(n_boot):
        draw = rng.integers(0, n_clusters, size=n_clusters)
        sel = np.concatenate([clusters[c] for c in draw])
        t_b = truth_arr[sel]
        a_b = scores_a[sel]
        b_b = scores_b[sel]
        order_ids = np.arange(len(sel))
        mae_a, scr_a, rec_a = _fast_eval(order_ids, t_b, a_b)
        mae_b, scr_b, rec_b = _fast_eval(order_ids, t_b, b_b)
        deltas_mae.append(mae_b - mae_a)
        deltas_scr.append(scr_b - scr_a)
        deltas_rec50.append(rec_b - rec_a)

    def summarize(arr):
        a = np.asarray(arr, dtype=float)
        return {
            'mean': float(a.mean()),
            'sd': float(a.std(ddof=1)),
            'q025': float(np.quantile(a, 0.025)),
            'median': float(np.median(a)),
            'q975': float(np.quantile(a, 0.975)),
            'gt_zero_fraction': float((a > 0).mean()),
        }

    return {
        'clusters': n_clusters,
        'n_boot': int(n_boot),
        'bootstrap_seed': int(seed),
        'uncertainty_scope_warning': 'Paired cluster resample on static OOF only; excludes retrain/selection variance and is NOT a traditional hypothesis p-value.',
        'delta_mae_b_minus_a': summarize(deltas_mae),
        'delta_screening_b_minus_a': summarize(deltas_scr),
        'delta_top50_low_v_recall_b_minus_a': summarize(deltas_rec50),
    }


def cross_split_rank_stability(ids, preds_by_seed):
    """Measure Top-25/Top-50 Jaccard stability and Spearman correlation across split seeds."""
    seeds = sorted(preds_by_seed)
    ids_arr = np.asarray(ids, dtype=int)
    spearmans, j25, j50 = [], [], []
    for i in range(len(seeds)):
        for j in range(i + 1, len(seeds)):
            sa, sb = preds_by_seed[seeds[i]], preds_by_seed[seeds[j]]
            sp = _safe_spearman(sa, sb)
            if sp is not None:
                spearmans.append(sp)
            oa = set(ids_arr[np.lexsort((ids_arr, sa))[:25]].tolist())
            ob = set(ids_arr[np.lexsort((ids_arr, sb))[:25]].tolist())
            j25.append(len(oa & ob) / len(oa | ob))
            oa50 = set(ids_arr[np.lexsort((ids_arr, sa))[:50]].tolist())
            ob50 = set(ids_arr[np.lexsort((ids_arr, sb))[:50]].tolist())
            j50.append(len(oa50 & ob50) / len(oa50 | ob50))
    return {
        'cross_split_spearman_mean': float(mean(spearmans)) if spearmans else None,
        'cross_split_top25_jaccard_mean': float(mean(j25)) if j25 else None,
        'cross_split_top50_jaccard_mean': float(mean(j50)) if j50 else None,
    }


def extract_failure_cases(ids, comp, truth, targets, model_name, split_seed, scores, parts=None, max_rows=50):
    """Extract top absolute errors, Top-50 high-V / zero-gap false positives, and missed low-V rows."""
    ids_arr = np.asarray(ids, dtype=int)
    truth_arr = np.asarray(truth, dtype=float)
    scores_arr = np.asarray(scores, dtype=float)
    gap_arr = np.asarray(targets['gap'], dtype=float)
    abs_err = np.abs(scores_arr - truth_arr)
    ordered = np.lexsort((ids_arr, scores_arr))
    top50 = set(ordered[:50].tolist())
    cases = []

    def add_row(idx, category):
        row = {
            'model': model_name, 'group_seed': int(split_seed), 'category': category,
            'id': int(ids_arr[idx]), 'A': comp[idx, 0], 'B': comp[idx, 1], 'X': comp[idx, 2],
            'V_true': float(truth_arr[idx]), 'V_hat': float(scores_arr[idx]),
            'abs_error': float(abs_err[idx]), 'true_e_form': float(targets['e_form'][idx]),
            'true_vbm': float(targets['vbm'][idx]), 'true_cbm': float(targets['cbm'][idx]),
            'true_gap': float(gap_arr[idx]),
            'pred_e_form': float(parts['e_form'][idx]) if parts and 'e_form' in parts else None,
            'pred_vbm': float(parts['vbm'][idx]) if parts and 'vbm' in parts else None,
            'pred_cbm': float(parts['cbm'][idx]) if parts and 'cbm' in parts else None,
            'pred_positive': float(parts['positive'][idx]) if parts and 'positive' in parts else None,
            'pred_gap_positive': float(parts['gap_positive'][idx]) if parts and 'gap_positive' in parts else None,
            'pred_gap': float(parts['_pred_gap'][idx]) if parts and '_pred_gap' in parts else None,
        }
        cases.append(row)

    for idx in np.argsort(-abs_err)[:min(15, len(abs_err))]:
        add_row(int(idx), 'extreme_abs_error')
    for idx in ordered[:50]:
        if gap_arr[idx] == 0.0 or truth_arr[idx] > 20.0:
            add_row(int(idx), 'top50_false_positive')
    low_indices = np.where(truth_arr < LOW_V_CUTOFF)[0]
    missed_low = sorted([int(i) for i in low_indices if int(i) not in top50], key=lambda i: -scores_arr[i])
    for idx in missed_low[:min(15, len(missed_low))]:
        add_row(idx, 'missed_low_V')
    return cases[:max_rows]
