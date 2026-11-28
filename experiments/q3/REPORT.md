# Q3 三种 X 的联合选择与 Kaiwu 验收（V2 正式版）

2026-11-28，北京时间。完成 `08` 主池（8,112 条）与独立 `12` 盲池（1,587 条）的 208 变量联合 QUBO 编码、107 变量投影对照及 120 轮盲池重启。输入切换为基于 `02+03` 联合拟合的 **`C5 (02+03)` 正式模型（`q23_v2_planc_c5_bag5`）** 与已锁定外部元素属性表（[handoff/v2/manifest.json](../../handoff/v2/manifest.json)），原有 V1.2 档案（[handoff/v1_2/](../../handoff/v1_2/) 与 `apmcmdq1` 主分支）完整保留。

> **重要声明**：
> 1. **`LaTiO2N`（ID `13153`）为当前 V2 代理模型的首选候选**（`08` 主池与 `12` 盲池预测均为 `V_hat = 0.0090861681`，与单点排序对照 `A1` 一致排第 1；相比 `V1.2` 误将 `02` 真实超带隙 `4159 NaNbO3`（`gap=3.70, V=1.44`）排为 `08` 首选，V2 已将其下调至 `#70`，同时消除了 `V2-08` 宽带隙氟铝酸盐假阳性）。`13153 LaTiO2N` 处于盲测 `04` 无公开标签区，其真实物性仍待独立验证。
> 2. **本地模拟与 SPQC 真机分列报告**：下文 30/120 轮基准均来自 Kaiwu SDK 1.4.3 本地模拟退火（`SimulatedAnnealingOptimizer`）；`08` 主池已实际提交 Kaiwu SPQC 真机（`TaskMode.OPTIMIZATION`，返回 `10` 个原始样本），因全部 `10` 个样本均破坏独热约束（最低能量 `-14,306` 落在已知非法亚稳能级），**SPQC 真机在 `08` 与复用同批样本解码的盲池 `12` 上均记录为 `0` 合法样本 / `0` 命中**。

| 池 | 合法候选 | 保留 A=B | 代理模型首选候选 | 原始预测 V_hat | 本地模拟退火命中来源（`certified_int8`） |
| --- | ---: | ---: | --- | ---: | --- |
| `08` 主池 | 8,112 | 156 | La–Ti–NO₂，ID 13153 | 0.0090861681 | 种子 `20261144`，样本索引 `127` |
| `12` 盲池 | 1,587 | 30 | La–Ti–NO₂，ID 13153 | 0.0090861681 | 30 轮种子 `20261144` 索引 `127`（120 轮追加另命中 `2` 次） |

[08 枚举榜](pool_08/q3_oracle.csv) · [12 枚举榜](pool_12/q3_oracle.csv) · [V2 统一验证依据](../q1_v2/v2_09_q23_staging/V2_09_Q23_STAGING_ACCEPTANCE.md)

## 208 变量精确编码

用 `156` 个独热变量表示 `(A, X)`、`52` 个独热变量表示 `B`（`m`、`n` 为置位计数），两池各有 `21,527` 个非零二次耦合、209 个 Ising 自旋。`08` 最大 QUBO 残差 `3.322×10⁻¹⁶`、Kaiwu 转换与 SDK 最大残差 `3.970×10⁻¹²` / `5.457×10⁻¹²`；`12` 分别为 `3.311×10⁻¹⁶`、`5.358×10⁻¹²` / `1.091×10⁻¹¹`，全部低于 `10⁻⁸` 容差。[08 QUBO 验收](pool_08/q3_energy_audit.json) · [Ising 约定](pool_08/ising_mapping.json) · [变量映射](pool_08/q3_mapping.json)

## 适配 int8 并保留原最优

* **直接量化失败**：Kaiwu 直接量化在 `08` 主池产生非法状态最小能量 `−17,480.0`，低于合法最小能量 `−17,380.0`，且合法最优选扩大为 `42` 个并列解（`12` 盲池非法能量 `−20,946.0 < −20,726.0`）；在本地模拟退火中，`direct_int8` 于 `08` 与 `12` 合法样本数均为 **`0 / 3,840`**。[08 量化扫描](pool_08/precision_sweep.csv) · [12 量化扫描](pool_12/precision_sweep.csv)
* **平移计数整数 QUBO（`count_shift_ceil_1`）**：两池均采用 `D = ceil(1 × C)` 配合不对称惩罚 `0.5(m−1)² + 4(n−1)² − 3(m−1)(n−1)`，8× 缩放得精确 `int8` Ising 矩阵：两池最大绝对系数均仅 **`94`**，`legal_min = −14,310.0 < illegal_probe_min = −14,306.0`，且在全部 `157 × 53` 种占位数下认证非法下界严格等于 **`0.5`** QUBO 单位。两份 `209×209` 矩阵均通过 Kaiwu `adjust_ising_matrix_precision` 零改写预检（`sdk_int8_preflight = True`）。因 `L=1` 仅保护唯一全局最优，整数化后 `08`/`12` Top-50 重合率分别为 `2%` 与 `4%`，多材料筛选请保留原始浮点 `V_hat`。[08 整数选择](pool_08/precision_selection.json) · [12 整数选择](pool_12/precision_selection.json)

## Kaiwu 本地模拟退火与盲池重启

均使用 Kaiwu SDK 1.4.3 本地 `SimulatedAnnealingOptimizer`（非真机运行）：主批次每配置 `30` 轮（种子 `20261127–20261156`），`12` 盲池另追加 `120` 轮重启（种子 `20261157–20261276`）：

| 池与批次 | 配置 | 合法样本 / 原始样本 | 命中枚举最优 | 最低合法原始 V_hat |
| --- | --- | ---: | ---: | ---: |
| `08`，30 轮 | 浮点 | `293 / 3,840` | `0` | `0.0618116725` (`15668 LaSiO2N`) |
| `08`，30 轮 | 直接 int8 | `0 / 3,840` | `0` | `NA` |
| `08`，30 轮 | 适配 int8 | **`1,232 / 3,840`** | **`1`** | **`0.0090861681` (`13153 LaTiO2N`)** |
| `12`，30 轮 | 浮点 | `158 / 3,840` | `0` | `0.0252577555` (`14912 CaTaO2N`) |
| `12`，30 轮 | 直接 int8 | `0 / 3,840` | `0` | `NA` |
| `12`，30 轮 | 适配 int8 | **`209 / 3,840`** | **`1`** | **`0.0090861681` (`13153 LaTiO2N`)** |
| `12`，追加 120 轮 | 浮点 | `648 / 15,360` | `0` | `0.0172411126` (`12156 SrNbO2N`) |
| `12`，追加 120 轮 | 适配 int8 | **`1,017 / 15,360`** | **`2`** | **`0.0090861681` (`13153 LaTiO2N`, `seed 20261198` 等)** |

`08` 浮点与适配 `int8` Ising 矩阵分别占 `349,448` 与 `43,681` 字节（未压缩）。相比 `V1.2` 在 `12` 盲池 30 轮 `0` 命中、120 轮 `1` 命中，V2 在 `12` 池 30 轮即实现 `1` 次命中并在 120 轮追加重启实现 `2` 次命中。[08 求解](pool_08/solver_summary.json) · [12 求解](pool_12/solver_summary.json) · [12 追加求解](blind_restarts/solver_summary.json) · [成本表](pool_08/resource_cost.csv)

## 107 变量成对最小二乘投影对照

在 `08` 同批 `C5` 评分表上拟合 107 逻辑变量（`52+52+3`）全网格投影：投影 MAE `1.5654`、RMSE `2.7404`；与原始排序在 `Top-10 / 25 / 50 / 100` 重合率为 `40% / 28% / 40% / 38%`。投影数学最优选为 `18771 AlZrO2N`（原 `V_hat = 7.0485`, 差距 `+7.0395`, `exact_winner_selected = False`）；`direct_int8` 下空选态能量 `−15,154.0 < −14,982.0`（破坏合法最优）且 `30` 轮本地求解 `0` 命中（`135/3,575` 合法）。正式 Q3 继续采用保全局最优的 208 变量模型。[投影指标](projection_08/q3_projection_metrics.csv) · [编码对照](q3_encoding_comparison.csv) · [精度对照图](figures/q3_precision_tradeoff.svg)

## SPQC 真机实测结果与复现

`08` 与 `12` 两份真机输入 [ising_hardware_int8.csv](pool_08/ising_hardware_int8.csv) 的 SHA-256 均为 `3cfd67dc209b6b8273cf98d138287541d90f109c99aae393e4c8094b755bed8e`（`209` 自旋，`count_shift_ceil_1`），且已逐项核对 `q3_mapping.json` 中 `(A, X)` 156 项与 `B` 52 项及参考自旋索引 `208` 在两池完全一致。现已向 Kaiwu SPQC 提交 `08` 主池 `apmcm_d_v2_q3_08`（`TaskMode.OPTIMIZATION`，`code=1000` `计算成功`），并将同一批真机样本按 `12` 的 `1,587` 个盲池合法约束复核解码（`shared_task_with_pool = "08"`；SDK `get_task_result` 未提供数字 `task_id` 与机台名字段，平台侧共用任务名 `apmcm_d_v2_q3_08`）：

| 池 | 任务归属（`task_name`） | 提交 / 完成时间（北京时间） | SDK `time_consume`（原值，单位未标明） | 原始样本 | 独热 / 合法样本 | 命中枚举最优 | 真机最低 Ising 能量与诊断 |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `08` 主池 | `apmcm_d_v2_q3_08` | `14:57:34` / `14:58:18` | `15695.4` | `10` | `0 / 0` (`0.0%`) | **`0`** | `E = -14,306`（`idx=0 B=Fe`, `idx=1 B=Cs`，均 `count_U=0, count_B=1`） |
| `12` 盲池 | 共用 `apmcm_d_v2_q3_08` | 共用 `08` 作业 | 共用 `08` | `10` | `0 / 0` (`0.0%`) | **`0`** | 同上（已核对映射一致，无合法候选） |

SPQC 真机样本与本地复算 Ising 能量最大残差为 `0.0`。`08` 最低两条 SPQC 样本精确落在本池整数域认证的**非法亚稳能级** `illegal_probe_min_ising_energy = -14,306.0`（仅高出唯一合法全局最优 `13153 LaTiO2N` 的 `-14,310.0` 共 `4` 个整数单位，即 `0.5` QUBO 惩罚单位）。相比本地 `SimulatedAnnealingOptimizer` 每配置抽取 `3,840` 个样本命中 `1` 次，单次 SPQC `Optimization` 仅返回 `10` 个样本而在 `209` 自旋高维约束下未穿过 `-14,306 → -14,310` 末级能垒，两池在本批基线矩阵下均如实记为 `未命中（0 合法样本）`。[08 作业状态](pool_08/hardware_jobs.json) · [12 作业状态](pool_12/hardware_jobs.json)

> **后续改进编码 SPQC 真机实测（2026-11-28）**：针对上述非法能级间隔仅为 `4` 的瓶颈，后续在不改动原始 `V_hat` 与候选池的前提下，采用惩罚 `A=1, B=6, G=-3, DU=-1, DB=0` 并整体加倍 Ising 系数（`a1_b6_g-3_u-1_b0_x2`，非法能量下界间隔增至 `16`）重新提交 SPQC-550 任务 `apmcm_q3_gap16_b6`（`task_id = 84480e66fc1a4e279ee0c4127e45d9a6`）：`10` 个回传样本中，`08` 主池达 **`7/10` 合法并命中唯一代理最优 `13153 LaTiO2N` 1 次**（`idx=0, E=-17,796`），`12` 盲池复用同批样本解码达 **`4/10` 合法并命中 1 次**（`13153` 真实物性仍待独立验证）。完整参数认证、本地 60 种子对照与逐样本解码见 [论文补充证据](hardware_followup/PAPER_EVIDENCE.md) 与 [独立复核](hardware_followup/independent_verification.json)。

```powershell
$q3Python = '..\..\Kaiwu_Precheck\.venv\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
& $q3Python -B -m q3.run --pool 08 --out .local/q3_replay_08
& $q3Python -B -m q3.run --pool 12 --out .local/q3_replay_12
& $q3Python -B -m q3.compare
& $q3Python -B -m spqc.spqc_runner decode --pool 08
& $q3Python -B -m spqc.spqc_runner decode --pool 12 --source-pool 08
```

[独立验收](independent_audit.json) · [08 清单](pool_08/run_manifest.json) · [12 清单](pool_12/run_manifest.json)
