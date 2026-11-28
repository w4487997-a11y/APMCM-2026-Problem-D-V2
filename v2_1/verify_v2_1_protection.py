"""Post-task V1/V2 isolation verification and V2.1 output SHA-256 inventory (read-only on V1 & V2)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path


def git_info(repo: Path) -> dict:
    def run_git(*args):
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)
        return p.stdout.strip()

    porcelain = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.splitlines()
    return {
        "head": run_git("rev-parse", "HEAD"),
        "branch": run_git("rev-parse", "--abbrev-ref", "HEAD"),
        "remote_v": run_git("remote", "-v").splitlines(),
        "status_porcelain": [line for line in porcelain if line.strip()],
    }


def sha256_or_none(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = Path(r"C:\Users\diana\Desktop\APMCM_D_Q1")
    v1_dir = root / "apmcmdq1"
    v2_dir = root / "apmcmdq1-v2"
    v21_dir = root / "apmcmdq1-v2.1"
    prot_dir = v21_dir / "experiments" / "v2_1" / "00_version_protection"
    pre = json.loads((prot_dir / "pretask_verification.json").read_text(encoding="utf-8"))

    v1_git = git_info(v1_dir)
    v2_git = git_info(v2_dir)
    v21_git = git_info(v21_dir)

    v1_hashes = {k: sha256_or_none(v1_dir / k) for k in pre["v1"]["hashes"]}
    v2_hashes = {k: sha256_or_none(v2_dir / k) for k in pre["v2"]["hashes"]}

    v1_exact_match = (v1_git == pre["v1"]["git"]) and (v1_hashes == pre["v1"]["hashes"])
    v2_exact_match = (v2_git == pre["v2"]["git"]) and (v2_hashes == pre["v2"]["hashes"])

    # Compute SHA-256 for core V2.1 artifacts
    exp_dir = v21_dir / "experiments" / "v2_1"
    v21_artifacts = sorted(
        [
            p for p in exp_dir.rglob("*")
            if p.is_file() and p.name not in ("posttask_verification.json",)
        ],
        key=lambda p: str(p.relative_to(v21_dir)),
    )
    v21_hashes = {str(p.relative_to(v21_dir)).replace("\\", "/"): sha256_or_none(p) for p in v21_artifacts}

    out = {
        "checked_at": datetime.now().isoformat(timespec="seconds"),
        "v1_exact_match_with_pretask": v1_exact_match,
        "v2_exact_match_with_pretask": v2_exact_match,
        "v1": {"git": v1_git, "hashes": v1_hashes},
        "v2": {"git": v2_git, "hashes": v2_hashes},
        "v2_1": {"git": v21_git, "origin_base_commit": pre["v2"]["git"]["head"], "artifact_count": len(v21_hashes), "artifact_hashes": v21_hashes},
    }
    (prot_dir / "posttask_verification.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"V1 exact match: {v1_exact_match} | HEAD={v1_git['head']}")
    print(f"V2 exact match: {v2_exact_match} | HEAD={v2_git['head']}")
    print(f"V2.1 branch={v21_git['branch']} base={pre['v2']['git']['head']} | hashed {len(v21_hashes)} V2.1 files")
    assert v1_exact_match, "V1 repository/workspace changed!"
    assert v2_exact_match, "V2 formal repository/workspace changed!"


if __name__ == "__main__":
    main()
