"""Publish the unified Q1+Q2+Q3 V2 handoff into handoff/v2/ while preserving V1.2 archive intact."""

import argparse
import csv
import json
import platform
import shutil
import subprocess
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from audit.init_check import COMPOSITION
from q1.baselines import FEATURES, sha256, write_table
from q1.delivery import checked_union
from q1.experiments import composition, official, write_json
from q1_v2 import ELEMENT_TABLE_PATH, ELEMENT_TABLE_SHA256, V2_EXP_DIR, V2_ROOT
from q1_v2.delivery_v2 import (
    BACKUP_MODEL_VERSION,
    EXPECTED_BACKUP_SHA256,
    EXPECTED_PRIMARY_SHA256,
    PRIMARY_MODEL_VERSION,
    Q1_V2_FIELDS,
    Q1_V2_HANDOFF_DIR,
    score_04_blind,
    verify_frozen_models,
)
from q1_v2.v2_08_pipeline import element_provenance_record


V2_HANDOFF_DIR = V2_ROOT / 'handoff' / 'v2'
Q23_STAGING_DIR = V2_EXP_DIR / 'v2_09_q23_staging'
Q23_MODEL_SRC = Q23_STAGING_DIR / 'models' / 'q23_v2_planc_c5_bag5.joblib'
EXPECTED_Q23_SHA256 = 'c7c64f1657d5e4afd0566929e355665cf5593cabc372dc4750908b6e5d559c60'
Q23_MODEL_VERSION = 'q23_v2_planc_c5_bag5'

POOL_FILES = {
    '07': 'q2_pool_predictions.csv',
    '08': 'q3_pool_predictions.csv',
    '11': 'q2_blind_predictions.csv',
    '12': 'q3_blind_predictions.csv',
}


def _create_v2_source_bundle(bundle_path):
    """Archive all V1/V2 Q1, Q2, Q3, audit, test sources, and pinned requirements."""
    sources = []
    for folder in ('q1', 'q1_v2', 'q2', 'q3', 'audit', 'tests'):
        p = V2_ROOT / folder
        if p.is_dir():
            sources.extend(sorted(p.glob('*.py')))
    v2_tests = V2_EXP_DIR / 'tests'
    if v2_tests.is_dir():
        sources.extend(sorted(v2_tests.glob('*.py')))
    sources.append(V2_ROOT / 'requirements-baseline.txt')
    sources = sorted(set(sources), key=lambda x: x.as_posix())

    with TemporaryDirectory(prefix='v2-source-bundle-') as work:
        repo = Path(work)
        git = lambda *args: subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
        git('init', '-q', '-b', 'v2')
        git('config', 'core.autocrlf', 'false')
        git('config', 'user.name', 'APMCM Q123 V2 Source Snapshot')
        git('config', 'user.email', 'v2-source-snapshot@example.invalid')
        git('config', 'commit.gpgsign', 'false')
        for src in sources:
            dst = repo / src.relative_to(V2_ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        git('add', '.')
        git('commit', '-qm', 'Archive Q1+Q2+Q3 V2 delivery source, tests, and requirements')
        commit = git('rev-parse', 'HEAD')
        git('bundle', 'create', str(bundle_path.resolve()), 'v2')
        heads = git('bundle', 'list-heads', str(bundle_path.resolve()))
        if heads != f'{commit} refs/heads/v2':
            raise ValueError(f'Unexpected V2 source bundle head: {heads}')
    return {
        'commit': commit,
        'branch': 'v2',
        'file': bundle_path.name,
        'bundle_sha256': sha256(bundle_path),
        'scope': 'Local snapshot of q1/, q1_v2/, q2/, q3/, audit/, tests/, experiments/q1_v2/tests/, and requirements-baseline.txt.',
        'files': {p.relative_to(V2_ROOT).as_posix(): sha256(p) for p in sources},
    }


def _build_v2_acceptance_md(manifest, val03_metrics, q23_comp):
    r_c5 = next(r for r in val03_metrics if r['model'] == 'PlanC_C5__bag5' and r['space'] == 'ALL_03')
    r_b2 = next(r for r in val03_metrics if r['model'] == 'PlanB_B2__single' and r['space'] == 'ALL_03')
    r_v12 = next(r for r in val03_metrics if r['model'] == 'V1_2__hgb_gap_mix' and r['space'] == 'ALL_03')
    o04 = manifest['outputs']['04']
    o04b = manifest['outputs']['04_backup_b2']
    o07 = manifest['outputs']['07']
    o11 = manifest['outputs']['11']
    o08 = manifest['outputs']['08']
    o12 = manifest['outputs']['12']
    top_latio2n = o08['lowest_5'][0]

    return f"""# APMCM 2026 Problem D — V2 统一交付与验收说明 (`handoff/v2/`)

> **版本与归档声明**：本目录发布正式采用 `PlanC_C5__bag5` 的 V2 统一交付（Q1 `02`-only 模型 + Q2/Q3 `02+03` 联合重训模型 + 锁定外部元素属性表）。既有 V1.2 交付与档案（[handoff/v1/](../v1/)、[handoff/v1_2/](../v1_2/)、[handoff/manifest.json](../manifest.json) 及主分支 `apmcmdq1`）**完整保留未修改**。
>
> **物理筛选与求解声明**：
> 1. **`LaTiO2N`（ID `{top_latio2n['id']}`）为当前 V2 代理模型的首选候选**（`02+03` 重训在 `07/11/08/12` 全四池均预测 `V_hat = {float(top_latio2n['V_hat']):.6f}`，且与单点对照 `A1` 一致排第 1）；该化合物属于 `04` 未知盲区 `(La, Ti)` 组合，真实 DFT/实验物性尚待独立检验。
> 2. **Q2/Q3 的全部 Kaiwu SDK 1.4.3 求解与命中数据均来自本地模拟退火（`SimulatedAnnealingOptimizer`）**，SPQC 真机作业状态为 `NOT_SUBMITTED`。

---

## 一、核心模型与锁定外部元素属性

| 角色 | 模型与版本 | 训练划分 | 特征维度 | Binary SHA-256 |
| :--- | :--- | :---: | :---: | :--- |
| **Q1 正式主模型** | `PlanC_C5__bag5` (`{PRIMARY_MODEL_VERSION}`) | `02` (`11,256` 行) | `74`（含 `14` 列 `P01-P09`） | `{EXPECTED_PRIMARY_SHA256}` |
| **Q1 零外部属性备选** | `PlanB_B2__single` (`{BACKUP_MODEL_VERSION}`) | `02` (`11,256` 行) | `3`（纯 `(A,B,X)` 序数，缺表隔离通过） | `{EXPECTED_BACKUP_SHA256}` |
| **Q2/Q3 正式主模型** | `PlanC_C5__bag5` (`{Q23_MODEL_VERSION}`) | `02+03` (`15,225` 行) | `74`（含 `14` 列 `P01-P09`） | `{EXPECTED_Q23_SHA256}` |
| **外部元素属性表** | `V2_ELEMENT_PROPERTIES_CANDIDATE.csv` (`56 x 37`) | 静态锁定 | 含 `P05`/`P07` 付费墙核验边界与 `P08` 2017 勘误 | `{ELEMENT_TABLE_SHA256}` |

* **Q1 `03` 冻结验证对比（`ALL_03` 全集 `3,969` 行）**：`PlanC_C5__bag5` MAE **`{float(r_c5['mae']):.4f}`**、Low-V MAE **`{float(r_c5['low_V_mae']):.4f}`**、Spearman **`{float(r_c5['spearman']):.4f}`**、Screening **`{float(r_c5['screening_score']):.4f}`**；零外部属性备选 `PlanB_B2__single` MAE `{float(r_b2['mae']):.4f}`、Low-V MAE `{float(r_b2['low_V_mae']):.4f}`、Screening `{float(r_b2['screening_score']):.4f}`（V1.2 基线分别为 `{float(r_v12['mae']):.4f}`、`{float(r_v12['low_V_mae']):.4f}`、`{float(r_v12['screening_score']):.4f}`）。

---

## 二、统一交付文件与各池统计（`10` 列标准契约）

| 池 / 交付物 | 文件 | 行数 | 最低预测 `V_hat` | 最低候选（代理模型首选） | SHA-256 (前16位) |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **`04` Q1 主预测** | [q1_holdout_predictions.csv](q1_holdout_predictions.csv) | `{o04['rows']}` | `{o04['min_score']:.6f}` | `{o04['lowest_20_candidates'][0]['id']} {o04['lowest_20_candidates'][0]['formula']}` | `{o04['sha256'][:16]}...` |
| **`04` Q1 零外部备选** | [q1_holdout_predictions_b2_backup.csv](q1_holdout_predictions_b2_backup.csv) | `{o04b['rows']}` | `{o04b['min_score']:.6f}` | `{o04b['lowest_20_candidates'][0]['id']} {o04b['lowest_20_candidates'][0]['formula']}` | `{o04b['sha256'][:16]}...` |
| **`07` Q2 主池** | [q2_pool_predictions.csv](q2_pool_predictions.csv) | `{o07['rows']}` | `{o07['min_score']:.6f}` | `{o07['lowest_5'][0]['id']} {o07['lowest_5'][0]['formula']}` | `{o07['sha256'][:16]}...` |
| **`11` Q2 盲池** | [q2_blind_predictions.csv](q2_blind_predictions.csv) | `{o11['rows']}` | `{o11['min_score']:.6f}` | `{o11['lowest_5'][0]['id']} {o11['lowest_5'][0]['formula']}` | `{o11['sha256'][:16]}...` |
| **`08` Q3 主池** | [q3_pool_predictions.csv](q3_pool_predictions.csv) | `{o08['rows']}` | `{o08['min_score']:.6f}` | `{o08['lowest_5'][0]['id']} {o08['lowest_5'][0]['formula']}` | `{o08['sha256'][:16]}...` |
| **`12` Q3 盲池** | [q3_blind_predictions.csv](q3_blind_predictions.csv) | `{o12['rows']}` | `{o12['min_score']:.6f}` | `{o12['lowest_5'][0]['id']} {o12['lowest_5'][0]['formula']}` | `{o12['sha256'][:16]}...` |
| **`07+08+11+12` 汇总** | [candidate_predictions.csv](candidate_predictions.csv) | `{manifest['combined_output']['rows']}` | — | 四池汇总唯一键 `(pool, id)` | `{manifest['combined_output']['sha256'][:16]}...` |
| **源码快照与清单** | [v2_source.bundle](v2_source.bundle) · [manifest.json](manifest.json) | — | — | commit `{manifest['source_snapshot']['commit'][:12]}` | `{manifest['source_snapshot']['bundle_sha256'][:16]}...` |

> **关键质量复核结论**（来源：[candidate_pool_comparison.json](../../experiments/q1_v2/v2_09_q23_staging/candidate_pool_comparison.json)）：在纳入 `03` 联合训练后，`V2-08` 中曾出现的 `BaAlO2F`/`SrAlO2F`/`CaAlO2F` 宽带隙氟铝酸盐假阳性已彻底退居 `08` 池第 `7,886`/`8,027`/`7,921` 位；`C5` 与 `A1` 在四池 `Top-25` 重合度达 `23–25/25`，`07/11/12` `Top-50` 含 `Al+F` 数为 `0`。

---

## 三、下游正式实验与验收复核入口

1. **V2 统一独立审计**（核验全量 `04`/`07`/`11`/`08`/`12` 模型重放一致、`B2` 缺表隔离、`V1.2` 归档未被篡改及源码快照）：
   ```powershell
   C:\\Users\\diana\\Desktop\\APMCM_D_Q1\\apmcmdq1\\.venv-q1\\Scripts\\python.exe -B -m audit.v2_acceptance
   ```
2. **Q2/Q3 正式实验与独立审计**（使用 `handoff/v2/manifest.json` 在 Kaiwu SDK 本地模拟环境下运行与验收）：
   * Q2 正式实验报告：[experiments/q2/REPORT.md](../../experiments/q2/REPORT.md)
   * Q3 正式实验报告：[experiments/q3/REPORT.md](../../experiments/q3/REPORT.md)
   * `V1.2` 保留归档审计：`python -B -m audit.v12_acceptance`（`PASS`）
"""


def publish_v2(out_dir=V2_HANDOFF_DIR, overwrite=False):
    """Build atomic unified V2 release directory handoff/v2/ while preserving handoff/v1 & handoff/v1_2."""
    out_dir = Path(out_dir).resolve()
    if out_dir.exists():
        if not overwrite:
            raise FileExistsError(f'V2 handoff directory already exists: {out_dir}')
        shutil.rmtree(out_dir)

    c5_q1, b2_q1 = verify_frozen_models()
    q23_sha = sha256(Q23_MODEL_SRC)
    if q23_sha != EXPECTED_Q23_SHA256:
        raise ValueError(f'Q23 C5 model hash mismatch: {q23_sha} != {EXPECTED_Q23_SHA256}')
    q23_art = joblib.load(Q23_MODEL_SRC)
    if q23_art.train_splits != ['02', '03'] or q23_art.version != Q23_MODEL_VERSION:
        raise ValueError('Unexpected Q23 C5 artifact metadata')
    if q23_art.element_table_sha256 != ELEMENT_TABLE_SHA256:
        raise ValueError('Q23 C5 element_table_sha256 mismatch')

    rows_04, info_04 = official('04', labeled=False)
    pools_raw, pools_info = {}, {}
    for code in ('07', '08', '11', '12'):
        pools_raw[code], pools_info[code] = official(code, labeled=False)
    union_unique = checked_union(pools_raw.values())
    union_comp = composition(list(union_unique.values()))

    val03_csv = V2_EXP_DIR / 'v2_08_validation' / 'model_comparison_03.csv'
    with val03_csv.open(encoding='utf-8', newline='') as handle:
        val03_rows = list(csv.DictReader(handle))
    q23_comp = json.loads((Q23_STAGING_DIR / 'candidate_pool_comparison.json').read_text(encoding='utf-8'))

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir.parent, prefix='.v2-handoff-') as tmp:
        stage = Path(tmp) / 'v2'
        stage.mkdir()
        (stage / 'models').mkdir()
        (stage / 'provenance').mkdir()

        shutil.copyfile(c5_q1['src'], stage / 'models' / 'q1_v2_final.joblib')
        shutil.copyfile(b2_q1['src'], stage / 'models' / 'q1_v2_backup_b2.joblib')
        shutil.copyfile(Q23_MODEL_SRC, stage / 'models' / 'q23_v2_final.joblib')
        el_copy = stage / 'provenance' / ELEMENT_TABLE_PATH.name
        shutil.copyfile(ELEMENT_TABLE_PATH, el_copy)
        write_json(stage / 'provenance' / 'element_provenance.json', element_provenance_record())

        # Score 04 primary & backup identically to handoff/q1_v2/
        c5_04_rows, c5_04_details, c5_04_summary = score_04_blind(
            c5_q1['artifact'], rows_04, PRIMARY_MODEL_VERSION, isolate_external=False, element_table_path=el_copy
        )
        b2_04_rows, b2_04_details, b2_04_summary = score_04_blind(
            b2_q1['artifact'], rows_04, BACKUP_MODEL_VERSION, isolate_external=True
        )
        write_table(stage / 'q1_holdout_predictions.csv', c5_04_rows)
        write_table(stage / 'q1_holdout_predictions_b2_backup.csv', b2_04_rows)
        write_table(stage / 'q1_holdout_details_c5.csv', c5_04_details)
        write_table(stage / 'q1_holdout_details_b2_backup.csv', b2_04_details)

        # Verify byte-parity with formal handoff/q1_v2/
        for fname in ('q1_holdout_predictions.csv', 'q1_holdout_predictions_b2_backup.csv'):
            if sha256(stage / fname) != sha256(Q1_V2_HANDOFF_DIR / fname):
                raise ValueError(f'04 prediction drift vs handoff/q1_v2 for {fname}')

        # Score Q2/Q3 union using Q23 C5 (02+03)
        t0 = perf_counter()
        with threadpool_limits(limits=1):
            u_pred, u_raw, u_parts = q23_art.predict_details(union_comp, element_table_path=el_copy)
        union_pred_sec = round(perf_counter() - t0, 4)
        if not np.isfinite(u_pred).all() or (u_pred < 0.0).any() or not np.isfinite(u_raw).all():
            raise ValueError('Invalid non-finite or negative Q23 V2 scores')

        by_id_pred = dict(zip(union_unique, u_pred))
        by_id_raw = dict(zip(union_unique, u_raw))
        by_id_parts = {k: dict(zip(union_unique, u_parts[k])) for k in ('positive', 'gap_positive', 'e_form', 'vbm', 'cbm')}

        combined = []
        outputs_meta = {
            '04': {
                'file': 'q1_holdout_predictions.csv',
                'sha256': sha256(stage / 'q1_holdout_predictions.csv'),
                'details_file': 'q1_holdout_details_c5.csv',
                **c5_04_summary,
            },
            '04_backup_b2': {
                'file': 'q1_holdout_predictions_b2_backup.csv',
                'sha256': sha256(stage / 'q1_holdout_predictions_b2_backup.csv'),
                'details_file': 'q1_holdout_details_b2_backup.csv',
                'verified_missing_element_table_runtime': True,
                **b2_04_summary,
            },
        }
        staged_c5_dir = Q23_STAGING_DIR / 'handoff_staging_c5'
        for code, fname in POOL_FILES.items():
            source_rows = pools_raw[code]
            scored = [{
                **{k: r[k] for k in COMPOSITION},
                'V_hat': format(float(by_id_pred[r['id']]), '.17g'),
                'pool': code,
                'model_version': Q23_MODEL_VERSION,
                'source_pool': code,
            } for r in source_rows]
            write_table(stage / fname, scored)
            if (staged_c5_dir / fname).is_file() and sha256(stage / fname) != sha256(staged_c5_dir / fname):
                raise ValueError(f'Pool {code} prediction drift vs accepted staging table {fname}')
            combined.extend(scored)
            ordered = sorted(scored, key=lambda row: (float(row['V_hat']), int(row['id'])))
            vals = [float(row['V_hat']) for row in ordered]
            outputs_meta[code] = {
                'file': fname,
                'sha256': sha256(stage / fname),
                'rows': len(source_rows),
                'min_score': vals[0],
                'max_score': vals[-1],
                'first_to_second_gap': vals[1] - vals[0],
                'tied_minima': vals.count(vals[0]),
                'top25_boundary_ties': vals.count(vals[24]),
                'top50_boundary_ties': vals.count(vals[49]),
                'raw_negative_count': sum(float(by_id_raw[r['id']]) < 0.0 for r in source_rows),
                'lowest_5': [{k: row[k] for k in ('id', 'formula', 'A', 'B', 'X', 'V_hat')} for row in ordered[:5]],
            }

        if len(combined) != len({(r['pool'], r['id']) for r in combined}):
            raise ValueError('Duplicate (pool, id) in combined V2 candidate_predictions.csv')
        write_table(stage / 'candidate_predictions.csv', combined)

        detail_rows = [{
            **{k: r[k] for k in COMPOSITION},
            'model_version': Q23_MODEL_VERSION,
            'V_hat': format(float(by_id_pred[rid]), '.17g'),
            'V_hat_raw': format(float(by_id_raw[rid]), '.17g'),
            'pred_positive': format(float(by_id_parts['positive'][rid]), '.17g'),
            'pred_gap_positive': format(float(by_id_parts['gap_positive'][rid]), '.17g'),
            'pred_e_form': format(float(by_id_parts['e_form'][rid]), '.17g'),
            'pred_vbm': format(float(by_id_parts['vbm'][rid]), '.17g'),
            'pred_cbm': format(float(by_id_parts['cbm'][rid]), '.17g'),
        } for rid, r in union_unique.items()]
        write_table(stage / 'q23_submodel_details_union.csv', detail_rows)

        bundle_info = _create_v2_source_bundle(stage / 'v2_source.bundle')
        manifest = {
            'handoff_version': 'v2',
            'export_root': 'handoff/v2',
            'formula': '2026 APMCM Problem D, five squared hinge penalties, scale 0.5 eV',
            'feature_order': FEATURES,
            'selected_spec': {
                'primary': 'PlanC_C5__bag5 (F2-C P01-P09 + D4_p09_val, 74 features, 5 seeds max_features=0.85)',
                'q1_zero_external_backup': 'PlanB_B2__single (ordinal A/B/X, 3 features, seed=42)',
            },
            'primary_pools': {'Q2': '07', 'Q3': '08'},
            'blind_alternatives': {'Q2': '11', 'Q3': '12'},
            'inputs': {
                '02': c5_q1['artifact'].train_manifest,
                '03': q23_art.train_manifest['03'],
                '04': info_04,
                **pools_info,
            },
            'score_columns': Q1_V2_FIELDS,
            'pool_alias': 'pool and source_pool are equal. String pool code retains leading zero.',
            'models': {
                'models/q1_v2_final.joblib': c5_q1['sha256'],
                'models/q1_v2_backup_b2.joblib': b2_q1['sha256'],
                'models/q23_v2_final.joblib': q23_sha,
            },
            'model_training': {
                PRIMARY_MODEL_VERSION: {
                    'version': PRIMARY_MODEL_VERSION,
                    'underlying_artifact_version': c5_q1['artifact'].version,
                    'name': c5_q1['artifact'].name,
                    'route': 'Plan C',
                    'train_splits': ['02'],
                    'features': list(c5_q1['artifact'].feature_names),
                    'timings': c5_q1['artifact'].timings,
                    'element_table_sha256': ELEMENT_TABLE_SHA256,
                },
                BACKUP_MODEL_VERSION: {
                    'version': BACKUP_MODEL_VERSION,
                    'underlying_artifact_version': b2_q1['artifact'].version,
                    'name': b2_q1['artifact'].name,
                    'route': 'Plan B',
                    'train_splits': ['02'],
                    'features': list(b2_q1['artifact'].feature_names),
                    'timings': b2_q1['artifact'].timings,
                    'element_table_sha256': None,
                },
                Q23_MODEL_VERSION: {
                    'version': Q23_MODEL_VERSION,
                    'name': q23_art.name,
                    'route': 'Plan C',
                    'train_splits': ['02', '03'],
                    'joint_rows': q23_art.train_manifest['joint_rows'],
                    'features': list(q23_art.feature_names),
                    'timings': q23_art.timings,
                    'element_table_sha256': ELEMENT_TABLE_SHA256,
                    'union_predict_seconds': union_pred_sec,
                },
            },
            'provenance_files': {
                'element_table_copy': f'provenance/{ELEMENT_TABLE_PATH.name}',
                'element_table_sha256': ELEMENT_TABLE_SHA256,
                'element_provenance_json': 'provenance/element_provenance.json',
                'v2_08_validation_dir': 'experiments/q1_v2/v2_08_validation',
                'v2_09_staging_acceptance': 'experiments/q1_v2/v2_09_q23_staging/V2_09_Q23_STAGING_ACCEPTANCE.md',
            },
            'outputs': outputs_meta,
            'combined_output': {
                'file': 'candidate_predictions.csv',
                'rows': len(combined),
                'sha256': sha256(stage / 'candidate_predictions.csv'),
            },
            'q23_submodel_details': {
                'file': 'q23_submodel_details_union.csv',
                'rows': len(detail_rows),
                'sha256': sha256(stage / 'q23_submodel_details_union.csv'),
            },
            'v12_archive_preserved': {
                'handoff_v1_manifest_sha256': sha256(V2_ROOT / 'handoff' / 'v1' / 'manifest.json'),
                'handoff_v1_2_manifest_sha256': sha256(V2_ROOT / 'handoff' / 'v1_2' / 'manifest.json'),
                'top_level_v12_manifest_sha256': sha256(V2_ROOT / 'handoff' / 'manifest.json'),
            },
            'notes': {
                'proxy_top_candidate_caveat': 'LaTiO2N (ID 13153) is the C5 (02+03) proxy model top-ranked candidate; its true physical properties on 04 require independent verification.',
                'kaiwu_simulation_disclosure': 'All Kaiwu SDK solver runs in experiments/q2 and experiments/q3 use local simulated annealing; SPQC real-machine jobs remain NOT_SUBMITTED.',
            },
            'source_snapshot': bundle_info,
            'python': platform.python_version(),
            'packages': {name: version(name) for name in ('numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl')},
            'artifacts_sha256': {},
        }
        (stage / 'ACCEPTANCE.md').write_text(_build_v2_acceptance_md(manifest, val03_rows, q23_comp), encoding='utf-8')
        manifest['artifacts_sha256'] = {
            p.relative_to(stage).as_posix(): sha256(p)
            for p in sorted(stage.rglob('*'))
            if p.is_file()
        }
        write_json(stage / 'manifest.json', manifest)
        all_hashes = {
            p.relative_to(stage).as_posix(): sha256(p)
            for p in sorted(stage.rglob('*'))
            if p.is_file()
        }
        write_json(stage / 'output_hashes.json', all_hashes)
        stage.rename(out_dir)

    print(
        f'Published unified V2 handoff to {out_dir}. '
        f'04 min={outputs_meta["04"]["min_score"]:.6f}, '
        f'07/08/11/12 top={outputs_meta["08"]["lowest_5"][0]["id"]} {outputs_meta["08"]["lowest_5"][0]["formula"]} '
        f'({outputs_meta["08"]["min_score"]:.6f}).',
        flush=True,
    )
    return out_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=V2_HANDOFF_DIR)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    publish_v2(out_dir=args.out_dir, overwrite=args.overwrite)


if __name__ == '__main__':
    main()
