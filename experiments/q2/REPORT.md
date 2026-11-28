# Q2 固定 NO₂ 的候选筛选与 Kaiwu 求解（V2 正式版）

2026-11-28，北京时间。主实验使用 `07` 全池（2,704 条），`11` 作为独立盲池对照（529 条）。输入评分切换为基于 `02+03`（15,225 行）联合训练的 **`C5 (02+03)` 正式模型（`q23_v2_planc_c5_bag5`）** 及已锁定的外部元素属性表（[handoff/v2/manifest.json](../../handoff/v2/manifest.json)）。既有 V1.2 交付与档案（[handoff/v1_2/](../../handoff/v1_2/) 及 `apmcmdq1` 主分支）完整保留未覆盖。

> **重要声明**：
> 1. **`LaTiO2N`（ID `13153`）为当前 V2 代理模型的首选候选**（`07` 与 `11` 两池均预测 `V_hat = 0.0090861681`，且与单点排序对照 `A1` 一致排第 1）。`13153` 位于 `04` 未知盲区 `(La, Ti)` 配对，该结果针对代理预测值，材料真实物性尚待 DFT/实验独立检验。
> 2. **本地模拟与 SPQC 真机分列报告**：下文 `3,840` 样本基准来自 Kaiwu SDK 1.4.3 本地模拟退火（`SimulatedAnnealingOptimizer`）；两池亦已以 `TaskMode.OPTIMIZATION` 实机提交 Kaiwu SPQC 完成验证，各自返回 `10` 个原始自旋样本并均在 `sample_index=0` 命中 `13153 LaTiO2N`（真机合法率 `1/10 = 10.0%`）。

| 项目 | 07 主实验 | 11 盲池对照 |
| --- | ---: | ---: |
| 合法有序 A、B 配对 | 2,704 | 529 |
| 保留 A=B | 52 | 10 |
| 二元变量 / Ising 自旋 | 104 / 105 | 104 / 105 |
| 浮点 QUBO 非零二次耦合 | 5,355 | 5,355 |
| 经典枚举最低 V_hat（`q23_v2_planc_c5_bag5`） | 0.0090861681 | 0.0090861681 |
| 模型首选候选（Kaiwu 本地模拟适配 int8 命中） | La–Ti–NO₂，ID 13153 | La–Ti–NO₂，ID 13153 |

`11` 按自身合法候选表重建代价、掩码、QUBO 与 Ising 矩阵并独立调用本地求解器。[07 枚举](pool_07/q2_oracle.csv) · [11 枚举](pool_11/q2_oracle.csv)

## 浮点模型与能量验收

固定 `X=NO₂`。用两个各含 52 项的独热向量 `a`、`b` 分别表示 `A`、`B`。合法配对的 `V_hat` 在各自池内线性缩放到 `[0, 1]`，非法格代价为 `2`：

```text
E(a,b) = aᵀCb + 2(sum(a)−1)² + 2(sum(b)−1)².
```

两池均通过 `2×2` 小规模 16 态与参考自旋双定向验证及全量合法态能量对账。`07` 的 QUBO 最大残差为 `3.322×10⁻¹⁶`，Kaiwu QUBO→Ising 转换残差为 `7.621×10⁻¹³`，SDK 能量复算最大残差 `1.819×10⁻¹²`；`11` 对应残差分别为 `3.053×10⁻¹⁶`、`2.300×10⁻¹²`、`3.183×10⁻¹²`（均远小于统一容差 `10⁻⁸`）。[07 QUBO 验收](pool_07/q2_energy_audit.json) · [07 Ising 约定](pool_07/ising_mapping.json) · [11 验收](pool_11/q2_energy_audit.json)

## 8 位整数适配

* **直接量化反例**：主池 `λ=2` 时，Kaiwu 直接精度调整后非法探针最小 Ising 能量为 `−14,522.0`，低于全部合法态最小能量 `−14,402.0`，合法最优变为 `9` 个并列解且丢失原全局最优（`same_optimum_set = False`）；盲池 `11` 上 `direct_int8` 同样未保持原唯一最优（且 30 轮本地采样合法数为 `0`）。[07 精度扫描](pool_07/precision_sweep.csv) · [11 精度扫描](pool_11/precision_sweep.csv)
* **保最优整数化（`ceil(L × C)` + 半整数惩罚 `0.5`）**：经 `8×` 无舍入放大后，`07` 锁定 `L=1`（最大绝对系数 `102`，`legal_min = −10,510.0 < illegal_probe_min = −10,506.0`），`11` 锁定 `L=3`（最大绝对系数 `122`，`legal_min = −11,238.0 < illegal_probe_min = −11,234.0`）。两份硬件 `int8` 矩阵均通过对称、零对角、`[−128, 127]` 与 Kaiwu `adjust_ising_matrix_precision` 零改写预检（`sdk_int8_preflight = True`）。因 `07` 压缩至 `L=1` 仅保留唯一最优为 `0`（其余合法态为 `1`），与原浮点 Top-50 重合率 `4%`（`11` `L=3` 为 `32%`），多材料排序筛选请以 `handoff/v2/` 原始浮点 `V_hat` 为准。[07 整数矩阵](pool_07/ising_hardware_int8.csv) · [11 整数矩阵](pool_11/ising_hardware_int8.csv) · [07 适配记录](pool_07/precision_selection.json)

## Kaiwu 本地模拟退火与成本

使用 Kaiwu SDK 1.4.3 本地 `SimulatedAnnealingOptimizer`（不代表真机实测结果），每配置运行 `30` 轮（种子 `20261127–20261156`），每轮最多返回 `128` 个样本（其中 `07` 池 `direct_int8` 的 30 轮实际返回 `3,516` 个样本，其中 `410` 个合法，命中数为 `0`；其余配置均实际返回 `3,840` 个样本）：

| 池 | 路线 | 合法样本 / 原始样本 | 命中枚举最优样本 | 含命中的运行 / 30 | 合法 SDK 样本最低 V_hat（`id`） |
| --- | --- | ---: | ---: | ---: | ---: |
| `07` | 浮点 | `602 / 3,840` | `0` | `0` | `0.0172411126` (`12156 SrNbO2N`) |
| `07` | 直接 int8 | `410 / 3,516` | `0` | `0` | `0.1167797922` (`8090 BaTaO2N`) |
| `07` | 适配 int8 (`ceil_1`) | **`1,495 / 3,840`** | **`1`** | **`1`** | **`0.0090861681` (`13153 LaTiO2N`, seed `20261142`, idx `71`)** |
| `11` | 浮点 | `342 / 3,840` | `1` | `1` | `0.0090861681` (`13153 LaTiO2N`, seed `20261135`, idx `69`) |
| `11` | 直接 int8 | `0 / 3,840` | `0` | `0` | `NA` |
| `11` | 适配 int8 (`ceil_3`) | **`108 / 3,840`** | **`5`** | **`5`** | **`0.0090861681` (`13153 LaTiO2N`, seed `20261127`, idx `119`)** |

两池浮点 Ising 矩阵各占 `88,200` 字节，`int8` 矩阵占 `11,025` 字节（未压缩）。[07 样本总表](pool_07/solver_summary.json) · [11 样本总表](pool_11/solver_summary.json) · [资源分项](pool_07/resource_cost.csv) · [误差归因](pool_07/error_attribution.csv)

## SPQC 真机实测结果与复现

两池均采用经 `int8` 零改写预检的 [07 整数矩阵](pool_07/ising_hardware_int8.csv)（SHA-256 `7691364cd5b04465dd88af9e459c6a0bccfd406f6279ed4030dfe1555e89ea22`，`105` 自旋）与 [11 整数矩阵](pool_11/ising_hardware_int8.csv)（SHA-256 `809f80ab4f4cbe3a4d6a366f023b01f1b6a2413bb7f767d1e21a7913423bc0c4`，`105` 自旋），通过 Kaiwu SDK 1.4.3 `CIMOptimizer(..., task_mode='optimization', wait=False)` 实测完成（状态 `COMPLETED`，平台返回码 `code=1000` / `计算成功`）。SDK `get_task_result` 原始回传未单独提供数字 `task_id` 与机台名字段，平台侧以 `(task_name, 矩阵 MD5)` 及 OSS 结果路径唯一标识：

| 池 | SDK `task_name` | 提交时间（北京时间） | 完成时间（北京时间） | SDK `time_consume`（原值，单位未标明） | 原始样本 | 独热 / 合法样本 | 命中枚举最优 | 最优合法候选与 Ising 能量 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `07` 主池 | `apmcm_d_v2_q2_07` | `2026-11-28T14:57:03+08:00` | `2026-11-28T14:59:43+08:00` | `1150.968` | `10` | `1 / 1` (`10.0%`) | **`1`** | `13153 LaTiO2N`（`V_hat=0.0090861681`, rank `1`, `E = -10,510`, `idx=0`） |
| `11` 盲池 | `apmcm_d_v2_q2_11` | `2026-11-28T15:01:05+08:00` | `2026-11-28T15:01:55+08:00` | `4745.216` | `10` | `1 / 1` (`10.0%`) | **`1`** | `13153 LaTiO2N`（`V_hat=0.0090861681`, rank `1`, `E = -11,238`, `idx=0`） |

独立参考自旋解码与平台回传哈密顿量全样本复算最大残差均为 `0.0`（其余 `9/10` 原始样本因破坏独热约束被拦截，未记为合法候选）。真机原始回传、自旋矩阵与逐行解码留存于 `spqc_hardware/` 并登记于 [07 真机状态](pool_07/hardware_jobs.json) 与 [11 真机状态](pool_11/hardware_jobs.json)。

在 `apmcmdq1-v2` 下使用 `Kaiwu_Precheck\.venv\Scripts\python.exe`（CPython `3.10.11`、Kaiwu `1.4.3`、`kaiwu-community 1.0.7`、`NumPy 2.2.6`）：

```powershell
$q2Python = '..\..\Kaiwu_Precheck\.venv\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
& $q2Python -B -m q2.run --pool 07 --out .local/q2_replay_07
& $q2Python -B -m q2.run --pool 11 --out .local/q2_replay_11
& $q2Python -B -m q2.audit experiments/q2/pool_07 experiments/q2/pool_11
& $q2Python -B -m spqc.spqc_runner decode --pool 07
& $q2Python -B -m spqc.spqc_runner decode --pool 11
```

独立审计逐行核验 `3,233` 个合法候选、系数整数域还原、`22,736` 条本地 SA 原始样本及两池各 `10` 条 SPQC 真机回传样本。[07 清单](pool_07/run_manifest.json) · [11 清单](pool_11/run_manifest.json) · [独立验收](independent_audit.json) · [精度与求解对照图](figures/q2_precision_tradeoff.svg)
