#!/usr/bin/env python3
"""Independent, read-only Q3 energy audit using only the Python standard library."""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import math
import struct
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
FAMILIES = ("O3", "NO2", "FO2")
N_U = 156
N_B = 52
N_LOGICAL = 208
N_SPINS = 209


@dataclass(frozen=True)
class Array:
    shape: tuple[int, ...]
    descr: str
    data: tuple

    def at(self, *indices: int):
        if not self.shape:
            return self.data[0]
        flat = 0
        stride = 1
        for size, index in zip(reversed(self.shape), reversed(indices)):
            flat += index * stride
            stride *= size
        return self.data[flat]


def read_npy_blob(blob: bytes) -> Array:
    if blob[:6] != b"\x93NUMPY":
        raise ValueError("Not an NPY file")
    major = blob[6]
    if major == 1:
        header_len = struct.unpack("<H", blob[8:10])[0]
        start = 10
    elif major in (2, 3):
        header_len = struct.unpack("<I", blob[8:12])[0]
        start = 12
    else:
        raise ValueError(f"Unsupported NPY version {major}")
    header = ast.literal_eval(blob[start : start + header_len].decode("latin1"))
    if header["fortran_order"]:
        raise ValueError("Fortran-order NPY is outside this audit")
    shape = tuple(header["shape"])
    count = math.prod(shape) if shape else 1
    descr = header["descr"]
    payload = blob[start + header_len :]
    formats = {
        "|b1": ("?", 1),
        "|i1": ("b", 1),
        "|u1": ("B", 1),
        "<i2": ("h", 2),
        "<i4": ("i", 4),
        "<i8": ("q", 8),
        "<f4": ("f", 4),
        "<f8": ("d", 8),
    }
    if descr.startswith("<U"):
        characters = int(descr[2:])
        width = characters * 4
        expected = count * width
        if len(payload) != expected:
            raise ValueError(f"NPY payload length {len(payload)} != {expected}")
        values = tuple(
            payload[i * width : (i + 1) * width].decode("utf-32-le").rstrip("\x00")
            for i in range(count)
        )
        return Array(shape, descr, values)
    if descr not in formats:
        raise ValueError(f"Unsupported NPY dtype {descr}")
    code, width = formats[descr]
    expected = count * width
    if len(payload) != expected:
        raise ValueError(f"NPY payload length {len(payload)} != {expected}")
    values = struct.unpack(f"<{count}{code}", payload)
    return Array(shape, descr, tuple(values))


def read_npy(path: Path) -> Array:
    return read_npy_blob(path.read_bytes())


def read_npz(path: Path) -> dict[str, Array]:
    with zipfile.ZipFile(path) as archive:
        return {
            Path(name).stem: read_npy_blob(archive.read(name))
            for name in archive.namelist()
            if name.endswith(".npy")
        }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_int_matrix(path: Path) -> list[list[int]]:
    with path.open(encoding="utf-8", newline="") as stream:
        matrix = [[int(value) for value in row] for row in csv.reader(stream)]
    if not matrix or any(len(row) != len(matrix) for row in matrix):
        raise ValueError(f"Non-square matrix: {path}")
    return matrix


def flat_matrix(array: Array) -> list[list[float]]:
    if len(array.shape) != 2 or array.shape[0] != array.shape[1]:
        raise ValueError(f"Expected square array, got {array.shape}")
    n = array.shape[0]
    return [list(array.data[i * n : (i + 1) * n]) for i in range(n)]


def matrix_stats(matrix: list[list[float]], dtype: str) -> dict:
    n = len(matrix)
    values = [value for row in matrix for value in row]
    return {
        "shape": [n, n],
        "dtype": dtype,
        "min_coefficient": min(values),
        "max_coefficient": max(values),
        "max_abs_coefficient": max(abs(value) for value in values),
        "symmetric": all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n)),
        "zero_diagonal": all(matrix[i][i] == 0 for i in range(n)),
    }


def max_matrix_difference(left: list[list[float]], right: list[list[float]]) -> float:
    return max(abs(a - b) for row_a, row_b in zip(left, right) for a, b in zip(row_a, row_b))


def quadratic(matrix: list[list[float]], vector: list[int]) -> float:
    return sum(
        vector[i] * matrix[i][j] * vector[j]
        for i in range(len(vector))
        for j in range(len(vector))
    )


def qubo_energy(matrix: list[list[float]], bits: list[int], offset: float) -> float:
    active = [i for i, bit in enumerate(bits) if bit]
    return offset + sum(matrix[i][j] for i in active for j in active)


def derive_ising(qubo: list[list[float]]) -> tuple[list[list[float]], float]:
    n = len(qubo)
    j_matrix = [[0.0] * (n + 1) for _ in range(n + 1)]
    fields = [qubo[i][i] / 2.0 for i in range(n)]
    bias = sum(qubo[i][i] for i in range(n)) / 2.0
    for i in range(n):
        for k in range(i + 1, n):
            value = qubo[i][k]
            fields[i] += value / 4.0
            fields[k] += value / 4.0
            j_matrix[i][k] = j_matrix[k][i] = -value / 8.0
            bias += value / 4.0
    for i, field in enumerate(fields):
        j_matrix[i][n] = j_matrix[n][i] = -field / 2.0
    return j_matrix, bias


def to_spins(bits: list[int], reference: int = 1) -> list[int]:
    return [(2 * bit - 1) * reference for bit in bits] + [reference]


def decode(spins: list[int]) -> list[int]:
    reference = spins[-1]
    return [(spin * reference + 1) // 2 for spin in spins[:-1]]


def fast_two_flip_energies(matrix: list[list[float]], coordinates: list[tuple[int, int]]) -> list[float]:
    base = [-1] * N_LOGICAL + [1]
    field = [sum(row[j] * base[j] for j in range(N_SPINS)) for row in matrix]
    base_form = sum(base[i] * field[i] for i in range(N_SPINS))
    energies = []
    for u_index, b_index in coordinates:
        v = N_U + b_index
        form = (
            base_form
            - 4 * base[u_index] * field[u_index]
            - 4 * base[v] * field[v]
            + 8 * base[u_index] * matrix[u_index][v] * base[v]
        )
        energies.append(-form)
    return energies


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def build_pool_maps() -> tuple[dict[str, list[tuple[int, int]]], dict[str, dict[tuple[int, int], dict]]]:
    rows08 = read_rows(ROOT / "handoff/v2/q3_pool_predictions.csv")
    rows12 = read_rows(ROOT / "handoff/v2/q3_blind_predictions.csv")
    a_axis = sorted({row["A"] for row in rows08})
    b_axis = sorted({row["B"] for row in rows08})
    ax_index = {
        (a, family): i
        for i, (a, family) in enumerate((a, family) for a in a_axis for family in FAMILIES)
    }
    b_index = {b: i for i, b in enumerate(b_axis)}
    if (len(a_axis), len(b_axis)) != (52, 52):
        raise ValueError("Unexpected Q3 axes")
    maps = {}
    coords = {}
    for code, rows in (("08", rows08), ("12", rows12)):
        mapping = {(ax_index[row["A"], row["X"]], b_index[row["B"]]): row for row in rows}
        if len(mapping) != len(rows):
            raise ValueError(f"Duplicate coordinates in pool {code}")
        maps[code] = mapping
        coords[code] = sorted(mapping)
    return coords, maps


def mask_coordinates(mask: Array) -> list[tuple[int, int]]:
    if mask.shape != (N_U, N_B):
        raise ValueError(f"Unexpected legal mask {mask.shape}")
    return [(i, j) for i in range(N_U) for j in range(N_B) if mask.at(i, j)]


def decode_samples(
    samples: Array,
    reported: Array,
    matrix: list[list[int]],
    pool_map: dict[tuple[int, int], dict],
) -> tuple[list[dict], float]:
    if samples.shape != (10, N_SPINS) or reported.shape not in ((10,), (10, 1)):
        raise ValueError(f"Unexpected hardware arrays {samples.shape}, {reported.shape}")
    rows = []
    max_residual = 0.0
    for sample_index in range(10):
        spins = [int(samples.at(sample_index, j)) for j in range(N_SPINS)]
        if set(spins) - {-1, 1}:
            raise ValueError("Non-spin value in raw hardware sample")
        energy = -quadratic(matrix, spins)
        reported_energy = float(reported.data[sample_index])
        max_residual = max(max_residual, abs(energy - reported_energy))
        bits = decode(spins)
        count_u = sum(bits[:N_U])
        count_b = sum(bits[N_U:])
        one_hot = count_u == 1 and count_b == 1
        candidate = None
        if one_hot:
            coordinate = (bits[:N_U].index(1), bits[N_U:].index(1))
            candidate = pool_map.get(coordinate)
        rows.append(
            {
                "sample_index": sample_index,
                "reference_spin": spins[-1],
                "energy": int(energy) if energy == int(energy) else energy,
                "reported_energy": reported_energy,
                "count_U": count_u,
                "count_B": count_b,
                "one_hot": one_hot,
                "legal": candidate is not None,
                "id": int(candidate["id"]) if candidate else None,
                "formula": candidate["formula"] if candidate else None,
                "A": candidate["A"] if candidate else None,
                "B": candidate["B"] if candidate else None,
                "X": candidate["X"] if candidate else None,
                "V_hat": float(candidate["V_hat"]) if candidate else None,
            }
        )
    return rows, max_residual


def toy_check() -> dict:
    cost = [[0.1, 0.8], [0.4, 0.6]]
    penalty = 2.0
    q = [[0.0] * 4 for _ in range(4)]
    for start in (0, 2):
        q[start][start] = q[start + 1][start + 1] = -penalty
        q[start][start + 1] = 2 * penalty
    for i in range(2):
        for j in range(2):
            q[i][2 + j] = cost[i][j]
    offset = 2 * penalty
    j_matrix, bias = derive_ising(q)
    max_qubo = 0.0
    max_ising = 0.0
    checks = 0
    for state in range(16):
        bits = [(state >> i) & 1 for i in range(4)]
        direct = (
            sum(cost[i][j] * bits[i] * bits[2 + j] for i in range(2) for j in range(2))
            + penalty * (sum(bits[:2]) - 1) ** 2
            + penalty * (sum(bits[2:]) - 1) ** 2
        )
        q_energy = qubo_energy(q, bits, offset)
        max_qubo = max(max_qubo, abs(q_energy - direct))
        for reference in (-1, 1):
            spins = to_spins(bits, reference)
            recovered = -quadratic(j_matrix, spins) + bias + offset
            max_ising = max(max_ising, abs(recovered - direct))
            checks += 1
    return {"states_checked": checks, "max_qubo_residual": max_qubo, "max_ising_residual": max_ising}


def legal_summary(
    energies: list[float],
    coordinates: list[tuple[int, int]],
    pool_map: dict[tuple[int, int], dict],
) -> dict:
    minimum = min(energies)
    optimum_positions = [i for i, energy in enumerate(energies) if energy == minimum]
    return {
        "legal_states": len(energies),
        "minimum_energy": int(minimum) if minimum == int(minimum) else minimum,
        "maximum_energy": int(max(energies)) if max(energies) == int(max(energies)) else max(energies),
        "distinct_energies": len(set(energies)),
        "optimum_ids": [int(pool_map[coordinates[i]]["id"]) for i in optimum_positions],
        "optimum_formulas": [pool_map[coordinates[i]]["formula"] for i in optimum_positions],
        "optimum_v_hat": [float(pool_map[coordinates[i]]["V_hat"]) for i in optimum_positions],
    }


def main() -> None:
    baseline = ROOT / "experiments/q3/pool_08"
    followup = ROOT / "experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6"
    coordinates, pool_maps = build_pool_maps()

    qubo_npz = read_npz(baseline / "q3_qubo.npz")
    float_npz = read_npz(baseline / "ising_float.npz")
    int_npz = read_npz(baseline / "ising_int8.npz")
    q_matrix = flat_matrix(qubo_npz["Q"])
    q_offset = float(qubo_npz["offset"].data[0])
    j_float = flat_matrix(float_npz["J"])
    bias_float = float(float_npz["bias"].data[0])
    ising_offset = float(float_npz["qubo_offset"].data[0])
    coords08 = coordinates["08"]
    if coords08 != mask_coordinates(qubo_npz["legal_mask"]):
        raise ValueError("Pool 08 prediction coordinates differ from QUBO legal mask")

    derived_j, derived_bias = derive_ising(q_matrix)
    q_energies = []
    q_residuals = []
    for u_index, b_index in coords08:
        v = N_U + b_index
        energy = q_matrix[u_index][u_index] + q_matrix[v][v] + q_matrix[u_index][v] + q_offset
        q_energies.append(energy)
        q_residuals.append(abs(energy - float(qubo_npz["scaled_cost"].at(u_index, b_index))))
    float_ising = fast_two_flip_energies(j_float, coords08)
    float_recovered_residual = max(
        abs(q_energy - (ising_energy + bias_float + ising_offset))
        for q_energy, ising_energy in zip(q_energies, float_ising)
    )

    baseline_matrix_path = baseline / "ising_hardware_int8.csv"
    baseline_matrix = load_int_matrix(baseline_matrix_path)
    baseline_legal = fast_two_flip_energies(baseline_matrix, coords08)
    recommended = flat_matrix(int_npz["recommended"])
    if max_matrix_difference(baseline_matrix, recommended) != 0:
        raise ValueError("Baseline CSV and recommended int8 NPZ differ")
    certified_scale = float(int_npz["recommended_scale"].data[0])
    certified_bias = float(int_npz["bias"].data[0])
    certified_offset = float(int_npz["offset"].data[0])
    matched_qubo = flat_matrix(int_npz["matched_qubo"])
    certified_legal_residual = max(
        abs(
            energy / certified_scale
            + certified_bias
            + certified_offset
            - float(int_npz["quantized_cost"].at(u_index, b_index))
        )
        for energy, (u_index, b_index) in zip(baseline_legal, coords08)
    )

    baseline_samples = read_npy(baseline / "spqc_hardware/raw_spins.npy")
    baseline_reported = read_npy(baseline / "spqc_hardware/raw_reported_energies.npy")
    baseline_decoded, baseline_reported_residual = decode_samples(
        baseline_samples, baseline_reported, baseline_matrix, pool_maps["08"]
    )
    baseline_raw_recovery_residual = 0.0
    for row in baseline_decoded:
        spins = [int(baseline_samples.at(row["sample_index"], j)) for j in range(N_SPINS)]
        bits = decode(spins)
        recovered = row["energy"] / certified_scale + certified_bias + certified_offset
        expected = qubo_energy(matched_qubo, bits, certified_offset)
        baseline_raw_recovery_residual = max(baseline_raw_recovery_residual, abs(recovered - expected))

    baseline_forms = [-energy for energy in baseline_legal]
    wrong_summary_expression = -min(baseline_forms)
    correct_summary_expression = min(-value for value in baseline_forms)

    gap_matrix08_path = followup / "pool_08/ising_hardware_int8.csv"
    gap_matrix12_path = followup / "pool_12/ising_hardware_int8.csv"
    gap_matrix08 = load_int_matrix(gap_matrix08_path)
    gap_matrix12 = load_int_matrix(gap_matrix12_path)
    if gap_matrix08 != gap_matrix12:
        raise ValueError("Gap16 Pool 08 and Pool 12 matrices differ")
    gap_npz08 = read_npz(followup / "pool_08/q3_qubo.npz")
    gap_npz12 = read_npz(followup / "pool_12/q3_qubo.npz")
    coords_gap08 = mask_coordinates(gap_npz08["legal_mask"])
    coords_gap12 = mask_coordinates(gap_npz12["legal_mask"])
    if coords_gap08 != coordinates["08"] or coords_gap12 != coordinates["12"]:
        raise ValueError("Gap16 legal masks differ from prediction pools")
    gap_legal08 = fast_two_flip_energies(gap_matrix08, coords_gap08)
    gap_legal12 = fast_two_flip_energies(gap_matrix12, coords_gap12)
    gap_samples = read_npy(followup / "pool_08/spqc_hardware/raw_spins.npy")
    gap_reported = read_npy(followup / "pool_08/spqc_hardware/raw_reported_energies.npy")
    gap_decoded08, gap_residual08 = decode_samples(gap_samples, gap_reported, gap_matrix08, pool_maps["08"])
    gap_decoded12, gap_residual12 = decode_samples(gap_samples, gap_reported, gap_matrix12, pool_maps["12"])
    hits08 = [row["sample_index"] for row in gap_decoded08 if row["id"] == 13153]
    hits12 = [row["sample_index"] for row in gap_decoded12 if row["id"] == 13153]

    min_baseline_sample = min(baseline_decoded, key=lambda row: row["energy"])
    min_baseline_recovered = (
        min_baseline_sample["energy"] / certified_scale + certified_bias + certified_offset
    )
    result = {
        "status": "PASS",
        "repository_commit": "803a83274f87c0f8ec50cc45d97819ed68575978",
        "toy_conversion": toy_check(),
        "baseline": {
            "matrix": {
                "path": baseline_matrix_path.relative_to(ROOT).as_posix(),
                "sha256": sha256(baseline_matrix_path),
                **matrix_stats(baseline_matrix, "int8 coefficients parsed as integers"),
            },
            "qubo": {
                "path": "experiments/q3/pool_08/q3_qubo.npz",
                "shape": list(qubo_npz["Q"].shape),
                "dtype": qubo_npz["Q"].descr,
                "offset": q_offset,
                "min_coefficient": min(qubo_npz["Q"].data),
                "max_coefficient": max(qubo_npz["Q"].data),
                "lower_triangle_nonzero": sum(
                    q_matrix[i][j] != 0 for i in range(N_LOGICAL) for j in range(i)
                ),
                "legal_states_checked": len(coords08),
                "max_abs_legal_residual": max(q_residuals),
            },
            "float_ising": {
                "path": "experiments/q3/pool_08/ising_float.npz",
                **matrix_stats(j_float, float_npz["J"].descr),
                "bias": bias_float,
                "qubo_offset": ising_offset,
                "derived_matrix_max_abs_difference": max_matrix_difference(j_float, derived_j),
                "derived_bias_abs_difference": abs(bias_float - derived_bias),
                "max_abs_qubo_recovery_residual": float_recovered_residual,
            },
            "certified_int8": {
                "scale": certified_scale,
                "bias": certified_bias,
                "offset": certified_offset,
                "max_abs_legal_recovery_residual": certified_legal_residual,
                "max_abs_raw_sample_recovery_residual": baseline_raw_recovery_residual,
                "legal_enumeration": legal_summary(baseline_legal, coords08, pool_maps["08"]),
            },
            "summary_expression_trace": {
                "source": "v2_2/run_quantum_and_p0_audit.py:245",
                "stored_expression": "int(-energy(b_mat, spins08).min())",
                "stored_expression_result": int(wrong_summary_expression),
                "mathematical_minimum_expression": "int((-energy(b_mat, spins08)).min())",
                "mathematical_minimum_result": int(correct_summary_expression),
            },
            "hardware": {
                "raw_samples": 10,
                "raw_spins_sha256": sha256(baseline / "spqc_hardware/raw_spins.npy"),
                "max_reported_energy_residual": baseline_reported_residual,
                "legal_samples": sum(row["legal"] for row in baseline_decoded),
                "minimum_sample": min_baseline_sample,
                "minimum_sample_recovered_qubo_cost": min_baseline_recovered,
                "samples": baseline_decoded,
            },
        },
        "gap16": {
            "matrix": {
                "pool_08_path": gap_matrix08_path.relative_to(ROOT).as_posix(),
                "pool_12_path": gap_matrix12_path.relative_to(ROOT).as_posix(),
                "pool_08_sha256": sha256(gap_matrix08_path),
                "pool_12_sha256": sha256(gap_matrix12_path),
                "identical_bytes": gap_matrix08_path.read_bytes() == gap_matrix12_path.read_bytes(),
                **matrix_stats(gap_matrix08, "int8 coefficients parsed as integers"),
            },
            "pool_08_legal_enumeration": legal_summary(gap_legal08, coords_gap08, pool_maps["08"]),
            "pool_12_legal_enumeration": legal_summary(gap_legal12, coords_gap12, pool_maps["12"]),
            "hardware": {
                "shared_raw_spins_path": "experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/pool_08/spqc_hardware/raw_spins.npy",
                "raw_spins_sha256": sha256(followup / "pool_08/spqc_hardware/raw_spins.npy"),
                "raw_samples": 10,
                "pool_08_legal": sum(row["legal"] for row in gap_decoded08),
                "pool_12_legal": sum(row["legal"] for row in gap_decoded12),
                "pool_08_hit_indices": hits08,
                "pool_12_hit_indices": hits12,
                "same_hit_indices": sorted(set(hits08) & set(hits12)),
                "max_reported_energy_residual_08": gap_residual08,
                "max_reported_energy_residual_12": gap_residual12,
                "pool_08_samples": gap_decoded08,
                "pool_12_samples": gap_decoded12,
            },
        },
    }
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2, allow_nan=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
