# APMCM 2026 Problem D — 统一正式交付总入口 (`handoff/final/`)

> **版本与治理声明**：本目录为 V2.2 Final Integration 唯一正式论文与评审交付入口。完整保留历史只读仓库 [apmcmdq1](../../) 外部 V1 与冻结 V2 (`v2.0.0`, `6e0542127e19`)、V2.1 研究基线 (`v2.1.0`, `355735ed0d01`) 资产；**所有未通过验证、负向或仅本地退火的探索方案均明确归类为 `SUPPLEMENTARY` 或 `REJECTED`，绝不冒充正式主结论**。

## 目录索引

| 路径 | 职责说明 |
| :--- | :--- |
| [FINAL_MODEL_SPECIFICATION.md](FINAL_MODEL_SPECIFICATION.md) | 唯一正式主模型 (`PlanC_C5__bag5`)、零外数备选 (`PlanB_B2__single`)、特征、超参及不改写主模型决策依据 |
| [FINAL_ACCEPTANCE.md](FINAL_ACCEPTANCE.md) | `handoff/final/` 独立交付验收摘要 |
| [FINAL_MANIFEST.json](FINAL_MANIFEST.json) & [OUTPUT_HASHES.json](OUTPUT_HASHES.json) | 模型、输入池、官方预测 CSV、不确定性与量子附件完整 SHA-256 清单 |
| [predictions/](predictions/) | 与冻结 V2 逐字节一致的官方 10 列标准预测 (`04` Q1 主/备、`07/11` Q2、`08/12` Q3 及 `12,932` 行总表) |
| [uncertainty/](uncertainty/) | 基于正式 `PlanC_C5__bag5` 自身 5 成员方差的归一化 Split Conformal 校准验证及全部 5 池对偶排序/不确定性表 |
| [quantum/](quantum/) | Q2 (`07/11`) 与 Q3 (`apmcm_q3_gap16_b6`) SPQC 真机正式证据、统一矩阵对比目录与待授权硬件提案 |
| [evaluation/](evaluation/) | V1/V1.2/V2/V2.1/V2.2 统一对比总表、19 模块整合决策矩阵、Q2/Q3 依赖审计与 P0-01..06 冲突对账表 |
| [reproducibility/](reproducibility/) | 统一复现指令、双虚拟环境依赖与 `02` / `03` / 无标签池数据隔离说明 |
| [paper/](paper/) | **论文手专用总交接包**：[FINAL_PAPER_HANDOFF.md](paper/FINAL_PAPER_HANDOFF.md)、证据索引、数学公式、科学主张登记与局限性清单 |

## 快速机器复核入口

```powershell
$env:LOKY_MAX_CPU_COUNT='1'
C:\Users\diana\Desktop\APMCM_D_Q1\apmcmdq1\.venv-q1\Scripts\python.exe -B -m v2_2.final_acceptance
```
