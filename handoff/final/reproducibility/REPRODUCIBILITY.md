# V2.2 统一端到端复现指南 (`REPRODUCIBILITY.md`)

所有 V2.2 复现与审计均在 `feat/v2.2-final-integration` 工作树（`apmcmdq1-v2.2`）内运行，绝对不写入或修改 V1 (`apmcmdq1`)、`V2 main` (`6e054212`) 或 `V2.1` (`4ca52a8e`)。

## 一键全量验收步骤

```powershell
# 1. 设置环境并重算模型、02 五折 Conformal、对偶排序与全部 5 池输出表
$env:LOKY_MAX_CPU_COUNT='1'
$py = 'C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe'
& $py -B v2_2\run_model_and_uncertainty_audit.py

# 2. 独立审计 Q2/Q3 下游依赖、SPQC 原始回执及 P0-01..P0-06 对账表
& $py -B v2_2\run_quantum_and_p0_audit.py

# 3. 构建 handoff/final/ 与 OUTPUT_HASHES.json
& $py -B v2_2\build_final_handoff.py

# 4. 运行 V2.2 全量终检（重放、哈希、单元测试、V1/V2/V2.1 只读保护）
& $py -B -m v2_2.final_acceptance

# 5. 运行已有 V2 与 V1.2 保留验收及单元测试
& $py -B -m audit.v2_acceptance
& $py -B -m audit.v12_acceptance
& $py -B -m pytest tests experiments/q1_v2/tests v2_2/test_final_integration.py

# 6. Kaiwu SDK 8-bit 精度与反演一致性验证（仅本地 precheck，零真机提交）
C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe -B v2_2\kaiwu_precheck_v22.py
```

## 数据隔离边界声明

- **`02` 严格内置交叉验证**：全部特征选择、Bagging 消融与 `q90_norm` Conformal 分位数均在 `02`（11,256 行）三套 5 折按 `(A,B)` 配对分组划分子集上完成。
- **`03` 非独立历史基准**：`03` 参与过 V2 阶段选型，所有 `03` 回测指标一律标注 `NON_INDEPENDENT_HISTORICAL_03`，不得充当盲测精度声明。
- **`04 / 07 / 11 / 08 / 12` 无标签候选池**：不含真值标签，仅检验模型重放 `diff=0.0`、预测排序一致性及硬件矩阵对齐。
