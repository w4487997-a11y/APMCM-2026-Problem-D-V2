# APMCM 2026 Problem D — 项目总状态与唯一正式终版声明 (`V2.2` / `v2.2.0`)

> 固定标签 `v2.2.0` 指向原始发布基线 `803a832`。PR #1 的审计证据已经合并。论文前科学勘误使用独立分支 `codex/v2-prepaper-scientific-fixes`，未来修订发布的提交和标签由队长确认。正式交付入口为 [handoff/final/](handoff/final/)。V2.0、V2.1 与 V1.2 为历史归档。

---

## 一、V2.2 冻结成果与证据边界

| 领域 | V2.2 唯一正式定型结论 | 关键量化指标与核验位置 |
|---|---|---|
| **Q1 主代理架构** | **`PlanC_C5__bag5`**（74 维，5 种子 `mf=0.85`：`02`-only 用于 `04`；`02+03` 用于 `07/11/08/12`）+ 零外数备选 `PlanB_B2__single` | `02` 3 划分 CV：`MAE = 2.1980`（vs V1.2 `2.6331`）、`Low-V MAE = 3.7009`（vs `8.8016`）、`Scr = 0.4400`；[FINAL_MODEL_SPECIFICATION.md](handoff/final/FINAL_MODEL_SPECIFICATION.md) |
| **数学公式与单元测试对齐** | 真值使用五项平方铰链及原始有符号带隙。零带隙罚为 `7.84`。 | `02/03` 无负带隙标签。非负投影限正带隙代理回归头。[真值与代理公式](handoff/final/paper/MATHEMATICAL_FORMULAS.md) |
| **Top-1 辅助评价勘误** | 全局 OOF 和 shortlist 构造引入外折信息，旧 Top-1、Top-5、Top-50 验证主张已撤回，标记 `INVALID_FOR_STRICT_NESTED_CLAIMS` | `03` 风险排序仅作历史回顾，正式排序使用冻结 `V_hat`。[原始归档数据](handoff/final/evaluation/nested_02_top1_cv_summary.csv) |
| **OOF 诊断 vs 独立 Split Conformal** | 严格区分 `02` OOF 经验风险诊断与独立 `fit -> cal -> eval` 校准实验 | OOF 边际 `89.99%`（`V_true<5=81.23%`）；独立校准 `02` 均值 **`90.13%`**（`V_true<5=85.66%`）、`02+03` **`89.75%`**（`V_true<5=80.70%`）；[independent_conformal_audit.json](handoff/final/uncertainty/independent_conformal_audit.json) |
| **真值重合与披露边界** | 全库重合稽核并明确 `13153` 无公开真值标签 | `07` 与 `02+03` 重合 `2,175/2,704`；`08` 重合 `6,525/8,112`；`04/11/12` 重合 `0`；[pool_truth_boundary.csv](handoff/final/evaluation/pool_truth_boundary.csv) |
| **Q2/Q3 真机归档** | 前三个 SPQC 任务的设备与平台 ID 缺证。gap16 有 SPQC-550 凭证，08/12 使用同一批10条样本 | 08 为 7/10、12 为 4/10 合法，同一 `sample_index=0` 命中 13153 @ -17796。[硬件账本](handoff/final/quantum/spqc_hardware_ledger.csv) |
| **Q3 本地 SA 补充对照** | `prelocked_L3_phys` 是观察 Pool 08 后的固定阈值敏感性。 `prelocked_L3_devq` 使用 02+03 训练内预测分位数。 `blind12_independent_gap8` 为掩码隔离、oracle-informed 本地 SA | [排序保真度](handoff/final/quantum/q3_rank_fidelity_benchmark.csv)与[本地 SA 预算](handoff/final/quantum/q3_kaiwu_fair_budget_benchmark.csv) |
| **工程验收** | Windows 锁定环境的六表严格重放通过。审批前诊断路径及英文硬件声明回归通过。04 平台验收及 PR 审批由队员完成。 | 固定 `a08a295`，6/6、20,338 个预测值严格零误差，26/26 项冻结资产 SHA-256 一致。macOS 对照仍有 19 处非零差异。[独立复验证据](audit/reviews/V2_2_PR1_FINAL_REMEDIATION_REPORT_20261129.md#windows-独立零误差复验) · [审批前回归](audit/reviews/V2_2_PR1_FINAL_ENGINEERING_VERIFICATION_20261129.md#审批前增量复查) |
| **论文前科学勘误** | OOF 覆盖按经验诊断报告。历史 Pool 12 浮点 SDK 残差与 gap16 整数样本对账分列。 | [科学勘误报告](audit/reviews/PRE_PAPER_SCIENTIFIC_CORRECTION_REPORT.md) |

---

## 二、历史归档与版本追溯说明（不再作为并列正式版本）

1. **V2.0 历史冻结快照（`v2.0.0`, `6e05421`）**：完整保留于 `handoff/v2/`、`experiments/q2/`、`experiments/q3/` 与 `v2_source.bundle` 作为计算审计与 Q2/Q3 原始回执基底，正式对外与论文引用的汇总口径已统一升版并集成于 [handoff/final/](handoff/final/)。
2. **V2.1 研究归档（`feat/v2.1-targeted-optimization`, `v2.1.0`, `4ca52a8`）**：保留于 `v2_1/` 与 `experiments/v2_1/` 作为特征消融（`D4_valence`、`mf=0.85`、`58d` 冗余对照）与编码研究记录，其中负向/未上真机探索方案均已在 [LIMITATIONS.md](handoff/final/paper/LIMITATIONS.md) 与 [FINAL_MODULE_INTEGRATION_MATRIX.csv](handoff/final/evaluation/final_module_integration_matrix.csv) 明确归档为 `SUPPLEMENTARY` 或 `REJECTED`。
3. **V1.2 历史基线（`handoff/v1/`、`handoff/v1_2/`、`handoff/manifest.json`）**：完整保留供 V1 → V1.2 → V2.2 纵向对比，不参与正式结果交付。
