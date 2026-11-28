# APMCM 2026 Problem D — 核心数学模型与公式定稿 (`MATHEMATICAL_FORMULAS.md`)

## 一、Q1 物性违规总目标函数（Exact Formula）

对钙钛矿化合物 $(A, B, X)$（公式尺度参数 $0.5\text{ eV/atom}$ 隐含在目标值 `V` 定义中，官方标准 `exact_violation` 与 `assemble_violation(..., mode="standard")` 完全一致），定义结构与物理约束违规度：

$$V(x) = \big[\max(0,\, e_{\text{form}} - 0.21)\big]^2 + \big[\max(0,\, 5.73 - \text{VBM})\big]^2 + \big[\max(0,\, \text{CBM} - 4.50)\big]^2 + \mathrm{GapPen}(\text{gap})$$

其中带隙分段铰链罚项为：

$$\mathrm{GapPen}(g) = \begin{cases} 16.0, & g \le 0 \\ [\max(0,\, 1.4 - g)]^2 + [\max(0,\, g - 3.1)]^2, & g > 0 \end{cases}$$

### `PlanC_C5__bag5` 两相条件期望预测头组装

由 `q1_v2.v2_08_pipeline.V2SurrogateArtifact` 对 5 个随机种子 `(42, 1729, 31415, 2026, 777)`（`max_features=0.85`）的 7 个模型头分别求概率/回归均值：
1. 非金属概率 $\hat{p} = \frac{1}{5}\sum_{s=1}^{5} \mathbb{P}_s(\text{gap} > 0 \mid x)$；
2. 形成能 $\hat{e}_{\text{form}}$ 与正带隙条件预测 $\hat{g}_+ = \max(0, \hat{g}_{\text{pos}})$；
3. 按物理体制混合能带边：
   $$\widehat{\text{VBM}} = (1-\hat{p})\hat{v}_0 + \hat{p}\hat{v}_1, \qquad \widehat{\text{CBM}} = (1-\hat{p})\hat{c}_0 + \hat{p}\hat{c}_1$$
4. 代入两相组合惩罚（注意：不能直接按线性期望替代零带隙端 `16.0` 硬罚，正式管线采用 `(1-\hat{p})\cdot 16.0 + \hat{p}\cdot \mathrm{GapPen}(\hat{g}_+)` 组合方式——精确调用 `q1_v2.opt_harness.assemble_violation(parts, mode="standard")`）。

---

## 二、不确定性量化、归一化 Conformal 区间与对偶风险分数

以冻结 5 种子各自独立组装得到的 $\hat{V}_s(x)$（$s=1..5$）：
- **成员标准差**：$\hat{\sigma}_5(x) = \sqrt{\frac{1}{5}\sum_{s=1}^5 \big(\hat{V}_s(x) - \bar{V}_5(x)\big)^2}$；
- **归一化 Split Conformal（90% 边际目标）**：令尺度下界 $\sigma_{\text{safe}}(x) = \max(\hat{\sigma}_5(x), 0.05)$，从 `02` 五折 CV 校准残差比 $r_i = |\hat{V}(x_i) - V(x_i)| / \sigma_{\text{safe}}(x_i)$ 取经验分位 $q_{90}^{\text{norm}} = 12.556834$，得到裁剪预测区间：
  $$\text{PI}_{90\%}(x) = \left[\max\!\big(0,\, \hat{V}(x) - q_{90}^{\text{norm}}\sigma_{\text{safe}}(x)\big),\;\; \hat{V}(x) + q_{90}^{\text{norm}}\sigma_{\text{safe}}(x)\right]$$
- **对偶风险排序（辅助层，不替代 `V_hat`）**：
  - 上界风险分数 $S_{\text{UCB}}(x) = \hat{V}(x) + 1.0 \cdot \hat{\sigma}_5(x)$；
  - 经验 80 分位保守分数 $S_{q80, 5}(x) = \mathrm{Quantile}_{0.80}\big(\{\hat{V}_s(x)\}_{s=1}^5\big)$。

---

## 三、Q2 / Q3 组合优化 QUBO 与 `int8` Ising 精确等价变换

### Q3 `208` 变量 / `209` 自旋精确等价编码 (`apmcm_q3_gap16_b6`)

设 156 个 `(A, X)` 复合位点变量 $u_i \in \{0,1\}$ 与 52 个 `B` 位点变量 $b_j \in \{0,1\}$，$m=\sum_i u_i$，$n=\sum_j b_j$，$d_U = m - 1$，$d_B = n - 1$。正式主方案 `a1_b6_g-3_u-1_b0_x2` 的整数代价为二值截断 $C_{ij} = \lceil \hat{V}^{\text{scaled}}_{ij} \rceil \in \{0,1\}$（池内唯一最小值点 `(67,45)` 为 `13153 LaTiO2N` 令 $C=0$，其余合法与盲池外单元均为 $1$），QUBO 目标为：

$$E_{\text{QUBO}}(u,b) = \sum_{i,j} C_{ij} u_i b_j + 0.5\, d_U^2 + 3.0\, d_B^2 - 3.0\, d_U d_B - 0.5\, d_U$$

通过偏置增广自旋 $s = (2u - 1,\; 2b - 1,\; +1) \in \{-1, +1\}^{209}$ 并精确放大 $\times 16$ 映射为对称零对角 `int8` Ising 矩阵 $J \in [-110, 14]^{209 \times 209}$，恒等满足（浮点反算误差 $< 10^{-11}$，自旋整数残差严格为 `0.0`）：

$$E_{\text{Ising}}(s) = - s^\top J s$$

对所有非法占位组合 $(m,n) \neq (1,1)$，因 $C_{ij} \ge 0$ 且至多 1 个元素为 0，故至少激活 $\max(0, mn-1)$ 个正交叉惩罚，由此保证全 $157 \times 53 = 8,321$ 种占位的解析能量间隙严格满足 $\min_{(m,n)\neq (1,1)} \Delta E_{\text{Ising}}(m,n) = 16$。
