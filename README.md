# APMCM 2026 D 题 · V2.2 科研成果

本项目使用材料组分与元素描述符预测钙钛矿的综合违约度，再用预测结果选取候选，构建 QUBO 并验证求解。V2.2 正式科学交付固定于 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。V1 是独立的历史研究与写作资源仓库。[V1 归档](https://github.com/w4487997-a11y/APMCM-2026-Problem-D)

## 论文与支撑材料

| 成果 | 固定提交与入口 | SHA-256 |
| --- | --- | --- |
| 30 页最终论文 PDF | `526c1e4bbc0fd927791306ed09ba54cca3c6a5bc` · [下载论文 PDF](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/01_Final_PDF/Dapmcm26312030.pdf) | `687fef7062d239e3109e39f42089b5bbd5b875c6bff05b0e764b1434890b7429` |
| 最终 LaTeX 与七幅图 | 同一论文发布提交 · [LaTeX 工程](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/02_LaTeX_Source) · [绘图源码与导出](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/02_LaTeX_Source/figures) | [完整清单](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/SHA256SUMS) |
| 正式支撑 ZIP | `39bf947e058df55f2fba0c791b12904e5f3b821f` · [下载支撑材料 ZIP](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/39bf947e058df55f2fba0c791b12904e5f3b821f/submission/supporting_materials_30p/Dapmcm26312030fj.zip) · [支撑材料清单](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/39bf947e058df55f2fba0c791b12904e5f3b821f/submission/supporting_materials_30p/SUPPORTING_MATERIALS_MANIFEST.json) | `4f25693bd2af30b5f4032aba892fa845e89304697aaf9a24cdf8fc78bc06a2a3` |
| 04 正式预测 | 科学基线 · [预测 CSV](handoff/final/predictions/q1_holdout_predictions.csv) | `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b` |

支撑 ZIP 包含 308 项。论文附录列出 71 个程序，ZIP 为每个程序提供两条字节一致的路径。正式 04 预测为 3,703 条、10 列，ZIP 内副本与科学基线一致。七幅图为 F01、F02、F03、F04、F05、F08、F09，每幅提供 PDF、PNG 和 SVG。较早发布记录中的 PDF 和 ZIP 配对见[历史索引](archive/README.md)。

[发布状态与制品配对](archive/RELEASES.md)说明科学基线、论文发布分支、支撑材料发布分支和归档导航的分工，并区分历史配对记录。

## 正式科学交付

| 资产 | 入口 |
| --- | --- |
| 总览、交付清单与验收 | [handoff/final/](handoff/final/) · [正式 Manifest](handoff/final/FINAL_MANIFEST.json) · [47 项 SHA-256](handoff/final/OUTPUT_HASHES.json) · [最终验收](handoff/final/FINAL_ACCEPTANCE.md) |
| 代理模型和权重 | [模型规格](handoff/final/FINAL_MODEL_SPECIFICATION.md) · [冻结权重目录](handoff/v2/models/) · [权重与交付文件哈希](handoff/v2/output_hashes.json) |
| 候选预测与数据边界 | [冻结预测](handoff/final/predictions/) · [数据契约](DATA_CONTRACT.md) · [标签及池边界](handoff/final/evaluation/pool_truth_boundary.csv) |
| QUBO 与硬件证据 | [Q2 实验与矩阵](experiments/q2/) · [Q3 实验与矩阵](experiments/q3/) · [SPQC 账本与检查点索引](handoff/final/quantum/spqc_hardware_ledger.csv) · [时间和成本口径](handoff/final/quantum/timing_and_cost_breakdown.csv) |
| 方法、结论与局限 | [正式结果总表](handoff/final/paper/FINAL_RESULTS_TABLE.csv) · [数学公式](handoff/final/paper/MATHEMATICAL_FORMULAS.md) · [科学主张登记](handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md) · [局限性](handoff/final/paper/LIMITATIONS.md) · [元素来源](handoff/final/provenance/) |

Q1 正式模型为 `PlanC_C5__bag5`，02 集三次分组交叉验证的 MAE 为 2.1980，低违约度区间 MAE 为 3.7009。LaTiO₂N（编号 13153）在五个池的代理预测排序中居首，其真值仍缺验证。02 的 OOF 覆盖率 89.99% 属经验诊断；独立 Split Conformal 在 02 和 02+03 的相应边际覆盖率为 90.13% 和 89.75%。[正式结果与评价边界](handoff/final/paper/FINAL_RESULTS_TABLE.csv)

SPQC 账本有四项任务。Q2 的 07、11 池各有 1/10 样本命中；Q3 的早期基线为 0/10 合法。Q3 gap16 的 08、12 池用同一批 10 条样本，分别有 7 条和 4 条合法结果，命中均来自同一个 `sample_index=0`。前三项设备与平台任务 ID 未暴露，gap16 单任务扣费缺独立核验。本地模拟退火证据和上机证据分别登记。[硬件账本](handoff/final/quantum/spqc_hardware_ledger.csv) · [局限性](handoff/final/paper/LIMITATIONS.md)

## 查看与复现

在待核的科学提交根目录执行以下命令。第二条需要锁定的兼容分析环境。硬件历史回执的阅读和哈希校验不需平台账户，复跑硬件另需授权。论文构建与重绘说明见固定发布目录。[科学复现与环境](handoff/final/reproducibility/REPRODUCIBILITY.md) · [论文编译与复绘](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/526c1e4bbc0fd927791306ed09ba54cca3c6a5bc/paper_v2/release/final-candidate/README.md)

```bash
python3 -B audit/reviews/scripts/verify_v22_fix_acceptance.py
python3 -B -m v2_2.final_acceptance
```

Q1 阶段预测另有[历史副本](handoff/q1_v2/)。正式使用与引用以 `handoff/final/predictions/` 为准。P0–P7 阶段记录、早期版本、AI 使用与人工复核及撤回结论见[历史归档索引](archive/README.md)。正式审计历史保存在 [PR #1](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/pull/1) 和 [PR #3](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/pull/3)。
