"""Isolated Q1 V2 research and unified evaluation package (feat/q1-v2-deep-opt)."""

from pathlib import Path

V2_ROOT = Path(__file__).resolve().parents[1]
V2_EXP_DIR = V2_ROOT / 'experiments' / 'q1_v2'
V2_CONFIG_DIR = V2_EXP_DIR / 'config'
V2_01_DIR = V2_EXP_DIR / 'v2_01_baseline'
ELEMENT_TABLE_PATH = V2_ROOT.parent / 'independent_audit' / 'V2_ELEMENT_PROPERTIES_CANDIDATE.csv'
ELEMENT_TABLE_SHA256 = '94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84'
