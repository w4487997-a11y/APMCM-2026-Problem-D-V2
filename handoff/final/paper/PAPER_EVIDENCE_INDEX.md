# 论文证据总索引 (`PAPER_EVIDENCE_INDEX.md`)

所有论文正文表格、公式、模型配置与量子回执结论均可直接溯源至本索引中的确定性机器产物：

| 论文章节主题 | 核心文件指针（均相对于当前仓库） | 关键核验字段 / 指标 |
|---|---|---|
| **总表（V1 → V1.2 → V2 → V2.2 演进）** | [FINAL_RESULTS_TABLE.csv](FINAL_RESULTS_TABLE.csv) · [evaluation/v1_v2_v21_final_comparison.csv](../evaluation/v1_v2_v21_final_comparison.csv) | `02` 3-split CV, `03` historical, `04/07/11/08/12`, Q2/Q3 SA & SPQC |
| **正式模型选择与权重指纹** | [FINAL_MODEL_SPECIFICATION.md](../FINAL_MODEL_SPECIFICATION.md) · [evaluation/formal_model_selection_evidence.json](../evaluation/formal_model_selection_evidence.json) | `PlanC_C5__bag5` SHA-256、与 `A1_58d_bag7` / `C5_bag7` / `noD4` 受控对比、`03` 历史重放 |
| **元素周期表特征与闭合溯源** | [provenance/element_provenance.json](../provenance/element_provenance.json) · [provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md](../provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md) · [provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md](../provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md) | 仓内自包含元素表、Rahm 2017 勘误与 P08 核验（无外部目录耦合） |
| **Top-1历史评价与风控诊断** | [evaluation/nested_02_top1_cv_summary.csv](../evaluation/nested_02_top1_cv_summary.csv) · [evaluation/nested_top1_and_head_diagnostics.json](../evaluation/nested_top1_and_head_diagnostics.json) · [evaluation/shortlist_03_and_pools_check.json](../evaluation/shortlist_03_and_pools_check.json) | `INVALID_FOR_STRICT_NESTED_CLAIMS`：原改善数值仅为历史记录；可引用BaAlFO2假阳性诊断，不可引用为严格嵌套改进 |
| **OOF 诊断与独立 Split Conformal** | [uncertainty/conformal_02_validation.json](../uncertainty/conformal_02_validation.json) · [uncertainty/independent_conformal_audit.json](../uncertainty/independent_conformal_audit.json) · [uncertainty/q1_04_uncertainty_and_risk.csv](../uncertainty/q1_04_uncertainty_and_risk.csv) | `02` 经验 OOF 诊断（`89.99%`）vs 严格独立 `fit->cal->eval`（`90.13%` / `89.75%` + 7 阴离子分面） |
| **官方预测与真值重合边界** | [predictions/](../predictions/) (`7` 个预测 CSV) · [evaluation/pool_truth_boundary.csv](../evaluation/pool_truth_boundary.csv) | 与 `handoff/v2/` 逐字节一致；明确 `07: 2,175`、`08: 6,525` 与 `04/11/12: 0` 真值重合 |
| **Q2 / Q3矩阵、补充保序与SPQC账本** | [quantum/spqc_hardware_ledger.csv](../quantum/spqc_hardware_ledger.csv) · [quantum/timing_and_cost_breakdown.csv](../quantum/timing_and_cost_breakdown.csv) · [quantum/q3_rank_fidelity_benchmark.csv](../quantum/q3_rank_fidelity_benchmark.csv) · [quantum/q3_kaiwu_fair_budget_benchmark.csv](../quantum/q3_kaiwu_fair_budget_benchmark.csv) | 4项真机任务，gap16 为共享样本。补充方案限本地 SA，包括事后阈值、训练内分位数和 oracle-informed Pool 12 目标 |
| **P0-01..06 冲突与科学主张边界** | [evaluation/p0_conflict_reconciliation.csv](../evaluation/p0_conflict_reconciliation.csv) · [SCIENTIFIC_CLAIMS_REGISTER.md](SCIENTIFIC_CLAIMS_REGISTER.md) · [LIMITATIONS.md](LIMITATIONS.md) | `3516 vs 3840`、`int8 vs int64`、`1880` 日志、`v_cap=0.02` 与 `L>=5` 作用域 |
| **19 模块全量整合与淘汰清单** | [evaluation/final_module_integration_matrix.csv](../evaluation/final_module_integration_matrix.csv) · [experiments/v2_1/FAILED_EXPERIMENTS.md](../../../experiments/v2_1/FAILED_EXPERIMENTS.md) | `PRIMARY` / `SUPPLEMENTARY` / `BASELINE` / `REJECTED` 清晰分类 |

Gap16 原始检查点与平台回执分别见[归档检查点](../../../experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/pool_08/spqc_hardware/checkpoints/apmcm_q3_gap16_b6_a27dc0e5e57d4182b7eb388d147a85cd_results.pkl)和[任务记录](../../../experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/cloud_task.json)。路径与 SHA-256 见[硬件账本](../quantum/spqc_hardware_ledger.csv)。
