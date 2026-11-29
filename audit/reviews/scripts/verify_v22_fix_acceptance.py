#!/usr/bin/env python3
"""Targeted closure checks for the V2.2 audit corrections and evidence chain."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[3]
FINAL = ROOT / "handoff/final"
BUNDLE = ROOT / "handoff/v2/v2_source.bundle"
BUNDLE_COMMIT = "5e07a00b998cd9298fcbbe957b4b05ce30b8993e"
BUNDLE_REF = "refs/heads/v2"

FORMAL_DOCS = [
    ROOT / "README.md",
    ROOT / "V2_2_FINAL_INTEGRATION_ACCEPTANCE.md",
    FINAL / "README.md",
    FINAL / "FINAL_ACCEPTANCE.md",
    FINAL / "FINAL_MODEL_SPECIFICATION.md",
    FINAL / "paper/FINAL_PAPER_HANDOFF.md",
    FINAL / "paper/LIMITATIONS.md",
    FINAL / "paper/MATHEMATICAL_FORMULAS.md",
    FINAL / "paper/PAPER_EVIDENCE_INDEX.md",
    FINAL / "paper/SCIENTIFIC_CLAIMS_REGISTER.md",
    FINAL / "reproducibility/ENVIRONMENT.md",
    FINAL / "reproducibility/REPRODUCIBILITY.md",
    FINAL / "provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md",
    FINAL / "provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, text=True, capture_output=True, check=True
    )
    return result.stdout + result.stderr


def assert_withdrawn_claim_context(path: Path) -> None:
    """Allow archived figures only when their paragraph withdraws the claim."""
    text = path.read_text(encoding="utf-8")
    for paragraph in re.split(r"\n\s*\n", text):
        if not any(token in paragraph for token in ("0.9896", "0.7584", "23.4%")):
            continue
        qualified = "INVALID_FOR_STRICT_NESTED_CLAIMS" in paragraph or (
            "撤回" in paragraph
            and any(token in paragraph for token in ("无效", "不得", "不是有效"))
        )
        assert qualified, f"unqualified withdrawn Top-1 claim: {path}"


def assert_local_markdown_links(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert "file:///" not in text.lower(), f"file URI in formal document: {path}"
    assert not re.search(r"[A-Za-z]:\\Users\\", text), f"absolute Windows path: {path}"
    for raw in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = raw.strip().strip("<>").split("#", 1)[0]
        if not target or re.match(r"^(?:https?|mailto):", target, re.I):
            continue
        resolved = (path.parent / unquote(target)).resolve()
        assert resolved.exists(), f"broken local link in {path}: {raw}"


# Q3 energy facts and the corrected historical record.
primary = json.loads((FINAL / "quantum/q3_primary_spqc_summary.json").read_text())
dep = json.loads((ROOT / "experiments/final_integration/Q23_DEPENDENCY_AUDIT.json").read_text())
dep_copy = json.loads((FINAL / "evaluation/q23_dependency_audit.json").read_text())
for payload in (primary, dep["q3"], dep_copy["q3"]):
    baseline = payload["v2_baseline_spqc"]
    assert baseline["opt_ising_energy"] == -14310
    assert baseline["min_sample_energy"] == -14306
    assert baseline["legal_08"] == 0
assert dep == dep_copy
top_acceptance = (ROOT / "V2_2_FINAL_INTEGRATION_ACCEPTANCE.md").read_text(encoding="utf-8")
for token in ("-14310", "-14306", "-17796", "13153", "LaTiO2N", "0.009086168073952993"):
    assert token in top_acceptance, f"missing key result in top acceptance: {token}"
assert "-14302" in top_acceptance and "错误历史记录" in top_acceptance

# The original 20 issues remain unique; closure updates do not erase history.
with (ROOT / "audit/reviews/V2_FINAL_ISSUE_REGISTER_20261129.csv").open(
    encoding="utf-8", newline=""
) as stream:
    issues = list(csv.DictReader(stream))
assert len(issues) == 20
assert len({row["issue_id"] for row in issues}) == 20
assert Counter(row["priority"] for row in issues) == {"P1": 8, "P2": 12}
assert Counter(row["classification"] for row in issues) == {
    "Confirmed Error": 5,
    "Potential Risk": 9,
    "Evidence Missing": 3,
    "No Action Required": 3,
}
statuses = {row["issue_id"]: row["status"] for row in issues}
assert statuses["Q3-E001"] == "Fixed"
assert statuses["Q1-E001"] == "Resolved - claim withdrawn"
assert statuses["Q3-E002"] == statuses["Q3-E003"] == "Resolved - reclassified"
assert statuses["DATA-E001"] == "Fixed"
assert statuses["DATA-M001"] == "UNVERIFIED - team leader action"

# Formal entrances must qualify withdrawn figures; historical archives may retain them.
for path in FORMAL_DOCS:
    assert_withdrawn_claim_context(path)
formal_text = "\n".join(path.read_text(encoding="utf-8") for path in FORMAL_DOCS)
assert "INVALID_FOR_STRICT_NESTED_CLAIMS" in formal_text
assert "严格内层选参、外层评估下" not in top_acceptance
assert "完全锁定 `02+03` 先验阈值" not in top_acceptance
assert "独立盲池 12 验证" not in top_acceptance
for token in (
    "事后固定阈值敏感性",
    "训练内预测",
    "oracle-informed",
    "本地SA",
    "同一批10样本",
):
    assert token in formal_text, f"missing scientific qualification: {token}"

rank = (FINAL / "quantum/q3_rank_fidelity_benchmark.csv").read_text(encoding="utf-8")
assert "DEV_LOCKED_MONOTONIC" not in rank
assert "POSTHOC_FIXED_THRESHOLD_L3" in rank
assert "TRAIN_IN_SAMPLE_02_03_QUANTILE_L3" in rank

# Historical V2.1 documents are retained but must be explicitly archived.
for path in (ROOT / "V2_1_GITHUB_RELEASE_ACCEPTANCE.md", ROOT / "V2_1_PAPER_HANDOFF.md"):
    opening = "\n".join(path.read_text(encoding="utf-8").splitlines()[:12])
    assert "历史归档" in opening and "handoff/final/" in opening, path

# Bundle provenance must be complete and executable.
manifest = json.loads((FINAL / "FINAL_MANIFEST.json").read_text())
bundle_meta = manifest["source_bundle"]
assert bundle_meta["path"] == "../v2/v2_source.bundle"
assert bundle_meta["sha256"] == sha256(BUNDLE)
assert bundle_meta["source_commit"] == BUNDLE_COMMIT
assert bundle_meta["ref"] == BUNDLE_REF
assert bundle_meta["scope"] == "HISTORICAL_SOURCE_ARCHIVE_NOT_CURRENT_REMOTE_HEAD"
verify_output = run_git("bundle", "verify", str(BUNDLE))
heads_output = run_git("bundle", "list-heads", str(BUNDLE))
assert "complete history" in verify_output
assert f"{BUNDLE_COMMIT} {BUNDLE_REF}" in heads_output
repro = (FINAL / "reproducibility/REPRODUCIBILITY.md").read_text(encoding="utf-8")
assert "git bundle verify handoff/v2/v2_source.bundle" in repro
assert "git clone -b v2 handoff/v2/v2_source.bundle" in repro

# Duplicate historical Q1 predictions must be explicitly positioned and byte-identical.
readme = (ROOT / "README.md").read_text(encoding="utf-8")
assert "handoff/q1_v2/" in readme and "历史副本" in readme
for name in ("q1_holdout_predictions.csv", "q1_holdout_predictions_b2_backup.csv"):
    copies = [
        ROOT / "handoff/q1_v2" / name,
        ROOT / "handoff/v2" / name,
        FINAL / "predictions" / name,
    ]
    assert len({sha256(path) for path in copies}) == 1, name

# Formal local links are checked contextually; external URLs and historical raw logs are excluded.
for path in FORMAL_DOCS:
    assert_local_markdown_links(path)

# All 47 formal deliverables must exist, be readable, and match the manifest hash list.
hashes = json.loads((FINAL / "OUTPUT_HASHES.json").read_text())
assert len(hashes) == 47, len(hashes)
for relative, expected in hashes.items():
    path = FINAL / relative
    assert path.is_file(), relative
    assert sha256(path) == expected, relative

# The platform schema remains a manual gate with all 12 requested checks.
submission = (ROOT / "audit/submission_format_check.md").read_text(encoding="utf-8")
assert submission.count("- [ ]") >= 12
assert "UNVERIFIED" in submission
assert "不覆盖" in submission and "q1_holdout_predictions.csv" in submission

print(
    "PASS: 20 issues retained; 47 formal hashes verified; claims, Bundle, "
    "archives, links, duplicate predictions and submission gate reconciled"
)
