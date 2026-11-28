"""Acceptance & parity tests for unified handoff/v2/ and synced Q2/Q3 V2 experiments."""

import json
import sys
import unittest
from pathlib import Path

_V2_ROOT = Path(__file__).resolve().parents[3]
if str(_V2_ROOT) not in sys.path:
    sys.path.insert(0, str(_V2_ROOT))

from audit.v2_acceptance import audit_v2_handoff  # noqa: E402
from q1_v2.publish_v2 import V2_HANDOFF_DIR  # noqa: E402


class V2ReleaseTests(unittest.TestCase):
    def test_unified_handoff_v2_replay_and_v12_preservation(self):
        report = audit_v2_handoff(V2_HANDOFF_DIR, check_source_hashes=True)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['v12_archive_preserved'], 'PASS')
        self.assertEqual(report['q1_04_replay_max_diff'], 0.0)
        self.assertEqual(report['b2_04_replay_max_diff'], 0.0)
        self.assertEqual(report['b2_missing_table_isolation'], 'PASS')
        self.assertEqual(report['combined_rows'], 12932)
        self.assertTrue(all(diff == 0.0 for diff in report['q23_replay_max_diff'].values()))

    def test_synced_q2_and_q3_official_v2_audits(self):
        q2_07 = _V2_ROOT / 'experiments' / 'q2' / 'pool_07'
        q3_08 = _V2_ROOT / 'experiments' / 'q3' / 'pool_08'
        if not (q2_07.is_dir() and q3_08.is_dir()):
            self.skipTest('Official Q2/Q3 V2 experiments not generated yet')

        from q2.audit import audit as audit_q2
        from q3.compare import compare_all

        for code in ('07', '11'):
            res = audit_q2(_V2_ROOT, _V2_ROOT / 'experiments' / 'q2' / f'pool_{code}', kw=None)
            self.assertEqual(res['status'], 'PASS')
            self.assertEqual(res['model_version'], 'q23_v2_planc_c5_bag5')
            self.assertEqual(res['q2_optimum']['id'], '13153')

        q3_res = compare_all(kw=None)
        self.assertEqual(q3_res['status'], 'PASS')
        for code in ('08', '12'):
            self.assertEqual(q3_res['primary'][code]['status'], 'PASS')
            self.assertEqual(q3_res['primary'][code]['model_version'], 'q23_v2_planc_c5_bag5')
            self.assertEqual(q3_res['primary'][code]['oracle']['id'], '13153')
            self.assertGreaterEqual(q3_res['primary'][code]['samples']['certified_int8']['hits'], 1)

        # Verify independent audit files match V2 model optimum LaTiO2N
        q2_ind = json.loads((_V2_ROOT / 'experiments' / 'q2' / 'independent_audit.json').read_text(encoding='utf-8'))
        self.assertEqual(q2_ind['07']['q2_optimum']['id'], '13153')
        self.assertEqual(q2_ind['11']['q2_optimum']['id'], '13153')


if __name__ == '__main__':
    unittest.main()
