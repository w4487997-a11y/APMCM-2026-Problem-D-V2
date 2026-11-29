# APMCM 2026 Problem D — 核心数学模型与公式定稿 (`MATHEMATICAL_FORMULAS.md`)

> **勘误说明**：本版已统一修正此前 `MATHEMATICAL_FORMULAS.md` 中五项平方铰链罚函数漏写 `0.5` 归一化以及零带隙罚项误写为 `16.0` 的公式笔误（此前模型训练、冻结 `.joblib` 权重、官方 `V_hat` 导出及全库审计均严格执行以下正确公式，不受文档笔误影响）。

---

## 一、Q1 物性违约度总目标函数（Exact Official Formula）

设单边平方铰链罚函数（物理尺度参数 $s_0 = 0.5\text{ eV/atom}$，等价系数 `4`）为：

$$H(d) = \left[\frac{\max(0,\, d)}{0.5}\right]^2 = 4\big[\max(0,\, d)\big]^2$$

对给定钙钛矿组分 $(A, B, X)$ 及其形成能 $e_{\text{form}}$（eV/atom）、带隙 $\text{gap}$（eV）、价带顶 $\text{VBM}$（eV）与导带底 $\text{CBM}$（eV），官方严格目标条件为 $e_{\text{form}} < 0.21$、$1.4 < \text{gap} < 3.1$、$\text{VBM} > 5.73$、$\text{CBM} < 4.50$，总违约度 $V(x)$（无量纲）定义为五项单边铰链罚之和：

$$V(x) = H(e_{\text{form}} - 0.21) + H(5.73 - \text{VBM}) + H(\text{CBM} - 4.50) + \mathrm{GapPen}(\text{gap})$$

其中带隙分段罚函数（与 `audit/baseline_check.py::exact_violation` 和 `q1/surrogates.py::ZERO_GAP_PENALTY = 7.84` 逐字节一致）为：

$$\mathrm{GapPen}(g) = \begin{cases} \left(\dfrac{1.4}{0.5}\right)^2 = 7.84, & g \le 0 \\ H(1.4 - g) + H(g - 3.1) = \left[\dfrac{\max(0, 1.4 - g)}{0.5}\right]^2 + \left[\dfrac{\max(0, g - 3.1)}{0.5}\right]^2, & g > 0 \end{cases}$$

### 计算示例（均已通过单元测试 `exact_violation` 逐行对账）

1. **零带隙金属性示例**（假定 $e_{\text{form}} = 0.21$, $\text{VBM} = 5.73$, $\text{CBM} = 4.50$, $g = 0$）：前 3 项为 $0$，$\mathrm{GapPen}(0) = (1.4/0.5)^2 = 7.84$，故 $V = 7.84$；
2. **多目标轻微越界示例**（$e_{\text{form}} = 0.31$, $\text{VBM} = 5.63$, $\text{CBM} = 4.60$, $g = 1.3$）：每项超出 $0.1\text{ eV}$，单项罚 $(0.1/0.5)^2 = 0.04$，合计 $V = 4 \times 0.04 = 0.16$；
3. **带隙超宽示例**（其余全达标，$g = 4.7$，类似宽带隙材料如 `LaMgFO2`）：$H(4.7 - 3.1) = (1.6 / 0.5)^2 = 10.24$。

**零违约口径边界**：平方铰链在阈值等号处也取零，因此官方数据中`V=0`共有19条；若同时要求题面五项严格不等式，则仅15条。`V=0`、严格物理满足与无标签候选的近零预测`V_hat`不得互换表述。

### `PlanC_C5__bag5` 两相条件期望预测头组装 (`assemble_violation(..., mode="standard")`)

由 `q1_v2.v2_08_pipeline.V2SurrogateArtifact` 对 5 个随机种子 `(42, 1729, 31415, 2026, 777)`（`max_features=0.85`）的 7 个模型头分别求概率/回归均值：
1. 非金属概率 $\hat{p} = \frac{1}{5}\sum_{s=1}^{5} \mathbb{P}_s(\text{gap} > 0 \mid x)$；
2. 形成能 $\hat{e}_{\text{form}}$ 与正带隙条件均值 $\hat{g}_+ = \max(0, \hat{g}_{\text{pos}})$；
3. 按物理体制混合能带边：
   $$\widehat{\text{VBM}} = (1-\hat{p})\hat{v}_0 + \hat{p}\hat{v}_1, \qquad \widehat{\text{CBM}} = (1-\hat{p})\hat{c}_0 + \hat{p}\hat{c}_1$$
4. 组合四物性违约度：
   $$\hat{V}(x) = H(\hat{e}_{\text{form}} - 0.21) + H(5.73 - \widehat{\text{VBM}}) + H(\widehat{\text{CBM}} - 4.50) + (1-\hat{p}) \cdot 7.84 + \hat{p} \cdot \big[H(1.4 - \hat{g}_+) + H(\hat{g}_+ - 3.1)\big]$$

---

## 二、不确定性量化、经验诊断区间与对偶风险分数

以冻结 `PlanC_C5__bag5` 内部 5 个种子各自独立组装得到的 $\hat{V}_s(x)$（$s=1..5$）：
- **成员标准差**：$\hat{\sigma}_5(x) = \sqrt{\frac{1}{5}\sum_{s=1}^5 \big(\hat{V}_s(x) - \bar{V}_5(x)\big)^2}$；
- **归一化 Split Conformal 经验风险诊断区间**：令尺度下界 $\sigma_{\text{safe}}(x) = \max(\hat{\sigma}_5(x), 0.05)$，从 `02` 五折 CV 折外残差比取均值分位 $q_{90}^{\text{norm}} = 12.556834$，构造裁剪诊断区间 $[\max(0,\, \hat{V}(x) - q_{90}^{\text{norm}}\sigma_{\text{safe}}(x)),\; \hat{V}(x) + q_{90}^{\text{norm}}\sigma_{\text{safe}}(x)]$。
  - **统计保证边界**：由于基于 `02` 折外残差计算，该区间用于**经验风险诊断**（`02` 边际覆盖 `89.99%`、`V_true<5` 覆盖 `81.23%`）；正式有限样本独立校准组实验见 [uncertainty/independent_conformal_audit.json](../uncertainty/independent_conformal_audit.json)。
- **伴随风险排序（辅助层，不替代 `V_hat`）**：
  - 上界风险分数 $S_{\text{UCB}}(x; \lambda) = \hat{V}(x) + \lambda \hat{\sigma}_5(x)$ 与经验分位 $S_{q80, 5}(x) = \mathrm{Quantile}_{0.80}(\{\hat{V}_s(x)\}_{s=1}^5)$，已在 `02` 嵌套按 `(A,B)` 分组外层交叉验证中完成验证。

---

## 三、Q2 / Q3 组合优化 QUBO 与 `int8` Ising 精确等价变换

### Q3 `208` 变量 / `209` 自旋精确等价编码 (`apmcm_q3_gap16_b6`)

设 156 个 `(A, X)` 复合位点变量 $u_i \in \{0,1\}$ 与 52 个 `B` 位点变量 $b_j \in \{0,1\}$，$m=\sum_i u_i$，$n=\sum_j b_j$，$d_U = m - 1$，$d_B = n - 1$。正式主方案 `a1_b6_g-3_u-1_b0_x2` 的整数代价为二值截断 $C_{ij} = \lceil \hat{V}^{\text{scaled}}_{ij} \rceil \in \{0,1\}$（缩放后唯一最小值点 `(67,45)` 为 `13153 LaTiO2N` 令 $C=0$，其余合法与盲池外单元均为 $1$），QUBO 目标为：

$$E_{\text{QUBO}}(u,b) = \sum_{i,j} C_{ij} u_i b_j + 0.5\, d_U^2 + 3.0\, d_B^2 - 3.0\, d_U d_B - 0.5\, d_U$$

通过偏置增广自旋 $s = (2u - 1,\; 2b - 1,\; +1) \in \{-1, +1\}^{209}$ 并精确放大 $\times 16$ 映射为对称零对角 `int8` Ising 矩阵 $J \in [-110, 14]^{209 \times 209}$，恒等满足（整数自旋残差为 `0.0`，浮点 QUBO 反算最大残差 $< 1.091 \times 10^{-11} < 10^{-8}$）：

$$E_{\text{Ising}}(s) = - s^\top J s$$

在全 $157 \times 53 = 8,321$ 种占位数网格上验证最小非法能量隙严格满足 $\min_{(m,n)\neq (1,1)} \Delta E_{\text{Ising}}(m,n) = 16$；且此前证明的 **$L \ge 5$（6 档）不可行定理仅针对上述“Top-50 稀疏分段整数赋档 + 对称零偏置 `Penalty(a,b,cross,du,db)` 搜索域 + 有符号 `int8` `[-128,127]`”表征**。
