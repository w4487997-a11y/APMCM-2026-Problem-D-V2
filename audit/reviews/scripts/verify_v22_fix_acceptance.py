#!/usr/bin/env python3
"""Targeted closure checks for the V2.2 audit corrections and evidence chain."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[3]
FINAL = ROOT / "handoff/final"
BUNDLE = ROOT / "handoff/v2/v2_source.bundle"
BUNDLE_COMMIT = "5e07a00b998cd9298fcbbe957b4b05ce30b8993e"
BUNDLE_REF = "refs/heads/v2"
ISSUES = ROOT / "audit/reviews"
EXPERIMENTS = ROOT / "experiments/final_integration"
INVALID = "INVALID_FOR_STRICT_NESTED_CLAIMS"
GAP16_TASK = "apmcm_q3_gap16_b6"
GAP16_CHECKPOINT_SHA = "706b2f9ba5c4d1af375ffbedff087cfbc0111e8d910ee1f103f616b06dd10a85"
ARCHIVED_HARDWARE_TASKS = (
    "apmcm_d_v2_q2_07", "apmcm_d_v2_q2_11", "apmcm_d_v2_q3_08", GAP16_TASK,
)
LOCAL_SA_EXPERIMENTS = {
    "blind12_independent_gap8": "Pool 12 mask-isolated, oracle-informed local SA only",
    "prelocked_l3_phys": "post-hoc fixed-threshold local SA only",
    "prelocked_l3_devq": "02+03 in-sample quantile local SA only",
}
EN_HARDWARE = re.compile(r"\b(?:SPQC(?:-\d+)?|quantum[- ]hardware|physical QPU)\b", re.I)
EN_EXECUTION = re.compile(
    r"\b(?:execut\w*|ran|run(?:s|ning)?|submit\w*|perform\w*|conduct\w*|demonstrat\w*|validat\w*|confirm\w*)\b",
    re.I,
)
EN_TASK_NOUN = r"(?:jobs?|runs?|tasks?|submissions?|experiments?)"
EN_TASK = re.compile(rf"^\s+(?:hardware\s+)?{EN_TASK_NOUN}\b", re.I)
EN_LOCAL_SA_HARDWARE = re.compile(
    rf"{EN_HARDWARE.pattern}(?:\s+hardware\b)?|\bhardware(?=\s+{EN_TASK_NOUN}\b)", re.I,
)
EN_ARCHIVED_TASK_SUBJECT = re.compile(
    rf"^\s*(?:the\s+)?(?:archived\s+)?(?:task\s+)?(?:gap4|gap16|{'|'.join(ARCHIVED_HARDWARE_TASKS)})\b",
    re.I,
)
EN_TASK_QUALIFIER = re.compile(r"\b(?:paid|independen\w*|two|multiple|separate|distinct|[2-9])\b", re.I)
EN_CLASSIFIES_AS = re.compile(r"\b(?:is|was|were|are)\s+(?:(?:an?|two|paid|independent|real|actual)\s+)*$", re.I)
EN_PLATFORM_VERB = r"(?:ran|run|executed|performed|conducted|submitted|tested|validated)"
EN_RUN_FREQUENCY = r"(?:once|twice|repeatedly|[\w-]+\s+times)"
EN_EXECUTED_ON = re.compile(
    rf"\b{EN_PLATFORM_VERB}\s+(?:{EN_RUN_FREQUENCY}\s+)?"
    r"(?:on|using|via|in|to|with)\s+(?:(?:an?|the|actual|real)\s+)*$", re.I,
)
EN_MULTIPLE_TASKS = re.compile(
    r"\b(?:two|multiple|separate|distinct|independent|[2-9])\s+"
    r"(?:(?:paid|independent|separate|distinct|real|actual)\s+)*$", re.I,
)
EN_DENIED_HARDWARE = re.compile(
    r"\b(?:no|without|never|not)\s+"
    rf"(?:(?:any|an?|two|paid|independent|actual|real|{EN_PLATFORM_VERB}|{EN_RUN_FREQUENCY}|"
    r"on|in|by|using|via|to|with)\s+)*$", re.I,
)

FORMAL_DOCS = [
    ROOT / "README.md",
    ROOT / "PROJECT_STATUS.md",
    ROOT / "CHANGELOG.md",
    ROOT / "V2_2_FINAL_INTEGRATION_ACCEPTANCE.md",
    FINAL / "README.md",
    FINAL / "FINAL_ACCEPTANCE.md",
    FINAL / "FINAL_MODEL_SPECIFICATION.md",
    FINAL / "paper/FINAL_PAPER_HANDOFF.md",
    FINAL / "paper/LIMITATIONS.md",
    FINAL / "paper/MATHEMATICAL_FORMULAS.md",
    FINAL / "paper/PAPER_EVIDENCE_INDEX.md",
    FINAL / "paper/SCIENTIFIC_CLAIMS_REGISTER.md",
    FINAL / "reproducibility/ENVIRONMENT.md",
    FINAL / "reproducibility/REPRODUCIBILITY.md",
    FINAL / "provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md",
    FINAL / "provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, text=True, capture_output=True, check=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    return result.stdout + result.stderr


def csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def claims_english_hardware_execution(statement: str, experiment: str) -> bool:
    """Attribute execution verbs and task counts to non-negated hardware mentions."""
    for clause in re.split(r"\b(?:but|whereas|while)\b", statement, flags=re.I):
        # Keep assertions about a named ledger task scoped to that clause.
        if EN_ARCHIVED_TASK_SUBJECT.match(clause) and not re.search(rf"\b{experiment}\b", clause, re.I):
            continue
        for match in EN_LOCAL_SA_HARDWARE.finditer(clause):
            before, after = clause[:match.start()], clause[match.end():]
            if EN_DENIED_HARDWARE.search(before):
                continue
            if EN_CLASSIFIES_AS.search(before) or EN_EXECUTED_ON.search(before) or (
                EN_TASK.match(after) and (EN_EXECUTION.search(clause) or EN_TASK_QUALIFIER.search(clause))
            ):
                return True
    return False


def assert_scientific_prose(path: Path) -> None:
    """Inspect individual statements and table cells, not document-wide labels."""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        where = f"{path.relative_to(ROOT).as_posix()}:{number}"
        plain = line.replace("**", "").replace("\x60", "")
        for statement in re.split(r"[。！？；;|]|\.(?=\s|$)", plain):
            if re.search(r"0\.9896|0\.7584|23\.4\s*%", statement):
                withdrawn = re.search(r"撤回|不能作为|禁止|不得|不是有效|无效|INVALID_FOR_STRICT_NESTED_CLAIMS", statement)
                proof = re.search(
                    r"证明|证实|表明|显示|实现|改善了|确实改善|降低了|降至|提升了|已获验证|验证有效|"
                    r"validates?|proves?|demonstrates?|confirmed|cuts?|improved|reduces?|is (?:a )?valid",
                    statement, re.I,
                )
                assert withdrawn and not proof, f"Top-1/Top-K withdrawn claim affirmed or unqualified: {where}"
            if re.search(r"(?:嵌套|nested).{0,90}(?:完成验证|验证通过|已验证|proving|validates?)", statement, re.I):
                raise AssertionError(f"Withdrawn nested validation asserted: {where}")
            if re.search(r"完整预注册|完全独立预锁定|strictly dev.locked|(?:独立盲池|独立盲发现).{0,12}(?:验证成功|取得|实验)", statement, re.I):
                raise AssertionError(f"Overstated Q3 supplement: {where}")
            for experiment, scope in LOCAL_SA_EXPERIMENTS.items():
                if not re.search(rf"\b{experiment}\b", statement, re.I):
                    continue
                assert not claims_english_hardware_execution(statement, experiment), (
                    f"{where}: {experiment}: unsupported hardware execution claim. "
                    f"Recorded scope is {scope}; no SPQC task receipts or independent hardware runs "
                    "for this experiment in the verified ledger."
                )
                assert not re.search(
                    r"(?<!不)(?:是|属于|为|进行了|执行了|完成了|已上)\s*"
                    r"(?:[一两二12][项次])?(?:\s*(?:独立|新的|付费|真实))*\s*SPQC",
                    statement,
                ), f"Q3 local SA misclassified as SPQC: {where}"
                assert not re.search(r"独立.{0,8}SPQC.{0,8}(?:真机|实验|任务)", statement, re.I), (
                    f"Q3 local SA misclassified as SPQC: {where}"
                )
            shared_scope = re.search(r"gap16|共享样本|同一批|shared (?:batch|samples)|\b08\s*/\s*12\b", statement, re.I)
            if shared_scope:
                for hardware in EN_HARDWARE.finditer(statement):
                    before = statement[:hardware.start()]
                    if EN_TASK.match(statement[hardware.end():]) and EN_MULTIPLE_TASKS.search(before):
                        assert EN_DENIED_HARDWARE.search(before), f"gap16 shared samples reported as independent hardware tasks: {where}"
                if re.search(
                    r"(?:两次|两项|两个|two|分别)\s*(?:相互)?\s*(?:独立|independent)\s*(?:SPQC\s*)?(?:硬件|真机|hardware)",
                    statement, re.I,
                ):
                    assert re.search(r"禁止|不得|不能|并非|不是|not ", statement), f"gap16 shared samples reported as independent hardware tasks: {where}"


def assert_portable_paths(path: Path, text: str) -> None:
    assert not re.search(
        r"file:/+|[A-Za-z]:[\\/]+Users[\\/]+|/(?:Users|home)/|\\?\.gemini[\\/]+antigravity|antigravity[^\n]*[\\/]scratch",
        text, re.I,
    ), f"Personal absolute path or file URI: {path.relative_to(ROOT).as_posix()}"


def assert_local_markdown_links(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert_portable_paths(path, text)
    for raw in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = raw.strip().strip("<>").split("#", 1)[0]
        if not target or re.match(r"^(?:https?|mailto):", target, re.I):
            continue
        resolved = (path.parent / unquote(target)).resolve()
        assert resolved.is_relative_to(ROOT) and resolved.exists(), (
            f"broken local link in {path.relative_to(ROOT).as_posix()}: {raw}"
        )


def verify_evidence_tables() -> None:
    matrix_path = FINAL / "evaluation/final_module_integration_matrix.csv"
    modules = {row["module_id"]: row for row in csv_rows(matrix_path)}
    assert modules["M06"]["experiment_status"] == INVALID and modules["M06"]["included_in_primary"] == "False"
    assert "UNVERIFIED" in modules["M10"]["rationale"] and "SPQC-550" not in " ".join(modules["M10"].values()), "M10 early devices"
    assert "same sample_index=0" in modules["M11"]["key_metrics_observed"] and "one SPQC-550 batch" in modules["M11"]["key_metrics_observed"], "M11 shared batch"
    assert "task-specific" in modules["M12"]["rationale"] and "UNVERIFIED" in modules["M12"]["rationale"], "M12 task-specific hardware observation"
    assert matrix_path.read_bytes() == (EXPERIMENTS / "FINAL_MODULE_INTEGRATION_MATRIX.csv").read_bytes(), "module matrix mirror"
    table = FINAL / "paper/FINAL_RESULTS_TABLE.csv"
    rows = {row["domain"]: row for row in csv_rows(table)}
    assert rows["Top-1 Auxiliary Evaluation (Invalidated)"]["v22_canonical_decision"].startswith(INVALID)
    assert rows["Top-1 Reliability"]["source_and_disclosure"].startswith("NON_INDEPENDENT_HISTORICAL_03")
    assert "SPQC-550" not in " ".join(rows["Q2 Optimization"].values())
    q3 = rows["Q3 Optimization"]
    assert "one SPQC-550 batch" in q3["v2_formal"] and "same sample_index=0" in q3["v2_formal"]
    supplement = q3["v22_canonical_decision"].split("LOCAL_SA_ONLY:", 1)
    assert len(supplement) == 2 and re.fullmatch(
        r" prelocked_L3_phys post-hoc sensitivity, prelocked_L3_devq 02\+03 in-sample quantiles, "
        r"blind12_independent_gap8 mask-isolated oracle-informed \(1070/3840 legal, 2 hits\)",
        supplement[1],
    ), "Q3 formal results supplement scope"
    for copy in (FINAL / "evaluation/v1_v2_v21_final_comparison.csv", EXPERIMENTS / "V1_V2_V21_FINAL_COMPARISON.csv"):
        assert table.read_bytes() == copy.read_bytes(), f"final results mirror: {copy.relative_to(ROOT).as_posix()}"
    rank = {row["encoding_name"]: row for row in csv_rows(FINAL / "quantum/q3_rank_fidelity_benchmark.csv")}
    assert rank["prelocked_L3_phys"]["rule_origin"].startswith("POSTHOC_FIXED_THRESHOLD_L3")
    assert rank["prelocked_L3_devq"]["rule_origin"].startswith("TRAIN_IN_SAMPLE_02_03_QUANTILE_L3")


def verify_hardware_ledger() -> None:
    ledger = FINAL / "quantum/spqc_hardware_ledger.csv"
    rows = csv_rows(ledger)
    assert tuple(r["task_name"] for r in rows) == ARCHIVED_HARDWARE_TASKS, "hardware task set"
    assert set(LOCAL_SA_EXPERIMENTS).isdisjoint(r["task_name"].lower() for r in rows)
    checkpoints = {}
    for row in rows:
        path = (ROOT / row["checkpoint_path"]).resolve()
        assert path.is_relative_to(ROOT / "experiments"), f"checkpoint outside archive: {row['task_name']}"
        assert path.is_file() and path.name == row["checkpoint_pkl"], f"checkpoint missing or invalid name: {row['task_name']}"
        assert sha256(path) == row["checkpoint_sha256"], f"checkpoint SHA-256 mismatch: {row['task_name']}"
        checkpoints[row["task_name"]] = path
    for row in rows[:3]:
        receipt = json.loads((checkpoints[row["task_name"]].parents[2] / "hardware_jobs.json").read_text(encoding="utf-8"))
        assert receipt["task_name"] == row["task_name"] and receipt["device"] is None and receipt["task_id"] is None
        result = receipt.get("official_result") or receipt["result"]
        for field in ("raw_samples", "legal_samples", "oracle_hits", "checkpoint_pkl"):
            assert str(result[field]) == row[field], f"archived receipt mismatch: {row['task_name']} {field}"
        assert row["device"] == row["platform_task_id"] == "NULL_UNEXPOSED_BY_SDK_1_4_3", "early device/task ID evidence"
    gap16 = rows[-1]
    task_dir = checkpoints[GAP16_TASK].parents[3]
    cloud = json.loads((task_dir / "cloud_task.json").read_text(encoding="utf-8"))
    assert (cloud["task_name"], cloud["task_id"], cloud["device"]) == (
        gap16["task_name"], gap16["platform_task_id"], gap16["device"],
    ), "gap16 platform receipt mismatch"
    assert cloud["new_tasks_submitted_during_followup"] == 1 and cloud["single_task_debit_verified"] is None
    decoded = [
        json.loads((task_dir / f"pool_{pool}/spqc_hardware/spqc_summary.json").read_text(encoding="utf-8"))
        for pool in ("08", "12")
    ]
    # The SDK decode summaries omit ID/device; the console receipt supplies those.
    assert all(
        row["task_name"] == cloud["task_name"] and row["task_id"] in (None, cloud["task_id"])
        and row["raw_samples"] == 10 and row["oracle_hits"] == 1
        and row["best_legal_candidate"]["sample_index"] == 0
        for row in decoded
    ), "gap16 decode summaries disagree with the task receipt or recorded hit"
    assert [row["legal_samples"] for row in decoded] == [7, 4] and decoded[1]["shared_task_with_pool"] == "08"
    assert decoded[0]["raw_spins_sha256"] == decoded[1]["raw_spins_sha256"], "gap16 summaries must use the same sample batch"
    assert gap16["checkpoint_sha256"] == GAP16_CHECKPOINT_SHA, "gap16 frozen checkpoint SHA-256"
    assert gap16["device"] == "SPQC-550" and gap16["platform_task_id"] == "84480e66fc1a4e279ee0c4127e45d9a6"
    assert gap16["raw_samples"] == "10 (shared)" and gap16["legal_samples"] == "08: 7/10; 12: 4/10"
    assert gap16["oracle_hits"] == "08: 1/10; 12: 1/10 (same sample_index=0)"
    disclosure = gap16["shared_batch_disclosure"]
    assert disclosure.startswith("Single cloud task apmcm_q3_gap16_b6") and "sample_index=0" in disclosure, "gap16 batch disclosure"
    assert not re.search(r"two|independent (?:hardware|SPQC)|两次|两项", disclosure, re.I), "gap16 shared batch contradicted"
    assert gap16["platform_single_evolution_ms"] == "9.464"
    assert "28s platform" in gap16["end_to_end_poll_seconds"] and "36s SDK" in gap16["end_to_end_poll_seconds"]
    assert "single_task_debit_verified=null" in gap16["account_quota_note"]
    assert ledger.read_bytes() == (EXPERIMENTS / "SPQC_HARDWARE_LEDGER.csv").read_bytes(), "SPQC ledger mirror"


# Q3 energy facts and the corrected historical record.
primary = json.loads((FINAL / "quantum/q3_primary_spqc_summary.json").read_text())
dep = json.loads((ROOT / "experiments/final_integration/Q23_DEPENDENCY_AUDIT.json").read_text())
dep_copy = json.loads((FINAL / "evaluation/q23_dependency_audit.json").read_text())
for payload in (primary, dep["q3"], dep_copy["q3"]):
    baseline = payload["v2_baseline_spqc"]
    assert baseline["opt_ising_energy"] == -14310
    assert baseline["min_sample_energy"] == -14306
    assert baseline["legal_08"] == 0
    gap16 = payload["v2_followup_spqc_primary"]
    assert gap16["opt_ising_energy"] == -17796
    assert (gap16["samples_08"], gap16["legal_08"]) == (10, 7)
    assert (gap16["samples_12_shared_mask_decode"], gap16["legal_12"]) == (10, 4)
    assert gap16["hits_08"] == gap16["hits_12"] == 1
assert dep == dep_copy
q2_summary = json.loads((FINAL / "quantum/q2_summary.json").read_text(encoding="utf-8"))
for pool, energy in (("07", -10510), ("11", -11238)):
    result = q2_summary[pool]
    assert result["enumerated_opt_ising_energy"] == energy
    assert int(result["enumerated_opt_id"]) == 13153
    assert float(result["enumerated_opt_v_hat"]) == 0.009086168073952993
top_acceptance = (ROOT / "V2_2_FINAL_INTEGRATION_ACCEPTANCE.md").read_text(encoding="utf-8")
for token in ("-14310", "-14306", "-17796", "13153", "LaTiO2N", "0.009086168073952993"):
    assert token in top_acceptance, f"missing key result in top acceptance: {token}"
assert "-14302" in top_acceptance and "错误历史记录" in top_acceptance

# The original 20 issues remain unique; closure updates do not erase history.
all_issues = csv_rows(ISSUES / "V2_FINAL_ISSUE_REGISTER_20261129.csv")
history = csv_rows(ISSUES / "V2_INDEPENDENT_AUDIT_ISSUE_REGISTER_20261129.csv")
remediation = {f"AC-{number:02}" for number in range(1, 7)}
assert len(all_issues) == len({row["issue_id"] for row in all_issues}) == 26
assert {row["issue_id"] for row in all_issues} == {row["issue_id"] for row in history} | remediation
issues = [row for row in all_issues if row["issue_id"] not in remediation]
assert len(issues) == 20
assert len({row["issue_id"] for row in issues}) == 20
assert Counter(row["priority"] for row in issues) == {"P1": 8, "P2": 12}
assert Counter(row["classification"] for row in issues) == {
    "Confirmed Error": 5,
    "Potential Risk": 9,
    "Evidence Missing": 3,
    "No Action Required": 3,
}
statuses = {row["issue_id"]: row["status"] for row in issues}
assert statuses["Q3-E001"] == "Fixed"
assert statuses["Q1-E001"] == "Resolved - claim withdrawn"
assert statuses["Q3-E002"] == statuses["Q3-E003"] == "Resolved - reclassified"
assert statuses["DATA-E001"] == "Fixed"
assert statuses["DATA-M001"] == "UNVERIFIED - team leader action"

# Validate the underlying ledger before judging hardware statements in formal prose.
verify_hardware_ledger()
# Formal entrances must qualify withdrawn figures; historical archives may retain them.
for path in FORMAL_DOCS:
    assert_portable_paths(path, path.read_text(encoding="utf-8"))
    assert_scientific_prose(path)
claims = (FINAL / "paper/SCIENTIFIC_CLAIMS_REGISTER.md").read_text(encoding="utf-8").splitlines()
sc04 = next(line for line in claims if "**SC-04 " in line)
assert INVALID in sc04, "SC-04 archived Top-K status"
sc06 = next(line for line in claims if "**SC-06 " in line)
for token in ("同一`sample_index=0`", "本地Kaiwu SA", "事后固定阈值", "训练内预测", "oracle-informed"):
    assert token in sc06, f"SC-06 missing evidence qualification: {token}"
verify_evidence_tables()

# Historical V2.1 documents are retained but must be explicitly archived.
for path in (ROOT / "V2_1_GITHUB_RELEASE_ACCEPTANCE.md", ROOT / "V2_1_PAPER_HANDOFF.md"):
    opening = "\n".join(path.read_text(encoding="utf-8").splitlines()[:12])
    assert "历史归档" in opening and "handoff/final/" in opening, path.relative_to(ROOT).as_posix()
    assert_local_markdown_links(path)

# Bundle provenance must be complete and executable.
manifest_path = FINAL / "FINAL_MANIFEST.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
assert_portable_paths(manifest_path, manifest_path.read_text(encoding="utf-8"))
assert "source_bundle" in manifest, "FINAL_MANIFEST missing source_bundle"
bundle_meta = manifest["source_bundle"]
assert bundle_meta["path"] == "../v2/v2_source.bundle"
assert bundle_meta["sha256"] == sha256(BUNDLE)
assert bundle_meta["source_commit"] == BUNDLE_COMMIT
assert bundle_meta["ref"] == BUNDLE_REF
assert bundle_meta["source_tree"] == "f808ca6b6d5fcd2931c76ffab11c86971a761007"
assert bundle_meta["scope"] == "HISTORICAL_SOURCE_ARCHIVE_NOT_CURRENT_REMOTE_HEAD"
historical_manifest = ROOT / "handoff/v2/manifest.json"
snapshot = json.loads(historical_manifest.read_text(encoding="utf-8"))["source_snapshot"]
assert manifest["v2_manifest_sha256"] == sha256(historical_manifest)
assert bundle_meta["sha256"] == snapshot["bundle_sha256"]
assert manifest["v2_source_bundle_commit"] == snapshot["commit"] == BUNDLE_COMMIT
verify_output = run_git("bundle", "verify", str(BUNDLE))
heads_output = run_git("bundle", "list-heads", str(BUNDLE))
assert "complete history" in verify_output
assert f"{BUNDLE_COMMIT} {BUNDLE_REF}" in heads_output
repro = (FINAL / "reproducibility/REPRODUCIBILITY.md").read_text(encoding="utf-8")
assert "git bundle verify handoff/v2/v2_source.bundle" in repro
assert "git clone -b v2 handoff/v2/v2_source.bundle" in repro

provenance_path = FINAL / "provenance/element_provenance.json"
provenance_text = provenance_path.read_text(encoding="utf-8")
assert_portable_paths(provenance_path, provenance_text)
provenance = json.loads(provenance_text)
historical_provenance = json.loads((ROOT / "handoff/v2/provenance/element_provenance.json").read_text(encoding="utf-8"))
for key, filename in {
    "table_path": "V2_ELEMENT_PROPERTIES_CANDIDATE.csv",
    "convention_doc": "V2_ELEMENT_SOURCE_AND_CONVENTION.md",
    "p08_doc": "V2_P08_ATOMIC_RADIUS_VERIFICATION.md",
}.items():
    expected = f"handoff/final/provenance/{filename}"
    assert provenance[key] == expected and (ROOT / expected).is_file(), key
    historical_provenance[key] = expected
assert provenance == historical_provenance, "element source definitions, locked P07/P09 or provenance limitations changed"
assert sha256(ROOT / provenance["table_path"]) == provenance["table_sha256"] == manifest["formal_primary_model"]["element_table_sha256"]
for name, record in manifest["official_predictions"].items():
    assert record["path"] == f"predictions/{name}" and record["identical_to_v2"], name
    assert record["sha256"] == sha256(FINAL / record["path"]) == sha256(ROOT / "handoff/v2" / name), name
assert len(manifest["official_predictions"]) == 7

# Duplicate historical Q1 predictions must be explicitly positioned and byte-identical.
readme = (ROOT / "README.md").read_text(encoding="utf-8")
assert "handoff/q1_v2/" in readme and "历史副本" in readme
for name in ("q1_holdout_predictions.csv", "q1_holdout_predictions_b2_backup.csv"):
    copies = [
        ROOT / "handoff/q1_v2" / name,
        ROOT / "handoff/v2" / name,
        FINAL / "predictions" / name,
    ]
    assert len({sha256(path) for path in copies}) == 1, name

# Formal local links are checked contextually; external URLs and historical raw logs are excluded.
for path in FORMAL_DOCS:
    assert_local_markdown_links(path)

# All 47 formal deliverables must exist, be readable, and match the manifest hash list.
hashes = json.loads((FINAL / "OUTPUT_HASHES.json").read_text())
assert len(hashes) == 47, len(hashes)
present = {path.relative_to(FINAL).as_posix() for path in FINAL.rglob("*") if path.is_file()}
assert present - {"OUTPUT_HASHES.json"} == set(hashes), "formal inventory differs from OUTPUT_HASHES.json"
for relative, expected in hashes.items():
    path = FINAL / relative
    assert path.is_file(), relative
    assert sha256(path) == expected, f"formal SHA-256 mismatch: {relative}"

# The platform schema remains a manual gate with all 12 requested checks.
submission = (ROOT / "audit/submission_format_check.md").read_text(encoding="utf-8")
assert submission.count("- [ ]") >= 12
assert "UNVERIFIED" in submission
assert "不覆盖" in submission and "q1_holdout_predictions.csv" in submission

print(
    "PASS: 20 historical issues and 6 remediation items; 47 formal hashes; "
    "scientific claims, archived checkpoints, Bundle, provenance, links and manual submission gate"
)
