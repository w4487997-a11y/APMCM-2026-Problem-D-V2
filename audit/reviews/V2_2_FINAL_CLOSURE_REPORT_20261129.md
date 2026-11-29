# V2.2最终证据链修复与封版验收报告

审计基线：`eaec681e8eb0ff9adf97320bb650581518c4bf4a`；执行分支：`codex/v22-audit-and-fixes`；日期：2026-11-29（Asia/Shanghai）。本轮只修改证据链、正式文档、验收脚本与登记元数据；未训练模型、未重建矩阵、未运行SA、未提交SPQC。

## 1. Task 01–08状态

| Task | 状态 | 实际处理 | 主要文件 |
|---|---|---|---|
| 01 顶层科学结论 | COMPLETE | 撤回严格嵌套`0.9896 -> 0.7584 (-23.4%)`及相关Top-K有效性主张，统一标记`INVALID_FOR_STRICT_NESTED_CLAIMS`；Q3补充实验改为事后阈值/训练内阈值/oracle-informed本地SA定位 | `V2_2_FINAL_INTEGRATION_ACCEPTANCE.md`、问题登记表 |
| 02 Bundle溯源 | COMPLETE | Bundle verify、list-heads、临时目录独立恢复和目标commit存在性均通过；Manifest记录路径、SHA、commit、ref与历史归档边界；复现命令可执行 | `FINAL_MANIFEST.json`、`REPRODUCIBILITY.md` |
| 03 验收脚本覆盖 | COMPLETE | 覆盖根README、顶层验收、全部正式Markdown、科学主张、Bundle/Manifest、47项哈希、历史归档、重复预测与Task 08；按上下文允许INVALID历史数字 | `verify_v22_fix_acceptance.py` |
| 04 16项映射 | COMPLETE WITH UNVERIFIED SOURCE | 将旧9组答复展开为16项逐项表；仓库没有原始16项独立原文，映射来源完整性明确为`UNVERIFIED`，未宣称全部无条件通过 | `V2_2_FINAL_INTEGRATION_ACCEPTANCE.md` |
| 05 V2.1归档声明 | COMPLETE | 两份文件顶部声明历史状态与当前V2.2入口，移除“仅存放于V2.1分支”的失实定位 | `V2_1_GITHUB_RELEASE_ACCEPTANCE.md`、`V2_1_PAPER_HANDOFF.md` |
| 06 绝对路径/失效链接 | COMPLETE | 删除个人Windows、`file:///`、Antigravity scratch和外部scratch依赖；改用相对路径/环境变量；正式入口与V2.1归档本地链接检查通过 | README、顶层验收、V2.1文档、溯源/证据索引 |
| 07 历史重复交付 | COMPLETE | 两份Q1预测在`q1_v2`、`v2`、`final`三处逐字节一致；README标记`q1_v2`为历史副本，唯一正式入口仍为`handoff/final/` | `README.md` |
| 08 官方04格式 | MANUAL / UNVERIFIED | 扩展为12项人工核对清单；不登录平台、不猜测字段、不生成替代文件；若需提交视图不得覆盖冻结10列源文件 | `audit/submission_format_check.md` |

## 2. 修改前后关键差异

- 顶层验收由“9组答复即全16项通过”改为16行证据映射；缺少原始16项清单原件的事实单独披露。
- 无效Top-1历史数字保留，但正式入口不再把它们表述为严格嵌套收益。
- `prelocked_L3_phys`、`prelocked_L3_devq`、`blind12_independent_gap8`分别限定为事后固定阈值、训练内预测阈值、掩码隔离但oracle-informed；均为本地SA而非SPQC。
- Bundle commit `5e07a00...`明确属于历史源码归档，不是当前GitHub `main`或修复分支HEAD。
- V2.1文档保留当时事实，但不再与当前V2.2正式入口竞争。
- 元素来源文档不再依赖外部scratch，P07/P09入模列与冻结Manifest口径一致。

## 3. Bundle恢复验证

| 检查 | 结果 |
|---|---|
| 文件 | `handoff/v2/v2_source.bundle` |
| SHA-256 | `da4cff8f1a69c2f326943da1bc28fcbe35e79b661b39996580a7afd8edd73265` |
| `git bundle verify` | PASS；`complete history` |
| `git bundle list-heads` | `5e07a00b998cd9298fcbbe957b4b05ce30b8993e refs/heads/v2` |
| 临时目录clone | PASS；使用`git clone -b v2` |
| 恢复HEAD | `5e07a00b998cd9298fcbbe957b4b05ce30b8993e` |
| 恢复tree | `f808ca6b6d5fcd2931c76ffab11c86971a761007` |
| 工作树 | clean |
| 临时副本 | 验证后已清理；当前仓库未覆盖、分支未改变 |

## 4. 验收脚本实测

| 命令 | 结果 |
|---|---|
| `python3 audit/reviews/scripts/verify_v22_fix_acceptance.py`（修复前RED） | FAIL：首先发现顶层验收缺少正确`-14310`，证明新增覆盖有效 |
| 同上（最终） | PASS：20项历史、47项哈希、科学主张、Bundle、归档、链接、重复预测及提交闸门一致 |
| `verify_q3_energy_consistency.py` | PASS：`-14310/-14306/-17796`、矩阵和样本独立复算一致 |
| `verify_q1_model_features.py` | PASS：权重、74维特征和正式预测副本一致 |
| `verify_q2_model_solver.py` | PASS：Pool 07/11合法最优均为ID 13153，矩阵与原始样本一致 |
| `verify_final_data_compliance.py` | PASS：18,928空间、数据重合、04的3,703行及冻结SHA一致 |
| V2.1两份归档Markdown本地链接检查 | PASS |
| 完整单元测试套件 | NOT RUN：超出本轮证据链修复范围；未修改模型或求解逻辑 |

## 5. 47项正式交付核验

统计口径是`handoff/final/OUTPUT_HASHES.json`的47个键，不含哈希清单本身。`PASS`表示文件存在、可读取、属于清单且实际SHA-256与记录一致；Markdown正式入口另通过本地链接检查，数据文件的链接项为N/A。完整SHA保留在`OUTPUT_HASHES.json`。

| 路径 | 存在/可读/清单/SHA | 引用 |
|---|---|---|
| `evaluation/final_module_integration_matrix.csv` | PASS | N/A |
| `evaluation/formal_model_selection_evidence.json` | PASS | N/A |
| `evaluation/nested_02_top1_cv_summary.csv` | PASS | N/A；由正式文档标记INVALID历史证据 |
| `evaluation/nested_top1_and_head_diagnostics.json` | PASS | N/A；由正式文档标记INVALID历史证据 |
| `evaluation/p0_conflict_reconciliation.csv` | PASS | N/A |
| `evaluation/pool_truth_boundary.csv` | PASS | N/A |
| `evaluation/q23_dependency_audit.json` | PASS | N/A |
| `evaluation/shortlist_03_and_pools_check.json` | PASS | N/A；由正式文档标记INVALID历史证据 |
| `evaluation/v1_v2_v21_final_comparison.csv` | PASS | N/A |
| `FINAL_ACCEPTANCE.md` | PASS | LINK PASS |
| `FINAL_MANIFEST.json` | PASS | N/A；Bundle字段PASS |
| `FINAL_MODEL_SPECIFICATION.md` | PASS | LINK PASS |
| `paper/FINAL_PAPER_HANDOFF.md` | PASS | LINK PASS |
| `paper/FINAL_RESULTS_TABLE.csv` | PASS | N/A |
| `paper/LIMITATIONS.md` | PASS | LINK PASS |
| `paper/MATHEMATICAL_FORMULAS.md` | PASS | LINK PASS |
| `paper/PAPER_EVIDENCE_INDEX.md` | PASS | LINK PASS |
| `paper/SCIENTIFIC_CLAIMS_REGISTER.md` | PASS | LINK PASS |
| `predictions/candidate_predictions.csv` | PASS | N/A |
| `predictions/q1_holdout_predictions.csv` | PASS | N/A |
| `predictions/q1_holdout_predictions_b2_backup.csv` | PASS | N/A |
| `predictions/q2_blind_predictions.csv` | PASS | N/A |
| `predictions/q2_pool_predictions.csv` | PASS | N/A |
| `predictions/q3_blind_predictions.csv` | PASS | N/A |
| `predictions/q3_pool_predictions.csv` | PASS | N/A |
| `provenance/element_provenance.json` | PASS | N/A |
| `provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv` | PASS | N/A |
| `provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md` | PASS | LINK PASS |
| `provenance/V2_P08_ATOMIC_RADIUS_VERIFICATION.md` | PASS | LINK PASS |
| `quantum/q2_summary.json` | PASS | N/A |
| `quantum/q3_kaiwu_fair_budget_benchmark.csv` | PASS | N/A |
| `quantum/q3_primary_spqc_summary.json` | PASS | N/A |
| `quantum/q3_rank_fidelity_benchmark.csv` | PASS | N/A |
| `quantum/q3_v22_matrix_catalog.csv` | PASS | N/A |
| `quantum/spqc_hardware_ledger.csv` | PASS | N/A |
| `quantum/spqc_hardware_proposal_v22.json` | PASS | N/A |
| `quantum/timing_and_cost_breakdown.csv` | PASS | N/A |
| `README.md` | PASS | LINK PASS |
| `reproducibility/ENVIRONMENT.md` | PASS | LINK PASS |
| `reproducibility/REPRODUCIBILITY.md` | PASS | LINK PASS |
| `uncertainty/conformal_02_validation.json` | PASS | N/A |
| `uncertainty/independent_conformal_audit.json` | PASS | N/A |
| `uncertainty/q1_04_uncertainty_and_risk.csv` | PASS | N/A |
| `uncertainty/q2_07_uncertainty_and_risk.csv` | PASS | N/A |
| `uncertainty/q2_11_uncertainty_and_risk.csv` | PASS | N/A |
| `uncertainty/q3_08_uncertainty_and_risk.csv` | PASS | N/A |
| `uncertainty/q3_12_uncertainty_and_risk.csv` | PASS | N/A |

## 6. 核心成果保护

相对基线`eaec681...`，`handoff/v2/models/`、`handoff/final/predictions/`、`experiments/q2/`、`experiments/q3/`的Git差异数为0。关键SHA保持：Q1模型`0d9fdcbf...b0a3c7`、Q23模型`c7c64f16...59c60`、Q1备选`12b9e2f0...2cd7b`、Q3历史矩阵`3cfd67dc...bed8e`、历史原始自旋`c20abd8e...58c5c`、gap16矩阵`5835ea66...3099`、gap16原始自旋`87e400c3...e41f1`。7份正式预测及Q2两池矩阵/原始自旋也与基线逐字节一致。

关键数值复核：历史合法最优`-14310`；非法硬件最低样本`-14306`；`-14302`仅为错误历史汇总；gap16合法最优`-17796`；候选`13153 LaTiO2N`；冻结Q23预测`0.009086168073952993`。

## 7. 登记表、遗留问题与人工待办

- 最终问题登记表仍为20个唯一Issue ID；没有删除历史。Q1-E001、DATA-E001、DATA-M001的最终处置记录已更新。
- 未新增模型或数学错误。
- 原始16项验收清单的独立原文未在仓库中找到：映射来源完整性保持`UNVERIFIED`，但当前16项表逐项给出证据和状态。
- DATA-M001保持`UNVERIFIED - team leader action`：队长需在认证平台人工核对12项格式/回执要求。
- 三个早期SPQC任务的数字task ID/设备、单任务扣费仍按既有HW-M001保持缺证，不推算。

## 8. 封版判断

- **A. 技术工程封版：PASS**。冻结模型、预测、矩阵、原始硬件记录未变；Bundle可独立恢复；47项清单全部通过。
- **B. 论文证据链封版：PASS**。正式主张、撤回证据、Q3补充实验边界、历史归档和引用路径一致。原始16项清单原件缺失已作为文档来源限制披露。
- **C. 官方提交准备：UNVERIFIED**。04平台格式和成功回执尚待队长确认，不影响技术/论文证据链封版，但阻止宣称“官方提交已完成”。

结论：本分支具备提交PR复审的条件；是否合并`main`由队友复审决定。本报告不构成自动合并授权。
