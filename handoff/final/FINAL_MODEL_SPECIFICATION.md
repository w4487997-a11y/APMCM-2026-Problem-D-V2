# APMCM 2026 Problem D — 唯一正式方法学与模型规格说明书 (`PlanC_C5__bag5`)

## 一、正式主模型与备选模型定型

| 角色 | 模型名称与版本 | 训练划分 | 特征维度 | 集成设置 | 序列化权重 (SHA-256 前16位) |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Q1 正式主模型 (`PRIMARY`)** | `PlanC_C5__bag5` (`q1_v2_planc_c5_bag5`) | `02` (`11,256` 行) | `74` | 5 种子 `(42, 1729, 31415, 2026, 777)`，`max_features=0.85` | `../v2/models/q1_v2_final.joblib` (`0d9fdcbf4b7148be`) |
| **Q2/Q3 正式主模型 (`PRIMARY`)** | `PlanC_C5__bag5` (`q23_v2_planc_c5_bag5`) | `02+03` (`15,225` 行) | `74` | 同上 | `../v2/models/q23_v2_final.joblib` (`c7c64f1657d5e4af`) |
| **Q1 零外部属性备选 (`BACKUP`)** | `PlanB_B2__single` (`q1_v2_planb_b2_single`) | `02` (`11,256` 行) | `3` | 单树 `seed=42`（纯序数 `(A,B,X)`） | `../v2/models/q1_v2_backup_b2.joblib` (`12b9e2f04bcd51fb`) |

### 为何正式主模型不替换为 `V21_A1_58d_bag7` 或 `V21_C5_bag7`？

1. **性能差异处于统计噪声平台期**：在 `02` 3 划分 Grouped CV (`42/1729/31415`) 上，`PlanC_C5__bag5` (`ALL_02 MAE = 2.1980`) 与 `V21_C5_bag7` (`2.1968`, `-0.0012`)、`V21_A1_58d_bag7` (`2.1964`, `-0.0016`) 仅相差千分之一量级的无量纲违约度 MAE。
2. **保护已执行的 Q2/Q3 SPQC 真机连续性**：所有 Q2 (`07/11`) 与 Q3 (`apmcm_q3_gap16_b6`) QUBO/Ising 矩阵均严格锁定 `q23_v2_final.joblib` 输出。替换主模型会导致真机已验证矩阵与预测分数脱钩；而维持 `PlanC_C5__bag5` 可使 `04/07/11/08/12` 全五池预测、12,932 行候选矩阵与真机 10 样本回执 100% 严格对齐。
3. **`V21_A1_58d_bag7` 的正式科学定位**：作为**特征受控冗余审计与精简对照证据**保留——证明 74 维模型比 58 维核心集多出的 16 维物理特征主要是高共线冗余（其中 8 维阴离子扩展列与 58 维 `A1` 相关 `0.89–1.00`），真正主导分类与低违约突破的是 17 维 `D4_p09_valence`（剔除则 MAE 恶化至 `2.3446`, Low-V MAE 恶化至 `8.3207`）与 `max_features=0.85` 子空间去相关集成。

---

## 二、伴随不确定性校准与对偶排序协议 (`PRIMARY` 外挂风险层)

在不改动 `PlanC_C5__bag5` 任何树权重、`V_hat` 输出与 QUBO 目标函数的前提下，直接提取冻结权重内 `head_estimators` 5 个随机种子的独立组装预测 $V_{\text{hat}, s}(x)$（$s=1..5$）：

1. **5 成员离散度与上界风控分数**：
   - 点预测主分数：`V_hat`（各子头跨 5 种子均值后再经 `assemble_violation(..., mode='standard')` 组装）；
   - 成员标准差：`v_std_5 = std_{s=1..5}(V_hat_s)`；
   - 伴随保守风控排名（**仅作辅助筛选/复核参照，不替代 `V_hat`**）：`aux_ucb_vstd5_a1 = V_hat + 1.0 * v_std_5` 与 5 种子经验 80 分位 `v_q80_5 = quantile_{0.80}(V_hat_1..5)`。
2. **归一化 `02` OOF 经验诊断区间（90% 目标）**
   - 标准化残差尺度 $\sigma(x) = \max(v_{\text{std},5}(x), 0.05)$；
   - 无标签池使用 `02` 三划分五折诊断分位的均值 `q90_norm = 12.556834`，下界截到零。
     $$\text{PI}_{90\%}(x) = \left[\max\!\big(0,\; \hat{V}(x) - q_{90}^{\text{norm}} \sigma(x)\big),\;\; \hat{V}(x) + q_{90}^{\text{norm}} \sigma(x)\right]$$
   - `02` OOF 总体/真低尾经验覆盖为 `89.99%/81.23%`，没有独立校准保证。组隔离 `fit -> cal -> eval` 的独立 Split Conformal 实验分别测得 `02` 的 `90.13%/85.66%` 和 `02+03` 的 `89.75%/80.70%`。两类覆盖率的适用范围均限于各自评估数据。`04` 的旧 CSV 范围标记 `CALIBRATED_02_OOF_NORM_SPLIT_CONFORMAL` 仍指 OOF 诊断。[方法和分位边界](paper/MATHEMATICAL_FORMULAS.md)
   - 外折信息参与了全局 OOF 预测与 shortlist 构造，原归档 `0.9896 -> 0.7584 (-23.4%)` 的 Top-1 改善主张已撤回并标记为 `INVALID_FOR_STRICT_NESTED_CLAIMS`。`03` 风险排序仅作历史回顾。

---

## 三、Q2 / Q3 量子优化规范边界

- **正式量子证据 (`PRIMARY`)**：Q2 `07/11`（105 spin）与 Q3 `a1_b6_g-3_u-1_b0_x2`（209 spin，`gap_lb=16`，SPQC 任务 `apmcm_q3_gap16_b6`）。所有 4 项真机任务全账本归档于 [spqc_hardware_ledger.csv](quantum/spqc_hardware_ledger.csv)，记录约束满足与已知代理最优的可达性。前三项任务的设备与平台 ID 缺证，只有 gap16 确认使用 SPQC-550。08/12 共用同一批10条样本和同一命中 `sample_index=0`。
- **V2.2补充编码（仅本地SA/8-bit预检）**：`prelocked_L3_phys`的0.02阈值在观察Pool-08低尾后采用，属于事后固定阈值敏感性（`Top-25=0.84`、`rho_top100=0.931`、`698/3814`合法、1命中）；`prelocked_L3_devq`阈值来自02+03训练内预测而非OOF；`blind12_independent_gap8`在Pool-12矩阵/掩码上隔离，但用`pool12.scaled`定位零成本最优，属于oracle-informed编码（`1070/3840`合法、2命中），不能表述为独立盲发现。以上均未提交SPQC。
