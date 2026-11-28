"""Derived physicochemical features (P09 valence totals, diffs/ratios, tolerance factor) and leak-free grouped OOF target encodings for V2-06."""

import csv
import math
from pathlib import Path

import numpy as np
from sklearn.model_selection import GroupKFold

from q1.baselines import sha256
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256
from q1_v2.features import ANION_STOICHIOMETRY

EXTRA_VALENCE_COLS = (
    'group_iupac',
    'pauling_en_allred1961',
    'first_ie_nist_eV',
    'covalent_radius_cordero2008_mid_pm',
    'atomic_radius_rahm_pm',
    'atomic_number_Z',
    'atomic_weight_ciaaw_abridged',
    'outer_d_electrons',
    'inner_4f_electrons',
    'valence_electrons_incl_d10',
    'valence_electrons_active_excl_d10',
    'has_anomalous_sd_or_La_filling',
)


def load_extended_element_table(path=ELEMENT_TABLE_PATH, expected_sha256=ELEMENT_TABLE_SHA256):
    """Load extended verified element properties including P09 valence totals after SHA-256 verification."""
    path = Path(path)
    actual_sha = sha256(path)
    if actual_sha != expected_sha256:
        raise ValueError(f'Element table SHA-256 mismatch: {actual_sha} != {expected_sha256}')
    with path.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 56:
        raise ValueError(f'Expected 56 elements, got {len(rows)}')
    table = {}
    for r in rows:
        sym = r['symbol']
        parsed = {}
        for col in EXTRA_VALENCE_COLS:
            val = float(r[col])
            if not math.isfinite(val):
                raise ValueError(f'Non-finite {sym}.{col}')
            parsed[col] = val
        parsed['val_chem'] = (
            parsed['valence_electrons_incl_d10']
            if parsed['group_iupac'] <= 10.0
            else parsed['valence_electrons_active_excl_d10']
        )
        table[sym] = parsed
    return table


def _anion_vec(x_sym):
    counts = ANION_STOICHIOMETRY[x_sym]
    nf = float(counts.get('F', 0))
    nn = float(counts.get('N', 0))
    no = float(counts.get('O', 0))
    ns = float(counts.get('S', 0))
    nspec = float(len(counts))
    return nf, nn, no, ns, nspec


def build_stoich_formula_matrix(composition):
    """Build strictly internal (zero-external-data) formula/stoichiometry features from A, B, X strings only."""
    comp = np.asarray(composition, dtype=str)
    out = np.empty((len(comp), 6), dtype=np.float64)
    for idx in range(len(comp)):
        a_sym, b_sym, x_sym = comp[idx, 0], comp[idx, 1], comp[idx, 2]
        nf, nn, no, ns, nspec = _anion_vec(x_sym)
        out[idx, 0] = 1.0 if a_sym == b_sym else 0.0
        out[idx, 1] = nf
        out[idx, 2] = nn
        out[idx, 3] = no
        out[idx, 4] = ns
        out[idx, 5] = nspec
    return out


def build_site_contrast_matrix(composition, phys_group='C', ext_table=None):
    """Build directed physical contrasts, ratios, and Goldschmidt-like geometric proxies using allowed group properties."""
    if ext_table is None:
        ext_table = load_extended_element_table()
    comp = np.asarray(composition, dtype=str)
    if phys_group not in ('A', 'B', 'C'):
        raise ValueError(f'Invalid phys_group for contrasts: {phys_group}')

    x_means = {}
    for xname, counts in ANION_STOICHIOMETRY.items():
        atoms = [sym for sym, c in counts.items() for _ in range(c)]
        x_means[xname] = {
            col: float(np.mean([ext_table[a][col] for a in atoms]))
            for col in ('pauling_en_allred1961', 'first_ie_nist_eV', 'covalent_radius_cordero2008_mid_pm', 'atomic_radius_rahm_pm')
        }

    sqrt2 = math.sqrt(2.0)
    cols_count = 13 + (6 if phys_group == 'C' else 0)
    out = np.empty((len(comp), cols_count), dtype=np.float64)
    for idx in range(len(comp)):
        a = ext_table[comp[idx, 0]]
        b = ext_table[comp[idx, 1]]
        xm = x_means[comp[idx, 2]]
        rcov_x = xm['covalent_radius_cordero2008_mid_pm']
        vals = [
            a['pauling_en_allred1961'] - b['pauling_en_allred1961'],
            b['pauling_en_allred1961'] - xm['pauling_en_allred1961'],
            a['pauling_en_allred1961'] - xm['pauling_en_allred1961'],
            0.5 * (a['pauling_en_allred1961'] + b['pauling_en_allred1961']),
            a['first_ie_nist_eV'] - b['first_ie_nist_eV'],
            b['first_ie_nist_eV'] - xm['first_ie_nist_eV'],
            a['covalent_radius_cordero2008_mid_pm'] - b['covalent_radius_cordero2008_mid_pm'],
            b['covalent_radius_cordero2008_mid_pm'] - rcov_x,
            a['covalent_radius_cordero2008_mid_pm'] / b['covalent_radius_cordero2008_mid_pm'],
            b['covalent_radius_cordero2008_mid_pm'] / rcov_x,
            (a['covalent_radius_cordero2008_mid_pm'] + rcov_x) / (sqrt2 * (b['covalent_radius_cordero2008_mid_pm'] + rcov_x)),
            a['group_iupac'] - b['group_iupac'],
            a['group_iupac'] + b['group_iupac'],
        ]
        if phys_group == 'C':
            ratom_x = xm['atomic_radius_rahm_pm']
            vals.extend([
                a['atomic_radius_rahm_pm'] - a['covalent_radius_cordero2008_mid_pm'],
                b['atomic_radius_rahm_pm'] - b['covalent_radius_cordero2008_mid_pm'],
                a['atomic_radius_rahm_pm'] - b['atomic_radius_rahm_pm'],
                (a['atomic_radius_rahm_pm'] + ratom_x) / (sqrt2 * (b['atomic_radius_rahm_pm'] + ratom_x)),
                a['atomic_weight_ciaaw_abridged'] - b['atomic_weight_ciaaw_abridged'],
                a['atomic_number_Z'] - b['atomic_number_Z'],
            ])
        out[idx] = vals
    return out


def build_p09_valence_matrix(composition, ext_table=None):
    """Build P09 total valence-electron counts, charge balance proxies, and unit-cell electron parity features."""
    if ext_table is None:
        ext_table = load_extended_element_table()
    comp = np.asarray(composition, dtype=str)

    x_sums = {}
    for xname, counts in ANION_STOICHIOMETRY.items():
        atoms = [sym for sym, c in counts.items() for _ in range(c)]
        nf, nn, no, ns, _ = _anion_vec(xname)
        x_sums[xname] = {
            'val_active_sum': float(sum(ext_table[a]['valence_electrons_active_excl_d10'] for a in atoms)),
            'val_incl_sum': float(sum(ext_table[a]['valence_electrons_incl_d10'] for a in atoms)),
            'octet_demand': float(1.0 * nf + 2.0 * (no + ns) + 3.0 * nn),
        }

    out = np.empty((len(comp), 17), dtype=np.float64)
    for idx in range(len(comp)):
        a = ext_table[comp[idx, 0]]
        b = ext_table[comp[idx, 1]]
        xs = x_sums[comp[idx, 2]]
        val_act_ab = a['valence_electrons_active_excl_d10'] + b['valence_electrons_active_excl_d10']
        val_inc_ab = a['valence_electrons_incl_d10'] + b['valence_electrons_incl_d10']
        val_chem_ab = a['val_chem'] + b['val_chem']
        bal_act = val_act_ab - xs['octet_demand']
        bal_chem = val_chem_ab - xs['octet_demand']
        tot_inc = val_inc_ab + xs['val_incl_sum']
        parity = float(int(round(tot_inc)) % 2)
        out[idx] = [
            a['valence_electrons_active_excl_d10'],
            b['valence_electrons_active_excl_d10'],
            a['valence_electrons_incl_d10'],
            b['valence_electrons_incl_d10'],
            a['val_chem'],
            b['val_chem'],
            val_act_ab,
            val_inc_ab,
            val_chem_ab,
            bal_act,
            abs(bal_act),
            bal_chem,
            abs(bal_chem),
            tot_inc,
            parity,
            a['outer_d_electrons'] + b['outer_d_electrons'],
            a['inner_4f_electrons'] + b['inner_4f_electrons'],
        ]
    return out


def _m_estimate_encode(keys_tr, y_tr, keys_te, prior=None, smoothing=10.0):
    g_mean = float(np.mean(y_tr)) if prior is None else float(prior)
    sums = {}
    cnts = {}
    for k, val in zip(keys_tr, y_tr):
        sums[k] = sums.get(k, 0.0) + float(val)
        cnts[k] = cnts.get(k, 0) + 1
    out = np.empty(len(keys_te), dtype=np.float64)
    for i, k in enumerate(keys_te):
        c = cnts.get(k, 0)
        s = sums.get(k, 0.0)
        out[i] = (s + smoothing * g_mean) / (c + smoothing)
    return out


def build_grouped_oof_pair_encodings(comp_fit, targets_fit, groups_fit, comp_held, n_splits=5, smoothing=10.0):
    """Leak-free inner (A,B)-grouped OOF M-estimate target encodings for A|X and B|X interactions."""
    c_fit = np.asarray(comp_fit, dtype=str)
    c_held = np.asarray(comp_held, dtype=str)
    ax_fit = np.array([f'{r[0]}|{r[2]}' for r in c_fit], dtype=object)
    bx_fit = np.array([f'{r[1]}|{r[2]}' for r in c_fit], dtype=object)
    ax_held = np.array([f'{r[0]}|{r[2]}' for r in c_held], dtype=object)
    bx_held = np.array([f'{r[1]}|{r[2]}' for r in c_held], dtype=object)

    y_specs = [
        ('pos', (targets_fit['gap'] > 0.0).astype(np.float64), np.ones(len(c_fit), dtype=bool)),
        ('eform', targets_fit['e_form'].astype(np.float64), np.ones(len(c_fit), dtype=bool)),
        ('vbm', targets_fit['vbm'].astype(np.float64), np.ones(len(c_fit), dtype=bool)),
        ('cbm', targets_fit['cbm'].astype(np.float64), np.ones(len(c_fit), dtype=bool)),
        ('gpos', targets_fit['gap'].astype(np.float64), targets_fit['gap'] > 0.0),
    ]

    uniq = int(len(np.unique(groups_fit)))
    k = min(int(n_splits), uniq)
    gkf = GroupKFold(n_splits=k)
    splits_list = list(gkf.split(c_fit, targets_fit['gap'], groups_fit))

    cols_fit = []
    cols_held = []
    for _, y_arr, subset_mask in y_specs:
        for key_fit, key_held in ((ax_fit, ax_held), (bx_fit, bx_held)):
            oof_col = np.empty(len(c_fit), dtype=np.float64)
            for tr_idx, va_idx in splits_list:
                tr_sub = tr_idx[subset_mask[tr_idx]]
                prior = float(y_arr[tr_sub].mean()) if len(tr_sub) else float(y_arr[subset_mask].mean())
                oof_col[va_idx] = _m_estimate_encode(
                    key_fit[tr_sub], y_arr[tr_sub], key_fit[va_idx], prior=prior, smoothing=smoothing
                )
            full_prior = float(y_arr[subset_mask].mean())
            held_col = _m_estimate_encode(
                key_fit[subset_mask], y_arr[subset_mask], key_held, prior=full_prior, smoothing=smoothing
            )
            cols_fit.append(oof_col)
            cols_held.append(held_col)

    return np.column_stack(cols_fit), np.column_stack(cols_held)
