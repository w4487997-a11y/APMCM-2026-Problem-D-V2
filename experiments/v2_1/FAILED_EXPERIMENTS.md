# V2.1 失败实验、负向发现与工程缺陷拦截完整档案

> **科研诚信原则**：本文件如实记录 V2.1 研究过程中所有未达预期、反常退化或被拦截的方案与缺陷，绝不隐瞒负向实验。

---

## 一、Track 1（物理预测与 Top-1 可靠性）负向实验

1. **`V21_gap_deep_leaf3` 跨分布泛化失败（局部赢 `02`，全局输 `03` 与 `08`）**
   - **实验设置**：将 `gap_positive` 子模型从 V2 `GAP_LEAF10`（`min_samples_leaf=10`）改为深树高迭代（`min_samples_leaf=3, max_leaf_nodes=63, max_iter=350, lr=0.05, l2=0.1`），试图缓解宽带隙向下收缩。
   - **表象（`02` CV）**：`MAE` `2.1980 → 2.1954`、`Low-V MAE` `3.7009 → 3.6754`、`Top1 true_V` `1.134 → 0.400`。
   - **跨池检验失败**：在 `02`-locked 全量拟合后，于历史 `03` 上 `MAE` 退步（`2.0724 → 2.0766`）、`Top-5 Mean true_V` 从 `9.451` 恶化至 `19.772`、`Top-50` 中 `V > 20` 极端假阳性翻倍（`2 → 4`），且未把 `1449 BaAlFO2` 移出 Top-2；同时在 `08` 候选池把首选从 `LaTiO2N` 漂移至 `LiTiO2F`。**结论：否决该修改，不纳入推荐主模型。**
2. **`ExtraTrees`（`ET_gap`、`ET_clf`）与 HGB 混合均退化**
   - **实验结果**：[track1_extra_model_variants_02.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/01_top1_reliability/track1_extra_model_variants_02.csv) 显示，纯 `ET_gap` 正带隙 `MAE` 恶化至 `0.6585`（V2 `0.5759`），宽带隙偏差达 `-0.8382`；与 HGB `50/50` 混合使 `ALL_02 MAE` 退化至 `2.2032`、`Screening` 降至 `0.4267`（纯 `ET` 降至 `0.4000`）；引入 `ET_clf`（30%）后 `Screening` 降至 `0.4100`、`Top-5 Mean` 从 `0.881` 升至 `1.127`。**结论：在有序周期表物理特征上，`ExtraTrees` 非分箱随机切分明显劣于 `HGB`，明确淘汰。**
3. **`M2_regime_mix` 与物理差值 `R3_phys_gap_discrep` 负向/退化**
   - 将带隙和能带边按分类概率 `p` 先组合再套合页损失（`M2_regime_mix`）使 `Low-V MAE` 恶化至 `3.9006`（V2 `3.7009`）；而基于 `|(vbm_pos - cbm_pos) - gap_pos|` 的 `R3` 物理差值惩罚使 `MAE` 从 `2.1980` 恶化至 `2.2085–2.3154`（因两回归头在宽带隙区往往同向低估，差值信号与低违约误差几乎不相关，`AUROC=0.513`）。
4. **`band`（`vbm_pos - cbm_pos`）直接融合提升有限**
   - `M3_gap_band_blend` 虽能把 `Low-V MAE` 微降至 `3.6516`，但均导致 `Screening` 下降（`0.4400 → 0.4200–0.4367`）且未改善 `Top-1 true_V`（维持 `1.134`）。

---

## 二、Track 2（特征消融与集成机制）负向实验

1. **`HGB(max_features=1.0)` 多随机种子空转发现**
   - 在默认 `max_features=1.0` 下，运行 3/5 种子 Bagging（`E_58d_bag5_mf1.0`、`F_74d_bag5_mf1.0`）与单种子（`A_58d_single_mf1.0`、`B_74d_single_mf1.0`）**逐样本预测差异为 `0.00000`**，多核耗时白白放大 `5` 倍。
2. **额外 `16` 维属性（`P01/P02/P04/P08`）在受控条件下未贡献净增益**
   - 单模型下 `74d (B)` 反而比 `58d (A)` 劣 `0.0041 MAE`；`7` 种子 `mf=0.85` 下 **`58d (A1_58d_bag7_mf0.85)` 全面优于 `74d (C5_74d_bag7_mf0.85)`**（`MAE 2.1964 vs 2.1968`, `Low-V 3.6719 vs 3.6914`, `Scr 0.4533 vs 0.4433`），证实额外 16 维主要是高共线冗余（其中 8 维阴离子拓展列与 `A1` 相关 `0.89–1.00`）。

---

## 三、Track 3（Q3 量子编码与惩罚设计）负向实验与漏洞拦截

1. **直接线性 `V_hat` 与全局单调 `log1p` 无先验编码全军覆没**
   - 9 组参数（[rank_fidelity_comparison.csv](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/rank_fidelity_comparison.csv)）虽然维持了 `0.687–0.789` 的全局排序相关性，但全部出现**严重负能隙倒挂（`probe_gap = -108 ~ -148`）**，退火/硬件必然返回破坏独热的非法态。
2. **二值大间隙矩阵 `a1_b9_g-4_*`（`gap_lb = 16 ~ 32`）在 Kaiwu SA 中完全失效**
   - `v21_gap32_a1_b9_g-4_u-1_b1_x4` 等 4 组 `b=9, cross=-4` 配置尽管将理论最小非法间隙提高到 V2 的两倍（`32` vs `16`），但在 `5 批次 × 20 种子 = 12,800` SA 样本中**合法率仅 `0.000 ~ 0.0015`，最优命中 `0/12,800`**。占位审计（[sa_failure_occupancy_diag.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/03_quantum_stability/sa_failure_occupancy_diag.json)）表明 B/A 耦合比达 `9:1` 且沿 `(u,b) ≈ (4b,b)` 产生平坦各向异性峡谷，样本集体冻结于 `(7,3)@+224`、`(6,3)@+224`、`(4,2)@+128` 等高占位亚稳谷。
3. **稀疏 Top-50 多级编码在 `L >= 5` 不可行（代数瓶颈）**
   - 穷举整数规划证明 `L=5` 所需最小 `max|J| = 174 > 127`，`0` 组参数可在保证全占位 `gap > 0` 的同时装入有符号 `int8`。
4. **先验阈值 `v_cap >= 0.05` 导致基态简并**
   - `v_cap = 0.05/0.10/0.25` 虽然覆盖部分 Top-50 排序，但因多个候选均被截断为 `cost=0`，造成最优平局 `5 ~ 29` 个，无法唯一锁定 `LaTiO2N`。
5. **拦截静默 `int8` cast 溢出缺陷（`v21_gap16_a1_b4_g-2_u-1_b-1_x2`）**
   - 初版候选导出函数先 `.astype(np.int8)` 后校验 `int8_matrix()`，导致 `a1_b4_g-2` 放大 `x2` 后（`max|J|=210 > 127`）静默二补码回绕，表现出虚假 `gap=16` 与 `+40,660` 异常基态能量，SA 样本全落于 `(85,22)@-42,840`。V2.1 已修正为**转换前断言浮点边界**并永久删除该溢出 CSV，同时将此检查写入单元测试 `test_v2_1.py`。
6. **Kaiwu SDK 8-bit 精度函数对 `np.int8` 与 `np.int64` 的 `dtype` 差异**
   - 当公因子 `multiplier < 1.0`（如 `0.25` 的 `L2_x4` 矩阵）时，`kw.preprocess.adjust_ising_matrix_precision` 对 `int8` 数组会触发不相等异常（`sdk_precheck_int8=False`），而按平台提交规范使用 `int64` 加载时正常通过（`sdk_precheck_int64=True`）；`multiplier=1.0` 的 `L3_x1` / `L4_x1` 则对两种 `dtype` 均严格通过。
