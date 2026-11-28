# 论文证据总索引 (`PAPER_EVIDENCE_INDEX.md`)

所有论文正文表格、公式、模型配置与量子回执结论均可直接溯源至本索引中的确定性机器产物：

| 论文章节主题 | 核心文件指针（均位于仓库 `apmcmdq1-v2.2`） | 关键核验字段 / 指标 |
|---|---|---|
| **总表（V1 → V1.2 → V2 → V2.2 演进）** | [FINAL_RESULTS_TABLE.csv](FINAL_RESULTS_TABLE.csv) · [evaluation/v1_v2_v21_final_comparison.csv](../evaluation/v1_v2_v21_final_comparison.csv) | `02` 3-split CV, `03` historical, `04/07/11/08/12`, Q2/Q3 SA & SPQC |
| **正式模型选择与权重指纹** | [FINAL_MODEL_SPECIFICATION.md](../FINAL_MODEL_SPECIFICATION.md) · [evaluation/formal_model_selection_evidence.json](../evaluation/formal_model_selection_evidence.json) | `PlanC_C5__bag5` SHA-256、与 `A1_58d_bag7` / `C5_bag7` / `noD4` 受控对比、`03` 历史重放 |
| **元素周期表特征消融与共线性** | [experiments/v2_1/02_feature_marginal_contribution/controlled_mean_summary.csv](../../../experiments/v2_1/02_feature_marginal_contribution/controlled_mean_summary.csv) · [extra_16_redundancy_audit.csv](../../../experiments/v2_1/02_feature_marginal_contribution/extra_16_redundancy_audit.csv) · [provenance/element_provenance.json](../../v2/provenance/element_provenance.json) | `2x2x2` 受控分离、`max_features=0.85` 效应、`D4_valence` 退化、`34` 组高相关对 |
| **Conformal 校准与双排名风控** | [uncertainty/conformal_02_validation.json](../uncertainty/conformal_02_validation.json) · [uncertainty/q1_04_uncertainty_and_risk.csv](../uncertainty/q1_04_uncertainty_and_risk.csv) · [uncertainty/q2_07_uncertainty_and_risk.csv](../uncertainty/q2_07_uncertainty_and_risk.csv) · [uncertainty/q3_08_uncertainty_and_risk.csv](../uncertainty/q3_08_uncertainty_and_risk.csv) | `89.99%` 边际覆盖、`V_true<5`/`V_hat<5` 条件覆盖、`13153` 全 5 池双排第 1 |
| **Q1–Q3 官方 10 列候选预测** | [predictions/](../predictions/) (`q1_holdout_predictions.csv` 等 7 文件) | 与冻结 `handoff/v2/` 逐字节 `SHA-256` 相同、`diff = 0.0` |
| **Q2 / Q3 矩阵及 SPQC 真机实证** | [quantum/q2_summary.json](../quantum/q2_summary.json) · [quantum/q3_primary_spqc_summary.json](../quantum/q3_primary_spqc_summary.json) · [quantum/q3_v22_matrix_catalog.csv](../quantum/q3_v22_matrix_catalog.csv) · [experiments/q3/hardware_followup/PAPER_EVIDENCE.md](../../../experiments/q3/hardware_followup/PAPER_EVIDENCE.md) | 4 项 SPQC 任务、`07` & `11` 首样本命中、`08` (`7/10`) & `12` (`4/10`) 命中 `-17,796` |
| **P0-01..06 冲突与科学主张边界** | [evaluation/p0_conflict_reconciliation.csv](../evaluation/p0_conflict_reconciliation.csv) · [SCIENTIFIC_CLAIMS_REGISTER.md](SCIENTIFIC_CLAIMS_REGISTER.md) · [LIMITATIONS.md](LIMITATIONS.md) | `3516 vs 3840`、`int8 vs int64`、`1880` 日志、`v_cap=0.02` 与 `L>=5` 作用域 |
| **19 模块全量整合与淘汰清单** | [evaluation/final_module_integration_matrix.csv](../evaluation/final_module_integration_matrix.csv) · [experiments/v2_1/FAILED_EXPERIMENTS.md](../../../experiments/v2_1/FAILED_EXPERIMENTS.md) | `PRIMARY` / `SUPPLEMENTARY` / `BASELINE` / `REJECTED` 清晰分类 |
