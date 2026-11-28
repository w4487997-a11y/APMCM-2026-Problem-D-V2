"""Tests for Q1 V2 formal delivery (handoff/q1_v2) and V2-09 Q2/Q3 staging retrain & QUBO audits."""

import csv
import json
import sys
import unittest
from pathlib import Path

import joblib
import numpy as np

_V2_ROOT = Path(__file__).resolve().parents[3]
if str(_V2_ROOT) not in sys.path:
    sys.path.insert(0, str(_V2_ROOT))

from audit.init_check import COMPOSITION  # noqa: E402
from q1_v2 import ELEMENT_TABLE_SHA256  # noqa: E402
from q1_v2.audit_q1_v2 import audit_q1_v2  # noqa: E402
from q1_v2.delivery_v2 import Q1_V2_FIELDS, Q1_V2_HANDOFF_DIR  # noqa: E402
from q1_v2.q23_staging import Q23_STAGING_DIR  # noqa: E402
from q1_v2.run_q23_qubo_staging import audit_staged_q2, audit_staged_q3  # noqa: E402


class V209DeliveryAndStagingTests(unittest.TestCase):
    def test_q1_v2_formal_delivery_audit_passes(self):
        report = audit_q1_v2(Q1_V2_HANDOFF_DIR, verify_source_hashes=True)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['primary_04_replay_max_diff'], 0.0)
        self.assertEqual(report['backup_b2_04_replay_max_diff'], 0.0)
        self.assertEqual(report['backup_b2_missing_table_isolation'], 'PASS')
        self.assertEqual(report['v12_non_interference'], 'PASS')

        with (Q1_V2_HANDOFF_DIR / 'q1_holdout_predictions.csv').open(encoding='utf-8', newline='') as h:
            reader = csv.DictReader(h)
            rows = list(reader)
            self.assertEqual(tuple(reader.fieldnames), Q1_V2_FIELDS)
            self.assertEqual(tuple(reader.fieldnames[:6]), COMPOSITION)
            self.assertEqual(len(rows), 3703)
            self.assertTrue(all(r['pool'] == '04' and r['source_pool'] == '04' for r in rows))
            vals = np.array([float(r['V_hat']) for r in rows])
            self.assertTrue(np.isfinite(vals).all() and (vals >= 0.0).all())

    def test_q23_staging_retrain_models_and_cross_pool_consistency(self):
        c5_art = joblib.load(Q23_STAGING_DIR / 'models' / 'q23_v2_planc_c5_bag5.joblib')
        a1_art = joblib.load(Q23_STAGING_DIR / 'models' / 'q23_v2_planc_a1_single.joblib')
        self.assertEqual(c5_art.train_splits, ['02', '03'])
        self.assertEqual(a1_art.train_splits, ['02', '03'])
        self.assertEqual(len(c5_art.feature_names), 74)
        self.assertEqual(len(a1_art.feature_names), 58)
        self.assertEqual(c5_art.element_table_sha256, ELEMENT_TABLE_SHA256)

        for key in ('c5', 'a1'):
            stage = Q23_STAGING_DIR / f'handoff_staging_{key}'
            manifest = json.loads((stage / 'manifest.json').read_text(encoding='utf-8'))
            by_id = {}
            for code in ('07', '11', '08', '12'):
                fpath = stage / manifest['outputs'][code]['file']
                with fpath.open(encoding='utf-8', newline='') as handle:
                    rows = list(csv.DictReader(handle))
                self.assertEqual(len(rows), manifest['outputs'][code]['rows'])
                for r in rows:
                    self.assertEqual(r['pool'], code)
                    self.assertEqual(r['source_pool'], code)
                    prev = by_id.setdefault(r['id'], r['V_hat'])
                    self.assertEqual(prev, r['V_hat'])

    def test_q23_staging_qubo_audits_pass_independently(self):
        c5_manifest = Q23_STAGING_DIR / 'handoff_staging_c5' / 'manifest.json'
        a1_manifest = Q23_STAGING_DIR / 'handoff_staging_a1' / 'manifest.json'
        for code in ('07', '11'):
            res_c5 = audit_staged_q2(Q23_STAGING_DIR / f'qubo_c5_q2_pool_{code}', c5_manifest, kw=None)
            self.assertEqual(res_c5['status'], 'PASS')
            self.assertGreaterEqual(res_c5['sample_checks']['certified_int8']['oracle_hits'], 1)
            res_a1 = audit_staged_q2(Q23_STAGING_DIR / f'qubo_a1_q2_pool_{code}', a1_manifest, kw=None)
            self.assertEqual(res_a1['status'], 'PASS')
        for code in ('08', '12'):
            res_c5 = audit_staged_q3(Q23_STAGING_DIR / f'qubo_c5_q3_pool_{code}', c5_manifest, kw=None)
            self.assertEqual(res_c5['status'], 'PASS')
            self.assertGreaterEqual(res_c5['samples']['certified_int8']['hits'], 1)
            res_a1 = audit_staged_q3(Q23_STAGING_DIR / f'qubo_a1_q3_pool_{code}', a1_manifest, kw=None)
            self.assertEqual(res_a1['status'], 'PASS')


if __name__ == '__main__':
    unittest.main()
