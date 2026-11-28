# Q1 V2-01 统一评价体系与 12 历史模型复测复现报告（reproducibility_report）

- **实验阶段**：`V2-01`（纯赛题内生数据历史基准复测，**未使用任何外部元素属性**）
- **Git 分支与提交**：`feat/q1-v2-deep-opt`（工作树 `apmcmdq1-v2/`，基准提交 `6c1590955c4fdfa9875640a119996888cb31a4e2`）
- **Python 与依赖环境**：`Python 3.10.11`（`numpy==2.2.6`, `scipy==1.15.3`, `scikit-learn==1.7.2`, `joblib==1.5.2`, `threadpoolctl==3.6.0`）
- **数据集与划分清单**：
  - `02_castelli_train.csv`（`11,256` 行，`1,608` 个有序 `(A,B)` 对，`SHA-256 = 973e6a6d39e1846338f4df8870b0e223d573849d38b10eeddc70f11e6e5918f3`）
  - 三套固定 5 折分组切分清单：[folds_02_three_splits.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/config/folds_02_three_splits.csv)（`seed = 42, 1729, 31415`，`SHA-256 = 072dff2bcc81717e90449869a85b7d95ee2391bacc747fce40876da697ce24f1`）
- **重要声明**：
  - 本报告不预先设置 MAE 退化容忍度或硬性筛选晋级数值门槛；
  - `group_seed = 42, 1729, 31415` 三套划分均在相同 `1,608` 对上互斥重排（约 80% 折内样本重叠），绝非 15 个独立实验；
  - 配对整群 Bootstrap（$B=1000$，`seed=42`）针对静态 OOF 样本重抽，未计入重训及选模方差，且 **`gt_zero_fraction` 不是传统假设检验 p 值**。

---

## 一、三套切分合并 OOF（主）与逐折（辅）基准比较（核心竞争模型 + 存档参考）

下表汇总全部 `12` 个历史模型在 `02` 上按三套 5 折切分统一重跑的合并 OOF 均值 `[min, max]` 及逐折辅助均值：

| 模型 (`space = ALL_02, n=11,256`) | `Merged MAE` (均值 `[极差]`) | `Low-V MAE` (`V<5`) | `Merged Screening` (`Top25/50`) | `Per-Fold Screening` (`± SD`) | `Top-50 V<5 Recall` | `Top-50 零带隙误筛数` | `Top-50 Max True V` | `跨切分 Top-50 Jaccard` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`hgb_gap_mix` (V1.2)** | `2.6331` `[2.6077, 2.6493]` | **`8.8016`** `[8.476, 9.350]` | `0.2500` `[0.190, 0.300]` | **`0.4087 ± 0.0629`** | **`0.1607`** `[0.144, 0.171]` | **`5.33`** `[3, 8]` | `52.17` `[40.96, 57.78]` | **`0.4181`** |
| **`hgb_gap_expected`** | `2.6307` `[2.6063, 2.6470]` | `9.6696` `[9.362, 10.175]` | **`0.2867`** `[0.210, 0.360]` | `0.3787 ± 0.0629` | `0.1486` `[0.122, 0.167]` | `10.67` `[5, 16]` | `43.78` `[15.78, 57.78]` | `0.3954` |
| **`hgb_gap_hard`** | **`2.6038`** `[2.5766, 2.6176]` | `8.9710` `[8.626, 9.418]` | `0.2833` `[0.240, 0.350]` | `0.3827 ± 0.0604` | `0.1486` `[0.135, 0.158]` | `6.67` `[4, 9]` | `44.07` `[16.65, 57.78]` | `0.3771` |
| **`hgb_gap_soft`** | `2.6906` `[2.6662, 2.7056]` | `7.2934` `[6.955, 7.929]` | `0.1700` `[0.120, 0.220]` | `0.3993 ± 0.0608` | `0.0976` `[0.090, 0.108]` | `14.00` `[12, 15]` | `59.81` `[57.76, 60.84]` | `0.4036` |
| **`hgb_direct`** | `2.8855` `[2.8773, 2.9016]` | `11.3026` `[11.214, 11.424]` | `0.1433` `[0.130, 0.170]` | `0.2700 ± 0.0762` | `0.0871` `[0.081, 0.095]` | `26.67` `[25, 28]` | `40.99` `[38.44, 43.56]` | `0.3764` |
| `hgb_tail` | `3.0567` `[3.0474, 3.0703]` | `8.9040` `[8.710, 9.138]` | `0.2000` `[0.170, 0.240]` | `0.3273 ± 0.0744` | `0.1051` `[0.095, 0.113]` | `21.00` `[19, 22]` | `41.83` `[40.96, 43.56]` | `0.2861` |
| `hgb_indirect` | `2.8503` `[2.8206, 2.8703]` | **`6.6269`** `[6.267, 7.281]` | `0.1200` `[0.090, 0.150]` | `0.3280 ± 0.0699` | `0.0676` `[0.059, 0.081]` | `21.00` `[20, 22]` | `59.81` `[57.76, 60.84]` | `0.4781` |
| `ridge_interaction` | `3.3397` `[3.3335, 3.3465]` | `11.4511` | `0.1500` `[0.140, 0.160]` | `0.1640 ± 0.0577` | `0.0541` | `32.33` | `47.59` | `0.5806` |
| `ridge_indirect` | `4.2138` | `9.8649` | `0.0300` | `0.1527 ± 0.0602` | `0.0360` | `30.67` | `60.84` | `0.6223` |
| `random_forest` | `4.2702` | `13.8171` | `0.1067` | `0.1487 ± 0.0639` | `0.0541` | `35.67` | `17.80` | `0.6246` |
| `ridge` | `4.3228` | `12.3978` | `0.0700` | `0.1260 ± 0.0545` | `0.0270` | `36.33` | `60.84` | `0.7784` |
| `median` | `7.7804` | `20.4169` | `0.0100` | `0.0160 ± 0.0216` | `0.0045` | `49.00` | `67.92` | `0.0951` |

### Q2 (`Q2_NO2`, $n=1,608$, `V<5` 共 `29` 条) 与 Q3 (`Q3_O3_NO2_FO2`, $n=4,824$, `V<5` 共 `136` 条) 子空间实测表现

| 模型 | `Q2_NO2` `Merged MAE` | `Q2_NO2` `Merged Scr` | `Q2_NO2` `Top-50 V<5 Recall` | `Q3` `Merged MAE` | `Q3` `Merged Scr` | `Q3` `Top-50 V<5 Recall` | `Q3` `Top-50 零带隙误筛` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`hgb_gap_mix` (V1.2)** | `2.5190` | `0.3933` `[0.37, 0.42]` | `0.4368` | `2.5342` | `0.2600` `[0.22, 0.30]` | `0.1912` | `13.33` `[7, 17]` |
| **`hgb_gap_expected`** | `2.5154` | `0.3833` `[0.35, 0.41]` | `0.4023` | `2.5295` | `0.2467` `[0.23, 0.27]` | `0.1691` | `19.33` `[15, 24]` |
| **`hgb_gap_hard`** | **`2.5022`** | `0.3500` `[0.34, 0.37]` | `0.3678` | **`2.4949`** | **`0.2800`** `[0.24, 0.32]` | **`0.2181`** | **`9.67`** `[6, 13]` |
| **`hgb_gap_soft`** | `2.5443` | **`0.4267`** `[0.41, 0.45]` | **`0.5057`** | `2.6488` | `0.1633` `[0.14, 0.20]` | `0.1422` | `17.00` `[12, 20]` |
| `hgb_direct` | `2.7818` | `0.3000` `[0.25, 0.35]` | `0.3793` | `2.7670` | `0.1400` `[0.10, 0.17]` | `0.1078` | `30.33` `[27, 34]` |

---

## 二、核心科学发现与子模型瓶颈量化（实证结论）

1. **彻底否定了“仅凭 `seed=42` 就认为 `expected` 全面超越 `mix`”的假象**：
   - 虽然 `seed=42` 合并 OOF 上 `hgb_gap_expected` (`0.360`) 高于 `hgb_gap_mix` (`0.300`)，但在 `seed=1729` 上 `hgb_gap_expected` **回落至 `0.210`**（反落后 `mix` 的 `0.260` 与 `hard` 的 `0.260`）；三套划分汇总下来，`hgb_gap_mix` 在 **逐折筛选分 (`0.4087`)、`Low-V MAE` (`8.8016` vs `9.6696`)、`Top-50 V<5 召回` (`0.1607`)、零带隙控制 (`5.33`)、跨划分 Top-50 Jaccard (`0.418`) 以及 `Q2_NO2`/`Q3` 均值** 上均与 `expected`/`hard` 互有胜负、无单一绝对赢家；全部 9 组 `expected - mix` 配对整群 Bootstrap 95% 区间均横跨零点。
2. **揭示“合并 OOF vs 逐折”落差的统计机制（折间低尾尺度漂移）**：
   - 在 `seed=42` 上，[fold_scale_drift.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/fold_scale_drift.csv) 实测显示 `hgb_gap_mix` 5 个折外最低预测值波动范围为 `0.6901`（第 1 折）至 `3.0006`（第 4 折），`pred_min_sd = 1.1398`、`pred_p01_sd = 1.0011`。合并 OOF 跨折同台排序时，低截距折挤占高截距折的 Top-25 席位，使 `ALL_02` 全局 Top-25 更易受折间标度漂移影响；边界并列数绝大多数为 `1/1`，说明该差异并非由并列破冰导致。
3. **三大物性子模型瓶颈在三套划分上被完整复现量化**：
   - **`positive` 分类头对低违背材料召回严重不足**（[classifier_metrics.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/classifier_metrics.csv)）：`ALL_02` 三套切分 `PR-AUC` 仅 `0.4853 / 0.5208 / 0.5365`，`hard_recall` 仅 `0.2269 / 0.2361 / 0.2662`；全部 `222` 条 `V < 5` 材料中竟有 **`158 / 151 / 148` 条被判 `p < 0.5`**（例如 `CuSiFO2` `p=0.047`、`ScBeFO2` `p=0.011`、`TiBeO3` `p=0.001`、`TlNbO3` `p=0.000`）。
   - **`gap_positive` 在宽带隙绝缘体严重向内收缩**（[submodel_metrics.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/submodel_metrics.csv)）：在 `gap > 0`（`432` 条）上 `MAE = 0.8619 / 0.8191 / 0.8434 eV`、`RMSE = 1.1486 / 1.0999 / 1.1223 eV`、最大误差高达 `4.0493 / 3.6068 / 3.7728 eV`。例如 [failure_cases.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/failure_cases.csv) 中 **`SrScFO2`**（真实 `gap = 6.3 eV`, `V_true = 40.96`）被预测为 `pred_gap_positive = 2.832 eV`, `V_hat = 3.14`，直接混入 Top-10；**`MgSiO3`**（真实 `gap = 6.9 eV`, `V_true = 57.78`）被预测为 `3.438 eV`, `V_hat = 4.61`，直接混入 Top-50。
   - **`cbm` 与 `vbm` 在全局掩盖了低违背区 10 倍误差跳升**：`cbm` 全局 `MAE` 虽仅 `0.068–0.069 eV`，但在 `V < 5` 子集上 `low_v_mae` 骤升至 **`0.782 / 0.733 / 0.743 eV`**（`Q3` 达 `0.803–0.844 eV`），原因在于 `96.16%` 零带隙金属样本主导了 `vbm/cbm` 拟合树分裂，导致带边关键阈值 `4.50 eV` / `5.73 eV` 出现局部高误差。

---

## 三、交付产物与 SHA-256 校验记录

所有产物均位于 [v2_01_baseline](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/model_comparison.csv)（详见 [output_hashes.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/output_hashes.json)）：
- [experiment_config.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/experiment_config.json): `3fc5720f28d035b1cd623703833dc62764918798b5beaf3835b2f81a2b84` *(注：精确值见 `output_hashes.json`)*
- [metrics_summary.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/metrics_summary.csv): `d9a5b376138f32359be91f9719609e258d5228676cfe534e31e6b020817eec5a`
- [fold_metrics.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/fold_metrics.csv): `6851ea5bd3016e7684619e3fda86f8548012d5ac35fa29626d04394023781141`
- [oof_predictions.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/oof_predictions.csv): `61d8d3450d0fb455e38a43a8d12dbff69cc147edf8fb6c773f8b557036d196d4`
- [model_comparison.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/model_comparison.csv): `04b5f037d1babf7b84dc748aad80b51d6e7c105b0cc616c0c43c645e331b672f`
- [submodel_metrics.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/submodel_metrics.csv): `ecc89f13ecbc5be5594450d4ef2f612322611d8293b3c4bedbd093a6378c5f3c`
- [classifier_metrics.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/classifier_metrics.csv): `539eb208d87c816c4ad65c3d418a82d35add36c3579ccd9989b30e288e382468`
- [fold_scale_drift.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/fold_scale_drift.csv): `14ae365f53c2e658c0c9203c31f109bd4c4975a6f93e919365f19546fcdd991c`
- [failure_cases.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/failure_cases.csv): `4cf3173e08b8e5cbd11c1adf6cf44fb614d28e5fd40bafbf4c234c2d376f2f66`
- [bootstrap_paired_vs_mix.json](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2/experiments/q1_v2/v2_01_baseline/bootstrap_paired_vs_mix.json): `e0268a72c2afe15242e0077197c6ba2e463450f55ee09017e0beb09b905cbf45`
