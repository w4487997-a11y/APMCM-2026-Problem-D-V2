# APMCM 2026 Problem D — 统一正式交付总入口 (`handoff/final/`)

> **版本与治理声明**：本目录为 V2.2 Final Integration 唯一正式论文与评审交付入口。仓内保留 V1.2 历史交付、冻结 V2 (`v2.0.0`, `6e0542127e19`)、V2.1 研究基线 (`v2.1.0`, `355735ed0d01`) 资产；**所有未通过验证、负向或仅本地退火的探索方案均明确归类为 `SUPPLEMENTARY` 或 `REJECTED`，绝不冒充正式主结论**。

## 目录索引

| 路径 | 职责说明 |
| :--- | :--- |
| [FINAL_MODEL_SPECIFICATION.md](FINAL_MODEL_SPECIFICATION.md) | 唯一正式主模型 (`PlanC_C5__bag5`)、零外数备选 (`PlanB_B2__single`)、特征、超参及不改写主模型决策依据 |
| [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md) | `handoff/final/` 独立交付验收摘要 |
| [FINAL_MANIFEST.json](FINAL_MANIFEST.json) & [OUTPUT_HASHES.json](OUTPUT_HASHES.json) | 模型、输入池、官方预测 CSV、不确定性与量子附件完整 SHA-256 清单 |
| [predictions/](predictions/) | 与冻结 V2 逐字节一致的官方 10 列标准预测 (`04` Q1 主/备、`07/11` Q2、`08/12` Q3 及 `12,932` 行总表) |
| [uncertainty/](uncertainty/) | 基于 `PlanC_C5__bag5` 5 成员方差的 `02` OOF 经验诊断、严格独立 `fit->cal->eval` Conformal (`independent_conformal_audit.json`) 及 5 池风控表 |
| [quantum/](quantum/) | Q2/Q3 SPQC完整4任务账本、时空拆分表及本地SA补充编码；`prelocked_L3_phys`为事后阈值敏感性，`prelocked_L3_devq`使用训练内预测分位数，`blind12_independent_gap8`是掩码隔离且 oracle-informed 的本地 SA |
| [evaluation/](evaluation/) | V1..V2.2统一对比、已标记无效的Top-1辅助评价原始记录、各池真值重合边界及P0对账表 |
| [provenance/](provenance/) | 仓内闭合元素物性表、`element_provenance.json`、来源约定及 P08 半径核验文档（摆脱外部目录耦合） |
| [reproducibility/](reproducibility/) | 统一复现指令、双虚拟环境依赖与 `02` / `03` / 无标签池数据隔离说明 |
| [paper/](paper/) | **论文手专用总交接包**：[FINAL_PAPER_HANDOFF.md](paper/FINAL_PAPER_HANDOFF.md)、证据索引、数学公式、科学主张登记与局限性清单 |

## 快速机器复核入口

```bash
LOKY_MAX_CPU_COUNT=1 python3 -B -m v2_2.final_acceptance
```
