"""Unit checks for leak-free V2 optimization harness, grouped calibration, and two-regime violation math."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

_V2_ROOT = Path(__file__).resolve().parents[3]
if str(_V2_ROOT) not in sys.path:
    sys.path.insert(0, str(_V2_ROOT))

from q1.experiments import official, xy
from q1_v2.opt_harness import (
    ab_pair_keys,
    assemble_violation,
    build_base_design,
    calibration_diagnostics,
    fit_predict_classifier_head,
)
from q1_v2.run_v2_02 import V2MixSurrogate, fit_v2_mix_fold
from q1_v2.features import ABLATION_SPECS
from q1_v2.splits import load_three_splits_manifest


class OptHarnessTests(unittest.TestCase):
    def test_f0_equivalence_with_v2_02(self):
        rows, _ = official('02', labeled=True)
        splits, _ = load_three_splits_manifest()
        comp, targets, _ = xy(rows)
        folds = splits[42]
        fit = folds != 1
        held = folds == 1
        mdl = fit_v2_mix_fold(ABLATION_SPECS['F0'], comp[fit], None, {k: v[fit] for k, v in targets.items()})
        pred_ref, raw_ref, parts_ref = mdl.predict_details(comp[held], None)

        x_fit, x_held, cat_mask = build_base_design(comp[fit], comp[held], use_categorical=True)
        groups_fit = ab_pair_keys(comp[fit])
        p_new = fit_predict_classifier_head(x_fit, targets['gap'][fit] > 0.0, groups_fit, x_held, cat_mask=cat_mask)
        self.assertTrue(np.allclose(p_new, parts_ref['positive'], atol=1e-12))
        parts_new = dict(parts_ref)
        parts_new['positive'] = p_new
        pred_new, raw_new = assemble_violation(parts_new, mode='standard')
        self.assertTrue(np.allclose(pred_new, pred_ref, atol=1e-12))
        self.assertTrue(np.allclose(raw_new, raw_ref, atol=1e-12))

    def test_grouped_platt_improves_or_keeps_valid_probs(self):
        rows, _ = official('02', labeled=True)
        splits, _ = load_three_splits_manifest()
        comp, targets, _ = xy(rows)
        folds = splits[42]
        fit = folds != 1
        held = folds == 1
        x_fit, x_held, cat_mask = build_base_design(comp[fit], comp[held], use_categorical=True)
        p_cal = fit_predict_classifier_head(
            x_fit, targets['gap'][fit] > 0.0, ab_pair_keys(comp[fit]), x_held,
            cat_mask=cat_mask, calibration='platt', pos_weight=4.0,
        )
        self.assertTrue(np.all((p_cal > 0.0) & (p_cal < 1.0)))
        diag = calibration_diagnostics(targets['gap'][held] > 0.0, p_cal)
        self.assertLess(diag['ece_10bin'], 0.03)

    def test_regime_mix_reduces_to_standard_when_zero_equals_pos(self):
        parts = {
            'e_form': np.array([0.5, 0.1]),
            'vbm_zero': np.array([6.0, 5.2]),
            'cbm_zero': np.array([4.0, 5.0]),
            'vbm_pos': np.array([6.0, 5.2]),
            'cbm_pos': np.array([4.0, 5.0]),
            'vbm': np.array([6.0, 5.2]),
            'cbm': np.array([4.0, 5.0]),
            'positive': np.array([0.8, 0.2]),
            'gap_positive': np.array([2.2, 0.5]),
        }
        p_std, r_std = assemble_violation(parts, mode='standard')
        p_reg, r_reg = assemble_violation(parts, mode='regime_mix')
        self.assertTrue(np.allclose(p_std, p_reg, atol=1e-12))
        self.assertTrue(np.allclose(r_std, r_reg, atol=1e-12))

    def test_v2_04_smear_and_v2_05_midgap_outputs_valid(self):
        from q1_v2.run_v2_04 import _fit_predict_gap_head
        rows, _ = official('02', labeled=True)
        splits, _ = load_three_splits_manifest()
        comp, targets, _ = xy(rows)
        folds = splits[42]
        fit = folds != 1
        held = folds == 1
        pos_fit = targets['gap'][fit] > 0.0
        x_fit, x_held, cat_mask = build_base_design(comp[fit], comp[held], use_categorical=True)
        grp_fit = ab_pair_keys(comp[fit])
        out_add = _fit_predict_gap_head(
            x_fit[pos_fit], targets['gap'][fit][pos_fit], grp_fit[pos_fit], x_held, cat_mask, 'add_smear', None
        )
        out_log = _fit_predict_gap_head(
            x_fit[pos_fit], targets['gap'][fit][pos_fit], grp_fit[pos_fit], x_held, cat_mask, 'log1p_smear', None
        )
        self.assertIn('gap_penalty_positive', out_add)
        self.assertTrue(np.all(np.isfinite(out_add['gap_penalty_positive'])) and np.all(out_add['gap_penalty_positive'] >= 0.0))
        self.assertTrue(np.all(np.isfinite(out_log['gap_positive'])) and np.all(out_log['gap_positive'] >= 0.0))


if __name__ == '__main__':
    unittest.main()
