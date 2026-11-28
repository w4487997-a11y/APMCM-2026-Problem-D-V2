# D 题研究与交付总进度（V2 正式版 + V2.1 专项优化分支 + V1.2 归档）

**V2.1 专项优化与交付整理（2026-11-28 北京时间）**。已在独立实验分支 `feat/v2.1-targeted-optimization`（标签 `v2.1.0`）完成 Q1 Top-1 宽带隙假阳性诊断与共形校准（Track 1）、`2×2×2` 受控特征-集成析因分解（Track 2）及 Q3 多级/无先验量子编码稳定性研究与 209-spin SPQC 提交前预检（Track 3）。经严格 `02` 训练评估与 `03` 事后检验，V2.1 未替换 `main`（`v2.0.0`, `6e05421`）上的 V2 正式冻结模型与真机实测交付，而作为方法学归因、不确定性门控与硬件前瞻包归档。总览见 [V2_1_RESEARCH_SUMMARY.md](experiments/v2_1/V2_1_RESEARCH_SUMMARY.md) 与 [V2_1_PAPER_HANDOFF.md](V2_1_PAPER_HANDOFF.md)。

---

## 一、V2.1 新增核心研究状态（`feat/v2.1-targeted-optimization` / `v2.1.0`）

| 专题方向 | 完成状态 | 核心量化发现与结论 | 证据文件 |
|---|---|---|---|
| **Track 0：版本隔离保护** | 已完成并验收 | V1 (`6c15909`) 与 V2 `main` (`6e05421`) 全程字节级只读不变，`0` 越界修改 | [VERSION_ISOLATION_VERIFICATION.md](experiments/v2_1/00_version_protection/VERSION_ISOLATION_VERIFICATION.md) |
| **Track 1：Top-1 可靠性** | 已完成并验收 | 确认 `gap_positive` 对 `>3.1 eV` 系统低估 `-0.61~-0.86 eV`；`gap_deep_leaf3` 与 `ExtraTrees` 跨池淘汰；Normalized Conformal 在 `90%` 覆盖下缩窄宽度 ~`15%`；辅助 `R4_C5_7seed_q80` 在 `03` 历史基准压低 `Top1 true_V` (`46.24→0.36`) 且在 `04/07/08` 100% 保持 `LaTiO2N` 第 1 | [TOP1_RELIABILITY_REPORT.md](experiments/v2_1/01_top1_reliability/TOP1_RELIABILITY_REPORT.md) |
| **Track 2：特征边际贡献** | 已完成并验收 | 690 任务受控分解证实：`D4_valence` 主导收益（缺之 `MAE +0.1462`, `AP 0.803→0.580`）；`mf=0.85` 激活多随机种子生效（`-0.0386~-0.0441 MAE`）；`A1_58d_bag7_mf0.85` 反超 `C5_74d_bag7` 并省时 `24.7%` | [FEATURE_MARGINAL_CONTRIBUTION.md](experiments/v2_1/02_feature_marginal_contribution/FEATURE_MARGINAL_CONTRIBUTION.md) |
| **Track 3：Q3 编码稳定性** | 本地 SA 与预检完成（未投真机） | 解析 `gap=16` `3/10` 在 `+16` 激发壳层混叠；证明 `a1_b9_g-4` 大间隙各向异性谷失效与 `L<=4` `int8` 上限；导出 15 矩阵并完成 `L3_a4_b32`（`gap=20`, SA `36.8%` 合法/`10` 命中）及 `v_cap=0.02`（`gap=80`, SA `32` 命中）真机前瞻预检 | [QUANTUM_STABILITY_REPORT.md](experiments/v2_1/03_quantum_stability/QUANTUM_STABILITY_REPORT.md) |

---

## 二、V2 正式交付与验收总览（`main` / `v2.0.0`, `6e05421`）

**Q3 后续真机实测（2026-11-28）**。SPQC-550 任务 `apmcm_q3_gap16_b6` 对联合 208 变量模型返回 10 个样本，主池 `08` 有 7 个合法样本并命中唯一代理最优 `LaTiO2N`（ID `13153`）1 次。盲池 `12` 复用同批样本，有 4 个合法样本并命中 1 次。[论文补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) · [独立复核](experiments/q3/hardware_followup/independent_verification.json)。

| 模块 | 模型配置与训练数据 | 核心指标 / 结果 | 交付与验收证据 |
| :--- | :--- | :--- | :--- |
| **Q1 正式主模型** | `PlanC_C5__bag5` (`02` 11,256 行, 74 特征 / 14 元素列) | `03` 冻结验证 MAE `2.0724`, Low-V MAE `3.2794`, Spearman `0.9525`, Screening `0.6600`; `04` 3,703 行全量重放差 `0.0` | [handoff/v2/](handoff/v2/) · [q1_v2 独立交付](handoff/q1_v2/) · [V2-08 验证](experiments/q1_v2/v2_08_validation/V2_08_DECISION_MEMO.md) |
| **Q1 零外部备选** | `PlanB_B2__single` (`02` 11,256 行, 3 维 `(A,B,X)` 序数) | `03` MAE `2.3061`, Screening `0.4600`; 在模拟缺失外部元素表下完成 `04` 推理（重放差 `0.0`） | [04 备选预测](handoff/v2/q1_holdout_predictions_b2_backup.csv) |
| **Q2 正式实验** | `q23_v2_planc_c5_bag5` (`02+03` 15,225 行) | `07` (2,704) 与 `11` (529) 一致以 `LaTiO2N (ID 13153, V_hat=0.009086)` 为代理首选；**SPQC 真机 `07`/`11` 均 `1/10` 命中 `13153`** | [Q2 正式报告](experiments/q2/REPORT.md) · [Q2 独立验收](experiments/q2/independent_audit.json) |
| **Q3 正式实验** | `q23_v2_planc_c5_bag5` (`02+03` 15,225 行) | `08` (8,112) 与 `12` (1,587) 一致以 `LaTiO2N (ID 13153)` 为代理首选；首轮 SPQC `08`/`12` 为 `0/10` 合法/`0` 命中；补充任务 `apmcm_q3_gap16_b6` 于 `08` 达 **`7/10` 合法/`1` 命中**、`12` 达 **`4/10` 合法/`1` 命中** | [Q3 正式报告](experiments/q3/REPORT.md) · [Q3 补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) · [Q3 独立验收](experiments/q3/independent_audit.json) |
| **统一验收与归档** | `handoff/v2/` + `handoff/v1_2/` 并存 | `audit.v2_acceptance --check-q23` `PASS`；`audit.v12_acceptance` `PASS` | [V2 验收说明](handoff/v2/ACCEPTANCE.md) · [V2 机审报告](audit/v2_acceptance.json) |

---

## 三、保留的 `V1.2` 基线与历史档案

* **V1.2 原始基线**：`hgb_gap_mix`（`03` MAE `2.4715`、Low-V MAE `8.2654`、Screening `0.3600`）完整留在 `handoff/v1/`、`handoff/v1_2/` 与 `handoff/manifest.json`。[V1.2 验收](handoff/v1_2/ACCEPTANCE.md) · [V1.2 补证](experiments/q1_v12/REPORT.md)
