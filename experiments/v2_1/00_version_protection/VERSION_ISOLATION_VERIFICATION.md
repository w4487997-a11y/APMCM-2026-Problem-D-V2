# V1、V2 正式版与 V2.1 实验工作区版本保护与隔离验收报告

## 1. 工作区拓扑与 Git 隔离结构

| 版本角色 | 本地物理路径 | 分支与来源提交 | 远程仓库绑定 | 任务前后变更情况 |
|---|---|---|---|---|
| **V1 历史与队友论文区（严格只读）** | `C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1` | `main` (`6c1590955c4fdfa9875640a119996888cb31a4e2`) | `https://github.com/w4487997-a11y/APMCM-2026-Problem-D.git` | **0 修改、0 提交、0 推送**（`8` 条既有队友/工作区状态原封不动） |
| **V2 正式冻结终版（完整保留）** | `C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2` | `main` (`6e0542127e198cab216499f30b8cbe41103e22d3`) | `https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2.git` | **0 修改、0 合并、0 推送**（`status --porcelain` 全程为空） |
| **V2.1 专项优化隔离工作树** | `C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1-v2.1` | `feat/v2.1-targeted-optimization`（派生自 `6e05421`） | 未执行任何 `push` 或 `merge` | 仅新增 `v2_1/` 与 `experiments/v2_1/`（54+ 产物文件） |

---

## 2. 任务前后 SHA-256 逐一比对（[pretask_verification.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/00_version_protection/pretask_verification.json) vs [posttask_verification.json](file:///C:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1-v2.1/experiments/v2_1/00_version_protection/posttask_verification.json)）

* **V1 核验结果**：`v1_exact_match_with_pretask = true`
  * `DATA_CONTRACT.md`：`413502dd9e4f33135cf156be9ca5dac96b561b7c79dbb83f945eafa7a3e8c6ac`
  * `audit/v12_acceptance.json`：`d4729ee4f42dfe457aefa5cb3de01974968d521151e08f88c1ba21806d8b5148`
  * `handoff/v1_2/manifest.json`：`48c52c11cd738f355ab4fcf86b9d7119e99f51b8ebeef66bfbe5d363a278f36f`
  * `handoff/v1_2/ACCEPTANCE.md`：`eb7804da9bf9b293c60e0adcbb369762567433790300a46743802d378bd1bad6`

* **V2 正式版核验结果**：`v2_exact_match_with_pretask = true`
  * `DATA_CONTRACT.md`：`57bd630227b0f9903c2ac019d9e7474a0d96b5ae70519d368108b370e7c0d11b`
  * `audit/v2_acceptance.json`：`3fcd36cb7eec07f9eecde7cbf0831726d497862e5b25de72682c83383becf8ab`
  * `handoff/v2/manifest.json`：`6139b25056fc7b217f63ef5197455ae894b6e41c0a0a00d504a71ad0ecddd59a`
  * `handoff/v2/output_hashes.json`：`76afee6037031c70fb0e97287fde8777aa456ca32ea6e5bc4723c8735b561abc`
  * `handoff/v2/models/q1_v2_final.joblib`：`0d9fdcbf4b7148be9d23f10fbe5b3934ef1f1753a8f9613aae11f17df2b0a3c7`
  * `handoff/v2/models/q1_v2_backup_b2.joblib`：`12b9e2f04bcd51fb0f94796a3f433e1734dcd58da4a25486581918d5bab2cd7b`
  * `handoff/v2/models/q23_v2_final.joblib`：`c7c64f1657d5e4afd0566929e355665cf5593cabc372dc4750908b6e5d559c60`

* **远程操作与硬件费用核验**：全过程 `0` 次 `git push` / `git merge` / `V1` 文件操作，`0` 次新建 SPQC 付费提交。
