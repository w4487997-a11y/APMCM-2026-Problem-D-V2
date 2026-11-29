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
   - **Top-1辅助评价勘误**：归档中的`0.9896 -> 0.7584 (-23.4%)`结果不能作为严格嵌套证据，因为外层折信息参与了全局OOF预测与shortlist构造；该改善主张已撤回，原CSV/JSON标记为 `INVALID_FOR_STRICT_NESTED_CLAIMS`，仅作历史记录且不伪造替代成绩。`03`上的BaAlFO2（`V_hat≈0.01406`、`V_true=46.24`）仍是有效的严重假阳性诊断，但风险重排只可作为非独立历史示例。正式排序始终以冻结`V_hat`为主。
   - **OOF 经验风险诊断 vs 严格独立 Split Conformal（`90%` 目标）**：`02` 5 折 OOF 折外残差校准属于**经验风险诊断**（边际覆盖 `89.99%`、无量纲宽度 `9.31`，`V_true<5` 为 `81.23%`、`V_hat<5` 为 `81.93%`）；在按组隔离的 `fit -> cal -> eval` 三分割 Split Conformal 经验覆盖实验（[independent_conformal_audit.json](../uncertainty/independent_conformal_audit.json)）下，`02` 3 划分均值总体覆盖率为 **`90.13%`**（`V_true<5=85.66%`、`V_hat<5=86.74%`），`02+03` 独立验证总体 **`89.75%`**（无量纲均值宽 `9.65`，`V_true<5=80.70%`、`V_hat<5=75.61%`，含全部 7 类阴离子分面覆盖）。
   - 90% 是两类诊断的目标线。OOF 汇集不同模型的折外残差，覆盖只按经验报告。组隔离对照的覆盖限于其指定划分。带隙的真值罚按有符号输入计算，7.84 适用于零带隙。[公式与覆盖口径](MATHEMATICAL_FORMULAS.md)

3. **Q2 / Q3组合优化、硬件验证与补充编码边界**：
   - **真值重合边界（[pool_truth_boundary.csv](../evaluation/pool_truth_boundary.csv)）**：`07`与`02+03`重合`2,175/2,704`，`08`重合`6,525/8,112`；`04/11/12`精确重合为0。04另有`2,989/3,703`反向A/B相关组成，属于相关性泛化风险而非逐行标签泄漏。无标签池及`13153 LaTiO2N`没有公开真值，不能宣称已验证物理最优。
   - **Q2（104 变量 / 105 自旋 `certified_int8`）**：QUBO-Ising 浮点残差 $< 10^{-8}$、整数回算误差 `0.0`；`07` 主池 SPQC `apmcm_d_v2_q2_07` **`1/10` 合法首样本命中 `13153`（`-10,510`）**；`11` 盲池 SPQC `apmcm_d_v2_q2_11` **`1/10` 首样本命中 `13153`（`-11,238`）**。`07 direct_int8` SA 返回样本数为去重后 **`3,516`**（`410/3,516 = 11.66%`，名义 `3,840`）。
   - **Q3（208 变量 / 209 自旋与 SPQC 账本）**：完整 4 项真机任务登记于 [spqc_hardware_ledger.csv](../quantum/spqc_hardware_ledger.csv)（前 3 项由 SDK 1.4.3 提交，`platform_task_id` 与 `device` 字段未回传标注 `NULL_UNEXPOSED_BY_SDK_1_4_3`；第 4 项 `apmcm_q3_gap16_b6` 任务 ID `84480e66fc1a4e279ee0c4127e45d9a6` 运行于 `SPQC-550`，单次演化 `9.464 ms` / 平台耗时 `28 s` / SDK 轮询 `36 s`，同批 `10` 样本在 `08` 掩码下 `7/10` 合法且命中 `13153 @ -17,796`、在 `12` 盲池掩码下 `4/10` 合法且由同一条 `sample_index=0` 命中 `13153 @ -17,796`）。
   - **V2.2补充编码（[q3_rank_fidelity_benchmark.csv](../quantum/q3_rank_fidelity_benchmark.csv) · [q3_kaiwu_fair_budget_benchmark.csv](../quantum/q3_kaiwu_fair_budget_benchmark.csv)）**：`prelocked_L3_phys`的0.02阈值受Pool-08观察影响，只能称事后固定阈值敏感性；其数值`Top-25=0.84`、`rho_top100=0.931`、`698/3814`合法和1命中保留。`prelocked_L3_devq`阈值来自02+03训练内预测而非OOF。`blind12_independent_gap8`虽封锁池外坐标并获得`1070/3840`合法、2命中，但使用`pool12.scaled`定位零成本态，只能称矩阵/掩码隔离、oracle-informed，不能称独立盲发现。以上全部是本地Kaiwu SA/8-bit预检，`spqc_submission_executed=false`。
     - 明确界定 **$L \ge 5$（6 档）不可行定理作用域**：仅针对对称零偏置有符号 `int8` `[-128,127]` 下稀疏 Top-50 分段整数 `Penalty` 参数化（需 `174 > 127`），不排斥按比特分解或更高精度硬件编码。
   - **残差归属**。历史 Pool 12 浮点 SDK 对账的最大差为 `1.0913936421275139e-11`。gap16 的 `0.0` 是 10 条共享样本的整数能量与回执对账差。[映射证据索引](PAPER_EVIDENCE_INDEX.md)

---

## 二、重要数据可直接引用汇总表

详细指标、区间与消融见 [FINAL_RESULTS_TABLE.csv](FINAL_RESULTS_TABLE.csv)：
- **Q1 `02` 3 划分 CV**：V1.2 `2.6331 / 8.8016 / 0.2500` → V2 正式 `PlanC_C5__bag5` **`2.1980 / 3.7009 / 0.4400`**（`A1_58d_bag7` 为 `2.1964 / 3.6719 / 0.4533`；去 `D4` 退化至 `2.3446 / 8.3207 / 0.3300`）。
- **Q1 Top-1辅助评价**：原`0.9896 -> 0.7584 (-23.4%)`严格嵌套改善已撤回并标记`INVALID_FOR_STRICT_NESTED_CLAIMS`；不得用于论文结论。
- **Conformal（90% 目标）**：`02` OOF 经验诊断 **`89.99%`**（`V_true<5`: `81.23%`）；独立 `fit->cal->eval` Split Conformal **`02` 均值 `90.13%`**（`V_true<5`: `85.66%`）、**`02+03` `89.75%`**（`V_true<5`: `80.70%`）。
- **Q3本地SA补充编码**：上述数值可报告为敏感性/可行性，但须同时披露事后阈值、训练内阈值和oracle-informed Pool-12目标；均非SPQC或独立发现证据。
- **SPQC 真机总任务数**：全项目共 **4** 项已完成 SPQC 任务（[spqc_hardware_ledger.csv](../quantum/spqc_hardware_ledger.csv)），V2.2 零新增付费云端提交。

---

## 三、论文图表与表述核查清单一键对齐

撰写正文前请务必核对：
- 数学符号、物理阈值与组装顺序：[MATHEMATICAL_FORMULAS.md](MATHEMATICAL_FORMULAS.md)
- 红线主张边界（`P0-01`..`P0-06` 与 `S9.4`/`S9.5`）：[SCIENTIFIC_CLAIMS_REGISTER.md](SCIENTIFIC_CLAIMS_REGISTER.md) · [p0_conflict_reconciliation.csv](../evaluation/p0_conflict_reconciliation.csv)
- 全部证据文件直达指针：[PAPER_EVIDENCE_INDEX.md](PAPER_EVIDENCE_INDEX.md)
- 已知局限与后续工作建议：[LIMITATIONS.md](LIMITATIONS.md)

组隔离实验的经验覆盖率不提供低违约子集的 90% 条件覆盖保证。`13153 LaTiO2N` 为代理预测最优候选，真实物性仍待验证。论文须注明外部元素属性来源、P05/P07 原始文献获取限制和实际 AI 辅助内容，并按赛事规则随交付提供 AI 使用说明。
