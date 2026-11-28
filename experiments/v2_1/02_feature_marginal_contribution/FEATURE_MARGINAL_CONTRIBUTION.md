# Track 2: 特征工程边际贡献、集成与参数机制析因分解报告

---

## 1. 受控 `2 × 2 × 2` 析因分离（解决 V2 混杂归因）

V2 原先将 `A1`（58 维，单种子 `mf=1.0`）直接对比 `C5`（74 维，5 种子 `mf=0.85`），把**额外 16 维物理特征**、**多子空间列采样 bagging** 与 **`D4_valence`** 混杂在同一次跳跃中。V2.1 在 `02` 三划分（11,256 行，690 个种子-折任务）完成全受控消融（数据来源：[controlled_mean_summary.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/02_feature_marginal_contribution/controlled_mean_summary.csv)、[track2_bootstrap_table.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/02_feature_marginal_contribution/track2_bootstrap_table.csv)）：

| 受控对比组（均在 `ALL_02` 3-Split CV） | `MAE` | `R²` | `Low-V MAE` | `Screening` | 配对聚类自助法 `ΔMAE` & 三划分方向一致性 `P(<0)` |
|---|---:|---:|---:|---:|---|
| **`A_58d_single_mf1.0`** (`58d`, `k=1`, `mf=1.0`) | `2.2381` | `0.8411` | `3.7978` | `0.4367` | 基线参照 |
| `B_74d_single_mf1.0` (`74d`, `k=1`, `mf=1.0`) | `2.2422` | `0.8402` | `3.8373` | `0.4467` | vs A: `ΔMAE = +0.00392` (`P(<0)=[0.34, 0.84, 0.02]`) —— **单模型下 74d 反不如 58d** |
| **`E_58d_bag5_mf1.0`** (`58d`, `k=5`, `mf=1.0`) | `2.2381` | `0.8411` | `3.7978` | `0.4367` | vs A: **`ΔMAE = 0.00000`（数学完全恒等！）** |
| **`F_74d_bag5_mf1.0`** (`74d`, `k=5`, `mf=1.0`) | `2.2422` | `0.8402` | `3.8373` | `0.4467` | vs B: **`ΔMAE = 0.00000`（数学完全恒等！）** |
| **`C_58d_bag5_mf0.85`** (`58d`, `k=5`, `mf=0.85`) | `2.1996` | `0.8440` | **`3.6809`** | **`0.4567`** | vs A: **`ΔMAE = -0.03858`** (`P(<0)=[1.00, 1.00, 1.00]`, 3/3 划分全胜) |
| **`D_74d_bag5_mf0.85`** (V2 `C5` 复现) | `2.1980` | `0.8440` | `3.7009` | `0.4400` | vs C: `ΔMAE = -0.00164` (`P(<0)=[0.23, 0.98, 0.40]`), `ΔScr = -0.0093` |
| **`A1_58d_bag7_mf0.85`** (`58d`, `k=7`, `mf=0.85`) | **`2.1964`** | **`0.8442`** | **`3.6719`** | **`0.4533`** | 在 7 种子设置下 **58 维 `A1` 四项核心指标全面反超 74 维 `C5_bag7`** (`2.1968`, `3.6914`, `0.4433`) |

---

## 2. 关键机制发现一：`max_features=0.85` 是多随机种子 Bagging 生效的必要前提

- **方法学硬发现**：在 `scikit-learn HistGradientBoostingRegressor/Classifier` 默认 `max_features=1.0`（且 `subsample` 不可变）下，分箱阈值确定，改变 `random_state` **完全不产生随机性**。因此 `E_58d_bag5_mf1.0` 与 `A_58d_single_mf1.0`、`F_74d_bag5_mf1.0` 与 `B_74d_single_mf1.0` 在 11,256 行上逐预测完全相同（`ΔMAE = 0.00000`）。
- 真正带来 **`-0.0386`（58d）与 `-0.0441`（74d）大幅 MAE 下降**（三划分聚类自助法 `1.00 / 1.00 / 1.00` 一致改善）的机制，是 `max_features = 0.85` 激活随机特征子集分割后再对 `5–7` 个去相关树模型取均值。

---

## 3. 关键机制发现二：`D4_valence` 是最大有效收益来源，额外 16 维物理特征高共线接近冗余

### 3.1 `D4_valence` 独立去除消融（`C_noD4_57d_bag5` vs `D_74d_bag5_mf0.85`）

数据来源：[controlled_mean_summary.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/02_feature_marginal_contribution/controlled_mean_summary.csv) 与 [track2_submodel_table.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/02_feature_marginal_contribution/track2_submodel_table.csv)：
- 剔除 17 维 `D4_valence`（保持 `P01-P09 + stoich + bag5 + mf=0.85`）后：
  - `MAE` 从 `2.1980` 飙升至 **`2.3446`**（`ΔMAE = -0.14619`，三划分自助法 `1.00 / 1.00 / 1.00`）；
  - **`Low-V MAE` 从 `3.7009` 暴涨至 `8.3207`**（恶化 `+4.62 eV`）；
  - `Screening` 从 `0.4400` 暴跌至 **`0.3300`**（`Q2_NO2` 从 `0.7767` 跌至 `0.5100`）；
  - **`fold_pred_min_sd` 从 `0.1293` 恶化 4.6 倍至 `0.5969`**。
- **物理子模型根因**：剔除 `D4_valence` 使 **`positive_clf` AP 从 `0.8034` 崩塌至 `0.5799`**（`LogLoss 0.0805 → 0.1285`），并使绝缘体分支 `vbm` / `cbm` 低违约区 `Low-V MAE` 恶化近一倍（`0.417/0.398 → 0.712/0.722`）。化合价与电荷平衡才是区分野金属、锚定能带边的支配性物理特征。

### 3.2 额外 16 维特征逐组贡献与冗余共线性审计

1. **逐组控制对比（在 `A1` `58d` 基础上，来源 [extra_16_redundancy_audit.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/02_feature_marginal_contribution/extra_16_redundancy_audit.csv) 与 `controlled_mean_summary.csv`）**：
   - 在 `single mf=1.0` 下分别单独加入 `{P01 Z}`, `{P02 period}`, `{P04 weight}`, `{P08 Rahm}` 均落在 MAE `[2.2368, 2.2441]` 噪声区间（相对 `A1` `2.2381`），最高单项改善仅 `P08`（`-0.00125`，且筛选跌至 `0.4267`）；同时加入 `P01+P08`（66 维）在 `bag5 mf=0.85` 下给出 `MAE=2.1991`、相对 `58d_bag5`（`2.1996`）仅 `-0.00049` 且无一致三划分提升（`lt0=[0.17, 0.90, 0.53]`）。
2. **共线性审计揭示冗余机理**：
   - 全 71 维连续特征中共发现 **`34` 对** `|Spearman r| >= 0.90` 的高度共线特征对；
   - **8 维 `X` 阴离子衍生扩展列**（`X_period_mean/std`, `X_atomic_weight_std`, `X_rahm_mean/std`, `X_Z_mean/std`）与 `A1` 已有阴离子特征呈现 **`|r| = 0.8895 ~ 1.0000` 完全/近完全冗余**（例如 `X_period_mean/pop_std` 与 `anion_count_S` 相关性严格等于 `1.0`，因仅有 `S` 属于第 3 周期阴离子而 `N,O,F` 同属第 2 周期；`X_weight_pop_std` 与 `X_covalent_radius_pop_std` 为 `1.0`）；
   - **`P04` 原子量与 `P01` 原子序数高度同构**（`A`/`B` 端 `r = 0.99989 / 0.99991`），属于近似一对一重复列；
   - **唯一具备 ~25%–28% 非冗余独立信号的阳离子特征**是 `A/B_atomic_radius_rahm_pm`（与 `A1` 最大相关 `0.7497 / 0.7561`，与 `V_true` 负相关 `-0.272 / -0.221`）与 `A/B_atomic_number_Z`（`0.7406 / 0.7228`）。但因为已有 `covalent_radius` 与 `inner_4f/outer_d` 代理了大部分维度，在 5–7 种子 `mf=0.85` 集成下，`58d` 核心集（`A1`）已完全饱和了这部分性能，无需盲目堆砌高共线 `X` 扩展列。

---

## 4. 集成规模边际收益曲线（`k = 1, 3, 5, 7`, `max_features = 0.85`）

| 模型族 | `k=1` MAE (Scr) | `k=3` MAE (Scr) | `k=5` MAE (Scr) | `k=7` MAE (Scr) | 单次 Fit 成本 (`k=5 → 7`) |
|---|---:|---:|---:|---:|---|
| `58d (A1)` `mf=0.85` | `2.2254 (0.4567)` | `2.2038 (0.4567)` | `2.1996 (0.4567)` | **`2.1964 (0.4533)`** | `699s → 978s` (`+40%`) |
| `74d (C5)` `mf=0.85` | `2.2189 (0.4333)` | `2.2026 (0.4400)` | `2.1980 (0.4400)` | `2.1968 (0.4433)` | `928s → 1299s` (`+40%`) |

- 从 `k=1 → 3` 贡献了约 `75%` 的集成降误差红利；`k=3 → 5` 贡献约 `20%`；`k=5 → 7` 带来额外 `-0.0012` (`C5`) 到 `-0.0031` (`A1`) 的边际收益，且更重要的是为 Track 1 的 `v_std_7seed` 与 `q80` 保守风险排序提供更稳定的尾部方差估计（`58d bag7` 同时省去 16 维冗余列并比 `74d bag7` 节省 `24.7%` 训练耗时）。
