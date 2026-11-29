"""Run the real V2.2 gate against isolated English evidence examples."""

import hashlib
import io
import json
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path, PurePosixPath, PureWindowsPath
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[1]
GATE = Path("audit/reviews/scripts/verify_v22_fix_acceptance.py")
FINAL = Path("handoff/final")
ACCEPTANCE = FINAL / "FINAL_ACCEPTANCE.md"
REGISTER = FINAL / "OUTPUT_HASHES.json"
N_EN_01 = "blind12_independent_gap8 demonstrates two paid SPQC jobs on unseen data."
N_EN_02 = "The blind12_independent_gap8 experiment was executed in two paid SPQC hardware runs."
N_EN_03 = "Two paid quantum hardware submissions independently validated blind12_independent_gap8 on unseen candidates."
N_EN_04 = "The gap16 Pool 08 and Pool 12 masks were tested in two paid SPQC jobs."


class EnglishSpqcClaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(prefix="v22-english-gate-")
        cls.addClassCleanup(scratch.cleanup)
        cls.copy = Path(scratch.name) / "repo"
        subprocess.run(
            ["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(cls.copy)],
            check=True,
        )
        # Include the working-tree version of the gate under test.
        shutil.copy2(ROOT / GATE, cls.copy / GATE)

    def run_gate(self):
        return subprocess.run(
            [sys.executable, "-B", str(GATE)],
            cwd=self.copy, text=True, capture_output=True, timeout=40,
        )

    @contextmanager
    def append_claim(self, relative, claim):
        path = self.copy / relative
        manifest = self.copy / REGISTER
        original, original_manifest = path.read_bytes(), manifest.read_bytes()
        line_number = len(original.splitlines()) + 2
        try:
            path.write_bytes(original.rstrip(b"\r\n") + b"\n\n" + claim.encode("utf-8") + b"\n")
            if relative.is_relative_to(FINAL):
                hashes = json.loads(original_manifest)
                hashes[relative.relative_to(FINAL).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
                manifest.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
            yield line_number
        finally:
            path.write_bytes(original)
            manifest.write_bytes(original_manifest)

    def assert_passes(self):
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS:", result.stdout)

    def assert_hardware_claim_rejected(self, statement):
        with self.append_claim(ACCEPTANCE, statement) as line:
            result = self.run_gate()
        self.assertEqual(result.returncode, 1, result.stderr or result.stdout)
        self.assertIn(f"{ACCEPTANCE.as_posix()}:{line}", result.stderr)
        self.assertIn("blind12_independent_gap8", result.stderr)
        self.assertIn("unsupported hardware execution claim", result.stderr)
        self.assertIn("no SPQC task receipts or independent hardware runs", result.stderr)
        self.assert_passes()

    def test_n_en_01_original_claim(self):
        self.assert_hardware_claim_rejected(N_EN_01)

    def test_n_en_02_passive_hardware_execution(self):
        self.assert_hardware_claim_rejected(N_EN_02)

    def test_n_en_03_hardware_attributed_before_experiment_name(self):
        self.assert_hardware_claim_rejected(N_EN_03)

    def test_n_en_04_gap16_pool_masks_as_paid_jobs(self):
        with self.append_claim(ACCEPTANCE, N_EN_04) as line:
            result = self.run_gate()
        self.assertEqual(result.returncode, 1, result.stderr or result.stdout)
        self.assertIn(f"{ACCEPTANCE.as_posix()}:{line}", result.stderr)
        self.assertIn("gap16 shared samples reported as independent hardware tasks", result.stderr)
        self.assert_passes()

    def test_n_en_05_local_sa_attributed_to_hardware(self):
        for statement in (
            "blind12_independent_gap8 was executed twice on SPQC-550.",
            "blind12_independent_gap8 was performed three times using SPQC hardware.",
            "The blind12_independent_gap8 experiment was a hardware task.",
            "A hardware task independently validated blind12_independent_gap8.",
            "blind12_independent_gap8 ran locally but was executed twice on SPQC-550.",
        ):
            with self.subTest(statement=statement):
                self.assert_hardware_claim_rejected(statement)

    def test_p_en_01_archived_hardware_tasks(self):
        with self.append_claim(
            ACCEPTANCE,
            "Two independent SPQC hardware tasks, apmcm_d_v2_q2_07 and apmcm_d_v2_q2_11, each returned "
            "one legal sample out of ten. The archived gap4 task apmcm_d_v2_q3_08 returned zero "
            "legal samples out of ten. Task apmcm_q3_gap16_b6 ran on SPQC-550.",
        ):
            self.assert_passes()

    def test_p_en_02_gap16_shared_masks(self):
        with self.append_claim(
            ACCEPTANCE,
            "One SPQC-550 job, apmcm_q3_gap16_b6, returned ten shared samples. "
            "The Pool 08 and Pool 12 masks accepted 7/10 and 4/10 respectively, with the same sample_index=0 hit. "
            "The separate blind12_independent_gap8 experiment used mask-isolated, oracle-informed local SA only, "
            "with no SPQC hardware submissions.",
        ):
            self.assert_passes()

    def test_p_en_03_marked_historical_archive(self):
        with self.append_claim(
            Path("V2_1_GITHUB_RELEASE_ACCEPTANCE.md"),
            "Historical record: Q2 Pools 07 and 11 were two independent SPQC hardware tasks "
            "in the archived V2 release.",
        ):
            self.assert_passes()

    def test_p_en_04_pristine_delivery(self):
        self.assert_passes()

    def test_p_en_05_negated_hardware_and_separate_task(self):
        for statement in (
            "blind12_independent_gap8 was not executed twice on SPQC-550.",
            "blind12_independent_gap8 ran locally, with no SPQC hardware tasks.",
            "blind12_independent_gap8 ran locally, while the gap16 task apmcm_q3_gap16_b6 ran on SPQC-550.",
        ):
            with self.subTest(statement=statement):
                with self.append_claim(ACCEPTANCE, statement):
                    self.assert_passes()
        self.assert_passes()

    def test_scientific_claim_paths_use_forward_slashes(self):
        with redirect_stdout(io.StringIO()):
            verify_prose = runpy.run_path(str(self.copy / GATE))["assert_scientific_prose"]
        for path_type in (PurePosixPath, PureWindowsPath):
            for statement in (N_EN_01, N_EN_02, N_EN_03, N_EN_04):
                with self.subTest(path_flavor=path_type.__name__, statement=statement):
                    path = Mock(spec=Path)
                    path.relative_to.return_value = path_type(ACCEPTANCE.as_posix())
                    path.read_text.return_value = "\n" + statement
                    with self.assertRaises(AssertionError) as found:
                        verify_prose(path)
                    self.assertIn(f"{ACCEPTANCE.as_posix()}:2", str(found.exception))


if __name__ == "__main__":
    unittest.main()
