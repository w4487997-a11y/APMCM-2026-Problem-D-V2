"""Pre-03 unit & parity tests for V2-08: B2 external-table independence, V2SurrogateArtifact parity, V1.2 verification, and evaluator checks."""

import csv
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np

_V2_ROOT = Path(__file__).resolve().parents[3]
if str(_V2_ROOT) not in sys.path:
    sys.path.insert(0, str(_V2_ROOT))

from audit.baseline_check import exact_violation  # noqa: E402
from q1.experiments import official, xy  # noqa: E402
from q1_v2 import V2_EXP_DIR  # noqa: E402
from q1_v2.opt_harness import ab_pair_keys  # noqa: E402
from q1_v2.run_v2_06_combo import build_specs as build_06b_specs, run_v2_06b_fold  # noqa: E402
from q1_v2.run_v2_07_ensemble import build_specs as build_07_specs, run_v2_07_fold  # noqa: E402
from q1_v2.splits import load_three_splits_manifest  # noqa: E402
from q1_v2.v2_08_pipeline import (  # noqa: E402
    FROZEN_MODEL_ORDER,
    FROZEN_V2_SPECS,
    analyze_saved_predictions_03,
    evaluate_frozen_03_scope,
    fit_v2_surrogate,
    load_verified_v12_artifact,
    paired_cluster_bootstrap_03,
    simulated_missing_element_table,
)


class V208PrepTests(unittest.TestCase):
    def test_v12_artifact_hash_and_02_only_role(self):
        art, meta = load_verified_v12_artifact()
        self.assertEqual(meta['train_splits'], ['02'])
        self.assertEqual(meta['name'], 'hgb_gap_mix')
        self.assertEqual(meta['version'], 'q1_final_v1_hgb_gap_mix')
        self.assertIn('model', art)

    def test_b2_runs_without_external_element_table_and_matches_02_fold1(self):
        rows, _ = official('02', labeled=True)
        splits, _ = load_three_splits_manifest()
        comp, targets, truth = xy(rows)
        ids = np.array([int(r['id']) for r in rows])
        folds = splits[42]
        fit = folds != 1
        held = folds == 1

        sp07 = next(s for s in build_07_specs()[0] if s['name'] == 'PlanB_B2__single')
        sp06 = next(s for s in build_06b_specs()[0] if s['name'] == 'B2__F0_C3_N2_N7')

        with simulated_missing_element_table():
            ctx = {
                'comp': comp, 'targets': targets, 'truth': truth, 'ids': ids,
                'x_col': comp[:, 2], 'groups': ab_pair_keys(comp),
                'phys_cache': {}, 'element_table': None, 'fold_cache': {},
            }
            p07, _, _, _, _ = run_v2_07_fold(sp07, 42, 1, fit, held, ctx)
            ctx2 = dict(ctx, fold_cache={})
            p06, _, _, _, _ = run_v2_06b_fold(sp06, 42, 1, fit, held, ctx2)

            b2_spec = next(s for s in FROZEN_V2_SPECS if s['name'] == 'PlanB_B2__single')
            art_b2 = fit_v2_surrogate(b2_spec, comp[fit], {k: v[fit] for k, v in targets.items()}, {'rows': int(fit.sum())})
            with TemporaryDirectory() as tmp:
                jpath = Path(tmp) / 'b2.joblib'
                joblib.dump(art_b2, jpath)
                reloaded = joblib.load(jpath)
                p_art = reloaded.predict(comp[held])

        oof_path = V2_EXP_DIR / 'v2_07_ensemble' / 'oof_predictions.csv'
        with oof_path.open(encoding='utf-8', newline='') as handle:
            arch_fold1 = np.array([
                float(r['V_hat_PlanB_B2__single_seed42'])
                for r, f in zip(csv.DictReader(handle), folds)
                if int(f) == 1
            ], dtype=np.float64)

        self.assertTrue(np.allclose(p07, arch_fold1, atol=1e-12))
        self.assertTrue(np.allclose(p06, arch_fold1, atol=1e-12))
        self.assertTrue(np.allclose(p_art, arch_fold1, atol=1e-12))

    def test_c5_bag5_and_a1_surrogates_match_archived_02_fold1(self):
        rows, train_manifest = official('02', labeled=True)
        splits, _ = load_three_splits_manifest()
        comp, targets, _ = xy(rows)
        folds = splits[42]
        fit = folds != 1
        held = folds == 1
        fit_t = {k: v[fit] for k, v in targets.items()}

        # Verify A1 matches V2-06B oof_predictions.csv on fold 1
        a1_spec = next(s for s in FROZEN_V2_SPECS if s['name'] == 'A1__F2A_D4_C3_G2_N2_N7')
        art_a1 = fit_v2_surrogate(a1_spec, comp[fit], fit_t, train_manifest)
        self.assertEqual(len(art_a1.feature_names), 58)
        with TemporaryDirectory() as tmp:
            jpath = Path(tmp) / 'a1.joblib'
            joblib.dump(art_a1, jpath)
            p_a1 = joblib.load(jpath).predict(comp[held])
        with (V2_EXP_DIR / 'v2_06_combo_opt' / 'oof_predictions.csv').open(encoding='utf-8', newline='') as h:
            arch_a1 = np.array([
                float(r['V_hat_A1__F2A_D4_C3_G2_N2_N7_seed42'])
                for r, f in zip(csv.DictReader(h), folds)
                if int(f) == 1
            ], dtype=np.float64)
        self.assertTrue(np.allclose(p_a1, arch_a1, atol=1e-12))

        # Verify PlanC_C5__bag5 matches V2-07 oof_predictions.csv on fold 1
        c5_spec = next(s for s in FROZEN_V2_SPECS if s['name'] == 'PlanC_C5__bag5')
        art_c5 = fit_v2_surrogate(c5_spec, comp[fit], fit_t, train_manifest)
        self.assertEqual(len(art_c5.feature_names), 74)
        with TemporaryDirectory() as tmp:
            jpath = Path(tmp) / 'c5.joblib'
            joblib.dump(art_c5, jpath)
            p_c5 = joblib.load(jpath).predict(comp[held])
        with (V2_EXP_DIR / 'v2_07_ensemble' / 'oof_predictions.csv').open(encoding='utf-8', newline='') as h:
            arch_c5 = np.array([
                float(r['V_hat_PlanC_C5__bag5_seed42'])
                for r, f in zip(csv.DictReader(h), folds)
                if int(f) == 1
            ], dtype=np.float64)
        self.assertTrue(np.allclose(p_c5, arch_c5, atol=1e-12))

    def test_evaluator_tie_breaking_top1_and_csv_reuse(self):
        # Construct deterministic synthetic labeled dataset (n=80) without reading 03
        raw_rows = []
        a_elems = ['Ca', 'Sr', 'Ba', 'La']
        b_elems = ['Ti', 'Zr', 'Nb', 'Ta', 'Si']
        x_elems = ['NO2', 'O3', 'FO2', 'N3']
        idx = 1
        for a in a_elems:
            for b in b_elems:
                for x in x_elems:
                    ef = 0.05 if idx % 3 else 0.45
                    gp = 0.0 if idx % 4 == 0 else (2.1 if idx % 2 else 5.2)
                    vb = 6.0 if idx % 5 else 4.2
                    cb = 4.0 if idx % 7 else 5.5
                    row = {
                        'id': str(1000 + idx),
                        'A': a, 'B': b, 'X': x,
                        'e_form': str(ef), 'gap': str(gp), 'vbm': str(vb), 'cbm': str(cb),
                    }
                    row['V'] = str(exact_violation(row))
                    raw_rows.append(row)
                    idx += 1

        comp, targets, truth = xy(raw_rows)
        ids = np.array([int(r['id']) for r in raw_rows])
        # Inject exact tie for scores on first two rows to test (V_hat, int(id)) tie-breaking
        scores = truth.copy()
        scores[0] = scores[1] = 0.0
        ev = evaluate_frozen_03_scope(ids, comp, targets, truth, scores, raw_scores=scores)
        self.assertEqual(ev['top1_id'], min(int(raw_rows[0]['id']), int(raw_rows[1]['id'])))
        self.assertAlmostEqual(ev['top5_min_true_V'], float(np.min(truth[:5])), places=12)

        boot = paired_cluster_bootstrap_03(ids, comp[:, :2], truth, truth + 1.0, scores, n_boot=40, seed=42)
        self.assertEqual(boot['clusters'], 20)
        self.assertLess(boot['delta_mae']['q975'], 0.0)

        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            long_csv = out / 'predictions_03_long.csv'
            with long_csv.open('w', encoding='utf-8', newline='') as handle:
                fields = [
                    'id', 'A', 'B', 'X', 'V_true', 'true_e_form', 'true_gap', 'true_vbm', 'true_cbm',
                    'model', 'model_version', 'route', 'compliance_status',
                    'V_hat', 'V_hat_raw', 'pred_e_form', 'pred_vbm', 'pred_cbm', 'pred_positive', 'pred_gap_positive',
                ]
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                for m in FROZEN_MODEL_ORDER:
                    for i, r in enumerate(raw_rows):
                        writer.writerow({
                            'id': r['id'], 'A': r['A'], 'B': r['B'], 'X': r['X'], 'V_true': truth[i],
                            'true_e_form': targets['e_form'][i], 'true_gap': targets['gap'][i],
                            'true_vbm': targets['vbm'][i], 'true_cbm': targets['cbm'][i],
                            'model': m, 'model_version': f'test_{m}', 'route': 'test', 'compliance_status': 'test',
                            'V_hat': max(0.0, truth[i] + (0.2 if m == 'V1_2__hgb_gap_mix' else 0.0)),
                            'V_hat_raw': truth[i],
                            'pred_e_form': targets['e_form'][i], 'pred_vbm': targets['vbm'][i],
                            'pred_cbm': targets['cbm'][i], 'pred_positive': 0.9 if targets['gap'][i] > 0 else 0.1,
                            'pred_gap_positive': max(targets['gap'][i], 0.5),
                        })
            comp_rows, delta_rows, _, _, _, _ = analyze_saved_predictions_03(raw_rows, long_csv, out, n_boot=20)
            self.assertEqual(len(comp_rows), 12)  # 4 models x 3 spaces
            self.assertEqual(len(delta_rows), 15)  # 5 pairs x 3 spaces


if __name__ == '__main__':
    unittest.main()
