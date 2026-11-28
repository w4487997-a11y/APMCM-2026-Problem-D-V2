"""Team-locked V2-02 element lookup table and deterministic A/B/X feature matrix builders."""

import csv
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from q1.baselines import sha256
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256

ANION_STOICHIOMETRY = {
    'O3': {'O': 3},
    'NO2': {'N': 1, 'O': 2},
    'FO2': {'F': 1, 'O': 2},
    'N2O': {'N': 2, 'O': 1},
    'N3': {'N': 3},
    'O2S': {'O': 2, 'S': 1},
    'FNO': {'F': 1, 'N': 1, 'O': 1},
}

# Locked choices confirmed by team for Round-1 (V2-02):
#   P07 = covalent_radius_cordero2008_mid_pm
#   P09 = outer_s, outer_p, outer_d, inner_4f subshells (valence totals deferred to V2-06)
#   X   = stoichiometric mean + population std (ddof=0)
PROPERTY_COLUMNS = {
    'P01': ('atomic_number_Z',),
    'P02': ('period',),
    'P03': ('group_iupac',),
    'P04': ('atomic_weight_ciaaw_abridged',),
    'P05': ('pauling_en_allred1961',),
    'P06': ('first_ie_nist_eV',),
    'P07': ('covalent_radius_cordero2008_mid_pm',),
    'P08': ('atomic_radius_rahm_pm',),
    'P09': ('outer_s_electrons', 'outer_p_electrons', 'outer_d_electrons', 'inner_4f_electrons'),
}

GROUP_PROPS = {
    'A': ('P03', 'P05', 'P06', 'P07', 'P09'),
    'B': ('P01', 'P02', 'P03', 'P05', 'P06', 'P07', 'P09'),
    'C': ('P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07', 'P08', 'P09'),
}


@dataclass(frozen=True)
class AblationSpec:
    name: str
    use_categorical: bool
    phys_group: str | None


ABLATION_SPECS = {
    'F0': AblationSpec('F0', True, None),
    'F1-A': AblationSpec('F1-A', False, 'A'),
    'F1-B': AblationSpec('F1-B', False, 'B'),
    'F1-C': AblationSpec('F1-C', False, 'C'),
    'F2-A': AblationSpec('F2-A', True, 'A'),
    'F2-B': AblationSpec('F2-B', True, 'B'),
    'F2-C': AblationSpec('F2-C', True, 'C'),
}


def group_element_columns(group_name):
    """Return deterministic ordered atomic CSV columns for group A, B, or C."""
    if group_name not in GROUP_PROPS:
        raise KeyError(f'Unknown feature group: {group_name}')
    cols = []
    for pid in GROUP_PROPS[group_name]:
        cols.extend(PROPERTY_COLUMNS[pid])
    return tuple(cols)


def load_verified_element_table(path=ELEMENT_TABLE_PATH, expected_sha256=ELEMENT_TABLE_SHA256):
    """Load the static 56-element CSV after strict SHA-256 checksum verification."""
    path = Path(path)
    actual_sha = sha256(path)
    if actual_sha != expected_sha256:
        raise ValueError(f'Element table SHA-256 mismatch: {actual_sha} != {expected_sha256}')
    with path.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 56:
        raise ValueError(f'Expected 56 elements, got {len(rows)}')
    table = {}
    all_cols = group_element_columns('C')
    for r in rows:
        sym = r['symbol']
        parsed = {}
        for col in all_cols:
            val = float(r[col])
            if not math.isfinite(val):
                raise ValueError(f'Non-finite element value for {sym}.{col}')
            parsed[col] = val
        table[sym] = parsed
    return table


def anion_stoich_stats(table, cols):
    """Precompute deterministic stoichiometric mean and population std (ddof=0) for all 7 X groups."""
    out = {}
    for xname, counts in ANION_STOICHIOMETRY.items():
        if sum(counts.values()) != 3:
            raise ValueError(f'Unexpected atom count for {xname}')
        atoms = [sym for sym, c in counts.items() for _ in range(c)]
        vec = []
        for col in cols:
            vals = np.array([table[a][col] for a in atoms], dtype=np.float64)
            vec.append(float(vals.mean()))
            vec.append(float(vals.std(ddof=0)))
        out[xname] = np.asarray(vec, dtype=np.float64)
    return out


def phys_feature_names(group_name):
    """Return ordered column names for the Round-1 base physicochemical matrix."""
    cols = group_element_columns(group_name)
    names = [f'A_{c}' for c in cols] + [f'B_{c}' for c in cols]
    for c in cols:
        names.append(f'X_{c}_mean')
        names.append(f'X_{c}_pop_std')
    return tuple(names)


def build_phys_matrix(composition, group_name, table=None):
    """Build deterministic (N, d_phys) float64 matrix for A, B, and X without derived features."""
    if table is None:
        table = load_verified_element_table()
    comp = np.asarray(composition, dtype=str)
    if comp.ndim != 2 or comp.shape[1] != 3:
        raise ValueError(f'Expected (N, 3) composition array, got shape {comp.shape}')
    cols = group_element_columns(group_name)
    ab_lut = {sym: np.array([table[sym][c] for c in cols], dtype=np.float64) for sym in table}
    x_lut = anion_stoich_stats(table, cols)

    n = len(comp)
    d = len(cols)
    out = np.empty((n, 4 * d), dtype=np.float64)
    for idx in range(n):
        a_sym, b_sym, x_sym = comp[idx, 0], comp[idx, 1], comp[idx, 2]
        out[idx, :d] = ab_lut[a_sym]
        out[idx, d:2 * d] = ab_lut[b_sym]
        out[idx, 2 * d:] = x_lut[x_sym]
    if not np.isfinite(out).all():
        raise ValueError('Non-finite value in constructed feature matrix')
    return out
