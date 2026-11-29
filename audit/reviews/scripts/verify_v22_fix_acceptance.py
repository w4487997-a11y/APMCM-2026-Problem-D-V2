#!/usr/bin/env python3
"""Targeted acceptance checks for the V2.2 concentrated audit corrections."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
FINAL = ROOT / "handoff/final"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


primary = json.loads((FINAL / "quantum/q3_primary_spqc_summary.json").read_text())
dep = json.loads((ROOT / "experiments/final_integration/Q23_DEPENDENCY_AUDIT.json").read_text())
dep_copy = json.loads((FINAL / "evaluation/q23_dependency_audit.json").read_text())
for payload in (primary, dep["q3"], dep_copy["q3"]):
    baseline = payload["v2_baseline_spqc"]
    assert baseline["opt_ising_energy"] == -14310
    assert baseline["min_sample_energy"] == -14306
    assert baseline["legal_08"] == 0
assert dep == dep_copy

with (ROOT / "audit/reviews/V2_FINAL_ISSUE_REGISTER_20261129.csv").open(encoding="utf-8", newline="") as stream:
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

formal_text = "\n".join(
    path.read_text(encoding="utf-8")
    for path in [
        FINAL / "FINAL_ACCEPTANCE.md",
        FINAL / "FINAL_MODEL_SPECIFICATION.md",
        FINAL / "FINAL_MANIFEST.json",
        FINAL / "paper/FINAL_PAPER_HANDOFF.md",
        FINAL / "paper/FINAL_RESULTS_TABLE.csv",
        FINAL / "paper/PAPER_EVIDENCE_INDEX.md",
        FINAL / "paper/SCIENTIFIC_CLAIMS_REGISTER.md",
    ]
)
assert "INVALID_FOR_STRICT_NESTED_CLAIMS" in formal_text
assert "Shortlist_nested_selected regret=0.7584 (-23.4% vs V_hat)" not in formal_text
assert "Pre-Locked L3 & Independent Blind 12" not in formal_text

rank = (FINAL / "quantum/q3_rank_fidelity_benchmark.csv").read_text(encoding="utf-8")
assert "DEV_LOCKED_MONOTONIC" not in rank
assert "POSTHOC_FIXED_THRESHOLD_L3" in rank
assert "TRAIN_IN_SAMPLE_02_03_QUANTILE_L3" in rank

provenance = "\n".join(
    path.read_text(encoding="utf-8")
    for path in [
        FINAL / "provenance/element_provenance.json",
        FINAL / "provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md",
        FINAL / "provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md",
    ]
)
assert "file:///c:" not in provenance.lower()
assert "C:\\Users\\diana" not in provenance

hashes = json.loads((FINAL / "OUTPUT_HASHES.json").read_text())
for relative, expected in hashes.items():
    path = FINAL / relative
    assert path.is_file(), relative
    assert sha256(path) == expected, relative

print("PASS: 20 issues retained; Q3 summaries corrected; claims, provenance and hashes reconciled")
