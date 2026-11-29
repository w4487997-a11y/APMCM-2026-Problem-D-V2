#!/usr/bin/env python3
"""Independent file-level checks for the final data/generalization audit."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "2026 APMCM Problem D" / "date"
FINAL = ROOT / "handoff" / "final"

FILES = {
    "02": "02_castelli_train.csv",
    "03": "03_castelli_val.csv",
    "04": "04_castelli_test_holdout.csv",
    "07": "07_castelli_q2_pool.csv",
    "08": "08_castelli_q3_pool.csv",
    "11": "11_castelli_q2_pool_blind.csv",
    "12": "12_castelli_q3_pool_blind.csv",
}
EXPECTED_ROWS = {"02": 11256, "03": 3969, "04": 3703, "07": 2704, "08": 8112, "11": 529, "12": 1587}
IDENTITY = ("id", "formula", "A", "B", "X", "a_eq_b")


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def key(row: dict[str, str]) -> tuple[str, str, str]:
    return row["A"], row["B"], row["X"]


def main() -> None:
    manifest = json.loads((FINAL / "FINAL_MANIFEST.json").read_text(encoding="utf-8"))
    data: dict[str, list[dict[str, str]]] = {}
    headers: dict[str, list[str]] = {}
    hashes: dict[str, str] = {}
    for code, name in FILES.items():
        path = DATA / name
        headers[code], data[code] = read_csv(path)
        hashes[code] = sha256(path)
        assert len(data[code]) == EXPECTED_ROWS[code]
        assert hashes[code] == manifest["inputs"][code]["sha256"]
        keys = [key(row) for row in data[code]]
        ids = [int(row["id"]) for row in data[code]]
        assert len(keys) == len(set(keys)) and len(ids) == len(set(ids))

    full = data["02"] + data["03"] + data["04"]
    full_keys = {key(row) for row in full}
    axes_a = {row["A"] for row in full}
    axes_b = {row["B"] for row in full}
    axes_x = {row["X"] for row in full}
    assert len(full) == len(full_keys) == 18928
    assert len(axes_a) == len(axes_b) == 52 and axes_a == axes_b and len(axes_x) == 7
    assert full_keys == {(a, b, x) for a in axes_a for b in axes_b for x in axes_x}

    train_keys = {key(row) for row in data["02"] + data["03"]}
    overlap = {code: len({key(row) for row in data[code]} & train_keys) for code in ("04", "07", "08", "11", "12")}
    assert overlap == {"04": 0, "07": 2175, "08": 6525, "11": 0, "12": 0}

    holdout_reverse = [row for row in data["04"] if (row["B"], row["A"], row["X"]) in train_keys]
    reverse_pairs = {(row["A"], row["B"]) for row in holdout_reverse}

    pred_path = FINAL / "predictions" / "q1_holdout_predictions.csv"
    pred_header, predictions = read_csv(pred_path)
    assert pred_header == [*IDENTITY, "V_hat", "pool", "model_version", "source_pool"]
    assert len(predictions) == len(data["04"]) == 3703
    assert all(tuple(pred[field] for field in IDENTITY) == tuple(src[field] for field in IDENTITY)
               for pred, src in zip(predictions, data["04"]))
    assert len({int(row["id"]) for row in predictions}) == 3703
    assert {row["model_version"] for row in predictions} == {"q1_v2_planc_c5_bag5"}
    assert {row["pool"] for row in predictions} == {"04"} == {row["source_pool"] for row in predictions}
    values = [float(row["V_hat"]) for row in predictions]
    assert all(math.isfinite(value) and value >= 0 for value in values)
    assert sha256(pred_path) == manifest["official_predictions"][pred_path.name]["sha256"]

    labeled = data["02"] + data["03"]
    zeros = sum(float(row["gap"]) == 0.0 for row in labeled)
    blank_gaps = sum(row["gap"].strip() == "" for row in labeled)
    maximum_v_residual = 0.0
    for row in labeled:
        e_form, gap, vbm, cbm = map(float, (row["e_form"], row["gap"], row["vbm"], row["cbm"]))
        terms = (
            max(0.0, (e_form - 0.21) / 0.5) ** 2,
            max(0.0, (1.4 - gap) / 0.5) ** 2,
            max(0.0, (gap - 3.1) / 0.5) ** 2,
            max(0.0, (5.73 - vbm) / 0.5) ** 2,
            max(0.0, (cbm - 4.50) / 0.5) ** 2,
        )
        maximum_v_residual = max(maximum_v_residual, abs(sum(terms) - float(row["V"])))

    result = {
        "method": "Python standard-library file checks; no model fitting or solver execution.",
        "dataset": {
            "full_rows": len(full),
            "full_unique_compositions": len(full_keys),
            "axis_sizes": {"A": len(axes_a), "B": len(axes_b), "X": len(axes_x)},
            "a_equals_b_rows": sum(row["A"] == row["B"] for row in full),
            "row_counts": {code: len(rows) for code, rows in data.items()},
            "sha256_matches_final_manifest": True,
        },
        "overlap_with_02_plus_03": overlap,
        "holdout_04_reverse_orientation_overlap": {
            "rows": len(holdout_reverse),
            "ordered_pairs": len(reverse_pairs),
            "fraction_of_04": len(holdout_reverse) / len(data["04"]),
            "interpretation": "Correlated reverse orientation, not exact-row leakage; A and B are distinct ordered sites.",
        },
        "target_checks_on_labeled_02_plus_03": {
            "rows": len(labeled),
            "gap_zero_rows": zeros,
            "blank_gap_rows": blank_gaps,
            "maximum_recomputed_V_residual": maximum_v_residual,
        },
        "q1_04_delivery": {
            "path": str(pred_path.relative_to(ROOT)),
            "rows": len(predictions),
            "columns": pred_header,
            "identity_and_order_match_source_04": True,
            "unique_ids": len({int(row["id"]) for row in predictions}),
            "finite_nonnegative_predictions": True,
            "model_version": "q1_v2_planc_c5_bag5",
            "sha256": sha256(pred_path),
            "sha256_matches_final_manifest": True,
            "top1": {
                "id": int(predictions[values.index(min(values))]["id"]),
                "formula": predictions[values.index(min(values))]["formula"],
                "V_hat": min(values),
            },
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
