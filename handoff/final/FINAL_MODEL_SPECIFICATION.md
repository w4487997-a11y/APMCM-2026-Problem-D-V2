# APMCM 2026 Problem D — 唯一正式方法学与模型规格说明书 (`PlanC_C5__bag5`)

## 一、正式主模型与备选模型定型

| 角色 | 模型名称与版本 | 训练划分 | 特征维度 | 集成设置 | 序列化权重 (SHA-256 前16位) |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Q1 正式主模型 (`PRIMARY`)** | `PlanC_C5__bag5` (`q1_v2_planc_c5_bag5`) | `02` (`11,256` 行) | `74` | 5 种子 `(42, 1729, 31415, 2026, 777)`，`max_features=0.85` | `../v2/models/q1_v2_final.joblib` (`0d9fdcbf4b7148be`) |
| **Q2/Q3 正式主模型 (`PRIMARY`)** | `PlanC_C5__bag5` (`q23_v2_planc_c5_bag5`) | `02+03` (`15,225` 行) | `74` | 同上 | `../v2/models/q23_v2_final.joblib` (`c7c64f1657d5e4af`) |
| **Q1 零外部属性备选 (`BACKUP`)** | `PlanB_B2__single` (`q1_v2_planb_b2_single`) | `02` (`11,256` 行) | `3` | 单树 `seed=42`（纯序数 `(A,B,X)`） | `../v2/models/q1_v2_backup_b2.joblib` (`12b9e2f04bcd51fb`) |

### 为何正式主模型不替换为 `V21_A1_58d_bag7` 或 `V21_C5_bag7`？

1. **性能差异处于统计噪声平台期**：在 `02` 3 划分 Grouped CV (`42/1729/31415`) 上，`PlanC_C5__bag5` (`ALL_02 MAE = 2.1980`) 与 `V21_C5_bag7` (`2.1968`, `-0.0012`)、`V21_A1_58d_bag7` (`2.1964`, `-0.0016`) 仅相差千分之一量级 eV/atom。
2. **保护已执行的 Q2/Q3 SPQC-550 量子真机连续性**：所有 Q2 (`07/11`) 与 Q3 (`apmcm_q3_gap16_b6`) QUBO/Ising 矩阵均严格锁定 `q23_v2_final.joblib` 输出。替换主模型会导致真机已验证矩阵与预测分数脱钩；而维持 `PlanC_C5__bag5` 可使 `04/07/11/08/12` 全五池预测、12,932 行候选矩阵与真机 10 样本回执 100% 严格对齐。
3. **`V21_A1_58d_bag7` 的正式科学定位**：作为**特征受控冗余审计与精简对照证据**保留——证明 74 维模型比 58 维核心集多出的 16 维物理特征主要是高共线冗余（其中 8 维阴离子扩展列与 58 维 `A1` 相关 `0.89–1.00`），真正主导分类与低违约突破的是 17 维 `D4_p09_valence`（剔除则 MAE 恶化至 `2.3446`, Low-V MAE 恶化至 `8.3207`）与 `max_features=0.85` 子空间去相关集成。

---

## 二、伴随不确定性校准与对偶排序协议 (`PRIMARY` 外挂风险层)

在不改动 `PlanC_C5__bag5` 任何树权重、`V_hat` 输出与 QUBO 目标函数的前提下，直接提取冻结权重内 `head_estimators` 5 个随机种子的独立组装预测 $V_{\text{hat}, s}(x)$（$s=1..5$）：

1. **5 成员离散度与上界风控分数**：
   - 点预测主分数：`V_hat`（各子头跨 5 种子均值后再经 `assemble_violation(..., mode='standard')` 组装）；
   - 成员标准差：`v_std_5 = std_{s=1..5}(V_hat_s)`；
   - 伴随保守风控排名（**仅作辅助筛选/复核参照，不替代 `V_hat`**）：`aux_ucb_vstd5_a1 = V_hat + 1.0 * v_std_5` 与 5 种子经验 80 分位 `v_q80_5 = quantile_{0.80}(V_hat_1..5)`。
2. **归一化 Split Conformal 90% 区间（严格基于 `02` 五折 OOF 校准）**：
   - 标准化残差尺度 $\sigma(x) = \max(v_{\text{std},5}(x), 0.05)$；
   - `02` 三划分五折均值校准分位 `q90_norm = 12.556834`（非对称裁剪下界 $\ge 0$）：
     $$\text{PI}_{90\%}(x) = \left[\max\!\big(0,\; \hat{V}(x) - q_{90}^{\text{norm}} \sigma(x)\big),\;\; \hat{V}(x) + q_{90}^{\text{norm}} \sigma(x)\right]$$
   - **统计保证与独立校准区隔**：`02` 五折 OOF 区间边际覆盖 `89.99%`（宽度 `9.31` eV，`V_true<5` `81.23%`）属于**经验风险诊断**；严格 `fit -> cal -> eval` 独立校准实验（[independent_conformal_audit.json](uncertainty/independent_conformal_audit.json)）得到 `02` 三划分均值总体 `90.13%`（`V_true<5` `85.66%`）、`02+03` 独立验证总体 `89.75%`（`V_true<5` `80.70%`）。在 `02` 嵌套 15 折按 `(A,B)` 分组 CV 中，**`Shortlist_nested_selected`** 将 Top-1 平均后悔由 `0.9896` 降至 `0.7584`（`-23.4%`）且实现 `Top-50 overlap = 0.744` 零退化（[nested_02_top1_cv_summary.csv](evaluation/nested_02_top1_cv_summary.csv)）。

---

## 三、Q2 / Q3 量子优化规范边界

- **正式量子证据 (`PRIMARY`)**：Q2 `07/11`（105 spin）与 Q3 `a1_b6_g-3_u-1_b0_x2`（209 spin，`gap_lb=16`，SPQC 任务 `apmcm_q3_gap16_b6`）。所有 4 项真机任务全账本归档于 [spqc_hardware_ledger.csv](quantum/spqc_hardware_ledger.csv)，唯一作用在于验证硬件热力学可执行性与最优态可达性。
- **V2.2 预锁定与独立盲池验证（本地 SA / 8-bit 已测，未上真机）**：严格基于 `02+03` 先验阈值的 `prelocked_L3_phys`（`[0.02, 0.15, 0.80]`, `a4_b33_g-13_u0_b7_x1`, `gap_lb=16`）将原始 `V_hat` Top-25 重合率升至 **`0.84`**、`Spearman Top-100` 升至 **`+0.931`**，在 Kaiwu 公平 SA 预算下获 **`698/3,814`（`18.30%`）合法与 `1` 命中（`regret=0.0531 eV`）**；独立构建的 `blind12_independent_gap8` 获 **`1,070/3,840`（`27.86%`）合法与 `2` 命中 `13153`**。V2.1 `L3_a4_b32`（`gap_lb=20`）与 `v_cap=0.02`（`gap_lb=80`, 1.61% 合法率）列为 `SUPPLEMENTARY`，均未提交 SPQC 付费任务。
