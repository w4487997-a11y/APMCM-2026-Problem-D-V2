# 2026 APMCM D 题队内协作仓库（V2 正式版）

团队已正式切换至 **Q1/Q2/Q3 V2 统一交付（`PlanC_C5__bag5` + 锁定 56 元素属性表）**，交付入口为 [handoff/v2/manifest.json](handoff/v2/manifest.json) 与 [handoff/v2/ACCEPTANCE.md](handoff/v2/ACCEPTANCE.md)。既有 **V1.2 档案**（[handoff/v1/](handoff/v1/)、[handoff/v1_2/](handoff/v1_2/)、[handoff/manifest.json](handoff/manifest.json) 及 `apmcmdq1` 主分支）完整保留未修改。

> **代理首选与求解披露**。`LaTiO2N`（ID `13153`）为 V2 代理模型的首选候选，真实物性尚待验证。Q2 的 `07`、`11` 各命中 1/10。Q3 首轮真机 0/10 合法。补充真机任务返回 10 个样本，`08` 有 7 个合法样本，`12` 复用同批回传后有 4 个合法样本，两池均命中 ID `13153` 一次。 [论文补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) · [复核资料包](handoff/v2_q3_hardware_supplement.zip)

## 核心模型与交付入口

* **Q1 正式主模型**：`PlanC_C5__bag5`（`02` 拟合，`74` 特征，`03` MAE `2.0724`、Low-V MAE `3.2794`、Screening `0.6600`），附零外部属性备选 `PlanB_B2__single`（`03` MAE `2.3061`、Screening `0.4600`，缺表独立运行）。
* **Q2/Q3 正式主模型**：`q23_v2_planc_c5_bag5`（`02+03` 15,225 行联合重训），对 `07`、`11`、`08`、`12` 合计 `12,932` 条候选输出统一 `10` 列契约表，并在 Kaiwu SDK 1.4.3 完成精确 QUBO、保最优 `int8` 量化、本地 30/120 轮模拟退火及 SPQC 真机实测验证。[Q2 正式报告](experiments/q2/REPORT.md) · [Q3 正式报告](experiments/q3/REPORT.md)

| 用途 | 路径 |
| :--- | :--- |
| **V2 统一清单与验收** | [V2 统一清单](handoff/v2/manifest.json) · [V2 验收说明](handoff/v2/ACCEPTANCE.md) · [V2 机审记录](audit/v2_acceptance.json) |
| **V2 盲测 `04` 预测** | [04 主预测 (C5)](handoff/v2/q1_holdout_predictions.csv) · [04 零外部备选 (B2)](handoff/v2/q1_holdout_predictions_b2_backup.csv) |
| **V2 四池预测 (`12,932` 行)** | [汇总表](handoff/v2/candidate_predictions.csv) · [07 主池](handoff/v2/q2_pool_predictions.csv) · [08 主池](handoff/v2/q3_pool_predictions.csv) · [11 盲池](handoff/v2/q2_blind_predictions.csv) · [12 盲池](handoff/v2/q3_blind_predictions.csv) |
| **V2 模型与溯源快照** | [Q1 主模型](handoff/v2/models/q1_v2_final.joblib) · [Q1 备选 B2](handoff/v2/models/q1_v2_backup_b2.joblib) · [Q2/Q3 主模型](handoff/v2/models/q23_v2_final.joblib) · [V2 源码快照](handoff/v2/v2_source.bundle) · [元素属性表](handoff/v2/provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv) |
| **Q2 / Q3 正式实验** | [Q2 实验报告](experiments/q2/REPORT.md) · [Q3 实验报告](experiments/q3/REPORT.md) · [V2-08 验证备忘](experiments/q1_v2/v2_08_validation/V2_08_DECISION_MEMO.md) · [V2-09 阶段验收](experiments/q1_v2/v2_09_q23_staging/V2_09_Q23_STAGING_ACCEPTANCE.md) |
| **V1.2 保留归档** | [V1.2 清单](handoff/manifest.json) · [V1.2 验收](handoff/v1_2/ACCEPTANCE.md) · [V1.2 预测目录](handoff/v1_2/) |

## 独立复现与核验命令

```powershell
# 1. Q1 + V2 统一全量重放、缺表隔离、V1.2 非干扰及单测
$q1Python = '..\apmcmdq1\.venv-q1\Scripts\python.exe'
& $q1Python -B -m unittest discover -s tests -v
& $q1Python -B -m unittest discover -s experiments/q1_v2/tests -v
& $q1Python -B -m audit.v12_acceptance --out .local/v12_acceptance.json
& $q1Python -B -m audit.v2_acceptance

# 2. Q2 / Q3 Kaiwu SDK 验收（含 sdk_int8_preflight）
$kwPython = 'C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS = '1'; $env:OMP_NUM_THREADS = '1'
& $kwPython -B -m q2.audit experiments/q2/pool_07 experiments/q2/pool_11 --write-summary experiments/q2/independent_audit.json
& $kwPython -B -m q3.compare
```
