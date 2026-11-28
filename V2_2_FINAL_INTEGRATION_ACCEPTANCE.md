# APMCM 2026 Problem D — V2.2 Final Integration 验收总结报告 (`V2_2_FINAL_INTEGRATION_ACCEPTANCE.md`)

> **版本隔离与交付定位**：本工作区 `apmcmdq1-v2.2`（分支 `feat/v2.2-final-integration`）严格独立于 V1 仓库（`apmcmdq1`，严格只读）、V2 正式版（`apmcmdq1-v2` / `main` @ `6e0542127e198cab216499f30b8cbe41103e22d3` / 标签 `v2.0.0`）以及 V2.1 专项研究分支（`apmcmdq1-v2.1` / `feat/v2.1-targeted-optimization` @ `4ca52a8eb5f23712864242bfe79f58ef055e4e1e` / 标签 `v2.1.0` @ `355735ed0d01f6002879e403b34f071c74866076`）。本轮未合并至 `main`，未生成 `v2.2.0` 标签，亦未提交任何 SPQC 真机付费任务。

---

## 一、全 16 项交付验收逐一答复

1. **V1 / V2 / V2.1 保护核验**：通过 [final_acceptance_report.json](experiments/final_integration/final_acceptance_report.json) 与 [v22_pretask_baseline.json](file:///C:/Users/diana/.gemini/antigravity/brain/ffcf4f37-4dc8-4a45-89cc-d0fe1357dc92/scratch/v22_pretask_baseline.json) 对照，V1 (`6c1590955c4fdfa9875640a119996888cb31a4e2`, 既定 8 条 porcelain 与核心 SHA-256)、V2 `main` (`6e054212`) 与 V2.1 (`4ca52a8e`) 均 **100% 保持原状、零改动** (`repository_protection_audit = PASS`)。
2. **最终统一采用的主模型与备选方案**：唯一正式主模型定型为 **`PlanC_C5__bag5`**（74 维：`P01-P09` + `D4_p09_valence`，5 种子 `(42, 1729, 31415, 2026, 777)` `max_features=0.85`：`02`-only 权重 `q1_v2_final.joblib` 用于 Q1 `04`；`02+03` 重训权重 `q23_v2_final.joblib` 用于 Q2/Q3 `07/11/08/12`），配套零外数应急备选 `PlanB_B2__single` (`q1_v2_backup_b2.joblib`)。决策依据见 [FINAL_MODEL_SPECIFICATION.md](handoff/final/FINAL_MODEL_SPECIFICATION.md) 与 [formal_model_selection_evidence.json](experiments/final_integration/formal_model_selection_evidence.json)。
3. **为什么不将 `PlanC_C5__bag5` 替换为 `V21_A1_58d_bag7` 或 `V21_C5_bag7`**：在 `02` 3 划分 CV 上，`PlanC_C5__bag5` (`MAE=2.1980`) 与 `V21_C5_bag7` (`2.1968`)、`V21_A1_58d_bag7` (`2.1964`) 差异仅 `0.0012–0.0016` eV；保持 `PlanC_C5__bag5` 可使 `04/07/11/08/12` 全池预测与已实测的 Q2 (`07/11`) 及 Q3 (`apmcm_q3_gap16_b6`) SPQC 真机矩阵保持 `100%` 连续性。`A1_58d_bag7` 作为特征共线精简对照证据写入正文与附录。
4. **Conformal 校准与双排名风控如何在 V2.2 落地**：直接提取正式冻结权重内部 `head_estimators` 5 个种子的成员方差 $\hat{\sigma}_5$（不修改任何模型权重与 `V_hat`）。在 `02` 5 折 CV 上计算归一化 Split Conformal（90% 边际目标），并与 `aux_ucb_vstd5_a1 = V_hat + 1.0 * v_std_5` 和 5 种子 `q80` 共同导出至 [handoff/final/uncertainty/](handoff/final/uncertainty/)。
5. **模型精度、Conformal 区间覆盖与双排名共识核心数据**：
   - `02` 3 划分 CV (`ALL_02`)：V1.2 `hgb_gap_mix` MAE `2.6331` / Low-V `8.8016` / Scr `0.2500` → **`PlanC_C5__bag5` MAE `2.1980` / Low-V `3.7009` / Scr `0.4400`**（去 `D4_valence` 退化至 `2.3446 / 8.3207 / 0.3300`）。
   - `02` 5 折归一化 Conformal（5 种子 `PlanC_C5__bag5`）：边际覆盖 **`89.99%`**（均值未裁剪宽度 **`9.31` eV**，非归一化 `10.94` eV）；低违约条件覆盖率 **`V_true < 5`: `81.23%`**、**`V_hat < 5`: `81.93%`**（[conformal_02_validation.json](handoff/final/uncertainty/conformal_02_validation.json)）。
   - `03` 历史非独立回测（已标 `NON_INDEPENDENT_HISTORICAL_03`）：`PlanC_C5__bag5` MAE **`2.0724`** / Low-V `3.2794` / Scr `0.6600`；官方 `V_hat` Top-1 为 `1449 BaAlFO2` (`V_true=46.24`)，伴随 5 种子 `aux_UCB_Vstd5_a1` (`rank=3`) 与 `aux_5seed_q80` (`rank=2`) 均将其降位，Top-1 真实违约降至 **`0.3600`**（`18479 LaZrNO2`）。
   - 全部 5 个无标签池（`04/07/11/08/12`）：**官方 `V_hat`、5 种子 `UCB`、5 种子 `q80` 三重一致排名 `13153 LaTiO2N` 第 1**（`04` 90% 诊断区间 `[0.000, 0.637]`）。
6. **特征消融关键定量结论**：`D4_p09_valence` 贡献最大单步跃迁；`HGB(max_features=1.0)` 对 `random_state` 完全确定，必须启用 `max_features=0.85` 才能使多随机种子集成降低 `MAE -0.0386 ~ -0.0441`；74 维中多出的 16 维物理特征存在 34 组高相关对（8 维 `X` 扩展列与 `A1` 相关 `0.89–1.00`）。
7. **Q2 / Q3 正式量子 evidence (`PRIMARY`) 与 V2.1 扩展 (`SUPPLEMENTARY`) 分级**：Q2 `07/11`（SPQC 各 `1/10` 首样本命中 `13153 @ -10510 / -11238`）及 Q3 `apmcm_q3_gap16_b6`（`a1_b6_g-3_u-1_b0_x2`, `gap_lb=16`, `08` `7/10` 合法 `1` 命中 & `12` `4/10` 合法 `1` 命中 `-17,796`）保持 **`PRIMARY`**；V2.1 `L3_a4_b32` (`gap_lb=20`, SA `10/12,800`), `L2_x4` (`gap_lb=32`, SA `10/12,800`) 及 `v_cap=0.02` (`gap_lb=80`, SA `32/12,800`, 合法率 `1.61%`) 仅完成本地 SA 与 SDK 预检，定为 **`SUPPLEMENTARY`**；`a1_b9_g-4_*`（`0` 命中）与 `deep_leaf3` / `ExtraTrees` 等明确 **`REJECTED`**。
8. **Q3 固定门槛 `v_cap=0.02` 的独立性审计结果**：构建代价时不使用 `13153` 身份与池最小值，但在策略选择上属于观察 `08` 低尾规模与 `v_cap >= 0.05`（产生 5–29 个平局）之后的事后选定固定门槛（SA 合法率 1.61%），故定性为 `FIXED_THRESHOLD_EXPLORATORY`，严禁写成无条件生产通解。
9. **$L \ge 5$ 不可行定理的严格表述域**：穷举规划证明严格限定于**“在对称零偏置有符号 `int8` `[-128,127]` Ising 矩阵参数化下，Top-50 稀疏 $L$ 级分段整数代价映射”**（$L=5$ 所需 `min max|J| = 174 > 127`），不排斥按位分解或更高位宽编码。
10. **P0-01 至 P0-06 全部口径冲突与数据修复清单**：完整对账见 [p0_conflict_reconciliation.csv](handoff/final/evaluation/p0_conflict_reconciliation.csv)——包括 P0-01 五层认知边界、P0-02 `03` 非独立标注、P0-03 边际 vs 条件 Conformal 与双排名隔离、P0-04 整数 `0.0` / 浮点 `<1e-8` / SDK `int8 vs int64` 差异、P0-05 Q2 `07 direct_int8` 去重样本 **`3,516`** (`11.66%` vs 名义 `3,840`)、以及 P0-06 Task `1880` (`50 vs 39`)、`L3/L4` **`4/5` 批次命中**与 **4 项已完成的 SPQC 任务**及非核实单任务扣费说明（`159->155`）。
11. **统一交付入口结构**：全部正式结果集中归档于 [handoff/final/](handoff/final/)（`README.md`, `FINAL_ACCEPTANCE.md`, `FINAL_MODEL_SPECIFICATION.md`, `FINAL_MANIFEST.json`, `OUTPUT_HASHES.json`, `predictions/`, `uncertainty/`, `quantum/`, `evaluation/`, `reproducibility/`, `paper/`），共 `34` 项校验文件。
12. **论文撰稿交接主文件**：论文手可直接以 [handoff/final/paper/FINAL_PAPER_HANDOFF.md](handoff/final/paper/FINAL_PAPER_HANDOFF.md) 为统一准绳，并搭配 [FINAL_RESULTS_TABLE.csv](handoff/final/paper/FINAL_RESULTS_TABLE.csv)、[MATHEMATICAL_FORMULAS.md](handoff/final/paper/MATHEMATICAL_FORMULAS.md)、[SCIENTIFIC_CLAIMS_REGISTER.md](handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md) 与 [LIMITATIONS.md](handoff/final/paper/LIMITATIONS.md)。
13. **端到端验收与自动化测试实测通过状态**：
    - `v2_2.final_acceptance`: **`PASS`**（`34` 交付物哈希校验、`6` 份预测 CSV 重放 `max_diff = 0.0`、security/file-size `< 50 MB` over `891` files、`repository_protection_audit = PASS`）
    - `audit.v2_acceptance`: **`PASS`**（V2 基线 + V1.2 归档一致性）
    - `audit.v12_acceptance`: **`PASS`**
    - `unittest` 全套单元测试：**`tests/` (`14/14 OK`) + `experiments/q1_v2/tests/` (`28/28 OK`) + `v2_2.test_final_integration` (`6/6 OK`) = `48/48 PASS`**
    - `kaiwu_precheck_v22.py`: **`PASS`**（`license 209` + 7 矩阵 `int64_ok=True`，`L2_x4` `int8_ok=False` 其余 `True`，`spqc_submitted=False`）
14. **SPQC 硬件提交状态**：`spqc_submission_executed_in_v2_2 = false`（零付费提交）；待授权前预检提案归档于 [spqc_hardware_proposal_v22.json](handoff/final/quantum/spqc_hardware_proposal_v22.json)。
15. **Git 推送与远程对齐状态**：提交并仅推送独立分支 `feat/v2.2-final-integration` 至 `https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2.git`，通过短路径浅克隆核验远程 SHA-256 与本地一致；原 `main` (`v2.0.0`)、`v2.1.0` 与 V1 仓库完全不动。
16. **待人工最终确认合并与打标事项**：如审阅认可本报告及 [handoff/final/](handoff/final/)，请授权决定是否将 `feat/v2.2-final-integration` 合入 `APMCM-2026-Problem-D-V2` `main` 并打标签 `v2.2.0`，以及是否需额外执行 `apmcm_v21_q3_L3_08` 等 SPQC 对比验证。
