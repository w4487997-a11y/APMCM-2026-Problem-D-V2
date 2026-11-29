"""Replay the six V2.2 frozen prediction tables at one pinned Git commit."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from collections import Counter
from importlib import metadata
from pathlib import Path

sys.dont_write_bytecode = True

PINNED_HEAD = "a08a295b9b969f60039b3869b0cf8fd7bd913180"
PYTHON_VERSION = "3.10.11"
POOL_ORDER = ("07", "08", "11", "12")
CASES = (
    ("04", "04", "Q1 04 C5"),
    ("04_backup_b2", "04", "Q1 04 B2"),
    ("07", "07", "Q2 Pool 07"),
    ("11", "11", "Q2 Pool 11"),
    ("08", "08", "Q3 Pool 08"),
    ("12", "12", "Q3 Pool 12"),
)
MODEL_KEYS = ("q1_artifact", "q1_zero_external_backup", "q23_artifact")
JSON_NAME = "windows_replay_result.json"
MARKDOWN_NAME = "windows_replay_report.md"
EXIT_CODES = {"PASS": 0, "FAIL": 1, "BLOCKED": 2}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def git(repo, *args):
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    require(result.returncode == 0, f"Git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def verify_checkout(repo, environment):
    environment["git"] = git(repo, "--version")
    require(Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo, "Use the repository root.")
    environment["head"] = git(repo, "rev-parse", "HEAD")
    require(environment["head"] == PINNED_HEAD, f"Wrong HEAD: {environment['head']}; expected {PINNED_HEAD}.")
    require(not git(repo, "status", "--porcelain=v1", "--untracked-files=no"), "Tracked checkout changes found.")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def installed_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def verify_runtime(environment, expected):
    installed = {name: installed_version(name) for name in (*expected, "pandas")}
    environment["packages"] = installed
    environment["expected_packages"] = expected
    environment["pandas_role"] = "Recorded only. The archived inference path uses the standard-library CSV reader."
    problems = []
    if environment["system"] != "Windows":
        problems.append(f"Windows required; found {environment['system']}.")
    if environment["python"] != PYTHON_VERSION:
        problems.append(f"Python {PYTHON_VERSION} required; found {environment['python']}.")
    for name, value in expected.items():
        if installed[name] != value:
            problems.append(f"{name}: expected {value}, found {installed[name] or 'not installed'}.")
    require(not problems, " ".join(problems))


def checked_path(repo, parent, relative):
    path = (parent / relative).resolve()
    require(path.is_relative_to(repo) and path.is_file(), f"Missing or out-of-repository file: {relative}")
    return path


def verify_sha256(path, expected):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    actual = digest.hexdigest()
    require(actual == expected, f"SHA-256 mismatch for {path.name}: expected {expected}, found {actual}.")


def verify_assets(repo, final, manifest, archive, verified):
    hashes = read_json(final / "OUTPUT_HASHES.json")
    data_dir = repo / "2026 APMCM Problem D" / "date"

    def verify(parent, relative, expected, kind):
        path = checked_path(repo, parent, relative)
        verify_sha256(path, expected)
        verified.append({"kind": kind, "path": path.relative_to(repo).as_posix(), "sha256": expected})
        return path

    for pool in ("04", *POOL_ORDER):
        source = manifest["inputs"][pool]
        require(source == archive["inputs"][pool], f"Input manifest mismatch for pool {pool}.")
        verify(data_dir, source["file"], source["sha256"], "input")
    model_index = manifest["formal_primary_model"]
    model_paths = {}
    for key in MODEL_KEYS:
        model_paths[key] = verify(final, model_index[key], model_index[f"{key}_sha256"], "model")
    element_table = verify(final, model_index["element_table"], model_index["element_table_sha256"], "element table")

    tables = {}
    for key, _, _ in CASES:
        entry = archive["outputs"][key]
        frozen = manifest["official_predictions"][entry["file"]]
        rel = frozen["path"]
        expected = frozen["sha256"]
        require(expected == hashes[rel] == entry["sha256"], f"Prediction manifest mismatch for {rel}.")
        path = verify(final, rel, expected, "frozen prediction")
        tables[key] = (path, expected, entry)
    return model_paths, element_table, tables


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def report_number(value):
    return value if math.isfinite(value) else "Infinity"


def compare_table(repo, case, table, official_rows, by_id, fields, identity_fields, model_version):
    _, pool, label = case
    path, sha256, entry = table
    headers, frozen = read_csv(path)
    result = {
        "table": label, "path": path.relative_to(repo).as_posix(), "sha256": sha256,
        "rows": len(frozen), "expected_rows": entry["rows"], "id_order_matches": False,
        "prediction_field": "V_hat", "equal_count": 0, "nonzero_difference_count": 0,
        "max_absolute_error": None, "max_relative_error": None, "first_difference": None,
        "nonfinite_values": [], "missing_ids": [], "issues": [],
    }
    issues = result["issues"]
    if headers != fields:
        issues.append(f"Unexpected CSV fields: {headers!r}.")
    if len(frozen) != len(official_rows) or len(frozen) != entry["rows"]:
        issues.append(f"Row count mismatch: frozen={len(frozen)}, official={len(official_rows)}.")

    expected_ids = [row["id"] for row in official_rows]
    actual_ids = [row.get("id") for row in frozen]
    result["id_order_matches"] = actual_ids == expected_ids
    if not result["id_order_matches"]:
        issues.append("Candidate ID sequence differs from the official input.")
    missing_ids = sorted(set(expected_ids) - set(actual_ids))
    blank_ids = [i for i, value in enumerate(actual_ids, 1) if not value]
    missing_replay_ids = sorted(set(expected_ids) - by_id.keys())
    result["missing_ids"] = missing_ids
    result["blank_id_rows"] = blank_ids
    result["missing_replay_ids"] = missing_replay_ids
    result["duplicate_ids"] = sorted(id_ for id_, count in Counter(actual_ids).items() if id_ and count > 1)
    if missing_ids or blank_ids or missing_replay_ids or result["duplicate_ids"]:
        issues.append("Missing, blank or duplicate IDs; see the ID diagnostics.")

    max_abs = max_rel = 0.0
    for number, row in enumerate(frozen, 1):
        candidate = row.get("id")
        frozen_text = row.get("V_hat")
        try:
            expected = float(frozen_text)
        except (TypeError, ValueError):
            issues.append(f"Data row {number}, ID {candidate}: invalid V_hat {frozen_text!r}.")
            continue
        replayed = by_id.get(candidate)
        for source, value in (("frozen", expected), ("replayed", replayed)):
            if value is not None and not math.isfinite(value):
                result["nonfinite_values"].append({
                    "data_row": number, "candidate_id": candidate, "field": "V_hat",
                    "source": source, "value": str(value),
                })
        if replayed is None or not math.isfinite(expected) or not math.isfinite(replayed):
            continue
        if expected < 0 or replayed < 0:
            issues.append(f"Data row {number}, ID {candidate}: negative V_hat.")
        if number <= len(official_rows):
            original = official_rows[number - 1]
            if (any(row.get(field) != original[field] for field in identity_fields)
                    or row.get("pool") != pool or row.get("source_pool") != pool
                    or row.get("model_version") != model_version):
                if "Identity, composition, pool or model-version fields differ." not in issues:
                    issues.append("Identity, composition, pool or model-version fields differ.")

        # Direct equality on the original float64 values. Formatting is for output only.
        if expected == replayed:
            result["equal_count"] += 1
            continue
        result["nonzero_difference_count"] += 1
        error = abs(replayed - expected)
        max_abs = max(max_abs, error)
        max_rel = max(max_rel, error / abs(expected) if expected else math.inf)
        if result["first_difference"] is None:
            result["first_difference"] = {
                "data_row": number, "csv_line": number + 1, "candidate_id": candidate,
                "field": "V_hat", "frozen_value": frozen_text, "replayed_value": format(replayed, ".17g"),
            }
    if result["nonfinite_values"]:
        issues.append("NaN or Inf present; see nonfinite_values.")
    compared = result["equal_count"] + result["nonzero_difference_count"]
    result["compared_finite_count"] = compared
    if compared:
        result["max_absolute_error"] = report_number(max_abs)
        result["max_relative_error"] = report_number(max_rel)
    result["status"] = (
        "PASS" if not issues and not result["nonzero_difference_count"] and compared == entry["rows"] else "FAIL"
    )
    return result


def replay(repo, manifest, archive, assets, environment):
    # Load the original inference code only after the pinned tree and asset hashes pass.
    for name in ("LOKY_MAX_CPU_COUNT", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[name] = "1"
    sys.path.insert(0, str(repo))
    import joblib
    import numpy as np
    from threadpoolctl import threadpool_info, threadpool_limits
    from audit.init_check import COMPOSITION
    from q1.delivery import checked_union
    from q1.experiments import composition, official
    from q1_v2.v2_08_pipeline import simulated_missing_element_table

    model_paths, element_table, tables = assets
    pools = {}
    for pool in ("04", *POOL_ORDER):
        pools[pool], info = official(pool, labeled=False)
        require(info == manifest["inputs"][pool], f"Loaded input does not match manifest for pool {pool}.")

    def score_by_id(predictions, ids):
        require(predictions.dtype == np.dtype("float64"), f"Unexpected score dtype: {predictions.dtype}.")
        require(predictions.shape == (len(ids),), "Model output shape does not match the official rows.")
        return dict(zip(ids, map(float, predictions)))

    ids_04 = [row["id"] for row in pools["04"]]
    comp_04 = composition(pools["04"])
    union = checked_union(pools[pool] for pool in POOL_ORDER)
    comp_union = composition(list(union.values()))
    with threadpool_limits(limits=1):
        models = {key: joblib.load(path) for key, path in model_paths.items()}
        require(models["q1_artifact"].train_splits == ["02"], "Q1 model training provenance mismatch.")
        require(models["q1_zero_external_backup"].train_splits == ["02"], "B2 training provenance mismatch.")
        require(models["q23_artifact"].train_splits == ["02", "03"], "Q23 training provenance mismatch.")
        c5 = models["q1_artifact"].predict_details(comp_04, element_table_path=element_table)[0]
        with simulated_missing_element_table():
            b2 = models["q1_zero_external_backup"].predict_details(comp_04)[0]
        # Original export: score the insertion-ordered union once, then map by ID.
        q23 = models["q23_artifact"].predict_details(comp_union, element_table_path=element_table)[0]
        environment["threadpools"] = [
            {key: item[key] for key in ("internal_api", "version", "architecture", "num_threads") if key in item}
            for item in threadpool_info()
        ]
    scores = {"04": score_by_id(c5, ids_04), "04_backup_b2": score_by_id(b2, ids_04)}
    q23_scores = score_by_id(q23, union)
    environment["composition_dtype"] = str(comp_04.dtype)
    environment["union_composition_dtype"] = str(comp_union.dtype)
    environment["score_dtype"] = str(q23.dtype)
    environment["q23_union_rows"] = len(union)
    results = []
    for case in CASES:
        key, pool, _ = case
        model_version = tables[key][2]["delivery_model_version"] if pool == "04" else models["q23_artifact"].version
        results.append(compare_table(
            repo, case, tables[key], pools[pool], scores.get(key, q23_scores),
            archive["score_columns"], COMPOSITION, model_version,
        ))
    return results


def markdown(report):
    env = report["environment"]
    lines = [
        "# V2.2 Windows prediction replay", "",
        f"**{report['status']}**", "",
        f"- Expected HEAD: {PINNED_HEAD}",
        f"- Observed HEAD: {env.get('head', 'unavailable')}",
        f"- System: {env['platform']} ({env['machine']})",
        f"- Python: {env['python']}",
        f"- Git: {env.get('git', 'unavailable')}", "",
    ]
    if env.get("packages"):
        lines.append("Installed packages: " + ", ".join(
            f"{k}={v or 'not installed'}" for k, v in env["packages"].items()
        ))
        lines.extend([env["pandas_role"], ""])
    if env.get("threadpools") is not None:
        lines.extend([f"Numerical runtime: {json.dumps(env['threadpools'])}", ""])
    if report.get("reason"):
        lines.extend([report["reason"], ""])
    if report["tables"]:
        lines.extend([
            "| Table | Rows | ID order | Field | Equal | Nonzero | Max abs | Max rel | Status |",
            "|---|---:|---|---|---:|---:|---:|---:|---|",
        ])
        for table in report["tables"]:
            lines.append(
                f"| {table['table']} | {table['rows']} | {table['id_order_matches']} | {table['prediction_field']} | "
                f"{table['equal_count']} | {table['nonzero_difference_count']} | "
                f"{table['max_absolute_error']} | {table['max_relative_error']} | {table['status']} |"
            )
        for table in report["tables"]:
            lines.extend(["", f"### {table['table']}", "", f"- File: {table['path']}", f"- SHA-256: {table['sha256']}"])
            first = table["first_difference"]
            if first:
                lines.append(
                    f"- First difference: data row {first['data_row']}, CSV line {first['csv_line']}, "
                    f"ID {first['candidate_id']}, {first['field']}, frozen {first['frozen_value']}, "
                    f"replayed {first['replayed_value']}."
                )
            else:
                lines.append("- No nonzero difference recorded among compared finite values.")
            lines.extend(f"- {issue}" for issue in table["issues"])
            for key, label in (
                ("missing_ids", "Missing frozen IDs"), ("blank_id_rows", "Data rows with blank IDs"),
                ("missing_replay_ids", "Missing replay IDs"), ("duplicate_ids", "Duplicate frozen IDs"),
            ):
                if table[key]:
                    lines.append(f"- {label}: " + ", ".join(map(str, table[key])))
            for item in table["nonfinite_values"]:
                lines.append(
                    f"- Nonfinite {item['source']} value at data row {item['data_row']}, ID "
                    f"{item['candidate_id']}, field {item['field']}: {item['value']}."
                )
    if report["verified_assets"]:
        lines.extend(["", "## Verified model and input SHA-256", ""])
        lines.extend(
            f"- {asset['kind']} | {asset['path']} | {asset['sha256']}"
            for asset in report["verified_assets"] if asset["kind"] != "frozen prediction"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo_root.resolve()
    output = args.output_dir.resolve()
    # Reports themselves are the only durable writes, always outside the checkout.
    if output.is_relative_to(repo):
        print("BLOCKED: output directory must be outside the checkout.", file=sys.stderr)
        return EXIT_CODES["BLOCKED"]
    if any((output / name).exists() for name in (JSON_NAME, MARKDOWN_NAME)):
        print("BLOCKED: report files already exist; use a new output directory.", file=sys.stderr)
        return EXIT_CODES["BLOCKED"]
    environment = {
        "system": platform.system(), "platform": platform.platform(),
        "machine": platform.machine(), "python": platform.python_version(),
    }
    report = {
        "status": "BLOCKED", "expected_head": PINNED_HEAD, "environment": environment,
        "verified_assets": [], "tables": [],
    }
    try:
        verify_checkout(repo, environment)
        final = repo / "handoff" / "final"
        manifest = read_json(final / "FINAL_MANIFEST.json")
        archive = read_json(repo / "handoff" / "v2" / "manifest.json")
        require(archive["python"] == PYTHON_VERSION, "Unexpected archived Python lock.")
        verify_runtime(environment, archive["packages"])
        assets = verify_assets(repo, final, manifest, archive, report["verified_assets"])
        report["tables"] = replay(repo, manifest, archive, assets, environment)
        verify_checkout(repo, environment)
        report["status"] = "PASS" if all(t["status"] == "PASS" for t in report["tables"]) else "FAIL"
    except (RuntimeError, OSError, KeyError, ValueError, ImportError, subprocess.SubprocessError) as error:
        report["reason"] = str(error)
    output.mkdir(parents=True, exist_ok=True)
    with (output / JSON_NAME).open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
    with (output / MARKDOWN_NAME).open("x", encoding="utf-8") as stream:
        stream.write(markdown(report))
    for table in report["tables"]:
        print(
            f"{table['table']}: {table['status']}, nonzero={table['nonzero_difference_count']}, "
            f"max_abs={table['max_absolute_error']}, max_rel={table['max_relative_error']}, "
            f"first={table['first_difference']}"
        )
    print(f"{report['status']}: {output}")
    if report.get("reason"):
        print(report["reason"], file=sys.stderr)
    return EXIT_CODES[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
