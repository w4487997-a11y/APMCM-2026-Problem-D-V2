"""Synchronize SPQC hardware records, handoff/v2 ACCEPTANCE/manifest, and downstream SHA-256 manifests."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from spqc.spqc_runner import POOL_SPECS, V2_ROOT, file_sha256, sanitize_json_value, write_json_atomic


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _oss_url_without_query(poll_data: dict[str, Any]) -> str | None:
    res = poll_data.get("get_task_result", {}).get("data", {}).get("result")
    if isinstance(res, str):
        return res.split("?", 1)[0]
    return None


def _wall_seconds(start_iso: str | None, end_iso: str | None) -> float | None:
    if not start_iso or not end_iso:
        return None
    return (datetime.fromisoformat(end_iso) - datetime.fromisoformat(start_iso)).total_seconds()


def _matrix_md5(csv_path: Path) -> str:
    return hashlib.md5(csv_path.read_bytes()).hexdigest()


def sync_hardware_jobs() -> dict[str, dict[str, Any]]:
    """Update hardware_jobs.json for pools 07, 11, 08, and 12 from SPQC evidence."""
    out: dict[str, dict[str, Any]] = {}
    for pool in ("07", "11", "08", "12"):
        spec = POOL_SPECS[pool]
        pool_dir: Path = spec["dir"]
        spqc_dir = pool_dir / "spqc_hardware"
        src_pool = "08" if pool == "12" else pool
        src_dir = POOL_SPECS[src_pool]["dir"] / "spqc_hardware"

        sub_rec = _read_json(src_dir / "submission_record.json")
        poll_rec = _read_json(src_dir / "latest_poll.json")
        summary = _read_json(spqc_dir / "spqc_summary.json")

        ckpts = sorted((src_dir / "checkpoints").glob("*.pkl")) if (src_dir / "checkpoints").exists() else []
        oss_base = _oss_url_without_query(poll_rec)
        timing = poll_rec.get("extracted", {}).get("timing_fields", {})
        best = summary.get("best_legal_candidate")

        result_block = {
            "sdk_version": "kaiwu 1.4.3 (kaiwu-community 1.0.7)",
            "response_code": poll_rec.get("get_task_result", {}).get("code"),
            "task_status_code": poll_rec.get("extracted", {}).get("raw_status"),
            "task_status_zh": poll_rec.get("get_task_result", {}).get("data", {}).get("task_status"),
            "task_mode": sub_rec.get("task_mode"),
            "raw_samples": summary["raw_samples"],
            "one_hot_samples": summary["one_hot_samples"],
            "legal_samples": summary["legal_samples"],
            "feasibility_rate": summary["feasibility_rate"],
            "oracle_hits": summary["oracle_hits"],
            "hit_oracle": summary["hit_oracle"],
            "min_raw_ising_energy": summary["min_raw_ising_energy"],
            "min_raw_sample": summary["min_raw_sample"],
            "best_legal_candidate": best,
            "max_reported_energy_diff": summary["max_reported_energy_diff"],
            "oss_result_base_url": oss_base,
            "checkpoint_pkl": ckpts[0].name if ckpts else None,
            "raw_spins_path": summary["raw_spins_path"],
            "raw_spins_sha256": summary["raw_spins_sha256"],
            "decoded_spqc_csv": f"experiments/{spec['question']}/pool_{pool}/spqc_hardware/decoded_spqc_samples.csv",
            "decoded_csv_sha256": summary["decoded_csv_sha256"],
            "spqc_summary_sha256": file_sha256(spqc_dir / "spqc_summary.json"),
        }

        wall_s = _wall_seconds(sub_rec.get("submitted_at"), sub_rec.get("completed_at"))
        common_meta = {
            "status": sub_rec.get("status", "COMPLETED"),
            "pool": pool,
            "local_simulation_only": False,
            "baseline_local_simulation_retained": True,
            "matrix": "ising_hardware_int8.csv",
            "matrix_sha256": spec["expected_matrix_sha256"],
            "task_name": sub_rec.get("task_name"),
            "task_mode": sub_rec.get("task_mode"),
            "shared_task_with_pool": "08" if pool == "12" else None,
            "shared_task_note": (
                "Pool 12 and pool 08 have identical ising_hardware_int8.csv SHA-256 (3cfd67dc...) and "
                "identical (U_156, B_52, ref_208) variable mapping; pool 12 decoded SPQC spins directly from "
                "task apmcm_d_v2_q3_08 and verified legality against pool 12's 1,587 blind candidates."
                if pool == "12"
                else None
            ),
            "task_id": sub_rec.get("task_id"),
            "task_id_note": (
                "Kaiwu SDK 1.4.3 get_task_result did not expose a numeric task_id in its JSON response; "
                "SDK task identity is keyed by task_name + matrix MD5 / OSS object key (recorded under result)."
            ),
            "device": sub_rec.get("device"),
            "device_note": (
                "Kaiwu SDK 1.4.3 get_task_result did not expose a device name field; remote SPQC execution "
                "succeeded with status code 1000."
            ),
            "submitted_at": sub_rec.get("submitted_at"),
            "completed_at": sub_rec.get("completed_at"),
            "end_to_end_poll_seconds": wall_s,
            "sdk_time_consume_raw": timing.get("time_consume"),
            "sdk_time_consume_note": "Raw string reported by get_task_result data.time_consume; unit unverified by SDK schema.",
            "physical_occupancy": None,
            "queue_seconds": None,
            "raw_sdk_poll": sanitize_json_value(poll_rec.get("get_task_result")),
        }

        if spec["question"] == "q2":
            payload = {
                **common_meta,
                "logical_variables": spec["logical_vars"],
                "spins": spec["spins"],
                "official_result": result_block,
            }
        else:
            payload = {
                **common_meta,
                "ising_spins": spec["spins"],
                "reference_spin_index": spec["logical_vars"],
                "result": result_block,
            }
        write_json_atomic(pool_dir / "hardware_jobs.json", payload)
        out[pool] = payload
    return out


def sync_all_manifests_and_hashes() -> dict[str, Any]:
    """Update handoff/v2/manifest.json, output_hashes.json, and Q2/Q3 run_manifest hashes."""
    handoff_dir = V2_ROOT / "handoff" / "v2"
    acceptance_md = handoff_dir / "ACCEPTANCE.md"
    manifest_path = handoff_dir / "manifest.json"
    hashes_path = handoff_dir / "output_hashes.json"

    acc_sha = file_sha256(acceptance_md)
    manifest = _read_json(manifest_path)
    manifest["notes"] = {
        "kaiwu_simulation_disclosure": (
            "Experiments under experiments/q2 and experiments/q3 retain the full Kaiwu SDK 1.4.3 local "
            "SimulatedAnnealingOptimizer baseline and add completed Kaiwu SPQC Optimization results for "
            "pools 07 (1/10 hit 13153 LaTiO2N, E=-10510), 11 (1/10 hit 13153 LaTiO2N, E=-11238), "
            "08 (0/10 one-hot/legal, min E=-14306), and 12 (decoded from shared 08 task, 0/10 one-hot/legal). "
            "LaTiO2N (ID 13153) remains the proxy model's top candidate pending DFT/experimental verification."
        ),
        "spqc_tasks": {
            "07": "apmcm_d_v2_q2_07",
            "11": "apmcm_d_v2_q2_11",
            "08": "apmcm_d_v2_q3_08",
            "12": "shared_with_08:apmcm_d_v2_q3_08",
        },
    }
    manifest["artifacts_sha256"]["ACCEPTANCE.md"] = acc_sha
    write_json_atomic(manifest_path, manifest)

    manifest_sha = file_sha256(manifest_path)
    output_hashes = _read_json(hashes_path)
    output_hashes["ACCEPTANCE.md"] = acc_sha
    output_hashes["manifest.json"] = manifest_sha
    write_json_atomic(hashes_path, output_hashes)

    # Update downstream Q2/Q3 references to handoff/v2/manifest.json and SPQC artifacts.
    spqc_tracked_files = {
        "07": [
            "spqc_hardware/submission_record.json",
            "spqc_hardware/submit_raw.json",
            "spqc_hardware/latest_poll.json",
            "spqc_hardware/raw_spins.npy",
            "spqc_hardware/raw_reported_energies.npy",
            "spqc_hardware/decoded_spqc_samples.csv",
            "spqc_hardware/spqc_summary.json",
        ],
        "11": [
            "spqc_hardware/submission_record.json",
            "spqc_hardware/submit_raw.json",
            "spqc_hardware/latest_poll.json",
            "spqc_hardware/raw_spins.npy",
            "spqc_hardware/raw_reported_energies.npy",
            "spqc_hardware/decoded_spqc_samples.csv",
            "spqc_hardware/spqc_summary.json",
        ],
        "08": [
            "spqc_hardware/submission_record.json",
            "spqc_hardware/submit_raw.json",
            "spqc_hardware/latest_poll.json",
            "spqc_hardware/raw_spins.npy",
            "spqc_hardware/raw_reported_energies.npy",
            "spqc_hardware/decoded_spqc_samples.csv",
            "spqc_hardware/spqc_summary.json",
        ],
        "12": [
            "spqc_hardware/decoded_spqc_samples.csv",
            "spqc_hardware/spqc_summary.json",
        ],
    }

    for pool in ("07", "11", "08", "12"):
        pool_dir = POOL_SPECS[pool]["dir"]
        if POOL_SPECS[pool]["question"] == "q2":
            q2_map_path = pool_dir / "q2_mapping.json"
            q2_map = _read_json(q2_map_path)
            q2_map["source_sha256"]["handoff/v2/manifest.json"] = manifest_sha
            write_json_atomic(q2_map_path, q2_map)

        rm_path = pool_dir / "run_manifest.json"
        rm = _read_json(rm_path)
        rm["inputs_sha256"]["handoff/v2/manifest.json"] = manifest_sha
        if POOL_SPECS[pool]["question"] == "q2":
            rm["artifacts_sha256"]["q2_mapping.json"] = file_sha256(pool_dir / "q2_mapping.json")
        rm["artifacts_sha256"]["hardware_jobs.json"] = file_sha256(pool_dir / "hardware_jobs.json")
        for rel in spqc_tracked_files[pool]:
            fpath = pool_dir / rel
            if fpath.is_file():
                rm["artifacts_sha256"][rel] = file_sha256(fpath)
        write_json_atomic(rm_path, rm)

    proj_rm_path = V2_ROOT / "experiments" / "q3" / "projection_08" / "run_manifest.json"
    proj_rm = _read_json(proj_rm_path)
    proj_rm["input_sha256"]["handoff/v2/manifest.json"] = manifest_sha
    write_json_atomic(proj_rm_path, proj_rm)

    return {
        "acceptance_md_sha256": acc_sha,
        "handoff_v2_manifest_sha256": manifest_sha,
        "updated_pools": ["07", "11", "08", "12", "projection_08"],
    }


def main() -> None:
    jobs = sync_hardware_jobs()
    hashes = sync_all_manifests_and_hashes()
    print(json.dumps({"synced_pools": sorted(jobs), **hashes}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
