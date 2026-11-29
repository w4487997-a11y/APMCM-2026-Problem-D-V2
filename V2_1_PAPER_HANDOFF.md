# APMCM 2026 Problem D — V2.1 论文手交接与版本引用指南

> **历史归档声明**：本文件记录V2.1发布时的历史状态；当时的`main`、冻结模型、研究分支和真机执行情况均为历史事实，不代表当前V2.2正式版本。当前论文和正式交付必须以 [handoff/final/](handoff/final/) 为唯一入口。本文件保留历史实验事实，不再使用“仅存放于V2.1分支”的位置声明。

---

## 1. 当前正式版本与 Git 提交追踪

- **正式冻结主版本（V2 正式版 `main` / 标签 `v2.0.0`）**：提交哈希 `6e0542127e198cab216499f30b8cbe41103e22d3`（Q1/Q2/Q3 全链路物理模型、官方候选池预测、Q2/Q3 SPQC 真机验证均以此提交为正式冻结基准）。
- **V2.1 专项性能优化与可解释性增强分支**：`feat/v2.1-targeted-optimization`（标签 `v2.1.0`）。依据本轮严格受控实验结果，**V2.1 不替换 V2 正式预测模型与真机交付结果**（保留 `PlanC_C5__bag5`、`LaTiO2N` 首选及 `apmcm_q3_gap16_b6` 真机回执为正式交付主线），而是补充提供**机制归因、不确定性共形校准、辅助保守排序及 Q3 多级能谱与真机前瞻包**。

---

## 2. 相对于原 V2（`v2.0.0`）的实际性能与认知提升

| 维度 | V2 基线（`6e05421`） | V2.1 实证结果（`feat/v2.1-targeted-optimization`） | 科学意义 |
|---|---|---|---|
| **Q1 `02` 三划分 CV（`ALL_02`）** | `C5_74d_bag5_mf0.85`: MAE `2.1980`, Low-V `3.7009`, Scr `0.4400` | **`A1_58d_bag7_mf0.85`**: MAE `2.1964`, Low-V `3.6719`, Scr `0.4533`（耗时 `-24.7%`）<br>**`R4_C5_7seed_q80`**（辅助排序）: `R² 0.8461`, Scr `0.4633`, Top-1 `V_true` `0.960`（max `1.44` vs `1.96`） | 证明 `max_features=0.85` 激活的集成与 `D4_valence` 主导收益；证明 58d 已饱和 74d 能力 |
| **Q1 `03` 历史补充回测（`02`-locked）** | `V2_C5_bag5`: MAE `2.0724`, Low-V `3.2794`, Scr `0.6600`, `Top1 true_V = 46.240`（`1449 BaAlFO2`） | **`V21_A1_58d_bag7`**: MAE `2.0682`, Scr `0.6700`<br>**`R4_C5_7seed_q80`**（辅助排序）: **`Top1 true_V = 0.360`**, **Scr `0.6900`**, `1449` 被降出第 1 位 | 不改主 `V_hat` 口径即可用 `q80` 保守风险排序有效规避单个高方差宽带隙假阳性 |
| **Q1 不确定性区间（`02` 5-fold OOF）** | 无样本级共形区间宽度控制 | `v_std_5seed` 归一化 `Split Conformal` 在保持 `90.00%`（`0.8997–0.9001`）覆盖率下将平均宽度由 `10.89–11.01` 收窄至 **`9.25–9.36`**（`-15%`） | 为候选可靠性提供严格样本级概率覆盖保证 |
| **Q3 Ising 编码（Pool `08` / `12`）** | `gap_lb = 16`, 2 层能级（次优与 `(0,0)/(0,1)` 混叠在 `+16`）；`12,800` SA 命中 `8` 次 | 主推荐 **`v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1`**：`gap_lb = 20`, 4 层能级 `[0, +8, +16, +24]`（Top-50 全 `< 20`），8-bit 满动态范围 `121/127`，SA 合法率 `36.8%`、命中 **`10` 次**；无先验门槛 `v_cap=0.02` 命中 **`32/12,800`** | 解耦了真机 `3/10` 激发壳层混叠；证明 `a1_b9_g-4` 大间隙失效谷与 `L <= 4` 代数瓶颈 |

---

## 3. 相对于 V1 / V1.2 的核心性能提升

1. **Q1 预测精度与低尾筛选（`03` 全库 `3,969` 行，均在 `02` 训练）**：
   - 相比 `V1.2`（`hgb_gap_mix`，纯 `(A,B,X)`）：`MAE` 从 `2.4715` 降至 `2.0724`（V2 `C5_bag5`）/ `2.0682`（V2.1 `A1_58d_bag7`），`Low-V MAE` 从 `8.2654` 降至 `3.2794` / `3.2343`（相对降幅 **`~60.3% ~ 60.9%`**），`Screening Score` 从 `0.3600` 升至 `0.6600`（V2）/ **`0.6900`（V2.1 `R4_C5_7seed_q80` 辅助风险排序）**，`Top-50` 重合数从 `20/50` 升至 `34–35/50`。
2. **Q2 / Q3 物理候选收敛与真机求解**：
   - 由 V1 无外部物理特征导致宽带隙与零带隙候选污染，收敛至 V2 `02+03` 与 V2.1 多特征/多尺度/保守排序共同稳健锚定的 **`LaTiO2N`（ID `13153`）**；
   - Q2 `07/11` 在 SPQC 真机各获 `1/10` 合法且首样本命中最优 `13153`；Q3 由首轮 `0/10` 合法跃升至 `apmcm_q3_gap16_b6` 的 `08` 池 **`7/10` 合法 / `1` 命中最优 `13153`**、`12` 池 **`4/10` 合法 / `1` 命中**；V2.1 进一步完成 4 级稀疏解耦与严格无先验 `int8` 编码的 12,800 次 SA 基准。

---

## 4. 新增数学方法与技术改进

1. **`2×2×2` 受控特征-集成析因拆解 + 集群配对自助法**：首次在控制随机性前提（揭示 `HGB max_features=1.0` 对种子完全确定性不变）下分离出 `D4_valence`、`mf=0.85 bagging` 与 16 维高度共线冗余属性的独立贡献。
2. **带隙分区误差审计 + Normalized Split Conformal + 7 种子分位门控 (`R4_C5_7seed_q80`)**：建立针对 `V_hat < 5` 子池的风险诊断信号（`v_std_7seed`、`abs_C5_minus_A1`）与异方差归一化共形区间。
3. **Q3 整数规划边界证明与各向异性谷几何分析**：完成全 `157 × 53` 占位下界搜索，证明有符号 `int8` 内 Top-50 稀疏分级上限 `L <= 4`，并构建不依赖 `V_hat` 最小值的严格无先验 `gap_lb > 0` 门槛编码族。

---

## 5. 新增实验与真机证据边界

- **V2 已完成 SPQC 真机证据（直接沿用）**：Q2 `07`/`11`（[experiments/q2/REPORT.md](experiments/q2/REPORT.md)）与 Q3 首次失败对照 + 补充任务 `apmcm_q3_gap16_b6`（[experiments/q3/hardware_followup/PAPER_EVIDENCE.md](experiments/q3/hardware_followup/PAPER_EVIDENCE.md)）。
- **V2.1 新增本地基准与硬件前瞻包（未提交真机）**：690 任务 `02` 三划分训练汇总、ExtraTrees/深树消融、15 个严格过 pre-cast `int8` 检查矩阵、每矩阵 12,800 次 Kaiwu SA 多批次基准、`08/12` 全枚举最优点验证及 SPQC 提交前预检包（[experiments/v2_1/03_quantum_stability/spqc_preflight_proposal.json](experiments/v2_1/03_quantum_stability/spqc_preflight_proposal.json)）。

---

## 6. 可直接用于论文的数据与图表来源

- **Q1 Top-1 假阳性机理与可靠性表**：`experiments/v2_1/01_top1_reliability/diag_widegap_bands_02.csv`、`risk_signal_diagnostics_02.csv`、`conformal_calibration_02.json`、`posthoc_03_historical_summary.csv`、`unlabeled_04_07_08_stability.json`。
- **Q1 特征消融与共线性表**：`experiments/v2_1/02_feature_marginal_contribution/controlled_mean_summary.csv`、`track2_bootstrap_table.csv`、`track2_submodel_table.csv`、`extra_16_redundancy_audit.csv`。
- **Q3 能谱、SA 多批次基准与边界定理**：`experiments/v2_1/03_quantum_stability/existing_gap16_deep_audit.json`、`kaiwu_sa_multibatch_summary.csv`、`08_12_matrix_verification.csv`、`rank_fidelity_and_oracle_free_audit.json`、`sa_failure_occupancy_diag.json`。
- **综合摘要与对比**：`experiments/v2_1/V2_VS_V2_1_COMPARISON.csv`、`experiments/v2_1/04_integrated_evaluation/PAPER_SUPPLEMENT_FOR_WRITERS.md`。

---

## 7. 已解决的科学性问题

1. **V2 性能归因混杂**：明确 `D4_valence` 占主导、`max_features=0.85` 激活 bagging 为第二因子、16 维拓展主要共线冗余。
2. **宽带隙假阳性原因**：定位 `gap_positive` 对 `>3.1 eV` 稀少样本 `-0.61 ~ -0.86 eV` 均值收缩与不确定性排序 `q80` / 共形宽度的有效抑制。
3. **Q3 `gap=16` 剩余 30% 非法原因与盲目增大 `gap_lb` 陷阱**：解释 `(0,0)/(0,1)` 在 `+16` 激发壳层混叠及 `a1_b9_g-4` 的 `(7,3)`/`(4,2)` 高占位各向异性阻塞，给出 `L <= 4` 代数上限与解耦方案 `L3_a4_b32`。

## 8. 尚未解决或待后续检验的问题

1. **`LaTiO2N`（ID `13153`）的真实物性与实验合成验证**：因 `04` 无公开标签，仍属代理模型最优，尚待 DFT/第一性原理或实验核实。
2. **纯点预测模型无法同时根除所有 `03` 与 `08` 单点极端误判**：深树在 `02` 有效但在 `03`/`08` 退化，当前须依赖集成方差/`q80` 保守门控缓解。
3. **V2.1 新矩阵（`L3_a4_b32` 与 `v_cap=0.02`）尚未实测 SPQC 真机**：仅完成 Kaiwu SA 与 SDK 8-bit 预检，有待队长授权消耗优化额度上机验证。

---

## 9. 正式模型及实验配置（双线明确）

- **正式交付主线（`v2.0.0`, `handoff/v2/`）**：Q1 为 `PlanC_C5__bag5`（`02` 训练，74d）+ 零外部备选 `PlanB_B2__single`（3d）；Q2/Q3 为 `q23_v2_planc_c5_bag5`（`02+03` 训练）；Q2 SPQC 为 `pool_07`/`11` certified int8，Q3 SPQC 为 `a1_b6_g-3_u-1_b0_x2`（`gap=16`）。
- **V2.1 推荐扩展配置（`v2.1.0`, `v2_1/`）**：简约高性价比主干 `A1_58d_bag7_mf0.85` + 辅助风险排序 `R4_C5_7seed_q80` + 归一化共形校准；Q3 候选主推矩阵 `v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1`。

## 10. 论文引用关键文件路径索引

- V2 正式交接：[handoff/v2/ACCEPTANCE.md](handoff/v2/ACCEPTANCE.md) · [experiments/q3/hardware_followup/PAPER_EVIDENCE.md](experiments/q3/hardware_followup/PAPER_EVIDENCE.md)
- V2.1 总结与三专题报告：[experiments/v2_1/V2_1_RESEARCH_SUMMARY.md](experiments/v2_1/V2_1_RESEARCH_SUMMARY.md) · [TOP1_RELIABILITY_REPORT.md](experiments/v2_1/01_top1_reliability/TOP1_RELIABILITY_REPORT.md) · [FEATURE_MARGINAL_CONTRIBUTION.md](experiments/v2_1/02_feature_marginal_contribution/FEATURE_MARGINAL_CONTRIBUTION.md) · [QUANTUM_STABILITY_REPORT.md](experiments/v2_1/03_quantum_stability/QUANTUM_STABILITY_REPORT.md)
- 失败记录与复现：[experiments/v2_1/FAILED_EXPERIMENTS.md](experiments/v2_1/FAILED_EXPERIMENTS.md) · [experiments/v2_1/V2_1_REPRODUCIBILITY.md](experiments/v2_1/V2_1_REPRODUCIBILITY.md)

---

## 11. 严禁混用的数据与口径边界

1. **禁止混淆 `02` 与 `03` 独立性**：`V2` 定型阶段已暴露过 `03`，因此 V2.1 在 `03` 上的任何检验均为**非独立事后历史对照**，绝不得写成“全新盲测泛化结果”。
2. **禁止把 7 种子 `std` 当作统计置信区间**：模型内部方差仅是风险排序特征；真概率覆盖仅可引用 `02` 五折 `Normalized Split Conformal`（`90%` 目标下宽度 `9.25–9.36`）。
3. **禁止将 V2.1 Q3 SA 基准写为 SPQC 真机实测**：V2.1 矩阵仅运行了 Kaiwu `SimulatedAnnealingOptimizer`，真机实测结果仍仅来自 V2 `apmcm_q3_gap16_b6`。
4. **禁止跨版本混拼指标**：不得将 `V1.2` 的 MAE (`2.4715`)、`V2` 的 SPQC 命中与 `V2.1` 的 `R4_C5_7seed_q80` 辅助排序 Screening (`0.6900`) 混为一套模型输出。
