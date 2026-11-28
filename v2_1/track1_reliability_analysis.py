"""Track 1 Analysis: Wide-gap diagnosis, ensemble uncertainty, multi-model consensus, physics consistency, and candidate fixes strictly on 02."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, roc_auc_score

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q1.experiments import official, xy
from q1.surrogates import ZERO_GAP_PENALTY, gap_penalty
from q1_v2.evaluation import SUBSPACES, evaluate_pool
from q1_v2.opt_harness import ab_pair_keys, assemble_violation
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest
from v2_1 import V21_TRACK1_DIR
from v2_1.track1_track2_cache import assemble_from_member_heads, top1_reliability_metrics


def member_violations(heads: dict, k_seeds: int = 10) -> np.ndarray:
    """Compute shape (k_seeds, N) of individual ensemble-member V_hat values."""
    n = heads["p"].shape[1]
    out = np.empty((k_seeds, n), dtype=np.float64)
    for si in range(k_seeds):
        p = heads["p"][si]
        vbm = (1.0 - p) * heads["vb0"][si] + p * heads["vb1"][si]
        cbm = (1.0 - p) * heads["cb0"][si] + p * heads["cb1"][si]
        parts = {
            "positive": p,
            "gap_positive": heads["gap_pos"][si],
            "e_form": heads["e_form"][si],
            "vbm": vbm,
            "cbm": cbm,
        }
        out[si] = assemble_violation(parts, mode="standard")[0]
    return out


def analyze_direction_a_widegap(targets, comp, ids, c5_parts_by_split, c5_pred_by_split, out_dir: Path):
    """Diagnose gap-band error & Top-50 extreme false positives across 02 3-split OOF."""
    gap_true = targets["gap"]
    vbm_true = targets["vbm"]
    cbm_true = targets["cbm"]
    eform_true = targets["e_form"]
    # Official V_true formula consistency
    bands = [
        ("zero_gap_0", gap_true == 0.0),
        ("narrow_0_to_1.4", (gap_true > 0.0) & (gap_true < 1.4)),
        ("target_1.4_to_3.1", (gap_true >= 1.4) & (gap_true <= 3.1)),
        ("wide_3.1_to_4.5", (gap_true > 3.1) & (gap_true <= 4.5)),
        ("ultra_wide_gt_4.5", gap_true > 4.5),
    ]
    band_rows = []
    for s_seed in THREE_SPLIT_SEEDS:
        pts = c5_parts_by_split[s_seed]
        pred_v = c5_pred_by_split[s_seed]
        gpos = np.maximum(pts["gap_positive"], 0.0)
        gp_band_vbm_cbm = np.maximum(pts["vbm_pos"] - pts["cbm_pos"], 0.0)
        for bname, mask in bands:
            if not np.any(mask):
                continue
            v_true_m = targets["vbm"][mask]
            # Wait: compute V_true cleanly via formula or truth array passed in
            err_g = gpos[mask] - gap_true[mask]
            err_vbcb = gp_band_vbm_cbm[mask] - gap_true[mask]
            in_win = (gpos[mask] >= 1.4) & (gpos[mask] <= 3.1)
            band_rows.append({
                "group_seed": s_seed,
                "gap_band": bname,
                "rows": int(mask.sum()),
                "true_gap_mean": float(gap_true[mask].mean()),
                "pred_pos_prob_mean": float(pts["positive"][mask].mean()),
                "pred_gap_pos_mean": float(gpos[mask].mean()),
                "gap_pos_mae": float(np.abs(err_g).mean()),
                "gap_pos_bias": float(err_g.mean()),
                "pred_vbm_minus_cbm_pos_mean": float(gp_band_vbm_cbm[mask].mean()),
                "vb_cb_gap_mae": float(np.abs(err_vbcb).mean()),
                "vb_cb_gap_bias": float(err_vbcb.mean()),
                "frac_pred_gap_in_target_window": float(in_win.mean()),
                "frac_Vhat_lt_5": float((pred_v[mask] < 5.0).mean()),
                "frac_Vhat_lt_1": float((pred_v[mask] < 1.0).mean()),
            })

    with (out_dir / "diag_widegap_bands_02.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(band_rows[0].keys()))
        w.writeheader()
        w.writerows(band_rows)

    # Also compute true V for audit & list ALL extreme false positives where V_hat < 2.0 and V_true > 10.0 across 3 splits!
    from audit.baseline_check import exact_violation
    v_true = np.array([
        exact_violation({"e_form": eform_true[i], "gap": gap_true[i], "vbm": vbm_true[i], "cbm": cbm_true[i]})
        for i in range(len(ids))
    ])
    fp_rows = []
    for s_seed in THREE_SPLIT_SEEDS:
        pts = c5_parts_by_split[s_seed]
        pv = c5_pred_by_split[s_seed]
        order = np.lexsort((ids, pv))
        # Inspect Top-100 false positives with V_true > 10.0
        for rank_idx, row_idx in enumerate(order[:100], 1):
            if v_true[row_idx] > 10.0:
                vb_cb = float(pts["vbm_pos"][row_idx] - pts["cbm_pos"][row_idx])
                fp_rows.append({
                    "group_seed": s_seed,
                    "rank_in_ALL02": rank_idx,
                    "id": int(ids[row_idx]),
                    "formula_key": f"{comp[row_idx, 0]}-{comp[row_idx, 1]}-{comp[row_idx, 2]}",
                    "V_true": float(v_true[row_idx]),
                    "V_hat": float(pv[row_idx]),
                    "true_gap": float(gap_true[row_idx]),
                    "true_e_form": float(eform_true[row_idx]),
                    "true_vbm": float(vbm_true[row_idx]),
                    "true_cbm": float(cbm_true[row_idx]),
                    "pred_p": float(pts["positive"][row_idx]),
                    "pred_gap_pos": float(pts["gap_positive"][row_idx]),
                    "pred_vbm_pos_minus_cbm_pos": vb_cb,
                    "gap_vs_band_diff": float(pts["gap_positive"][row_idx] - vb_cb),
                    "pred_e_form": float(pts["e_form"][row_idx]),
                    "fp_type": "metal_gap0" if gap_true[row_idx] == 0.0 else ("wide_gap_gt3.1" if gap_true[row_idx] > 3.1 else "other"),
                })
    if fp_rows:
        with (out_dir / "diag_top100_false_positives_02.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(fp_rows[0].keys()))
            w.writeheader()
            w.writerows(fp_rows)
    return band_rows, fp_rows, v_true


def main():
    out_dir = V21_TRACK1_DIR
    cache_path = out_dir / "oof_member_cache_02.npz"
    if not cache_path.exists():
        raise FileNotFoundError(f"Missing cache {cache_path}; run track1_track2_cache.py first")

    train_rows, _ = official("02", labeled=True)
    splits, _ = load_three_splits_manifest()
    comp, targets, truth = xy(train_rows)
    ids = np.array([int(r["id"]) for r in train_rows])
    x_col = comp[:, 2]
    groups_all = ab_pair_keys(comp)
    npz = np.load(cache_path, allow_pickle=False)

    def load_spec(spec_name):
        return {
            s: {hk: npz[f"{spec_name}_s{s}_{hk}"] for hk in ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")}
            for s in THREE_SPLIT_SEEDS
        }

    c5_heads = load_spec("C5_74d_bag7_mf0.85")
    a1_heads = load_spec("A1_58d_bag7_mf0.85")
    a1_single_heads = load_spec("A1_58d_bag5_mf1.00")
    c5_single_heads = load_spec("C5_74d_bag5_mf1.00")
    b2_heads = load_spec("PlanB_B2_3d_single")

    c5_pred_5, c5_parts_5, a1_pred_5, a1_parts_5, b2_pred = {}, {}, {}, {}, {}
    c5_mem_v5, c5_mem_v7, a1_mem_v5 = {}, {}, {}
    for s in THREE_SPLIT_SEEDS:
        c5_pred_5[s], _, c5_parts_5[s] = assemble_from_member_heads(c5_heads[s], k_seeds=5)
        a1_pred_5[s], _, a1_parts_5[s] = assemble_from_member_heads(a1_heads[s], k_seeds=5)
        b2_pred[s], _, _ = assemble_from_member_heads(b2_heads[s], k_seeds=1)
        c5_mem_v5[s] = member_violations(c5_heads[s], k_seeds=5)
        c5_mem_v7[s] = member_violations(c5_heads[s], k_seeds=7)
        a1_mem_v5[s] = member_violations(a1_heads[s], k_seeds=5)

    # Direction A
    print("=== DIRECTION A: Wide-gap & Top-100 False Positive Diagnosis (02) ===")
    band_rows, fp_rows, _ = analyze_direction_a_widegap(targets, comp, ids, c5_parts_5, c5_pred_5, out_dir)
    for bname in ("zero_gap_0", "narrow_0_to_1.4", "target_1.4_to_3.1", "wide_3.1_to_4.5", "ultra_wide_gt_4.5"):
        sub = [r for r in band_rows if r["gap_band"] == bname]
        print(
            f"  {bname:18s} | n={sub[0]['rows']:4d} trueG={sub[0]['true_gap_mean']:.2f} "
            f"gPosBias={np.mean([r['gap_pos_bias'] for r in sub]):+.3f} "
            f"vb_cb_MAE={np.mean([r['vb_cb_gap_mae'] for r in sub]):.3f} "
            f"frac_Vhat<5={np.mean([r['frac_Vhat_lt_5'] for r in sub]):.3f}"
        )
    fp_types = {}
    for r in fp_rows:
        fp_types[r["fp_type"]] = fp_types.get(r["fp_type"], 0) + 1
    print(f"  Top-100 V>10 false positives across 3 splits (300 slots): {fp_types}")

    # Directions B, C, D: Uncertainty, Multi-model Agreement, Physics Consistency signal evaluation!
    print("\n=== DIRECTIONS B/C/D: Risk Signals for Detecting Unreliable Low-Vhat Candidates (02) ===")
    risk_diag = []
    # Check within promising candidates V_hat < 5.0 AND across ALL_02: can signal u distinguish V_true > 5 or V_true > 20?
    for s in THREE_SPLIT_SEEDS:
        pv = c5_pred_5[s]
        pts = c5_parts_5[s]
        mv5 = c5_mem_v5[s]
        mv7 = c5_mem_v7[s]
        a1v = a1_pred_5[s]
        b2v = b2_pred[s]

        # Define signals
        v_std5 = mv5.std(axis=0)
        v_range5 = mv5.max(axis=0) - mv5.min(axis=0)
        v_std7 = mv7.std(axis=0)
        g_std5 = c5_heads[s]["gap_pos"][:5].std(axis=0)
        p_std5 = c5_heads[s]["p"][:5].std(axis=0)
        vb_cb_pos = np.maximum(pts["vbm_pos"] - pts["cbm_pos"], 0.0)
        phys_gap_diff = np.abs(np.maximum(pts["gap_positive"], 0.0) - vb_cb_pos)
        # Signed underestimate cue: band gap - regressed gap (positive if band gap sees wider gap than gap_pos!)
        band_wider_gap = np.maximum(vb_cb_pos - np.maximum(pts["gap_positive"], 0.0), 0.0)
        diff_c5_a1 = np.abs(pv - a1v)
        diff_c5_b2 = np.abs(pv - b2v)
        # Disagreement penalty: max(0, a1v - pv) or max(0, b2v - pv)
        a1_higher = np.maximum(a1v - pv, 0.0)
        b2_higher = np.maximum(b2v - pv, 0.0)

        signals = {
            "v_std_5seed": v_std5,
            "v_range_5seed": v_range5,
            "v_std_7seed": v_std7,
            "gap_pos_std5": g_std5,
            "p_std5": p_std5,
            "phys_gap_vs_band_absdiff": phys_gap_diff,
            "band_wider_than_gpos": band_wider_gap,
            "abs_C5_minus_A1": diff_c5_a1,
            "A1_higher_than_C5": a1_higher,
            "abs_C5_minus_B2": diff_c5_b2,
            "B2_higher_than_C5": b2_higher,
        }
        abs_err = np.abs(pv - truth)
        low_pred = pv < 5.0
        y_bad5 = (truth > 5.0).astype(int)
        y_bad20 = (truth > 20.0).astype(int)
        for sig_name, sig_val in signals.items():
            rho_all = float(spearmanr(sig_val, abs_err).statistic)
            rho_low = float(spearmanr(sig_val[low_pred], abs_err[low_pred]).statistic) if low_pred.sum() > 10 else 0.0
            auc_5 = float(roc_auc_score(y_bad5[low_pred], sig_val[low_pred])) if len(np.unique(y_bad5[low_pred])) > 1 else 0.5
            auc_20 = float(roc_auc_score(y_bad20[low_pred], sig_val[low_pred])) if len(np.unique(y_bad20[low_pred])) > 1 else 0.5
            ap_20 = float(average_precision_score(y_bad20[low_pred], sig_val[low_pred])) if y_bad20[low_pred].sum() > 0 else 0.0
            risk_diag.append({
                "group_seed": s,
                "signal": sig_name,
                "low_pred_n": int(low_pred.sum()),
                "low_pred_Vgt5_n": int(y_bad5[low_pred].sum()),
                "low_pred_Vgt20_n": int(y_bad20[low_pred].sum()),
                "spearman_with_abs_err_all": rho_all,
                "spearman_with_abs_err_Vhat_lt5": rho_low,
                "auroc_Vgt5_within_Vhat_lt5": auc_5,
                "auroc_Vgt20_within_Vhat_lt5": auc_20,
                "ap_Vgt20_within_Vhat_lt5": ap_20,
            })

    with (out_dir / "risk_signal_diagnostics_02.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(risk_diag[0].keys()))
        w.writeheader()
        w.writerows(risk_diag)

    for sig_name in dict.fromkeys(r["signal"] for r in risk_diag):
        sub = [r for r in risk_diag if r["signal"] == sig_name]
        print(
            f"  {sig_name:28s} | rho_err={np.mean([r['spearman_with_abs_err_all'] for r in sub]):+.3f} "
            f"rho_low={np.mean([r['spearman_with_abs_err_Vhat_lt5'] for r in sub]):+.3f} "
            f"AUROC(V>5|Vh<5)={np.mean([r['auroc_Vgt5_within_Vhat_lt5'] for r in sub]):.3f} "
            f"AUROC(V>20|Vh<5)={np.mean([r['auroc_Vgt20_within_Vhat_lt5'] for r in sub]):.3f}"
        )

    # Check empirical 5-seed std vs residual quantile calibration (inside 02 nested folds -> out-of-fold conformal coverage!)
    conf_rows = []
    for s in THREE_SPLIT_SEEDS:
        folds = splits[s]
        pv = c5_pred_5[s]
        sig = np.maximum(c5_mem_v5[s].std(axis=0), 0.05)
        norm_res = np.abs(truth - pv) / sig
        raw_res = np.abs(truth - pv)
        cov_norm, cov_raw, width_norm, width_raw = [], [], [], []
        for f_id in range(1, 6):
            va = folds == f_id
            tr = ~va
            q90_norm = np.quantile(norm_res[tr], 0.90)
            q90_raw = np.quantile(raw_res[tr], 0.90)
            cov_norm.append(float((np.abs(truth[va] - pv[va]) <= q90_norm * sig[va]).mean()))
            cov_raw.append(float((np.abs(truth[va] - pv[va]) <= q90_raw).mean()))
            width_norm.append(float(np.mean(2.0 * q90_norm * sig[va])))
            width_raw.append(float(2.0 * q90_raw))
        conf_rows.append({
            "group_seed": s,
            "target_coverage": 0.90,
            "split_conformal_raw_cov": float(np.mean(cov_raw)),
            "split_conformal_raw_width": float(np.mean(width_raw)),
            "normalized_std_conformal_cov": float(np.mean(cov_norm)),
            "normalized_std_conformal_mean_width": float(np.mean(width_norm)),
        })
    (out_dir / "conformal_calibration_02.json").write_text(json.dumps(conf_rows, indent=2), encoding="utf-8")
    print("\nConformal Calibration (02 5-fold):")
    for r in conf_rows:
        print(f"  seed={r['group_seed']}: raw_cov={r['split_conformal_raw_cov']:.4f} (w={r['split_conformal_raw_width']:.2f}) | std_norm_cov={r['normalized_std_conformal_cov']:.4f} (mean_w={r['normalized_std_conformal_mean_width']:.2f})")

    # Directions D & E: Evaluate Pure V_hat Model Variants & Auxiliary Risk-Aware Ranking Variants on 02 3-split!
    print("\n=== DIRECTIONS D & E: Pure V_hat Candidates vs Auxiliary Risk-Aware Ranking (02 3-Split Mean) ===")
    candidates = {}
    # 0. V2 Formal Baseline: C5__bag5 (standard assembly)
    candidates["V2_C5_bag5_formal"] = ("V2_baseline", c5_pred_5)

    # 1. Pure V_hat: Member-wise Expected Violation (mean over 5 or 7 seeds of V_hat_s -> Jensen variance effect!)
    candidates["M1_member_expected_V5"] = ("pure_Vhat_model", {s: c5_mem_v5[s].mean(axis=0) for s in THREE_SPLIT_SEEDS})
    candidates["M1_member_expected_V7"] = ("pure_Vhat_model", {s: c5_mem_v7[s].mean(axis=0) for s in THREE_SPLIT_SEEDS})

    # 2. Pure V_hat: Regime-Mix Expectation assembly (pen0/pen1 mixed instead of vbm/cbm mixed before hinge!)
    def make_regime_mix(heads_by_s, k=5):
        out = {}
        for s in THREE_SPLIT_SEEDS:
            h = heads_by_s[s]
            p = h["p"][:k].mean(axis=0)
            pts = {
                "positive": p,
                "gap_positive": h["gap_pos"][:k].mean(axis=0),
                "e_form": h["e_form"][:k].mean(axis=0),
                "vbm_zero": h["vb0"][:k].mean(axis=0),
                "cbm_zero": h["cb0"][:k].mean(axis=0),
                "vbm_pos": h["vb1"][:k].mean(axis=0),
                "cbm_pos": h["cb1"][:k].mean(axis=0),
            }
            out[s] = assemble_violation(pts, mode="regime_mix")[0]
        return out
    candidates["M2_regime_mix_C5_bag5"] = ("pure_Vhat_model", make_regime_mix(c5_heads, 5))

    # 3. Pure V_hat: Physics-consistent bandgap blend (w * gap_pos + (1-w) * max(0, vbm_pos - cbm_pos))
    for w_g in (0.75, 0.50, 0.25):
        out_s = {}
        for s in THREE_SPLIT_SEEDS:
            h = c5_heads[s]
            p = h["p"][:5].mean(axis=0)
            g_reg = np.maximum(h["gap_pos"][:5].mean(axis=0), 0.0)
            g_band = np.maximum(h["vb1"][:5].mean(axis=0) - h["cb1"][:5].mean(axis=0), 0.0)
            vbm = (1.0 - p) * h["vb0"][:5].mean(axis=0) + p * h["vb1"][:5].mean(axis=0)
            cbm = (1.0 - p) * h["cb0"][:5].mean(axis=0) + p * h["cb1"][:5].mean(axis=0)
            pts = {
                "positive": p,
                "gap_positive": w_g * g_reg + (1.0 - w_g) * g_band,
                "e_form": h["e_form"][:5].mean(axis=0),
                "vbm": vbm,
                "cbm": cbm,
            }
            out_s[s] = assemble_violation(pts, mode="standard")[0]
        candidates[f"M3_gap_band_blend_w{w_g:.2f}"] = ("pure_Vhat_model", out_s)

    # 4. Pure V_hat: C5 + A1 58d ensemble average (bag5 + bag5 diversity)
    candidates["M4_C5_plus_A1_bag5_avg"] = ("pure_Vhat_model", {s: 0.5 * (c5_pred_5[s] + a1_pred_5[s]) for s in THREE_SPLIT_SEEDS})
    candidates["M5_C5_bag7"] = ("pure_Vhat_model", {s: assemble_from_member_heads(c5_heads[s], 7)[0] for s in THREE_SPLIT_SEEDS})

    # 5. Auxiliary Risk-Aware Rankings (Direction E - explicitly auxiliary!)
    for alpha in (0.25, 0.50, 1.00):
        candidates[f"R1_UCB_Vstd5_a{alpha:.2f}"] = (
            "aux_risk_ranking",
            {s: c5_pred_5[s] + alpha * c5_mem_v5[s].std(axis=0) for s in THREE_SPLIT_SEEDS},
        )
    for alpha in (0.25, 0.50):
        candidates[f"R2_max_C5_A1_blend_a{alpha:.2f}"] = (
            "aux_risk_ranking",
            {s: np.maximum(c5_pred_5[s], a1_pred_5[s]) * alpha + (1.0 - alpha) * 0.5 * (c5_pred_5[s] + a1_pred_5[s]) for s in THREE_SPLIT_SEEDS},
        )
    # R3: Physics-gap discrepancy risk penalty (V_hat + beta * max(0, (vb1-cb1) - gap_pos))
    for beta in (0.5, 1.0, 2.0):
        out_r = {}
        for s in THREE_SPLIT_SEEDS:
            pts = c5_parts_5[s]
            vb_cb = np.maximum(pts["vbm_pos"] - pts["cbm_pos"], 0.0)
            g_pos = np.maximum(pts["gap_positive"], 0.0)
            # Only penalize when gap_pos < 3.1 (inside/near window) AND band gap sees wider gap OR std is high!
            discrepancy = np.abs(vb_cb - g_pos)
            out_r[s] = c5_pred_5[s] + beta * discrepancy
        candidates[f"R3_phys_gap_discrep_b{beta:.1f}"] = ("aux_risk_ranking", out_r)
    # R4: Ensemble 80th percentile conservative violation across 7 seeds (ranking score only)
    candidates["R4_C5_7seed_q80"] = (
        "aux_risk_ranking",
        {s: np.quantile(c5_mem_v7[s], 0.80, axis=0) for s in THREE_SPLIT_SEEDS},
    )

    comp_rows = []
    for cname, (ctype, pred_dict) in candidates.items():
        for sp_name, mask_fn in SUBSPACES.items():
            m = mask_fn(x_col)
            evs, rels, r2s = [], [], []
            for s in THREE_SPLIT_SEEDS:
                pv = pred_dict[s][m]
                yt = truth[m]
                ev = evaluate_pool(ids[m], yt, targets["gap"][m], pv, raw_scores=pv)
                rel = top1_reliability_metrics(ids[m], yt, targets["gap"][m], pv)
                r2 = float(1.0 - np.sum((pv - yt) ** 2) / np.sum((yt - yt.mean()) ** 2))
                evs.append(ev)
                rels.append(rel)
                r2s.append(r2)
            row = {
                "candidate": cname,
                "type": ctype,
                "space": sp_name,
                "r2_mean": float(np.mean(r2s)),
                "mae_mean": float(np.mean([e["mae"] for e in evs])),
                "rmse_mean": float(np.mean([e["rmse"] for e in evs])),
                "low_V_mae_mean": float(np.mean([e["low_V_mae"] for e in evs])),
                "screening_mean": float(np.mean([e["screening_score"] for e in evs])),
                "top_25_rate_mean": float(np.mean([e["top_25_overlap_rate"] for e in evs])),
                "top_50_rate_mean": float(np.mean([e["top_50_overlap_rate"] for e in evs])),
                "top_50_lowV_mean": float(np.mean([e["top_50_true_low_v"] for e in evs])),
                "top_50_zg_mean": float(np.mean([e["top_50_true_zero_gap"] for e in evs])),
                "top_50_gt20_mean": float(np.mean([e["top_50_true_V_gt_20"] for e in evs])),
                "top_1_true_V_mean": float(np.mean([r["top_1_true_V"] for r in rels])),
                "top_1_true_V_max": float(np.max([r["top_1_true_V"] for r in rels])),
                "top_5_mean_true_V_mean": float(np.mean([r["top_5_mean_true_V"] for r in rels])),
                "top_5_gt20_sum": int(np.sum([r["top_5_extreme_gt20"] for r in rels])),
                "top_10_mean_true_V_mean": float(np.mean([r["top_10_mean_true_V"] for r in rels])),
            }
            comp_rows.append(row)
            if sp_name == "ALL_02":
                print(
                    f"  {cname:28s} [{ctype[:4]}] | MAE={row['mae_mean']:.4f} LV={row['low_V_mae_mean']:.4f} "
                    f"Scr={row['screening_mean']:.4f} Top1V={row['top_1_true_V_mean']:.3f} (max={row['top_1_true_V_max']:.2f}) "
                    f"Top5Mean={row['top_5_mean_true_V_mean']:.3f} Top5>20={row['top_5_gt20_sum']} Top50>20={row['top_50_gt20_mean']:.2f}"
                )

    with (out_dir / "track1_candidates_02_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)


if __name__ == "__main__":
    main()
