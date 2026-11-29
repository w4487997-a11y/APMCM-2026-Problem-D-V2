# V2.2 统一端到端复现指南 (`REPRODUCIBILITY.md`)

所有 V2.2 复现与审计均在 `feat/v2.2-final-integration` 工作树（`apmcmdq1-v2.2`）内运行，绝对不写入或修改 V1 (`apmcmdq1`)、`V2 main` (`6e054212`) 或 `V2.1` (`4ca52a8e`)。

## 源码Bundle独立恢复

`handoff/v2/v2_source.bundle`是V2源码历史归档，不代表当前GitHub `main`或审计修复分支HEAD。其固定引用为`5e07a00b998cd9298fcbbe957b4b05ce30b8993e refs/heads/v2`，Bundle SHA-256为`da4cff8f1a69c2f326943da1bc28fcbe35e79b661b39996580a7afd8edd73265`。

```bash
git bundle verify handoff/v2/v2_source.bundle
git bundle list-heads handoff/v2/v2_source.bundle
restore_dir="$(mktemp -d)"
git clone -b v2 handoff/v2/v2_source.bundle "$restore_dir/v2-source"
git -C "$restore_dir/v2-source" rev-parse HEAD
git -C "$restore_dir/v2-source" cat-file -e '5e07a00b998cd9298fcbbe957b4b05ce30b8993e^{commit}'
```

Windows PowerShell可将`$restore_dir`替换为`Join-Path $env:TEMP 'apmcm-v2-source-restore'`；恢复目录必须位于当前仓库之外，不得覆盖现有工作树。

## 一键全量验收步骤

```powershell
# 1. 重算模型、02 五折 Conformal、对偶排序与全部 5 池输出表
$env:LOKY_MAX_CPU_COUNT='1'
$py = 'python'  # or the repository's compatible virtual-environment interpreter
& $py -B v2_2\run_model_and_uncertainty_audit.py

# 2. 运行嵌套 Top-1 CV、独立 fit->cal->eval Conformal、Q3 预锁定保序及账本生成
& $py -B v2_2\generate_ledgers.py
& $py -B v2_2\run_nested_top1_and_conformal.py
& $py -B v2_2\run_q3_prelocked_and_blind12.py

# 3. 独立审计 Q2/Q3 下游依赖、SPQC 原始回执及 P0-01..P0-06 对账表
& $py -B v2_2\run_quantum_and_p0_audit.py

# 4. 构建 handoff/final/ 与 OUTPUT_HASHES.json
& $py -B v2_2\build_final_handoff.py

# 5. 运行 V2.2 全量终检（重放、哈希、单元测试、V1/V2/V2.1 只读保护）与独立 unittest
& $py -B -m v2_2.final_acceptance
& $py -B -m audit.v2_acceptance
& $py -B -m audit.v12_acceptance --out "$env:TEMP\v12_check.json"
& $py -B -m unittest discover -s tests -p "test_*.py"
& $py -B -m unittest v2_2.test_final_integration

# 6. Kaiwu SDK 8-bit 精度、公平预算 SA 与盲池 12 验证（仅本地 precheck，零真机提交）
$kwPy = $env:KAIWU_PYTHON  # optional; define only when a compatible local SDK environment exists
& $kwPy -B v2_2\kaiwu_precheck_v22.py
& $kwPy -B v2_2\kaiwu_q3_fair_benchmark.py
```

## 数据隔离边界声明

- **`02` 严格内置交叉验证**：全部特征选择、Bagging 消融与 `q90_norm` Conformal 分位数均在 `02`（11,256 行）三套 5 折按 `(A,B)` 配对分组划分子集上完成。
- **`03` 非独立历史基准**：`03` 参与过 V2 阶段选型，所有 `03` 回测指标一律标注 `NON_INDEPENDENT_HISTORICAL_03`，不得充当盲测精度声明。
- **`04 / 07 / 11 / 08 / 12` 无标签候选池**：不含真值标签，仅检验模型重放 `diff=0.0`、预测排序一致性及硬件矩阵对齐。
