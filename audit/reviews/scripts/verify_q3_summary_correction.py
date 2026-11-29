#!/usr/bin/env python3
"""Targeted regression check for the Q3 baseline summary correction."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


source = (ROOT / "v2_2/run_quantum_and_p0_audit.py").read_text(encoding="utf-8")
assert 'int((-energy(b_mat, spins08)).min())' in source, "correct min-of-negated energy expression missing"
assert 'int(-energy(b_mat, spins08).min())' not in source, "legacy negated-min expression still active"

primary = load("handoff/final/quantum/q3_primary_spqc_summary.json")
dependency = load("experiments/final_integration/Q23_DEPENDENCY_AUDIT.json")["q3"]
handoff_dependency = load("handoff/final/evaluation/q23_dependency_audit.json")["q3"]

for name, payload in (
    ("primary", primary),
    ("dependency", dependency),
    ("handoff_dependency", handoff_dependency),
):
    baseline = payload["v2_baseline_spqc"]
    assert baseline["opt_ising_energy"] == -14310, (name, baseline["opt_ising_energy"])
    assert baseline["min_sample_energy"] == -14306, (name, baseline["min_sample_energy"])
    assert baseline["legal_08"] == 0, (name, baseline["legal_08"])

assert dependency == handoff_dependency, "dependency audit and handoff copy diverged"
print("PASS: Q3 summaries use legal optimum -14310 and illegal raw-sample minimum -14306")
