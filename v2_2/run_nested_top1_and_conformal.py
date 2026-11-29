"""Stage 2 (Upgrade): Head-Level Diagnostics, Nested (A,B)-Grouped Top-1 CV, and Independent Calibration Conformal."""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from q1.experiments import official, xy
from q1.surrogates import ZERO_GAP_PENALTY, gap_penalty
from q1_v2.evaluation import SUBSPACES, evaluate_pool
from q1_v2.features import build_phys_matrix, load_verified_element_table
from q1_v2.features_v2_06 import build_p09_valence_matrix, build_stoich_formula_matrix, load_extended_element_table
from q1_v2.opt_harness import ab_pair_keys, assemble_violation, calibration_diagnostics, make_hgb_classifier, make_hgb_regressor
from q1_v2.run_v2_06_combo import CLF_LEAF5, GAP_LEAF10, LEAF5_PARAMS
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest
from v2_1.track1_track2_cache import assemble_from_member_heads
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR

SEEDS_5 = (42, 1729, 31415, 2026, 777)
MIN_STD_FLOOR = 0.05


def _elem_table_path() -> Path:
    p = HANDOFF_FINAL_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
    if p.exists():
        return p
    return HANDOFF_V2_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"


def build_c5_design(comp: np.ndarray) -> np.ndarray:
    t_path = _elem_table_path()
    vtable = load_verified_element_table(path=t_path)
    etable = load_extended_element_table(path=t_path)
    return np.hstack([
        build_phys_matrix(comp, "C", table=vtable),
        build_stoich_formula_matrix(comp),
        build_p09_valence_matrix(comp, etable),
    ])


def fit_predict_c5_bag5(comp_fit, targets_fit, comp_eval, seeds=SEEDS_5):
    """Fit PlanC_C5__bag5 strictly on comp_fit/targets_fit and return member & mean predictions on each comp_eval."""
    cont_fit = build_c5_design(comp_fit)
    enc = OrdinalEncoder(handle_unknown="error")
    x_fit = np.hstack([enc.fit_transform(comp_fit).astype(np.float64), cont_fit])
    cat_mask = tuple([True, True, True] + [False] * cont_fit.shape[1])

    x_evs = {}
    for k, ce in comp_eval.items():
        x_evs[k] = np.hstack([enc.transform(ce).astype(np.float64), build_c5_design(ce)])

    pos_tr = targets_fit["gap"] > 0.0
    zero_tr = ~pos_tr
    out_heads = {
        k: {hk: np.empty((len(seeds), len(ce)), dtype=np.float64) for hk in ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")}
        for k, ce in comp_eval.items()
    }
    with threadpool_limits(limits=1):
        for si, sd in enumerate(seeds):
            clf = make_hgb_classifier(cat_mask=cat_mask, seed=sd, **CLF_LEAF5, max_features=0.85).fit(x_fit, pos_tr)
            mg = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **GAP_LEAF10, max_features=0.85).fit(x_fit[pos_tr], targets_fit["gap"][pos_tr])
            mef = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **LEAF5_PARAMS, max_features=0.85).fit(x_fit, targets_fit["e_form"])
            mv0 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, max_features=0.85).fit(x_fit[zero_tr], targets_fit["vbm"][zero_tr])
            mc0 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, max_features=0.85).fit(x_fit[zero_tr], targets_fit["cbm"][zero_tr])
            mv1 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **LEAF5_PARAMS, max_features=0.85).fit(x_fit[pos_tr], targets_fit["vbm"][pos_tr])
            mc1 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **LEAF5_PARAMS, max_features=0.85).fit(x_fit[pos_tr], targets_fit["cbm"][pos_tr])
            for k, xv in x_evs.items():
                out_heads[k]["p"][si] = clf.predict_proba(xv)[:, 1]
                out_heads[k]["gap_pos"][si] = mg.predict(xv)
                out_heads[k]["e_form"][si] = mef.predict(xv)
                out_heads[k]["vb0"][si] = mv0.predict(xv)
                out_heads[k]["cb0"][si] = mc0.predict(xv)
                out_heads[k]["vb1"][si] = mv1.predict(xv)
                out_heads[k]["cb1"][si] = mc1.predict(xv)

    out = {}
    for k, hc in out_heads.items():
        v_mean, _, pts = assemble_from_member_heads(hc, len(seeds))
        n = len(v_mean)
        mem_v = np.empty((len(seeds), n), dtype=np.float64)
        for si in range(len(seeds)):
            p = hc["p"][si]
            mem_v[si] = assemble_violation({
                "positive": p,
                "gap_positive": hc["gap_pos"][si],
                "e_form": hc["e_form"][si],
                "vbm": (1.0 - p) * hc["vb0"][si] + p * hc["vb1"][si],
                "cbm": (1.0 - p) * hc["cb0"][si] + p * hc["cb1"][si],
            }, mode="standard")[0]
        out[k] = {"v_hat": v_mean, "mem_v": mem_v, "parts": pts, "heads": hc}
    return out


def head_level_and_calibration_diagnostics(targets_02, truth_02, hc_s42, pv5_s42, pts_s42):
    """Diagnose classifier calibration, near-threshold boundary FP rates, and root cause of severe errors on 02."""
    pos_true = targets_02["gap"] > 0.0
    p = pts_s42["positive"]
    cal = calibration_diagnostics(pos_true, p)
    ap = float(average_precision_score(pos_true, p))
    auc = float(roc_auc_score(pos_true, p))
    brier = float(brier_score_loss(pos_true, p))
    rec_05 = float(np.mean(p[pos_true] >= 0.5))
    fp_zero_gap_at_05 = int(np.sum((~pos_true) & (p >= 0.5)))

    # Head-level breakdown for extreme false positives in ALL_02 where V_hat < 5 and V_true > 10
    v_ef = 4.0 * np.maximum(targets_02["e_form"] - 0.21, 0.0) ** 2
    v_vb = 4.0 * np.maximum(5.73 - targets_02["vbm"], 0.0) ** 2
    v_cb = 4.0 * np.maximum(targets_02["cbm"] - 4.50, 0.0) ** 2
    v_gp = np.where(pos_true, gap_penalty(targets_02["gap"]), ZERO_GAP_PENALTY)

    severe_mask = (pv5_s42 < 5.0) & (truth_02 > 10.0)
    dom_counts = {"metal_clf_gap": 0, "wide_or_narrow_gap": 0, "e_form": 0, "vbm_or_cbm": 0}
    for i in np.where(severe_mask)[0]:
        terms = {
            "metal_clf_gap": float(v_gp[i]) if not pos_true[i] else 0.0,
            "wide_or_narrow_gap": float(v_gp[i]) if pos_true[i] else 0.0,
            "e_form": float(v_ef[i]),
            "vbm_or_cbm": float(v_vb[i] + v_cb[i]),
        }
        dom_counts[max(terms, key=terms.get)] += 1

    # Boundary near-threshold error rates for positive submodels
    pos_g = np.maximum(pts_s42["gap_positive"], 0.0)
    vbm_pred = (1.0 - p) * pts_s42["vbm_zero"] + p * pts_s42["vbm_pos"] if "vbm_zero" in pts_s42 else np.nan
    vbm_h = (1.0 - p) * hc_s42["vb0"][:5].mean(axis=0) + p * hc_s42["vb1"][:5].mean(axis=0)
    cbm_h = (1.0 - p) * hc_s42["cb0"][:5].mean(axis=0) + p * hc_s42["cb1"][:5].mean(axis=0)
    ef_h = pts_s42["e_form"]

    # Threshold screening false positive rates when predictor says "passes threshold"
    thresh_stats = {
        "e_form_lt_0.21": {
            "pred_pass_n": int(np.sum(ef_h < 0.21)),
            "true_fail_rate_given_pred_pass": float(np.mean(targets_02["e_form"][ef_h < 0.21] >= 0.21)),
            "mae": float(np.mean(np.abs(ef_h - targets_02["e_form"]))),
        },
        "vbm_gt_5.73": {
            "pred_pass_n": int(np.sum(vbm_h > 5.73)),
            "true_fail_rate_given_pred_pass": float(np.mean(targets_02["vbm"][vbm_h > 5.73] <= 5.73)),
            "mae": float(np.mean(np.abs(vbm_h - targets_02["vbm"]))),
        },
        "cbm_lt_4.50": {
            "pred_pass_n": int(np.sum(cbm_h < 4.50)),
            "true_fail_rate_given_pred_pass": float(np.mean(targets_02["cbm"][cbm_h < 4.50] >= 4.50)),
            "mae": float(np.mean(np.abs(cbm_h - targets_02["cbm"]))),
        },
        "gap_in_1.4_3.1_given_pos": {
            "pred_pass_n": int(np.sum((p >= 0.5) & (pos_g > 1.4) & (pos_g < 3.1))),
            "true_gap_gt_3.1_rate": float(np.mean(targets_02["gap"][(p >= 0.5) & (pos_g > 1.4) & (pos_g < 3.1)] > 3.1)),
            "true_gap_eq_0_rate": float(np.mean(targets_02["gap"][(p >= 0.5) & (pos_g > 1.4) & (pos_g < 3.1)] <= 0.0)),
            "gap_pos_mae_on_pos": float(np.mean(np.abs(pos_g[pos_true] - targets_02["gap"][pos_true]))),
        },
    }

    return {
        "positive_classifier": {
            "AP": ap,
            "ROC_AUC": auc,
            "Brier": brier,
            "ECE_10bin": cal["ece_10bin"],
            "Recall_at_0.5": rec_05,
            "ZeroGap_FP_at_0.5": fp_zero_gap_at_05,
        },
        "severe_fp_count_Vhat_lt5_Vtrue_gt10": int(severe_mask.sum()),
        "severe_fp_dominant_head_causes": dom_counts,
        "head_threshold_error_rates": thresh_stats,
    }


def score_subset(ids_sub, truth_sub, gap_sub, scores_sub):
    order = np.lexsort((ids_sub, scores_sub))
    min_true = float(truth_sub.min())
    top1_true = float(truth_sub[order[0]])
    top1_regret = top1_true - min_true
    top5_true = float(np.mean(truth_sub[order[:5]]))
    ev = evaluate_pool(ids_sub, truth_sub, gap_sub, scores_sub, raw_scores=scores_sub)
    return {
        "top1_true_V": top1_true,
        "pool_min_true_V": min_true,
        "top1_regret": top1_regret,
        "top1_is_Vgt5": int(top1_true > 5.0),
        "top1_is_Vgt20": int(top1_true > 20.0),
        "top5_mean_true_V": top5_true,
        "top25_overlap_rate": ev["top_25_overlap_rate"],
        "top50_overlap_rate": ev["top_50_overlap_rate"],
        "screening_score": ev["screening_score"],
    }


def run_nested_top1_cv(ids_02, comp_02, targets_02, truth_02, splits_02, cache_data):
    """Strict nested (A,B)-grouped CV on 02: inner folds select rule parameter, outer folds evaluate."""
    x_02 = comp_02[:, 2]
    groups_02 = ab_pair_keys(comp_02)

    # Candidate rule builders given arrays of shape (5, N) and heads dict
    def build_rule_scores(pv5, mem5, hc):
        vstd5 = mem5.std(axis=0)
        vmax5 = mem5.max(axis=0)
        q80_5 = np.quantile(mem5, 0.80, axis=0)
        # Head-level margin risk near threshold bounds: probability variance on p and gap_pos spread
        p_std = hc["p"][:5].std(axis=0)
        g_std = hc["gap_pos"][:5].std(axis=0)

        rules = {"baseline_Vhat": pv5}
        for lam in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
            rules[f"UCB_lam_{lam:.2f}"] = pv5 + lam * vstd5
        for q in (0.65, 0.80, 0.90, 1.00):
            rules[f"Quantile_{q:.2f}"] = np.quantile(mem5, q, axis=0)
        # Local Top-K shortlist reranking (preserves rank > K strictly via large offset + V_hat, reranks Top-K only)
        ord_base = np.lexsort((ids_02, pv5))
        max_v = float(pv5.max()) + 1000.0
        for K in (10, 25, 50):
            in_topk = np.zeros(len(pv5), dtype=bool)
            in_topk[ord_base[:K]] = True
            for w_s in (0.5, 1.0, 1.5, 2.0):
                for w_p in (0.0, 5.0):
                    # Within Top-K: score = V_hat + w_s*vstd5 + w_p*p_std; outside Top-K: max_v + V_hat (zero Top-50 regression when K<=50!)
                    s_arr = np.where(in_topk, pv5 + w_s * vstd5 + w_p * p_std, max_v + pv5)
                    rules[f"Shortlist_K{K}_ws{w_s:.1f}_wp{w_p:.0f}"] = s_arr
        return rules

    # Families to compare strictly on outer folds via nested inner selection:
    # 1. Fixed baseline_Vhat
    # 2. Nested-selected UCB_lam_* (best inner mean top1 regret)
    # 3. Fixed q80 & Nested-selected Quantile_*
    # 4. Nested-selected Shortlist_K*_ws*_wp* (guaranteed Top-K overlap preservation)
    # 5. Best fixed UCB_lam_1.00 reference
    subspace_defs = {
        "ALL_02": lambda x: np.ones(len(x), dtype=bool),
        "Q2_NO2": SUBSPACES["Q2_NO2"],
        "Q3_O3_NO2_FO2": SUBSPACES["Q3_O3_NO2_FO2"],
        "Q3_O3": lambda x: x == "O3",
        "Q3_NO2": lambda x: x == "NO2",
        "Q3_FO2": lambda x: x == "FO2",
    }

    outer_results = []
    chosen_inner_log = []

    for sd in THREE_SPLIT_SEEDS:
        folds = splits_02[sd]
        pv5, mem5, hc = cache_data[sd]
        all_rules = build_rule_scores(pv5, mem5, hc)

        ucb_names = [k for k in all_rules if k.startswith("UCB_lam_")]
        q_names = [k for k in all_rules if k.startswith("Quantile_")]
        sl_names = [k for k in all_rules if k.startswith("Shortlist_")]

        for f_out in range(1, 6):
            outer_mask = folds == f_out
            inner_pool_mask = ~outer_mask

            # Inside inner_pool_mask, run 4-fold GroupKFold on remaining folds to pick best rule per family
            def select_best_inner(cand_list):
                best_name = cand_list[0]
                best_obj = (float("inf"), float("inf"))
                for cname in cand_list:
                    sc = all_rules[cname]
                    # Compute inner fold regrets & Top-5 mean inside inner_pool_mask
                    regrets, t5s = [], []
                    for f_in in range(1, 6):
                        if f_in == f_out:
                            continue
                        im = folds == f_in
                        res_in = score_subset(ids_02[im], truth_02[im], targets_02["gap"][im], sc[im])
                        regrets.append(res_in["top1_regret"])
                        t5s.append(res_in["top5_mean_true_V"])
                    obj = (float(np.mean(regrets)), float(np.mean(t5s)))
                    if obj < best_obj:
                        best_obj = obj
                        best_name = cname
                return best_name, best_obj

            sel_ucb, _ = select_best_inner(ucb_names)
            sel_q, _ = select_best_inner(q_names)
            sel_sl, _ = select_best_inner(sl_names)

            chosen_inner_log.append({
                "group_seed": sd,
                "outer_fold": f_out,
                "inner_best_ucb": sel_ucb,
                "inner_best_quantile": sel_q,
                "inner_best_shortlist": sel_sl,
            })

            eval_map = {
                "V_hat_baseline": all_rules["baseline_Vhat"],
                "UCB_nested_selected": all_rules[sel_ucb],
                "Quantile_nested_selected": all_rules[sel_q],
                "Shortlist_nested_selected": all_rules[sel_sl],
                "UCB_fixed_a1.00": all_rules["UCB_lam_1.00"],
                "Quantile_fixed_q80": all_rules["Quantile_0.80"],
                "Shortlist_fixed_K25_ws1_wp5": all_rules["Shortlist_K25_ws1.0_wp5"],
            }
            for method_name, sc in eval_map.items():
                for sp_name, mask_fn in subspace_defs.items():
                    m = outer_mask & mask_fn(x_02)
                    met = score_subset(ids_02[m], truth_02[m], targets_02["gap"][m], sc[m])
                    outer_results.append({
                        "group_seed": sd,
                        "outer_fold": f_out,
                        "method": method_name,
                        "subspace": sp_name,
                        **met,
                    })

    # Aggregate 15 outer folds (3 seeds * 5 folds)
    agg = {}
    for mname in dict.fromkeys(r["method"] for r in outer_results):
        agg[mname] = {}
        for sp_name in subspace_defs:
            sub = [r for r in outer_results if r["method"] == mname and r["subspace"] == sp_name]
            agg[mname][sp_name] = {
                "outer_folds": len(sub),
                "mean_top1_regret": float(np.mean([r["top1_regret"] for r in sub])),
                "max_worst_outer_top1_regret": float(np.max([r["top1_regret"] for r in sub])),
                "mean_top1_true_V": float(np.mean([r["top1_true_V"] for r in sub])),
                "count_top1_Vgt5": int(np.sum([r["top1_is_Vgt5"] for r in sub])),
                "count_top1_Vgt20": int(np.sum([r["top1_is_Vgt20"] for r in sub])),
                "mean_top5_true_V": float(np.mean([r["top5_mean_true_V"] for r in sub])),
                "mean_top50_overlap": float(np.mean([r["top50_overlap_rate"] for r in sub])),
                "mean_screening_score": float(np.mean([r["screening_score"] for r in sub])),
            }
    return agg, chosen_inner_log


def run_independent_split_conformal(comp_02, targets_02, truth_02, comp_03, targets_03, truth_03):
    """Measure empirical coverage on group-disjoint fit, calibration and evaluation splits."""
    # GroupKFold 5 folds across 3 group seeds -> 3 folds fit (60%), 1 fold cal (20%), 1 fold eval (20%)
    groups_02 = ab_pair_keys(comp_02)
    anion_02 = comp_02[:, 2]
    res_q1 = []

    splits_02, _ = load_three_splits_manifest()
    for sd in THREE_SPLIT_SEEDS:
        folds = splits_02[sd]
        fit_m = folds <= 3
        cal_m = folds == 4
        eval_m = folds == 5

        out = fit_predict_c5_bag5(
            comp_02[fit_m],
            {k: v[fit_m] for k, v in targets_02.items()},
            {"cal": comp_02[cal_m], "eval": comp_02[eval_m]},
        )
        cal_res = out["cal"]
        eval_res = out["eval"]

        # Archived rule: NumPy 'higher' maps k/n to ceil((n-1)*k/n) (zero-based).
        # For k = ceil((n+1)*0.90) < n, this is one rank above the nominal k-th order statistic.
        n_cal = int(cal_m.sum())
        lvl = min(float(np.ceil((n_cal + 1) * 0.90) / n_cal), 1.0)
        sig_cal = np.maximum(cal_res["mem_v"].std(axis=0), MIN_STD_FLOOR)
        q90_norm = float(np.quantile(np.abs(truth_02[cal_m] - cal_res["v_hat"]) / sig_cal, lvl, method="higher"))

        sig_ev = np.maximum(eval_res["mem_v"].std(axis=0), MIN_STD_FLOOR)
        half = q90_norm * sig_ev
        lo = np.maximum(0.0, eval_res["v_hat"] - half)
        hi = eval_res["v_hat"] + half
        yt_ev = truth_02[eval_m]
        vh_ev = eval_res["v_hat"]
        an_ev = anion_02[eval_m]

        def cov_dict(mask):
            if not np.any(mask):
                return {"n": 0, "cov": None, "mean_width": None}
            return {
                "n": int(mask.sum()),
                "cov": float(np.mean((yt_ev[mask] >= lo[mask]) & (yt_ev[mask] <= hi[mask]))),
                "mean_width": float(np.mean(hi[mask] - lo[mask])),
            }

        res_q1.append({
            "group_seed": sd,
            "n_fit": int(fit_m.sum()),
            "n_cal": n_cal,
            "n_eval": int(eval_m.sum()),
            "finite_sample_level": lvl,
            "q90_norm_cal": q90_norm,
            "overall": cov_dict(np.ones(len(yt_ev), dtype=bool)),
            "V_true_lt_5": cov_dict(yt_ev < 5.0),
            "V_hat_lt_5": cov_dict(vh_ev < 5.0),
            "anions": {an: cov_dict(an_ev == an) for an in ("O3", "NO2", "FO2", "N2O", "N3", "O2S", "FNO")},
        })

    # Also test Q2/Q3 (02+03) joint training regime via clean (A,B)-grouped 60/20/20 split!
    comp_023 = np.vstack([comp_02, comp_03])
    targets_023 = {k: np.concatenate([targets_02[k], targets_03[k]]) for k in targets_02}
    truth_023 = np.concatenate([truth_02, truth_03])
    groups_023 = ab_pair_keys(comp_023)
    gkf = GroupKFold(n_splits=5)
    fold_ids = np.zeros(len(comp_023), dtype=int)
    for fi, (_, va_idx) in enumerate(gkf.split(comp_023, truth_023, groups_023), start=1):
        fold_ids[va_idx] = fi

    fit_m = fold_ids <= 3
    cal_m = fold_ids == 4
    eval_m = fold_ids == 5
    out_023 = fit_predict_c5_bag5(
        comp_023[fit_m],
        {k: v[fit_m] for k, v in targets_023.items()},
        {"cal": comp_023[cal_m], "eval": comp_023[eval_m]},
    )
    n_cal_023 = int(cal_m.sum())
    lvl_023 = min(float(np.ceil((n_cal_023 + 1) * 0.90) / n_cal_023), 1.0)
    sig_c23 = np.maximum(out_023["cal"]["mem_v"].std(axis=0), MIN_STD_FLOOR)
    q90_023 = float(np.quantile(np.abs(truth_023[cal_m] - out_023["cal"]["v_hat"]) / sig_c23, lvl_023, method="higher"))

    sig_e23 = np.maximum(out_023["eval"]["mem_v"].std(axis=0), MIN_STD_FLOOR)
    lo23 = np.maximum(0.0, out_023["eval"]["v_hat"] - q90_023 * sig_e23)
    hi23 = out_023["eval"]["v_hat"] + q90_023 * sig_e23
    yt23 = truth_023[eval_m]
    an23 = comp_023[eval_m, 2]

    def cov23(mask):
        return {
            "n": int(mask.sum()),
            "cov": float(np.mean((yt23[mask] >= lo23[mask]) & (yt23[mask] <= hi23[mask]))),
            "mean_width": float(np.mean(hi23[mask] - lo23[mask])),
        }

    q23_res = {
        "n_fit": int(fit_m.sum()),
        "n_cal": n_cal_023,
        "n_eval": int(eval_m.sum()),
        "q90_norm_cal": q90_023,
        "overall": cov23(np.ones(len(yt23), dtype=bool)),
        "V_true_lt_5": cov23(yt23 < 5.0),
        "V_hat_lt_5": cov23(out_023["eval"]["v_hat"] < 5.0),
        "anions": {an: cov23(an23 == an) for an in ("O3", "NO2", "FO2", "N2O", "N3", "O2S", "FNO")},
    }
    return {
        "statistical_note": (
            "Empirical row-level coverage on (A,B)-group-disjoint fit/cal/eval splits with the same "
            "fitted model for calibration and evaluation. For the archived calibration sizes, "
            "np.quantile(scores, ceil((n+1)*0.90)/n, method='higher') selects one rank above the "
            "nominal order statistic (ties may yield the same value). Group isolation alone does "
            "not establish row exchangeability. These measurements give no low-tail, per-material, "
            "or unlabeled-pool coverage guarantee."
        ),
        "q1_02_independent_split_conformal_3seeds": res_q1,
        "q1_02_mean_overall_cov": float(np.mean([r["overall"]["cov"] for r in res_q1])),
        "q1_02_mean_V_true_lt_5_cov": float(np.mean([r["V_true_lt_5"]["cov"] for r in res_q1])),
        "q1_02_mean_V_hat_lt_5_cov": float(np.mean([r["V_hat_lt_5"]["cov"] for r in res_q1])),
        "q23_02plus03_independent_split_conformal": q23_res,
    }


def main():
    rows_02, _ = official("02", labeled=True)
    comp_02, targets_02, truth_02 = xy(rows_02)
    ids_02 = np.array([int(r["id"]) for r in rows_02], dtype=int)

    rows_03, _ = official("03", labeled=True)
    comp_03, targets_03, truth_03 = xy(rows_03)

    splits_02, _ = load_three_splits_manifest()

    # Load existing 02 OOF member cache (or compute fallback if absent)
    oof_candidates = [
        V22_ROOT / "experiments" / "v2_1" / "01_top1_reliability" / "oof_member_cache_02.npz",
        V22_ROOT.parent / "apmcmdq1-v2.1" / "experiments" / "v2_1" / "01_top1_reliability" / "oof_member_cache_02.npz",
    ]
    oof_path = next((p for p in oof_candidates if p.exists()), None)
    head_keys = ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")
    cache_data = {}
    pts_42 = None
    if oof_path is not None:
        cache = np.load(oof_path, allow_pickle=False)
        for sd in THREE_SPLIT_SEEDS:
            hc = {hk: cache[f"C5_74d_bag7_mf0.85_s{sd}_{hk}"][:5] for hk in head_keys}
            pv5, _, pts = assemble_from_member_heads(hc, 5)
            mem5 = np.empty((5, len(truth_02)), dtype=np.float64)
            for si in range(5):
                p = hc["p"][si]
                mem5[si] = assemble_violation({
                    "positive": p, "gap_positive": hc["gap_pos"][si], "e_form": hc["e_form"][si],
                    "vbm": (1.0 - p) * hc["vb0"][si] + p * hc["vb1"][si],
                    "cbm": (1.0 - p) * hc["cb0"][si] + p * hc["cb1"][si],
                }, mode="standard")[0]
            cache_data[sd] = (pv5, mem5, hc)
            if sd == 42:
                pts_42 = pts
    else:
        for sd in THREE_SPLIT_SEEDS:
            folds = splits_02[sd]
            hc_full = {hk: np.empty((5, len(truth_02)), dtype=np.float64) for hk in head_keys}
            for f_id in range(1, 6):
                va = folds == f_id
                tr = ~va
                res = fit_predict_c5_bag5(comp_02[tr], {k: v[tr] for k, v in targets_02.items()}, {"va": comp_02[va]})["va"]
                for hk in head_keys:
                    hc_full[hk][:, va] = res["heads"][hk]
            pv5, _, pts = assemble_from_member_heads(hc_full, 5)
            mem5 = np.empty((5, len(truth_02)), dtype=np.float64)
            for si in range(5):
                p = hc_full["p"][si]
                mem5[si] = assemble_violation({
                    "positive": p, "gap_positive": hc_full["gap_pos"][si], "e_form": hc_full["e_form"][si],
                    "vbm": (1.0 - p) * hc_full["vb0"][si] + p * hc_full["vb1"][si],
                    "cbm": (1.0 - p) * hc_full["cb0"][si] + p * hc_full["cb1"][si],
                }, mode="standard")[0]
            cache_data[sd] = (pv5, mem5, hc_full)
            if sd == 42:
                pts_42 = pts

    head_diag = head_level_and_calibration_diagnostics(targets_02, truth_02, cache_data[42][2], cache_data[42][0], pts_42)
    nested_agg, inner_choices = run_nested_top1_cv(ids_02, comp_02, targets_02, truth_02, splits_02, cache_data)
    indep_conf = run_independent_split_conformal(comp_02, targets_02, truth_02, comp_03, targets_03, truth_03)

    # Export Top-K shortlist auxiliary reranking & nested CV comparison CSV
    summary_rows = []
    for mname, by_sp in nested_agg.items():
        for sp_name, metrics in by_sp.items():
            summary_rows.append({"method": mname, "subspace": sp_name, **metrics})
    with (EXP_V22_DIR / "NESTED_02_TOP1_CV_SUMMARY.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)
    with (HANDOFF_FINAL_DIR / "evaluation" / "nested_02_top1_cv_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)

    nested_report = {
        "head_and_calibration_diagnostics_seed42": head_diag,
        "nested_cv_15_outer_folds": nested_agg,
        "inner_fold_selections": inner_choices,
    }
    (EXP_V22_DIR / "nested_top1_and_head_diagnostics.json").write_text(json.dumps(nested_report, indent=2), encoding="utf-8")
    (HANDOFF_FINAL_DIR / "evaluation" / "nested_top1_and_head_diagnostics.json").write_text(json.dumps(nested_report, indent=2), encoding="utf-8")
    (HANDOFF_FINAL_DIR / "uncertainty" / "independent_conformal_audit.json").write_text(json.dumps(indep_conf, indent=2), encoding="utf-8")

    print("=== NESTED 02 TOP-1 CV (15 OUTER FOLDS ALL_02) ===")
    for mname in nested_agg:
        a = nested_agg[mname]["ALL_02"]
        print(f"  {mname:30s} | regret={a['mean_top1_regret']:.4f} (worst={a['max_worst_outer_top1_regret']:.3f}) | V>5={a['count_top1_Vgt5']}/15 V>20={a['count_top1_Vgt20']}/15 | Top5={a['mean_top5_true_V']:.3f} | Top50ov={a['mean_top50_overlap']:.3f}")
    print("=== INDEPENDENT SPLIT CONFORMAL (DISJOINT CAL -> EVAL) ===")
    print(f"  02 3-seed mean: overall={indep_conf['q1_02_mean_overall_cov']:.4f} | V_true<5={indep_conf['q1_02_mean_V_true_lt_5_cov']:.4f} | V_hat<5={indep_conf['q1_02_mean_V_hat_lt_5_cov']:.4f}")
    c23 = indep_conf["q23_02plus03_independent_split_conformal"]
    print(f"  02+03 holdout:  overall={c23['overall']['cov']:.4f} (w={c23['overall']['mean_width']:.2f}) | V_true<5={c23['V_true_lt_5']['cov']:.4f}")


if __name__ == "__main__":
    main()
