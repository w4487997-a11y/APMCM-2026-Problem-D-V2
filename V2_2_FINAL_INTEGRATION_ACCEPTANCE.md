# APMCM 2026 Problem D — V2.2 Final Integration 验收总结

> **版本与范围**：V2.2正式基线位于`main` / `v2.2.0`，唯一正式交付入口为 [handoff/final/](handoff/final/)。本文件所在收尾修复在`codex/v22-audit-and-fixes` / PR #1接受复审，合并前不宣称已进入`main`。V2.0、V2.1与V1.2只作历史归档。本轮未重训模型、未重建矩阵、未重跑SA、未提交SPQC。

## 一、16项要求与原9组答复的映射

仓库未保存原始“16项验收要求”的独立原文文件；下表依据本文件旧版9组答复中的可辨识子要求重建逐项映射。因原清单原件缺失，**映射来源完整性为`UNVERIFIED`**，不得仅凭旧版9组答复宣称原16项全部通过。

| # | 可辨识的原始要求 | 旧版答复组 | 证据 | 当前状态 / 未解决事项 |
|---:|---|---:|---|---|
| 1 | V1工作区保持只读 | 1 | [final_acceptance_report.json](experiments/final_integration/final_acceptance_report.json) `repository_protection_audit.repos.v1` | PASS（历史验收记录；本轮未重新访问V1） |
| 2 | V2.0正式基线可追溯 | 1 | 同上 `repos.v2`；[handoff/v2/](handoff/v2/) | PASS（历史归档） |
| 3 | V2.1研究分支可追溯 | 1 | 同上 `repos.v2_1`；[V2_1_GITHUB_RELEASE_ACCEPTANCE.md](V2_1_GITHUB_RELEASE_ACCEPTANCE.md) | PASS（历史归档） |
| 4 | 唯一正式主模型及备选方案明确 | 2 | [FINAL_MODEL_SPECIFICATION.md](handoff/final/FINAL_MODEL_SPECIFICATION.md)；[FINAL_MANIFEST.json](handoff/final/FINAL_MANIFEST.json) | PASS |
| 5 | 解释V2.1候选模型为何不替代冻结主模型 | 3 | [formal_model_selection_evidence.json](handoff/final/evaluation/formal_model_selection_evidence.json) | PASS；差异为无量纲违约度的受控对照，不改冻结权重 |
| 6 | 违约度公式与`ZERO_GAP_PENALTY=7.84`统一 | 4 | [MATHEMATICAL_FORMULAS.md](handoff/final/paper/MATHEMATICAL_FORMULAS.md) | PASS |
| 7 | Top-1辅助评价的有效性边界 | 4 | [SCIENTIFIC_CLAIMS_REGISTER.md](handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md) SC-04；[V2_Q1审计](audit/reviews/V2_Q1_model_feature_review_20261129.md) | **RESOLVED — CLAIM WITHDRAWN** |
| 8 | OOF诊断与独立Split Conformal区分 | 4 | [independent_conformal_audit.json](handoff/final/uncertainty/independent_conformal_audit.json) | PASS；低尾不享有90%条件覆盖保证 |
| 9 | 训练重合、盲池和无标签真值边界披露 | 4 | [pool_truth_boundary.csv](handoff/final/evaluation/pool_truth_boundary.csv) | PASS；`04/11/12`无真实标签 |
| 10 | Q3阈值分级编码的证据定位 | 5 | [q3_rank_fidelity_benchmark.csv](handoff/final/quantum/q3_rank_fidelity_benchmark.csv) | PASS WITH LIMITATION：`prelocked_L3_phys`是事后固定阈值敏感性 |
| 11 | Pool 12补充编码的独立性边界 | 5 | [q3_kaiwu_fair_budget_benchmark.csv](handoff/final/quantum/q3_kaiwu_fair_budget_benchmark.csv) | PASS WITH LIMITATION：掩码隔离但`oracle-informed`，非独立盲发现 |
| 12 | 本地SA、SDK预检与SPQC真机严格区分 | 5 | [spqc_hardware_ledger.csv](handoff/final/quantum/spqc_hardware_ledger.csv) | PASS；gap16的08/12为同一批10样本；前三项平台设备和 ID 缺证 |
| 13 | 端到端交付、哈希及自包含验收 | 6 | [OUTPUT_HASHES.json](handoff/final/OUTPUT_HASHES.json) · [Windows 独立复验](audit/reviews/V2_2_PR1_FINAL_REMEDIATION_REPORT_20261129.md#windows-独立零误差复验) · [审批前回归](audit/reviews/V2_2_PR1_FINAL_ENGINEERING_VERIFICATION_20261129.md#审批前增量复查) | PASS（参考环境）。47 项交付哈希、路径及英文声明门禁通过。Windows 六表严格零误差，26 项运行前后 SHA-256 一致。macOS 对照保留。 |
| 14 | V2.2阶段是否新增SPQC提交 | 7 | [spqc_hardware_proposal_v22.json](handoff/final/quantum/spqc_hardware_proposal_v22.json) | PASS：`spqc_submission_executed_in_v2_2=false` |
| 15 | Git发布、唯一入口和远程状态 | 8 | [README.md](README.md)；PR #1 | PARTIAL：V2.2基线已在`main`，本轮收尾修复待PR审核合并 |
| 16 | 最终冻结及不再开启新研究路线 | 9 | [FINAL_ACCEPTANCE.md](handoff/final/FINAL_ACCEPTANCE.md) | PASS（官方04平台格式仍由Task 08单独保持UNVERIFIED） |

## 二、撤回的历史Top-1证据

归档中的 `0.9896 -> 0.7584 (-23.4%)`、Top-5 和 Top-50 原始数字均标记为 `INVALID_FOR_STRICT_NESTED_CLAIMS`。全局 OOF 和 02 shortlist 构造引入外折信息，已撤回模型优越性和独立 Top-K 收益主张。正式主排序仍为冻结模型的 `V_hat`，没有生成替代成绩。

## 三、Q3补充实验与硬件边界

- `prelocked_L3_phys`：0.02阈值受Pool-08观察影响，只能称为**事后固定阈值敏感性**；保留Top-25=`0.84`、Top-100 Spearman=`0.9308204`及`698/3814`合法等原数值。
- `prelocked_L3_devq`：阈值来自02+03**训练内预测**，不是OOF预锁定。
- `blind12_independent_gap8`：仅矩阵/掩码隔离，使用Pool-12预测定位零成本态，属于`oracle-informed`本地SA，不能称为独立盲发现。
- 上述三者均为**本地SA/8-bit预检**，不是SPQC。gap16真机只有一次10样本任务，Pool 08与Pool 12对**同一批10样本**使用不同合法掩码解码，并由同一`sample_index=0`命中。

## 四、封板关键数值

| 项目 | 正确值 | 解释 |
|---|---:|---|
| Q3历史基线合法最优 | `-14310` | 冻结矩阵的正确合法最优 |
| 历史硬件最低样本 | `-14306` | 数学能量正确，但违反独热约束 |
| `-14302` | — | 错误历史记录，源于旧汇总取最值表达式，不得作为最优能量。该数值也确实是历史矩阵的非最优合法档 |
| Q3 gap16合法最优 | `-17796` | Pool 08/12同一矩阵与同一真机样本批次 |
| 正式最优候选 | `13153 LaTiO2N` | 代理模型候选最优，不是已验证物理最优 |
| Q2/Q3正式预测违约度 | `0.009086168073952993` | 冻结Q23模型预测 |

## 五、仍需人工完成

官方04预测上传入口、文件名、表头、字段顺序、额外字段、编码、分隔符、3,703行要求、上传文件哈希、平台回执与最终提交状态仍为`UNVERIFIED`，详见 [audit/submission_format_check.md](audit/submission_format_check.md)。不得覆盖冻结的10列源文件。
