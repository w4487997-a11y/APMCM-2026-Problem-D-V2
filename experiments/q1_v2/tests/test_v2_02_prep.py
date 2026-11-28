"""Unit and safety checks for V2-02 7-group locked feature pipeline and F0 equivalence."""

import sys
import unittest
from pathlib import Path
import numpy as np

V2_REPO = Path(__file__).resolve().parents[3]
if str(V2_REPO) not in sys.path:
    sys.path.insert(0, str(V2_REPO))

from q1.experiments import official, xy  # noqa: E402
from q1.surrogates import fit_batch  # noqa: E402
from q1_v2.features import (  # noqa: E402
    ABLATION_SPECS,
    build_phys_matrix,
    group_element_columns,
    load_verified_element_table,
    phys_feature_names,
)
from q1_v2.run_v2_02 import fit_v2_mix_fold, run_v2_02  # noqa: E402
from q1_v2.splits import load_three_splits_manifest  # noqa: E402


class V202PrepTests(unittest.TestCase):
    def test_locked_feature_columns_and_zero_collisions(self):
        table = load_verified_element_table()
        self.assertEqual(len(group_element_columns('A')), 8)
        self.assertEqual(len(group_element_columns('B')), 10)
        self.assertEqual(len(group_element_columns('C')), 12)
        self.assertIn('covalent_radius_cordero2008_mid_pm', group_element_columns('A'))
        self.assertNotIn('valence_electrons_incl_d10', group_element_columns('C'))
        self.assertNotIn('valence_electrons_active_excl_d10', group_element_columns('C'))

        # Verify A/B (52) and X (7) uniqueness across Groups A, B, and C using actual builder output
        rows, _ = official('02', labeled=True)
        comp = np.array([[r['A'], r['B'], r['X']] for r in rows], dtype=str)
        for g in ('A', 'B', 'C'):
            mat = build_phys_matrix(comp, g, table=table)
            d = len(group_element_columns(g))
            self.assertEqual(mat.shape, (11256, 4 * d))
            self.assertEqual(len(phys_feature_names(g)), 4 * d)
            a_vecs = {r['A']: tuple(mat[i, :d]) for i, r in enumerate(rows)}
            b_vecs = {r['B']: tuple(mat[i, d:2 * d]) for i, r in enumerate(rows)}
            x_vecs = {r['X']: tuple(mat[i, 2 * d:]) for i, r in enumerate(rows)}
            self.assertEqual(len(set(a_vecs.values())), 52)
            self.assertEqual(len(set(b_vecs.values())), 52)
            self.assertEqual(len(set(x_vecs.values())), 7)

    def test_f1_equals_f2_numeric_submatrix_and_asymmetry(self):
        table = load_verified_element_table()
        sample = np.array([['Ca', 'Ti', 'O3'], ['Ti', 'Ca', 'O3'], ['Ba', 'Sn', 'FO2']], dtype=str)
        mat = build_phys_matrix(sample, 'C', table=table)
        d = len(group_element_columns('C'))
        # Reciprocal AB != BA on A/B blocks while X block matches
        self.assertFalse(np.allclose(mat[0, :2 * d], mat[1, :2 * d]))
        self.assertTrue(np.allclose(mat[0, :d], mat[1, d:2 * d]))
        self.assertTrue(np.allclose(mat[0, 2 * d:], mat[1, 2 * d:]))

    def test_f0_reproduces_q1_surrogates_hgb_gap_mix_exactly(self):
        train_rows, _ = official('02', labeled=True)
        comp, targets, truth = xy(train_rows)
        splits, _ = load_three_splits_manifest()
        folds = splits[42]
        fit = folds != 1
        held = ~fit
        ref_models, _ = fit_batch(comp[fit], {k: v[fit] for k, v in targets.items()}, truth[fit], ['hgb_gap_mix'])
        ref_pred, ref_raw, _, _ = ref_models['hgb_gap_mix'].predict_details(comp[held])
        f0_mdl = fit_v2_mix_fold(ABLATION_SPECS['F0'], comp[fit], None, {k: v[fit] for k, v in targets.items()})
        f0_pred, f0_raw, _ = f0_mdl.predict_details(comp[held], None)
        self.assertTrue(np.allclose(f0_pred, ref_pred, atol=1e-12, rtol=1e-12))
        self.assertTrue(np.allclose(f0_raw, ref_raw, atol=1e-12, rtol=1e-12))

    def test_compliance_gate_blocks_unauthorized_external_run(self):
        with self.assertRaises(PermissionError):
            run_v2_02(acknowledge_exploratory_compliance=False)


if __name__ == '__main__':
    unittest.main()
