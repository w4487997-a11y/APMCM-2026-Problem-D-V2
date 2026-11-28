# APMCM 2026 Problem D — 项目总状态与唯一正式终版声明 (`V2.2` / `v2.2.0`)

> **正式发布状态（2026-11-29 北京时间）**：**`V2.2`（`main` 分支 / 标签 `v2.2.0`）已作为唯一正式终版发布并冻结**，唯一正式交付入口为 [handoff/final/](handoff/final/)。此前 `V2.0`（`v2.0.0`、`6e05421`）、`V2.1`（`v2.1.0`、`4ca52a8`）及 `V1.2` 全部转为历史归档、对照实验与版本追溯记录，不再作为并列正式交付版本；原 V1 仓库全程严格只读未动。

---

## 一、V2.2 正式终版核心成果（`main` / `v2.2.0` / [handoff/final/](handoff/final/)）

| 领域 | V2.2 唯一正式定型结论 | 关键量化指标与核验位置 |
|---|---|---|
| **Q1 主代理架构** | **`PlanC_C5__bag5`**（74 维，5 种子 `mf=0.85`：`02`-only 用于 `04`；`02+03` 用于 `07/11/08/12`）+ 零外数备选 `PlanB_B2__single` | `02` 3 划分 CV：`MAE = 2.1980`（vs V1.2 `2.6331`）、`Low-V MAE = 3.7009`（vs `8.8016`）、`Scr = 0.4400`；[FINAL_MODEL_SPECIFICATION.md](handoff/final/FINAL_MODEL_SPECIFICATION.md) |
| **数学公式与单元测试对齐** | 全面统一为五项平方铰链 `H(d)=[max(0,d)/0.5]^2=4[max(0,d)]^2` 与 `ZERO_GAP_PENALTY = 7.84` | 与 `exact_violation` / `assemble_violation` 逐行零误差对齐；[MATHEMATICAL_FORMULAS.md](handoff/final/paper/MATHEMATICAL_FORMULAS.md) |
| **头级诊断与嵌套 Top-1 CV** | `02` 15 外折按 `(A,B)` 分组嵌套 CV 优选 `Shortlist` 伴随风险重排（不改动 `V_hat`） | Top-1 后悔 **`0.9896 → 0.7584` (`-23.4%`)**、`Top-5 = 0.9569`、`Top-50 overlap = 0.744` 零退化；`03` 将 `1449 BaAlO2F` 降位并推举 `18479 LaZrO2N`（`V_true=0.36`）；全 5 池锁定 **`13153 LaTiO2N`**；[nested_02_top1_cv_summary.csv](handoff/final/evaluation/nested_02_top1_cv_summary.csv) |
| **OOF 诊断 vs 独立 Split Conformal** | 严格区分 `02` OOF 经验风险诊断与独立 `fit -> cal -> eval` 校准实验 | OOF 边际 `89.99%`（`V_true<5=81.23%`）；独立校准 `02` 均值 **`90.13%`**（`V_true<5=85.66%`）、`02+03` **`89.75%`**（`V_true<5=80.70%`）；[independent_conformal_audit.json](handoff/final/uncertainty/independent_conformal_audit.json) |
| **真值重合与披露边界** | 全库重合稽核并明确 `13153` 无公开真值标签 | `07` 与 `02+03` 重合 `2,175/2,704`；`08` 重合 `6,525/8,112`；`04/11/12` 重合 `0`；[pool_truth_boundary.csv](handoff/final/evaluation/pool_truth_boundary.csv) |
| **Q2/Q3 SPQC 账本与预锁定保序** | Q2 (`07/11`) 与 Q3 (`apmcm_q3_gap16_b6`) 实测为 `PRIMARY`；新增 `prelocked_L3_phys` 与独立盲池 `blind12_independent_gap8` 公平 SA 验证 | 4 项 SPQC 任务全账本（`9.464 ms` 单演化、`08` `7/10` 合法 & `12` `4/10` 合法命中 `-17,796`）；`prelocked_L3_phys` `top25=0.84, rho_top100=+0.931`、`18.30%` SA 合法 `1` 命中；`blind12` `27.86%` 合法 `2` 命中；[spqc_hardware_ledger.csv](handoff/final/quantum/spqc_hardware_ledger.csv) · [q3_rank_fidelity_benchmark.csv](handoff/final/quantum/q3_rank_fidelity_benchmark.csv) |
| **工程闭合与自包含验算** | 消除兄弟目录与工作区名耦合，元素表溯源闭合至 [handoff/final/provenance/](handoff/final/provenance/) | `v2_2.final_acceptance = PASS`（`47/47` 哈希 + `6` CSV 重放 `diff=0.0`）、独立克隆测试 `PASS`、`unittest 49/49 OK` |

---

## 二、历史归档与版本追溯说明（不再作为并列正式版本）

1. **V2.0 历史冻结快照（`v2.0.0`, `6e05421`）**：完整保留于 `handoff/v2/`、`experiments/q2/`、`experiments/q3/` 与 `v2_source.bundle` 作为计算审计与 Q2/Q3 原始回执基底，正式对外与论文引用的汇总口径已统一升版并集成于 [handoff/final/](handoff/final/)。
2. **V2.1 研究归档（`feat/v2.1-targeted-optimization`, `v2.1.0`, `4ca52a8`）**：保留于 `v2_1/` 与 `experiments/v2_1/` 作为特征消融（`D4_valence`、`mf=0.85`、`58d` 冗余对照）与编码研究记录，其中负向/未上真机探索方案均已在 [LIMITATIONS.md](handoff/final/paper/LIMITATIONS.md) 与 [FINAL_MODULE_INTEGRATION_MATRIX.csv](handoff/final/evaluation/final_module_integration_matrix.csv) 明确归档为 `SUPPLEMENTARY` 或 `REJECTED`。
3. **V1.2 历史基线（`handoff/v1/`、`handoff/v1_2/`、`handoff/manifest.json`）**：完整保留供 V1 → V1.2 → V2.2 纵向对比，不参与正式结果交付。
