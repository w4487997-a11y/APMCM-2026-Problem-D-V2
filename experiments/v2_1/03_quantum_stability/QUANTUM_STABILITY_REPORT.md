# Track 3: Q3 量子优化编码稳定性、不可行域间隙与真实硬件前瞻分析报告

> **重要声明**：本报告严格隔离于 V2.1 独立分支 `feat/v2.1-targeted-optimization`。所有本地评估均采用官方 Kaiwu SDK `SimulatedAnnealingOptimizer` 与精确整数规划核验；**V2.1 研究阶段未向 SPQC 真机提交任何付费或采样任务（`spqc_submission_executed_in_v2_1 = false`）**，仅形成完整的授权前提交提案。

---

## 1. 对现有 `gap=16` (`a1_b6_g-3_u-1_b0_x2`) 的深度机制审计

### 1.1 为何 V2 基线 `gap=4` 全军覆没而 `gap=16` 实现 `7/10` 合法与 `1/10` 命中最优

对比 V2 两次 SPQC 真机结果（[existing_gap16_deep_audit.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/existing_gap16_deep_audit.json)、[spqc_preflight_proposal.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/spqc_preflight_proposal.json)）：

1. **V2 基线 (`a1_b8_g-3_u0_b0_x1`, `max|J|=94`, `gap_lb=4`)**：
   - 全局唯一合法最优 `LaTiO2N`（ID `13153`）位于 Ising 能量 `-14,310`。
   - **能级倒挂陷阱**：所有 `8,111` 个次优合法态 `(1,1)` 位于 `-14,302`（`+8`），而 `52` 个 `(A,X)` 空选非法态 `(0,1)` 位于更低的 **`-14,306`（`+4`）**。
   - **真机实测结果**（`08` 与 `12` 共用同批 10 样本）：`0/10` 合法；最低两个样本均落在 `(0,1)@-14306`，其余分布于 `(0,0)@-14298`、` (1,0)@-14278` 及高占位簇 `(24,0)`、` (34,0)`。
   - **SA 本地验证（7,680 样本）**：距最优 `32` 单位以内的 `4,324` 个低能样本中，出现 `62` 个 `(0,1)@+4`、`2` 个 `(0,0)@+12`、`4` 个 `(2,1)@+12` 与 `1,575` 个 `(2,1)@+20`。

2. **V2 补齐真机方案 (`a1_b6_g-3_u-1_b0_x2`, `max|J|=110`, `gap_lb=16`)**：
   - 通过引入非对称偏移 `u_shift = -1`、减小 `b=6` 并放大 `x2`，将 `(0,1)`、` (0,0)`、` (2,1)` 全部抬升至 **`+16`（`-17,780`）**，将 `(1,0)` 抬升至 `+48`。
   - **真机实测表现**：Pool `08` 返回 **`7/10` 合法、Sample 0 直接命中唯一最优 `LaTiO2N`（`-17,796`）**；Pool `12`（盲测子池映射）对应 `4/10` 合法与 `1/10` 命中最优。
   - **剩余 `3/10` 真机非法样本的精确成因**：对 `decoded_spqc_samples.csv` 逐条解码证实，这 3 个非法样本全部落在 **`E = -17,780 = E_opt + 16`**（即 Sample 1 为 `(0,0)` 双空选，Sample 3、4 为 `(0,1)` 单 B 占位）；同时另外 6 个合法次优样本同样全部紧贴 `-17,780`。这说明 `a1_b6_g-3_u-1_b0_x2` 将 **`8,111` 个次优合法态与 `52` 个 `(0,1)`、`1` 个 `(0,0)` 全部压缩进同一第一激发能壳层（`+16`）**，从最优态翻转单个 `(A,X)` 变量或添加一个 `(A,X)` 变量所需的单比特翻转能垒仅为 `opt_flip_0_1 = opt_flip_2_1_min = 16`。

---

## 2. 全约束整数惩罚参数空间搜索与“大间隙反而退化”的物理机制

在固定二值截断代价 `cost = ceil(V_hat)`（唯一零代价为最优，其余 `1`）及 `int8` 硬限 `[-128, 127]` 下，全搜索共检出 **`118` 组满足 `global_illegal_gap_lb >= 16` 的可行配置**，理论最大下界达 **`gap_lb = 32`**（如 `a1_b9_g-4_u-1_b1_x4`，`max|J| = 40`）。

然而，Kaiwu SDK 多批次标准退火基准（`5 批次 × 20 种子 = 12,800 样本/矩阵`，[kaiwu_sa_multibatch_summary.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/kaiwu_sa_multibatch_summary.csv)）揭示了一个违反直觉的关键事实：

| 候选矩阵 | 惩罚参数 | `max\|J\|` | `gap_lb` | `missing_u` | `missing_b` | `empty` | SA 合法率 (`08`) | SA 最优命中 (`08`, `12,800`样本) | Top-10 合法率 (`08`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `v2_gap16_a1_b6_g-3_u-1_b0_x2` | `a1_b6_g-3_u-1_b0_x2` | 110 | 16 | 16 | 48 | 16 | **40.1% ± 3.2%** | **8 (5/5 批次)** | **90.2% ± 3.3%** |
| `v21_gap32_a1_b9_g-4_u-1_b1_x4` | `a1_b9_g-4_u-1_b1_x4` | 40 | **32** | 32 | 128 | 32 | **0.15% ± 0.33%** | **0 (0/5 批次)** | 1.0% ± 2.2% |
| `v21_gap24_a1_b9_g-4_u-1_b1_x3` | `a1_b9_g-4_u-1_b1_x3` | 30 | 24 | 24 | 96 | 24 | **0.0%** | **0 (0/5 批次)** | 0.0% |
| `v21_gap16_a1_b9_g-4_u-1_b1_x2` | `a1_b9_g-4_u-1_b1_x2` | 20 | 16 | 16 | 64 | 16 | **0.0%** | **0 (0/5 批次)** | 0.0% |
| `v21_gap32_a1_b9_g-4_u-1_b0_x4` | `a1_b9_g-4_u-1_b0_x4` | 44 | **32** | 32 | 144 | 48 | **0.0%** | **0 (0/5 批次)** | 0.0% |

### 为何 `gap=32` (`a1_b9_g-4`) 在 SA 中完全失效？

对 `v21_gap32_a1_b9_g-4_u-1_b1_x4` 的样本占位分布审计（[sa_failure_occupancy_diag.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/sa_failure_occupancy_diag.json)）表明，样本并未停留在低代价 `(0,1)` 或 `(0,0)`，而是集体卡死在高占位峡谷 **`(7,3)@+224` (419 次)、`(6,3)@+224` (308 次)、`(4,2)@+128` (259 次)、`(3,2)@+128` (120 次)**：
- 因为 `a=1, b=9, cross=-4` 沿 `u = (m-1) ≈ 4(n-1) = 4b` 方向出现近似消去（`u² + 9b² - 8ub` 的负定趋势需靠高占位 `cost` 才拉回正值），同时 B 组二次惩罚（`4×9 = 36`）与 A 组（`4×1 = 4`）比值高达 **9:1**。
- 在单自旋翻转热力学演化中，一旦多选出几个 B 变量，B 组会先冻结在高耦合势阱里，迫使 U 组沿 `(u,b) ≈ (3b+1, b)` 发生长程协同补偿才能下山，从而冻结在 `+128` 到 `+320` 的高能量非法亚稳谷中。
- **核心结论**：`gap_lb`（全球下界）只是热力学可行性的必要条件，惩罚耦合各向异性与低能峡谷几何形态决定退火器能否真正走到 `(1,1)` 盆地。

---

## 3. 排序保真度（Rank-Fidelity）对比：稀疏先验编码 vs 严格无先验（Oracle-Free）编码

我们严格区分 **“利用验证集已知 `V_hat` 排序信息的多级稀疏编码（Oracle-Informed）”** 与 **“完全不知晓候选池最小值及排序分布的物理门槛编码（Strictly Oracle-Free）”**，并在 `int8` 约束下建立了代数分辨率上限结论（[rank_fidelity_comparison.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/rank_fidelity_comparison.csv)、[rank_fidelity_and_oracle_free_audit.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/rank_fidelity_and_oracle_free_audit.json)）。

### 3.1 严格无先验（Oracle-Free）连续/单调编码的失败边界

- **直接缩放线性 `V_hat` 与 `log1p(beta * V_raw)` 单调压缩**（固定 `lambda ∈ [1.01, 8.0]`，先浮转再量化到 `int8`）：虽然合法集 Spearman `rho` 达 **`0.722 ~ 0.789`**，但全部 9 个变体在所有占位探测上 **`probe_gap` 为 `-108` 至 `-148`（严重倒挂）**，退火/真机必然优先输出非法态；且除 `log1p(99*V)_lam2` 外，合法最优自身出现 `16 ~ 333` 个简并平局。
- **原因**：`int8`（`max|J| <= 127`）无法同时以足够动态范围编码 `8,112` 个跨尺度 `V_hat`（`0.009 ~ 48+` eV/atom）与 `156 × 52` 独热惩罚项。

### 3.2 严格无先验固定物理门槛编码（Oracle-Free Fixed Threshold `v_cap`）的正定突围

通过设定物理工程安全阈值 `v_cap`（不依赖池内最小 `V_hat` 或排序分布，对 `V_hat > v_cap` 饱和截断），我们在 `v_cap <= 0.25` eV/atom 区间发现了一系列**数学证明对全 `8,321` 种占位严格 `gap_lb > 0` 的 `int8` 矩阵**：
- **`v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10`（唯一无先验最优保留）**：`V_cap = 0.02` eV/atom，全池仅 `1` 个 `cost=0` 候选、`4` 个 `cost=1` 候选、`8,107` 个饱和 `cost=2` 候选；`gap_lb = 80`（`missing_u = 80, empty = 80, missing_b = 400`），**保持 `08` 与 `12` 唯一最优为 `LaTiO2N`**。在 Kaiwu SA `12,800` 样本测试中，**以 `32` 次最优命中（5/5 批次均值 `6.4` 次/批）创造全场最高最优命中数**，但其代价比是整体合法率降至 `1.61% ± 0.21%`（因为 `(a=1, b=9, cross=-5)` 具有强烈漏斗特性，仅将最优极邻域压向零能态，而常规态易落在 `(0,1)@+80` 与 `(3,2)@+320/+400`）。进一步尺度测试（[kaiwu_scale_sensitivity.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/kaiwu_scale_sensitivity.csv)）证明从 `x1`（`max|J|=12` -> `31` 命中）到 `x10`（`max|J|=120` -> `26` 命中，`7,680` 样本对照）命中数稳定保持高水平，说明高命中源自其耦合结构本身而非绝对温标倍数。
- **`v_cap >= 0.05` 的结构局限**：虽然能覆盖 Top-50 的 `24% ~ 58%`（`rho = 0.067 ~ 0.103`），但因 `0` 级落入 `5 ~ 29` 个候选，导致基态发生简并平局（`ties = 5 ~ 29`），无法锁定唯一 `LaTiO2N`。

### 3.3 先验知情（Oracle-Informed）稀疏 Top-50 多级阶梯在 `int8` 中的精确代数上限

当保留 Top-50 排序、仅用 `L` 级整数代价（`cost=0` 为最优，`1..L-1` 分层覆盖 Top-2..50，`cost=L` 饱和其余 `8,062` 候选），我们穷举求解器给出了 `int8` 动态范围（`max|J| <= 127`）的严格可行性定理：

| 分级数 `L`（合法能级数 `L+1`） | Top-50 可行 `int8` 参数组数 | 最小可达 `max\|J\|` | 最高可缩放 `gap_lb` 代表 | Top-50 内部排序表现（`08` 合法集） |
|---:|---:|---:|---:|---|
| `L = 1` (2 级) | 3,943 | 9 (`a1_b9_g-4_u-2_b2_x1`) | 32 | 退化为 V2 二值 |
| `L = 2` (3 级) | 1,572 | 28 (`a3_b28_g-11_u1_b5_x1`) | **32** (`x4`, `max|J|=112`) | Top-1 独一，Top-2..50 统一 `+32`，其余 `+64` |
| **`L = 3` (4 级)** | **298** | 70 (`a3_b25_g-11_u2_b3_x1`) | **20** (`a4_b32_g-13_u-1_b6_x1`) | **Top-1 (`0`), +8 (`24`个), +16 (`25`个), +24 (`8,062`个)**；前3层均 `< gap_lb=20`！ |
| `L = 4` (5 级) | 26 | 125 (`a4_b33_g-14_u1_b5_x1`) | 12 | Top-1 (`0`), +8/`16`个, +16/`16`个, +24/`17`个, +32/`8062`个 |
| **`L = 5` (6 级)** | **0（严格不可行）** | **174 (`> 127`)** | 无解 | **证明代数瓶颈**：`L>=5` 无法在不破坏正定隙的前提下装入有符号 `int8` |

---

## 4. 多批次本地 SA 稳定性对照与 Kaiwu SDK 8-bit 精度机制发现

在 [kaiwu_sa_multibatch_summary.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/kaiwu_sa_multibatch_summary.csv)（每矩阵 `12,800` 样本）与 [08_12_matrix_verification.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/08_12_matrix_verification.csv) 中，优选候选表现如下：

1. **`v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1`（主推荐平衡型多级编码）**：
   - **能谱优势**：合法集呈现 4 个清晰台阶 `[(0, 1), (8, 24), (16, 25), (24, 8062)]`；而最低非法占位间隙为 **`gap_lb = 20`**（`missing_u = 20, empty = 20, missing_b = 104, double_u = 20, double_b = 160`）。也就是说，**所有 Top-50 次优合法样本均严格低于任何非法态门槛（`0, 8, 16 < 20`）**，从物理能谱上消除了 V2 `gap=16` 中次优合法态与 `(0,1)/(0,0)` 完全重合的混叠！
   - **Kaiwu 8-bit 精度满秩**：`max|J| = 121`（`|h_u|_max = 121, |h_b|_max = 72`），Kaiwu 官方精度函数给出 **`multiplier = 1.0, precision = 8 bits`**，`int64` 与 `int8` 输入预检均严格通过；Pool `08` 与 Pool `12` 均精确枚举验证唯一最优 `LaTiO2N`（`-25,764`）。
   - **SA 实测稳定性**：Pool `08` 合法率 **`36.80% ± 4.04%`**（与 V2 `40.07% ± 3.17%` 接近），**最优命中 `10 / 12,800`（`4/5` 批次有命中，高于 V2 的 `8` 次）**。
2. **`v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4`（高合法间隙对照型）**：
   - `gap_lb = 32`（V2 的 2 倍），`08/12` 唯一最优均为 `-27,304`，SA 最优命中 **`10 / 12,800`（`5/5` 批次全命中）**，Top-10 合法率 `45.6% ± 10.9%`；但总合法率较低（`6.46% ± 1.81%`），且需注意 Kaiwu SDK 对该矩阵的预检特征（见下）。
3. **关键工程审计发现（SDK `dtype` 敏感性与溢出防护）**：
   - **Kaiwu SDK 8-bit 精度函数对 `np.int8` 存在缩放敏感现象**：对于公因子不为 1 的合法矩阵（如 `x4` 放大后 `bw_mult = 0.25` 的 `v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4`），传入 `dtype=int64` 时 `adjust_ising_matrix_precision(..., bit_width=8)` 原样返回通过（与 `spqc_runner.py` 做法一致），但传入 `dtype=int8` 时返回 `int8_ok=False`；而 **`multiplier = 1.0` 的 `L3` 与 `L4` 矩阵在 `int64` 与 `int8` 下双双通过**。
   - **拦截了一起静默 `int8` cast 回绕缺陷**：早期测试中对已有 `max|J|=105` 的 `a1_b4_g-2_u-1_b-1` 执行 `x2` 放大时因先 `.astype(np.int8)` 再断言导致 `210` 回绕为正最优 `+40,660`（并在 SA 中崩溃至 `(85,22)@-42,840`）。V2.1 已将检查修正为先断言浮点矩阵边界 `int8_matrix(mat_f)` 再强转 `int8`，并写入自动化单元测试永久拦截此类隐患。

---

## 5. SPQC 真实量子硬件提交前预检包（待人工授权）

根据 `spqc_preflight_proposal.json` 汇总与本轮 209-spin 本地授权校验（`kw.license.verify_license(209)` 通过，历史 V2 账面参考余量在 `apmcm_q3_gap16_b6` 完成后为 `155` optimization 余额）：

- **主推荐真机候选任务**：`apmcm_v21_q3_L3_08`（矩阵 `v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1.csv`，SHA-256 `d03b9298ccf688918fb10cb534923634391eebb2f40600202dcde947ba6e1124`，209 spin，8-bit 满动态范围 `121/127`，`gap_lb = 20`，同时校验 `08` 与 `12` 唯一最优）。
- **备选对照 1（大间隙检验）**：`apmcm_v21_q3_L2_08`（`v21_sparse_top50_L2_a3_b28_g-11_u1_b5_x4.csv`，`gap_lb = 32`）。
- **备选对照 2（严格无先验物理门槛）**：`apmcm_v21_q3_free02`（`v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10.csv`，`gap_lb = 80`，SA 32/12,800 命中）。
- **执行状态**：**当前尚未提交任何新真机任务，严格等待用户明确批准后方可执行。**
