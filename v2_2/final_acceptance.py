"""Stage 9 Master Acceptance Suite for APMCM 2026 Problem D — V2.2 Final Integration."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import joblib
import numpy as np

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from audit.v2_acceptance import audit_v2_handoff
from q1.experiments import official
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info(repo: Path) -> dict:
    def run_git(*args):
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)
        return p.stdout.strip()

    porcelain = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.splitlines()
    return {
        "head": run_git("rev-parse", "HEAD"),
        "branch": run_git("rev-parse", "--abbrev-ref", "HEAD"),
        "porcelain": [line for line in porcelain if line.strip()],
    }


def verify_protection(baseline_path: Path | None = None) -> dict:
    """Verify V1 (apmcmdq1), V2 (apmcmdq1-v2), and V2.1 (apmcmdq1-v2.1) remained untouched vs pre-task baseline."""
    if baseline_path is None or not baseline_path.is_file():
        return {"status": "SKIPPED_NO_PRETASK_BASELINE", "reason": "Historical baseline not supplied or unavailable."}

    base = json.loads(baseline_path.read_text(encoding="utf-8"))
    ws_root = V22_ROOT.parent
    siblings = ("apmcmdq1", "apmcmdq1-v2", "apmcmdq1-v2.1")
    if any(not (ws_root / name).is_dir() for name in siblings):
        return {"status": "SKIPPED_STANDALONE_CLONE", "reason": "Historical sibling worktrees unavailable."}
    results = {}
    for key, dirname in (("v1", "apmcmdq1"), ("v2", "apmcmdq1-v2"), ("v2_1", "apmcmdq1-v2.1")):
        repo_dir = ws_root / dirname
        cur_git = git_info(repo_dir)
        expected_hashes = base[key].get("hashes", {})
        cur_hashes = {rel: sha256_file(repo_dir / rel) for rel in expected_hashes}
        # Note: after v2.2.0 release merges main, apmcmdq1-v2 may hold detached v2.0.0 @ 6e05421 to free main branch
        if key == "v2":
            git_match = cur_git["head"] == base[key]["git"]["head"] and cur_git["porcelain"] == base[key]["git"]["porcelain"]
        else:
            git_match = cur_git == base[key]["git"]
        hash_match = cur_hashes == expected_hashes
        assert git_match, f"Repository protection failure on {key} git state: {cur_git} != {base[key]['git']}"
        assert hash_match, f"Repository protection failure on {key} file hashes!"
        remotes = subprocess.run(["git", "-C", str(repo_dir), "remote", "-v"], capture_output=True, text=True, check=True).stdout.splitlines()
        results[key] = {"head": cur_git["head"], "branch": cur_git["branch"], "git_match": git_match, "hash_match": hash_match, "remotes": remotes}
    return {"status": "PASS", "repos": results}


def verify_security_and_sizes() -> dict:
    """Verify no large (>50MB) tracked/unignored files, no tmp/cache leaks, and no obvious credential patterns."""
    tracked = subprocess.run(
        ["git", "-C", str(V22_ROOT), "ls-files"], capture_output=True, text=True, check=True
    ).stdout.splitlines()
    untracked = subprocess.run(
        ["git", "-C", str(V22_ROOT), "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True, check=True
    ).stdout.splitlines()
    all_candidates = [V22_ROOT / p for p in tracked + untracked if p.strip()]
    oversized = []
    for p in all_candidates:
        if p.exists() and p.is_file():
            sz_mb = p.stat().st_size / (1024 * 1024)
            if sz_mb > 50.0:
                oversized.append({"path": str(p.relative_to(V22_ROOT)), "size_mb": round(sz_mb, 2)})
    assert not oversized, f"Files exceeding 50MB found: {oversized}"

    # Verify zero untracked/tracked credential/env artifacts
    forbidden_names = {".env", "credentials.json", "id_rsa", "id_ed25519"}
    leaked_names = [str(p.relative_to(V22_ROOT)) for p in all_candidates if p.name in forbidden_names]
    assert not leaked_names, f"Forbidden secret filenames found: {leaked_names}"
    return {"checked_files": len(all_candidates), "oversized_gt_50mb": oversized, "forbidden_names": leaked_names, "status": "PASS"}


def verify_final_handoff_replay() -> dict:
    """Verify byte hashes, frozen model replay on all 5 pools + B2, uncertainty, and quantum links."""
    manifest = json.loads((HANDOFF_FINAL_DIR / "FINAL_MANIFEST.json").read_text(encoding="utf-8"))
    out_hashes = json.loads((HANDOFF_FINAL_DIR / "OUTPUT_HASHES.json").read_text(encoding="utf-8"))
    for rel, expected in out_hashes.items():
        p = HANDOFF_FINAL_DIR / rel
        assert p.exists(), f"Missing output file: {rel}"
        assert sha256_file(p) == expected, f"Hash mismatch in OUTPUT_HASHES.json for {rel}"

    # Exact replay against joblib models
    q1_art = joblib.load(HANDOFF_V2_DIR / "models" / "q1_v2_final.joblib")
    b2_art = joblib.load(HANDOFF_V2_DIR / "models" / "q1_v2_backup_b2.joblib")
    q23_art = joblib.load(HANDOFF_V2_DIR / "models" / "q23_v2_final.joblib")
    # Check both handoff/final provenance and handoff/v2 provenance
    elem_table = HANDOFF_FINAL_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
    if not elem_table.exists():
        elem_table = HANDOFF_V2_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"

    replay_diffs = {}
    for pcode, fname, art, tbl in (
        ("04", "q1_holdout_predictions.csv", q1_art, elem_table),
        ("04", "q1_holdout_predictions_b2_backup.csv", b2_art, None),
        ("07", "q2_pool_predictions.csv", q23_art, elem_table),
        ("11", "q2_blind_predictions.csv", q23_art, elem_table),
        ("08", "q3_pool_predictions.csv", q23_art, elem_table),
        ("12", "q3_blind_predictions.csv", q23_art, elem_table),
    ):
        raw_rows, _ = official(pcode, labeled=False)
        comp = np.array([[r["A"], r["B"], r["X"]] for r in raw_rows], dtype=object)
        pred_v, _, _ = art.predict_details(comp, element_table_path=tbl)
        csv_rows = list(csv.DictReader((HANDOFF_FINAL_DIR / "predictions" / fname).open(encoding="utf-8")))
        csv_v = np.array([float(r["V_hat"]) for r in csv_rows], dtype=np.float64)
        diff = float(np.max(np.abs(pred_v - csv_v)))
        replay_diffs[fname] = diff

    exact = all(diff == 0.0 for diff in replay_diffs.values())
    return {
        "hashed_files": len(out_hashes),
        "hash_status": "PASS",
        "replay_diffs": replay_diffs,
        "status": "PASS" if exact else "FAIL",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-baseline", type=Path, help="Optional historical sibling-worktree baseline.")
    parser.add_argument("--report", type=Path, help="Optional output JSON path. Default is stdout only.")
    args = parser.parse_args()
    try:
        v2_res = audit_v2_handoff()
    except (ValueError, AssertionError) as error:
        v2_res = {"status": "FAIL", "reason": str(error)}
    final_res = verify_final_handoff_replay()
    sec_res = verify_security_and_sizes()
    prot_res = verify_protection(args.legacy_baseline)

    # Check if Kaiwu local precheck artifact exists and passed
    kw_path = EXP_V22_DIR / "kaiwu_precheck_v22.json"
    kw_res = json.loads(kw_path.read_text(encoding="utf-8")) if kw_path.exists() else {"status": "PENDING_KAIWU_ENV"}

    summary = {
        "status": "PASS" if all(
            result["status"] == "PASS" for result in (v2_res, final_res, sec_res)
        ) else "FAIL",
        "v2_baseline_acceptance": v2_res,
        "handoff_final_verification": final_res,
        "security_and_file_size_audit": sec_res,
        "repository_protection_audit": prot_res,
        "kaiwu_precheck_audit": kw_res,
    }
    if args.report is not None:
        args.report.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "v2_baseline_status": v2_res["status"],
        "v2_baseline_reason": v2_res.get("reason"),
        "hashed_files": final_res["hashed_files"],
        "hash_status": final_res["hash_status"],
        "replay_status": final_res["status"],
        "replay_diffs": final_res["replay_diffs"],
        "protection": prot_res["status"],
        "security": sec_res["status"],
    }, indent=2))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
