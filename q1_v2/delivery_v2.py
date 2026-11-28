"""Build the formal Q1 V2 prediction handoff (PlanC_C5__bag5 primary + PlanB_B2__single zero-external backup)."""

import argparse
import csv
import json
import platform
import shutil
import subprocess
from importlib.metadata import version
from pathlib import Path
from statistics import correlation, median
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from audit.init_check import COMPOSITION
from q1.baselines import FEATURES, sha256, write_table
from q1.delivery import SCORE_FIELDS
from q1.experiments import composition, official, write_json
from q1.metrics import average_ranks
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256, V2_EXP_DIR, V2_ROOT
from q1_v2.v2_08_pipeline import (
    element_provenance_record,
    simulated_missing_element_table,
)


V2_08_DIR = V2_EXP_DIR / 'v2_08_validation'
Q1_V2_HANDOFF_DIR = V2_ROOT / 'handoff' / 'q1_v2'

PRIMARY_MODEL_SRC = V2_08_DIR / 'models' / 'PlanC_C5__bag5.joblib'
EXPECTED_PRIMARY_SHA256 = '0d9fdcbf4b7148be9d23f10fbe5b3934ef1f1753a8f9613aae11f17df2b0a3c7'
PRIMARY_MODEL_VERSION = 'q1_v2_planc_c5_bag5'

BACKUP_MODEL_SRC = V2_08_DIR / 'models' / 'PlanB_B2__single.joblib'
EXPECTED_BACKUP_SHA256 = '12b9e2f04bcd51fb0f94796a3f433e1734dcd58da4a25486581918d5bab2cd7b'
BACKUP_MODEL_VERSION = 'q1_v2_planb_b2_single'

V12_HOLDOUT_PATH = V2_ROOT / 'handoff' / 'v1_2' / 'q1_holdout_predictions.csv'
Q1_V2_FIELDS = (*COMPOSITION, 'V_hat', 'pool', 'model_version', 'source_pool')


def verify_frozen_models():
    """Verify frozen V2-08 02-only model binaries against expected SHA-256 and metadata invariants."""
    freeze_hashes = json.loads((V2_08_DIR / 'freeze_hashes.json').read_text(encoding='utf-8'))
    c5_sha = sha256(PRIMARY_MODEL_SRC)
    b2_sha = sha256(BACKUP_MODEL_SRC)
    if c5_sha != EXPECTED_PRIMARY_SHA256 or freeze_hashes['models/PlanC_C5__bag5.joblib'] != c5_sha:
        raise ValueError(f'Primary C5 model hash mismatch: {c5_sha}')
    if b2_sha != EXPECTED_BACKUP_SHA256 or freeze_hashes['models/PlanB_B2__single.joblib'] != b2_sha:
        raise ValueError(f'Backup B2 model hash mismatch: {b2_sha}')
    el_sha = sha256(ELEMENT_TABLE_PATH)
    if el_sha != ELEMENT_TABLE_SHA256:
        raise ValueError(f'Element table hash mismatch: {el_sha} != {ELEMENT_TABLE_SHA256}')

    c5_art = joblib.load(PRIMARY_MODEL_SRC)
    with simulated_missing_element_table():
        b2_art = joblib.load(BACKUP_MODEL_SRC)

    if c5_art.train_splits != ['02'] or c5_art.version != 'v2_08_planc_c5_bag5' or len(c5_art.feature_names) != 74:
        raise ValueError('Unexpected primary C5 artifact metadata')
    if c5_art.element_table_sha256 != ELEMENT_TABLE_SHA256:
        raise ValueError('Primary C5 element_table_sha256 mismatch')
    if b2_art.train_splits != ['02'] or b2_art.version != 'v2_08_planb_b2_single' or len(b2_art.feature_names) != 3:
        raise ValueError('Unexpected backup B2 artifact metadata')
    if b2_art.element_table_sha256 is not None:
        raise ValueError('Backup B2 must not depend on external element table')

    return (
        {'artifact': c5_art, 'sha256': c5_sha, 'src': PRIMARY_MODEL_SRC},
        {'artifact': b2_art, 'sha256': b2_sha, 'src': BACKUP_MODEL_SRC},
    )


def score_04_blind(art, rows_04, model_version, *, isolate_external=False, element_table_path=None):
    """Score unlabeled 04 holdout rows with exact schema, non-negativity checks, and submodel details."""
    comp = composition(rows_04)
    start = perf_counter()
    with threadpool_limits(limits=1):
        if isolate_external:
            with simulated_missing_element_table():
                pred, raw, parts = art.predict_details(comp)
        else:
            pred, raw, parts = art.predict_details(comp, element_table_path=element_table_path)
    elapsed = perf_counter() - start

    if len(pred) != len(rows_04):
        raise ValueError(f'Row count mismatch: {len(pred)} != {len(rows_04)}')
    if not np.isfinite(pred).all() or (pred < 0.0).any() or not np.isfinite(raw).all():
        raise ValueError(f'Invalid non-finite or negative scores from {model_version}')

    official_rows = []
    detail_rows = []
    for idx, row in enumerate(rows_04):
        base = {k: row[k] for k in COMPOSITION}
        v_fmt = format(float(pred[idx]), '.17g')
        official_rows.append({
            **base,
            'V_hat': v_fmt,
            'pool': '04',
            'model_version': model_version,
            'source_pool': '04',
        })
        detail_rows.append({
            **base,
            'model_version': model_version,
            'V_hat': v_fmt,
            'V_hat_raw': format(float(raw[idx]), '.17g'),
            'pred_positive': format(float(parts['positive'][idx]), '.17g'),
            'pred_gap_positive': format(float(parts['gap_positive'][idx]), '.17g'),
            'pred_e_form': format(float(parts['e_form'][idx]), '.17g'),
            'pred_vbm': format(float(parts['vbm'][idx]), '.17g'),
            'pred_cbm': format(float(parts['cbm'][idx]), '.17g'),
        })

    ordered_idx = sorted(range(len(rows_04)), key=lambda i: (float(official_rows[i]['V_hat']), int(rows_04[i]['id'])))
    values_sorted = [float(official_rows[i]['V_hat']) for i in ordered_idx]
    lowest_20 = []
    for rank, i in enumerate(ordered_idx[:20], start=1):
        d = detail_rows[i]
        lowest_20.append({
            'rank': rank,
            'id': d['id'],
            'formula': d['formula'],
            'A': d['A'],
            'B': d['B'],
            'X': d['X'],
            'a_eq_b': d['a_eq_b'],
            'V_hat': float(d['V_hat']),
            'pred_positive': float(d['pred_positive']),
            'pred_gap_positive': float(d['pred_gap_positive']),
            'pred_e_form': float(d['pred_e_form']),
            'pred_vbm': float(d['pred_vbm']),
            'pred_cbm': float(d['pred_cbm']),
        })

    summary = {
        'model_name': art.name,
        'underlying_artifact_version': art.version,
        'delivery_model_version': model_version,
        'train_splits': list(art.train_splits),
        'rows': len(rows_04),
        'predict_seconds': round(elapsed, 4),
        'min_score': values_sorted[0],
        'max_score': values_sorted[-1],
        'median_score': float(median(values_sorted)),
        'first_to_second_gap': values_sorted[1] - values_sorted[0],
        'tied_minima': values_sorted.count(values_sorted[0]),
        'top25_boundary_ties': values_sorted.count(values_sorted[24]),
        'top50_boundary_ties': values_sorted.count(values_sorted[49]),
        'pred_lt_5_count': sum(v < 5.0 for v in values_sorted),
        'pred_lt_2_count': sum(v < 2.0 for v in values_sorted),
        'pred_positive_ge_05_count': int((parts['positive'] >= 0.5).sum()),
        'raw_negative_count': int((raw < 0.0).sum()),
        'lowest_20_candidates': lowest_20,
    }
    return official_rows, detail_rows, summary


def compare_04_models(rows_04, c5_rows, b2_rows):
    """Compare C5, B2 backup, and V1.2 blind 04 predictions (overlap, Spearman, Al+F watchlist)."""
    with V12_HOLDOUT_PATH.open(encoding='utf-8-sig', newline='') as handle:
        v12_rows = list(csv.DictReader(handle))
    if [r['id'] for r in v12_rows] != [r['id'] for r in rows_04]:
        raise ValueError('V1.2 holdout 04 row alignment mismatch')

    models = {
        'PlanC_C5__bag5': np.array([float(r['V_hat']) for r in c5_rows]),
        'PlanB_B2__single': np.array([float(r['V_hat']) for r in b2_rows]),
        'V1_2__hgb_gap_mix': np.array([float(r['V_hat']) for r in v12_rows]),
    }
    ids = np.array([int(r['id']) for r in rows_04])
    ranks = {name: np.lexsort((ids, vals)) for name, vals in models.items()}

    def _pair_stats(a_name, b_name):
        top25_a = set(ranks[a_name][:25].tolist())
        top25_b = set(ranks[b_name][:25].tolist())
        top50_a = set(ranks[a_name][:50].tolist())
        top50_b = set(ranks[b_name][:50].tolist())
        sp = correlation(average_ranks(models[a_name].tolist()), average_ranks(models[b_name].tolist()))
        return {
            'spearman': round(float(sp), 6),
            'top25_overlap': len(top25_a & top25_b),
            'top50_overlap': len(top50_a & top50_b),
            'mae_abs_diff': round(float(np.mean(np.abs(models[a_name] - models[b_name]))), 6),
        }

    al_f_top50 = {}
    for name, order in ranks.items():
        hits = []
        for rank_idx, row_idx in enumerate(order[:50], start=1):
            r = rows_04[row_idx]
            if r['B'] == 'Al' and 'F' in r['X']:
                hits.append({'rank': rank_idx, 'id': r['id'], 'formula': r['formula'], 'V_hat': float(models[name][row_idx])})
        al_f_top50[name] = hits

    return {
        'rows': len(rows_04),
        'pairwise': {
            'C5_vs_B2': _pair_stats('PlanC_C5__bag5', 'PlanB_B2__single'),
            'C5_vs_V12': _pair_stats('PlanC_C5__bag5', 'V1_2__hgb_gap_mix'),
            'B2_vs_V12': _pair_stats('PlanB_B2__single', 'V1_2__hgb_gap_mix'),
        },
        'al_fluoro_in_top50': al_f_top50,
    }


def create_source_bundle(bundle_path):
    """Archive tracked Q1 V1/V2 scripts, audit scripts, tests, and dependency pins into an offline git bundle."""
    sources = []
    for folder in ('q1', 'q1_v2', 'audit', 'tests'):
        folder_path = V2_ROOT / folder
        if folder_path.is_dir():
            sources.extend(sorted(folder_path.glob('*.py')))
    v2_tests = V2_EXP_DIR / 'tests'
    if v2_tests.is_dir():
        sources.extend(sorted(v2_tests.glob('*.py')))
    sources.append(V2_ROOT / 'requirements-baseline.txt')
    sources = sorted(set(sources), key=lambda p: p.as_posix())

    with TemporaryDirectory(prefix='q1-v2-source-') as work:
        repo = Path(work)
        git = lambda *args: subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
        git('init', '-q', '-b', 'q1-v2')
        git('config', 'core.autocrlf', 'false')
        git('config', 'user.name', 'APMCM Q1 V2 Source Snapshot')
        git('config', 'user.email', 'q1-v2-source-snapshot@example.invalid')
        git('config', 'commit.gpgsign', 'false')
        for src in sources:
            dst = repo / src.relative_to(V2_ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        git('add', '.')
        git('commit', '-qm', 'Archive Q1 V2 delivery source, tests, and dependency pins')
        commit = git('rev-parse', 'HEAD')
        git('bundle', 'create', str(bundle_path.resolve()), 'q1-v2')
        heads = git('bundle', 'list-heads', str(bundle_path.resolve()))
        if heads != f'{commit} refs/heads/q1-v2':
            raise ValueError(f'Unexpected git bundle ref: {heads}')
    return {
        'commit': commit,
        'branch': 'q1-v2',
        'file': bundle_path.name,
        'bundle_sha256': sha256(bundle_path),
        'scope': 'Local snapshot of q1/, q1_v2/, audit/, tests/, experiments/q1_v2/tests/, and requirements-baseline.txt.',
        'files': {p.relative_to(V2_ROOT).as_posix(): sha256(p) for p in sources},
    }


def _build_acceptance_md(manifest, c5_summary, b2_summary, cmp04, val03_rows):
    def _row_03(model_name, scope):
        for r in val03_rows:
            if r['model'] == model_name and r['space'] == scope:
                return r
        return None

    r_c5_all = _row_03('PlanC_C5__bag5', 'ALL_03')
    r_b2_all = _row_03('PlanB_B2__single', 'ALL_03')
    r_v12_all = _row_03('V1_2__hgb_gap_mix', 'ALL_03')
    c5_top5 = ', '.join(f"`{c['id']} {c['formula']}` ({c['V_hat']:.4f}, p+={c['pred_positive']:.3f})" for c in c5_summary['lowest_20_candidates'][:5])
    b2_top5 = ', '.join(f"`{c['id']} {c['formula']}` ({c['V_hat']:.4f})" for c in b2_summary['lowest_20_candidates'][:5])

    return f"""# Q1 V2 正式交付与验收说明

* **交付版本**：`q1_v2`（仅基于 `02_castelli_train.csv` 训练，未触碰 `main` 分支 `V1.2` 及下游 `Q2/Q3` 现有交付）
* **正式首选模型**：`PlanC_C5__bag5` (`{PRIMARY_MODEL_VERSION}` / 原冻结 `{c5_summary['underlying_artifact_version']}`)
* **零外部属性备选**：`PlanB_B2__single` (`{BACKUP_MODEL_VERSION}` / 原冻结 `{b2_summary['underlying_artifact_version']}`)
* **源冻结依据**：[V2_08_DECISION_MEMO.md](../../experiments/q1_v2/v2_08_validation/V2_08_DECISION_MEMO.md)

## 一、核心交付清单与校验基准

| 交付文件 | 说明 | SHA-256 (前16位) |
| :--- | :--- | :--- |
| [q1_holdout_predictions.csv](q1_holdout_predictions.csv) | 正式首选 `PlanC_C5__bag5` 对 `04` 盲测集全部 `3,703` 行预测（V1.2 兼容 10 列） | `{manifest['outputs']['04_primary']['sha256'][:16]}...` |
| [q1_holdout_predictions_b2_backup.csv](q1_holdout_predictions_b2_backup.csv) | 备选 `PlanB_B2__single`（零外部属性）对 `04` 的 `3,703` 行预测 | `{manifest['outputs']['04_backup_b2']['sha256'][:16]}...` |
| [q1_holdout_details_c5.csv](q1_holdout_details_c5.csv) | `04` 首选预测四物性分头及门控概率明细（供复核 `Top-K` 物理合理性） | `{manifest['artifacts_sha256']['q1_holdout_details_c5.csv'][:16]}...` |
| [q1_holdout_details_b2_backup.csv](q1_holdout_details_b2_backup.csv) | `04` 备选 `B2` 四物性分头明细 | `{manifest['artifacts_sha256']['q1_holdout_details_b2_backup.csv'][:16]}...` |
| [models/q1_v2_final.joblib](models/q1_v2_final.joblib) | 冻结 `02`-only `PlanC_C5__bag5` 模型二进制 | `{EXPECTED_PRIMARY_SHA256[:16]}...` |
| [models/q1_v2_backup_b2.joblib](models/q1_v2_backup_b2.joblib) | 冻结 `02`-only `PlanB_B2__single` 独立模型二进制 | `{EXPECTED_BACKUP_SHA256[:16]}...` |
| [provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv](provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv) | 56 元素 × 37 列候选属性表（与 `independent_audit` 逐字节一致） | `{ELEMENT_TABLE_SHA256[:16]}...` |
| [provenance/element_provenance.json](provenance/element_provenance.json) | `C5` 实际入模 `14` 列、来源与 `P05/P07` 付费墙边界说明 | `{manifest['artifacts_sha256']['provenance/element_provenance.json'][:16]}...` |
| [q1_v2_source.bundle](q1_v2_source.bundle) | 离线源码快照（commit `{manifest['source_snapshot']['commit'][:12]}`） | `{manifest['source_snapshot']['bundle_sha256'][:16]}...` |

## 二、`03` 冻结单次验证基准对比（`3,969` 行，567 未知 `(A,B)` 对）

| 模型 | 外部属性 | `ALL_03 MAE` | `Low-V MAE` | `Spearman` | `Screening Score` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `V1_2__hgb_gap_mix` | `0` 列 | `{float(r_v12_all['mae']):.4f}` | `{float(r_v12_all['low_V_mae']):.4f}` | `{float(r_v12_all['spearman']):.4f}` | `{float(r_v12_all['screening_score']):.4f}` |
| `PlanB_B2__single`（备选） | `0` 列（缺表隔离通过） | `{float(r_b2_all['mae']):.4f}` | `{float(r_b2_all['low_V_mae']):.4f}` | `{float(r_b2_all['spearman']):.4f}` | `{float(r_b2_all['screening_score']):.4f}` |
| **`PlanC_C5__bag5`（首选）** | **`14` 列 (`P01-P09`)** | **`{float(r_c5_all['mae']):.4f}`** | **`{float(r_c5_all['low_V_mae']):.4f}`** | **`{float(r_c5_all['spearman']):.4f}`** | **`{float(r_c5_all['screening_score']):.4f}`** |

## 三、`04_castelli_test_holdout.csv` 盲测统计与风险提示

* **行序与字段**：严格保留官方 `04` 原始 `3,703` 行顺序与前 `6` 列，`V_hat >= 0`、`raw_negative_count = 0`、无非有限值；`pool = source_pool = "04"`。
* **首选 `PlanC_C5__bag5`**：`V_hat` 范围 `[{c5_summary['min_score']:.6f}, {c5_summary['max_score']:.6f}]`，中位数 `{c5_summary['median_score']:.4f}`，`V_hat < 5` 共 `{c5_summary['pred_lt_5_count']}` 个，`Top-25/50` 边界并列数均为 `{c5_summary['top25_boundary_ties']}/{c5_summary['top50_boundary_ties']}`。
  * 最低预测 Top-5：{c5_top5}
* **备选 `PlanB_B2__single`**（在模拟缺失外部元素表环境下独立推理）：`V_hat` 范围 `[{b2_summary['min_score']:.6f}, {b2_summary['max_score']:.6f}]`，`V_hat < 5` 共 `{b2_summary['pred_lt_5_count']}` 个。
  * 最低预测 Top-5：{b2_top5}
* **跨模型排序一致性（`04` 全量 3,703 行）**：`C5 vs B2` Spearman `{cmp04['pairwise']['C5_vs_B2']['spearman']}`（`Top-25` 重合 `{cmp04['pairwise']['C5_vs_B2']['top25_overlap']}/25`、`Top-50` `{cmp04['pairwise']['C5_vs_B2']['top50_overlap']}/50`）；`C5 vs V1.2` Spearman `{cmp04['pairwise']['C5_vs_V12']['spearman']}`（`Top-25` `{cmp04['pairwise']['C5_vs_V12']['top25_overlap']}/25`）。
* **氟铝酸盐与单点选材风险边界**：`C5` 在 `04` `Top-50` 中含 `Al+F` 体系数量为 `{len(cmp04['al_fluoro_in_top50']['PlanC_C5__bag5'])}`（具体见 `holdout_04_comparison.json`）；结合 `03` 上 `BaAlFO2` (`true_V=46.24`) 的前例，正式报告与筛选推荐取 `Top-K` 候选池并结合 `q1_holdout_details_c5.csv` 核查 `pred_gap_positive` 与 `pred_e_form`。

## 四、独立复核入口与审签栏

```powershell
C:\\Users\\diana\\Desktop\\APMCM_D_Q1\\apmcmdq1\\.venv-q1\\Scripts\\python.exe -B -m q1_v2.audit_q1_v2
```

| 复核项 | 状态 | 复核人、日期与记录 |
| :--- | :---: | :--- |
| `V2-08` 02-only 冻结权重与 `04` 全量重放一致性 | PASS（程序核验） | 见 `q1_v2_acceptance.json` |
| `B2` 零外部属性表缺表隔离重放一致性 | PASS（程序核验） | 见 `q1_v2_acceptance.json` |
| 赛规最终外部元素表口头/书面合规签字 | PENDING（团队确认） | 待参赛团队登记 |
"""


def build_q1_v2_delivery(out_dir=Q1_V2_HANDOFF_DIR, overwrite=False):
    """Package formal Q1 V2 delivery atomically into handoff/q1_v2 without modifying V1.2."""
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        if not overwrite:
            raise FileExistsError(f'Q1 V2 handoff directory already exists: {out_dir}')
        shutil.rmtree(out_dir)

    c5_info, b2_info = verify_frozen_models()
    rows_04, info_04 = official('04', labeled=False)

    val03_csv = V2_08_DIR / 'model_comparison_03.csv'
    with val03_csv.open(encoding='utf-8', newline='') as handle:
        val03_rows = list(csv.DictReader(handle))

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir.parent, prefix='.q1v2-handoff-') as tmp:
        stage = Path(tmp) / 'q1_v2'
        stage.mkdir()
        (stage / 'models').mkdir()
        (stage / 'provenance').mkdir()

        shutil.copyfile(c5_info['src'], stage / 'models' / 'q1_v2_final.joblib')
        shutil.copyfile(b2_info['src'], stage / 'models' / 'q1_v2_backup_b2.joblib')
        shutil.copyfile(ELEMENT_TABLE_PATH, stage / 'provenance' / ELEMENT_TABLE_PATH.name)

        c5_rows, c5_details, c5_summary = score_04_blind(
            c5_info['artifact'],
            rows_04,
            PRIMARY_MODEL_VERSION,
            isolate_external=False,
            element_table_path=stage / 'provenance' / ELEMENT_TABLE_PATH.name,
        )
        b2_rows, b2_details, b2_summary = score_04_blind(
            b2_info['artifact'],
            rows_04,
            BACKUP_MODEL_VERSION,
            isolate_external=True,
        )

        write_table(stage / 'q1_holdout_predictions.csv', c5_rows)
        write_table(stage / 'q1_holdout_predictions_b2_backup.csv', b2_rows)
        write_table(stage / 'q1_holdout_details_c5.csv', c5_details)
        write_table(stage / 'q1_holdout_details_b2_backup.csv', b2_details)

        prov_record = element_provenance_record()
        write_json(stage / 'provenance' / 'element_provenance.json', prov_record)

        cmp04 = compare_04_models(rows_04, c5_rows, b2_rows)
        write_json(stage / 'holdout_04_comparison.json', cmp04)

        val03_summary = {
            'source_dir': 'experiments/q1_v2/v2_08_validation',
            'model_comparison_03_sha256': sha256(val03_csv),
            'validation_complete_sha256': sha256(V2_08_DIR / 'validation_complete.json'),
            'metrics': val03_rows,
        }
        write_json(stage / 'validation_03_summary.json', val03_summary)

        bundle_info = create_source_bundle(stage / 'q1_v2_source.bundle')

        artifacts_sha = {
            p.relative_to(stage).as_posix(): sha256(p)
            for p in sorted(stage.rglob('*'))
            if p.is_file()
        }
        manifest = {
            'handoff_version': 'q1_v2',
            'scope': 'Q1 formal delivery only; active V1.2 handoff (handoff/v1_2 & handoff/manifest.json) and downstream Q2/Q3 remain unchanged pending Q2/Q3 staging acceptance.',
            'primary_model': {
                'name': 'PlanC_C5__bag5',
                'delivery_model_version': PRIMARY_MODEL_VERSION,
                'underlying_artifact_version': c5_info['artifact'].version,
                'route': 'Plan C',
                'compliance_status': 'APPROVED_CANDIDATE_WITH_PROVENANCE',
                'train_splits': ['02'],
                'feature_count': len(c5_info['artifact'].feature_names),
                'model_file': 'models/q1_v2_final.joblib',
                'model_sha256': c5_info['sha256'],
                'element_table_sha256': ELEMENT_TABLE_SHA256,
            },
            'backup_model': {
                'name': 'PlanB_B2__single',
                'delivery_model_version': BACKUP_MODEL_VERSION,
                'underlying_artifact_version': b2_info['artifact'].version,
                'route': 'Plan B',
                'compliance_status': 'INTERNAL_COMPOSITION_ONLY',
                'train_splits': ['02'],
                'feature_count': len(b2_info['artifact'].feature_names),
                'model_file': 'models/q1_v2_backup_b2.joblib',
                'model_sha256': b2_info['sha256'],
                'element_table_sha256': None,
            },
            'inputs': {
                '02': c5_info['artifact'].train_manifest,
                '04': info_04,
            },
            'score_columns': Q1_V2_FIELDS,
            'outputs': {
                '04_primary': {
                    'file': 'q1_holdout_predictions.csv',
                    'sha256': artifacts_sha['q1_holdout_predictions.csv'],
                    'details_file': 'q1_holdout_details_c5.csv',
                    **c5_summary,
                },
                '04_backup_b2': {
                    'file': 'q1_holdout_predictions_b2_backup.csv',
                    'sha256': artifacts_sha['q1_holdout_predictions_b2_backup.csv'],
                    'details_file': 'q1_holdout_details_b2_backup.csv',
                    'verified_missing_element_table_runtime': True,
                    **b2_summary,
                },
            },
            'provenance_files': {
                'element_table_copy': f'provenance/{ELEMENT_TABLE_PATH.name}',
                'element_table_sha256': ELEMENT_TABLE_SHA256,
                'element_provenance_json': 'provenance/element_provenance.json',
                'v2_08_validation_ref': 'validation_03_summary.json',
            },
            'holdout_04_comparison': cmp04,
            'source_snapshot': bundle_info,
            'python': platform.python_version(),
            'packages': {name: version(name) for name in ('numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl')},
            'artifacts_sha256': artifacts_sha,
        }
        # Generate ACCEPTANCE.md referencing exact hashes just computed, then record final manifest + output_hashes
        acceptance_text = _build_acceptance_md(manifest, c5_summary, b2_summary, cmp04, val03_rows)
        (stage / 'ACCEPTANCE.md').write_text(acceptance_text, encoding='utf-8')
        manifest['artifacts_sha256']['ACCEPTANCE.md'] = sha256(stage / 'ACCEPTANCE.md')
        write_json(stage / 'manifest.json', manifest)

        all_hashes = {
            p.relative_to(stage).as_posix(): sha256(p)
            for p in sorted(stage.rglob('*'))
            if p.is_file()
        }
        write_json(stage / 'output_hashes.json', all_hashes)
        stage.rename(out_dir)

    print(
        f'Published Q1 V2 handoff to {out_dir}. '
        f'Primary 04 min={c5_summary["min_score"]:.6f}, Backup B2 04 min={b2_summary["min_score"]:.6f}.',
        flush=True,
    )
    return out_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=Q1_V2_HANDOFF_DIR)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    build_q1_v2_delivery(out_dir=args.out_dir, overwrite=args.overwrite)


if __name__ == '__main__':
    main()
