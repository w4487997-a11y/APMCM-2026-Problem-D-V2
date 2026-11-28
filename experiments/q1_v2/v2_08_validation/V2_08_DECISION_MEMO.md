# Q1 V2-08 单次冻结验证报告与版本决策摘要

> **执行与冻结声明**：本验证严格遵循单次冻结（Single-Shot Validation）规程，在读取任何 `03_castelli_val.csv` 数据之前，已完成全部 `02_castelli_train.csv` 工程隔离核验、只用 `02` 的模型拟合、序列化重载一致性检验、来源元数据锁定及 `freeze_hashes.json` 冻结。查看 `03` 结果后**未对模型、特征、超参数、融合权重或阈值做任何调整**；`04_castelli_test_holdout.csv`、`main` 分支（`V1.2`）及 `Q2/Q3` 交付物均未触碰。

---

## 一、一页决策摘要（Executive Decision Summary）

### 1. 团队三个核心问题明确结论

| 核心问题 | 直接结论 | 关键验证依据（均出自 `03_castelli_val.csv`，3,969 行 / 567 组互不相交 `(A,B)` 对） |
| :--- | :--- | :--- |
| **Q1：`PlanC_C5__bag5` 在 `03` 上泛化如何？是否为第一候选？** | **跨组合泛化稳健、无过拟合，确认为综合技术性能第一候选；但存在单点 `Top-1` 宽带隙氟铝酸盐误判短板，不应盲目单点选材。** | 相对 `02` 三划分合并 5 折交叉验证（MAE `2.1980`、RMSE `4.3492`、Spearman `0.9526`、Low-V MAE `3.7009`、分类 AP `0.8024–0.8031`），`03` 完全未知 `(A,B)` 对上 MAE 降为 **`2.0724`**、RMSE **`4.2374`**、Spearman **`0.9525`**（近零回落）、Low-V MAE **`3.2794`**、AP **`0.7932`**。`ALL_03` 筛选分从 `V1.2` 的 `0.3600` 提升至 **`0.6600`**（`Top-25: 16/25=64%`、`Top-50: 34/50=68%`、Low-V Recall `52.9% vs 32.9%`），`Q2_NO2` 筛选分达 **`0.8800`**（Low-V Recall **`100%`**），`Q3_O3_NO2_FO2` 达 **`0.6300`**。Top-50 中 `V>20` 极端假阳性从 `7` 个降至 `2` 个，零带隙误入从 `13` 个降至 `4` 个。**短板**：因所有模型对极宽带隙（`≥6.5 eV`）氟铝酸盐 `gap` 回归低估，`id=1449 BaAlFO2`（`true_V=46.24, gap=6.5`）以 `V_hat=0.0141` 仅差 `0.0022` 排在真低违背 `18479 LaZrNO2`（`V_hat=0.0163, true_V=0.36`）前，成为 `ALL_03`/`Q3` `Pred #1`。 |
| **Q2：`A1` 与 `C5__bag5` 的算力/属性精简 vs 精度取舍如何？** | **`A1` 以约 `2.3%` 的 MAE 代价实现 `100%` Top-25/50 筛选平手并省去 `4` 组属性与 `5x` 体积，但 `C5__bag5` 在回归精度、子模型与集成稳健性上全面更优。** | **算力与体积**：`A1` 训练 `8.32s vs 55.90s`（快 `6.72x`）、`03` 推理 `2.5819s vs 6.0690s`（快 `2.35x`）、模型体积 `4.19 MB vs 21.26 MB`（小 `5.07x`）；`58` 列特征不用 `P01,P02,P04,P08`（仍依赖含付费墙边界的 `P05,P07`）。**筛选与精度**：二者在全部三个作用域的 `Top-25`（`0.64/0.84/0.56`）、`Top-50`（`0.68/0.92/0.70`）与 `screening_score`（`0.66/0.88/0.63`）**完全相等**，`A1` 在 `Q2_NO2` 上 Low-V MAE（`1.6036 vs 1.6572`）与 `ALL_03 Top-1`（`18479 LaZrNO2`, `true_V=0.36`）偶有胜出；但 `C5__bag5` 在全部 3 作用域的 MAE（`-0.0469 / -0.0528 / -0.0570`，聚簇自助 `lt0=1.000/0.986/1.000`）、RMSE、Spearman、全部 4 个回归子模型（`ALL_03`/`Q3`）及分类器 `hard_precision`（`0.8900 vs 0.8558`）上一致领先，且 5 种子集成可平滑单随机种子抖动。 |
| **Q3：`PlanB_B2__single` 相对冻结 `V1.2` 是否“全面占优”？取舍何在？** | **核心低违背精度、筛选能力与能带子模型显著占优且严格零外部依赖；但非全指标碾压，尾部极值（P99/Max Error）与概率校准略弱于 `V1.2`。** | **胜出面**：`ALL_03` MAE `-0.1654`（逐行胜率 `58.9%`）、Low-V MAE `-0.7817`、筛选分 `+0.1000`（`0.46 vs 0.36`，零带隙误入 `13→7`）；`Q2_NO2` 筛选分 `+0.0800`（`0.80 vs 0.72`）；`Q3` 筛选分 `+0.1400`（`0.48 vs 0.34`, `boot gt0=1.000`）、Low-V MAE `-1.3382`；`VBM/CBM` MAE 几乎减半（`~0.061→0.035 eV`）、分类 AP `0.5774→0.6529`。典型胜例：`1952 CuTaO3`（`V12=13.13→B2=3.07`, `true_V=0.24`）、`3501 CuTiFO2`（`13.98→4.04`）、`14287 BZrFO2`（`20.13→9.51`）。**退化/风险面**：`ALL_03` `P99 Error` `+0.7297`、`Max Error` `+0.3639`、`Q2_NO2 RMSE` `+0.0390`（`N7` 深树仅用 3 维序数特征对高违背金属硼/碱金属体系外推放大，如 `16236 NbKN3` `+9.09`、`15077 BKNO2` `+6.82`）；分类器校准略变差（`ECE 0.0184 vs 0.0142`）；纯序数上限仍在（Low-V MAE `7.48 eV`，Top-50 `V>20` 仍有 `7` 个）。 |

### 2. 正式版本推荐（1 首选 + 1 备选）

* **首选版本（Primary）：`PlanC_C5__bag5` (`v2_08_planc_c5_bag5`)**
  * **理由**：在保持 `02→03` 近零泛化衰减的前提下，于全局误差（`MAE 2.0724`）、低违背区精度（`Low-V MAE 3.2794`，较 `V1.2` 降幅 **`-60.3%`**）、多目标 Top-K 筛选（`0.660 / 0.880 / 0.630`）以及排位相关与子模型精度上取得全面领先，并具备 5 种子集成抗方差稳定性；全部 `9` 类物理属性来源、版本与付费墙核验边界已完成书面固化，可支撑正式汇报与复现审计。**使用规范**：下游寻优/筛选应取 Top-K 候选池并复核 `pred_gap_positive` 与 `pred_e_form`，避免只依赖单个 `Pred #1`。
* **备选版本（Backup）：`PlanB_B2__single` (`v2_08_planb_b2_single`)**
  * **理由**：从工程与赛规双维度与首选形成最稳妥的风控互补——**完全不读取外部元素属性表（仅 `(A,B,X)` 3 列内生编码，已在 `02` 缺表模拟下验证 `0.0` 差异运行）**，推理仅需 `0.7922s`，同时相对当前交付基线 `V1.2` 在 `ALL_03`、`Q2_NO2` 和 `Q3_O3_NO2_FO2` 的核心误差、低违背区间精度及筛选召回率上均取得稳健且显著的改善（仅需在报告中如实披露尾部 `P99/Max Error` 微升与纯组分表征瓶颈）。*(注：若在外部属性合法前提下仅需轻量化单模型替代 `C5__bag5`，`A1` 亦已同步冻结存档备查，其筛选表现与 `C5__bag5` 一致且体积缩减 `5x`)*。

---

## 二、冻结候选模型规格与外部元素表溯源边界

### 1. 四个冻结候选规格（仅由 `02_castelli_train.csv` 11,256 行拟合/加载）

| 模型标识 | Artifact 版本 | 路线与合规状态 | 特征维度 | 集成配置 | Artifact SHA-256 | 磁盘体积 | `02` 拟合耗时 | `03` 推理耗时 |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| `V1_2__hgb_gap_mix` | `q1_final_v1_hgb_gap_mix` | `V1.2 Frozen` / `INTERNAL_COMPOSITION_ONLY` | `3` (`A,B,X` 序数) | 单模型 (`seed=42`) | `f32dcb430aad07ce68c59a46ecf383bc1e52602bfda7bf75326ba28f1ae2e742` | `1.16 MB` (`1,218,756 B`) | `1.07s` (`V1.2` 原交付) | `0.9795s` |
| `PlanB_B2__single` | `v2_08_planb_b2_single` | `Plan B` / `INTERNAL_COMPOSITION_ONLY` | `3` (`A,B,X` 序数) | 单模型 (`seed=42`, `mf=1.0`) | `12b9e2f04bcd51fb0f94796a3f433e1734dcd58da4a25486581918d5bab2cd7b` | `2.94 MB` (`3,083,262 B`) | `2.4713s` | `0.7922s` |
| `PlanC_C5__bag5` | `v2_08_planc_c5_bag5` | `Plan C` / `APPROVED_CANDIDATE_WITH_PROVENANCE` | `74` (`cat3`+`F2C`+`D4_p09_val`) | 5 种子集成 (`42,1729,31415,2026,777`, `mf=0.85`) | `0d9fdcbf4b7148be9d23f10fbe5b3934ef1f1753a8f9613aae11f17df2b0a3c7` | `21.26 MB` (`22,292,636 B`) | `55.9016s` | `6.0690s` |
| `A1__F2A_D4_C3_G2_N2_N7` | `v2_08_planc_a1_single` | `Plan C` / `APPROVED_CANDIDATE_WITH_PROVENANCE` | `58` (`cat3`+`F2A`+`D4_p09_val`) | 单模型 (`seed=42`, `mf=1.0`) | `1fd45fcde6c2337e37916d704913b87e2f2a2381a4a35076df8db7c5b1a78c93` | `4.19 MB` (`4,393,503 B`) | `8.3198s` | `2.5819s` |

### 2. 外部元素表版本、SHA-256、入模列及原刊核验边界

* **静态数据表**：`independent_audit/V2_ELEMENT_PROPERTIES_CANDIDATE.csv`（`56 elements x 37 columns`，`SHA-256 = 94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84`）。
* **各模型实际入模元素表列**：
  * `V1_2__hgb_gap_mix` & `PlanB_B2__single`：**`0` 列**（运行时完全隔离，不读取任何外部属性表）。
  * `A1__F2A_D4_C3_G2_N2_N7`（`5` 组共 **`10` 列**，属性组 `P03, P05, P06, P07, P09`）：`group_iupac`, `pauling_en_allred1961`, `first_ie_nist_eV`, `covalent_radius_cordero2008_mid_pm`, `outer_s_electrons`, `outer_p_electrons`, `outer_d_electrons`, `inner_4f_electrons`, `valence_electrons_incl_d10`, `valence_electrons_active_excl_d10`。
  * `PlanC_C5__bag5`（`9` 组共 **`14` 列**，属性组 `P01–P09`）：在 `A1` `10` 列基础上增加 `atomic_number_Z` (`P01`), `period` (`P02`), `atomic_weight_ciaaw_abridged` (`P04`), `atomic_radius_rahm_pm` (`P08`)。
* **各属性原始来源与核验边界记录**（依据 [freeze_manifest.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/freeze_manifest.json) 与 [V2_P08_ATOMIC_RADIUS_VERIFICATION.md](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/V2_P08_ATOMIC_RADIUS_VERIFICATION.md)）：
  * `P01 (atomic_number_Z)`、`P02 (period)`、`P03 (group_iupac)`、`P04 (atomic_weight_ciaaw_abridged)`、`P06 (first_ie_nist_eV)`、`P09 (NIST Ground Shells + Magpie valence)`：均已从 IUPAC/CIAAW、NIST ASD 官方开源数据完成 `56/56` 直接核验（`first_ie_nist_eV` `<0.001 eV`）。
  * `P08 (atomic_radius_rahm_pm)`：直接下载自第一作者 Rahm Lab 官方发布完整电子表 [rahm-hoffmann-ashcroft-atomic-and-ionic-radii.xlsx](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/scratch/rahm-hoffmann-ashcroft-atomic-and-ionic-radii.xlsx)（`SHA-256 = 7ed72b847c0e12d8140754b7dd9018265260c61020cef7d37512d7a502826bd7`），采用 `0.001 e/bohr³` 真空中性原子（`E=0`）定义并同步包含 2017 年 *Chem. Eur. J.* 23, 4017 Corrigendum 对 `Fe(237), Co(233), Ni(229), Zr(269), Ir(240)` pm 的勘误修订，`56/56` 与 `mendeleev` `0` 差异。
  * **`P05` 与 `P07` 原刊付费墙核验边界（已冻结记录）**：
    * **`P05 (pauling_en_allred1961)`**：Allred (1961) *J. Inorg. Nucl. Chem.* (`DOI:10.1016/0022-1902(61)80142-5`) 原始 PDF 受付费墙限制；已与 `mendeleev` 交叉核验，`Z<=52` 实现 `0` 差异，同时明确记录 `Z>=74` 的 `7` 种元素（`W, Pt, Au, Hg, Tl, Pb, Bi`）上 `mendeleev` 回退 Pauling 1960 导致的已知口径分歧。
    * **`P07 (covalent_radius_cordero2008_mid_pm)`**：Cordero et al. (2008) *Dalton Trans.* (`DOI:10.1039/b801115j`) 原始 PDF 受付费墙限制；按高低自旋中点惯例（`Mn=150, Fe=142, Co=138, Ir=141 pm`）锁表并与 `mendeleev` `covalent_radius_cordero` 完成 `56/56` 零差异对照。

---

## 三、读取 `03` 前的工程核验与锁定证据

依据 [pre_03_checks.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/pre_03_checks.json) 与 [prepare_log.txt](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/prepare_log.txt)：

1. **`V1.2` 基线身份与哈希校验**：核验 `handoff/v1/models/q1_final.joblib` 实际 SHA-256 = `f32dcb430aad07ce68c59a46ecf383bc1e52602bfda7bf75326ba28f1ae2e742`（与 `handoff/v1/manifest.json`、`handoff/v1_2/manifest.json` 三方一致），`train_splits = ['02']`，`features = ('A', 'B', 'X')`。
2. **清除 `PlanB_B2` 对外部元素表的无效依赖并验证运行隔离**：修复了 `run_v2_06_combo.py` 与 `run_v2_06_features.py` 无条件加载外部属性表的问题；在**模拟缺失 `V2_ELEMENT_PROPERTIES_CANDIDATE.csv` 文件**环境下，按固定 `02` 五折划分重跑全量 `11,256` 行验证，相对既有 `V2-07` 存档预测的逐条最大绝对误差为 **`0.000e+00`**（完全一致），推理阶段亦可在无元素表下独立执行。
3. **`02` 单集训练与序列化重载一致性**：三款 V2 模型仅在 `02_castelli_train.csv`（`11,256` 行、`sha256 = 973e6a6d...`）上拟合；保存 `.joblib` 并重新从磁盘加载，在 `300` 条 `02` 抽样样本上的预测一致性误差（`V_hat`, `e_form`, `positive`）全部为 **`0.000e+00`**（`PlanB_B2` 在缺表模拟下通过）。
4. **单元测试与分支基线安全检查**：`v2` 测试套件（`tests/test_v2_08.py` 含 `B2` 隔离与模型等价性单测）于运行 `validate` 前通过；`03_castelli_val.csv`（`3,969` 行、`567` 个与 `02` 完全不重叠 `(A,B)` 对、`sha256 = 42a62b0fa114a736ea5003ad48615359d8d1046bf73286c8ccefc5a386df2d3d`）仅在 `--phase validate` 中执行单次前向推理，全部比较表均从持久化 `predictions_03_long.csv` 重算导出。

---

## 四、`03` 官方验证集完整比较结果

### 1. 主模型全局及子空间指标对比（来源：[model_comparison_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/model_comparison_03.csv)）

> 排序并列规则严格锁定为按 `(V_hat, int(id))` 升序排列；`Low-V` 定义为 `V_true < 5.0`；所有模型在 `03` 上边界并列数（`top_25/50_boundary_ties`）均为 `1`，原始负值预测数（`raw_negative_predictions`）均为 `0`。

| 作用域 | 模型 | Rows (Low-V) | MAE | RMSE | Spearman | Low-V MAE | P99 AbsErr | Max AbsErr | Top-25 Rate | Top-50 Rate | Screening | Top-50 Low-V (Recall) | Top-50 ZeroGap | Top-50 V>20 | Pred #1 (`true_V`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`ALL_03`** | `V1_2__hgb_gap_mix` | `3969 (70)` | `2.4715` | `4.5827` | `0.9383` | `8.2654` | `19.2446` | **`47.6978`** | `0.320` (`8`) | `0.400` (`20`) | `0.3600` | `23` (`32.9%`) | `13` | `7` | `BaTiO2S` (`0.0196`) |
| **`ALL_03`** | `PlanB_B2__single` | `3969 (70)` | `2.3061` | `4.5817` | `0.9432` | `7.4837` | `19.9743` | `48.0617` | `0.440` (`11`) | `0.480` (`24`) | `0.4600` | `30` (`42.9%`) | `7` | `7` | `BaTiFNO` (`0.4773`) |
| **`ALL_03`** | **`PlanC_C5__bag5`** | `3969 (70)` | **`2.0724`** | **`4.2374`** | **`0.9525`** | **`3.2794`** | `19.6078` | `48.4185` | **`0.640`** (`16`) | **`0.680`** (`34`) | **`0.6600`** | **`37`** (`52.9%`) | **`4`** | **`2`** | `BaAlFO2` (`46.2400`) |
| **`ALL_03`** | `A1__F2A_D4_C3_G2_N2_N7` | `3969 (70)` | `2.1192` | `4.3013` | `0.9511` | `3.3881` | **`19.0073`** | `48.9006` | **`0.640`** (`16`) | **`0.680`** (`34`) | **`0.6600`** | **`37`** (`52.9%`) | **`4`** | **`2`** | `LaZrNO2` (`0.3600`) |
| **`Q2_NO2`** | `V1_2__hgb_gap_mix` | `567 (11)` | `2.5132` | `4.0709` | `0.9229` | `7.2093` | `14.2563` | **`22.9590`** | `0.600` (`15`) | `0.840` (`42`) | `0.7200` | `9` (`81.8%`) | `39` | **`0`** | `LaZrNO2` (`0.3600`) |
| **`Q2_NO2`** | `PlanB_B2__single` | `567 (11)` | `2.3610` | `4.1099` | `0.9269` | `6.0299` | `15.0070` | `24.3548` | `0.760` (`19`) | `0.840` (`42`) | `0.8000` | `9` (`81.8%`) | `39` | **`0`** | `LaZrNO2` (`0.3600`) |
| **`Q2_NO2`** | **`PlanC_C5__bag5`** | `567 (11)` | **`2.1105`** | **`3.6664`** | **`0.9335`** | `1.6572` | `13.8158` | `25.8707` | **`0.840`** (`21`) | **`0.920`** (`46`) | **`0.8800`** | **`11`** (`100%`) | **`35`** | `1` | `LaZrNO2` (`0.3600`) |
| **`Q2_NO2`** | `A1__F2A_D4_C3_G2_N2_N7` | `567 (11)` | `2.1633` | `3.7772` | `0.9318` | **`1.6036`** | **`13.6809`** | `26.7407` | **`0.840`** (`21`) | **`0.920`** (`46`) | **`0.8800`** | **`11`** (`100%`) | **`35`** | **`0`** | `LaZrNO2` (`0.3600`) |
| **`Q3_O3_NO2_FO2`** | `V1_2__hgb_gap_mix` | `1701 (42)` | `2.4385` | `4.4684` | `0.9125` | `8.8541` | `15.5497` | **`47.6978`** | `0.320` (`8`) | `0.360` (`18`) | `0.3400` | `14` (`33.3%`) | `22` | `7` | `SrAlFO2` (`49.0000`) |
| **`Q3_O3_NO2_FO2`** | `PlanB_B2__single` | `1701 (42)` | `2.1556` | `4.3174` | `0.9211` | `7.5159` | `16.3423` | `48.0617` | `0.400` (`10`) | `0.560` (`28`) | `0.4800` | `24` (`57.1%`) | `10` | `8` | `SrAlFO2` (`49.0000`) |
| **`Q3_O3_NO2_FO2`** | **`PlanC_C5__bag5`** | `1701 (42)` | **`1.8569`** | **`3.7567`** | **`0.9378`** | **`3.8721`** | **`14.0263`** | `48.4185` | **`0.560`** (`14`) | **`0.700`** (`35`) | **`0.6300`** | **`31`** (`73.8%`) | **`4`** | `6` | `BaAlFO2` (`46.2400`) |
| **`Q3_O3_NO2_FO2`** | `A1__F2A_D4_C3_G2_N2_N7` | `1701 (42)` | `1.9138` | `3.8578` | `0.9360` | `4.0678` | `14.1519` | `48.9006` | **`0.560`** (`14`) | **`0.700`** (`35`) | **`0.6300`** | `30` (`71.4%`) | `5` | **`5`** | `LaZrNO2` (`0.3600`) |

### 2. 物性子模型与带隙分类器诊断（来源：[submodel_metrics_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/submodel_metrics_03.csv) & [classifier_metrics_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/classifier_metrics_03.csv)）

| 作用域 | 模型 | `e_form` MAE (`Low-V`) | `vbm` MAE (`Low-V`) | `cbm` MAE (`Low-V`) | `gap>0` Reg MAE (`n`) | 分类器 AP | Brier | Hard Prec | Hard Recall | Low-V Hard Misses (`n`) | ECE (10-bin) | LogLoss |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ALL_03` | `V1_2` | `0.1596` (`0.1666`) | `0.0615` (`0.6670`) | `0.0613` (`0.6639`) | `0.8290` (`141`) | `0.5774` | `0.0226` | `0.8500` | `0.2411` | `49 / 70` | `0.0142` | `0.0958` |
| `ALL_03` | `PlanB_B2` | `0.1572` (`0.1622`) | `0.0345` (`0.6502`) | `0.0356` (`0.6819`) | `0.8290` (`141`) | `0.6529` | `0.0208` | `0.8772` | `0.3546` | `38 / 70` | `0.0184` | `0.1050` |
| `ALL_03` | **`PlanC_C5__bag5`** | **`0.1469`** (**`0.1165`**) | **`0.0237`** (**`0.3301`**) | **`0.0247`** (**`0.3279`**) | **`0.5809`** (`141`) | **`0.7932`** | **`0.0138`** | **`0.8900`** | **`0.6312`** | **`12 / 70`** | `0.0114` | **`0.0699`** |
| `ALL_03` | `A1` | `0.1494` (`0.1220`) | `0.0271` (`0.3392`) | `0.0275` (`0.3282`) | `0.5989` (`141`) | `0.7910` | `0.0140` | `0.8558` | **`0.6312`** | `13 / 70` | **`0.0113`** | `0.0726` |
| `Q2_NO2` | `V1_2` / `PlanB_B2` | `0.1820` / `0.1784` | `0.0539` / `0.0273` | `0.0498` / `0.0283` | `0.6720` / `0.6720` | `0.5861` / `0.6740` | `0.0203` / `0.0171` | `1.000` / `1.000` | `0.278` / `0.333` | `7` / `6` | `0.0167` / `0.0168` | `0.0952` / `0.0981` |
| `Q2_NO2` | `C5__bag5` / `A1` | **`0.1663`** / `0.1698` | **`0.0192`** / `0.0223` | **`0.0188`** / `0.0217` | **`0.4504`** / `0.4823` | `0.6969` / **`0.7049`** | `0.0131` / **`0.0130`** | `0.8125` / `0.8125` | **`0.7222`** / **`0.7222`** | **`1 / 11`** / **`1 / 11`** | **`0.0116`** / `0.0144` | **`0.0757`** / `0.0808` |
| `Q3_3X` | `V1_2` / `PlanB_B2` | `0.1613` / `0.1582` | `0.0869` / `0.0474` | `0.0857` / `0.0489` | `0.9845` / `0.9845` | `0.6541` / `0.7545` | `0.0256` / `0.0216` | `0.9167` / **`0.9429`** | `0.2895` / `0.4342` | `29` / `22` | `0.0153` / `0.0204` | `0.1084` / `0.1072` |
| `Q3_3X` | `C5__bag5` / `A1` | **`0.1452`** / `0.1483` | **`0.0291`** / `0.0342` | **`0.0318`** / `0.0346` | **`0.7147`** / `0.7589` | **`0.8489`** / `0.8414` | **`0.0144`** / `0.0150` | `0.9138` / `0.8667` | **`0.6974`** / `0.6842` | **`9 / 42`** / `10 / 42` | **`0.0118`** / `0.0125` | **`0.0721`** / `0.0765` |

---

## 五、配对差值与 `(A,B)` 聚簇自助法不确定度

> 说明（来源：[bootstrap_paired_03.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/bootstrap_paired_03.json) 与 [deltas_vs_v12_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/deltas_vs_v12_03.csv)）：以下基于 `567` 个有序 `(A,B)` 对执行配对聚簇重抽样（`n_boot=1000, seed=42`），差值均定义为 **`candidate minus baseline`**（因此 MAE/Low-V MAE 为**负**更好，Screening/Top-K 为**正**更好）。**统计边界声明**：该区间仅衡量固定 `03` 预测集上的元素对抽样波动，**不包含模型重训/特征选择方差**，`gt_zero_fraction` / `lt_zero_fraction` 并非传统假设检验 p 值。

| 对比组 (`base -> cand`) | 作用域 | `Δ MAE` [`q025`, `q975`] | `Δ Low-V MAE` [`q025`, `q975`] | `Δ Screening` [`q025`, `q975`] (`gt0`) | `Δ Top-1 true_V` [`q025`, `q975`] |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `V1_2 -> PlanB_B2__single` | `ALL_03` | **`-0.1654`** [`-0.2119`, `-0.1210`] (`lt0=1.000`) | **`-0.7817`** [`-1.5814`, `-0.0451`] (`lt0=0.979`) | **`+0.1000`** [`-0.0100`, `+0.1700`] (`0.929`) | `+0.4577` [`-48.3484`, `+0.4577`] |
| `V1_2 -> PlanB_B2__single` | `Q2_NO2` | **`-0.1522`** [`-0.2368`, `-0.0674`] (`lt0=1.000`) | **`-1.1794`** [`-2.3445`, `-0.0734`] (`lt0=0.980`) | **`+0.0800`** [`+0.0100`, `+0.1602`] (`0.980`) | `0.0000` [`0.0000`, `+1.8698`] |
| `V1_2 -> PlanB_B2__single` | `Q3_3X` | **`-0.2829`** [`-0.3515`, `-0.2183`] (`lt0=1.000`) | **`-1.3382`** [`-2.4640`, `-0.2776`] (`lt0=0.991`) | **`+0.1400`** [`+0.0500`, `+0.2600`] (`0.996`) | `0.0000` [`-46.2000`, `0.0000`] |
| `V1_2 -> PlanC_C5__bag5` | `ALL_03` | **`-0.3992`** [`-0.4794`, `-0.3197`] (`lt0=1.000`) | **`-4.9860`** [`-6.2458`, `-3.7789`] (`lt0=1.000`) | **`+0.3000`** [`+0.1600`, `+0.3900`] (`1.000`) | `+46.2204` [`-48.7928`, `+46.2204`] |
| `V1_2 -> PlanC_C5__bag5` | `Q2_NO2` | **`-0.4028`** [`-0.5239`, `-0.2808`] (`lt0=1.000`) | **`-5.5522`** [`-7.4710`, `-3.6912`] (`lt0=1.000`) | **`+0.1600`** [`+0.0500`, `+0.2700`] (`0.999`) | `0.0000` [`-6.6104`, `+1.4455`] |
| `V1_2 -> PlanC_C5__bag5` | `Q3_3X` | **`-0.5817`** [`-0.6975`, `-0.4700`] (`lt0=1.000`) | **`-4.9820`** [`-6.4725`, `-3.5239`] (`lt0=1.000`) | **`+0.2900`** [`+0.1800`, `+0.4300`] (`1.000`) | `-2.7600` [`-48.6400`, `0.0000`] |
| `V1_2 -> A1` | `ALL_03` | **`-0.3523`** [`-0.4327`, `-0.2725`] (`lt0=1.000`) | **`-4.8773`** [`-6.1338`, `-3.6752`] (`lt0=1.000`) | **`+0.3000`** [`+0.1500`, `+0.3802`] (`1.000`) | `+0.3404` [`-48.6400`, `+46.2204`] |
| `V1_2 -> A1` | `Q2_NO2` | **`-0.3499`** [`-0.4747`, `-0.2109`] (`lt0=1.000`) | **`-5.6057`** [`-7.5053`, `-3.6931`] (`lt0=1.000`) | **`+0.1600`** [`+0.0400`, `+0.2600`] (`0.996`) | `0.0000` [`-9.5993`, `0.0000`] |
| `V1_2 -> A1` | `Q3_3X` | **`-0.5247`** [`-0.6368`, `-0.4163`] (`lt0=1.000`) | **`-4.7862`** [`-6.3483`, `-3.2991`] (`lt0=1.000`) | **`+0.2900`** [`+0.1500`, `+0.4002`] (`1.000`) | `-48.6400` [`-48.9600`, `0.0000`] |
| `A1 -> PlanC_C5__bag5` | `ALL_03` | **`-0.0469`** [`-0.0692`, `-0.0254`] (`lt0=1.000`) | `-0.1087` [`-0.3584`, `+0.1633`] (`lt0=0.816`) | `0.0000` [`-0.0303`, `+0.0600`] (`0.435`) | `+45.8800` [`0.0000`, `+45.8800`] |
| `A1 -> PlanC_C5__bag5` | `Q2_NO2` | **`-0.0528`** [`-0.1040`, `-0.0065`] (`lt0=0.986`) | `+0.0536` [`-0.1129`, `+0.2518`] (`lt0=0.279`) | `0.0000` [`-0.0200`, `+0.0400`] (`0.385`) | `0.0000` [`0.0000`, `+2.9889`] |
| `A1 -> PlanC_C5__bag5` | `Q3_3X` | **`-0.0570`** [`-0.0878`, `-0.0252`] (`lt0=1.000`) | `-0.1957` [`-0.5403`, `+0.1547`] (`lt0=0.854`) | `0.0000` [`-0.0300`, `+0.0800`] (`0.644`) | `+45.8800` [`0.0000`, `+45.8800`] |
| `PlanB_B2 -> PlanC_C5__bag5` | `ALL_03` | **`-0.2337`** [`-0.3011`, `-0.1686`] (`lt0=1.000`) | **`-4.2043`** [`-5.3950`, `-3.0280`] (`lt0=1.000`) | **`+0.2000`** [`+0.0800`, `+0.3400`] (`0.999`) | `+45.7627` [`-45.8850`, `+45.7627`] |
| `PlanB_B2 -> PlanC_C5__bag5` | `Q2_NO2` | **`-0.2506`** [`-0.3615`, `-0.1401`] (`lt0=1.000`) | **`-4.3728`** [`-6.9186`, `-2.1441`] (`lt0=1.000`) | `+0.0800` [`-0.0300`, `+0.2000`] (`0.894`) | `0.0000` [`-6.6104`, `0.0000`] |
| `PlanB_B2 -> PlanC_C5__bag5` | `Q3_3X` | **`-0.2987`** [`-0.3945`, `-0.2095`] (`lt0=1.000`) | **`-3.6438`** [`-5.1487`, `-2.2385`] (`lt0=1.000`) | **`+0.1500`** [`+0.0500`, `+0.2700`] (`0.998`) | `-2.7600` [`-48.6400`, `+46.2000`] |

---

## 六、`02→03` 泛化对照、逐层误差与机理案例诊断

### 1. `02` 五折交叉验证 vs `03` 未知 `(A,B)` 验证集跨集对照

* **无过拟合实证**（`02` 基准取自 [v2_07_ensemble/model_comparison.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_07_ensemble/model_comparison.csv)、[v2_06_combo_opt/model_comparison.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_06_combo_opt/model_comparison.csv) 及 [v2_01_baseline/model_comparison.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/model_comparison.csv)）：
  * `V1_2__hgb_gap_mix`：`ALL_02` MAE `2.6331` / Spearman `0.9378` / Low-V MAE `8.8016` → `ALL_03` `2.4715` / `0.9383` / `8.2654`。
  * `PlanB_B2__single`：`ALL_02` MAE `2.4917` / Spearman `0.9409` / Low-V MAE `8.8331` → `ALL_03` `2.3061` / `0.9432` / `7.4837`。
  * `PlanC_C5__bag5`：`ALL_02` MAE `2.1980` / Spearman `0.9526` / Low-V MAE `3.7009` → `ALL_03` `2.0724` / `0.9525` / `3.2794`。
  * `A1`：`ALL_02` MAE `2.2381` / Spearman `0.9512` / Low-V MAE `3.7978` → `ALL_03` `2.1192` / `0.9511` / `3.3881`。
* **为何 Top-K 筛选分从 `02` 合并表约 `0.44` 升至 `03` 的 `0.66`？**：固定预算 `K∈{25,50}` 下，候选池规模由 `02` 的 `11,256` 行缩减至 `03` 的 `3,969` 行（约为 `1/2.84`），命中难度随池规模居中于 `02` 单折（`2,251` 行，`per_fold_screening_mean=0.7293`）与 `02` 全集合并（`11,256` 行，`0.4400`）之间；与池规模无关的指标 `Spearman`（`0.9526→0.9525`）与分类器 `AP`（`0.8024/0.8031→0.7932`）表现高度一致。

### 2. 分层误差与逐行胜率分析（重算自 [predictions_03_wide.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/predictions_03_wide.csv)）

| 分层 / 样本数 (`ALL_03`) | `V1_2` MAE | `PlanB_B2` MAE | `PlanC_C5__bag5` MAE | `A1` MAE |
| :--- | :---: | :---: | :---: | :---: |
| 极低违背 `V_true <= 0.25` (`n=11`) | `7.0822` | `4.8994` | `0.5206` | **`0.4471`** |
| 次低违背 `0.25 < V < 5.0` (`n=59`) | `8.4860` | `7.9655` | **`3.7938`** | `3.9364` |
| **全低违背 `V_true < 5.0` (`n=70`)** | `8.2654` | `7.4837` | **`3.2794`** | `3.3881` |
| 中违背 `5.0 <= V <= 20.0` (`n=1450`) | `1.5469` | `1.2413` | **`1.1479`** | `1.1751` |
| 高违背 `V_true > 20.0` (`n=2449`) | `2.8534` | `2.7886` | **`2.5853`** | `2.6420` |
| 金属/零带隙 `true_gap == 0` (`n=3828`) | `2.2274` | `2.0662` | **`1.9320`** | `1.9752` |
| 半导体/绝缘体 `true_gap > 0` (`n=141`) | `9.0993` | `8.8187` | **`5.8840`** | `6.0305` |

* **逐行绝对误差胜率（`3,969` 行）**：
  * `PlanB_B2` vs `V1_2`：全局胜 `2,336/3,969 (58.9%)`，`Low-V (n=70)` 胜 `37/70 (52.9%)`，`Q2_NO2` 胜 `57.8%`，`Q3_3X` 胜 `61.8%`。
  * `PlanC_C5__bag5` vs `V1_2`：全局胜 `2,404/3,969 (60.6%)`，`Low-V` 胜 **`62/70 (88.6%)`**，`Q2_NO2` `59.4%`，`Q3_3X` `62.7%`。
  * `PlanC_C5__bag5` vs `PlanB_B2`：全局胜 `2,232/3,969 (56.2%)`，`Low-V` 胜 **`60/70 (85.7%)`**。
  * `PlanC_C5__bag5` vs `A1`：全局胜 `2,103/3,969 (53.0%)`，`Low-V` 胜 `40/70 (57.1%)`，`Q2_NO2` `51.5%`，`Q3_3X` `52.9%`。

### 3. 典型机理诊断与 Top-K 异常案例

1. **Plan C 如何消除多数宽带隙氧化物假阳性，为何唯独在 `1449 BaAlFO2` / `7208 SrAlFO2` 上残留？**
   * **结构性改善（`7→2`）**：对宽带隙钙钛矿氧化物如 `15943 SrZrO3`（`true_V=46.24, gap=6.50`）与 `8811 CaZrO3`（`46.24, 6.50`），`V1_2` 与 `PlanB_B2` 因缺乏原子物性特征将 `gap_pos` 严重低估为 `3.44–5.05 eV`，致使 `15943 SrZrO3` 混入两者的 `ALL_03 Top-6` 与 `Q3 Top-2`；而 `PlanC_C5__bag5` 精准预测 `gap_pos=6.52 / 6.62 eV`、`V_hat=46.70 / 49.41`，彻底将其排除出候选池（`Top-50 V>20` 从 `7` 降至 `2`）。
   * **残留机理（主族氟铝酸盐绝缘体）**：`03` 中共有 `6` 个 `gap >= 6.0 eV` 材料，`1449 BaAlFO2`（`true_V=46.24, gap=6.50`）与 `7208 SrAlFO2`（`49.00, 6.60`）是仅有的两例残留 `V>20` 假阳性。四模型在 `1449 BaAlFO2` 上均准确识别了 `gap>0`（`p_pos = 0.803–0.999`），但全部分割/树回归器都将 `gap_pos` 低估在 `2.59–3.45 eV`、且将 `vbm/cbm` 推入光催化能窗。`C5__bag5` 因 `ef=0.217`、高置信 `p_pos=0.9982`、且 `gpos=2.828` 恰好落入 `[1.5, 3.0]` eV 目标带隙窗，给出 `V_hat=0.0141`（`Pred #1`），微弱反超真实低违背的 `18479 LaZrNO2`（`V_hat=0.0163, true_V=0.3600`）；反之 `V1_2` 因分类器不够自信（`p_pos=0.8029`）和 `ef=0.319` 的偏差抵消才得 `V_hat=2.36`。同理也解释了为何四模型在 `7208 SrAlFO2` 上的 `max_abs_error`（`47.70→48.06→48.42→48.90`）随预测值靠近 `0` 而略有上升。
2. **`PlanB_B2__single` vs `V1_2` 代表性胜负案例**：
   * **典型胜例（`C3` 分类器与 `N2` 带边分离拯救真低违背半导体）**：`1952 CuTaO3`（`true_V=0.2409`, `V1_2 p_pos=0.140 → V_hat=13.13` vs `B2 p_pos=0.696 → V_hat=3.07`, `Δerr=-10.06`）、`3501 CuTiFO2`（`0.6235`, `13.98 → 4.04`, `Δerr=-9.94`）、`14287 BZrFO2`（`4.5823`, `20.13 → 9.51`, `Δerr=-10.62`）、`2331 PbTaNO2`（`0.4275`, `10.25 → 5.58`, `Δerr=-4.68`）。
   * **典型负例（纯 3 维序数下深树过拟合/外推与无物理先验误分类）**：`16236 NbKN3`（`true_V=30.79, gap=0.0`, `V1_2=52.07 → B2=61.16`, `Δef` 过冲至 `3.755 eV`, `Δerr=+9.09`）、`15077 BKNO2`（`38.88`, `52.17 → 58.99`, `+6.82`）、`3557 AuZrFO2`（`true_V=25.86, gap=0.0`, `B2` 将金属误判为 `p_pos=0.813` 致 `18.41 → 9.82`, `+8.59`）、低违背 `3873 SrBFO2`（`1.2996`, `V1_2=3.33 → B2=8.86`, `+5.53`）与 `10382 YAlFNO`（`0.3844`, `9.97 → 13.59`, `+3.62`）。

---

## 七、交付文件索引与审计边界核对

所有程序产物已锁定于 [v2_08_validation](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation) 并由 [output_hashes.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/output_hashes.json) 追踪 SHA-256：

* 冻结与核验记录：[freeze_manifest.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/freeze_manifest.json) (`ef436335...`)、[freeze_hashes.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/freeze_hashes.json) (`d1675186...`)、[pre_03_checks.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/pre_03_checks.json) (`1d3a119a...`)、[prepare_log.txt](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/prepare_log.txt) (`18e87c96...`)
* 冻结模型产物：[PlanB_B2__single.joblib](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/models/PlanB_B2__single.joblib)、[PlanC_C5__bag5.joblib](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/models/PlanC_C5__bag5.joblib)、[A1__F2A_D4_C3_G2_N2_N7.joblib](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/models/A1__F2A_D4_C3_G2_N2_N7.joblib)
* `03` 逐条预测与重算结果表：[predictions_03_long.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/predictions_03_long.csv)、[predictions_03_wide.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/predictions_03_wide.csv)、[model_comparison_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/model_comparison_03.csv)、[deltas_vs_v12_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/deltas_vs_v12_03.csv)、[top_candidates_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/top_candidates_03.csv)、[submodel_metrics_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/submodel_metrics_03.csv)、[classifier_metrics_03.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/classifier_metrics_03.csv)、[bootstrap_paired_03.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/bootstrap_paired_03.json)、[validation_complete.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/validation_complete.json)、[validate_log.txt](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_08_validation/validate_log.txt)
* 盲测集与主分支未改动确认：`2026 APMCM Problem D/date/04_castelli_test_holdout.csv`（`94,175 B`、`sha256 = 8ed9d46b8c134ce55a633df768acbd0ce2beff4e49df4ee5bc41f06d71c58d52`）未读取且未修改；`apmcmdq1`（`V1.2 main`）与所有 `Q2/Q3` 交付物完整未改。
