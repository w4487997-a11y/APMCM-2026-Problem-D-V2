"""SPQC real-hardware preflight, submission, polling, and decoding for Q2/Q3 V2."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np


V2_ROOT = Path(__file__).resolve().parent.parent
BJ_TZ = timezone(timedelta(hours=8))

POOL_SPECS: dict[str, dict[str, Any]] = {
    "07": {
        "question": "q2",
        "pool": "07",
        "dir": V2_ROOT / "experiments" / "q2" / "pool_07",
        "task_name": "apmcm_d_v2_q2_07",
        "expected_matrix_sha256": "7691364cd5b04465dd88af9e459c6a0bccfd406f6279ed4030dfe1555e89ea22",
        "spins": 105,
        "logical_vars": 104,
        "group1_size": 52,
        "group2_size": 52,
        "qubo_npz": "q2_qubo.npz",
        "mapping_json": "q2_mapping.json",
        "oracle_csv": "q2_oracle.csv",
        "oracle_ising_energy": -10510.0,
        "oracle_id": "13153",
        "oracle_tuple": ("La", "Ti", "NO2"),
    },
    "11": {
        "question": "q2",
        "pool": "11",
        "dir": V2_ROOT / "experiments" / "q2" / "pool_11",
        "task_name": "apmcm_d_v2_q2_11",
        "expected_matrix_sha256": "809f80ab4f4cbe3a4d6a366f023b01f1b6a2413bb7f767d1e21a7913423bc0c4",
        "spins": 105,
        "logical_vars": 104,
        "group1_size": 52,
        "group2_size": 52,
        "qubo_npz": "q2_qubo.npz",
        "mapping_json": "q2_mapping.json",
        "oracle_csv": "q2_oracle.csv",
        "oracle_ising_energy": -11238.0,
        "oracle_id": "13153",
        "oracle_tuple": ("La", "Ti", "NO2"),
    },
    "08": {
        "question": "q3",
        "pool": "08",
        "dir": V2_ROOT / "experiments" / "q3" / "pool_08",
        "task_name": "apmcm_d_v2_q3_08",
        "expected_matrix_sha256": "3cfd67dc209b6b8273cf98d138287541d90f109c99aae393e4c8094b755bed8e",
        "spins": 209,
        "logical_vars": 208,
        "group1_size": 156,
        "group2_size": 52,
        "qubo_npz": "q3_qubo.npz",
        "mapping_json": "q3_mapping.json",
        "oracle_csv": "q3_oracle.csv",
        "oracle_ising_energy": -14310.0,
        "oracle_id": "13153",
        "oracle_tuple": ("La", "Ti", "NO2"),
    },
    "12": {
        "question": "q3",
        "pool": "12",
        "dir": V2_ROOT / "experiments" / "q3" / "pool_12",
        "task_name": "apmcm_d_v2_q3_12",
        "expected_matrix_sha256": "3cfd67dc209b6b8273cf98d138287541d90f109c99aae393e4c8094b755bed8e",
        "spins": 209,
        "logical_vars": 208,
        "group1_size": 156,
        "group2_size": 52,
        "qubo_npz": "q3_qubo.npz",
        "mapping_json": "q3_mapping.json",
        "oracle_csv": "q3_oracle.csv",
        "oracle_ising_energy": -14310.0,
        "oracle_id": "13153",
        "oracle_tuple": ("La", "Ti", "NO2"),
    },
}

STATUS_CODE_MAP = {
    "1000": "COMPLETED",
    "2001": "VALIDATING",
    "2002": "CALCULATING",
    "4001": "VALIDATE_FAILED",
    "10320": "TASK_DOES_NOT_EXISTS",
}

REDACTED_KEYS = {
    "token",
    "access_token",
    "refresh_token",
    "sdk_code",
    "license",
    "secret",
    "password",
    "cookie",
    "authorization",
}


def now_bj() -> str:
    """Return current Asia/Shanghai ISO-8601 timestamp."""
    return datetime.now(BJ_TZ).isoformat(timespec="seconds")


def file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest for a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json_atomic(path: Path, data: Any) -> None:
    """Atomically write strict JSON with UTF-8 encoding."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(
        dir=path.parent, mode="w", encoding="utf-8", delete=False
    ) as fh:
        tmp = Path(fh.name)
        try:
            fh.write(text)
            fh.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def sanitize_json_value(obj: Any, *, key_name: str = "") -> Any:
    """Convert responses into JSON-safe objects while redacting any sensitive keys or signed URL params."""
    if key_name and key_name.lower() in REDACTED_KEYS:
        return "[REDACTED]"
    if obj is None or isinstance(obj, (bool, int)):
        return obj
    if isinstance(obj, str):
        if key_name == "result" and "OSSAccessKeyId=" in obj and "?" in obj:
            base, _ = obj.split("?", 1)
            return f"{base}?[SIGNED_PARAMS_REDACTED]"
        return obj
    if isinstance(obj, float):
        if not np.isfinite(obj):
            raise ValueError(f"Non-finite float encountered in {key_name or 'response'}")
        return obj
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        val = float(obj)
        if not np.isfinite(val):
            raise ValueError(f"Non-finite numpy float encountered in {key_name or 'response'}")
        return val
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): sanitize_json_value(v, key_name=str(k)) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_json_value(v, key_name=key_name) for v in obj]
    return str(obj)


def _reset_and_set_checkpoint_dir(ckpt_dir: Path) -> None:
    """Reset Kaiwu CheckpointManager static maps and point save_dir to an isolated directory."""
    import kaiwu as kw

    ckpt_dir.mkdir(parents=True, exist_ok=True)
    kw.common.CheckpointManager.save_dir = str(ckpt_dir.resolve())
    kw.common.CheckpointManager._class_name_counter = {}
    kw.common.CheckpointManager._dict_obj_identity = {}


def load_ising_csv(csv_path: Path) -> np.ndarray:
    """Load integer Ising CSV strictly."""
    arr = np.loadtxt(csv_path, delimiter=",", dtype=np.int64)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1]:
        raise ValueError(f"Expected square 2D matrix in {csv_path}, got {arr.shape}")
    return arr


def _load_oracle_lookup(oracle_csv: Path) -> dict[tuple[str, str, str], dict[str, Any]]:
    """Build (A, B, X) -> row lookup from oracle CSV."""
    lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
    with oracle_csv.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["A"], row["B"], row["X"])
            lookup[key] = {
                "rank": int(row["rank"]),
                "id": str(row["id"]),
                "formula": str(row["formula"]),
                "A": row["A"],
                "B": row["B"],
                "X": row["X"],
                "a_eq_b": int(row["a_eq_b"]),
                "V_hat": float(row["V_hat"]),
                "scaled_cost": float(row["scaled_cost"]),
                "qubo_energy": float(row["qubo_energy"]),
            }
    return lookup


def _load_pool_axes(spec: dict[str, Any]) -> tuple[list[Any], list[str], int, np.ndarray]:
    """Load group1 labels, group2 B labels, ref_idx, and legal_mask for a pool."""
    pool_dir: Path = spec["dir"]
    qubo = np.load(pool_dir / spec["qubo_npz"], allow_pickle=False)
    ising_map = json.loads((pool_dir / "ising_mapping.json").read_text(encoding="utf-8"))
    ref_idx = int(ising_map["reference_index"])
    mapping = json.loads((pool_dir / spec["mapping_json"]).read_text(encoding="utf-8"))
    legal_mask = np.asarray(qubo["legal_mask"], dtype=bool)

    if spec["question"] == "q2":
        a_elems = [
            v["assignments"]["A"]
            for v in mapping["variables"]
            if "A" in v.get("assignments", {})
        ]
        b_elems = [
            v["assignments"]["B"]
            for v in mapping["variables"]
            if "B" in v.get("assignments", {})
        ]
        group1_labels: list[Any] = [(a, str(mapping["X"])) for a in a_elems]
    else:
        u_vars = [v for v in mapping["variables"] if v.get("group") == "U"]
        b_vars = [v for v in mapping["variables"] if v.get("group") == "B"]
        u_vars.sort(key=lambda v: int(v["index"]))
        b_vars.sort(key=lambda v: int(v["index"]))
        group1_labels = [(v["A"], v["X"]) for v in u_vars]
        b_elems = [v["B"] for v in b_vars]

    if len(group1_labels) != spec["group1_size"] or len(b_elems) != spec["group2_size"]:
        raise ValueError(
            f"Axis size mismatch for pool {spec['pool']}: {len(group1_labels)}, {len(b_elems)}"
        )
    if legal_mask.shape != (len(group1_labels), len(b_elems)):
        raise ValueError(
            f"legal_mask shape mismatch: {legal_mask.shape} vs ({len(group1_labels)}, {len(b_elems)})"
        )
    if ref_idx != spec["logical_vars"]:
        raise ValueError(f"Expected reference_index={spec['logical_vars']}, got {ref_idx}")
    return group1_labels, b_elems, ref_idx, legal_mask


def verify_oracle_spin_energies(
    spec: dict[str, Any],
    matrix: np.ndarray,
    group1_labels: list[Any],
    b_elems: list[str],
    ref_idx: int,
) -> dict[str, int]:
    """Independently confirm oracle spin configurations yield exact expected Ising energy."""
    oracle_a, oracle_b, oracle_x = spec["oracle_tuple"]
    idx1 = group1_labels.index((oracle_a, oracle_x))
    idx2 = spec["group1_size"] + b_elems.index(oracle_b)
    if ref_idx != matrix.shape[0] - 1:
        raise ValueError("Reference spin must be the last spin index")
    energies: dict[str, int] = {}
    for ref_val in (1, -1):
        s = np.full(matrix.shape[0], -ref_val, dtype=np.int64)
        s[ref_idx] = ref_val
        s[idx1] = ref_val
        s[idx2] = ref_val
        e = int(-((s @ matrix) * s).sum())
        energies[f"ref_{ref_val}"] = e
        if e != int(spec["oracle_ising_energy"]):
            raise ValueError(
                f"Pool {spec['pool']} oracle energy mismatch for ref={ref_val}: {e} != {spec['oracle_ising_energy']}"
            )
    return energies


def preflight_pool(pool: str, *, check_remote: bool = True) -> dict[str, Any]:
    """Run local + SDK license/precision preflight checks and optionally query remote status."""
    import kaiwu as kw

    if pool not in POOL_SPECS:
        raise KeyError(f"Unknown pool {pool}")
    spec = POOL_SPECS[pool]
    pool_dir: Path = spec["dir"]
    csv_path = pool_dir / "ising_hardware_int8.csv"
    actual_sha = file_sha256(csv_path)
    if actual_sha != spec["expected_matrix_sha256"]:
        raise ValueError(
            f"SHA-256 mismatch on {csv_path}: {actual_sha} != {spec['expected_matrix_sha256']}"
        )

    J = load_ising_csv(csv_path)
    if J.shape != (spec["spins"], spec["spins"]):
        raise ValueError(f"Unexpected shape {J.shape}")
    if not np.array_equal(J, J.T):
        raise ValueError("Matrix is not symmetric")
    if not np.all(np.diag(J) == 0):
        raise ValueError("Matrix diagonal is not zero")
    if int(J.min()) < -128 or int(J.max()) > 127:
        raise ValueError(f"Coefficients out of int8 range: [{J.min()}, {J.max()}]")

    adj = kw.preprocess.adjust_ising_matrix_precision(J, bit_width=8)
    if not np.array_equal(adj, J):
        raise ValueError("adjust_ising_matrix_precision altered hardware matrix")

    npz_int8 = np.load(pool_dir / "ising_int8.npz", allow_pickle=False)
    if not np.array_equal(npz_int8["recommended"], J):
        raise ValueError("ising_hardware_int8.csv differs from ising_int8.npz['recommended']")

    kw.license.verify_license(int(J.shape[0]))
    group1_labels, b_elems, ref_idx, legal_mask = _load_pool_axes(spec)
    oracle_energies = verify_oracle_spin_energies(spec, J, group1_labels, b_elems, ref_idx)

    remote_probe = None
    if check_remote:
        with tempfile.TemporaryDirectory() as tmpdir:
            _reset_and_set_checkpoint_dir(Path(tmpdir))
            opt = kw.cim.CIMOptimizer(
                task_name=spec["task_name"],
                wait=False,
                interval=1,
                task_mode=kw.cim.TaskMode.OPTIMIZATION,
            )
            remote_probe = sanitize_json_value(opt.get_task_result(J.astype(np.int64)))
            kw.common.CheckpointManager.save_dir = None

    spqc_dir = pool_dir / "spqc_hardware"
    record_path = spqc_dir / "submission_record.json"
    existing_record = (
        json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else None
    )

    return {
        "pool": pool,
        "task_name": spec["task_name"],
        "matrix_path": str(csv_path.relative_to(V2_ROOT)).replace("\\", "/"),
        "matrix_sha256": actual_sha,
        "matrix_bytes": csv_path.stat().st_size,
        "spins": int(J.shape[0]),
        "logical_variables": int(spec["logical_vars"]),
        "reference_spin_index": ref_idx,
        "min_coeff": int(J.min()),
        "max_coeff": int(J.max()),
        "sdk_int8_preflight_exact": True,
        "license_verified_for_spins": int(J.shape[0]),
        "legal_candidates": int(legal_mask.sum()),
        "oracle_spin_energies": oracle_energies,
        "remote_probe": remote_probe,
        "existing_local_status": None if existing_record is None else existing_record.get("status"),
    }


def _read_checkpoints(ckpt_dir: Path) -> list[dict[str, Any]]:
    """Read sanitized CheckpointManager files from ckpt_dir."""
    items = []
    if not ckpt_dir.exists():
        return items
    for path in sorted(ckpt_dir.glob("*_checkpoint.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        items.append({"file": path.name, "content": sanitize_json_value(raw)})
    return items


def _extract_task_fields(resp: dict[str, Any] | None, checkpoints: list[dict[str, Any]]) -> dict[str, Any]:
    """Extract normalized task_id, status_code, status_label, and device from response/checkpoint."""
    code = None if not isinstance(resp, dict) else resp.get("code")
    msg = None if not isinstance(resp, dict) else resp.get("msg")
    data = None if not isinstance(resp, dict) else resp.get("data")

    task_id = None
    device = None
    raw_status = None
    qpu_fields: dict[str, Any] = {}

    if isinstance(data, dict):
        for key in ("task_id", "taskId", "id", "task_no", "taskNo"):
            if data.get(key) is not None:
                task_id = str(data[key])
                break
        for key in ("device", "device_name", "deviceName", "machine", "machineName"):
            if data.get(key) is not None:
                device = str(data[key])
                break
        for key in ("code", "task_status", "status", "taskStatus", "statusCode", "status_code"):
            if data.get(key) is not None:
                val = str(data[key])
                if raw_status is None:
                    raw_status = val
                if val in STATUS_CODE_MAP:
                    raw_status = val
                    break
        for key in (
            "qpu_access_time",
            "qpu_computation_time",
            "qpu_coh_time",
            "queue_time",
            "queueTime",
            "time_consume",
            "estimated_time",
            "desc",
            "failed_desc",
            "create_time",
            "createTime",
            "finish_time",
            "finishTime",
            "update_time",
            "updateTime",
        ):
            if key in data and data[key] is not None:
                qpu_fields[key] = data[key]

    if task_id is None:
        for ck in checkpoints:
            cdict = ck.get("content", {})
            if isinstance(cdict, dict):
                for key in ("task_id", "taskId", "task_no", "taskNo", "id"):
                    if cdict.get(key) is not None:
                        task_id = str(cdict[key])
                        break
            if task_id is not None:
                break

    code_str = None if code is None else str(code)
    status_label = STATUS_CODE_MAP.get(raw_status or "", None)
    if status_label is None and code_str in STATUS_CODE_MAP:
        status_label = STATUS_CODE_MAP[code_str]
    elif status_label is None and raw_status is not None:
        status_label = raw_status
    elif status_label is None and task_id is not None:
        status_label = "SUBMITTED"

    return {
        "response_code": code_str,
        "response_msg": msg,
        "raw_status": raw_status,
        "normalized_status": status_label,
        "task_id": task_id,
        "device": device,
        "timing_fields": qpu_fields,
    }


def _extract_solutions_from_result(resp: Any, opt: Any, J: np.ndarray) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Try extracting raw spin arrays and optional reported energies from SDK objects/responses."""
    spins_arr = None
    energies_arr = None

    if isinstance(resp, dict):
        data = resp.get("data")
        if isinstance(data, dict):
            for sk in ("solutions", "solution", "spins", "spin", "samples", "result"):
                val = data.get(sk)
                if isinstance(val, (list, tuple)) and len(val) > 0:
                    cand = np.asarray(val)
                    if cand.ndim == 2 and cand.shape[1] == J.shape[0]:
                        spins_arr = cand
                        break
            for ek in ("energies", "energy", "hamiltonian", "hamiltonians", "values"):
                val = data.get(ek)
                if isinstance(val, (list, tuple)) and len(val) > 0:
                    cand = np.asarray(val, dtype=np.float64)
                    if cand.ndim == 1:
                        energies_arr = cand
                        break
        elif isinstance(data, (list, tuple)) and len(data) > 0:
            cand = np.asarray(data)
            if cand.ndim == 2 and cand.shape[1] == J.shape[0]:
                spins_arr = cand

    return spins_arr, energies_arr


def submit_pool(
    pool: str,
    *,
    project_no: str | None = None,
    confirm_name_only: bool = True,
) -> dict[str, Any]:
    """Submit a single pool matrix safely with persistent idempotent lock and checkpointing."""
    import kaiwu as kw

    if pool not in POOL_SPECS:
        raise KeyError(f"Unknown pool {pool}")
    spec = POOL_SPECS[pool]
    if confirm_name_only and not re.fullmatch(r"[a-z0-9_]{5,24}", spec["task_name"]):
        raise ValueError(f"Task name {spec['task_name']} outside [a-z0-9_] 5..24 rule")

    preflight = preflight_pool(pool, check_remote=True)
    spqc_dir = spec["dir"] / "spqc_hardware"
    spqc_dir.mkdir(parents=True, exist_ok=True)
    record_path = spqc_dir / "submission_record.json"
    if record_path.exists():
        raise RuntimeError(
            f"Refusing duplicate submission for pool {pool}: {record_path} already exists. Use poll instead."
        )

    probe = preflight.get("remote_probe")
    if isinstance(probe, dict) and str(probe.get("code")) != "10320":
        raise RuntimeError(
            f"Remote already returned non-10320 for task_name={spec['task_name']}: {probe}. "
            "Refusing duplicate solve(); inspect remote state first."
        )

    J = load_ising_csv(spec["dir"] / "ising_hardware_int8.csv").astype(np.int64)
    submitted_at = now_bj()
    initial_record = {
        "pool": pool,
        "task_name": spec["task_name"],
        "project_no": project_no,
        "task_mode": "optimization",
        "matrix_path": preflight["matrix_path"],
        "matrix_sha256": preflight["matrix_sha256"],
        "spins": preflight["spins"],
        "logical_variables": preflight["logical_variables"],
        "reference_spin_index": preflight["reference_spin_index"],
        "submitted_at": submitted_at,
        "status": "SUBMITTING",
        "task_id": None,
        "device": None,
        "events": [{"time": submitted_at, "event": "SUBMIT_INITIATED"}],
    }
    write_json_atomic(record_path, initial_record)

    ckpt_dir = spqc_dir / "checkpoints"
    _reset_and_set_checkpoint_dir(ckpt_dir)
    opt = kw.cim.CIMOptimizer(
        task_name=spec["task_name"],
        wait=False,
        interval=1,
        project_no=project_no,
        task_mode=kw.cim.TaskMode.OPTIMIZATION,
    )

    solve_error = None
    solve_ret = None
    try:
        solve_ret = opt.solve(J, negtail_flip=False, sort_solutions=False)
    except Exception as exc:  # noqa: BLE001 - capture SDK errors without losing lock state
        solve_error = {"type": type(exc).__name__, "message": str(exc)}

    queried_at = now_bj()
    query_ret = None
    query_error = None
    try:
        query_ret = opt.get_task_result(J)
    except Exception as exc:  # noqa: BLE001
        query_error = {"type": type(exc).__name__, "message": str(exc)}

    kw.common.CheckpointManager.save_dir = None

    sanitized_solve = None if solve_ret is None else sanitize_json_value(solve_ret)
    sanitized_query = None if query_ret is None else sanitize_json_value(query_ret)
    checkpoints = _read_checkpoints(ckpt_dir)

    if solve_ret is not None:
        arr = np.asarray(solve_ret)
        np.save(spqc_dir / "raw_solve_spins.npy", arr, allow_pickle=False)
        ham = opt.get_hamiltonian()
        if ham is not None:
            np.save(spqc_dir / "raw_solve_hamiltonians.npy", np.asarray(ham, dtype=np.float64), allow_pickle=False)

    write_json_atomic(
        spqc_dir / "submit_raw.json",
        {
            "submitted_at": submitted_at,
            "queried_at": queried_at,
            "solve_return_type": None if solve_ret is None else type(solve_ret).__name__,
            "solve_return_shape": None if solve_ret is None else list(np.asarray(solve_ret).shape),
            "solve_error": solve_error,
            "get_task_result": sanitized_query,
            "query_error": query_error,
            "checkpoints": checkpoints,
        },
    )

    extracted = _extract_task_fields(sanitized_query, checkpoints)
    status = extracted["normalized_status"] or ("ERROR" if solve_error else "SUBMITTED")
    initial_record.update(
        {
            "status": status,
            "task_id": extracted["task_id"],
            "device": extracted["device"],
            "last_queried_at": queried_at,
            "solve_error": solve_error,
            "query_error": query_error,
            "latest_extracted": extracted,
        }
    )
    initial_record["events"].append(
        {
            "time": queried_at,
            "event": "SUBMIT_RESPONSE",
            "status": status,
            "response_code": extracted["response_code"],
            "task_id": extracted["task_id"],
            "device": extracted["device"],
        }
    )
    write_json_atomic(record_path, initial_record)
    return initial_record


def poll_pool(pool: str, *, fetch_solutions_if_completed: bool = True) -> dict[str, Any]:
    """Poll get_task_result for an already-submitted SPQC task; fetch cached solutions via solve only if COMPLETED."""
    import kaiwu as kw

    if pool not in POOL_SPECS:
        raise KeyError(f"Unknown pool {pool}")
    spec = POOL_SPECS[pool]
    spqc_dir = spec["dir"] / "spqc_hardware"
    record_path = spqc_dir / "submission_record.json"
    if not record_path.exists():
        raise FileNotFoundError(f"No submission_record.json in {spqc_dir}")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    J = load_ising_csv(spec["dir"] / "ising_hardware_int8.csv").astype(np.int64)
    if file_sha256(spec["dir"] / "ising_hardware_int8.csv") != record["matrix_sha256"]:
        raise ValueError("Matrix hash changed since submission!")

    ckpt_dir = spqc_dir / "checkpoints"
    _reset_and_set_checkpoint_dir(ckpt_dir)
    opt = kw.cim.CIMOptimizer(
        task_name=record["task_name"],
        wait=False,
        interval=1,
        project_no=record.get("project_no"),
        task_mode=kw.cim.TaskMode.OPTIMIZATION,
    )
    queried_at = now_bj()
    res = opt.get_task_result(J)
    sanitized_res = sanitize_json_value(res)
    checkpoints = _read_checkpoints(ckpt_dir)
    extracted = _extract_task_fields(sanitized_res, checkpoints)

    spins_arr, energies_arr = _extract_solutions_from_result(sanitized_res, opt, J)
    fetch_solve_shape = None
    if (
        fetch_solutions_if_completed
        and extracted["normalized_status"] == "COMPLETED"
        and not (spqc_dir / "raw_spins.npy").exists()
        and spins_arr is None
    ):
        # Only call opt.solve when COMPLETED and checkpoint already binds task_id.
        sol = opt.solve(J, negtail_flip=False, sort_solutions=False)
        if sol is not None:
            spins_arr = np.asarray(sol)
            fetch_solve_shape = list(spins_arr.shape)
            ham = opt.get_hamiltonian()
            if ham is not None:
                energies_arr = np.asarray(ham, dtype=np.float64)

    kw.common.CheckpointManager.save_dir = None

    if spins_arr is not None:
        np.save(spqc_dir / "raw_spins.npy", np.asarray(spins_arr), allow_pickle=False)
    if energies_arr is not None:
        np.save(spqc_dir / "raw_reported_energies.npy", np.asarray(energies_arr, dtype=np.float64), allow_pickle=False)

    write_json_atomic(
        spqc_dir / "latest_poll.json",
        {
            "queried_at": queried_at,
            "get_task_result": sanitized_res,
            "extracted": extracted,
            "checkpoints": checkpoints,
            "fetch_solve_shape": fetch_solve_shape,
        },
    )

    if extracted["task_id"]:
        if record.get("task_id") and record["task_id"] != extracted["task_id"]:
            raise ValueError(f"Task ID mismatch: {record['task_id']} != {extracted['task_id']}")
        record["task_id"] = extracted["task_id"]
    if extracted["device"]:
        record["device"] = extracted["device"]
    if extracted["normalized_status"]:
        record["status"] = extracted["normalized_status"]
        if extracted["normalized_status"] == "COMPLETED" and not record.get("completed_at"):
            record["completed_at"] = queried_at
    record["last_queried_at"] = queried_at
    record["latest_extracted"] = extracted
    record.setdefault("events", []).append(
        {
            "time": queried_at,
            "event": "POLL",
            "status": record["status"],
            "response_code": extracted["response_code"],
            "raw_status": extracted["raw_status"],
            "has_raw_spins": (spqc_dir / "raw_spins.npy").exists() or (spqc_dir / "raw_solve_spins.npy").exists(),
        }
    )
    write_json_atomic(record_path, record)
    return record


def decode_spins_array(
    pool: str,
    spins: np.ndarray,
    *,
    reported_energies: np.ndarray | None = None,
) -> dict[str, Any]:
    """Independently decode raw {-1, +1} spin matrix for a Q2/Q3 pool."""
    if pool not in POOL_SPECS:
        raise KeyError(f"Unknown pool {pool}")
    spec = POOL_SPECS[pool]
    pool_dir: Path = spec["dir"]
    J = load_ising_csv(pool_dir / "ising_hardware_int8.csv")
    group1_labels, b_elems, ref_idx, legal_mask = _load_pool_axes(spec)
    oracle_lookup = _load_oracle_lookup(pool_dir / spec["oracle_csv"])

    samples = np.asarray(spins)
    if samples.ndim == 1:
        samples = samples.reshape(1, -1)
    if samples.ndim != 2 or samples.shape[1] != spec["spins"]:
        raise ValueError(f"Expected shape (N, {spec['spins']}), got {samples.shape}")
    if not np.isin(samples, (-1, 1)).all():
        raise ValueError("Spins must contain only -1 and +1")

    samples_i64 = samples.astype(np.int64)
    ising_energies = -((samples_i64 @ J) * samples_i64).sum(axis=1)
    ref_spins = samples_i64[:, ref_idx : ref_idx + 1]
    bits = (samples_i64[:, :ref_idx] * ref_spins + 1) // 2

    g1_size = spec["group1_size"]
    g1_bits = bits[:, :g1_size]
    g2_bits = bits[:, g1_size:]

    reported_arr = None
    max_reported_energy_diff = None
    if reported_energies is not None:
        reported_arr = np.asarray(reported_energies, dtype=np.float64)
        if reported_arr.shape != ising_energies.shape:
            raise ValueError(f"reported_energies shape mismatch: {reported_arr.shape} != {ising_energies.shape}")
        max_reported_energy_diff = float(np.max(np.abs(reported_arr - ising_energies.astype(np.float64))))

    decoded_rows: list[dict[str, Any]] = []
    onehot_count = 0
    legal_count = 0
    oracle_hits = 0

    for i in range(samples_i64.shape[0]):
        c1 = int(g1_bits[i].sum())
        c2 = int(g2_bits[i].sum())
        one_hot = c1 == 1 and c2 == 1
        if one_hot:
            onehot_count += 1
        idx1 = int(np.flatnonzero(g1_bits[i])[0]) if c1 == 1 else None
        idx2 = int(np.flatnonzero(g2_bits[i])[0]) if c2 == 1 else None
        is_legal = bool(one_hot and legal_mask[idx1, idx2])

        cand_id = ""
        formula = ""
        a_val = ""
        b_val = ""
        x_val = ""
        v_hat = None
        rank = None
        hit = False
        if idx1 is not None:
            a_val, x_val = group1_labels[idx1]
        if idx2 is not None:
            b_val = b_elems[idx2]
        if is_legal:
            legal_count += 1
            meta = oracle_lookup[(a_val, b_val, x_val)]
            cand_id = meta["id"]
            formula = meta["formula"]
            v_hat = meta["V_hat"]
            rank = meta["rank"]
            hit = cand_id == spec["oracle_id"]
            if hit:
                oracle_hits += 1

        decoded_rows.append(
            {
                "sample_index": i,
                "reference_spin": int(samples_i64[i, ref_idx]),
                "ising_energy": int(ising_energies[i]),
                "reported_energy": None if reported_arr is None else float(reported_arr[i]),
                "count_group1": c1,
                "count_group2": c2,
                "one_hot": one_hot,
                "legal": is_legal,
                "id": cand_id,
                "formula": formula,
                "A": a_val,
                "B": b_val,
                "X": x_val,
                "V_hat": v_hat,
                "oracle_rank": rank,
                "hit_oracle": hit,
            }
        )

    legal_rows = [r for r in decoded_rows if r["legal"]]
    legal_rows_sorted = sorted(
        legal_rows, key=lambda r: (float(r["V_hat"]), int(r["id"]), int(r["sample_index"]))
    )
    best_legal = legal_rows_sorted[0] if legal_rows_sorted else None
    min_ising_row = min(decoded_rows, key=lambda r: (int(r["ising_energy"]), int(r["sample_index"])))

    return {
        "pool": pool,
        "question": spec["question"],
        "matrix_sha256": file_sha256(pool_dir / "ising_hardware_int8.csv"),
        "raw_samples": int(samples_i64.shape[0]),
        "one_hot_samples": onehot_count,
        "legal_samples": legal_count,
        "feasibility_rate": legal_count / float(samples_i64.shape[0]),
        "oracle_hits": oracle_hits,
        "hit_oracle": oracle_hits > 0,
        "min_raw_ising_energy": int(min_ising_row["ising_energy"]),
        "min_raw_sample": min_ising_row,
        "best_legal_candidate": best_legal,
        "max_reported_energy_diff": max_reported_energy_diff,
        "rows": decoded_rows,
    }


def decode_pool_from_files(
    pool: str,
    *,
    source_pool: str | None = None,
) -> dict[str, Any]:
    """Decode saved raw SPQC spins for pool (optionally reusing samples from source_pool when matrices & axes match)."""
    if pool not in POOL_SPECS:
        raise KeyError(f"Unknown pool {pool}")
    spec = POOL_SPECS[pool]
    src = source_pool or pool
    src_spec = POOL_SPECS[src]
    src_dir = src_spec["dir"] / "spqc_hardware"
    dst_dir = spec["dir"] / "spqc_hardware"
    dst_dir.mkdir(parents=True, exist_ok=True)

    if src != pool:
        if file_sha256(src_spec["dir"] / "ising_hardware_int8.csv") != file_sha256(
            spec["dir"] / "ising_hardware_int8.csv"
        ):
            raise ValueError(f"Cannot reuse SPQC samples across differing matrices ({src} vs {pool})")
        g1_a, b_a, r_a, _ = _load_pool_axes(src_spec)
        g1_b, b_b, r_b, _ = _load_pool_axes(spec)
        if g1_a != g1_b or b_a != b_b or r_a != r_b:
            raise ValueError(f"Cannot reuse SPQC samples across differing variable mappings ({src} vs {pool})")

    spins_path = src_dir / "raw_spins.npy"
    if not spins_path.exists():
        spins_path = src_dir / "raw_solve_spins.npy"
    if not spins_path.exists():
        raise FileNotFoundError(f"No saved raw spin array found in {src_dir}")

    spins = np.load(spins_path, allow_pickle=False)
    rep_path = src_dir / "raw_reported_energies.npy"
    if not rep_path.exists():
        rep_path = src_dir / "raw_solve_hamiltonians.npy"
    rep = np.load(rep_path, allow_pickle=False) if rep_path.exists() else None

    decoded = decode_spins_array(pool, spins, reported_energies=rep)

    csv_out = dst_dir / "decoded_spqc_samples.csv"
    fieldnames = [
        "sample_index",
        "reference_spin",
        "ising_energy",
        "reported_energy",
        "count_group1",
        "count_group2",
        "one_hot",
        "legal",
        "id",
        "formula",
        "A",
        "B",
        "X",
        "V_hat",
        "oracle_rank",
        "hit_oracle",
    ]
    with csv_out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(decoded["rows"])

    src_rec = json.loads((src_dir / "submission_record.json").read_text(encoding="utf-8"))
    summary = {k: v for k, v in decoded.items() if k != "rows"}
    summary.update(
        {
            "decoded_at": now_bj(),
            "shared_task_with_pool": None if src == pool else src,
            "task_name": src_rec.get("task_name"),
            "task_id": src_rec.get("task_id"),
            "device": src_rec.get("device"),
            "submitted_at": src_rec.get("submitted_at"),
            "completed_at": src_rec.get("completed_at"),
            "raw_spins_path": str(spins_path.relative_to(V2_ROOT)).replace("\\", "/"),
            "raw_spins_sha256": file_sha256(spins_path),
            "decoded_csv_sha256": file_sha256(csv_out),
        }
    )
    write_json_atomic(dst_dir / "spqc_summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_pre = sub.add_parser("preflight")
    p_pre.add_argument("--pools", nargs="+", default=["07", "08", "11", "12"])
    p_pre.add_argument("--no-remote", action="store_true")

    p_sub = sub.add_parser("submit")
    p_sub.add_argument("--pool", required=True, choices=sorted(POOL_SPECS))
    p_sub.add_argument("--project-no", default=None)

    p_poll = sub.add_parser("poll")
    p_poll.add_argument("--pool", required=True, choices=sorted(POOL_SPECS))

    p_dec = sub.add_parser("decode")
    p_dec.add_argument("--pool", required=True, choices=sorted(POOL_SPECS))
    p_dec.add_argument("--source-pool", default=None)

    args = parser.parse_args()
    if args.cmd == "preflight":
        out = {p: preflight_pool(p, check_remote=not args.no_remote) for p in args.pools}
    elif args.cmd == "submit":
        out = submit_pool(args.pool, project_no=args.project_no)
    elif args.cmd == "poll":
        out = poll_pool(args.pool)
    else:
        out = decode_pool_from_files(args.pool, source_pool=args.source_pool)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
