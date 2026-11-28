"""Track 1 Targeted Model Variants strictly evaluated on 02 3-split CV (diverse ExtraTrees/HGB & tail-safe gap/clf tests)."""

from __future__ import annotations

import csv
import json
import os
import sys

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q1.experiments import official, xy
from q1.surrogates import SEED
from q1_v2.evaluation import SUBSPACES, evaluate_pool, paired_cluster_bootstrap
from q1_v2.opt_harness import ab_pair_keys, assemble_violation, make_hgb_classifier, make_hgb_regressor
from q1_v2.run_v2_06_combo import CLF_LEAF5, GAP_LEAF10, LEAF5_PARAMS
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest
from v2_1 import V21_TRACK1_DIR
from v2_1.track1_track2_cache import build_design_matrix, top1_reliability_metrics


def main():
    out_dir = V21_TRACK1_DIR
    cache_path = out_dir / "oof_member_cache_02.npz"
    if not cache_path.exists():
        raise FileNotFoundError(f"Wait for {cache_path} before running track1_model_variants.py")

    train_rows, _ = official("02", labeled=True)
    splits, _ = load_three_splits_manifest()
    comp, targets, truth = xy(train_rows)
    ids = np.array([int(r["id"]) for r in train_rows])
    x_col = comp[:, 2]
    groups_all = ab_pair_keys(comp)
    npz = np.load(cache_path, allow_pickle=False)

    PROP_C = ("P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09")
    cont_c, _ = build_design_matrix(comp, PROP_C, True, True)

    # Load baseline C5_74d_bag5 predictions & heads
    c5_heads = {
        s: {hk: npz[f"C5_74d_bag7_mf0.85_s{s}_{hk}"][:5].mean(axis=0) for hk in ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")}
        for s in THREE_SPLIT_SEEDS
    }

    # Train ExtraTrees & Tail-Weighted HGB specifically for gap_positive & positive classifier on 74d across 02 3-split CV!
    # Also test quantile/upper-expected gap regression (squared error with alpha*std or sample weight >1 on wide gap >3.1?)
    et_gap = {s: np.empty(len(ids), dtype=np.float64) for s in THREE_SPLIT_SEEDS}
    et_clf = {s: np.empty(len(ids), dtype=np.float64) for s in THREE_SPLIT_SEEDS}
    tw_gap = {s: np.empty(len(ids), dtype=np.float64) for s in THREE_SPLIT_SEEDS}
    deep_gap = {s: np.empty(len(ids), dtype=np.float64) for s in THREE_SPLIT_SEEDS}

    t0 = perf_counter()
    with threadpool_limits(limits=1):
        for s in THREE_SPLIT_SEEDS:
            folds = splits[s]
            for fold in range(1, 6):
                held = folds == fold
                fit = ~held
                enc = OrdinalEncoder(handle_unknown="error")
                x_fit = np.hstack([enc.fit_transform(comp[fit]).astype(np.float64), cont_c[fit]])
                x_held = np.hstack([enc.transform(comp[held]).astype(np.float64), cont_c[held]])
                cat_mask = tuple([True, True, True] + [False] * cont_c.shape[1])

                pos_fit = targets["gap"][fit] > 0.0
                x_pos = x_fit[pos_fit]
                y_pos = targets["gap"][fit][pos_fit]

                # 1. ExtraTrees on positive gap (300 trees, min_samples_leaf=2, max_features=0.7) - strong non-binned splits!
                et_g = ExtraTreesRegressor(n_estimators=300, min_samples_leaf=2, max_features=0.7, random_state=42, n_jobs=1)
                et_g.fit(x_pos, y_pos)
                et_gap[s][held] = et_g.predict(x_held)

                # 2. ExtraTreesClassifier on positive gap (300 trees, min_samples_leaf=2, max_features=0.5)
                et_c = ExtraTreesClassifier(n_estimators=300, min_samples_leaf=2, max_features=0.5, random_state=42, n_jobs=1)
                et_c.fit(x_fit, pos_fit.astype(int))
                et_clf[s][held] = et_c.predict_proba(x_held)[:, 1]

                # 3. Tail-weighted HGB on wide-gap samples (>3.1 eV weight 2.0) - test strictly on 02 CV!
                sw_gap = np.where(y_pos > 3.1, 2.0, 1.0)
                g_preds_tw = []
                g_preds_deep = []
                for sd in (42, 1729, 31415, 2026, 777):
                    m_tw = make_hgb_regressor(cat_mask=cat_mask, seed=sd, max_features=0.85, **GAP_LEAF10)
                    m_tw.fit(x_pos, y_pos, sample_weight=sw_gap)
                    g_preds_tw.append(m_tw.predict(x_held))

                    m_dp = make_hgb_regressor(
                        cat_mask=cat_mask, seed=sd, max_features=0.85,
                        min_samples_leaf=3, max_leaf_nodes=63, max_iter=350, learning_rate=0.05, l2_regularization=0.1,
                    )
                    m_dp.fit(x_pos, y_pos)
                    g_preds_deep.append(m_dp.predict(x_held))
                tw_gap[s][held] = np.mean(g_preds_tw, axis=0)
                deep_gap[s][held] = np.mean(g_preds_deep, axis=0)
    print(f"Fitted ExtraTrees & deep/tail-weighted HGB variants across 02 3 splits in {perf_counter() - t0:.1f}s", flush=True)

    # Save predictions cache for future 03 historical audit without retraining!
    np.savez_compressed(
        out_dir / "track1_extra_model_oof_02.npz",
        **{f"et_gap_s{s}": et_gap[s] for s in THREE_SPLIT_SEEDS},
        **{f"et_clf_s{s}": et_clf[s] for s in THREE_SPLIT_SEEDS},
        **{f"tw_gap_s{s}": tw_gap[s] for s in THREE_SPLIT_SEEDS},
        **{f"deep_gap_s{s}": deep_gap[s] for s in THREE_SPLIT_SEEDS},
    )

    def build_variant(p_dict, g_dict, use_vbm_blend=False):
        out = {}
        for s in THREE_SPLIT_SEEDS:
            h = c5_heads[s]
            p = p_dict[s]
            g = g_dict[s]
            if use_vbm_blend:
                vb_cb = np.maximum(h["vb1"] - h["cb1"], 0.0)
                g = 0.5 * np.maximum(g, 0.0) + 0.5 * vb_cb
            vbm = (1.0 - p) * h["vb0"] + p * h["vb1"]
            cbm = (1.0 - p) * h["cb0"] + p * h["cb1"]
            out[s] = assemble_violation({"positive": p, "gap_positive": g, "e_form": h["e_form"], "vbm": vbm, "cbm": cbm}, mode="standard")[0]
        return out

    p_c5 = {s: c5_heads[s]["p"] for s in THREE_SPLIT_SEEDS}
    g_c5 = {s: c5_heads[s]["gap_pos"] for s in THREE_SPLIT_SEEDS}

    variants = {
        "V2_C5_bag5": build_variant(p_c5, g_c5),
        "V21_gap_ET_blend50": build_variant(p_c5, {s: 0.5 * g_c5[s] + 0.5 * et_gap[s] for s in THREE_SPLIT_SEEDS}),
        "V21_gap_ET_only": build_variant(p_c5, et_gap),
        "V21_gap_deep_leaf3": build_variant(p_c5, deep_gap),
        "V21_gap_tailw2": build_variant(p_c5, tw_gap),
        "V21_clf_ET_blend30": build_variant({s: 0.7 * p_c5[s] + 0.3 * et_clf[s] for s in THREE_SPLIT_SEEDS}, g_c5),
        "V21_both_ET_gap50_clf30": build_variant(
            {s: 0.7 * p_c5[s] + 0.3 * et_clf[s] for s in THREE_SPLIT_SEEDS},
            {s: 0.5 * g_c5[s] + 0.5 * et_gap[s] for s in THREE_SPLIT_SEEDS},
        ),
        "V21_deep_gap_plus_ET_clf30": build_variant(
            {s: 0.7 * p_c5[s] + 0.3 * et_clf[s] for s in THREE_SPLIT_SEEDS},
            {s: 0.5 * deep_gap[s] + 0.5 * et_gap[s] for s in THREE_SPLIT_SEEDS},
        ),
    }

    # Evaluate gap_positive MSE/MAE on wide gaps (>3.1 eV) & full ALL_02/Q2/Q3 evaluation + bootstrap vs V2_C5_bag5!
    pos_mask = targets["gap"] > 0.0
    wide_mask = targets["gap"] > 3.1
    print("\n=== Submodel diagnostics on 02 positive gaps ===")
    for gname, gdict in [("C5_G2", g_c5), ("ET_gap", et_gap), ("HGB_C5+ET_50", {s: 0.5*g_c5[s]+0.5*et_gap[s] for s in THREE_SPLIT_SEEDS}), ("Deep_leaf3", deep_gap), ("TailWeight2", tw_gap)]:
        g_mae = np.mean([np.abs(np.maximum(gdict[s][pos_mask], 0) - targets["gap"][pos_mask]).mean() for s in THREE_SPLIT_SEEDS])
        w_mae = np.mean([np.abs(np.maximum(gdict[s][wide_mask], 0) - targets["gap"][wide_mask]).mean() for s in THREE_SPLIT_SEEDS])
        w_bias = np.mean([(np.maximum(gdict[s][wide_mask], 0) - targets["gap"][wide_mask]).mean() for s in THREE_SPLIT_SEEDS])
        print(f"  {gname:16s} | gap>0 MAE={g_mae:.4f} | wide(gap>3.1) MAE={w_mae:.4f} Bias={w_bias:+.4f}")

    rows = []
    print("\n=== Full 02 3-Split Evaluation of Pure V_hat Variants (ALL_02) ===")
    for vname, pdict in variants.items():
        for sp_name, mask_fn in SUBSPACES.items():
            m = mask_fn(x_col)
            evs, rels, r2s = [], [], []
            for s in THREE_SPLIT_SEEDS:
                pv, yt = pdict[s][m], truth[m]
                evs.append(evaluate_pool(ids[m], yt, targets["gap"][m], pv, raw_scores=pv))
                rels.append(top1_reliability_metrics(ids[m], yt, targets["gap"][m], pv))
                r2s.append(float(1.0 - np.sum((pv - yt) ** 2) / np.sum((yt - yt.mean()) ** 2)))
            row = {
                "variant": vname, "space": sp_name,
                "r2_mean": float(np.mean(r2s)),
                "mae_mean": float(np.mean([e["mae"] for e in evs])),
                "rmse_mean": float(np.mean([e["rmse"] for e in evs])),
                "low_V_mae_mean": float(np.mean([e["low_V_mae"] for e in evs])),
                "screening_mean": float(np.mean([e["screening_score"] for e in evs])),
                "top_50_zg_mean": float(np.mean([e["top_50_true_zero_gap"] for e in evs])),
                "top_50_gt20_mean": float(np.mean([e["top_50_true_V_gt_20"] for e in evs])),
                "top_1_true_V_mean": float(np.mean([r["top_1_true_V"] for r in rels])),
                "top_5_mean_true_V_mean": float(np.mean([r["top_5_mean_true_V"] for r in rels])),
                "top_5_gt20_sum": int(np.sum([r["top_5_extreme_gt20"] for r in rels])),
            }
            rows.append(row)
            if sp_name == "ALL_02":
                print(
                    f"  {vname:28s} | MAE={row['mae_mean']:.4f} R2={row['r2_mean']:.4f} LV={row['low_V_mae_mean']:.4f} "
                    f"Scr={row['screening_mean']:.4f} Top1V={row['top_1_true_V_mean']:.3f} Top5Mean={row['top_5_mean_true_V_mean']:.3f} "
                    f"Top5>20={row['top_5_gt20_sum']} ZG50={row['top_50_zg_mean']:.1f} GT20_50={row['top_50_gt20_mean']:.1f}"
                )

    with (out_dir / "track1_extra_model_variants_02.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
