# 2026 APMCM Problem D — V2.2 唯一正式终版 (`main` / `v2.2.0`)

> **唯一正式版本与交付声明**：
> - **`main`（标签 `v2.2.0`）为本仓库唯一正式发布版本与唯一正式主分支**，打开仓库首页即可直接获取全部正式成果，无需切换分支。
> - **`handoff/final/` 为唯一正式交付入口**：所有论文撰写、评审核验、预测结果、数学公式、不确定性量化、量子真机证据及元素溯源请一律以 [handoff/final/](handoff/final/) 为准。
> - **历史归档声明**：`v2.0.0`（`handoff/v2/`，`6e05421`）、`v2.1.0`（`feat/v2.1-targeted-optimization`，`4ca52a8`）以及 V1.2（`handoff/v1_2/`）仅完整保留作历史归档、对照实验与版本追溯记录，不再作为并列正式交付版本。原 V1 仓库保持严格只读。

---

## 一、唯一正式交付总入口 (`handoff/final/`)

| 模块 / 用途 | 唯一正式入口路径 | 说明 |
| :--- | :--- | :--- |
| **正式交付总览与验收** | [handoff/final/README.md](handoff/final/README.md) · [FINAL_ACCEPTANCE.md](handoff/final/FINAL_ACCEPTANCE.md) · [V2_2_FINAL_INTEGRATION_ACCEPTANCE.md](V2_2_FINAL_INTEGRATION_ACCEPTANCE.md) | `47` 项 SHA-256 清单与全流程验收说明 |
| **论文撰写统一交接包** | [handoff/final/paper/FINAL_PAPER_HANDOFF.md](handoff/final/paper/FINAL_PAPER_HANDOFF.md) · [FINAL_RESULTS_TABLE.csv](handoff/final/paper/FINAL_RESULTS_TABLE.csv) | 叙事骨架、总表与直接可引用结论 |
| **数学公式、边界与局限** | [MATHEMATICAL_FORMULAS.md](handoff/final/paper/MATHEMATICAL_FORMULAS.md) · [SCIENTIFIC_CLAIMS_REGISTER.md](handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md) · [LIMITATIONS.md](handoff/final/paper/LIMITATIONS.md) · [PAPER_EVIDENCE_INDEX.md](handoff/final/paper/PAPER_EVIDENCE_INDEX.md) | 精确违约度公式 `H(d)=[max(0,d)/0.5]^2`、`7.84`、合规红线与局限性 |
| **唯一正式主模型与权重** | [FINAL_MODEL_SPECIFICATION.md](handoff/final/FINAL_MODEL_SPECIFICATION.md) · [FINAL_MANIFEST.json](handoff/final/FINAL_MANIFEST.json) · [OUTPUT_HASHES.json](handoff/final/OUTPUT_HASHES.json) | `PlanC_C5__bag5` (74 维 5 种子 `mf=0.85`: [Q1](handoff/v2/models/q1_v2_final.joblib) / [Q2-Q3](handoff/v2/models/q23_v2_final.joblib)) + 零外数备选 [B2](handoff/v2/models/q1_v2_backup_b2.joblib) |
| **官方 10 列候选预测** | [handoff/final/predictions/](handoff/final/predictions/) (`04`、`07`、`11`、`08`、`12` 与总表) | 与冻结 `handoff/v2/` 逐字节 SHA-256 一致（重放误差 `0.0`） |
| **嵌套 Top-1 CV 与真值边界** | [nested_02_top1_cv_summary.csv](handoff/final/evaluation/nested_02_top1_cv_summary.csv) · [nested_top1_and_head_diagnostics.json](handoff/final/evaluation/nested_top1_and_head_diagnostics.json) · [shortlist_03_and_pools_check.json](handoff/final/evaluation/shortlist_03_and_pools_check.json) · [pool_truth_boundary.csv](handoff/final/evaluation/pool_truth_boundary.csv) | `02` 嵌套 15 折 `Shortlist` Top-1 后悔 `-23.4%` (`Top-50` 零退化)、头级诊断与 `07/08` 真值重合披露 |
| **OOF 诊断与独立 Split Conformal** | [conformal_02_validation.json](handoff/final/uncertainty/conformal_02_validation.json) · [independent_conformal_audit.json](handoff/final/uncertainty/independent_conformal_audit.json) · [handoff/final/uncertainty/](handoff/final/uncertainty/) | 区分 `02` 经验 OOF 诊断（`89.99%`）与独立 `fit->cal->eval`（`90.13%` / `89.75%`），全 5 池共识 `13153 LaTiO2N` 第 1 |
| **Q2/Q3 量子实证、保序与账本** | [spqc_hardware_ledger.csv](handoff/final/quantum/spqc_hardware_ledger.csv) · [timing_and_cost_breakdown.csv](handoff/final/quantum/timing_and_cost_breakdown.csv) · [q3_rank_fidelity_benchmark.csv](handoff/final/quantum/q3_rank_fidelity_benchmark.csv) · [q3_kaiwu_fair_budget_benchmark.csv](handoff/final/quantum/q3_kaiwu_fair_budget_benchmark.csv) | 4 项 SPQC 真机全账本、`prelocked_L3_phys` (`top25=0.84, 18.30% SA`) 与 `blind12_independent_gap8` (`27.86% SA, 2 hits`) |
| **闭合元素表与溯源文档** | [handoff/final/provenance/](handoff/final/provenance/) | 仓内自包含 56 元素物性表、`element_provenance.json`、来源约定与 P08 核验 |
| **复现指南与版本变更** | [REPRODUCIBILITY.md](handoff/final/reproducibility/REPRODUCIBILITY.md) · [PROJECT_STATUS.md](PROJECT_STATUS.md) · [CHANGELOG.md](CHANGELOG.md) | 端到端脚本与版本演进记录 |

---

## 二、快速自包含验收与单元测试命令

```powershell
$env:LOKY_MAX_CPU_COUNT='1'
$py = '..\apmcmdq1\.venv-q1\Scripts\python.exe'  # 或任意满足 requirements 的 Python 环境

# 1. V2.2 统一交付验收（47 项哈希、模型零误差重放、安全检查）
& $py -B -m v2_2.final_acceptance

# 2. V2 历史契约与 V1.2 归档一致性检查
& $py -B -m audit.v2_acceptance
& $py -B -m audit.v12_acceptance --out C:\Temp\v12_acceptance.json

# 3. 单元测试套件（tests + v2_2 + q1_v2）
& $py -B -m unittest discover -s tests -p "test_*.py"
& $py -B -m unittest -v v2_2.test_final_integration
& $py -B -m unittest discover -s experiments/q1_v2/tests -p "test_*.py"

# 4. Kaiwu SDK 8-bit 精度与公平预算 SA 验证（仅本地，零真机消费）
$kwPy = 'C:\Users\diana\Desktop\Kaiwu_Precheck\.venv\Scripts\python.exe'
& $kwPy -B v2_2\kaiwu_precheck_v22.py
& $kwPy -B v2_2\kaiwu_q3_fair_benchmark.py
```

---

## 三、历史归档与溯源说明（非并列正式交付）

- **V2.0 历史快照（`v2.0.0`, `6e05421`）**：完整保留于 [handoff/v2/](handoff/v2/)、`experiments/q2/`、`experiments/q3/` 与 `v2_source.bundle`。
- **V2.1 研究归档（`v2.1.0`, `4ca52a8`）**：保留于 `v2_1/` 与 [experiments/v2_1/](experiments/v2_1/)，对应探索成果已完成评估，正式采纳部分已整合进 V2.2，淘汰及未上真机部分已在 [FINAL_MODULE_INTEGRATION_MATRIX.csv](handoff/final/evaluation/final_module_integration_matrix.csv) 与 [LIMITATIONS.md](handoff/final/paper/LIMITATIONS.md) 中严格降格标注。
- **V1.2 历史归档**：保留于 [handoff/v1/](handoff/v1/)、[handoff/v1_2/](handoff/v1_2/) 与 [handoff/manifest.json](handoff/manifest.json) 供历史对照。
