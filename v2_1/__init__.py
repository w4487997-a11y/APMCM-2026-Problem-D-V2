"""Isolated V2.1 targeted optimization package (strictly inside apmcmdq1-v2.1)."""

from pathlib import Path

V21_ROOT = Path(__file__).resolve().parents[1]
V21_EXP_DIR = V21_ROOT / "experiments" / "v2_1"
V21_TRACK1_DIR = V21_EXP_DIR / "01_top1_reliability"
V21_TRACK2_DIR = V21_EXP_DIR / "02_feature_marginal_contribution"
V21_TRACK3_DIR = V21_EXP_DIR / "03_quantum_stability"
V21_TRACK4_DIR = V21_EXP_DIR / "04_integrated_evaluation"
