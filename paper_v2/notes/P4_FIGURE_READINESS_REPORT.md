# APMCM 2026 Problem D V2 · P4 原创图表就绪报告

**2026-11-29（北京时间） · 7 幅主图完成并通过本地验收 · 待用户确认取舍**

本地 `HEAD` 与 `origin/main` 同为 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。制图采用该提交的正式交付和证据索引指向的只读归档。使用上一轮补充的[章节证据映射](CHAPTER_EVIDENCE_MAP.csv)与[图表计划](INITIAL_FIGURE_PLAN.md)，按 [SC-01–SC-07](../../handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md)约束数据、公式和图注。图表及清单仅在本地保存。 [科学基线提交](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/commit/55017b64119a330fd423ccdc83e7dfbf1ba63ef5)

## 1. 主图与来源

数据源字段和 SHA-256、绘图模块、三种导出路径及哈希均见[图表清单](../manifests/P4_FIGURE_MANIFEST.json)。以下 `handoff/final/` 为主入口，硬件证书和历史映射以其[正式索引](../../handoff/final/paper/PAPER_EVIDENCE_INDEX.md)指向的文件为准。

| 图 | 论文位置及内容 | 主要数据来源 | 导出 |
| --- | --- | --- | --- |
| F01 总体技术路线 | §1.2。区分 Q1 的 02-only 权重与 Q2/Q3 的 02+03 重拟合。先做经典合法枚举，再用编码和硬件样本核对代理最优可达性。 | `FINAL_MANIFEST.json`，`evaluation/q23_dependency_audit.json`，`evaluation/pool_truth_boundary.csv` | [PDF](../figures/exports/F01_research_framework.pdf) · [SVG](../figures/exports/F01_research_framework.svg) · [PNG](../figures/exports/F01_research_framework.png) |
| F02 数据切分及重合边界 | §§3.1–3.2。列出七池行数、07/08 与 02+03 的精确重合、盲池边界及 04 的反向 A/B 关联。 | `evaluation/pool_truth_boundary.csv` | [PDF](../figures/exports/F02_dataset_splits.pdf) · [SVG](../figures/exports/F02_dataset_splits.svg) · [PNG](../figures/exports/F02_dataset_splits.png) |
| F03 Q1 代理结构与带隙罚 | §4.1。分开显示七头的五种子聚合、正式点分数和辅助离散度。真值罚按有符号带隙计算，代理正值头单独投影。 | `FINAL_MANIFEST.json`，`FINAL_MODEL_SPECIFICATION.md`，`paper/MATHEMATICAL_FORMULAS.md` §I | [PDF](../figures/exports/F03_surrogate_architecture.pdf) · [SVG](../figures/exports/F03_surrogate_architecture.svg) · [PNG](../figures/exports/F03_surrogate_architecture.png) |
| F04 Q1 代理性能 | §4.2.1。四个配置按 02 同协议比较全体 MAE、低尾 MAE 和 Scr。03 为单列的选模相关历史回放。 | `evaluation/formal_model_selection_evidence.json`，`paper/FINAL_RESULTS_TABLE.csv` | [PDF](../figures/exports/F04_q1_performance.pdf) · [SVG](../figures/exports/F04_q1_performance.svg) · [PNG](../figures/exports/F04_q1_performance.png) |
| F05 实测覆盖率 | §4.2.2。并列 OOF、02 组隔离评估及 02+03 组隔离评估。标出总体与真实低尾分母、02 三次评估及其均值。 | `uncertainty/conformal_02_validation.json`，`uncertainty/independent_conformal_audit.json` | [PDF](../figures/exports/F05_observed_coverage.pdf) · [SVG](../figures/exports/F05_observed_coverage.svg) · [PNG](../figures/exports/F05_observed_coverage.png) |
| F08 QUBO–Ising 映射 | §7.1。给出参考自旋、解码、哈密顿量符号和回算口径。历史 Pool 12 浮点与 gap16 整数回执分列。 | `paper/MATHEMATICAL_FORMULAS.md` §III，历史 Pool 12 映射与容差，gap16 证书及回执 | [PDF](../figures/exports/F08_qubo_ising_mapping.pdf) · [SVG](../figures/exports/F08_qubo_ising_mapping.svg) · [PNG](../figures/exports/F08_qubo_ising_mapping.png) |
| F09 本地 SA 与 SPQC 实测流程 | §7.2。四项 SPQC 任务、前三项设备和平台 ID 缺证、gap16 的共享批次与不同掩码。三种耗时各用自身单位与范围。 | `quantum/spqc_hardware_ledger.csv`，`quantum/timing_and_cost_breakdown.csv`，gap16 Pool 08/12 样本摘要 | [PDF](../figures/exports/F09_hardware_workflow.pdf) · [SVG](../figures/exports/F09_hardware_workflow.svg) · [PNG](../figures/exports/F09_hardware_workflow.png) |

## 2. 三项科学口径核对

- **带隙。** F03 使用 `GapPen(g) = H(1.4 − g) + H(g − 3.1)`，偏差按 `0.5 eV` 归一化。`g=0` 时为 7.84，`g<0` 时罚高于 7.84。冻结代理混合项的 7.84 属于零带隙分支，`max(0, ·)` 只作用于正带隙条件回归头。公开 02/03 标签中无负带隙。本图未加入虚拟材料或观测点。
- **覆盖率。** F05 的总体／真低尾覆盖分别为 `89.99% / 81.23%`、`90.13% / 85.66%` 和 `89.75% / 80.70%`。真低尾使用 `V_true < 5`。02 OOF 每套切分总体 11,256 行、真低尾 222 行。独立 02 三次各有 2,247 行，真低尾分别为 48、44、49 行。02+03 组隔离评估为 3,045／57 行。90% 是目标线，组隔离不足以建立逐行可交换性。归档 `higher` 秩高于名义秩一位，并列可能取同值。对覆盖率的实际影响仍待验证。
- **映射与回执。** F08 的 `1.0913936421275139e-11` 是历史 Pool 12 的 SDK 与直接 Ising 最大差，`5.3583804060508555e-12` 是同一历史浮点映射的 QUBO 最大回算差。gap16 的 `0.0` 只对应同批 10 条 SPQC 自旋的整数能量对账。F09 的 08/12 合法数为 `7/10`、`4/10`，共享样本 `0` 命中代理候选 `13153`。其真实物性仍待核验。

## 3. 视觉参考、工具与复绘

将迁移的 10 页 PPT 渲染为临时预览，并对照[绘图参考指南](../../writing_assets/v1_transfer/visualization_templates/VISUALIZATION_REFERENCE_GUIDE.md)审阅。F01/F02 借鉴分栏及流程层次，F03 借鉴模型要素分层，F08/F09 借鉴阶段和依赖关系。图形、英文文字和数值依据 V2 自行编排，PPT 的图形素材和案例数据未进入导出。

现有环境的 ReportLab 4.4.9 生成可编辑 SVG 和单页矢量 PDF，Poppler 26.11.0 从 PDF 导出 300 dpi PNG，pypdf 6.21.4 用于检查。未安装 Skills 或绘图依赖。使用具备 ReportLab 的 Python 3.10+，并确保 PATH 中可找到 `pdftoppm`。本机可从仓库根目录运行：

```sh
"$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3" \
  -B paper_v2/figures/source/build_figures.py
```

单图可加 `--figure F05`。`--output-dir` 可写入独立复绘目录。正式脚本及模块在 [绘图入口](../figures/source/build_figures.py)、[流程与数据切分](../figures/source/framework_and_pools.py)、[代理图](../figures/source/surrogate.py)、[实测统计图](../figures/source/validation_plots.py)、[映射与硬件图](../figures/source/mapping_and_hardware.py)及[共用样式](../figures/source/common.py)。

## 4. 验收结果与未决事项

- 七幅图的实际证据文件与 `55017b6` 的字节哈希一致。关键数值、域、分母和标签通过 PDF 及 SVG 提取对账。全部 PDF 为含嵌入字体的矢量单页，SVG 均通过 XML 解析，PNG 均为 300 dpi、2,000 像素宽。
- 已检查各图的文字边界和色彩与形状编码。在临时 A4 文件中以 P3 的 146.4 mm 正文宽度导入七幅 PDF，成功生成七页，无溢出或字体警告。按该宽度缩放后，图中文字最小约 8.2 pt。已逐图检查彩色和灰度渲染。另在独立目录完整复绘，21 份导出字节均与交付一致。
- 仍待用户确定最终编号、正文位置与取舍。F06/F07、F10、F11 保持备选。F05 名义秩与归档秩的覆盖差、gap16 能量对账之外的排序结论、未披露的设备和费用均保留原证据边界。
- P3 工程、22 条 BibTeX、编译脚本和既有本地报告经文件校验保持一致。未把图插入 P3 主文件，未重复 P0–P3 审计、重跑实验、修改冻结资产或上传 GitHub。
