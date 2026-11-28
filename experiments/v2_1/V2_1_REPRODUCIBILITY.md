# V2.1 复现指南、实验参数清单与数据口径说明

---

## 一、运行环境与硬件依赖

1. **经典物理建模与数学校验环境**（可于沙盒内直接运行）：
   - Python 解释器：`C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe`
   - 核心库版本：`numpy 2.2.6`, `scikit-learn 1.7.2`, `scipy 1.15.3`, `joblib 1.5.2`
   - **Windows 关键环境变量**：运行含 `scikit-learn` 的多进程脚本（`ProcessPoolExecutor`）时**必须设置 `$env:LOKY_MAX_CPU_COUNT='1'`**，避免 `joblib/loky` 子进程探测 CPU 核数挂起或过度竞争线程（每个 worker 内已启用 `threadpoolctl.threadpool_limits(1)`）。
2. **Kaiwu SDK 模拟退火与 SPQC 预检环境**（位于工作区外，需非沙盒权限运行）：
   - Python 解释器：`C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe`
   - SDK 版本：`kaiwu 1.0.7`（`verify_license(209)` 通过；该环境仅含 `kaiwu` 与 `numpy`，不包含 `scipy/sklearn`）。

---

## 二、固定随机种子与实验超参清单

| 模块 / 实验 | 随机种子与交叉验证设置 | 核心参数 |
|---|---|---|
| Track 1 & 2 (`02` CV) | 三组官方 A-B 分组 CV：`42 / 1729 / 31415`（各 5 折）；7 种子池：`[42, 1729, 31415, 2026, 777, 101, 202]` | `CLF_LEAF5`, `GAP_LEAF10`, `LEAF5_PARAMS`, `max_features ∈ {0.85, 1.0}` |
| Track 1 `ExtraTrees` & 深树对照 | `ExtraTrees`: `random_state=42, n_estimators=300, min_samples_leaf=2`; `deep_leaf3`: 5 种子 `[42, 1729, 31415, 2026, 777]` | `deep_leaf3`: `min_samples_leaf=3, max_leaf_nodes=63, max_iter=350, lr=0.05, l2=0.1`; `tailw2`: `gap>3.1` 权重 `2.0` |
| Track 2 配对聚类自助法 | 以 `(A, B)` 化合物对为单位整簇重采样，`n_boot = 1000`，种子同所属划分 `42 / 1729 / 31415` | 报告静态 OOF 上的配对均值差及三划分各自方向一致比例 `lt0 / gt0` |
| Track 3 Kaiwu 本地 SA | 5 批次 × 20 种子 = 100 次退火（`12,800` 样本/矩阵），种子 `20271001 + batch*100 + s`；尺度检验 60 种子 `20280001 + s` | `ANNEALING`（`T_init=64.0, T_cut=0.008`, `negtail_flip=False, sort_solutions=False`） |

---

## 三、完整复现命令序列

以下命令均在 `C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1` 工作树内执行（无须更改 V1/V2 任何文件）：

```powershell
# 1. Track 2 冗余与共线性审计
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track2_redundancy.py

# 2. Track 1 & 2 全量 690 任务 16 核缓存与受控消融汇总（重用已缓存 OOF .npz 时约 2 分钟）
$env:LOKY_MAX_CPU_COUNT='1'
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track1_track2_cache.py --workers 16

# 3. Track 1 宽带隙诊断、风险信号、Conformal 校准与变体对比
$env:LOKY_MAX_CPU_COUNT='1'
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track1_reliability_analysis.py
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track1_model_variants.py
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track1_posthoc_03.py

# 4. Track 3 量子审计、穷举整数规划与矩阵导出
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track3_quantum_audit.py
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track3_advanced_opt.py

# 5. Track 3 Kaiwu SDK 多批次基准与 08/12 预检（需 Kaiwu_Precheck 环境，不提交任何真机任务）
C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track3_kaiwu_sa_eval.py
C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track3_scale_and_license.py
C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track3_sa_occupancy_diag.py
C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\track3_spqc_preflight.py

# 6. V2.1 单元测试与 V1/V2 仓库只读保护验收
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\test_v2_1.py
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1\v2_1\verify_v2_1_protection.py
```

---

## 四、数据隔离与统计边界声明

- **`02` 内在严控**：所有超参探索、模型对照与 Conformal 校准阈值拟合均严格限定于 `02` 五折交叉验证内部。
- **`03` 非独立标注**：`posthoc_03_historical_summary.csv` 记录在 `02` 锁定模型后的单次历史基准回测，已显式标出 `NON_INDEPENDENT_HISTORICAL_03`。
- **`04/07/08` 无标签**：`04_castelli_test_holdout.csv`、`07`、`08` 均不含有真实目标标签，仅检验排序一致性、Top-25 重合度及候选 ID `13153` 的排名稳定性。
- **全部输出文件 SHA-256 清单**：见 [posttask_verification.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/00_version_protection/posttask_verification.json)。
