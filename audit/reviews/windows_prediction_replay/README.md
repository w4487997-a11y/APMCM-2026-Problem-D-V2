# V2.2 六张冻结预测表的 Windows 只读复验

复验固定使用 PR #1 的 `a08a295b9b969f60039b3869b0cf8fd7bd913180`。分支名相同但提交不同也会阻断。建议使用专门的干净检出，将本工具目录作为未跟踪文件复制到该检出的 `audit/reviews/windows_prediction_replay/`。已有检出带有未提交修改时，请使用另一份干净检出。

## 在 PowerShell 运行

1. 准备上述提交的检出。若手头的仓库已经包含该提交，可在干净检出中执行以下命令。工具本身不会切换提交或访问网络。

   ```powershell
   Set-Location 'C:\work\APMCM-2026-Problem-D-V2'
   git switch --detach a08a295b9b969f60039b3869b0cf8fd7bd913180
   git rev-parse HEAD
   ```

2. 激活原始 Windows / Python 3.10.11 环境，进入复制好的工具目录并运行。

   ```powershell
   Set-Location 'C:\work\APMCM-2026-Problem-D-V2\audit\reviews\windows_prediction_replay'
   .\run_windows_replay.ps1
   ```

   工具目录放在仓库外时，请显式传入仓库路径。也可指定原始环境的解释器。

   ```powershell
   .\run_windows_replay.ps1 -RepoRoot 'C:\work\APMCM-2026-Problem-D-V2' -PythonExe 'C:\original-env\Scripts\python.exe'
   ```

若当前检出无法提供精确提交，请停止，等取得该版本后再运行。脚本不会安装、升级或调整 Python 环境。`requirements-replay.txt` 记录的是该提交中 `handoff/v2/manifest.json` 锁定的版本。历史记录没有锁定 pandas，推理也未使用 pandas，报告会如实记录其安装版本或缺失状态。

## 校验与报告

- 导入冻结模型前，核对平台、Python 和依赖版本、Git HEAD、已跟踪文件状态，以及三个模型、元素表、五份官方输入和六张冻结表的 SHA-256。文件位置及哈希以固定版本的 `FINAL_MANIFEST.json`、`OUTPUT_HASHES.json` 和 V2 归档清单为准。
- C5 和 B2 按官方 04 输入顺序运行。Q2/Q3 按原始 07、08、11、12 次序构建候选并集，对冻结模型推理一次，再按候选 ID 回填四张表。各表另行检查官方 ID 顺序及身份字段。
- CSV 的 `V_hat` 十进制文本用 Python `float` 读取，与重放的 float64 逐项用 `==` 比较，无容差、无预舍入。有限值单独计数。NaN、Inf、缺失或重复 ID 分开记录。相对误差以冻结值的绝对值为分母，冻结值为零且重放值不为零时记为 `Infinity`。
- 输出保存在仓库外的 `%TEMP%\v22-windows-replay-<ID>\`，PowerShell 会打印位置。请回传 `windows_replay_result.json` 和 `windows_replay_report.md`。报告给出各表的行数、ID 顺序、相等和非零差异数量、最大绝对及相对误差、首个差异的数据行与 CSV 行号、候选 ID、字段及两个值。

| 退出码 | 状态 | 判定 |
| ---: | --- | --- |
| 0 | PASS | 六张表的每个预测值严格相等，结构检查通过 |
| 1 | FAIL | 任一值存在非零差异，或发现表结构、ID、非有限值等异常 |
| 2 | BLOCKED | 平台、版本、提交、哈希、文件或其他前置条件不满足，无法完成复验 |

复验只加载已冻结模型进行预测，生成的两份报告均在仓库外。冻结 CSV、权重、输入和哈希清单保持原样。
