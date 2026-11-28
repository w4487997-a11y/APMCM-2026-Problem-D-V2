# Q1 V2 正式交付与验收说明

* **交付版本**：`q1_v2`（仅基于 `02_castelli_train.csv` 训练，未触碰 `main` 分支 `V1.2` 及下游 `Q2/Q3` 现有交付）
* **正式首选模型**：`PlanC_C5__bag5` (`q1_v2_planc_c5_bag5` / 原冻结 `v2_08_planc_c5_bag5`)
* **零外部属性备选**：`PlanB_B2__single` (`q1_v2_planb_b2_single` / 原冻结 `v2_08_planb_b2_single`)
* **源冻结依据**：[V2_08_DECISION_MEMO.md](../../experiments/q1_v2/v2_08_validation/V2_08_DECISION_MEMO.md)

## 一、核心交付清单与校验基准

| 交付文件 | 说明 | SHA-256 (前16位) |
| :--- | :--- | :--- |
| [q1_holdout_predictions.csv](q1_holdout_predictions.csv) | 正式首选 `PlanC_C5__bag5` 对 `04` 盲测集全部 `3,703` 行预测（V1.2 兼容 10 列） | `bf005d9475c15c5b...` |
| [q1_holdout_predictions_b2_backup.csv](q1_holdout_predictions_b2_backup.csv) | 备选 `PlanB_B2__single`（零外部属性）对 `04` 的 `3,703` 行预测 | `df75b543dd9b7008...` |
| [q1_holdout_details_c5.csv](q1_holdout_details_c5.csv) | `04` 首选预测四物性分头及门控概率明细（供复核 `Top-K` 物理合理性） | `9e4ed6fdbd7e571a...` |
| [q1_holdout_details_b2_backup.csv](q1_holdout_details_b2_backup.csv) | `04` 备选 `B2` 四物性分头明细 | `bb1249ecd212814f...` |
| [models/q1_v2_final.joblib](models/q1_v2_final.joblib) | 冻结 `02`-only `PlanC_C5__bag5` 模型二进制 | `0d9fdcbf4b7148be...` |
| [models/q1_v2_backup_b2.joblib](models/q1_v2_backup_b2.joblib) | 冻结 `02`-only `PlanB_B2__single` 独立模型二进制 | `12b9e2f04bcd51fb...` |
| [provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv](provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv) | 56 元素 × 37 列候选属性表（与 `independent_audit` 逐字节一致） | `94111a035aef0e17...` |
| [provenance/element_provenance.json](provenance/element_provenance.json) | `C5` 实际入模 `14` 列、来源与 `P05/P07` 付费墙边界说明 | `77f6d3c5876cc455...` |
| [q1_v2_source.bundle](q1_v2_source.bundle) | 离线源码快照（commit `3292315be0d1`） | `54fe4bb20d59788a...` |

## 二、`03` 冻结单次验证基准对比（`3,969` 行，567 未知 `(A,B)` 对）

| 模型 | 外部属性 | `ALL_03 MAE` | `Low-V MAE` | `Spearman` | `Screening Score` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `V1_2__hgb_gap_mix` | `0` 列 | `2.4715` | `8.2654` | `0.9383` | `0.3600` |
| `PlanB_B2__single`（备选） | `0` 列（缺表隔离通过） | `2.3061` | `7.4837` | `0.9432` | `0.4600` |
| **`PlanC_C5__bag5`（首选）** | **`14` 列 (`P01-P09`)** | **`2.0724`** | **`3.2794`** | **`0.9525`** | **`0.6600`** |

## 三、`04_castelli_test_holdout.csv` 盲测统计与风险提示

* **行序与字段**：严格保留官方 `04` 原始 `3,703` 行顺序与前 `6` 列，`V_hat >= 0`、`raw_negative_count = 0`、无非有限值；`pool = source_pool = "04"`。
* **首选 `PlanC_C5__bag5`**：`V_hat` 范围 `[0.009173, 93.036625]`，中位数 `21.7504`，`V_hat < 5` 共 `83` 个，`Top-25/50` 边界并列数均为 `1/1`。
  * 最低预测 Top-5：`13153 LaTiO2N` (0.0092, p+=0.999), `8090 BaTaO2N` (0.0214, p+=0.997), `12035 SrSnO3` (0.0235, p+=0.997), `4936 KNbO3` (0.0249, p+=0.997), `2269 SrTaO2N` (0.0273, p+=0.997)
* **备选 `PlanB_B2__single`**（在模拟缺失外部元素表环境下独立推理）：`V_hat` 范围 `[0.543875, 93.216211]`，`V_hat < 5` 共 `41` 个。
  * 最低预测 Top-5：`8470 KZrO2F` (0.5439), `5323 BaSnO3` (0.5573), `13685 CaAlO2F` (0.7332), `4786 NaZrO2F` (1.0413), `268 CaSnO3` (1.0597)
* **跨模型排序一致性（`04` 全量 3,703 行）**：`C5 vs B2` Spearman `0.989283`（`Top-25` 重合 `8/25`、`Top-50` `32/50`）；`C5 vs V1.2` Spearman `0.985295`（`Top-25` `11/25`）。
* **氟铝酸盐与单点选材风险边界**：`C5` 在 `04` `Top-50` 中含 `Al+F` 体系数量为 `1`（具体见 `holdout_04_comparison.json`）；结合 `03` 上 `BaAlFO2` (`true_V=46.24`) 的前例，正式报告与筛选推荐取 `Top-K` 候选池并结合 `q1_holdout_details_c5.csv` 核查 `pred_gap_positive` 与 `pred_e_form`。

## 四、独立复核入口与审签栏

```powershell
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B -m q1_v2.audit_q1_v2
```

| 复核项 | 状态 | 复核人、日期与记录 |
| :--- | :---: | :--- |
| `V2-08` 02-only 冻结权重与 `04` 全量重放一致性 | PASS（程序核验） | 见 `q1_v2_acceptance.json` |
| `B2` 零外部属性表缺表隔离重放一致性 | PASS（程序核验） | 见 `q1_v2_acceptance.json` |
| 赛规最终外部元素表口头/书面合规签字 | PENDING（团队确认） | 待参赛团队登记 |
