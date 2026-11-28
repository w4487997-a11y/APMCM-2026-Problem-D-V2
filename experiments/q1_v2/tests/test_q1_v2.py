"""Tests for Q1 V2 split invariance, unified merged-OOF evaluator, bootstrap, and element CSV."""

import csv
import sys
import unittest
from pathlib import Path
import numpy as np

V2_REPO = Path(__file__).resolve().parents[3]
if str(V2_REPO) not in sys.path:
    sys.path.insert(0, str(V2_REPO))

from audit.init_check import read_csv  # noqa: E402
from q1.baselines import load_inputs, sha256  # noqa: E402
from q1.experiments import official, xy  # noqa: E402
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256  # noqa: E402
from q1_v2.evaluation import (  # noqa: E402
    SUBSPACES,
    evaluate_pool,
    evaluate_submodels,
    paired_cluster_bootstrap,
)
from q1_v2.splits import compute_three_splits, load_three_splits_manifest  # noqa: E402


class V2PrepTests(unittest.TestCase):
    def test_persisted_three_splits_manifest_integrity(self):
        splits, meta = load_three_splits_manifest()
        self.assertEqual(meta['rows'], 11256)
        self.assertEqual(set(splits), {42, 1729, 31415})
        for s in (42, 1729, 31415):
            self.assertEqual(len(splits[s]), 11256)
            self.assertEqual(meta['split_diagnostics'][str(s)]['missing_train_categories'], 0)
    def test_element_table_hash_and_schema(self):
        self.assertTrue(ELEMENT_TABLE_PATH.is_file())
        self.assertEqual(sha256(ELEMENT_TABLE_PATH), ELEMENT_TABLE_SHA256)
        with ELEMENT_TABLE_PATH.open(encoding='utf-8', newline='') as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 56)
        self.assertIn('primary_open_verified_props', rows[0])
        self.assertIn('curated_crosscheck_paywalled_primary_props', rows[0])
        pd_row = next(r for r in rows if r['symbol'] == 'Pd')
        self.assertEqual(pd_row['period'], '5')
        self.assertEqual(pd_row['outer_s_electrons'], '0')
        self.assertEqual(pd_row['outer_d_electrons'], '10')

    def test_three_splits_cover_all_categories_without_leakage(self):
        ids, comp, truth, splits, _, diagnostics = compute_three_splits()
        self.assertEqual(len(ids), 11256)
        self.assertEqual(set(splits), {42, 1729, 31415})
        for s, meta in diagnostics.items():
            self.assertEqual(meta['ordered_pairs'], 1608)
            self.assertEqual(meta['missing_train_categories'], 0)

    def test_archived_seed42_merged_oof_matches_audit_benchmarks(self):
        train_rows, _ = official('02', labeled=True)
        comp, targets, truth = xy(train_rows)
        ids = np.array([int(r['id']) for r in train_rows])
        _, oof_rows = read_csv(V2_REPO / 'experiments' / 'q1_ablation_v1' / 'oof_predictions.csv')
        self.assertEqual([int(r['id']) for r in oof_rows], ids.tolist())
        mix_scores = np.array([float(r['V_hat_hgb_gap_mix']) for r in oof_rows])
        exp_scores = np.array([float(r['V_hat_hgb_gap_expected']) for r in oof_rows])
        x_col = comp[:, 2]

        all_mix = evaluate_pool(ids, truth, targets['gap'], mix_scores)
        all_exp = evaluate_pool(ids, truth, targets['gap'], exp_scores)
        self.assertAlmostEqual(all_mix['screening_score'], 0.30, places=6)
        self.assertAlmostEqual(all_exp['screening_score'], 0.36, places=6)

        q2_mask = SUBSPACES['Q2_NO2'](x_col)
        q2_mix = evaluate_pool(ids[q2_mask], truth[q2_mask], targets['gap'][q2_mask], mix_scores[q2_mask])
        self.assertEqual(q2_mix['low_V_count'], 29)
        self.assertAlmostEqual(q2_mix['screening_score'], 0.39, places=6)
        self.assertAlmostEqual(q2_mix['top_25_low_v_recall'], q2_mix['top_25_true_low_v'] / 29.0, places=9)

        # Verify paired cluster bootstrap handles duplicated sampled clusters cleanly
        boot = paired_cluster_bootstrap(ids, comp[:, :2], truth, targets['gap'], mix_scores, exp_scores, n_boot=30, seed=42)
        self.assertEqual(boot['clusters'], 1608)
        self.assertIn('NOT a traditional hypothesis p-value', boot['uncertainty_scope_warning'])

    def test_submodels_work_for_both_mix_and_expected_heads(self):
        rng = np.random.default_rng(7)
        n = 40
        truth_v = np.linspace(0.5, 25.0, n)
        truth_props = {
            'e_form': rng.normal(0.0, 0.3, n),
            'vbm': rng.normal(6.0, 0.5, n),
            'cbm': rng.normal(4.0, 0.5, n),
            'gap': np.where(np.arange(n) < 10, rng.uniform(0.5, 4.0, n), 0.0),
        }
        parts_mix = {
            'e_form': truth_props['e_form'] + 0.01,
            'vbm': truth_props['vbm'] - 0.01,
            'cbm': truth_props['cbm'] + 0.02,
            'positive': np.where(np.arange(n) < 10, 0.8, 0.1),
            'gap_positive': truth_props['gap'] + 0.05,
        }
        reg_mix, clf_mix = evaluate_submodels(truth_props, truth_v, parts_mix)
        self.assertEqual({r['submodel'] for r in reg_mix}, {'e_form', 'vbm', 'cbm', 'gap_positive_clipped'})
        self.assertIsNotNone(clf_mix)

        # hgb_gap_expected has 'positive' + 'gap_penalty_positive' (no 'gap_positive')
        parts_exp = {k: v for k, v in parts_mix.items() if k != 'gap_positive'}
        reg_exp, clf_exp = evaluate_submodels(truth_props, truth_v, parts_exp)
        self.assertEqual({r['submodel'] for r in reg_exp}, {'e_form', 'vbm', 'cbm'})
        self.assertIsNotNone(clf_exp)


if __name__ == '__main__':
    unittest.main()
