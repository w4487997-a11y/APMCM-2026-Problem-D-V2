# V2 历史与证据索引

本索引汇集正式成果之外的阶段材料、修订和备份入口。正式科学交付仍位于 [handoff/final/](../handoff/final/)。本次归档整理只增设入口索引，未移动或删除历史文件。

[发布状态与制品配对](RELEASES.md)提供唯一最终论文、ZIP 及对应的下载核验入口。

## P0–P7

| 阶段 | 可追溯记录 |
| --- | --- |
| P0 · 论文方向与证据边界 | [写作计划](../paper_v2/WRITING_PLAN_V2.md) · [主张登记](../handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md) |
| P1 · 复现工具与环境 | [复现环境](../handoff/final/reproducibility/ENVIRONMENT.md) · [Kaiwu 预检](../Kaiwu_Precheck_Phase1_Summary.md) |
| P2 · 文献与基础知识 | [文献计划](../paper_v2/notes/INITIAL_LITERATURE_SEARCH_PLAN.md) · [科学学习摘要](../paper_v2/notes/SCIENCE_LEARNING_SUMMARY.md) |
| P3 · LaTeX 就绪 | [阶段报告](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/notes/P3_LATEX_READINESS_REPORT.md) |
| P4 · 图源和审计 | [阶段报告](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/notes/P4_FIGURE_READINESS_REPORT.md) · [最终图源清单](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/02_LaTeX_Source/manifests/P4_FIGURE_MANIFEST.json) |
| P5 · 稿件初稿 | [阶段报告](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/notes/P5_MANUSCRIPT_READINESS_REPORT.md) |
| P6 · 全面审核 | [阶段报告](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/notes/P6_FULL_REVIEW_REPORT.md) · [改动记录](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/notes/P6_CHANGELOG.md) |
| P7 · 论文候选与整改 | [阶段验收](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/notes/P7_FINAL_ACCEPTANCE_REPORT.md) · [最终审阅](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/04_Reviews/FINAL_REVIEW_REPORT.md) |

表中 P0–P2 链接是公开的计划或环境与文献入口。各阶段的本地归档原件与未发布材料保留在项目本地。本索引不宣称已在线备份这些材料。

## 版本和证据

- `v2.2.0` 固定于原发布提交 `803a83274f87c0f8ec50cc45d97819ed68575978`，科学勘误和工程证据随 PR #1 与 PR #3 纳入科学基线 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。[PR #1](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/pull/1) · [PR #3](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/pull/3) · [独立验收](../V2_2_FINAL_INTEGRATION_ACCEPTANCE.md)
- V2.0 交付、V2.1 探索和 V1.2 对照保留原目录。V2.0 的 Q1 阶段预测副本、Q2/Q3 实验档案与 `v2_source.bundle` 用于复核版本演进。[V2.0](../handoff/v2/) · [Q1 历史交付](../handoff/q1_v2/) · [V2.1 模块](../v2_1/) · [V2.1 实验](../experiments/v2_1/) · [V1.2](../handoff/v1_2/) · [复现指南](../handoff/final/reproducibility/REPRODUCIBILITY.md)
- 历史 Top-1/Top-K 辅助评价因全局 OOF 预测与 shortlist 使用外折信息已撤回。原数值保留，正式排序使用冻结 `V_hat`。[撤回记录](../handoff/final/evaluation/nested_top1_and_head_diagnostics.json) · [归档原始数据](../handoff/final/evaluation/nested_02_top1_cv_summary.csv) · [论文前科学勘误](../audit/reviews/PRE_PAPER_SCIENTIFIC_CORRECTION_REPORT.md)
- `prelocked_L3_phys` 是观察 Pool 08 后的固定阈值敏感性实验。`prelocked_L3_devq` 使用 02+03 训练内预测分位数。`blind12_independent_gap8` 使用掩码隔离并参考经典枚举解。三项均属于本地模拟退火。[Q3 排序保真度](../handoff/final/quantum/q3_rank_fidelity_benchmark.csv) · [本地求解预算](../handoff/final/quantum/q3_kaiwu_fair_budget_benchmark.csv)
- 保留实际 AI 使用范围、人工复核与编辑记录。竞赛平台提交件及凭证由参赛者本地留存。[AI 使用账本](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/cb6acc47780a9fc3caa229efa6c992bb48ee616f/paper_v2/ai_disclosure/AI_USAGE_LEDGER.md) · [论文修订记录](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/04_Reviews/AI_MARK_REMOVAL_CHANGELOG.md)

最新论文和支撑 ZIP 的固定提交与哈希列在[成果首页](../README.md)。论文发布 Manifest 中的 ZIP 哈希 `cbc97457775b46471cdf7d89e65772384a7917f0a03e739589fc32c4c12f8859` 是较早核对记录。支撑分支现有 README 所引用的论文哈希 `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3` 也是早期配对。两份历史记录及其固定提交保留供追溯。[论文发布 Manifest](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/RELEASE_MANIFEST.json) · [支撑分支说明](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/39bf947e058df55f2fba0c791b12904e5f3b821f/submission/supporting_materials_30p/SUPPORTING_MATERIALS_README.md)

## 恢复

两次导航整理的文件删除和迁移清单均为空。整理前文件树以 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5` 为恢复入口。要审阅整理前的首页，可运行 `git show 55017b64119a330fd423ccdc83e7dfbf1ba63ef5:README.md`。
