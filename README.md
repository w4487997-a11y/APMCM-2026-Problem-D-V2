# 2026 APMCM D 题队内协作仓库（V2 正式版 + V2.1 专项研究分支）

> **分支与版本定位**：
> - **`main`（标签 `v2.0.0`，提交 `6e05421`）**：团队**正式冻结交付主版本**（`PlanC_C5__bag5` + 锁定 56 元素属性表 + SPQC Q2/Q3 真机实测验证），入口为 [handoff/v2/manifest.json](handoff/v2/manifest.json) 与 [handoff/v2/ACCEPTANCE.md](handoff/v2/ACCEPTANCE.md)。
> - **`feat/v2.1-targeted-optimization`（标签 `v2.1.0`）**：在完整保留 V2 正式版与 V1.2 档案的前提下，开展的三条专项机制研究与稳健性增强（**未替换 V2 正式主模型与已执行真机结果**）。论文手交接入口见 [V2_1_PAPER_HANDOFF.md](V2_1_PAPER_HANDOFF.md)。

> **代理首选与求解披露**。`LaTiO2N`（ID `13153`）为 V2 代理模型的首选候选（并在 V2.1 58d/74d、5/7 种子与 `q80` 保守风险排序下全部稳居 `04/07/08` 第 1），真实物性尚待验证。SPQC 真机实测均已完成于 V2：Q2 的 `07`、`11` 各命中 1/10；Q3 首轮真机 `0/10` 合法，补充任务 `apmcm_q3_gap16_b6` 返回 10 样本中 `08` 有 `7/10` 合法、`12` 复用同批样本有 `4/10` 合法，两池均命中 `13153` 1 次。[论文补充证据](experiments/q3/hardware_followup/PAPER_EVIDENCE.md) · [复核资料包](handoff/v2_q3_hardware_supplement.zip)

---

## 核心交付与 V2.1 研究入口

| 模块 / 用途 | 路径 |
| :--- | :--- |
| **V2.1 论文手交接与版本边界** | [V2_1_PAPER_HANDOFF.md](V2_1_PAPER_HANDOFF.md) · [CHANGELOG.md](CHANGELOG.md) · [V2.1 总览报告](experiments/v2_1/V2_1_RESEARCH_SUMMARY.md) |
| **V2.1 三大专题与对比表** | [Track 1 可靠性与校准](experiments/v2_1/01_top1_reliability/TOP1_RELIABILITY_REPORT.md) · [Track 2 特征析因](experiments/v2_1/02_feature_marginal_contribution/FEATURE_MARGINAL_CONTRIBUTION.md) · [Track 3 量子编码稳定性](experiments/v2_1/03_quantum_stability/QUANTUM_STABILITY_REPORT.md) · [V2 vs V2.1 对比](experiments/v2_1/V2_VS_V2_1_COMPARISON.csv) |
| **V2.1 负向档案、复现与版本保护** | [失败实验档案](experiments/v2_1/FAILED_EXPERIMENTS.md) · [复现指南](experiments/v2_1/V2_1_REPRODUCIBILITY.md) · [版本保护验收](experiments/v2_1/00_version_protection/VERSION_ISOLATION_VERIFICATION.md) |
| **V2 统一清单与验收（`main` / `v2.0.0`）** | [V2 统一清单](handoff/v2/manifest.json) · [V2 验收说明](handoff/v2/ACCEPTANCE.md) · [V2 机审记录](audit/v2_acceptance.json) |
| **V2 盲测 `04` 与四池预测 (`12,932` 行)** | [04 主预测 (C5)](handoff/v2/q1_holdout_predictions.csv) · [04 备选 (B2)](handoff/v2/q1_holdout_predictions_b2_backup.csv) · [四池汇总](handoff/v2/candidate_predictions.csv) |
| **V2 模型与溯源快照** | [Q1 主模型](handoff/v2/models/q1_v2_final.joblib) · [Q1 备选 B2](handoff/v2/models/q1_v2_backup_b2.joblib) · [Q2/Q3 主模型](handoff/v2/models/q23_v2_final.joblib) · [V2 源码快照](handoff/v2/v2_source.bundle) · [元素属性表](handoff/v2/provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv) |
| **V1.2 保留归档** | [V1.2 清单](handoff/manifest.json) · [V1.2 验收](handoff/v1_2/ACCEPTANCE.md) · [V1.2 预测目录](handoff/v1_2/) |

---

## 独立复现与核验命令

```powershell
# 1. V2 正式验收全套（重放、缺表隔离、V1.2 非干扰及单测）
$q1Python = '..\apmcmdq1\.venv-q1\Scripts\python.exe'
& $q1Python -B -m unittest discover -s tests -v
& $q1Python -B -m unittest discover -s experiments/q1_v2/tests -v
& $q1Python -B -m audit.v12_acceptance --out .local/v12_acceptance.json
& $q1Python -B -m audit.v2_acceptance

# 2. V2.1 单元测试（隔离路径、15 个 Q3 矩阵边界/极值验证、设计矩阵无泄漏）
& $q1Python -B v2_1/test_v2_1.py

# 3. Q2 / Q3 Kaiwu SDK 验收（V2 正式归档复核）
$kwPython = 'C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS = '1'; $env:OMP_NUM_THREADS = '1'
& $kwPython -B -m q2.audit experiments/q2/pool_07 experiments/q2/pool_11 --write-summary experiments/q2/independent_audit.json
& $kwPython -B -m q3.compare
```
