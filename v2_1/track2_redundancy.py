"""Track 2 Part 2: Exact collinearity & redundancy audit of the 74 features (58 base + 16 extra) on 02."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

_V21_ROOT = Path(__file__).resolve().parents[1]
if str(_V21_ROOT) not in sys.path:
    sys.path.insert(0, str(_V21_ROOT))

from q1.experiments import official, xy
from v2_1 import V21_TRACK2_DIR
from v2_1.track1_track2_cache import build_design_matrix


def main():
    V21_TRACK2_DIR.mkdir(parents=True, exist_ok=True)
    train_rows, _ = official("02", labeled=True)
    comp, targets, truth = xy(train_rows)

    PROP_A = ("P03", "P05", "P06", "P07", "P09")
    PROP_C = ("P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09")

    cont_a, names_a = build_design_matrix(comp, PROP_A, True, True)
    cont_c, names_c = build_design_matrix(comp, PROP_C, True, True)

    set_a = set(names_a)
    extra_idx = [i for i, n in enumerate(names_c) if n not in set_a]
    base_idx = [i for i, n in enumerate(names_c) if n in set_a]
    assert len(extra_idx) == 16 and len(base_idx) == 55  # +3 categorical = 58 vs 74

    # Spearman correlation matrix of all 71 continuous features on 02
    corr_mat = spearmanr(cont_c).statistic
    corr_mat = np.nan_to_num(corr_mat, nan=0.0)

    red_rows = []
    for ei in extra_idx:
        ename = names_c[ei]
        # Top correlated feature inside 55 continuous base A features
        base_corrs = [(abs(float(corr_mat[ei, bi])), float(corr_mat[ei, bi]), names_c[bi]) for bi in base_idx]
        base_corrs.sort(key=lambda x: -x[0])
        # Correlation with truth V and true gap>0
        rho_v = float(spearmanr(cont_c[:, ei], truth).statistic)
        rho_g = float(spearmanr(cont_c[:, ei], targets["gap"]).statistic)
        red_rows.append({
            "extra_feature": ename,
            "max_abs_spearman_with_A1": base_corrs[0][0],
            "top_A1_match": base_corrs[0][2],
            "signed_spearman_with_top_A1": base_corrs[0][1],
            "second_A1_match": base_corrs[1][2],
            "second_abs_spearman": base_corrs[1][0],
            "spearman_with_V_true": rho_v,
            "spearman_with_gap_true": rho_g,
        })

    # Also find top correlated pairs among ALL 71 continuous features (|r| >= 0.90)
    high_pairs = []
    for i in range(len(names_c)):
        for j in range(i + 1, len(names_c)):
            r = float(corr_mat[i, j])
            if abs(r) >= 0.90:
                high_pairs.append({
                    "feat_1": names_c[i],
                    "feat_2": names_c[j],
                    "spearman_r": r,
                    "both_in_A1": (names_c[i] in set_a) and (names_c[j] in set_a),
                })
    high_pairs.sort(key=lambda x: -abs(x["spearman_r"]))

    with (V21_TRACK2_DIR / "extra_16_redundancy_audit.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(red_rows[0].keys()))
        w.writeheader()
        w.writerows(red_rows)

    (V21_TRACK2_DIR / "high_collinearity_pairs_ge_0.90.json").write_text(
        json.dumps(high_pairs, indent=2), encoding="utf-8"
    )
    print(f"Extra 16 features vs A1 redundancy (total collinearity pairs |r|>=0.90: {len(high_pairs)}):")
    for r in red_rows:
        print(f"  {r['extra_feature']:34s} | max|r| vs A1 = {r['max_abs_spearman_with_A1']:.4f} ({r['top_A1_match']}) | rho(V)={r['spearman_with_V_true']:+.3f}")


if __name__ == "__main__":
    main()
