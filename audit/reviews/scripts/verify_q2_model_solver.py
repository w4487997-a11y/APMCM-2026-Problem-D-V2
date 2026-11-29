#!/usr/bin/env python3
"""Independent, standard-library-only verification of the formal Q2 artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
Q2 = ROOT / "experiments" / "q2"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_matrix(path: Path) -> list[list[int]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [[int(value) for value in row] for row in csv.reader(handle)]


def ising_energy(matrix: list[list[int]], spins: list[int]) -> int:
    # Project convention: E = -s^T J s. The stored matrix is symmetric, so the
    # double sum intentionally includes both off-diagonal halves.
    return -sum(
        spins[i] * value * spins[j]
        for i, row in enumerate(matrix)
        for j, value in enumerate(row)
    )


def verify_pool(pool: str) -> dict[str, object]:
    base = Q2 / f"pool_{pool}"
    matrix_path = base / "ising_hardware_int8.csv"
    mapping = json.loads((base / "q2_mapping.json").read_text(encoding="utf-8"))
    precision = json.loads((base / "precision_selection.json").read_text(encoding="utf-8"))
    matrix = load_matrix(matrix_path)
    variables = mapping["variables"]
    variable_index = {item["variable"]: index for index, item in enumerate(variables)}

    assert len(matrix) == 105 and all(len(row) == 105 for row in matrix)
    assert all(matrix[i][j] == matrix[j][i] for i in range(105) for j in range(105))
    assert len(variables) == 104

    rows = list(csv.DictReader((base / "q2_oracle.csv").open(encoding="utf-8", newline="")))
    energies: list[tuple[int, dict[str, str]]] = []
    for row in rows:
        spins = [-1] * 105
        spins[variable_index[f"A_{row['A']}"]] = 1
        spins[variable_index[f"B_{row['B']}"]] = 1
        spins[104] = 1
        energies.append((ising_energy(matrix, spins), row))

    minimum = min(value for value, _ in energies)
    minimizers = [row for value, row in energies if value == minimum]
    level_counts = Counter(value for value, _ in energies)
    selected = precision["selected"]

    decoded_path = base / "spqc_hardware" / "decoded_spqc_samples.csv"
    decoded = list(csv.DictReader(decoded_path.open(encoding="utf-8", newline="")))
    legal = [row for row in decoded if row["legal"] == "True"]
    hits = [row for row in decoded if row["hit_oracle"] == "True"]

    assert minimum == int(selected["legal_min_ising_energy"])
    assert len(minimizers) == int(selected["legal_optima"])
    assert len(level_counts) == int(selected["distinct_legal_energies"])
    assert minimizers[0]["id"] == "13153"
    assert minimizers[0]["formula"] == "LaTiO2N"
    assert minimizers[0]["X"] == "NO2"

    return {
        "pool": pool,
        "matrix_path": str(matrix_path.relative_to(ROOT)),
        "matrix_sha256": sha256(matrix_path),
        "matrix_shape": [105, 105],
        "matrix_symmetric": True,
        "coefficient_min": min(map(min, matrix)),
        "coefficient_max": max(map(max, matrix)),
        "binary_variables": 104,
        "ising_spins": 105,
        "fixed_X": sorted({row["X"] for row in rows}),
        "legal_candidates": len(rows),
        "a_equals_b_candidates": sum(row["a_eq_b"] == "1" for row in rows),
        "independent_legal_min_ising_energy": minimum,
        "legal_minimizer_count": len(minimizers),
        "distinct_legal_energies": len(level_counts),
        "minimizer": {
            "id": int(minimizers[0]["id"]),
            "formula": minimizers[0]["formula"],
            "A": minimizers[0]["A"],
            "B": minimizers[0]["B"],
            "X": minimizers[0]["X"],
            "V_hat": float(minimizers[0]["V_hat"]),
        },
        "spqc_decoded_samples": len(decoded),
        "spqc_legal_samples": len(legal),
        "spqc_oracle_hits": len(hits),
        "spqc_hit_sample_indices": [int(row["sample_index"]) for row in hits],
    }


def main() -> None:
    result = {
        "method": "Independent CSV reconstruction; E=-s^T J s; no project energy function or solver invoked.",
        "pools": [verify_pool("07"), verify_pool("11")],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
