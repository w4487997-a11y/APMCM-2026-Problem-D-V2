"""Kaiwu SDK 1.4.3 local precheck & parity verification for V2.2 formal + V2.1 supplementary matrices (ZERO SPQC submissions)."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import kaiwu as kw
import numpy as np

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_matrix_precision(name: str, csv_path: Path, expected_spins: int):
    assert csv_path.exists(), f"Missing matrix CSV: {csv_path}"
    mat64 = np.loadtxt(csv_path, delimiter=",", dtype=np.int64)
    assert mat64.shape == (expected_spins, expected_spins), f"Wrong shape {mat64.shape}"
    assert np.array_equal(mat64, mat64.T), f"Matrix {name} is asymmetric"
    assert np.all(np.diag(mat64) == 0), f"Matrix {name} has nonzero diagonal"
    assert int(mat64.min()) >= -128 and int(mat64.max()) <= 127, f"Matrix {name} exceeds int8 bounds"

    # SDK bit8 adjustment check using int64 submission array (matches spqc runner contract)
    res64 = kw.preprocess.adjust_ising_matrix_precision(mat64, bit_width=8)
    int64_unchanged = np.array_equal(res64[0] if isinstance(res64, tuple) else res64, mat64)
    assert int64_unchanged, f"Kaiwu adjust_ising_matrix_precision mutated int64 matrix {name}"

    mat8 = mat64.astype(np.int8)
    try:
        res8 = kw.preprocess.adjust_ising_matrix_precision(mat8, bit_width=8)
        int8_unchanged = np.array_equal(res8[0] if isinstance(res8, tuple) else res8, mat8)
    except Exception:
        int8_unchanged = False

    return {
        "name": name,
        "sha256": sha256_file(csv_path),
        "spins": expected_spins,
        "min_coeff": int(mat64.min()),
        "max_coeff": int(mat64.max()),
        "int64_precheck_ok": bool(int64_unchanged),
        "int8_precheck_ok": bool(int8_unchanged),
    }


def main():
    kw.license.verify_license(209)
    targets = [
        ("q2_07_certified_int8", V22_ROOT / "experiments" / "q2" / "pool_07" / "ising_hardware_int8.csv", 105),
        ("q2_11_certified_int8", V22_ROOT / "experiments" / "q2" / "pool_11" / "ising_hardware_int8.csv", 105),
        ("q3_baseline_gap4", V22_ROOT / "experiments" / "q3" / "pool_08" / "ising_hardware_int8.csv", 209),
        ("q3_primary_gap16_b6", V22_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6" / "pool_08" / "ising_hardware_int8.csv", 209),
        ("v21_supp_L3_a4_b32", V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "candidates" / "v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1.csv", 209),
        ("v21_supp_L2_a3_b28_x4", V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "candidates" / "v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4.csv", 209),
        ("v21_supp_vcap002_L2", V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "candidates" / "v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10.csv", 209),
    ]
    results = []
    for name, path, spins in targets:
        r = check_matrix_precision(name, path, spins)
        results.append(r)
        print(f"KAIWU_PRECHECK {r['name']:24s} | spins={r['spins']} [{r['min_coeff']},{r['max_coeff']}] | int64_ok={r['int64_precheck_ok']} int8_ok={r['int8_precheck_ok']}")

    out_path = V22_ROOT / "experiments" / "final_integration" / "kaiwu_precheck_v22.json"
    out_path.write_text(json.dumps({"sdk_version": getattr(kw, "__version__", "unknown"), "license_209_ok": True, "spqc_submitted": False, "matrices": results}, indent=2), encoding="utf-8")
    print(f"KAIWU_PRECHECK PASS ({len(results)} matrices verified; spqc_submitted=False)")


if __name__ == "__main__":
    main()
