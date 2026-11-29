# APMCM 2026 Problem D — 核心数学模型与公式定稿 (`MATHEMATICAL_FORMULAS.md`)

> **勘误说明**：本版已统一修正此前 `MATHEMATICAL_FORMULAS.md` 中五项平方铰链罚函数漏写 `0.5` 归一化以及零带隙罚项误写为 `16.0` 的公式笔误（此前模型训练、冻结 `.joblib` 权重、官方 `V_hat` 导出及全库审计均严格执行以下正确公式，不受文档笔误影响）。

---

## 一、Q1 物性违约度总目标函数（Exact Official Formula）

按[官方数据字段说明](../../../2026%20APMCM%20Problem%20D/date/README_数据集说明.md)和题面第 2 页，`e_form` 是形成能，`gap`、`vbm`、`cbm` 分别是带隙、价带顶和导带底，四者原字段均标为 eV。每项偏差用同单位的尺度 $s_0=0.5\,\mathrm{eV}$ 归一化，所得罚值及总违约度 $V$ 均无量纲。以偏差的数值写单边平方铰链为：

$$H(d) = \left[\frac{\max(0,\, d)}{0.5}\right]^2 = 4\big[\max(0,\, d)\big]^2$$

对给定钙钛矿组分 $(A, B, X)$，官方严格目标条件为 $e_{\text{form}} < 0.21$、$1.4 < \text{gap} < 3.1$、$\text{VBM} > 5.73$、$\text{CBM} < 4.50$，总违约度 $V(x)$ 定义为五项单边铰链罚之和：

$$V(x) = H(e_{\text{form}} - 0.21) + H(5.73 - \text{VBM}) + H(\text{CBM} - 4.50) + \mathrm{GapPen}(\text{gap})$$

题面第 3 页 Note 2 的带隙罚对原始有符号带隙直接求值。令 $g$ 为带隙的 eV 数值。

$$\mathrm{GapPen}(g) = H(1.4 - g) + H(g - 3.1).$$

$g=0$ 时下限罚为 $7.84$、上限罚为零。如果真值输入 $g<0$，下限罚 $\big[(1.4-g)/0.5\big]^2$ 大于 $7.84$。例如 $g=-0.5$ 时带隙罚为 $14.44$。官方已公开带标签的 `02/03` 共 15,225 行，带隙最小值均为 0。真值计算直接使用原字段。相关实现见 [浮点真值计算](../../../q1/violation.py)及 [十进制独立对账](../../../audit/baseline_check.py)。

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

代理头按训练带隙 $g>0$ 与其补集分组。由于已公开训练标签无负值，补集均为 $g=0$，其带隙罚固定为 $7.84$。$\max(0,\hat g_{\mathrm{pos}})$ 将正带隙条件回归输出限制在非负域。真值公式保留原始有符号 $g$。

---

## 二、不确定性量化、经验诊断区间与对偶风险分数

以冻结 `PlanC_C5__bag5` 内部 5 个种子各自独立组装得到的 $\hat{V}_s(x)$（$s=1..5$）：
- **成员标准差**：$\hat{\sigma}_5(x) = \sqrt{\frac{1}{5}\sum_{s=1}^5 \big(\hat{V}_s(x) - \bar{V}_5(x)\big)^2}$；
- **归一化 OOF 诊断区间（90% 目标）**。令 $\sigma_{\text{safe}}(x)=\max(\hat{\sigma}_5(x),0.05)$。每个留出折使用其余 OOF 折残差比的线性 90 分位，汇报总体及子组经验覆盖。无标签池诊断区间沿用三个划分五折分位的均值 $q_{90}^{\text{norm}}=12.556834$，形如 $[\max(0,\,\hat V-q_{90}^{\text{norm}}\sigma_{\text{safe}}),\,\hat V+q_{90}^{\text{norm}}\sigma_{\text{safe}}]$。[OOF 归档](../uncertainty/conformal_02_validation.json)
- **独立 Split Conformal 对照**。组隔离 `fit/cal/eval` 使用同一拟合模型在校准组取分位，在独立评估组计覆盖。`02` OOF 总体/真低尾经验覆盖为 89.99%/81.23%。对照实验的对应值为 `02` 90.13%/85.66%、`02+03` 89.75%/80.70%。OOF 数字仅表征经验表现。独立实验也只报告指定划分的实测覆盖，90% 为目标，低尾、单个材料和无标签池均无覆盖保证。[独立校准实验](../uncertainty/independent_conformal_audit.json)
- **伴随风险排序（辅助层，不替代 `V_hat`）**：
  - 上界风险分数 $S_{\text{UCB}}(x; \lambda) = \hat{V}(x) + \lambda \hat{\sigma}_5(x)$ 与经验分位 $S_{q80, 5}(x) = \mathrm{Quantile}_{0.80}(\{\hat{V}_s(x)\}_{s=1}^5)$ 保留为辅助历史诊断。旧嵌套评价因外折信息泄漏已撤回（`INVALID_FOR_STRICT_NESTED_CLAIMS`），`03` 风险重排为非独立历史回顾。正式候选按冻结 `V_hat` 排序。

---

## 三、Q2 / Q3 组合优化 QUBO 与 `int8` Ising 精确等价变换

### Q3 `208` 变量 / `209` 自旋精确等价编码 (`apmcm_q3_gap16_b6`)

设 156 个 `(A, X)` 复合位点变量 $u_i \in \{0,1\}$ 与 52 个 `B` 位点变量 $b_j \in \{0,1\}$，$m=\sum_i u_i$，$n=\sum_j b_j$，$d_U = m - 1$，$d_B = n - 1$。正式主方案 `a1_b6_g-3_u-1_b0_x2` 的整数代价为二值截断 $C_{ij} = \lceil \hat{V}^{\text{scaled}}_{ij} \rceil \in \{0,1\}$（缩放后唯一最小值点 `(67,45)` 为 `13153 LaTiO2N` 令 $C=0$，其余合法与盲池外单元均为 $1$），QUBO 目标为：

$$E_{\text{QUBO}}(u,b) = \sum_{i,j} C_{ij} u_i b_j + 0.5\, d_U^2 + 3.0\, d_B^2 - 3.0\, d_U d_B - 0.5\, d_U$$

通过偏置增广自旋 $s = (2u - 1,\; 2b - 1,\; +1) \in \{-1, +1\}^{209}$ 并精确放大 $\times 16$ 映射为对称零对角 `int8` Ising 矩阵 $J \in [-110, 14]^{209 \times 209}$。采用如下能量约定。

$$E_{\text{Ising}}(s) = - s^\top J s$$

gap16 的整数证书给出两池合法最优 $-17796$。同一批 10 条 SPQC 自旋的整数回算能量与回执的最大差为 `0.0`。[gap16 证书](../../../experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/certificate.json) · [样本对账](../../../experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/pool_08/spqc_hardware/spqc_summary.json)

历史 Pool 12 浮点映射另有两项残差。SDK 哈密顿量与直接 Ising 计算的最大差为 `1.0913936421275139e-11`。加回 `bias` 和 `offset` 后的 QUBO 最大回算差为 `5.3583804060508555e-12`。两项均低于该浮点审计的 `1e-8` 容差。[历史 Pool 12 映射](../../../experiments/q3/pool_12/ising_mapping.json)

在全 $157 \times 53 = 8,321$ 种占位数网格上验证最小非法能量隙严格满足 $\min_{(m,n)\neq (1,1)} \Delta E_{\text{Ising}}(m,n) = 16$；且此前证明的 **$L \ge 5$（6 档）不可行定理仅针对上述“Top-50 稀疏分段整数赋档 + 对称零偏置 `Penalty(a,b,cross,du,db)` 搜索域 + 有符号 `int8` `[-128,127]`”表征**。
