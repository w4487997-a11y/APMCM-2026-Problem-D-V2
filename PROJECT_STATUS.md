# D 题研究与交付总进度（V2 正式版 + V1.2 保留归档）

**Q3 后续真机实测（2026-11-28）**。SPQC-550 任务 `apmcm_q3_gap16_b6` 对联合 208 变量模型返回 10 个样本，主池 `08` 有 7 个合法样本并命中唯一代理最优 `LaTiO2N`（ID `13153`）1 次。盲池 `12` 复用同批样本，有 4 个合法样本并命中 1 次。新结果及首轮失败的对照见 [论文补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) 和 [独立复核](experiments/q3/hardware_followup/independent_verification.json)。下方表中零命中描述首次真机任务。

更新于 2026-11-28 北京时间。团队已确认 Q1 与 Q2/Q3 均正式切换至 **`PlanC_C5__bag5` (`C5`, `P01-P09`) + 锁定外部元素属性表**，并发布统一交付目录 [handoff/v2/](handoff/v2/)；**既有 `V1.2` 归档（[handoff/v1/](handoff/v1/)、[handoff/v1_2/](handoff/v1_2/)、[handoff/manifest.json](handoff/manifest.json) 及 `apmcmdq1` 主分支）完整保留未修改**。

> **关键披露**：
> - **`LaTiO2N`（ID `13153`）是当前 V2 代理模型（`C5` 及对照 `A1`）在各池的一致首选**（`04` `02`-only `0.009173`；`07/11/08/12` `02+03` `0.009086`），但该材料位于无公开标签盲区 `04`，真实物理性质尚待独立验证。
> - **Q2 与 Q3 分别列报本地模拟退火与 SPQC 真机结果**：本地 SA `certified_int8` 在四池均命中 `13153`；SPQC 真机 `TaskMode.OPTIMIZATION`（每任务返回 10 样本）在 **Q2 `07`/`11` 均 `1/10` 命中 `13153 LaTiO2N`**（`E=-10,510` / `-11,238`）；在 **Q3 首轮基线 `apmcm_d_v2_q3_08`（`08` 及共享解码 `12`）为 `0/10` 合法 / `0` 命中**（最低能量 `-14,306` 落在已知非法能级），在 **Q3 改进矩阵补充任务 `apmcm_q3_gap16_b6`（SPQC-550，`a1_b6_g-3_u-1_b0_x2`）上 `08` 主池达 `7/10` 合法且命中 `13153` 1 次（`E=-17,796`）、`12` 盲池达 `4/10` 合法且命中 `13153` 1 次**。[论文补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) · [复核资料包](handoff/v2_q3_hardware_supplement.zip)

---

## 一、V2 正式交付与验收总览

| 模块 | 模型配置与训练数据 | 核心指标 / 结果 | 交付与验收证据 |
| :--- | :--- | :--- | :--- |
| **Q1 正式主模型** | `PlanC_C5__bag5` (`02` 11,256 行, 74 特征 / 14 元素列) | `03` 冻结验证 MAE `2.0724`, Low-V MAE `3.2794`, Spearman `0.9525`, Screening `0.6600`; `04` 3,703 行全量重放差 `0.0` | [handoff/v2/](handoff/v2/) · [q1_v2 独立交付](handoff/q1_v2/) · [V2-08 验证](experiments/q1_v2/v2_08_validation/V2_08_DECISION_MEMO.md) |
| **Q1 零外部备选** | `PlanB_B2__single` (`02` 11,256 行, 3 维 `(A,B,X)` 序数) | `03` MAE `2.3061`, Screening `0.4600`; 在**模拟缺失外部元素表**下完成 `04` 推理（重放差 `0.0`） | [04 备选预测](handoff/v2/q1_holdout_predictions_b2_backup.csv) |
| **Q2 正式实验** | `q23_v2_planc_c5_bag5` (`02+03` 15,225 行) | `07` (2,704) 与 `11` (529) 一致以 `LaTiO2N (ID 13153, V_hat=0.009086)` 为代理首选；本地 SA `certified_int8` 命中 `1/30`、`5/30`；**SPQC 真机 `07`/`11` 均 `1/10` 命中 `13153`** | [Q2 正式报告](experiments/q2/REPORT.md) · [Q2 独立验收](experiments/q2/independent_audit.json) |
| **Q3 正式实验** | `q23_v2_planc_c5_bag5` (`02+03` 15,225 行) | `08` (8,112) 与 `12` (1,587) 一致以 `LaTiO2N (ID 13153)` 为代理首选，彻底清除 `V2-08` 氟铝酸盐假阳性；本地 SA `08` 命中 `1/30`、`12` 命中 `1/30`（120 轮 `2/120`）；首轮 SPQC `08`/`12` 为 `0/10` 合法/`0` 命中，补充 SPQC 任务 `apmcm_q3_gap16_b6` 于 `08` 达 **`7/10` 合法/`1` 命中**、`12` 达 **`4/10` 合法/`1` 命中** | [Q3 正式报告](experiments/q3/REPORT.md) · [Q3 补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) · [Q3 独立验收](experiments/q3/independent_audit.json) |
| **统一验收与归档** | `handoff/v2/` + `handoff/v1_2/` 并存 | `audit.v2_acceptance --check-q23` `PASS`；`audit.v12_acceptance` `PASS`（V1.2 未受任何改动） | [V2 验收说明](handoff/v2/ACCEPTANCE.md) · [V2 机审报告](audit/v2_acceptance.json) |

---

## 二、保留的 `V1.2` 基线与历史档案

* **V1.2 原始基线**：基于纯 `(A,B,X)` 的 `hgb_gap_mix`（`03` MAE `2.4715`、Low-V MAE `8.2654`、Screening `0.3600`）及其 `04`、四池预测与源码包完整留在 `handoff/v1/`、`handoff/v1_2/` 与 `handoff/manifest.json`，可通过 `python -B -m audit.v12_acceptance` 随时独立复验。[V1.2 验收](handoff/v1_2/ACCEPTANCE.md) · [V1.2 补证](experiments/q1_v12/REPORT.md)
* **前期阶段一至六记录**：第一阶段公式复算（15,225 行、0 严格达标行）、第二阶段基线、第三至六阶段 `V1` 消融及同预算随机对照均保持只读归档。[阶段一报告](audit/phase1/REPORT.md) · [研究报告](experiments/q1_ablation_v1/REPORT.md)
