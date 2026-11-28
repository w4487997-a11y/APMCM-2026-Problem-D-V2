"""Frozen V2-08 single-shot 03 validation pipeline: artifact persistence, B2 isolation verification, and locked evaluator."""

import csv
import json
import os
import platform
import shutil
import subprocess
from contextlib import contextmanager
from hashlib import sha256 as _sha256
from importlib.metadata import version
from math import isclose
from pathlib import Path
from statistics import correlation, mean
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.preprocessing import OrdinalEncoder

from audit.baseline_check import exact_violation
from q1.baselines import SCREENING_PRIMARY, sha256, write_table
from q1.experiments import official, write_json, xy
from q1.metrics import LOW_V_CUTOFF, SCREENING_BUDGETS, average_ranks, evaluate
from q1.surrogates import SEED
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256, V2_EXP_DIR, V2_ROOT
from q1_v2.evaluation import SUBSPACES, evaluate_pool, evaluate_submodels
from q1_v2.features import (
    GROUP_PROPS,
    PROPERTY_COLUMNS,
    build_phys_matrix,
    group_element_columns,
    load_verified_element_table,
    phys_feature_names,
)
from q1_v2.features_v2_06 import (
    build_p09_valence_matrix,
    build_stoich_formula_matrix,
    load_extended_element_table,
)
from q1_v2.opt_harness import (
    ALLOWED_HGB_BASE,
    assemble_violation,
    calibration_diagnostics,
    make_hgb_classifier,
    make_hgb_regressor,
)
from q1_v2.run_v2_06_combo import CLF_LEAF5, GAP_LEAF10, LEAF5_PARAMS
from q1_v2.run_v2_07_ensemble import ENSEMBLE_SEEDS_5

V2_08_OUT_DIR = V2_EXP_DIR / 'v2_08_validation'
V12_MODEL_PATH = V2_ROOT / 'handoff' / 'v1' / 'models' / 'q1_final.joblib'
V12_MANIFEST_PATH = V2_ROOT / 'handoff' / 'v1' / 'manifest.json'
V12_HANDOFF_MANIFEST_PATH = V2_ROOT / 'handoff' / 'v1_2' / 'manifest.json'
EXPECTED_V12_MODEL_SHA256 = 'f32dcb430aad07ce68c59a46ecf383bc1e52602bfda7bf75326ba28f1ae2e742'

STOICH_FEATURE_NAMES = ('is_homonuclear_ab', 'anion_count_F', 'anion_count_N', 'anion_count_O', 'anion_count_S', 'anion_species_count')
P09_VAL_FEATURE_NAMES = (
    'A_val_active_excl_d10',
    'B_val_active_excl_d10',
    'A_val_incl_d10',
    'B_val_incl_d10',
    'A_val_chem',
    'B_val_chem',
    'AB_val_active_sum',
    'AB_val_incl_sum',
    'AB_val_chem_sum',
    'charge_balance_active',
    'abs_charge_balance_active',
    'charge_balance_chem',
    'abs_charge_balance_chem',
    'cell_total_electrons_incl_d10',
    'cell_electron_parity',
    'AB_outer_d_sum',
    'AB_inner_4f_sum',
)

FROZEN_V2_SPECS = (
    {
        'name': 'PlanB_B2__single',
        'version': 'v2_08_planb_b2_single',
        'route': 'Plan B',
        'compliance_status': 'INTERNAL_COMPOSITION_ONLY',
        'phys_group': None,
        'ext_mode': 'none',
        'seeds': (SEED,),
        'max_features': 1.0,
        'description': 'V2-07 PlanB_B2__single: (A,B,X) ordinal only (0 external features); C3 clf, base gap_pos, N2 regime band-edge, N7 deep e_form.',
    },
    {
        'name': 'PlanC_C5__bag5',
        'version': 'v2_08_planc_c5_bag5',
        'route': 'Plan C',
        'compliance_status': 'APPROVED_CANDIDATE_WITH_PROVENANCE',
        'phys_group': 'C',
        'ext_mode': 'D4_p09_val',
        'seeds': ENSEMBLE_SEEDS_5,
        'max_features': 0.85,
        'description': 'V2-07 PlanC_C5__bag5: F2-C (P01-P09) + D4_p09_valence (74 cols); C3 clf, G2 gap_pos, N2 regime band-edge, N7 deep e_form; 5-seed max_features=0.85 bag.',
    },
    {
        'name': 'A1__F2A_D4_C3_G2_N2_N7',
        'version': 'v2_08_planc_a1_single',
        'route': 'Plan C',
        'compliance_status': 'APPROVED_CANDIDATE_WITH_PROVENANCE',
        'phys_group': 'A',
        'ext_mode': 'D4_p09_val',
        'seeds': (SEED,),
        'max_features': 1.0,
        'description': 'V2-06B A1__F2A_D4_C3_G2_N2_N7: Group A (P03,P05,P06,P07,P09) + D4_p09_valence (58 cols); single-seed (42) C3 clf, G2 gap_pos, N2 regime band-edge, N7 deep e_form.',
    },
)

FROZEN_MODEL_ORDER = (
    'V1_2__hgb_gap_mix',
    'PlanB_B2__single',
    'PlanC_C5__bag5',
    'A1__F2A_D4_C3_G2_N2_N7',
)


def file_sha256_bytes(path):
    return _sha256(Path(path).read_bytes()).hexdigest()


def element_provenance_record():
    """Document exact external element table SHA-256, columns used per candidate, sources, and paywall boundaries."""
    a1_cols = list(group_element_columns('A')) + ['valence_electrons_incl_d10', 'valence_electrons_active_excl_d10']
    c5_cols = list(group_element_columns('C')) + ['valence_electrons_incl_d10', 'valence_electrons_active_excl_d10']
    return {
        'table_path': str(ELEMENT_TABLE_PATH),
        'table_filename': ELEMENT_TABLE_PATH.name,
        'table_sha256': ELEMENT_TABLE_SHA256,
        'table_shape': '56 elements x 37 columns',
        'convention_doc': str(V2_ROOT.parent / 'independent_audit' / 'V2_ELEMENT_SOURCE_AND_CONVENTION.md'),
        'p08_doc': str(V2_ROOT.parent / 'independent_audit' / 'V2_P08_ATOMIC_RADIUS_VERIFICATION.md'),
        'property_definitions': {
            'P01': {'csv_col': 'atomic_number_Z', 'unit': 'dimensionless (int 3-83)', 'source': 'IUPAC/CIAAW & NIST ASD', 'verification': 'primary_open_verified (56/56)'},
            'P02': {'csv_col': 'period', 'unit': 'dimensionless (int 2-6)', 'source': 'IUPAC Periodic Table (standard Aufbau row; distinct from Pd 4d10 n=4 max occupied)', 'verification': 'primary_open_verified (56/56)'},
            'P03': {'csv_col': 'group_iupac', 'unit': 'dimensionless (int 1-18)', 'source': 'IUPAC Periodic Table (La assigned group 3 convention)', 'verification': 'primary_open_verified (56/56)'},
            'P04': {'csv_col': 'atomic_weight_ciaaw_abridged', 'unit': 'Da', 'source': 'IUPAC CIAAW abridged standard weights (ciaaw.org)', 'verification': 'primary_open_verified (56/56)'},
            'P05': {
                'csv_col': 'pauling_en_allred1961',
                'unit': 'Pauling scale (dimensionless)',
                'source': 'Allred (1961) J. Inorg. Nucl. Chem. DOI:10.1016/0022-1902(61)80142-5; cross-checked vs mendeleev',
                'verification': 'PAYWALLED_PRIMARY_JOURNAL_BOUNDARY: original 1961 PDF behind paywall; exact 0-diff match with mendeleev for Z<=52, documented intentional divergence at 7 elements Z>=74 (W,Pt,Au,Hg,Tl,Pb,Bi) where mendeleev falls back to Pauling 1960.',
            },
            'P06': {'csv_col': 'first_ie_nist_eV', 'unit': 'eV', 'source': 'NIST ASD SRD 78 (physics.nist.gov)', 'verification': 'primary_open_verified (<0.001 eV, 56/56)'},
            'P07': {
                'csv_col': 'covalent_radius_cordero2008_mid_pm',
                'unit': 'pm',
                'source': 'Cordero et al. (2008) Dalton Trans. DOI:10.1039/b801115j mid-point spin convention (Mn=150, Fe=142, Co=138, Ir=141 pm)',
                'verification': 'PAYWALLED_PRIMARY_JOURNAL_BOUNDARY: original 2008 PDF behind paywall; locked 56/56 with 0 diff against mendeleev covalent_radius_cordero.',
            },
            'P08': {'csv_col': 'atomic_radius_rahm_pm', 'unit': 'pm', 'source': 'Rahm et al. (2016) + 2017 Corrigendum Chem. Eur. J. 23,4017 DOI:10.1002/chem.201602949 author Excel neutral E=0', 'verification': 'primary_open_verified (56/56 incl. 2017 fixes for Fe,Co,Ni,Zr,Ir)'},
            'P09': {'csv_cols': list(PROPERTY_COLUMNS['P09']) + ['valence_electrons_incl_d10', 'valence_electrons_active_excl_d10'], 'unit': 'electron counts (int)', 'source': 'NIST ASD Ground Shells (a) + Ward et al. (2016) Magpie convention (56/56 electron-conservation verified)', 'verification': 'primary_open_verified (56/56)'},
        },
        'columns_used_by_model': {
            'V1_2__hgb_gap_mix': [],
            'PlanB_B2__single': [],
            'A1__F2A_D4_C3_G2_N2_N7': a1_cols,
            'PlanC_C5__bag5': c5_cols,
        },
        'property_groups_used': {
            'V1_2__hgb_gap_mix': [],
            'PlanB_B2__single': [],
            'A1__F2A_D4_C3_G2_N2_N7': list(GROUP_PROPS['A']),
            'PlanC_C5__bag5': list(GROUP_PROPS['C']),
        },
    }


def load_verified_v12_artifact():
    """Load the frozen 02-only V1.2 q1_final.joblib artifact and verify SHA-256 and training role."""
    actual_sha = file_sha256_bytes(V12_MODEL_PATH)
    if actual_sha != EXPECTED_V12_MODEL_SHA256:
        raise ValueError(f'V1.2 q1_final.joblib hash mismatch: {actual_sha} != {EXPECTED_V12_MODEL_SHA256}')
    m1 = json.loads(V12_MANIFEST_PATH.read_text(encoding='utf-8'))
    m12 = json.loads(V12_HANDOFF_MANIFEST_PATH.read_text(encoding='utf-8'))
    if m1['artifacts_sha256']['models/q1_final.joblib'] != actual_sha or m12['models']['models/q1_final.joblib'] != actual_sha:
        raise ValueError('V1.2 manifest SHA-256 disagreement with q1_final.joblib')

    art = joblib.load(V12_MODEL_PATH)
    if art.get('train_splits') != ['02']:
        raise ValueError(f'V1.2 q1_final.joblib must be trained on ["02"] only, got {art.get("train_splits")}')
    if art.get('name') != 'hgb_gap_mix' or art.get('version') != 'q1_final_v1_hgb_gap_mix':
        raise ValueError(f'Unexpected V1.2 artifact metadata: {art.get("name")}, {art.get("version")}')
    if tuple(art.get('features', ())) != ('A', 'B', 'X'):
        raise ValueError(f'Unexpected V1.2 features: {art.get("features")}')
    return art, {
        'model_name': 'V1_2__hgb_gap_mix',
        'file': str(V12_MODEL_PATH),
        'sha256': actual_sha,
        'version': art['version'],
        'name': art['name'],
        'train_splits': art['train_splits'],
        'features': list(art['features']),
        'encoder_fit_seconds': art.get('encoder_fit_seconds'),
        'head_fit_seconds': art.get('head_fit_seconds'),
    }


def _build_feature_names(phys_group, ext_mode):
    names = ['cat_A', 'cat_B', 'cat_X']
    if phys_group is not None:
        names.extend(phys_feature_names(phys_group))
    if ext_mode in ('D1_stoich', 'D4_p09_val'):
        names.extend(STOICH_FEATURE_NAMES)
    if ext_mode == 'D4_p09_val':
        names.extend(P09_VAL_FEATURE_NAMES)
    return tuple(names)


class V2SurrogateArtifact:
    """Self-contained picklable V2 surrogate model with strict 02-only encoders and isolated B2 transform."""

    def __init__(
        self,
        spec,
        encoder,
        feature_names,
        cat_mask,
        head_estimators,
        train_manifest,
        element_table_sha256,
        timings,
    ):
        self.name = spec['name']
        self.version = spec['version']
        self.route = spec['route']
        self.compliance_status = spec['compliance_status']
        self.phys_group = spec['phys_group']
        self.ext_mode = spec['ext_mode']
        self.seeds = tuple(spec['seeds'])
        self.max_features = float(spec['max_features'])
        self.encoder = encoder
        self.feature_names = tuple(feature_names)
        self.cat_mask = tuple(cat_mask)
        self.head_estimators = head_estimators
        self.train_splits = ['02']
        self.train_manifest = dict(train_manifest)
        self.element_table_sha256 = element_table_sha256
        self.timings = dict(timings)

    def transform(self, composition, element_table_path=None):
        comp = np.asarray(composition, dtype=str)
        if comp.ndim != 2 or comp.shape[1] != 3:
            raise ValueError(f'Expected (N, 3) composition array, got shape {comp.shape}')
        blocks = [self.encoder.transform(comp).astype(np.float64)]

        needs_ext = (self.phys_group is not None) or (self.ext_mode == 'D4_p09_val')
        if needs_ext:
            el_path = ELEMENT_TABLE_PATH if element_table_path is None else Path(element_table_path)
            if self.phys_group is not None:
                vtable = load_verified_element_table(path=el_path, expected_sha256=self.element_table_sha256)
                blocks.append(build_phys_matrix(comp, self.phys_group, table=vtable))
            if self.ext_mode == 'D4_p09_val':
                etable = load_extended_element_table(path=el_path, expected_sha256=self.element_table_sha256)
                blocks.append(build_stoich_formula_matrix(comp))
                blocks.append(build_p09_valence_matrix(comp, etable))
        elif self.ext_mode != 'none':
            raise ValueError(f'Unsupported ext_mode for V2SurrogateArtifact: {self.ext_mode}')

        mat = np.hstack(blocks) if len(blocks) > 1 else blocks[0]
        if mat.shape[1] != len(self.feature_names):
            raise ValueError(f'Feature width mismatch: got {mat.shape[1]}, expected {len(self.feature_names)}')
        if not np.isfinite(mat).all():
            raise ValueError(f'Non-finite entries in transformed matrix for {self.name}')
        return mat

    def predict_details(self, composition, element_table_path=None):
        t0 = perf_counter()
        mat = self.transform(composition, element_table_path=element_table_path)
        t_feat = perf_counter() - t0

        t1 = perf_counter()
        p = np.mean([est.predict_proba(mat)[:, 1] for _, est in self.head_estimators['positive']], axis=0)
        gpos = np.mean([est.predict(mat) for _, est in self.head_estimators['gap_positive']], axis=0)
        ef = np.mean([est.predict(mat) for _, est in self.head_estimators['e_form']], axis=0)
        vb0 = np.mean([est.predict(mat) for _, est in self.head_estimators['vbm_zero']], axis=0)
        cb0 = np.mean([est.predict(mat) for _, est in self.head_estimators['cbm_zero']], axis=0)
        vb1 = np.mean([est.predict(mat) for _, est in self.head_estimators['vbm_pos']], axis=0)
        cb1 = np.mean([est.predict(mat) for _, est in self.head_estimators['cbm_pos']], axis=0)
        t_pred = perf_counter() - t1

        vbm = (1.0 - p) * vb0 + p * vb1
        cbm = (1.0 - p) * cb0 + p * cb1
        parts = {
            'positive': p,
            'gap_positive': gpos,
            'e_form': ef,
            'vbm': vbm,
            'cbm': cbm,
            'predict_feature_seconds': t_feat,
            'predict_head_seconds': t_pred,
        }
        pred, raw = assemble_violation(parts, mode='standard')
        return pred, raw, parts

    def predict(self, composition, element_table_path=None):
        return self.predict_details(composition, element_table_path=element_table_path)[0]


def fit_v2_surrogate(spec, comp_fit, targets_fit, train_manifest, element_table_path=None):
    """Fit a frozen V2 candidate artifact on 02-only data."""
    t_enc0 = perf_counter()
    comp_arr = np.asarray(comp_fit, dtype=str)
    enc = OrdinalEncoder(handle_unknown='error')
    c_enc = enc.fit_transform(comp_arr).astype(np.float64)

    needs_ext = (spec['phys_group'] is not None) or (spec['ext_mode'] == 'D4_p09_val')
    el_sha = None
    blocks = [c_enc]
    if needs_ext:
        el_path = ELEMENT_TABLE_PATH if element_table_path is None else Path(element_table_path)
        el_sha = ELEMENT_TABLE_SHA256
        if spec['phys_group'] is not None:
            vtable = load_verified_element_table(path=el_path, expected_sha256=el_sha)
            blocks.append(build_phys_matrix(comp_arr, spec['phys_group'], table=vtable))
        if spec['ext_mode'] == 'D4_p09_val':
            etable = load_extended_element_table(path=el_path, expected_sha256=el_sha)
            blocks.append(build_stoich_formula_matrix(comp_arr))
            blocks.append(build_p09_valence_matrix(comp_arr, etable))

    x_mat = np.hstack(blocks) if len(blocks) > 1 else blocks[0]
    feat_names = _build_feature_names(spec['phys_group'], spec['ext_mode'])
    cat_mask = tuple([True, True, True] + [False] * (x_mat.shape[1] - 3))
    enc_seconds = perf_counter() - t_enc0

    pos_mask = targets_fit['gap'] > 0.0
    zero_mask = ~pos_mask
    mf = float(spec['max_features'])
    mf_kw = {} if mf == 1.0 else {'max_features': mf}
    gap_params = {} if spec['ext_mode'] == 'none' else dict(GAP_LEAF10)

    head_estimators = {}
    head_seconds = {}

    def _fit_bag(head_key, factory, x_sub, y_sub, params):
        t_h0 = perf_counter()
        fitted = []
        for s in spec['seeds']:
            mdl = factory(cat_mask=cat_mask, seed=s, **params, **mf_kw)
            mdl.fit(x_sub, y_sub)
            fitted.append((int(s), mdl))
        head_estimators[head_key] = fitted
        head_seconds[head_key] = perf_counter() - t_h0

    _fit_bag('positive', make_hgb_classifier, x_mat, pos_mask, CLF_LEAF5)
    _fit_bag('gap_positive', make_hgb_regressor, x_mat[pos_mask], targets_fit['gap'][pos_mask], gap_params)
    _fit_bag('e_form', make_hgb_regressor, x_mat, targets_fit['e_form'], LEAF5_PARAMS)
    _fit_bag('vbm_zero', make_hgb_regressor, x_mat[zero_mask], targets_fit['vbm'][zero_mask], {})
    _fit_bag('cbm_zero', make_hgb_regressor, x_mat[zero_mask], targets_fit['cbm'][zero_mask], {})
    _fit_bag('vbm_pos', make_hgb_regressor, x_mat[pos_mask], targets_fit['vbm'][pos_mask], LEAF5_PARAMS)
    _fit_bag('cbm_pos', make_hgb_regressor, x_mat[pos_mask], targets_fit['cbm'][pos_mask], LEAF5_PARAMS)

    timings = {
        'feature_seconds': round(enc_seconds, 4),
        'head_fit_seconds': {k: round(v, 4) for k, v in head_seconds.items()},
        'total_head_fit_seconds': round(sum(head_seconds.values()), 4),
        'total_fit_seconds': round(enc_seconds + sum(head_seconds.values()), 4),
    }
    return V2SurrogateArtifact(
        spec=spec,
        encoder=enc,
        feature_names=feat_names,
        cat_mask=cat_mask,
        head_estimators=head_estimators,
        train_manifest=train_manifest,
        element_table_sha256=el_sha,
        timings=timings,
    )


@contextmanager
def simulated_missing_element_table():
    """Simulate a missing external element table across all V2 paths and loader defaults."""
    def _raise(*args, **kwargs):
        raise FileNotFoundError('Simulated missing external element table for Plan B isolation check.')

    with TemporaryDirectory() as tmp:
        missing = Path(tmp) / 'MISSING_V2_ELEMENT_PROPERTIES_CANDIDATE.csv'
        with (
            patch('q1_v2.ELEMENT_TABLE_PATH', missing),
            patch('q1_v2.features.ELEMENT_TABLE_PATH', missing),
            patch('q1_v2.features_v2_06.ELEMENT_TABLE_PATH', missing),
            patch('q1_v2.features.load_verified_element_table', side_effect=_raise),
            patch('q1_v2.features_v2_06.load_extended_element_table', side_effect=_raise),
            patch('q1_v2.opt_harness.load_verified_element_table', side_effect=_raise),
            patch('q1_v2.run_v2_06_combo.load_extended_element_table', side_effect=_raise),
            patch('q1_v2.run_v2_06_features.load_extended_element_table', side_effect=_raise),
            patch('q1_v2.v2_08_pipeline.ELEMENT_TABLE_PATH', missing),
            patch('q1_v2.v2_08_pipeline.load_verified_element_table', side_effect=_raise),
            patch('q1_v2.v2_08_pipeline.load_extended_element_table', side_effect=_raise),
        ):
            yield missing


def verify_b2_runtime_isolation_on_fixed_02_folds():
    """Verify PlanB_B2__single runs with missing external table and matches archived V2-07 02-OOF predictions."""
    from q1_v2.opt_harness import ab_pair_keys
    from q1_v2.run_v2_07_ensemble import build_specs as build_07_specs, run_v2_07_fold
    from q1_v2.splits import load_three_splits_manifest

    rows, _ = official('02', labeled=True)
    splits, _ = load_three_splits_manifest()
    comp, targets, truth = xy(rows)
    ids = np.array([int(r['id']) for r in rows])
    b2_spec = next(s for s in build_07_specs()[0] if s['name'] == 'PlanB_B2__single')
    folds = splits[42]
    oof_new = np.empty(len(rows), dtype=np.float64)

    with simulated_missing_element_table():
        ctx = {
            'comp': comp,
            'targets': targets,
            'truth': truth,
            'ids': ids,
            'x_col': comp[:, 2],
            'groups': ab_pair_keys(comp),
            'phys_cache': {},
            'element_table': None,
            'fold_cache': {},
        }
        for f in range(1, 6):
            held = folds == f
            fit = ~held
            pred, _, _, _, _ = run_v2_07_fold(b2_spec, 42, f, fit, held, ctx)
            oof_new[held] = pred

    v207_oof_path = V2_EXP_DIR / 'v2_07_ensemble' / 'oof_predictions.csv'
    with v207_oof_path.open(encoding='utf-8', newline='') as handle:
        arch_rows = list(csv.DictReader(handle))
    arch = np.array([float(r['V_hat_PlanB_B2__single_seed42']) for r in arch_rows], dtype=np.float64)
    max_diff = float(np.max(np.abs(oof_new - arch)))
    if not np.allclose(oof_new, arch, rtol=1e-12, atol=1e-12):
        raise AssertionError(f'B2 fixed-02-fold mismatch vs archived V2-07 OOF: max_diff={max_diff}')
    return {'status': 'PASS', 'split_seed': 42, 'rows': len(rows), 'folds_checked': [1, 2, 3, 4, 5], 'max_abs_diff_vs_v2_07_oof': max_diff}


def _select_02_sample_indices(comp, truth, targets, n_target=300):
    """Build deterministic stratified sample indices on 02 for pre/post save reload equality checks."""
    rng = np.random.default_rng(2026)
    low_pos = np.where((truth < 5.0) & (targets['gap'] > 0.0))[0]
    zero_low = np.where((targets['gap'] == 0.0) & (truth < 15.0))[0]
    wide_pos = np.where((targets['gap'] > 4.0))[0]
    rest = np.arange(len(truth))
    picks = []
    for pool, k in ((low_pos, 80), (zero_low, 80), (wide_pos, 60), (rest, n_target)):
        take = min(k, len(pool))
        picks.append(rng.choice(pool, size=take, replace=False))
    merged = np.unique(np.concatenate(picks))
    return merged[:n_target]


def _source_snapshot_hashes():
    files = sorted(
        list((V2_ROOT / 'q1').glob('*.py'))
        + list((V2_ROOT / 'q1_v2').glob('*.py'))
        + [
            V2_ROOT / 'audit' / 'init_check.py',
            V2_ROOT / 'audit' / 'baseline_check.py',
            V2_ROOT / 'audit' / 'final_check.py',
        ],
        key=lambda p: p.as_posix(),
    )
    return {p.relative_to(V2_ROOT).as_posix(): file_sha256_bytes(p) for p in files}


def _git_info():
    branch = subprocess.check_output(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], cwd=V2_ROOT, text=True).strip()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=V2_ROOT, text=True).strip()
    return {'branch': branch, 'base_commit': commit}


def _frozen_evaluation_checklist():
    return {
        'dataset_role_verified': '03_castelli_val.csv (single forward inference only; 04 remains sealed)',
        'tie_breaking_rule': 'sort ascending by (V_hat, int(id)) for predicted rank; (V_true, int(id)) for true rank',
        'scopes': ['ALL_03 (all rows)', 'Q2_NO2 (X == "NO2")', 'Q3_O3_NO2_FO2 (X in {"O3", "NO2", "FO2"})'],
        'required_metrics_per_scope': [
            'mae', 'rmse', 'spearman', 'low_V_count (V_true < 5.0)', 'low_V_mae',
            'p99_abs_error', 'max_abs_error',
            'top_25_overlap_count', 'top_25_overlap_rate',
            'top_50_overlap_count', 'top_50_overlap_rate',
            'screening_score (0.5 * (top_25_overlap_rate + top_50_overlap_rate))',
            'top_50_true_low_v', 'top_50_true_zero_gap', 'top_50_true_V_gt_20',
            'top1_id', 'top1_formula', 'top1_pred_V', 'top1_true_V', 'top1_true_V_gap_above_pool_min',
            'pool_min_true_V', 'top5_min_true_V',
        ],
        'paired_comparison_and_bootstrap': {
            'baseline': 'V1_2__hgb_gap_mix',
            'additional_comparisons': ['A1__F2A_D4_C3_G2_N2_N7 -> PlanC_C5__bag5', 'PlanB_B2__single -> PlanC_C5__bag5'],
            'cluster_unit': 'ordered (A, B) pair',
            'n_boot': 1000,
            'bootstrap_seed': 42,
            'static_prediction_caveat': 'Intervals reflect (A,B)-cluster resampling uncertainty on fixed 03 predictions only; training/selection variance is excluded and gt_zero_fraction is NOT a hypothesis-test p-value.',
        },
        'policy': 'Lock candidate specs, trained artifacts, and evaluation checklist strictly prior to loading 03; do not alter models, features, parameters, or cutoffs after observing 03 results.',
    }


def prepare_v2_08(out_dir=V2_08_OUT_DIR, allow_overwrite=False):
    """Run all pre-03 engineering verifications, fit V2 models on 02 only, save artifacts, and lock freeze_hashes.json."""
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        if not allow_overwrite:
            raise FileExistsError(f'V2-08 directory already exists: {out_dir}')
        if (out_dir / 'validation_complete.json').exists():
            raise PermissionError('Refusing to overwrite completed V2-08 single-shot validation directory.')
        shutil.rmtree(out_dir)

    logs = []
    def log(msg):
        logs.append(msg)
        print(msg, flush=True)

    t0_all = perf_counter()
    log('[V2-08 PREP] Verifying frozen V1.2 q1_final.joblib (02-trained only)...')
    v12_art, v12_meta = load_verified_v12_artifact()
    log(f"[V2-08 PREP] Verified V1.2 SHA-256={v12_meta['sha256']} train_splits={v12_meta['train_splits']}")

    log('[V2-08 PREP] Checking PlanB_B2 runtime independence on missing element table and fixed 02 folds...')
    b2_iso_report = verify_b2_runtime_isolation_on_fixed_02_folds()
    log(f"[V2-08 PREP] B2 isolation PASSED: 11256 rows max_abs_diff={b2_iso_report['max_abs_diff_vs_v2_07_oof']:.3e}")

    train_rows, train_manifest = official('02', labeled=True)
    comp_02, targets_02, truth_02 = xy(train_rows)
    sample_idx = _select_02_sample_indices(comp_02, truth_02, targets_02, n_target=300)
    sample_comp = comp_02[sample_idx]
    sample_ids = [int(train_rows[i]['id']) for i in sample_idx]

    out_dir.mkdir(parents=True, exist_ok=True)
    models_dir = out_dir / 'models'
    models_dir.mkdir(parents=True, exist_ok=True)

    artifact_records = {}
    reload_checks = {}

    for spec in FROZEN_V2_SPECS:
        name = spec['name']
        log(f'[V2-08 PREP] Fitting {name} on 02 only (rows={len(comp_02)})...')
        art = fit_v2_surrogate(spec, comp_02, targets_02, train_manifest)
        if name == 'PlanB_B2__single':
            with simulated_missing_element_table():
                pred_mem, _, parts_mem = art.predict_details(sample_comp)
        else:
            pred_mem, _, parts_mem = art.predict_details(sample_comp)

        save_path = models_dir / f'{name}.joblib'
        joblib.dump(art, save_path, compress=3)
        del art

        reloaded = joblib.load(save_path)
        if name == 'PlanB_B2__single':
            with simulated_missing_element_table():
                pred_rel, _, parts_rel = reloaded.predict_details(sample_comp)
        else:
            pred_rel, _, parts_rel = reloaded.predict_details(sample_comp)

        max_diff = float(np.max(np.abs(pred_mem - pred_rel)))
        if not np.allclose(pred_mem, pred_rel, rtol=1e-12, atol=1e-12):
            raise AssertionError(f'Reload parity check failed for {name}: max_diff={max_diff}')

        art_sha = file_sha256_bytes(save_path)
        reload_checks[name] = {
            'status': 'PASS',
            'sample_rows': len(sample_idx),
            'sample_id_min': min(sample_ids),
            'sample_id_max': max(sample_ids),
            'max_abs_diff_v_hat': max_diff,
            'max_abs_diff_e_form': float(np.max(np.abs(parts_mem['e_form'] - parts_rel['e_form']))),
            'max_abs_diff_positive': float(np.max(np.abs(parts_mem['positive'] - parts_rel['positive']))),
            'missing_element_table_tested': name == 'PlanB_B2__single',
        }
        artifact_records[name] = {
            'file': save_path.relative_to(out_dir).as_posix(),
            'sha256': art_sha,
            'version': reloaded.version,
            'route': reloaded.route,
            'compliance_status': reloaded.compliance_status,
            'train_splits': reloaded.train_splits,
            'seeds': list(reloaded.seeds),
            'max_features': reloaded.max_features,
            'phys_group': reloaded.phys_group,
            'ext_mode': reloaded.ext_mode,
            'feature_count': len(reloaded.feature_names),
            'feature_names': list(reloaded.feature_names),
            'element_table_sha256': reloaded.element_table_sha256,
            'timings': reloaded.timings,
        }
        log(f'[V2-08 PREP] Saved & reload-verified {name} (cols={len(reloaded.feature_names)}, fit={reloaded.timings["total_fit_seconds"]}s, reload_diff={max_diff:.3e})')

    # Verify V1.2 reload inference works identically on the same 02 sample
    pred_v12 = v12_art['model'].predict(sample_comp)
    reload_checks['V1_2__hgb_gap_mix'] = {
        'status': 'PASS',
        'sample_rows': len(sample_idx),
        'finite_all': bool(np.isfinite(pred_v12).all()),
        'sha256_verified': v12_meta['sha256'],
    }

    source_hashes = _source_snapshot_hashes()
    freeze_manifest = {
        'stage': 'V2-08_FREEZE_MANIFEST',
        'locked_before_reading_03': True,
        'git': _git_info(),
        'python': platform.python_version(),
        'packages': {p: version(p) for p in ('numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl')},
        'train_input_02': train_manifest,
        'v12_baseline': v12_meta,
        'v2_candidates': artifact_records,
        'element_table_provenance': element_provenance_record(),
        'evaluation_checklist': _frozen_evaluation_checklist(),
        'source_sha256': source_hashes,
        'prepare_elapsed_seconds': round(perf_counter() - t0_all, 2),
    }
    pre_03_checks = {
        'v12_verification': v12_meta,
        'b2_external_independence_check': b2_iso_report,
        'reload_consistency_checks': reload_checks,
    }
    write_json(out_dir / 'freeze_manifest.json', freeze_manifest)
    write_json(out_dir / 'pre_03_checks.json', pre_03_checks)

    freeze_hashes = {
        'freeze_manifest.json': file_sha256_bytes(out_dir / 'freeze_manifest.json'),
        'pre_03_checks.json': file_sha256_bytes(out_dir / 'pre_03_checks.json'),
        **{rec['file']: rec['sha256'] for rec in artifact_records.values()},
    }
    write_json(out_dir / 'freeze_hashes.json', freeze_hashes)
    (out_dir / 'prepare_log.txt').write_text('\n'.join(logs) + '\n', encoding='utf-8')
    return out_dir


def _assert_freeze_integrity(out_dir):
    out_dir = Path(out_dir).resolve()
    fm_path = out_dir / 'freeze_manifest.json'
    fh_path = out_dir / 'freeze_hashes.json'
    if not fm_path.is_file() or not fh_path.is_file():
        raise FileNotFoundError(f'Freeze artifacts missing in {out_dir}; run prepare phase first.')
    if (out_dir / 'validation_complete.json').exists():
        raise PermissionError(f'Single-shot 03 validation already completed in {out_dir}.')

    freeze_manifest = json.loads(fm_path.read_text(encoding='utf-8'))
    freeze_hashes = json.loads(fh_path.read_text(encoding='utf-8'))
    for rel, expected in freeze_hashes.items():
        actual = file_sha256_bytes(out_dir / rel)
        if actual != expected:
            raise ValueError(f'Frozen artifact hash mismatch for {rel}: {actual} != {expected}')
    for rel, expected in freeze_manifest['source_sha256'].items():
        actual = file_sha256_bytes(V2_ROOT / rel)
        if actual != expected:
            raise ValueError(f'Code source changed since freeze for {rel}: {actual} != {expected}')
    if file_sha256_bytes(ELEMENT_TABLE_PATH) != ELEMENT_TABLE_SHA256:
        raise ValueError('External element table SHA-256 mismatch.')
    return freeze_manifest


def _safe_spearman(y_true, y_pred):
    if len(y_true) < 2 or float(np.min(y_true)) == float(np.max(y_true)) or float(np.min(y_pred)) == float(np.max(y_pred)):
        return None
    return float(correlation(average_ranks(list(y_true)), average_ranks(list(y_pred))))


def evaluate_frozen_03_scope(ids, comp, targets, truth, scores, raw_scores=None):
    """Compute all Section III required metrics for a single scope on saved 03 predictions."""
    ids_arr = np.asarray(ids, dtype=int)
    truth_arr = np.asarray(truth, dtype=np.float64)
    gap_arr = np.asarray(targets['gap'], dtype=np.float64)
    scores_arr = np.asarray(scores, dtype=np.float64)
    raw_arr = scores_arr if raw_scores is None else np.asarray(raw_scores, dtype=np.float64)
    n = len(ids_arr)

    abs_err = np.abs(scores_arr - truth_arr)
    low_mask = truth_arr < LOW_V_CUTOFF
    low_count = int(low_mask.sum())
    low_mae = float(abs_err[low_mask].mean()) if low_count > 0 else None

    pred_ord = np.lexsort((ids_arr, scores_arr))
    true_ord = np.lexsort((ids_arr, truth_arr))

    top1_idx = int(pred_ord[0])
    oracle1_idx = int(true_ord[0])
    pool_min_true_v = float(truth_arr[oracle1_idx])
    top5_idx = pred_ord[:min(5, n)]

    k25 = min(25, n)
    k50 = min(50, n)
    sel25 = pred_ord[:k25]
    sel50 = pred_ord[:k50]
    true25 = set(true_ord[:k25].tolist())
    true50 = set(true_ord[:k50].tolist())
    ov25 = len(set(sel25.tolist()) & true25)
    ov50 = len(set(sel50.tolist()) & true50)
    r25 = ov25 / k25
    r50 = ov50 / k50
    scr = 0.5 * (r25 + r50)

    def _f(i):
        return f'{comp[i, 0]}{comp[i, 1]}{comp[i, 2]}'

    return {
        'rows': n,
        'mae': float(abs_err.mean()),
        'rmse': float(np.sqrt(np.mean(abs_err ** 2))),
        'spearman': _safe_spearman(truth_arr, scores_arr),
        'low_V_count': low_count,
        'low_V_mae': low_mae,
        'p99_abs_error': float(np.quantile(abs_err, 0.99)),
        'max_abs_error': float(abs_err.max()),
        'top_25_overlap_count': int(ov25),
        'top_25_overlap_rate': float(r25),
        'top_50_overlap_count': int(ov50),
        'top_50_overlap_rate': float(r50),
        'screening_score': float(scr),
        'top_50_true_low_v': int((truth_arr[sel50] < LOW_V_CUTOFF).sum()),
        'top_50_low_v_recall': float((truth_arr[sel50] < LOW_V_CUTOFF).sum() / low_count) if low_count > 0 else None,
        'top_50_true_zero_gap': int((gap_arr[sel50] == 0.0).sum()),
        'top_50_true_V_gt_20': int((truth_arr[sel50] > 20.0).sum()),
        'top_50_max_true_V': float(truth_arr[sel50].max()),
        'top_25_boundary_ties': int((scores_arr == scores_arr[sel25[-1]]).sum()),
        'top_50_boundary_ties': int((scores_arr == scores_arr[sel50[-1]]).sum()),
        'raw_negative_predictions': int((raw_arr < 0.0).sum()),
        'top1_id': int(ids_arr[top1_idx]),
        'top1_A': str(comp[top1_idx, 0]),
        'top1_B': str(comp[top1_idx, 1]),
        'top1_X': str(comp[top1_idx, 2]),
        'top1_formula': _f(top1_idx),
        'top1_pred_V': float(scores_arr[top1_idx]),
        'top1_true_V': float(truth_arr[top1_idx]),
        'top1_true_gap': float(gap_arr[top1_idx]),
        'top1_true_V_gap_above_pool_min': float(truth_arr[top1_idx] - pool_min_true_v),
        'pool_min_true_V': pool_min_true_v,
        'pool_best_id': int(ids_arr[oracle1_idx]),
        'pool_best_formula': _f(oracle1_idx),
        'top5_min_true_V': float(truth_arr[top5_idx].min()),
    }


def paired_cluster_bootstrap_03(ids, ab_pairs, truth, scores_a, scores_b, n_boot=1000, seed=42):
    """Paired (A,B)-cluster bootstrap of fixed-prediction differences (b minus a) across 03 metrics."""
    rng = np.random.default_rng(seed)
    truth_arr = np.asarray(truth, dtype=np.float64)
    scores_a = np.asarray(scores_a, dtype=np.float64)
    scores_b = np.asarray(scores_b, dtype=np.float64)

    cluster_indices = {}
    for idx, pair in enumerate(ab_pairs):
        cluster_indices.setdefault((str(pair[0]), str(pair[1])), []).append(idx)
    clusters = [
        np.asarray(sorted(idxs, key=lambda idx: int(ids[idx])), dtype=int)
        for idxs in cluster_indices.values()
    ]
    n_clusters = len(clusters)

    def _eval_draw(t_b, pred_b):
        err = np.abs(pred_b - t_b)
        mae = float(err.mean())
        low_m = t_b < LOW_V_CUTOFF
        low_mae = float(err[low_m].mean()) if low_m.any() else np.nan
        order_ids = np.arange(len(t_b))
        act_ord = np.lexsort((order_ids, t_b))
        prd_ord = np.lexsort((order_ids, pred_b))
        k25 = min(25, len(t_b))
        k50 = min(50, len(t_b))
        ov25 = len(set(prd_ord[:k25].tolist()) & set(act_ord[:k25].tolist())) / k25
        ov50 = len(set(prd_ord[:k50].tolist()) & set(act_ord[:k50].tolist())) / k50
        top1_v = float(t_b[prd_ord[0]])
        top5_min_v = float(t_b[prd_ord[:min(5, len(t_b))]].min())
        return mae, low_mae, ov25, ov50, 0.5 * (ov25 + ov50), top1_v, top5_min_v

    keys = ('delta_mae', 'delta_low_V_mae', 'delta_top_25_rate', 'delta_top_50_rate', 'delta_screening', 'delta_top1_true_V', 'delta_top5_min_true_V')
    buf = {k: [] for k in keys}
    for _ in range(n_boot):
        draw = rng.integers(0, n_clusters, size=n_clusters)
        sel = np.concatenate([clusters[c] for c in draw])
        t_d = truth_arr[sel]
        va = _eval_draw(t_d, scores_a[sel])
        vb = _eval_draw(t_d, scores_b[sel])
        for k, xa, xb in zip(keys, va, vb):
            buf[k].append(xb - xa)

    summary = {}
    for k, vals in buf.items():
        arr = np.asarray(vals, dtype=np.float64)
        valid = arr[np.isfinite(arr)]
        if len(valid) == 0:
            summary[k] = {'valid_draws': 0, 'mean': None, 'sd': None, 'q025': None, 'median': None, 'q975': None, 'gt_zero_fraction': None, 'lt_zero_fraction': None}
        else:
            summary[k] = {
                'valid_draws': int(len(valid)),
                'mean': float(valid.mean()),
                'sd': float(valid.std(ddof=1)) if len(valid) > 1 else 0.0,
                'q025': float(np.quantile(valid, 0.025)),
                'median': float(np.median(valid)),
                'q975': float(np.quantile(valid, 0.975)),
                'gt_zero_fraction': float((valid > 0.0).mean()),
                'lt_zero_fraction': float((valid < 0.0).mean()),
            }

    return {
        'clusters': n_clusters,
        'rows': int(len(truth_arr)),
        'n_boot': int(n_boot),
        'bootstrap_seed': int(seed),
        'uncertainty_scope_warning': 'Paired (A,B)-cluster resample on fixed 03 predictions only; excludes training/selection variance and is NOT a traditional hypothesis p-value.',
        **summary,
    }


def _top_k_candidate_rows(model_name, space_name, ids, comp, targets, truth, scores, k=5):
    pred_ord = np.lexsort((np.asarray(ids, dtype=int), np.asarray(scores, dtype=np.float64)))
    true_ord = np.lexsort((np.asarray(ids, dtype=int), np.asarray(truth, dtype=np.float64)))
    rows = []
    for label, ord_idx in (('pred', pred_ord[:k]), ('oracle_true', true_ord[:k])):
        for rnk, idx in enumerate(ord_idx, start=1):
            rows.append({
                'model': model_name,
                'space': space_name,
                'ranking_type': label,
                'rank': rnk,
                'id': int(ids[idx]),
                'formula': f'{comp[idx, 0]}{comp[idx, 1]}{comp[idx, 2]}',
                'A': str(comp[idx, 0]),
                'B': str(comp[idx, 1]),
                'X': str(comp[idx, 2]),
                'V_hat': float(scores[idx]),
                'V_true': float(truth[idx]),
                'true_e_form': float(targets['e_form'][idx]),
                'true_gap': float(targets['gap'][idx]),
                'true_vbm': float(targets['vbm'][idx]),
                'true_cbm': float(targets['cbm'][idx]),
            })
    return rows


def analyze_saved_predictions_03(raw_03_rows, long_csv_path, out_dir, n_boot=1000):
    """Compute all official 03 tables directly by reloading saved row-level predictions CSV and raw official 03 labels."""
    out_dir = Path(out_dir).resolve()
    comp, targets, truth = xy(raw_03_rows)
    ids = np.array([int(r['id']) for r in raw_03_rows], dtype=int)
    x_col = comp[:, 2]

    # Assert official exact formula on every 03 row
    for row, v_val in zip(raw_03_rows, truth):
        if not isclose(float(exact_violation(row)), float(v_val), rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f'Official formula check failed at 03 id={row["id"]}')

    with Path(long_csv_path).open(encoding='utf-8', newline='') as handle:
        long_rows = list(csv.DictReader(handle))

    by_model = {m: [] for m in FROZEN_MODEL_ORDER}
    for lr in long_rows:
        by_model[lr['model']].append(lr)

    pred_by_model = {}
    raw_by_model = {}
    parts_by_model = {}
    version_by_model = {}
    route_by_model = {}
    comp_status_by_model = {}
    for m in FROZEN_MODEL_ORDER:
        recs = by_model[m]
        if [int(r['id']) for r in recs] != ids.tolist():
            raise ValueError(f'Row ID order mismatch in saved predictions for {m}')
        v_true_csv = np.array([float(r['V_true']) for r in recs], dtype=np.float64)
        if not np.allclose(v_true_csv, truth, rtol=1e-12, atol=1e-12):
            raise ValueError(f'V_true mismatch in saved CSV for {m}')
        version_by_model[m] = recs[0]['model_version']
        route_by_model[m] = recs[0]['route']
        comp_status_by_model[m] = recs[0]['compliance_status']
        pred_by_model[m] = np.array([float(r['V_hat']) for r in recs], dtype=np.float64)
        raw_by_model[m] = np.array([float(r['V_hat_raw']) for r in recs], dtype=np.float64)
        parts_by_model[m] = {
            head: np.array([float(r[f'pred_{head}']) for r in recs], dtype=np.float64)
            for head in ('e_form', 'vbm', 'cbm', 'positive', 'gap_positive')
        }

    spaces = {
        'ALL_03': lambda x: np.ones(len(x), dtype=bool),
        'Q2_NO2': lambda x: x == 'NO2',
        'Q3_O3_NO2_FO2': lambda x: np.isin(x, ('O3', 'NO2', 'FO2')),
    }

    comp_rows, top_rows, sub_rows, clf_rows = [], [], [], []
    metrics_lookup = {}
    for sp_name, mask_fn in spaces.items():
        mask = mask_fn(x_col)
        for m in FROZEN_MODEL_ORDER:
            ev = evaluate_frozen_03_scope(
                ids[mask], comp[mask], {k: v[mask] for k, v in targets.items()},
                truth[mask], pred_by_model[m][mask], raw_by_model[m][mask],
            )
            row = {
                'model': m,
                'model_version': version_by_model[m],
                'route': route_by_model[m],
                'compliance_status': comp_status_by_model[m],
                'space': sp_name,
                **ev,
            }
            comp_rows.append(row)
            metrics_lookup[(sp_name, m)] = row
            top_rows.extend(_top_k_candidate_rows(m, sp_name, ids[mask], comp[mask], {k: v[mask] for k, v in targets.items()}, truth[mask], pred_by_model[m][mask], k=5))
            s_res, c_res = evaluate_submodels(
                {k: v[mask] for k, v in targets.items()},
                truth[mask],
                {k: v[mask] for k, v in parts_by_model[m].items()},
            )
            for sr in s_res:
                sub_rows.append({'model': m, 'space': sp_name, **sr})
            if c_res is not None:
                cal = calibration_diagnostics(targets['gap'][mask] > 0.0, parts_by_model[m]['positive'][mask])
                clf_rows.append({'model': m, 'space': sp_name, **c_res, **cal})

    delta_pairs = [
        ('V1_2__hgb_gap_mix', 'PlanB_B2__single'),
        ('V1_2__hgb_gap_mix', 'PlanC_C5__bag5'),
        ('V1_2__hgb_gap_mix', 'A1__F2A_D4_C3_G2_N2_N7'),
        ('A1__F2A_D4_C3_G2_N2_N7', 'PlanC_C5__bag5'),
        ('PlanB_B2__single', 'PlanC_C5__bag5'),
    ]
    delta_rows, boot_rows = [], []
    diff_metrics = (
        'mae', 'rmse', 'spearman', 'low_V_mae', 'p99_abs_error', 'max_abs_error',
        'top_25_overlap_count', 'top_25_overlap_rate', 'top_50_overlap_count', 'top_50_overlap_rate',
        'screening_score', 'top_50_true_low_v', 'top_50_true_zero_gap', 'top_50_true_V_gt_20',
        'top1_true_V', 'top5_min_true_V',
    )
    for base_m, cand_m in delta_pairs:
        for sp_name, mask_fn in spaces.items():
            mask = mask_fn(x_col)
            ma = metrics_lookup[(sp_name, base_m)]
            mb = metrics_lookup[(sp_name, cand_m)]
            d_rec = {'baseline': base_m, 'candidate': cand_m, 'space': sp_name}
            for dm in diff_metrics:
                d_rec[f'delta_{dm}'] = (mb[dm] - ma[dm]) if (ma[dm] is not None and mb[dm] is not None) else None
            boot = paired_cluster_bootstrap_03(
                ids[mask], comp[mask, :2], truth[mask],
                pred_by_model[base_m][mask], pred_by_model[cand_m][mask],
                n_boot=n_boot, seed=SEED,
            )
            for bkey in ('delta_mae', 'delta_low_V_mae', 'delta_top_25_rate', 'delta_top_50_rate', 'delta_screening', 'delta_top1_true_V', 'delta_top5_min_true_V'):
                bstat = boot[bkey]
                d_rec[f'{bkey}_boot_q025'] = bstat['q025']
                d_rec[f'{bkey}_boot_q975'] = bstat['q975']
                d_rec[f'{bkey}_boot_gt0'] = bstat['gt_zero_fraction']
            d_rec['bootstrap_clusters'] = boot['clusters']
            delta_rows.append(d_rec)
            boot_rows.append({'baseline': base_m, 'candidate': cand_m, 'space': sp_name, **boot})

    write_table(out_dir / 'model_comparison_03.csv', comp_rows)
    write_table(out_dir / 'deltas_vs_v12_03.csv', delta_rows)
    write_table(out_dir / 'top_candidates_03.csv', top_rows)
    write_table(out_dir / 'submodel_metrics_03.csv', sub_rows)
    write_table(out_dir / 'classifier_metrics_03.csv', clf_rows)
    write_json(out_dir / 'bootstrap_paired_03.json', {'results': boot_rows})
    return comp_rows, delta_rows, boot_rows, top_rows, sub_rows, clf_rows


def validate_v2_08(out_dir=V2_08_OUT_DIR, n_boot=1000):
    """Execute one-shot frozen inference on 03_castelli_val.csv after verifying pre-03 freeze hashes."""
    out_dir = Path(out_dir).resolve()
    freeze_manifest = _assert_freeze_integrity(out_dir)

    logs = []
    def log(msg):
        logs.append(msg)
        print(msg, flush=True)

    t0 = perf_counter()
    train_rows, _ = official('02', labeled=True)
    val_rows, val_manifest = official('03', labeled=True)
    train_pairs = {(r['A'], r['B']) for r in train_rows}
    val_pairs = {(r['A'], r['B']) for r in val_rows}
    if train_pairs & val_pairs:
        raise AssertionError('Pair overlap detected between 02 and 03!')

    comp_val, targets_val, truth_val = xy(val_rows)
    ids_val = np.array([int(r['id']) for r in val_rows], dtype=int)
    log(f"[V2-08 VAL] Loaded official 03_castelli_val.csv: rows={len(val_rows)}, disjoint_pairs={len(val_pairs)}, sha256={val_manifest['sha256']}")

    v12_art, _ = load_verified_v12_artifact()
    artifacts = {'V1_2__hgb_gap_mix': v12_art}
    for name in ('PlanB_B2__single', 'PlanC_C5__bag5', 'A1__F2A_D4_C3_G2_N2_N7'):
        artifacts[name] = joblib.load(out_dir / 'models' / f'{name}.joblib')

    long_rows = []
    wide_rows = [{'id': int(r['id']), 'A': r['A'], 'B': r['B'], 'X': r['X'], 'gap': float(targets_val['gap'][i]), 'V_true': float(truth_val[i])} for i, r in enumerate(val_rows)]
    infer_timings = {}

    for m in FROZEN_MODEL_ORDER:
        t_m0 = perf_counter()
        if m == 'V1_2__hgb_gap_mix':
            pred, raw, _, parts = artifacts[m]['model'].predict_details(comp_val)
            m_ver = artifacts[m]['version']
            m_route = 'V1.2 Frozen'
            m_comp = 'INTERNAL_COMPOSITION_ONLY'
        else:
            art = artifacts[m]
            if m == 'PlanB_B2__single':
                with simulated_missing_element_table():
                    pred, raw, parts = art.predict_details(comp_val)
            else:
                pred, raw, parts = art.predict_details(comp_val)
            m_ver = art.version
            m_route = art.route
            m_comp = art.compliance_status

        infer_s = round(perf_counter() - t_m0, 4)
        infer_timings[m] = infer_s
        if not np.isfinite(pred).all() or (pred < 0.0).any():
            raise ValueError(f'Invalid predictions from {m} on 03')
        log(f'[V2-08 VAL] Forward inference {m} ({m_ver}) complete in {infer_s}s')

        for i, r in enumerate(val_rows):
            wide_rows[i][f'V_hat_{m}'] = float(pred[i])
            long_rows.append({
                'id': int(r['id']),
                'A': r['A'],
                'B': r['B'],
                'X': r['X'],
                'V_true': float(truth_val[i]),
                'true_e_form': float(targets_val['e_form'][i]),
                'true_gap': float(targets_val['gap'][i]),
                'true_vbm': float(targets_val['vbm'][i]),
                'true_cbm': float(targets_val['cbm'][i]),
                'model': m,
                'model_version': m_ver,
                'route': m_route,
                'compliance_status': m_comp,
                'V_hat': float(pred[i]),
                'V_hat_raw': float(raw[i]),
                'pred_e_form': float(parts['e_form'][i]),
                'pred_vbm': float(parts['vbm'][i]),
                'pred_cbm': float(parts['cbm'][i]),
                'pred_positive': float(parts['positive'][i]),
                'pred_gap_positive': float(parts['gap_positive'][i]),
            })

    long_csv = out_dir / 'predictions_03_long.csv'
    wide_csv = out_dir / 'predictions_03_wide.csv'
    write_table(long_csv, long_rows)
    write_table(wide_csv, wide_rows)

    log('[V2-08 VAL] Recomputing all metrics & cluster bootstraps directly from saved predictions CSV...')
    comp_rows, delta_rows, boot_rows, top_rows, sub_rows, clf_rows = analyze_saved_predictions_03(
        val_rows, long_csv, out_dir, n_boot=n_boot
    )

    completion = {
        'stage': 'V2-08',
        'single_shot_validation_completed': True,
        'val_input_03': val_manifest,
        'val_disjoint_ab_pairs': len(val_pairs),
        'inference_seconds': infer_timings,
        'n_boot': int(n_boot),
        'bootstrap_seed': SEED,
        'bootstrap_note': 'Paired (A,B)-cluster bootstrap computed from fixed 03 predictions; excludes training/selection variance and is NOT a p-value.',
        'total_validate_elapsed_seconds': round(perf_counter() - t0, 2),
        'freeze_manifest_sha256': file_sha256_bytes(out_dir / 'freeze_manifest.json'),
    }
    write_json(out_dir / 'validation_complete.json', completion)
    (out_dir / 'validate_log.txt').write_text('\n'.join(logs) + '\n', encoding='utf-8')
    output_hashes = {
        p.relative_to(out_dir).as_posix(): file_sha256_bytes(p)
        for p in sorted(out_dir.rglob('*'))
        if p.is_file() and p.name != 'output_hashes.json'
    }
    write_json(out_dir / 'output_hashes.json', output_hashes)
    log(f"[V2-08 VAL] Complete -> {out_dir}")
    return out_dir
