#!/usr/bin/env python3
"""Read-only, standard-library checks for the frozen V2.2 Q1 feature/model handoff."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "2026 APMCM Problem D" / "date"

SPLITS = {
    "02": DATA / "02_castelli_train.csv",
    "03": DATA / "03_castelli_val.csv",
    "04": DATA / "04_castelli_test_holdout.csv",
}
POOLS = {
    "04": (DATA / "04_castelli_test_holdout.csv", "q1_holdout_predictions.csv", "q1_v2_planc_c5_bag5"),
    "07": (DATA / "07_castelli_q2_pool.csv", "q2_pool_predictions.csv", "q23_v2_planc_c5_bag5"),
    "11": (DATA / "11_castelli_q2_pool_blind.csv", "q2_blind_predictions.csv", "q23_v2_planc_c5_bag5"),
    "08": (DATA / "08_castelli_q3_pool.csv", "q3_pool_predictions.csv", "q23_v2_planc_c5_bag5"),
    "12": (DATA / "12_castelli_q3_pool_blind.csv", "q3_blind_predictions.csv", "q23_v2_planc_c5_bag5"),
}

ANION = {
    "O3": {"O": 3},
    "NO2": {"N": 1, "O": 2},
    "FO2": {"F": 1, "O": 2},
    "N2O": {"N": 2, "O": 1},
    "N3": {"N": 3},
    "O2S": {"O": 2, "S": 1},
    "FNO": {"F": 1, "N": 1, "O": 1},
}
PHYS_COLS = (
    "atomic_number_Z", "period", "group_iupac", "atomic_weight_ciaaw_abridged",
    "pauling_en_allred1961", "first_ie_nist_eV", "covalent_radius_cordero2008_mid_pm",
    "atomic_radius_rahm_pm", "outer_s_electrons", "outer_p_electrons",
    "outer_d_electrons", "inner_4f_electrons",
)
VAL_COLS = ("valence_electrons_incl_d10", "valence_electrons_active_excl_d10")
STOICH_NAMES = (
    "is_homonuclear_ab", "anion_count_F", "anion_count_N", "anion_count_O",
    "anion_count_S", "anion_species_count",
)
VAL_NAMES = (
    "A_val_active_excl_d10", "B_val_active_excl_d10", "A_val_incl_d10",
    "B_val_incl_d10", "A_val_chem", "B_val_chem", "AB_val_active_sum",
    "AB_val_incl_sum", "AB_val_chem_sum", "charge_balance_active",
    "abs_charge_balance_active", "charge_balance_chem", "abs_charge_balance_chem",
    "cell_total_electrons_incl_d10", "cell_electron_parity", "AB_outer_d_sum",
    "AB_inner_4f_sum",
)


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def feature_names() -> list[str]:
    out = ["cat_A", "cat_B", "cat_X"]
    out += [f"A_{c}" for c in PHYS_COLS]
    out += [f"B_{c}" for c in PHYS_COLS]
    for col in PHYS_COLS:
        out += [f"X_{col}_mean", f"X_{col}_pop_std"]
    out += list(STOICH_NAMES) + list(VAL_NAMES)
    return out


def load_elements() -> dict[str, dict[str, float]]:
    path = ROOT / "handoff" / "final" / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
    table = {}
    for row in rows(path):
        vals = {col: float(row[col]) for col in PHYS_COLS + VAL_COLS}
        vals["val_chem"] = (
            vals["valence_electrons_incl_d10"]
            if vals["group_iupac"] <= 10.0
            else vals["valence_electrons_active_excl_d10"]
        )
        if not all(math.isfinite(v) for v in vals.values()):
            raise ValueError(f"Non-finite element values: {row['symbol']}")
        table[row["symbol"]] = vals
    return table


def x_stats(table: dict[str, dict[str, float]], x: str) -> list[float]:
    atoms = [symbol for symbol, count in ANION[x].items() for _ in range(count)]
    out = []
    for col in PHYS_COLS:
        vals = [table[s][col] for s in atoms]
        avg = sum(vals) / len(vals)
        out += [avg, math.sqrt(sum((v - avg) ** 2 for v in vals) / len(vals))]
    return out


def make_vector(row: dict[str, str], table: dict[str, dict[str, float]], cats: dict[str, dict[str, int]]) -> list[float]:
    a, b, x = row["A"], row["B"], row["X"]
    av, bv = table[a], table[b]
    counts = ANION[x]
    nf, nn, no, ns = (float(counts.get(k, 0)) for k in ("F", "N", "O", "S"))
    atoms = [symbol for symbol, count in counts.items() for _ in range(count)]
    x_incl = sum(table[s]["valence_electrons_incl_d10"] for s in atoms)
    octet = nf + 3.0 * nn + 2.0 * (no + ns)
    act = av["valence_electrons_active_excl_d10"] + bv["valence_electrons_active_excl_d10"]
    incl = av["valence_electrons_incl_d10"] + bv["valence_electrons_incl_d10"]
    chem = av["val_chem"] + bv["val_chem"]
    bal_act, bal_chem = act - octet, chem - octet
    total = incl + x_incl
    vals = [float(cats["A"][a]), float(cats["B"][b]), float(cats["X"][x])]
    vals += [av[c] for c in PHYS_COLS] + [bv[c] for c in PHYS_COLS] + x_stats(table, x)
    vals += [float(a == b), nf, nn, no, ns, float(len(counts))]
    vals += [
        av["valence_electrons_active_excl_d10"], bv["valence_electrons_active_excl_d10"],
        av["valence_electrons_incl_d10"], bv["valence_electrons_incl_d10"],
        av["val_chem"], bv["val_chem"], act, incl, chem, bal_act, abs(bal_act),
        bal_chem, abs(bal_chem), total, float(round(total) % 2),
        av["outer_d_electrons"] + bv["outer_d_electrons"],
        av["inner_4f_electrons"] + bv["inner_4f_electrons"],
    ]
    return vals


def main() -> None:
    split_rows = {key: rows(path) for key, path in SPLITS.items()}
    all_rows = split_rows["02"] + split_rows["03"] + split_rows["04"]
    table = load_elements()
    cats = {key: {v: i for i, v in enumerate(sorted({r[key] for r in split_rows["02"]}))} for key in ("A", "B", "X")}
    names = feature_names()
    freeze = json.loads((ROOT / "experiments" / "q1_v2" / "v2_08_validation" / "freeze_manifest.json").read_text())
    frozen_names = freeze["v2_candidates"]["PlanC_C5__bag5"]["feature_names"]
    vectors = [make_vector(row, table, cats) for row in all_rows]
    columns = list(zip(*vectors))
    duplicate_groups: dict[tuple[float, ...], list[str]] = {}
    for name, values in zip(names, columns):
        duplicate_groups.setdefault(tuple(values), []).append(name)
    exact_duplicates = [group for group in duplicate_groups.values() if len(group) > 1]

    required_symbols = set()
    for path, _, _ in POOLS.values():
        for row in rows(path):
            required_symbols.update((row["A"], row["B"]))
            required_symbols.update(ANION[row["X"]])

    pair_sets = {key: {(r["A"], r["B"]) for r in value} for key, value in split_rows.items()}
    formula_max_error = 0.0
    stored_sum_max_error = 0.0
    for row in split_rows["02"] + split_rows["03"]:
        ef, gap, vbm, cbm = (float(row[k]) for k in ("e_form", "gap", "vbm", "cbm"))
        terms = [
            (max(ef - 0.21, 0.0) / 0.5) ** 2,
            (max(1.4 - gap, 0.0) / 0.5) ** 2,
            (max(gap - 3.1, 0.0) / 0.5) ** 2,
            (max(5.73 - vbm, 0.0) / 0.5) ** 2,
            (max(cbm - 4.50, 0.0) / 0.5) ** 2,
        ]
        formula_max_error = max(formula_max_error, abs(sum(terms) - float(row["V"])))
        stored_sum_max_error = max(stored_sum_max_error, abs(sum(float(row[k]) for k in ("v_form", "v_gap_low", "v_gap_high", "v_vbm", "v_cbm")) - float(row["V"])))

    manifest = json.loads((ROOT / "handoff" / "v2" / "manifest.json").read_text())
    model_checks = {}
    for rel, expected in manifest["models"].items():
        path = ROOT / "handoff" / "v2" / rel
        model_checks[rel] = {"sha256": sha256(path), "matches_manifest": sha256(path) == expected, "bytes": path.stat().st_size}

    prediction_checks = {}
    for code, (source, filename, version) in POOLS.items():
        src = rows(source)
        v2_path = ROOT / "handoff" / "v2" / filename
        final_path = ROOT / "handoff" / "final" / "predictions" / filename
        pred = rows(v2_path)
        aligned = all(
            tuple(s[k] for k in ("id", "formula", "A", "B", "X", "a_eq_b"))
            == tuple(p[k] for k in ("id", "formula", "A", "B", "X", "a_eq_b"))
            for s, p in zip(src, pred)
        )
        prediction_checks[code] = {
            "rows": len(pred),
            "source_rows": len(src),
            "identity_aligned": aligned and len(pred) == len(src),
            "versions": sorted({p["model_version"] for p in pred}),
            "expected_version": version,
            "pool_tags": sorted({p["pool"] for p in pred}),
            "final_copy_byte_equal": v2_path.read_bytes() == final_path.read_bytes(),
            "sha256": sha256(v2_path),
        }

    result = {
        "feature_count": len(names),
        "feature_names_unique": len(set(names)) == len(names),
        "feature_names_match_freeze_manifest": names == frozen_names,
        "feature_rows_checked": len(vectors),
        "all_feature_values_finite": all(math.isfinite(v) for vec in vectors for v in vec),
        "feature_value_min": min(v for vec in vectors for v in vec),
        "feature_value_max": max(v for vec in vectors for v in vec),
        "exact_duplicate_feature_groups": exact_duplicates,
        "effective_unique_columns": len(duplicate_groups),
        "element_table_rows": len(table),
        "all_required_symbols_covered": required_symbols <= set(table),
        "missing_symbols": sorted(required_symbols - set(table)),
        "split_rows": {key: len(value) for key, value in split_rows.items()},
        "ordered_ab_pair_counts": {key: len(value) for key, value in pair_sets.items()},
        "ordered_ab_pair_intersections": {
            "02_03": len(pair_sets["02"] & pair_sets["03"]),
            "02_04": len(pair_sets["02"] & pair_sets["04"]),
            "03_04": len(pair_sets["03"] & pair_sets["04"]),
        },
        "official_V_formula_max_abs_error": formula_max_error,
        "stored_term_sum_max_abs_error": stored_sum_max_error,
        "model_checks": model_checks,
        "prediction_checks": prediction_checks,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
