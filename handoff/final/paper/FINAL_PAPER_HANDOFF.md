# APMCM 2026 Problem D — V2.2 论文手统一终版交接指南 (`FINAL_PAPER_HANDOFF.md`)

> **使用声明**：本文件为 V2.2 Final Integration 为论文撰稿人整理的**唯一正式入口**。凡正文引用的模型规格、预测表格、不确定性区间、Q2/Q3 量子实测回执及统计边界，请一律以本文件及其链接的 [handoff/final/](../) 确定性产物为准，不再分别拼接 V1 / V2 / V2.1 的历史零散表述。

---

## 一、全题主线与统一叙事骨架

1. **Q1（钙钛矿物理违约度代理建模与机制解析）**：
   - 官方任务以五项结构/带隙/能带边平方铰链违约度 `V`（基准阈值 `e_form<0.21`、`1.4<gap<3.1`、`VBM>5.73`、`CBM<4.50`）作为预测目标，以 `02`（`11,256` 行）为唯一独立内部划分验证集（三套按 `(A,B)` 分组五折 CV `42/1729/31415`），以 `03`（`3,969` 行）作为非独立历史回测基准（已显式披露），并对无标签池 `04`（`3,703` 行）给出盲测预测。
   - **正式主模型**：**`PlanC_C5__bag5`**（74 维特征：类别 `(A,B,X)` + `P01-P09` 元素表 + 6 维化学计量 + 17 维 `D4_p09_valence`；7 个物理体制头分治预测再两相混合组装；5 随机种子 `max_features=0.85` 集成），配套零外部表应急备选 `PlanB_B2__single`（`3` 维纯组成序数）。
   - **物理机理突破（V2 + V2.1 受控消融）**：相比 V1.2 `hgb_gap_mix`，`02` 3 划分 CV `MAE` 从 `2.6331` 降至 **`2.1980`**（`-16.5%`）、`Low-V MAE` 从 `8.8016` 降至 **`3.7009`**（`-58.0%`）、`Screening Score` 从 `0.2500` 升至 **`0.4400`**（`+76%`）；历史 `03` 回测 `MAE` 由 `2.4715` 降至 `2.0724`、`Screening` 由 `0.3600` 升至 `0.6600`。V2.1 受控 `2×2×2` 消融证明：
     - **核心物理因素**：17 维价电子/电荷平衡与电子奇偶性特征 `D4_valence` 是主导提升源——剔除该组即刻导致 `02 MAE` 恶化 `+0.1462` 至 `2.3446`、`Low-V MAE` 恶化至 `8.3207`、正带隙分类 `AP` 由 `0.8034` 崩塌至 `0.5799`。
     - **核心算法发现**：默认 `HistGradientBoosting(max_features=1.0)` 对 `random_state` 完全确定性，5 种子 `mf=1.0` 与单种子逐样本恒等（`ΔMAE=0.00000`）；唯有启用 **`max_features=0.85`** 才解锁列子空间去相关增益（`ΔMAE = -0.0386 ~ -0.0441`）。
     - **核心冗余纠偏**：74 维相较 58 维核心（`A1`）多出的 16 维物理特征共线性极高（8 维 `X` 扩展列与 `A1` 相关 `0.89–1.00`，`P04` 与 `P01` 相关 `0.9999`），因此 `A1_58d_bag7` 在 `02` 上可取得 `MAE=2.1964`（`-0.0016` 边际差）且节省约 `24.7%` 训练耗时。V2.2 将 `A1_58d_bag7` 定位为精简冗余对照，`PRIMARY` 仍坚守 `PlanC_C5__bag5` 以确保 Q2/Q3 SPQC 硬件链 100% 连续。

2. **Top-1 可靠性、嵌套 CV 风控与 Conformal 区间界定（V2.2 科学加固）**：
   - 在完全不修改 `PlanC_C5__bag5` 主分数 `V_hat` 与 QUBO 目标函数的前提下，直接读取冻结权重内 5 个成员头的单模型组装方差 $\hat{\sigma}_5$（`v_std_5`）与正带隙概率离散度 $\hat{\sigma}_p$；首先在 `02` (`seed=42`) 上完成头级归因诊断：正带隙分类 `AP=0.8024, AUC=0.9591, Brier=0.0152, ECE=0.0125`，但在 `16` 个严重低违约误筛（`V_hat<5` 且 `V_true>10`）中，`8` 个来自金属误判、`5` 个来自 `VBM/CBM`、`3` 个来自宽/窄带隙阈值误判。
   - **02 嵌套按 `(A,B)` 分组五折 Top-1 交叉验证（15 个外层折，内层固定规则参数）**：官方 `V_hat_baseline` 平均 Top-1 后悔为 `0.9896`（最坏外折 `3.240`，`Top-5=1.0217`，`Top-50 overlap=0.744`）；内层优选 `UCB_nested_selected` 为 `0.7936`（`Top-5=1.0649`），`Quantile_nested_selected` 为 `0.7584`（`Top-5=1.0750`），而 **`Shortlist_nested_selected`（仅重排前 $K$ 短名单，保留全部 $K$ 名之外次序）将平均 Top-1 后悔降至 `0.7584`（`-23.4%`）、最坏外折微降至 `3.230`、`Top-5` 真实 `V` 改善至 `0.9569` 且实现 `Top-50 overlap=0.744` 零退化**。将经内层 CV 选定的固定规则（`Shortlist_K25_ws1.0_wp5` / `Shortlist_K50_ws0.5_wp5`）直接检验于非独立历史 `03` 集：`q1_v2_final.joblib` 官方 `V_hat` 原选 `1449 BaAlO2F`（`V_true=46.24`），短名单重排自动将其降位（`rank=3/2`）并推举 **`18479 LaZrO2N`**（`V_true=0.3600`）；而在全部 5 个无标签池 `04/07/11/08/12` 上，**官方 `V_hat`、`UCB`、`q80` 与 `Shortlist` 均一致锁定 `13153 LaTiO2N` 为第 1**（`04`: `0.009173`，`07/11/08/12`: `0.009086`）。
   - **OOF 经验风险诊断 vs 严格独立 Split Conformal（`90%` 目标）**：`02` 5 折 OOF 折外残差校准属于**经验风险诊断**（边际覆盖 `89.99%`、宽度 `9.31` eV，`V_true<5` 为 `81.23%`、`V_hat<5` 为 `81.93%`）；在真正独立 `fit -> cal -> eval` 三分割 Split Conformal（[independent_conformal_audit.json](../uncertainty/independent_conformal_audit.json)）下，`02` 3 划分均值总体覆盖率为 **`90.13%`**（`V_true<5=85.66%`、`V_hat<5=86.74%`），`02+03` 独立验证总体 **`89.75%`**（均值宽 `9.65` eV，`V_true<5=80.70%`、`V_hat<5=75.61%`，含全部 7 类阴离子分面覆盖）。

3. **Q2 / Q3 组合优化、先验保序编码与独立 12 盲池验证**：
   - **Epistemic 与真值重合边界（[pool_truth_boundary.csv](../evaluation/pool_truth_boundary.csv)）**：`07`（`2,704` 行）与 `02+03` 有 **`2,175` 行重合**（未见 `529` 行即盲池 `11`）；`08`（`8,112` 行）与 `02+03` 有 **`6,525` 行重合**（未见 `1,587` 行即盲池 `12`）；`04` 与 `11/12` 重合为 **`0`**，且 **`13153 LaTiO2N` 本身在所有池中均无公开真值标签**（DFT/实验待验）。
   - **Q2（104 变量 / 105 自旋 `certified_int8`）**：QUBO-Ising 浮点残差 $< 10^{-8}$、整数回算误差 `0.0`；`07` 主池 SPQC `apmcm_d_v2_q2_07` **`1/10` 合法首样本命中 `13153`（`-10,510`）**；`11` 盲池 SPQC `apmcm_d_v2_q2_11` **`1/10` 首样本命中 `13153`（`-11,238`）**。`07 direct_int8` SA 返回样本数为去重后 **`3,516`**（`410/3,516 = 11.66%`，名义 `3,840`）。
   - **Q3（208 变量 / 209 自旋与 SPQC 账本）**：完整 4 项真机任务登记于 [spqc_hardware_ledger.csv](../quantum/spqc_hardware_ledger.csv)（前 3 项由 SDK 1.4.3 提交，`platform_task_id` 与 `device` 字段未回传标注 `NULL_UNEXPOSED_BY_SDK_1_4_3`；第 4 项 `apmcm_q3_gap16_b6` 任务 ID `84480e66fc1a4e279ee0c4127e45d9a6` 运行于 `SPQC-550`，单次演化 `9.464 ms` / 平台耗时 `28 s` / SDK 轮询 `36 s`，同批 `10` 样本在 `08` 掩码下 `7/10` 合法且命中 `13153 @ -17,796`、在 `12` 盲池掩码下 `4/10` 合法且命中 `13153 @ -17,796`）。
   - **V2.2 预锁定多级 Q3 保序与独立 `12` 盲池验证（[q3_rank_fidelity_benchmark.csv](../quantum/q3_rank_fidelity_benchmark.csv) · [q3_kaiwu_fair_budget_benchmark.csv](../quantum/q3_kaiwu_fair_budget_benchmark.csv)）**：
     - 严格仅由开发集 `02+03` 分位数或物理公差预先锁定的 **`prelocked_L3_phys`**（`[0.02, 0.15, 0.80]`, `a4_b33_g-13_u0_b7_x1`, `gap_lb=16`, `int64=True, int8=True`）在统一 `int8` 矩阵下将原始 `V_hat` **Top-25 重合率由 `v2_gap16` 的 `0.04`（`direct_int8_linear` 的 `0.16`、`107` 维投影的 `0.28`）大幅提升至 `0.84`（`21/25`）**，`Spearman Top-100` 由 `+0.172` 升至 **`+0.931`**，且在同预算 `30 × 128 = 3,840` Kaiwu SA（实返回 `3,814`、`去重 3,457`）中获得 **`698/3,814`（`18.30%`）合法样本、`1` 次精确命中 `13153`（单次最优平均后悔 `0.0531 eV`，相比 `v2_gap16` 的 `7.6304 eV` 大幅收敛）**；同时证伪 `direct_int8_linear`（即使按匹配比例 `temp_scale=1.5747` 仍 **`0/3,840` 合法**）。
     - 独立构建严格封杀 `6,525` 个池外坐标与非法占位的 **`blind12_independent_gap8`**（`a1_b4_g-3_u-1_b-2_x1`, `gap_lb=8`, `legal_opt=-16644 < legal_max=-16636 < min_out_of_pool=-16628`）：Kaiwu SA 获得 **`1,070/3,840`（`27.86%`）合法样本与 `2` 次独立命中 `13153 LaTiO2N`**（不依赖 `08` 共享掩码），**V2.2 阶段保持 `spqc_submission_executed=false`**。
     - 明确界定 **$L \ge 5$（6 档）不可行定理作用域**：仅针对对称零偏置有符号 `int8` `[-128,127]` 下稀疏 Top-50 分段整数 `Penalty` 参数化（需 `174 > 127`），不排斥按比特分解或更高精度硬件编码。

---

## 二、重要数据可直接引用汇总表

详细指标、区间与消融见 [FINAL_RESULTS_TABLE.csv](FINAL_RESULTS_TABLE.csv)：
- **Q1 `02` 3 划分 CV**：V1.2 `2.6331 / 8.8016 / 0.2500` → V2 正式 `PlanC_C5__bag5` **`2.1980 / 3.7009 / 0.4400`**（`A1_58d_bag7` 为 `2.1964 / 3.6719 / 0.4533`；去 `D4` 退化至 `2.3446 / 8.3207 / 0.3300`）。
- **Q1 `02` 嵌套 15 折 Top-1 后悔**：`V_hat` `0.9896`（`Top-5=1.0217`）→ **`Shortlist_nested_selected` `0.7584`（`-23.4%`，`Top-5=0.9569`，`Top-50=0.744` 无退化）**。
- **Conformal（90% 目标）**：`02` OOF 经验诊断 **`89.99%`**（`V_true<5`: `81.23%`）；独立 `fit->cal->eval` Split Conformal **`02` 均值 `90.13%`**（`V_true<5`: `85.66%`）、**`02+03` `89.75%`**（`V_true<5`: `80.70%`）。
- **Q3 预锁定与独立盲池**：`prelocked_L3_phys` `top25=0.84` / `rho_top100=+0.931` / SA `18.30%` 合法 `1` 命中（`regret=0.0531`）；`blind12_independent_gap8` SA `27.86%` 合法 `2` 命中。
- **SPQC 真机总任务数**：全项目共 **4** 项已完成 SPQC 任务（[spqc_hardware_ledger.csv](../quantum/spqc_hardware_ledger.csv)），V2.2 零新增付费云端提交。

---

## 三、论文图表与表述核查清单一键对齐

撰写正文前请务必核对：
- 数学符号、物理阈值与组装顺序：[MATHEMATICAL_FORMULAS.md](MATHEMATICAL_FORMULAS.md)
- 红线主张边界（`P0-01`..`P0-06` 与 `S9.4`/`S9.5`）：[SCIENTIFIC_CLAIMS_REGISTER.md](SCIENTIFIC_CLAIMS_REGISTER.md) · [p0_conflict_reconciliation.csv](../evaluation/p0_conflict_reconciliation.csv)
- 全部证据文件直达指针：[PAPER_EVIDENCE_INDEX.md](PAPER_EVIDENCE_INDEX.md)
- 已知局限与后续工作建议：[LIMITATIONS.md](LIMITATIONS.md)
