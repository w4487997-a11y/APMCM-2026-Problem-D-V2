# APMCM 2026 Problem D — V2 统一交付与验收说明 (`handoff/v2/`)

> **版本与归档声明**：本目录发布正式采用 `PlanC_C5__bag5` 的 V2 统一交付（Q1 `02`-only 模型 + Q2/Q3 `02+03` 联合重训模型 + 锁定外部元素属性表）。既有 V1.2 交付与档案（[handoff/v1/](../v1/)、[handoff/v1_2/](../v1_2/)、[handoff/manifest.json](../manifest.json) 及主分支 `apmcmdq1`）**完整保留未修改**。
>
> **物理筛选与求解声明**：
> 1. **`LaTiO2N`（ID `13153`）为当前 V2 代理模型的首选候选**（`02+03` 重训在 `07/11/08/12` 全四池均预测 `V_hat = 0.009086`，且与单点对照 `A1` 一致排第 1）；该化合物属于 `04` 未知盲区 `(La, Ti)` 组合，真实 DFT/实验物性尚待独立检验。
> 2. **本地模拟退火与 SPQC 真机实测分列说明**：`experiments/q2` 与 `experiments/q3` 保留完整 Kaiwu SDK 1.4.3 本地模拟退火基准；同时已将冻结 `int8` 矩阵实际提交 Kaiwu SPQC（`TaskMode.OPTIMIZATION`，均已 `COMPLETED` 返回 `10` 样本）：**Q2 `07` 主池与 `11` 盲池均在真机首样本（`idx=0`）命中 `13153 LaTiO2N`**（`1/10` 合法并命中，`E = -10,510` / `-11,238`），**Q3 `08` 主池（及复用同任务样本解码的 `12` 盲池）真机 `0/10` 合法与 `0` 命中**（最低能量 `-14,306` 落在已知非法近最优能级）。

---

## 一、核心模型与锁定外部元素属性

| 角色 | 模型与版本 | 训练划分 | 特征维度 | Binary SHA-256 |
| :--- | :--- | :---: | :---: | :--- |
| **Q1 正式主模型** | `PlanC_C5__bag5` (`q1_v2_planc_c5_bag5`) | `02` (`11,256` 行) | `74`（含 `14` 列 `P01-P09`） | `0d9fdcbf4b7148be9d23f10fbe5b3934ef1f1753a8f9613aae11f17df2b0a3c7` |
| **Q1 零外部属性备选** | `PlanB_B2__single` (`q1_v2_planb_b2_single`) | `02` (`11,256` 行) | `3`（纯 `(A,B,X)` 序数，缺表隔离通过） | `12b9e2f04bcd51fb0f94796a3f433e1734dcd58da4a25486581918d5bab2cd7b` |
| **Q2/Q3 正式主模型** | `PlanC_C5__bag5` (`q23_v2_planc_c5_bag5`) | `02+03` (`15,225` 行) | `74`（含 `14` 列 `P01-P09`） | `c7c64f1657d5e4afd0566929e355665cf5593cabc372dc4750908b6e5d559c60` |
| **外部元素属性表** | `V2_ELEMENT_PROPERTIES_CANDIDATE.csv` (`56 x 37`) | 静态锁定 | 含 `P05`/`P07` 付费墙核验边界与 `P08` 2017 勘误 | `94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84` |

* **Q1 `03` 冻结验证对比（`ALL_03` 全集 `3,969` 行）**：`PlanC_C5__bag5` MAE **`2.0724`**、Low-V MAE **`3.2794`**、Spearman **`0.9525`**、Screening **`0.6600`**；零外部属性备选 `PlanB_B2__single` MAE `2.3061`、Low-V MAE `7.4837`、Screening `0.4600`（V1.2 基线分别为 `2.4715`、`8.2654`、`0.3600`）。

---

## 二、统一交付文件与各池统计（`10` 列标准契约）

| 池 / 交付物 | 文件 | 行数 | 最低预测 `V_hat` | 最低候选（代理模型首选） | SHA-256 (前16位) |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **`04` Q1 主预测** | [q1_holdout_predictions.csv](q1_holdout_predictions.csv) | `3703` | `0.009173` | `13153 LaTiO2N` | `bf005d9475c15c5b...` |
| **`04` Q1 零外部备选** | [q1_holdout_predictions_b2_backup.csv](q1_holdout_predictions_b2_backup.csv) | `3703` | `0.543875` | `8470 KZrO2F` | `df75b543dd9b7008...` |
| **`07` Q2 主池** | [q2_pool_predictions.csv](q2_pool_predictions.csv) | `2704` | `0.009086` | `13153 LaTiO2N` | `8421fe03ec8461ae...` |
| **`11` Q2 盲池** | [q2_blind_predictions.csv](q2_blind_predictions.csv) | `529` | `0.009086` | `13153 LaTiO2N` | `8c9bfd622e441a02...` |
| **`08` Q3 主池** | [q3_pool_predictions.csv](q3_pool_predictions.csv) | `8112` | `0.009086` | `13153 LaTiO2N` | `e59dc03bcab93f33...` |
| **`12` Q3 盲池** | [q3_blind_predictions.csv](q3_blind_predictions.csv) | `1587` | `0.009086` | `13153 LaTiO2N` | `291570efc7b2c9d9...` |
| **`07+08+11+12` 汇总** | [candidate_predictions.csv](candidate_predictions.csv) | `12932` | — | 四池汇总唯一键 `(pool, id)` | `be5d3a4f5966c29f...` |
| **源码快照与清单** | [v2_source.bundle](v2_source.bundle) · [manifest.json](manifest.json) | — | — | commit `5e07a00b998c` | `da4cff8f1a69c2f3...` |

> **关键质量复核结论**（来源：[candidate_pool_comparison.json](../../experiments/q1_v2/v2_09_q23_staging/candidate_pool_comparison.json)）：在纳入 `03` 联合训练后，`V2-08` 中曾出现的 `BaAlO2F`/`SrAlO2F`/`CaAlO2F` 宽带隙氟铝酸盐假阳性已彻底退居 `08` 池第 `7,886`/`8,027`/`7,921` 位；`C5` 与 `A1` 在四池 `Top-25` 重合度达 `23–25/25`，`07/11/12` `Top-50` 含 `Al+F` 数为 `0`。

---

## 三、下游正式实验与验收复核入口

1. **V2 统一独立审计**（核验全量 `04`/`07`/`11`/`08`/`12` 模型重放一致、`B2` 缺表隔离、`V1.2` 归档未被篡改及源码快照）：
   ```powershell
   C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B -m audit.v2_acceptance
   ```
2. **Q2/Q3 正式实验与独立审计**（使用 `handoff/v2/manifest.json`，含 Kaiwu SDK 本地模拟基准与 SPQC 真机实测验收）：
   * Q2 正式实验报告（本地模拟 + SPQC `07/11` 双命中）：[experiments/q2/REPORT.md](../../experiments/q2/REPORT.md)
   * Q3 正式实验报告（本地模拟 + SPQC `08/12` 未命中实测）：[experiments/q3/REPORT.md](../../experiments/q3/REPORT.md)
   * 完整机审汇总（`--check-q23`）：[audit/v2_acceptance.json](../../audit/v2_acceptance.json)
   * `V1.2` 保留归档审计：`python -B -m audit.v12_acceptance`（`PASS`）
