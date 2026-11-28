"""Track 2 concise summary export + single 02-locked post-hoc check on 03 (historical) and 04/07/08 (unlabeled)."""

from __future__ import annotations

import csv
import json
import os
import sys

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.preprocessing import OrdinalEncoder
from threadpoolctl import threadpool_limits

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q1.experiments import official, xy
from q1_v2.evaluation import SUBSPACES, evaluate_pool
from q1_v2.opt_harness import assemble_violation, make_hgb_classifier, make_hgb_regressor
from q1_v2.run_v2_06_combo import CLF_LEAF5, GAP_LEAF10, LEAF5_PARAMS
from v2_1 import V21_TRACK1_DIR, V21_TRACK2_DIR
from v2_1.track1_track2_cache import SEEDS_7, assemble_from_member_heads, build_design_matrix, top1_reliability_metrics


def export_track2_tables():
    """Convert Track 2 bootstrap JSON and submodel CSV into compact summary tables."""
    boot = json.loads((V21_TRACK2_DIR / "controlled_bootstrap_summary.json").read_text(encoding="utf-8"))
    b_rows = []
    for r in boot:
        b_rows.append({
            "base": r["base"],
            "cand": r["cand"],
            "space": r["space"],
            "delta_mae_mean": r["delta_mae_mean"],
            "lt0_s42": r["delta_mae_lt0_splits"][0],
            "lt0_s1729": r["delta_mae_lt0_splits"][1],
            "lt0_s31415": r["delta_mae_lt0_splits"][2],
            "delta_scr_mean": r["delta_scr_mean"],
            "gt0_s42": r["delta_scr_gt0_splits"][0],
            "gt0_s1729": r["delta_scr_gt0_splits"][1],
            "gt0_s31415": r["delta_scr_gt0_splits"][2],
            "delta_rec50_mean": r["delta_rec50_mean"],
        })
    with (V21_TRACK2_DIR / "track2_bootstrap_table.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(b_rows[0].keys()))
        w.writeheader()
        w.writerows(b_rows)

    print("=== TRACK 2 ALL_02 PAIRED CLUSTER BOOTSTRAP DELTAS ===")
    for r in b_rows:
        if r["space"] == "ALL_02":
            print(
                f"  {r['base']:24s} -> {r['cand']:24s} | dMAE={r['delta_mae_mean']:+.5f} "
                f"P(<0)=[{r['lt0_s42']:.2f},{r['lt0_s1729']:.2f},{r['lt0_s31415']:.2f}] | "
                f"dScr={r['delta_scr_mean']:+.4f} P(>0)=[{r['gt0_s42']:.2f},{r['gt0_s1729']:.2f},{r['gt0_s31415']:.2f}]"
            )

    sub = list(csv.DictReader((V21_TRACK2_DIR / "controlled_submodel_metrics.csv").open("r", encoding="utf-8")))
    s_rows = []
    for v in dict.fromkeys(x["variant"] for x in sub):
        for h in ("e_form", "vbm", "cbm", "gap_positive", "positive_clf"):
            pts = [x for x in sub if x["variant"] == v and x["head"] == h]
            s_rows.append({
                "variant": v,
                "head": h,
                "mae_or_ap": float(np.mean([float(x["mae_or_ap"]) for x in pts])),
                "rmse_or_auc": float(np.mean([float(x["rmse_or_auc"]) for x in pts])),
                "r2_or_logloss": float(np.mean([float(x["r2_or_logloss"]) for x in pts])),
                "low_v_mae_or_ece": float(np.mean([float(x["low_v_mae_or_ece"]) for x in pts])),
            })
    with (V21_TRACK2_DIR / "track2_submodel_table.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(s_rows[0].keys()))
        w.writeheader()
        w.writerows(s_rows)


def fit_full02_heads(comp_tr, targets_tr, eval_comps: dict[str, np.ndarray], prop_ids, seeds, extra_deep_gap: bool = False):
    """Fit full-02 ensemble heads once and predict on all evaluation pools without seeing eval labels."""
    cont_tr, _ = build_design_matrix(comp_tr, prop_ids, True, True)
    enc = OrdinalEncoder(handle_unknown="error")
    x_tr = np.hstack([enc.fit_transform(comp_tr).astype(np.float64), cont_tr])
    cat_mask = tuple([True, True, True] + [False] * cont_tr.shape[1])

    x_eval = {}
    for k, ec in eval_comps.items():
        c_ev, _ = build_design_matrix(ec, prop_ids, True, True)
        x_eval[k] = np.hstack([enc.transform(ec).astype(np.float64), c_ev])

    pos_tr = targets_tr["gap"] > 0.0
    zero_tr = ~pos_tr
    out = {
        k: {hk: np.empty((len(seeds), len(ec)), dtype=np.float64) for hk in ("p", "gap_pos", "e_form", "vb0", "cb0", "vb1", "cb1")}
        for k, ec in eval_comps.items()
    }
    if extra_deep_gap:
        for k in eval_comps:
            out[k]["gap_deep"] = np.empty((5, len(eval_comps[k])), dtype=np.float64)

    with threadpool_limits(limits=1):
        for si, sd in enumerate(seeds):
            clf = make_hgb_classifier(cat_mask=cat_mask, seed=sd, **CLF_LEAF5, max_features=0.85)
            clf.fit(x_tr, pos_tr)
            mg = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **GAP_LEAF10, max_features=0.85)
            mg.fit(x_tr[pos_tr], targets_tr["gap"][pos_tr])
            mef = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **LEAF5_PARAMS, max_features=0.85)
            mef.fit(x_tr, targets_tr["e_form"])
            mv0 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, max_features=0.85)
            mv0.fit(x_tr[zero_tr], targets_tr["vbm"][zero_tr])
            mc0 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, max_features=0.85)
            mc0.fit(x_tr[zero_tr], targets_tr["cbm"][zero_tr])
            mv1 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **LEAF5_PARAMS, max_features=0.85)
            mv1.fit(x_tr[pos_tr], targets_tr["vbm"][pos_tr])
            mc1 = make_hgb_regressor(cat_mask=cat_mask, seed=sd, **LEAF5_PARAMS, max_features=0.85)
            mc1.fit(x_tr[pos_tr], targets_tr["cbm"][pos_tr])

            m_deep = None
            if extra_deep_gap and si < 5:
                m_deep = make_hgb_regressor(
                    cat_mask=cat_mask, seed=sd, max_features=0.85,
                    min_samples_leaf=3, max_leaf_nodes=63, max_iter=350, learning_rate=0.05, l2_regularization=0.1,
                )
                m_deep.fit(x_tr[pos_tr], targets_tr["gap"][pos_tr])

            for k, xv in x_eval.items():
                out[k]["p"][si] = clf.predict_proba(xv)[:, 1]
                out[k]["gap_pos"][si] = mg.predict(xv)
                out[k]["e_form"][si] = mef.predict(xv)
                out[k]["vb0"][si] = mv0.predict(xv)
                out[k]["cb0"][si] = mc0.predict(xv)
                out[k]["vb1"][si] = mv1.predict(xv)
                out[k]["cb1"][si] = mc1.predict(xv)
                if m_deep is not None:
                    out[k]["gap_deep"][si] = m_deep.predict(xv)
    return out


def member_violations_pool(heads: dict, k_seeds: int) -> np.ndarray:
    n = heads["p"].shape[1]
    out = np.empty((k_seeds, n), dtype=np.float64)
    for si in range(k_seeds):
        p = heads["p"][si]
        parts = {
            "positive": p,
            "gap_positive": heads["gap_pos"][si],
            "e_form": heads["e_form"][si],
            "vbm": (1.0 - p) * heads["vb0"][si] + p * heads["vb1"][si],
            "cbm": (1.0 - p) * heads["cb0"][si] + p * heads["cb1"][si],
        }
        out[si] = assemble_violation(parts, mode="standard")[0]
    return out


def main():
    export_track2_tables()
    t0 = perf_counter()

    tr_rows, _ = official("02", labeled=True)
    comp_tr, targets_tr, _ = xy(tr_rows)

    val03_rows, _ = official("03", labeled=True)
    comp_03, targets_03, truth_03 = xy(val03_rows)
    ids_03 = np.array([int(r["id"]) for r in val03_rows])
    x_03 = comp_03[:, 2]

    pools_unlabeled = {}
    for pname in ("04", "07", "08"):
        prows, _ = official(pname, labeled=False)
        pools_unlabeled[pname] = {
            "ids": np.array([int(r["id"]) for r in prows]),
            "comp": np.array([[r["A"], r["B"], r["X"]] for r in prows], dtype=object),
            "formulas": np.array([r.get("formula", f"{r['A']}{r['B']}{r['X']}") for r in prows], dtype=object),
        }

    eval_comps = {"03": comp_03, **{p: d["comp"] for p, d in pools_unlabeled.items()}}
    PROP_A = ("P03", "P05", "P06", "P07", "P09")
    PROP_C = ("P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09")

    c5_out = fit_full02_heads(comp_tr, targets_tr, eval_comps, PROP_C, SEEDS_7, extra_deep_gap=True)
    a1_out = fit_full02_heads(comp_tr, targets_tr, eval_comps, PROP_A, SEEDS_7, extra_deep_gap=False)
    print(f"\nFitted full-02 models in {perf_counter() - t0:.1f}s")

    # Assemble locked finalists cleanly on 03, 04, 07, 08
    def assemble_all(k_pool: str):
        hc = c5_out[k_pool]
        ha = a1_out[k_pool]
        v_c5_5, _, pts_c5 = assemble_from_member_heads(hc, 5)
        v_c5_7, _, _ = assemble_from_member_heads(hc, 7)
        v_a1_5, _, _ = assemble_from_member_heads(ha, 5)
        v_a1_7, _, _ = assemble_from_member_heads(ha, 7)

        # V21_gap_deep_leaf3
        p5 = hc["p"][:5].mean(axis=0)
        vbm5 = (1.0 - p5) * hc["vb0"][:5].mean(axis=0) + p5 * hc["vb1"][:5].mean(axis=0)
        cbm5 = (1.0 - p5) * hc["cb0"][:5].mean(axis=0) + p5 * hc["cb1"][:5].mean(axis=0)
        v_deep, _ = assemble_violation({
            "positive": p5, "gap_positive": hc["gap_deep"].mean(axis=0),
            "e_form": hc["e_form"][:5].mean(axis=0), "vbm": vbm5, "cbm": cbm5,
        }, mode="standard")

        mem_c5_5 = member_violations_pool(hc, 5)
        mem_c5_7 = member_violations_pool(hc, 7)
        vstd5 = mem_c5_5.std(axis=0)

        return {
            "V2_C5_bag5": v_c5_5,
            "V21_C5_gap_deep_leaf3": v_deep,
            "V21_A1_58d_bag7": v_a1_7,
            "V21_M4_C5_plus_A1_bag5": 0.5 * (v_c5_5 + v_a1_5),
            "V21_C5_bag7": v_c5_7,
            "R1_UCB_Vstd5_a1.00": v_c5_5 + 1.00 * vstd5,
            "R4_C5_7seed_q80": np.quantile(mem_c5_7, 0.80, axis=0),
            "_vstd5": vstd5,
            "_abs_c5_a1": np.abs(v_c5_5 - v_a1_5),
        }

    p03 = assemble_all("03")
    pos_1449 = int(np.where(ids_03 == 1449)[0][0])

    print("\n=== POST-HOC HISTORICAL 03 CHECK (NON-INDEPENDENT; V2 USED 03 FOR FINAL SELECTION) ===")
    rows_03 = []
    for cname in ("V2_C5_bag5", "V21_C5_gap_deep_leaf3", "V21_A1_58d_bag7", "V21_M4_C5_plus_A1_bag5", "V21_C5_bag7", "R1_UCB_Vstd5_a1.00", "R4_C5_7seed_q80"):
        pv = p03[cname]
        ord_all = np.lexsort((ids_03, pv))
        rank_1449 = int(np.where(ord_all == pos_1449)[0][0]) + 1
        for sp_name, mask_fn in SUBSPACES.items():
            m = mask_fn(x_03)
            ev = evaluate_pool(ids_03[m], truth_03[m], targets_03["gap"][m], pv[m], raw_scores=pv[m])
            rel = top1_reliability_metrics(ids_03[m], truth_03[m], targets_03["gap"][m], pv[m])
            r2 = float(1.0 - np.sum((pv[m] - truth_03[m]) ** 2) / np.sum((truth_03[m] - truth_03[m].mean()) ** 2))
            row = {
                "disclosure": "NON_INDEPENDENT_HISTORICAL_03",
                "candidate": cname, "space": sp_name,
                "r2": r2, **ev, **rel,
                "id1449_BaAlFO2_rank": rank_1449 if sp_name == "ALL_02" else None,
                "id1449_BaAlFO2_score": float(pv[pos_1449]) if sp_name == "ALL_02" else None,
            }
            rows_03.append(row)
            if sp_name == "ALL_02":
                print(
                    f"  {cname:24s} | MAE={ev['mae']:.4f} R2={r2:.4f} LV={ev['low_V_mae']:.4f} Scr={ev['screening_score']:.4f} "
                    f"Top1V={rel['top_1_true_V']:.3f} Top5Mean={rel['top_5_mean_true_V']:.3f} Top50>20={ev['top_50_true_V_gt_20']} "
                    f"| 1449_rank={rank_1449} (score={pv[pos_1449]:.3f})"
                )

    with (V21_TRACK1_DIR / "posthoc_03_historical_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_03[0].keys()))
        w.writeheader()
        w.writerows(rows_03)

    # Unlabeled 04/07/08 stability check (zero label leakage; checks if 13153 / Top-25 shifts)
    unlab_summary = {}
    for pname, pdata in pools_unlabeled.items():
        res_p = assemble_all(pname)
        ids_p = pdata["ids"]
        v_base = res_p["V2_C5_bag5"]
        ord_base = np.lexsort((ids_p, v_base))
        top25_base = set(ids_p[ord_base[:25]].tolist())
        pool_info = {"rows": int(len(ids_p)), "v2_top1_id": int(ids_p[ord_base[0]]), "v2_top1_formula": str(pdata["formulas"][ord_base[0]]), "variants": {}}
        for cname in ("V21_C5_gap_deep_leaf3", "V21_A1_58d_bag7", "V21_M4_C5_plus_A1_bag5", "R1_UCB_Vstd5_a1.00", "R4_C5_7seed_q80"):
            pv = res_p[cname]
            ord_c = np.lexsort((ids_p, pv))
            top25_c = set(ids_p[ord_c[:25]].tolist())
            # Find rank of 13153 if in pool
            pos_13153 = np.where(ids_p == 13153)[0]
            r_13153 = int(np.where(ord_c == pos_13153[0])[0][0]) + 1 if len(pos_13153) else None
            pool_info["variants"][cname] = {
                "top1_id": int(ids_p[ord_c[0]]),
                "top1_formula": str(pdata["formulas"][ord_c[0]]),
                "top1_score": float(pv[ord_c[0]]),
                "rank_13153": r_13153,
                "top25_overlap_with_v2": len(top25_base & top25_c) / 25.0,
            }
        unlab_summary[pname] = pool_info
        print(f"\n=== UNLABELED POOL {pname} STABILITY (02-fitted) ===")
        print(f"  V2 Top-1: {pool_info['v2_top1_id']} ({pool_info['v2_top1_formula']})")
        for vn, vi in pool_info["variants"].items():
            print(f"    {vn:24s} -> Top1={vi['top1_id']} ({vi['top1_formula']}) rank13153={vi['rank_13153']} top25_ov={vi['top25_overlap_with_v2']:.2f}")

    (V21_TRACK1_DIR / "unlabeled_04_07_08_stability.json").write_text(json.dumps(unlab_summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
