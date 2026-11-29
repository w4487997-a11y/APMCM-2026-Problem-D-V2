"""Stage 2 & 3 V2.2 Formal Model Selection, Uncertainty, Conformal & Dual-Ranking Audit."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import joblib
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from audit.baseline_check import exact_violation
from q1.experiments import official, xy
from q1_v2.evaluation import SUBSPACES, evaluate_pool
from q1_v2.opt_harness import assemble_violation
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest
from v2_1.track1_track2_cache import assemble_from_member_heads, top1_reliability_metrics
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR

MIN_STD_FLOOR = 0.05


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_frozen_artifact_members(artifact, rows: list[dict]):
    """Compute shape (n_seeds, n_rows) member predictions and official mean prediction from a frozen V2SurrogateArtifact."""
    comp = np.array([[r["A"], r["B"], r["X"]] for r in rows], dtype=object)
    elem_table = V22_ROOT / "handoff" / "v2" / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
    x_mat = artifact.transform(comp, element_table_path=elem_table)

    # Multi-seed ensemble artifact (PlanC_C5__bag5)
    assert len(artifact.seeds) == 5, f"Expected 5 seeds, got {artifact.seeds}"

    n_seeds = len(artifact.seeds)
    n_rows = len(rows)
    heads = {
        "p": np.empty((n_seeds, n_rows), dtype=np.float64),
        "gap_pos": np.empty((n_seeds, n_rows), dtype=np.float64),
        "e_form": np.empty((n_seeds, n_rows), dtype=np.float64),
        "vb0": np.empty((n_seeds, n_rows), dtype=np.float64),
        "cb0": np.empty((n_seeds, n_rows), dtype=np.float64),
        "vb1": np.empty((n_seeds, n_rows), dtype=np.float64),
        "cb1": np.empty((n_seeds, n_rows), dtype=np.float64),
    }
    key_map = {
        "positive": "p",
        "gap_positive": "gap_pos",
        "e_form": "e_form",
        "vbm_zero": "vb0",
        "cbm_zero": "cb0",
        "vbm_pos": "vb1",
        "cbm_pos": "cb1",
    }
    for orig_k, short_k in key_map.items():
        ests = artifact.head_estimators[orig_k]
        assert len(ests) == n_seeds
        for si, (sd, est) in enumerate(ests):
            assert sd == artifact.seeds[si]
            if orig_k == "positive":
                heads[short_k][si] = est.predict_proba(x_mat)[:, 1]
            else:
                heads[short_k][si] = est.predict(x_mat)

    official_mean, _, _ = artifact.predict_details(comp, element_table_path=elem_table)
    v_from_heads, _, _ = assemble_from_member_heads(heads, n_seeds)
    assert np.max(np.abs(official_mean - v_from_heads)) < 1e-12

    mem_v = np.empty((n_seeds, n_rows), dtype=np.float64)
    for si in range(n_seeds):
        p = heads["p"][si]
        parts = {
            "positive": p,
            "gap_positive": heads["gap_pos"][si],
            "e_form": heads["e_form"][si],
            "vbm": (1.0 - p) * heads["vb0"][si] + p * heads["vb1"][si],
            "cbm": (1.0 - p) * heads["cb0"][si] + p * heads["cb1"][si],
        }
        mem_v[si] = assemble_violation(parts, mode="standard")[0]
    return official_mean, mem_v, heads


def compute_conformal_metrics_02(truth: np.ndarray, pv: np.ndarray, sig_raw: np.ndarray, folds: np.ndarray):
    """Empirical 02 OOF interval diagnostics, including low-V subgroups."""
    sig = np.maximum(sig_raw, MIN_STD_FLOOR)
    norm_res = np.abs(truth - pv) / sig
    raw_res = np.abs(truth - pv)

    fold_q90_norm, fold_q90_raw = [], []
    va_norm_cov, va_raw_cov, va_norm_w, va_raw_w = [], [], [], []
    # Collect OOF calibrated intervals for subgroup checks
    oof_lo_norm = np.empty_like(truth)
    oof_hi_norm = np.empty_like(truth)
    oof_lo_raw = np.empty_like(truth)
    oof_hi_raw = np.empty_like(truth)

    for f_id in range(1, 6):
        va = folds == f_id
        tr = ~va
        # Linear empirical quantiles of pooled residuals from the other OOF folds.
        # These predictions come from different fits, not one independent calibration split.
        q90_norm = float(np.quantile(norm_res[tr], 0.90))
        q90_raw = float(np.quantile(raw_res[tr], 0.90))
        fold_q90_norm.append(q90_norm)
        fold_q90_raw.append(q90_raw)

        half_n = q90_norm * sig[va]
        oof_lo_norm[va] = np.maximum(0.0, pv[va] - half_n)
        oof_hi_norm[va] = pv[va] + half_n
        oof_lo_raw[va] = np.maximum(0.0, pv[va] - q90_raw)
        oof_hi_raw[va] = pv[va] + q90_raw

        va_norm_cov.append(float(np.mean((truth[va] >= oof_lo_norm[va]) & (truth[va] <= oof_hi_norm[va]))))
        va_raw_cov.append(float(np.mean((truth[va] >= oof_lo_raw[va]) & (truth[va] <= oof_hi_raw[va]))))
        va_norm_w.append(float(np.mean(oof_hi_norm[va] - oof_lo_norm[va])))
        va_raw_w.append(float(np.mean(oof_hi_raw[va] - oof_lo_raw[va])))

    subgroups = {}
    for sname, mask in (
        ("ALL_02", np.ones(len(truth), dtype=bool)),
        ("V_true_lt_5", truth < 5.0),
        ("V_true_ge_5", truth >= 5.0),
        ("V_hat_lt_5", pv < 5.0),
        ("V_hat_lt_1", pv < 1.0),
    ):
        cov_n = float(np.mean((truth[mask] >= oof_lo_norm[mask]) & (truth[mask] <= oof_hi_norm[mask])))
        cov_r = float(np.mean((truth[mask] >= oof_lo_raw[mask]) & (truth[mask] <= oof_hi_raw[mask])))
        w_n = float(np.mean(oof_hi_norm[mask] - oof_lo_norm[mask]))
        w_r = float(np.mean(oof_hi_raw[mask] - oof_lo_raw[mask]))
        subgroups[sname] = {
            "count": int(mask.sum()),
            "normalized_cov": cov_n,
            "normalized_clipped_width": w_n,
            "raw_cov": cov_r,
            "raw_clipped_width": w_r,
        }

    # Unclipped symmetric width recorded too for full transparency
    unclipped_norm_w = float(np.mean(2.0 * np.mean(fold_q90_norm) * sig))
    unclipped_raw_w = float(2.0 * np.mean(fold_q90_raw))
    return {
        "target_coverage": 0.90,
        "q90_norm_mean_5fold": float(np.mean(fold_q90_norm)),
        "q90_raw_mean_5fold": float(np.mean(fold_q90_raw)),
        "q90_norm_full_oof": float(np.quantile(norm_res, 0.90)),
        "q90_raw_full_oof": float(np.quantile(raw_res, 0.90)),
        "marginal_norm_cov": float(np.mean(va_norm_cov)),
        "marginal_norm_unclipped_width": unclipped_norm_w,
        "marginal_raw_cov": float(np.mean(va_raw_cov)),
        "marginal_raw_unclipped_width": unclipped_raw_w,
        "subgroups": subgroups,
    }


def eval_score_on_02_3split(ids, comp_x, targets, truth, pred_by_split):
    """Evaluate a predictor dictionary across 02 3 splits and ALL_02 / Q2_NO2 / Q3_O3_NO2_FO2 subspaces."""
    out = {}
    for sp_name, mask_fn in SUBSPACES.items():
        m = mask_fn(comp_x)
        evs, rels, r2s = [], [], []
        for sd in THREE_SPLIT_SEEDS:
            pv = pred_by_split[sd][m]
            yt = truth[m]
            ev = evaluate_pool(ids[m], yt, targets["gap"][m], pv, raw_scores=pv)
            rel = top1_reliability_metrics(ids[m], yt, targets["gap"][m], pv)
            r2 = float(1.0 - np.sum((pv - yt) ** 2) / np.sum((yt - yt.mean()) ** 2))
            evs.append(ev)
            rels.append(rel)
            r2s.append(r2)
        out[sp_name] = {
            "r2": float(np.mean(r2s)),
            "mae": float(np.mean([e["mae"] for e in evs])),
            "rmse": float(np.mean([e["rmse"] for e in evs])),
            "spearman": float(np.mean([e["spearman"] for e in evs])),
            "low_V_mae": float(np.mean([e["low_V_mae"] for e in evs])),
            "screening_score": float(np.mean([e["screening_score"] for e in evs])),
            "top_25_overlap_rate": float(np.mean([e["top_25_overlap_rate"] for e in evs])),
            "top_50_overlap_rate": float(np.mean([e["top_50_overlap_rate"] for e in evs])),
            "top_50_true_low_v": float(np.mean([e["top_50_true_low_v"] for e in evs])),
            "top_50_true_zero_gap": float(np.mean([e["top_50_true_zero_gap"] for e in evs])),
            "top_50_true_V_gt_20": float(np.mean([e["top_50_true_V_gt_20"] for e in evs])),
            "top_1_true_V_mean": float(np.mean([r["top_1_true_V"] for r in rels])),
            "top_1_true_V_max": float(np.max([r["top_1_true_V"] for r in rels])),
            "top_5_mean_true_V": float(np.mean([r["top_5_mean_true_V"] for r in rels])),
            "top_5_extreme_gt20_sum": int(np.sum([r["top_5_extreme_gt20"] for r in rels])),
        }
    return out


def eval_score_on_03(ids_03, comp_03, targets_03, truth_03, scores: np.ndarray, pos_1449: int):
    """Evaluate a score vector on historical non-independent split 03."""
    x_03 = comp_03[:, 2]
    ord_all = np.lexsort((ids_03, scores))
    rank_1449 = int(np.where(ord_all == pos_1449)[0][0]) + 1
    out = {"id1449_BaAlFO2_rank": rank_1449, "id1449_BaAlFO2_score": float(scores[pos_1449]), "subspaces": {}}
    for sp_name, mask_fn in SUBSPACES.items():
        m = mask_fn(x_03)
        ev = evaluate_pool(ids_03[m], truth_03[m], targets_03["gap"][m], scores[m], raw_scores=scores[m])
        rel = top1_reliability_metrics(ids_03[m], truth_03[m], targets_03["gap"][m], scores[m])
        r2 = float(1.0 - np.sum((scores[m] - truth_03[m]) ** 2) / np.sum((truth_03[m] - truth_03[m].mean()) ** 2))
        out["subspaces"][sp_name] = {
            "r2": r2,
            "mae": ev["mae"],
            "rmse": ev["rmse"],
            "spearman": ev["spearman"],
            "low_V_mae": ev["low_V_mae"],
            "screening_score": ev["screening_score"],
            "top_25_overlap_rate": ev["top_25_overlap_rate"],
            "top_50_overlap_rate": ev["top_50_overlap_rate"],
            "top_50_true_V_gt_20": ev["top_50_true_V_gt_20"],
            "top_1_true_V": rel["top_1_true_V"],
            "top_1_formula": str(comp_03[m][np.lexsort((ids_03[m], scores[m]))[0]]),
            "top_1_id": int(ids_03[m][np.lexsort((ids_03[m], scores[m]))[0]]),
            "top_5_mean_true_V": rel["top_5_mean_true_V"],
            "top_5_extreme_gt20": rel["top_5_extreme_gt20"],
        }
    return out


def load_csv_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    EXP_V22_DIR.mkdir(parents=True, exist_ok=True)
    unc_dir = HANDOFF_FINAL_DIR / "uncertainty"
    eval_dir = HANDOFF_FINAL_DIR / "evaluation"
    unc_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    # 1. Inspect frozen formal artifacts & replay all pools
    q1_art = joblib.load(HANDOFF_V2_DIR / "models" / "q1_v2_final.joblib")
    b2_art = joblib.load(HANDOFF_V2_DIR / "models" / "q1_v2_backup_b2.joblib")
    q23_art = joblib.load(HANDOFF_V2_DIR / "models" / "q23_v2_final.joblib")

    elem_table = HANDOFF_V2_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"

    # Official 03 check with frozen q1_v2_final & q1_v2_backup_b2
    rows_03, _ = official("03", labeled=True)
    comp_03, targets_03, truth_03 = xy(rows_03)
    ids_03 = np.array([int(r["id"]) for r in rows_03], dtype=int)
    pos_1449 = int(np.where(ids_03 == 1449)[0][0])

    q1_v_03, q1_mem_03, _ = extract_frozen_artifact_members(q1_art, rows_03)
    b2_comp_03 = np.array([[r["A"], r["B"], r["X"]] for r in rows_03], dtype=object)
    b2_v_03, _, _ = b2_art.predict_details(b2_comp_03, element_table_path=None)

    q1_std5_03 = q1_mem_03.std(axis=0)
    q1_q80_5_03 = np.quantile(q1_mem_03, 0.80, axis=0)
    q1_ucb1_03 = q1_v_03 + 1.0 * q1_std5_03

    hist_03_eval = {
        "disclosure": "NON_INDEPENDENT_HISTORICAL_03_FROZEN_MODEL",
        "PlanC_C5__bag5_official_V_hat": eval_score_on_03(ids_03, comp_03, targets_03, truth_03, q1_v_03, pos_1449),
        "PlanC_C5__bag5_aux_UCB_Vstd5_a1.00": eval_score_on_03(ids_03, comp_03, targets_03, truth_03, q1_ucb1_03, pos_1449),
        "PlanC_C5__bag5_aux_5seed_q80": eval_score_on_03(ids_03, comp_03, targets_03, truth_03, q1_q80_5_03, pos_1449),
        "PlanB_B2__single_V_hat": eval_score_on_03(ids_03, comp_03, targets_03, truth_03, b2_v_03, pos_1449),
    }

    # 2. Load 02 OOF member cache (read-only from sibling v2.1 or raise clear message)
    rows_02, _ = official("02", labeled=True)
    comp_02, targets_02, truth_02 = xy(rows_02)
    ids_02 = np.array([int(r["id"]) for r in rows_02], dtype=int)
    splits_02, _ = load_three_splits_manifest()

    oof_cache_candidates = [
        V22_ROOT / "experiments" / "v2_1" / "01_top1_reliability" / "oof_member_cache_02.npz",
        V22_ROOT.parent / "apmcmdq1-v2.1" / "experiments" / "v2_1" / "01_top1_reliability" / "oof_member_cache_02.npz",
    ]
    oof_path = next((p for p in oof_cache_candidates if p.exists()), None)
    if oof_path is None:
        raise FileNotFoundError("Missing oof_member_cache_02.npz in v2.2 or sibling v2.1")
    cache = np.load(oof_path, allow_pickle=False)

    head_keys = ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")
    c5_pred_5, c5_mem5, c5_pred_7, c5_mem7, a1_pred_7, nod4_pred_5 = {}, {}, {}, {}, {}, {}
    conf_02_by_split = {}
    risk_diag_02 = {}

    for sd in THREE_SPLIT_SEEDS:
        hc = {hk: cache[f"C5_74d_bag7_mf0.85_s{sd}_{hk}"] for hk in head_keys}
        ha = {hk: cache[f"A1_58d_bag7_mf0.85_s{sd}_{hk}"] for hk in head_keys}
        hn = {hk: cache[f"C_noD4_57d_bag5_s{sd}_{hk}"] for hk in head_keys}

        pv5, _, _ = assemble_from_member_heads(hc, 5)
        pv7, _, _ = assemble_from_member_heads(hc, 7)
        pa7, _, _ = assemble_from_member_heads(ha, 7)
        pn5, _, _ = assemble_from_member_heads(hn, 5)

        mem5 = np.empty((5, len(truth_02)), dtype=np.float64)
        for si in range(5):
            p = hc["p"][si]
            mem5[si] = assemble_violation({
                "positive": p, "gap_positive": hc["gap_pos"][si], "e_form": hc["e_form"][si],
                "vbm": (1.0 - p) * hc["vb0"][si] + p * hc["vb1"][si],
                "cbm": (1.0 - p) * hc["cb0"][si] + p * hc["cb1"][si],
            }, mode="standard")[0]

        mem7 = np.empty((7, len(truth_02)), dtype=np.float64)
        for si in range(7):
            p = hc["p"][si]
            mem7[si] = assemble_violation({
                "positive": p, "gap_positive": hc["gap_pos"][si], "e_form": hc["e_form"][si],
                "vbm": (1.0 - p) * hc["vb0"][si] + p * hc["vb1"][si],
                "cbm": (1.0 - p) * hc["cb0"][si] + p * hc["cb1"][si],
            }, mode="standard")[0]

        c5_pred_5[sd] = pv5
        c5_mem5[sd] = mem5
        c5_pred_7[sd] = pv7
        c5_mem7[sd] = mem7
        a1_pred_7[sd] = pa7
        nod4_pred_5[sd] = pn5

        vstd5 = mem5.std(axis=0)
        conf_02_by_split[str(sd)] = compute_conformal_metrics_02(truth_02, pv5, vstd5, splits_02[sd])

        abs_err = np.abs(pv5 - truth_02)
        low_pred = pv5 < 5.0
        y_bad5 = (truth_02 > 5.0).astype(int)
        risk_diag_02[str(sd)] = {
            "v_std_5seed_spearman_all": float(spearmanr(vstd5, abs_err).statistic),
            "v_std_5seed_spearman_Vhat_lt_5": float(spearmanr(vstd5[low_pred], abs_err[low_pred]).statistic),
            "v_std_5seed_auroc_Vgt5_given_Vhat_lt5": float(roc_auc_score(y_bad5[low_pred], vstd5[low_pred])),
            "low_pred_n": int(low_pred.sum()),
            "low_pred_Vgt5_n": int(y_bad5[low_pred].sum()),
        }

    # Summarize 02 conformal across 3 splits
    q90_norm_cal = float(np.mean([conf_02_by_split[str(sd)]["q90_norm_full_oof"] for sd in THREE_SPLIT_SEEDS]))
    q90_norm_5fold_mean = float(np.mean([conf_02_by_split[str(sd)]["q90_norm_mean_5fold"] for sd in THREE_SPLIT_SEEDS]))
    q90_raw_5fold_mean = float(np.mean([conf_02_by_split[str(sd)]["q90_raw_mean_5fold"] for sd in THREE_SPLIT_SEEDS]))

    conformal_summary = {
        "model": "PlanC_C5__bag5 (frozen 5-seed ensemble std floor=0.05)",
        "oof_source": oof_path.name,
        "target_coverage": 0.90,
        "q90_norm_3split_mean_of_5fold_means": q90_norm_5fold_mean,
        "q90_norm_3split_mean_full_oof": q90_norm_cal,
        "q90_raw_3split_mean_of_5fold_means": q90_raw_5fold_mean,
        "marginal_3split_mean": {
            "normalized_cov": float(np.mean([conf_02_by_split[str(sd)]["marginal_norm_cov"] for sd in THREE_SPLIT_SEEDS])),
            "normalized_unclipped_width": float(np.mean([conf_02_by_split[str(sd)]["marginal_norm_unclipped_width"] for sd in THREE_SPLIT_SEEDS])),
            "raw_cov": float(np.mean([conf_02_by_split[str(sd)]["marginal_raw_cov"] for sd in THREE_SPLIT_SEEDS])),
            "raw_unclipped_width": float(np.mean([conf_02_by_split[str(sd)]["marginal_raw_unclipped_width"] for sd in THREE_SPLIT_SEEDS])),
        },
        "subgroup_3split_mean": {
            sg: {
                "count_mean": float(np.mean([conf_02_by_split[str(sd)]["subgroups"][sg]["count"] for sd in THREE_SPLIT_SEEDS])),
                "normalized_cov": float(np.mean([conf_02_by_split[str(sd)]["subgroups"][sg]["normalized_cov"] for sd in THREE_SPLIT_SEEDS])),
                "normalized_clipped_width": float(np.mean([conf_02_by_split[str(sd)]["subgroups"][sg]["normalized_clipped_width"] for sd in THREE_SPLIT_SEEDS])),
                "raw_cov": float(np.mean([conf_02_by_split[str(sd)]["subgroups"][sg]["raw_cov"] for sd in THREE_SPLIT_SEEDS])),
                "raw_clipped_width": float(np.mean([conf_02_by_split[str(sd)]["subgroups"][sg]["raw_clipped_width"] for sd in THREE_SPLIT_SEEDS])),
            }
            for sg in ("ALL_02", "V_true_lt_5", "V_true_ge_5", "V_hat_lt_5", "V_hat_lt_1")
        },
        "by_split": conf_02_by_split,
        "risk_signal_02_by_split": risk_diag_02,
        "statistical_note": (
            "These are empirical OOF coverage and width measurements on 02. Each held fold uses linear "
            "90th percentiles of pooled residuals from the other OOF folds, whose predictions come from "
            "different fitted models. The 90% target gives no independent split-conformal coverage guarantee "
            "or subgroup guarantee. The unlabeled pool intervals are auxiliary diagnostics. "
            "The separate group-disjoint fit/cal/eval experiment is in independent_conformal_audit.json."
        ),
    }
    (unc_dir / "conformal_02_validation.json").write_text(json.dumps(conformal_summary, indent=2), encoding="utf-8")

    # 3. 02 3-split evaluations for model family & frozen 5-seed auxiliary rankings
    cv_02_models = {
        "PlanC_C5__bag5_V2_formal": eval_score_on_02_3split(ids_02, comp_02[:, 2], targets_02, truth_02, c5_pred_5),
        "V21_C5_bag7": eval_score_on_02_3split(ids_02, comp_02[:, 2], targets_02, truth_02, c5_pred_7),
        "V21_A1_58d_bag7": eval_score_on_02_3split(ids_02, comp_02[:, 2], targets_02, truth_02, a1_pred_7),
        "C_noD4_57d_bag5": eval_score_on_02_3split(ids_02, comp_02[:, 2], targets_02, truth_02, nod4_pred_5),
        "aux_UCB_Vstd5_a1.00": eval_score_on_02_3split(
            ids_02, comp_02[:, 2], targets_02, truth_02, {sd: c5_pred_5[sd] + 1.0 * c5_mem5[sd].std(axis=0) for sd in THREE_SPLIT_SEEDS}
        ),
        "aux_C5_5seed_q80": eval_score_on_02_3split(
            ids_02, comp_02[:, 2], targets_02, truth_02, {sd: np.quantile(c5_mem5[sd], 0.80, axis=0) for sd in THREE_SPLIT_SEEDS}
        ),
        "aux_C5_7seed_q80": eval_score_on_02_3split(
            ids_02, comp_02[:, 2], targets_02, truth_02, {sd: np.quantile(c5_mem7[sd], 0.80, axis=0) for sd in THREE_SPLIT_SEEDS}
        ),
    }

    # 4. Generate dual-ranking & uncertainty CSVs on ALL 5 official unlabeled pools from FROZEN artifacts
    # Preserve the frozen 04 CSV scope label as a legacy identifier for the OOF diagnostic.
    pool_specs = [
        ("04", "q1_holdout_predictions.csv", q1_art, "CALIBRATED_02_OOF_NORM_SPLIT_CONFORMAL", "q1_04_uncertainty_and_risk.csv"),
        ("07", "q2_pool_predictions.csv", q23_art, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN", "q2_07_uncertainty_and_risk.csv"),
        ("11", "q2_blind_predictions.csv", q23_art, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN", "q2_11_uncertainty_and_risk.csv"),
        ("08", "q3_pool_predictions.csv", q23_art, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN", "q3_08_uncertainty_and_risk.csv"),
        ("12", "q3_blind_predictions.csv", q23_art, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN", "q3_12_uncertainty_and_risk.csv"),
    ]
    unlabeled_summary = {}
    for pcode, v2_csv_name, art, cal_scope, out_csv_name in pool_specs:
        raw_rows, _ = official(pcode, labeled=False)
        v2_rows = load_csv_rows(HANDOFF_V2_DIR / v2_csv_name)
        assert len(raw_rows) == len(v2_rows)

        pred_v, mem_v, _ = extract_frozen_artifact_members(art, raw_rows)
        v2_v = np.array([float(r["V_hat"]) for r in v2_rows], dtype=np.float64)
        replay_max_diff = float(np.max(np.abs(pred_v - v2_v)))
        assert replay_max_diff < 1e-12, f"Replay diff on {pcode}: {replay_max_diff}"

        ids_p = np.array([int(r["id"]) for r in raw_rows], dtype=int)
        vstd5 = mem_v.std(axis=0)
        vrange5 = mem_v.max(axis=0) - mem_v.min(axis=0)
        vq80 = np.quantile(mem_v, 0.80, axis=0)
        vmax5 = mem_v.max(axis=0)
        vucb = pred_v + 1.0 * vstd5

        sig = np.maximum(vstd5, MIN_STD_FLOOR)
        half_w = q90_norm_5fold_mean * sig
        lo90 = np.maximum(0.0, pred_v - half_w)
        hi90 = pred_v + half_w

        def compute_ranks(vals: np.ndarray) -> np.ndarray:
            order = np.lexsort((ids_p, vals))
            ranks = np.empty_like(order)
            ranks[order] = np.arange(1, len(vals) + 1)
            return ranks

        rank_vhat = compute_ranks(pred_v)
        rank_ucb = compute_ranks(vucb)
        rank_q80 = compute_ranks(vq80)

        out_rows = []
        for idx, r in enumerate(raw_rows):
            out_rows.append({
                "id": int(r["id"]),
                "formula": r["formula"],
                "A": r["A"],
                "B": r["B"],
                "X": r["X"],
                "pool": pcode,
                "V_hat": f"{pred_v[idx]:.15g}",
                "official_v_hat_rank": int(rank_vhat[idx]),
                "v_std_5": f"{vstd5[idx]:.15g}",
                "v_range_5": f"{vrange5[idx]:.15g}",
                "v_q80_5": f"{vq80[idx]:.15g}",
                "v_max_5": f"{vmax5[idx]:.15g}",
                "aux_ucb_vstd5_a1": f"{vucb[idx]:.15g}",
                "aux_ucb_rank": int(rank_ucb[idx]),
                "aux_q80_5_rank": int(rank_q80[idx]),
                "conformal_90_lower": f"{lo90[idx]:.15g}",
                "conformal_90_upper": f"{hi90[idx]:.15g}",
                "conformal_90_width": f"{(hi90[idx] - lo90[idx]):.15g}",
                "calibration_scope": cal_scope,
            })
        out_path = unc_dir / out_csv_name
        with out_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            w.writeheader()
            w.writerows(out_rows)

        top25_v = set(ids_p[rank_vhat <= 25].tolist())
        top25_u = set(ids_p[rank_ucb <= 25].tolist())
        top25_q = set(ids_p[rank_q80 <= 25].tolist())
        pos_13153 = int(np.where(ids_p == 13153)[0][0])

        unlabeled_summary[pcode] = {
            "rows": int(len(raw_rows)),
            "replay_max_abs_diff": replay_max_diff,
            "v_hat_top1_id": int(ids_p[rank_vhat == 1][0]),
            "v_hat_top1_formula": str(raw_rows[int(np.where(rank_vhat == 1)[0][0])]["formula"]),
            "v_hat_top1_score": float(pred_v[pos_13153]),
            "id13153_v_std_5": float(vstd5[pos_13153]),
            "id13153_v_q80_5": float(vq80[pos_13153]),
            "id13153_aux_ucb_score": float(vucb[pos_13153]),
            "id13153_rank_v_hat": int(rank_vhat[pos_13153]),
            "id13153_rank_aux_ucb": int(rank_ucb[pos_13153]),
            "id13153_rank_aux_q80_5": int(rank_q80[pos_13153]),
            "id13153_conformal_90": [float(lo90[pos_13153]), float(hi90[pos_13153])],
            "aux_ucb_top1_id": int(ids_p[rank_ucb == 1][0]),
            "aux_q80_5_top1_id": int(ids_p[rank_q80 == 1][0]),
            "top25_overlap_ucb_vs_vhat": len(top25_v & top25_u) / 25.0,
            "top25_overlap_q80_5_vs_vhat": len(top25_v & top25_q) / 25.0,
            "mean_v_std_5": float(np.mean(vstd5)),
            "mean_conformal_90_clipped_width": float(np.mean(hi90 - lo90)),
            "calibration_scope": cal_scope,
            "top5_by_v_hat": [
                {
                    "rank": int(rank_vhat[idx]),
                    "id": int(ids_p[idx]),
                    "formula": raw_rows[idx]["formula"],
                    "V_hat": float(pred_v[idx]),
                    "v_std_5": float(vstd5[idx]),
                    "v_q80_5": float(vq80[idx]),
                    "aux_ucb_rank": int(rank_ucb[idx]),
                    "conformal_90": [float(lo90[idx]), float(hi90[idx])],
                }
                for idx in np.lexsort((ids_p, pred_v))[:5]
            ],
        }

    # Check Backup B2 replay on 04
    raw_04, _ = official("04", labeled=False)
    v2_b2_04 = load_csv_rows(HANDOFF_V2_DIR / "q1_holdout_predictions_b2_backup.csv")
    b2_04, _, _ = b2_art.predict_details(np.array([[r["A"], r["B"], r["X"]] for r in raw_04], dtype=object), element_table_path=None)
    b2_replay_diff = float(np.max(np.abs(b2_04 - np.array([float(r["V_hat"]) for r in v2_b2_04]))))

    evidence = {
        "decision": {
            "primary_model": "PlanC_C5__bag5",
            "primary_q1_artifact": "handoff/v2/models/q1_v2_final.joblib",
            "primary_q23_artifact": "handoff/v2/models/q23_v2_final.joblib",
            "backup_q1_artifact": "handoff/v2/models/q1_v2_backup_b2.joblib",
            "rejected_for_primary_replacement": ["V21_C5_gap_deep_leaf3", "ExtraTrees", "M2_regime_mix", "R3_phys_gap_discrep", "V21_A1_58d_bag7 (kept as controlled redundancy finding)", "V21_C5_bag7"],
            "rationale_summary": (
                "V2 PlanC_C5__bag5 differs by <= 0.0016 eV MAE on 02 3-split CV vs 7-seed/58d variants, "
                "and uniquely preserves 100% continuity with executed SPQC hardware Q2 (07/11) and Q3 (08/12) "
                "Ising matrices. V2.1 contributes the strictly separated companion uncertainty/conformal/dual-ranking "
                "protocol evaluated directly on frozen 5-seed PlanC_C5__bag5."
            ),
        },
        "artifact_hashes": {
            "q1_v2_final.joblib": sha256_file(HANDOFF_V2_DIR / "models" / "q1_v2_final.joblib"),
            "q1_v2_backup_b2.joblib": sha256_file(HANDOFF_V2_DIR / "models" / "q1_v2_backup_b2.joblib"),
            "q23_v2_final.joblib": sha256_file(HANDOFF_V2_DIR / "models" / "q23_v2_final.joblib"),
            "b2_04_replay_max_abs_diff": b2_replay_diff,
        },
        "cv_02_3split_comparison": cv_02_models,
        "historical_03_frozen_evaluation": hist_03_eval,
        "conformal_02_summary": {k: v for k, v in conformal_summary.items() if k != "by_split"},
        "unlabeled_pools_frozen_audit": unlabeled_summary,
    }
    (EXP_V22_DIR / "formal_model_selection_evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    (eval_dir / "formal_model_selection_evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")

    print("=== MODEL & UNCERTAINTY AUDIT COMPLETE ===")
    print(f"02 3-split C5__bag5 ALL_02: MAE={cv_02_models['PlanC_C5__bag5_V2_formal']['ALL_02']['mae']:.4f}, Scr={cv_02_models['PlanC_C5__bag5_V2_formal']['ALL_02']['screening_score']:.4f}")
    print(f"02 3-split A1_58d_bag7 ALL_02: MAE={cv_02_models['V21_A1_58d_bag7']['ALL_02']['mae']:.4f}, Scr={cv_02_models['V21_A1_58d_bag7']['ALL_02']['screening_score']:.4f}")
    print(f"02 empirical OOF diagnostic (5-seed C5): norm_cov={conformal_summary['marginal_3split_mean']['normalized_cov']:.4f} (dimensionless w={conformal_summary['marginal_3split_mean']['normalized_unclipped_width']:.2f}), V_true<5 norm_cov={conformal_summary['subgroup_3split_mean']['V_true_lt_5']['normalized_cov']:.4f}, V_hat<5 norm_cov={conformal_summary['subgroup_3split_mean']['V_hat_lt_5']['normalized_cov']:.4f}")
    print(f"03 Frozen q1_v2_final: official V_hat Top1V={hist_03_eval['PlanC_C5__bag5_official_V_hat']['subspaces']['ALL_02']['top_1_true_V']:.4f} (1449_rank={hist_03_eval['PlanC_C5__bag5_official_V_hat']['id1449_BaAlFO2_rank']}) | aux_UCB_a1 Top1V={hist_03_eval['PlanC_C5__bag5_aux_UCB_Vstd5_a1.00']['subspaces']['ALL_02']['top_1_true_V']:.4f} (1449_rank={hist_03_eval['PlanC_C5__bag5_aux_UCB_Vstd5_a1.00']['id1449_BaAlFO2_rank']}) | aux_5seed_q80 Top1V={hist_03_eval['PlanC_C5__bag5_aux_5seed_q80']['subspaces']['ALL_02']['top_1_true_V']:.4f} (1449_rank={hist_03_eval['PlanC_C5__bag5_aux_5seed_q80']['id1449_BaAlFO2_rank']})")
    for p, info in unlabeled_summary.items():
        print(f"Pool {p}: diff={info['replay_max_abs_diff']:.1e} | Vhat#1={info['v_hat_top1_id']} | UCB#1={info['aux_ucb_top1_id']} (rank13153={info['id13153_rank_aux_ucb']}) | q80_5#1={info['aux_q80_5_top1_id']} (rank13153={info['id13153_rank_aux_q80_5']}) | conf90(13153)=[{info['id13153_conformal_90'][0]:.3f},{info['id13153_conformal_90'][1]:.3f}]")


if __name__ == "__main__":
    main()
