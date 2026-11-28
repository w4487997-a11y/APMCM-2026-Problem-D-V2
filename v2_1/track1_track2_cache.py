"""Parallel (16-worker zero-IPC-bloat) deterministic 02 3-split OOF cache & controlled Track 2 feature/ensemble runner."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q1.experiments import official, xy
from q1_v2.evaluation import (
    SUBSPACES,
    evaluate_pool,
    fold_scale_diagnostics,
    paired_cluster_bootstrap,
)
from q1_v2.features import PROPERTY_COLUMNS, anion_stoich_stats, load_verified_element_table
from q1_v2.features_v2_06 import build_p09_valence_matrix, build_stoich_formula_matrix, load_extended_element_table
from q1_v2.opt_harness import (
    ab_pair_keys,
    assemble_violation,
    calibration_diagnostics,
    make_hgb_classifier,
    make_hgb_regressor,
)
from q1_v2.run_v2_06_combo import CLF_LEAF5, GAP_LEAF10, LEAF5_PARAMS
from q1_v2.splits import THREE_SPLIT_SEEDS, load_three_splits_manifest
from v2_1 import V21_TRACK1_DIR, V21_TRACK2_DIR

SEEDS_10 = (42, 1729, 31415, 2026, 777, 101, 202, 303, 404, 505)
SEEDS_7 = SEEDS_10[:7]

_WORKER_STATE = {}


def build_custom_phys_matrix(comp: np.ndarray, prop_ids: tuple[str, ...], table: dict) -> tuple[np.ndarray, list[str]]:
    if not prop_ids:
        return np.empty((len(comp), 0), dtype=np.float64), []
    cols = []
    for pid in prop_ids:
        cols.extend(PROPERTY_COLUMNS[pid])
    ab_lut = {sym: np.array([table[sym][c] for c in cols], dtype=np.float64) for sym in table}
    x_lut = anion_stoich_stats(table, cols)
    n = len(comp)
    d = len(cols)
    out = np.empty((n, 4 * d), dtype=np.float64)
    for idx in range(n):
        a_sym, b_sym, x_sym = comp[idx, 0], comp[idx, 1], comp[idx, 2]
        out[idx, :d] = ab_lut[a_sym]
        out[idx, d : 2 * d] = ab_lut[b_sym]
        out[idx, 2 * d :] = x_lut[x_sym]
    names = (
        [f"A_{c}" for c in cols]
        + [f"B_{c}" for c in cols]
        + [item for c in cols for item in (f"X_{c}_mean", f"X_{c}_pop_std")]
    )
    return out, names


def build_design_matrix(comp: np.ndarray, prop_ids: tuple[str, ...], use_stoich: bool, use_valence: bool):
    table = load_verified_element_table()
    ext_table = load_extended_element_table()
    phys, phys_names = build_custom_phys_matrix(comp, prop_ids, table)
    blocks = []
    names = []
    if phys.shape[1] > 0:
        blocks.append(phys)
        names.extend(phys_names)
    if use_stoich:
        blocks.append(build_stoich_formula_matrix(comp))
        names.extend(["is_homonuclear_ab", "anion_count_F", "anion_count_N", "anion_count_O", "anion_count_S", "anion_species_count"])
    if use_valence:
        blocks.append(build_p09_valence_matrix(comp, ext_table))
        names.extend([
            "A_val_active_excl_d10", "B_val_active_excl_d10", "A_val_incl_d10", "B_val_incl_d10",
            "A_val_chem", "B_val_chem", "AB_val_active_sum", "AB_val_incl_sum", "AB_val_chem_sum",
            "charge_balance_active", "abs_charge_balance_active", "charge_balance_chem", "abs_charge_balance_chem",
            "cell_total_electrons_incl_d10", "cell_electron_parity", "AB_outer_d_sum", "AB_inner_4f_sum",
        ])
    cont = np.hstack(blocks) if blocks else np.empty((len(comp), 0), dtype=np.float64)
    return cont, names


def _worker_init():
    os.environ["LOKY_MAX_CPU_COUNT"] = "1"
    rows, _ = official("02", labeled=True)
    splits, _ = load_three_splits_manifest()
    comp, targets, _ = xy(rows)
    prop_c = ("P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09")
    cont_c, names_c = build_design_matrix(comp, prop_c, True, True)
    _WORKER_STATE["comp"] = comp
    _WORKER_STATE["targets"] = targets
    _WORKER_STATE["splits"] = splits
    _WORKER_STATE["cont_c"] = cont_c
    _WORKER_STATE["name_to_idx"] = {n: i for i, n in enumerate(names_c)}


def _fit_single_seed_fold(task):
    """Run one (spec_name, split_seed, fold, seed_idx, seed) fitting task."""
    spec_name, col_idx, split_seed, fold, seed_idx, seed, max_features, gap_base_only = task
    comp = _WORKER_STATE["comp"]
    targets = _WORKER_STATE["targets"]
    folds = _WORKER_STATE["splits"][split_seed]
    held = folds == fold
    fit = ~held
    fit_idx = np.flatnonzero(fit)
    held_idx = np.flatnonzero(held)
    cont_mat = _WORKER_STATE["cont_c"][:, col_idx] if col_idx else np.empty((len(comp), 0), dtype=np.float64)

    with threadpool_limits(limits=1):
        t0 = perf_counter()
        enc = OrdinalEncoder(handle_unknown="error")
        c_fit = enc.fit_transform(comp[fit_idx]).astype(np.float64)
        c_held = enc.transform(comp[held_idx]).astype(np.float64)
        if cont_mat.shape[1] > 0:
            x_fit = np.hstack([c_fit, cont_mat[fit_idx]])
            x_held = np.hstack([c_held, cont_mat[held_idx]])
        else:
            x_fit, x_held = c_fit, c_held
        cat_mask = tuple([True, True, True] + [False] * (x_fit.shape[1] - 3))
        mf_kw = {} if float(max_features) == 1.0 else {"max_features": float(max_features)}

        pos_fit = targets["gap"][fit_idx] > 0.0
        zero_fit = ~pos_fit
        gap_params = {} if gap_base_only else dict(GAP_LEAF10)

        clf = make_hgb_classifier(cat_mask=cat_mask, seed=seed, **CLF_LEAF5, **mf_kw)
        clf.fit(x_fit, pos_fit)
        p_out = clf.predict_proba(x_held)[:, 1]

        m_gap = make_hgb_regressor(cat_mask=cat_mask, seed=seed, **gap_params, **mf_kw)
        m_gap.fit(x_fit[pos_fit], targets["gap"][fit_idx][pos_fit])
        gap_out = m_gap.predict(x_held)

        m_ef = make_hgb_regressor(cat_mask=cat_mask, seed=seed, **LEAF5_PARAMS, **mf_kw)
        m_ef.fit(x_fit, targets["e_form"][fit_idx])
        ef_out = m_ef.predict(x_held)

        m_vb0 = make_hgb_regressor(cat_mask=cat_mask, seed=seed, **mf_kw)
        m_vb0.fit(x_fit[zero_fit], targets["vbm"][fit_idx][zero_fit])
        vb0_out = m_vb0.predict(x_held)

        m_cb0 = make_hgb_regressor(cat_mask=cat_mask, seed=seed, **mf_kw)
        m_cb0.fit(x_fit[zero_fit], targets["cbm"][fit_idx][zero_fit])
        cb0_out = m_cb0.predict(x_held)

        m_vb1 = make_hgb_regressor(cat_mask=cat_mask, seed=seed, **LEAF5_PARAMS, **mf_kw)
        m_vb1.fit(x_fit[pos_fit], targets["vbm"][fit_idx][pos_fit])
        vb1_out = m_vb1.predict(x_held)

        m_cb1 = make_hgb_regressor(cat_mask=cat_mask, seed=seed, **LEAF5_PARAMS, **mf_kw)
        m_cb1.fit(x_fit[pos_fit], targets["cbm"][fit_idx][pos_fit])
        cb1_out = m_cb1.predict(x_held)

        elapsed = perf_counter() - t0

    heads = {
        "p": p_out, "gap_pos": gap_out, "e_form": ef_out,
        "vb0": vb0_out, "cb0": cb0_out, "vb1": vb1_out, "cb1": cb1_out,
    }
    return spec_name, split_seed, seed_idx, held_idx, heads, elapsed


def assemble_from_member_heads(heads_dict: dict, k_seeds: int | None = None):
    sl = slice(None) if k_seeds is None else slice(0, k_seeds)
    p = heads_dict["p"][sl].mean(axis=0)
    gpos = heads_dict["gap_pos"][sl].mean(axis=0)
    ef = heads_dict["e_form"][sl].mean(axis=0)
    vb0 = heads_dict["vb0"][sl].mean(axis=0)
    cb0 = heads_dict["cb0"][sl].mean(axis=0)
    vb1 = heads_dict["vb1"][sl].mean(axis=0)
    cb1 = heads_dict["cb1"][sl].mean(axis=0)
    vbm = (1.0 - p) * vb0 + p * vb1
    cbm = (1.0 - p) * cb0 + p * cb1
    parts = {
        "positive": p, "gap_positive": gpos, "e_form": ef,
        "vbm": vbm, "cbm": cbm, "vbm_pos": vb1, "cbm_pos": cb1, "vbm_zero": vb0, "cbm_zero": cb0,
    }
    pred, raw = assemble_violation(parts, mode="standard")
    return pred, raw, parts


def top1_reliability_metrics(ids, truth, gap, scores):
    ordered = np.lexsort((ids, scores))
    true_min = float(truth.min())
    top1_idx = int(ordered[0])
    top1_v = float(truth[top1_idx])
    top5, top10, top25, top50 = ordered[:5], ordered[:10], ordered[:25], ordered[:50]
    return {
        "top_1_true_V": top1_v,
        "top_1_regret_vs_true_min": top1_v - true_min,
        "top_1_is_low_V": int(top1_v < 5.0),
        "top_1_is_zero_gap": int(gap[top1_idx] == 0.0),
        "top_1_is_extreme_gt20": int(top1_v > 20.0),
        "top_5_min_true_V": float(truth[top5].min()),
        "top_5_mean_true_V": float(truth[top5].mean()),
        "top_5_max_true_V": float(truth[top5].max()),
        "top_5_extreme_gt20": int((truth[top5] > 20.0).sum()),
        "top_5_zero_gap": int((gap[top5] == 0.0).sum()),
        "top_10_mean_true_V": float(truth[top10].mean()),
        "top_25_mean_true_V": float(truth[top25].mean()),
        "top_50_mean_true_V": float(truth[top50].mean()),
    }


def eval_variant(name, n_features, bag_k, mf, preds_by_split, parts_by_split, ids, truth, targets, x_col, splits, fit_sec):
    out_rows, sub_rows = [], []
    from sklearn.metrics import average_precision_score, roc_auc_score
    for s_seed in THREE_SPLIT_SEEDS:
        pred = preds_by_split[s_seed]
        parts = parts_by_split[s_seed]
        _, drift_sum = fold_scale_diagnostics(splits[s_seed], truth, pred)
        for sp_name, mask_fn in SUBSPACES.items():
            m = mask_fn(x_col)
            ev = evaluate_pool(ids[m], truth[m], targets["gap"][m], pred[m], raw_scores=pred[m])
            y_m, p_m = truth[m], pred[m]
            r2 = float(1.0 - np.sum((p_m - y_m) ** 2) / np.sum((y_m - y_m.mean()) ** 2))
            rel = top1_reliability_metrics(ids[m], truth[m], targets["gap"][m], pred[m])
            out_rows.append({
                "variant": name, "n_features": n_features, "bag_seeds": bag_k, "max_features": mf,
                "group_seed": s_seed, "space": sp_name, "r2": r2, "fit_seconds_per_split": fit_sec / 3.0,
                "fold_pred_min_sd": drift_sum["fold_pred_min_sd"], **ev, **rel,
            })
            if sp_name == "ALL_02":
                pos_mask = targets["gap"] > 0.0
                low_v = truth < 5.0
                for sub_k in ("e_form", "vbm", "cbm"):
                    yy, pp = targets[sub_k], parts[sub_k]
                    sub_r2 = float(1.0 - np.sum((pp - yy) ** 2) / np.sum((yy - yy.mean()) ** 2))
                    sub_rows.append({
                        "variant": name, "group_seed": s_seed, "head": sub_k,
                        "mae_or_ap": float(np.abs(pp - yy).mean()), "rmse_or_auc": float(np.sqrt(np.mean((pp - yy) ** 2))),
                        "r2_or_logloss": sub_r2, "low_v_mae_or_ece": float(np.abs(pp - yy)[low_v].mean()),
                    })
                yg = targets["gap"][pos_mask]
                pg = np.maximum(parts["gap_positive"][pos_mask], 0.0)
                sub_rows.append({
                    "variant": name, "group_seed": s_seed, "head": "gap_positive",
                    "mae_or_ap": float(np.abs(pg - yg).mean()), "rmse_or_auc": float(np.sqrt(np.mean((pg - yg) ** 2))),
                    "r2_or_logloss": float(1.0 - np.sum((pg - yg) ** 2) / np.sum((yg - yg.mean()) ** 2)),
                    "low_v_mae_or_ece": float(np.abs(pg - yg)[low_v[pos_mask]].mean()),
                })
                cal = calibration_diagnostics(pos_mask, parts["positive"])
                sub_rows.append({
                    "variant": name, "group_seed": s_seed, "head": "positive_clf",
                    "mae_or_ap": float(average_precision_score(pos_mask, parts["positive"])),
                    "rmse_or_auc": float(roc_auc_score(pos_mask, parts["positive"])),
                    "r2_or_logloss": cal["log_loss"], "low_v_mae_or_ece": cal["ece_10bin"],
                })
    return out_rows, sub_rows


def run_all(workers: int = 16, skip_fit_if_cached: bool = True):
    V21_TRACK1_DIR.mkdir(parents=True, exist_ok=True)
    V21_TRACK2_DIR.mkdir(parents=True, exist_ok=True)

    train_rows, _ = official("02", labeled=True)
    splits, _ = load_three_splits_manifest()
    comp, targets, truth = xy(train_rows)
    ids = np.array([int(r["id"]) for r in train_rows])
    x_col = comp[:, 2]
    n_rows = len(ids)

    PROP_A = ("P03", "P05", "P06", "P07", "P09")
    PROP_C = ("P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09")
    _, names_c = build_design_matrix(comp[:2], PROP_C, True, True)
    name_to_idx = {n: i for i, n in enumerate(names_c)}

    specs = [
        ("A1_58d_bag7_mf0.85", PROP_A, True, True, SEEDS_7, 0.85, False),
        ("C5_74d_bag7_mf0.85", PROP_C, True, True, SEEDS_7, 0.85, False),
        ("A1_58d_bag5_mf1.00", PROP_A, True, True, SEEDS_7[:5], 1.0, False),
        ("C5_74d_bag5_mf1.00", PROP_C, True, True, SEEDS_7[:5], 1.0, False),
        # Individual property groups added to A1 (single mf=1.0) + key bag5 controls
        ("A1_plus_P01_62d_single", PROP_A + ("P01",), True, True, SEEDS_7[:1], 1.0, False),
        ("A1_plus_P02_62d_single", PROP_A + ("P02",), True, True, SEEDS_7[:1], 1.0, False),
        ("A1_plus_P04_62d_single", PROP_A + ("P04",), True, True, SEEDS_7[:1], 1.0, False),
        ("A1_plus_P08_62d_single", PROP_A + ("P08",), True, True, SEEDS_7[:1], 1.0, False),
        ("A1_plus_P01_P08_66d_single", PROP_A + ("P01", "P08"), True, True, SEEDS_7[:1], 1.0, False),
        ("C_noD4_57d_single", PROP_C, True, False, SEEDS_7[:1], 1.0, False),
        ("A1_plus_P08_62d_bag5", PROP_A + ("P08",), True, True, SEEDS_7[:5], 0.85, False),
        ("A1_plus_P01_P08_66d_bag5", PROP_A + ("P01", "P08"), True, True, SEEDS_7[:5], 0.85, False),
        ("C_noD4_57d_bag5", PROP_C, True, False, SEEDS_7[:5], 0.85, False),
        ("PlanB_B2_3d_single", (), False, False, SEEDS_7[:1], 1.0, True),
    ]

    cache_path = V21_TRACK1_DIR / "oof_member_cache_02.npz"
    meta_path = V21_TRACK1_DIR / "oof_member_cache_meta.json"

    if skip_fit_if_cached and cache_path.exists() and meta_path.exists():
        print("Loading existing member cache from", cache_path)
        npz = np.load(cache_path, allow_pickle=False)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        spec_results = {
            k_spec: {
                "n_features": info["n_features"],
                "fit_sec": info["fit_sec"],
                "by_split": {
                    int(s): {hk: npz[f"{k_spec}_s{s}_{hk}"] for hk in ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")}
                    for s in THREE_SPLIT_SEEDS
                },
            }
            for k_spec, info in meta["specs"].items()
        }
    else:
        tasks = []
        spec_meta = {}
        for spec_name, prop_ids, use_stoich, use_val, seeds, mf, gap_base in specs:
            _, fnames = build_design_matrix(comp[:2], prop_ids, use_stoich, use_val)
            col_idx = tuple(name_to_idx[n] for n in fnames)
            spec_meta[spec_name] = {
                "n_features": 3 + len(col_idx),
                "prop_ids": list(prop_ids),
                "use_stoich": use_stoich,
                "use_val": use_val,
                "seeds": list(seeds),
                "max_features": mf,
                "gap_base_only": gap_base,
                "feature_names": ["cat_A", "cat_B", "cat_X"] + fnames,
            }
            for s_seed in THREE_SPLIT_SEEDS:
                for fold in range(1, 6):
                    for si, seed in enumerate(seeds):
                        tasks.append((spec_name, col_idx, s_seed, fold, si, seed, mf, gap_base))

        spec_results = {
            sn: {
                "n_features": spec_meta[sn]["n_features"],
                "fit_sec": 0.0,
                "by_split": {
                    s_seed: {
                        hk: np.empty((len(seeds), n_rows), dtype=np.float64)
                        for hk in ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")
                    }
                    for s_seed in THREE_SPLIT_SEEDS
                },
            }
            for sn, _, _, _, seeds, _, _ in specs
        }

        print(f"Dispatching {len(tasks)} seed-fold tasks across {workers} workers...", flush=True)
        t_all0 = perf_counter()
        done_cnt = 0
        with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init) as ex:
            futs = [ex.submit(_fit_single_seed_fold, t) for t in tasks]
            for fut in as_completed(futs):
                sn, s_seed, si, held_idx, heads, elapsed = fut.result()
                spec_results[sn]["fit_sec"] += elapsed
                for hk, arr in heads.items():
                    spec_results[sn]["by_split"][s_seed][hk][si, held_idx] = arr
                done_cnt += 1
                if done_cnt % 50 == 0 or done_cnt == len(tasks):
                    print(f"  Completed {done_cnt}/{len(tasks)} tasks in {perf_counter() - t_all0:.1f}s", flush=True)

        save_dict = {}
        for sn, sr in spec_results.items():
            spec_meta[sn]["fit_sec"] = sr["fit_sec"]
            for s_seed, d_split in sr["by_split"].items():
                for hk, arr in d_split.items():
                    save_dict[f"{sn}_s{s_seed}_{hk}"] = arr.astype(np.float64)
        np.savez_compressed(cache_path, **save_dict)
        meta_path.write_text(json.dumps({"specs": spec_meta}, indent=2), encoding="utf-8")
        print(f"Saved member cache ({cache_path.stat().st_size / (1024*1024):.2f} MB) in {perf_counter() - t_all0:.1f}s", flush=True)

    # Assemble & evaluate ALL variants cleanly
    variants_to_eval = [
        ("A_58d_single_mf1.0", "A1_58d_bag5_mf1.00", 1, 1.0),
        ("B_74d_single_mf1.0", "C5_74d_bag5_mf1.00", 1, 1.0),
        ("E_58d_bag3_mf1.0", "A1_58d_bag5_mf1.00", 3, 1.0),
        ("E_58d_bag5_mf1.0", "A1_58d_bag5_mf1.00", 5, 1.0),
        ("F_74d_bag3_mf1.0", "C5_74d_bag5_mf1.00", 3, 1.0),
        ("F_74d_bag5_mf1.0", "C5_74d_bag5_mf1.00", 5, 1.0),
        ("A1_58d_single_mf0.85", "A1_58d_bag7_mf0.85", 1, 0.85),
        ("A1_58d_bag3_mf0.85", "A1_58d_bag7_mf0.85", 3, 0.85),
        ("C_58d_bag5_mf0.85", "A1_58d_bag7_mf0.85", 5, 0.85),
        ("A1_58d_bag7_mf0.85", "A1_58d_bag7_mf0.85", 7, 0.85),
        ("C5_74d_single_mf0.85", "C5_74d_bag7_mf0.85", 1, 0.85),
        ("C5_74d_bag3_mf0.85", "C5_74d_bag7_mf0.85", 3, 0.85),
        ("D_74d_bag5_mf0.85", "C5_74d_bag7_mf0.85", 5, 0.85),
        ("C5_74d_bag7_mf0.85", "C5_74d_bag7_mf0.85", 7, 0.85),
        ("A1_plus_P01_62d_single", "A1_plus_P01_62d_single", 1, 1.0),
        ("A1_plus_P02_62d_single", "A1_plus_P02_62d_single", 1, 1.0),
        ("A1_plus_P04_62d_single", "A1_plus_P04_62d_single", 1, 1.0),
        ("A1_plus_P08_62d_single", "A1_plus_P08_62d_single", 1, 1.0),
        ("A1_plus_P01_P08_66d_single", "A1_plus_P01_P08_66d_single", 1, 1.0),
        ("C_noD4_57d_single", "C_noD4_57d_single", 1, 1.0),
        ("A1_plus_P08_62d_bag5", "A1_plus_P08_62d_bag5", 5, 0.85),
        ("A1_plus_P01_P08_66d_bag5", "A1_plus_P01_P08_66d_bag5", 5, 0.85),
        ("C_noD4_57d_bag5", "C_noD4_57d_bag5", 5, 0.85),
        ("PlanB_B2_3d_single", "PlanB_B2_3d_single", 1, 1.0),
    ]

    all_rows, all_sub_rows = [], []
    oof_preds = {}
    for v_name, src_name, k_seeds, mf in variants_to_eval:
        sr = spec_results[src_name]
        preds_s, parts_s = {}, {}
        for s_seed in THREE_SPLIT_SEEDS:
            pr, _, pt = assemble_from_member_heads(sr["by_split"][s_seed], k_seeds=k_seeds)
            preds_s[s_seed] = pr
            parts_s[s_seed] = pt
        oof_preds[v_name] = preds_s
        scaled_fit = sr["fit_sec"] * (k_seeds / len(sr["by_split"][42]["p"]))
        r_ev, r_sub = eval_variant(v_name, sr["n_features"], k_seeds, mf, preds_s, parts_s, ids, truth, targets, x_col, splits, scaled_fit)
        all_rows.extend(r_ev)
        all_sub_rows.extend(r_sub)

    with (V21_TRACK2_DIR / "controlled_3split_metrics.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    with (V21_TRACK2_DIR / "controlled_submodel_metrics.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_sub_rows[0].keys()))
        w.writeheader()
        w.writerows(all_sub_rows)

    mean_rows = []
    num_keys = [
        "r2", "mae", "rmse", "spearman", "low_V_mae", "p99_abs_error", "max_abs_error",
        "screening_score", "top_25_overlap_rate", "top_50_overlap_rate", "top_50_true_low_v",
        "top_50_true_zero_gap", "top_50_true_V_gt_20", "fold_pred_min_sd",
        "top_1_true_V", "top_5_mean_true_V", "top_5_extreme_gt20", "fit_seconds_per_split",
    ]
    for vn, sp in list(dict.fromkeys((r["variant"], r["space"]) for r in all_rows)):
        sub = [r for r in all_rows if r["variant"] == vn and r["space"] == sp]
        b = sub[0]
        rec = {"variant": vn, "space": sp, "n_features": b["n_features"], "bag_seeds": b["bag_seeds"], "max_features": b["max_features"]}
        for k in num_keys:
            rec[f"{k}_mean"] = float(np.mean([r[k] for r in sub]))
        rec["mae_std"] = float(np.std([r["mae"] for r in sub], ddof=1))
        rec["scr_std"] = float(np.std([r["screening_score"] for r in sub], ddof=1))
        mean_rows.append(rec)

    with (V21_TRACK2_DIR / "controlled_mean_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mean_rows[0].keys()))
        w.writeheader()
        w.writerows(mean_rows)

    pairs = [
        ("A_58d_single_mf1.0", "B_74d_single_mf1.0"),
        ("C_58d_bag5_mf0.85", "D_74d_bag5_mf0.85"),
        ("E_58d_bag5_mf1.0", "F_74d_bag5_mf1.0"),
        ("A_58d_single_mf1.0", "E_58d_bag5_mf1.0"),
        ("B_74d_single_mf1.0", "F_74d_bag5_mf1.0"),
        ("E_58d_bag5_mf1.0", "C_58d_bag5_mf0.85"),
        ("F_74d_bag5_mf1.0", "D_74d_bag5_mf0.85"),
        ("A_58d_single_mf1.0", "C_58d_bag5_mf0.85"),
        ("B_74d_single_mf1.0", "D_74d_bag5_mf0.85"),
        ("A_58d_single_mf1.0", "D_74d_bag5_mf0.85"),
        ("A_58d_single_mf1.0", "A1_plus_P08_62d_single"),
        ("A_58d_single_mf1.0", "A1_plus_P01_P08_66d_single"),
        ("C_58d_bag5_mf0.85", "A1_plus_P08_62d_bag5"),
        ("C_58d_bag5_mf0.85", "A1_plus_P01_P08_66d_bag5"),
        ("A1_plus_P01_P08_66d_bag5", "D_74d_bag5_mf0.85"),
        ("C_noD4_57d_bag5", "D_74d_bag5_mf0.85"),
        ("D_74d_bag5_mf0.85", "C5_74d_bag7_mf0.85"),
    ]
    boot_rows = []
    ab_pairs_all = comp[:, :2]
    for base_v, cand_v in pairs:
        for sp_name, mask_fn in SUBSPACES.items():
            m = mask_fn(x_col)
            deltas_mae, deltas_rec, deltas_scr = [], [], []
            for s_seed in THREE_SPLIT_SEEDS:
                res = paired_cluster_bootstrap(
                    ids[m], ab_pairs_all[m], truth[m], targets["gap"][m],
                    oof_preds[base_v][s_seed][m], oof_preds[cand_v][s_seed][m],
                    n_boot=1000, seed=s_seed,
                )
                deltas_mae.append(res["delta_mae_b_minus_a"])
                deltas_scr.append(res["delta_screening_b_minus_a"])
                deltas_rec.append(res["delta_top50_low_v_recall_b_minus_a"])
            boot_rows.append({
                "base": base_v, "cand": cand_v, "space": sp_name,
                "delta_mae_mean": float(np.mean([d["mean"] for d in deltas_mae])),
                "delta_mae_lt0_splits": [float(1.0 - d["gt_zero_fraction"]) for d in deltas_mae],
                "delta_scr_mean": float(np.mean([d["mean"] for d in deltas_scr])),
                "delta_scr_gt0_splits": [float(d["gt_zero_fraction"]) for d in deltas_scr],
                "delta_rec50_mean": float(np.mean([d["mean"] for d in deltas_rec])),
                "delta_rec50_gt0_splits": [float(d["gt_zero_fraction"]) for d in deltas_rec],
            })
    (V21_TRACK2_DIR / "controlled_bootstrap_summary.json").write_text(json.dumps(boot_rows, indent=2), encoding="utf-8")

    print("\n=== TRACK 2 CONTROLLED MEAN SUMMARY (ALL_02) ===", flush=True)
    for r in mean_rows:
        if r["space"] == "ALL_02":
            print(
                f"  {r['variant']:28s} | d={r['n_features']:2d} k={r['bag_seeds']:2d} mf={r['max_features']:.2f} "
                f"| MAE={r['mae_mean']:.4f} R2={r['r2_mean']:.4f} LowV={r['low_V_mae_mean']:.4f} "
                f"Scr={r['screening_score_mean']:.4f} sd={r['fold_pred_min_sd_mean']:.4f} Top1V={r['top_1_true_V_mean']:.2f}",
                flush=True,
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()
    run_all(workers=args.workers, skip_fit_if_cached=not args.rebuild)
