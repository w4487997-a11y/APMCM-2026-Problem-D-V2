# APMCM 2026 Problem D V2 · P6 全文审核报告

**2026-11-30（北京时间）** · **科学基线** `55017b64119a330fd423ccdc83e7dfbf1ba63ef5` · **本地分支** `codex/v2-paper-p6`

九章英文正文和 Summary Sheet 已在独立 P6 工作副本修订并编译。交付用于用户审核。原 P5 源稿及 PDF 留在原工作区。

[审核稿 PDF](../build/p6/main.pdf) · [LaTeX 主入口](../main.tex) · [实质改动与依据](P6_CHANGELOG.md) · [封版前待办](P6_UNRESOLVED_ITEMS.md)

## 四项优先问题

| 问题 | 处理结果 |
| --- | --- |
| 队号 | Summary Sheet 保留题号 `D`。队号栏和 27 页页眉均为 `TEAM-ID`，待用户确认真实队号。前置页新增罗马页码 i–iii，正文独立从 1 起。 |
| 参考文献 [1] 的大小写 | 以 BibTeX 花括号保护 Li、Na、K、Rb、Cs、Tl、Be、Mg、Ca、Ge、Sr、Sn、Pb、F、Cl、Br、I 及 A/B/X 位点。复核 ABX3、HgTe、QUBO、Ising、NP 等其余化学式和缩写。BibTeX 及 PDF 书目实际渲染通过。 |
| Q2 数学复现 | 正文表 1 增补 V2 浮点和实际提交的 certified int8 参数。第 5 章给出上三角矩阵与 offset，第 7 章给出参考自旋耦合、bias 和尺度，完整区分合法枚举、整数映射、本地 SA 和 SPQC 回执。详见下节。 |
| Isayev [8] | 原刊图 2 和第 4–5 页支持先用晶体结构描述符分类金属与绝缘体，再对判为绝缘体的材料预测带隙。第 4 章按其实际方法措辞，与 V2 用组成输入和概率混合的对应方法分开。保留引用。 [Isayev et al. 出版版](https://s4e.ai/media/publications/10.1038_ncomms15679.pdf) |

另修正 P5 的统计范围错误。**19 个零违约和 15 个严格达标是题面全库汇总**。公开 02、03 各有 0 个零违约和 0 个严格达标样本。两组统计的归属已在第 1、2 章改正。 [正式公式 §I](../../handoff/final/paper/MATHEMATICAL_FORMULAS.md) · [原公开标签审计](../../audit/q1_label_audit.json)

## 逐章审核

| 位置 | 科学核对及英文编辑 |
| --- | --- |
| Summary Sheet，i | 压缩表述，先交代目标及枚举作用。核对 02 分组 MAE 与经验覆盖、04 的 3,703 行、四优化池代理最优、两次 Q2 硬件和共享一批的 Q3。保留 13153 物性边界。 |
| 1 Introduction，正文 p. 1 | 改正严格达标样本范围，用 03 假阳性说明低尾排序风险。分别陈述代理预测、编码保留最优、求解器到达最优三类可检验贡献。 |
| 2 Problem Formulation，p. 3 | 核对有序 A/B、两类网格及候选掩码、五项等式和不等式、eV 单位、0.5 eV 归一化、低尾及重合率分母。真值使用原有符号带隙，零带隙分支贡献 7.84。 |
| 3 Data and Audit，p. 5 | 核实 02/03/04 行数及两类拟合用途。04、11、12 无精确重合，04 有 2,989/3,703 反向 A/B 匹配。区分材料键、化学覆盖和外推边界。核对 56 元素、来源、69 个不同取值列及 74 个模型列。 |
| 4 Q1，p. 7 | 统一 `V`、`\widehat V`、形成能 `f`、成员离散度及正带隙符号。核对 74 维、七头、五成员和三组划分种子。分别呈现两类经验覆盖、分位秩和历史 1449，保留严格嵌套 Top-K 撤回。 |
| 5 Q2，p. 11 | 104 逻辑量与 105 自旋。核对 2,704/529 个合法状态、52/10 个同元素位、罚系数与整数目标。核对 07 direct int8 返回 3,516 的分母及两个真机各 1/10 命中。 |
| 6 Q3，p. 14 | 208 逻辑量与 209 自旋。核对 8,112/1,587 个合法候选、零成本格点、8,321 个占用计数组合和 16 整数能量差。分开历史 gap4、gap16 主证据和三个仅本地 SA 的补充研究。 |
| 7 Ising, Hardware and Cost，p. 16 | 核对上三角展开、参考自旋、符号、偏置、offset、整数精度、共享回执和三种计时窗口。早期任务设备/ID、单次扣费、速度和量子优势仍缺证。 |
| 8 Discussion，p. 19 | 用 D4 消融和低尾覆盖解释平均误差对实际筛选风险的遮蔽。指出两个共享规格与训练数据的拟合都选择 13153 的含义。分析预测、映射、量化和返回采样各自可回答的问题，并说明两种掩码在同一批次上的差异。 |
| 9 Conclusion，p. 21 | 分别回答三问，保留四类待核问题，包括真实物性、化学分布外验证、独立真机批次和成本。 |

公式、数字和正文表按相邻 `% Evidence:` 注释核对，机器检查通过 25 个不同 `handoff/final/` 路径。只读复核关联的原始审计、Q2/Q3 矩阵与回执。 [主张登记](../../handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md) · [证据索引](../../handoff/final/paper/PAPER_EVIDENCE_INDEX.md) · [章节证据映射](CHAPTER_EVIDENCE_MAP.csv)

## 关键量化结论及复现范围

- **Q1。** 三次五折按有序 `(A,B)` 分组。总体 MAE 2.1980，按真值 `V<5` 的低尾 MAE 3.7009，Screening Score 0.4400。后者是 `O25=0.36` 和 `O50=0.52` 的均值，两个重合分数分别以 25、50 为分母。去除 D4 后的 2.3446/8.3207 为归档消融。03 参与选模，历史 MAE 2.0724。历史假阳性 1449 `BaAlFO2` 为预测约 0.01406、真值 46.24。04 无公开标签。 [选模证据](../../handoff/final/evaluation/formal_model_selection_evidence.json) · [候选核对](../../handoff/final/evaluation/shortlist_03_and_pools_check.json)
- **覆盖率。** 02 OOF 总体/真低尾经验覆盖为 89.99%/81.23%，每次划分对应 11,256/222 行。组隔离的 02 三次评估均值为 90.13%/85.66%，每次 2,247 行、低尾各 48/44/49 行。02+03 组隔离为 89.75%/80.70%，3,045/57 行。90% 为目标。在 2,247/3,045 校准行时，名义秩 2,024/2,742，归档实际取 2,025/2,743。并列可能使阈值相同，改用名义秩后的覆盖仍缺证。 [OOF 归档](../../handoff/final/uncertainty/conformal_02_validation.json) · [组隔离归档](../../handoff/final/uncertainty/independent_conformal_audit.json)
- **Q3 和硬件。** 已知代理冠军定义 gap16 零档。非法态最低 QUBO 能量为 1，恢复系数乘 16 后与合法最优相隔 16 个整数能量单位。历史 gap4 最低合法能量 −14,310，最低返回态 −14,306，0/10 合法。gap16 为 SPQC-550 单批 10 条，Pool 08/12 各得到 7/10 和 4/10 合法，同一索引 0 命中 13153，能量 −17,796。历史 Pool 12 的 SDK 浮点差 `1.0913936421275139e-11` 和 QUBO 回算差 `5.3583804060508555e-12` 分开于 gap16 整数回执差 `0.0`。9.464 ms 为单次演化，28 s 为建任务至平台完成，36 s 为建任务至 SDK 观察。后两者时间窗重叠。余额 159→155 只记录同一观察序列，缺单次成本依据。 [Q3 汇总](../../handoff/final/quantum/q3_primary_spqc_summary.json) · [计时](../../handoff/final/quantum/timing_and_cost_breakdown.csv) · [真机账本](../../handoff/final/quantum/spqc_hardware_ledger.csv)

### Q2 数学复现

- **浮点。** V2 两池从自身合法分数线性缩放到 [0,1]，共享最小分数 0.009086168073952993，最大分数分别为 67.28778415772298 和 53.519268796049424。`q2_mapping.json` 记录两位点独热罚权重各 2、掩码罚 2，`ising_mapping.json` 记录 offset 4 与浮点转换 bias 2768.4730869566515、3688.1836596349203。全部合法行的浮点检查在归档的 `1e-8` 容差内。浮点最低非法 QUBO 能量 2。
- **已部署整数。** `precision_selection.json` 记录 Pool 07/11 在合法归一化成本 `C` 上分别取 `ceil(C)` 和 `ceil(3C)`，掩码成本 1、两位点独热权重各 0.5，offset 1。Ising 转换精确乘 8，bias 分别为 1312.75 与 1403.75，回算 `E_Q=E_I/8+b+1`。两个整数实例的合法最优能量分别为 −10,510 和 −11,238，最低非法能量分别高 4。正的合法档位也可能高于最低非法能量，正文保留逐样本解码。两项硬件各 10 条，均 1 条合法且命中 ID 13153，回执整数能量差为 0.0。 [正式 Q2 汇总](../../handoff/final/quantum/q2_summary.json) · [依赖审计](../../handoff/final/evaluation/q23_dependency_audit.json)
- **精确归档参数与标识。** 位点顺序、每个格点评分和掩码从冻结表及各池映射取出，直接对照正式归档。数学参数已可说明和复算。逐字节复现还依赖具体文件顺序、归档实现和矩阵文件，主文参数表的浮点显示值仅用于阅读。在 P6 对照归档 hash 和样本，矩阵构建未重放。

| 部署实例 | 归档 `ising_hardware_int8.csv` SHA-256 |
| --- | --- |
| [Q2 Pool 07](../../experiments/q2/pool_07/ising_hardware_int8.csv) | `7691364cd5b04465dd88af9e459c6a0bccfd406f6279ed4030dfe1555e89ea22` |
| [Q2 Pool 11](../../experiments/q2/pool_11/ising_hardware_int8.csv) | `809f80ab4f4cbe3a4d6a366f023b01f1b6a2413bb7f767d1e21a7913423bc0c4` |

## 引文逐项核验

P2 的原始 Crossref 登记用于复核 22 条 DOI、作者与次序、年份、题名及元数据。22 个 DOI 唯一并与记录相符。书目实际渲染 16 条，正文和 `.bbl` 的引用键一致。原文定位如下，引用只用于其支持的论点。其余 6 条留在工作库。Papadopoulos、Zhuo、Körbel、Solecki–Zhu 维持待补查、正文未引用。 [P2 引用审计](../literature/citation_audit.md)

| 引用 | 匹配命题与原文定位 |
| --- | --- |
| [1] Alqahtani et al. | 无机 ABX3 卤化物高通量 DFT 筛选同时考察结构、形成能和带隙，§2、图 1、pp. 9027–9028。 [原刊 PDF](https://pdfs.semanticscholar.org/3437/edc537b68ec32c2c822c4a8b070f8901c753.pdf) |
| [2] Ayodele | 约束惩罚需与目标变化同尺度比较，§§2–3 的式 (2)–(5)、(10)–(11)。 [作者稿](https://arxiv.org/pdf/2206.11040) |
| [3] Ceselli and Premoli | QUBO/Ising 的二元代换及嵌入与求解计时分列，pp. 1–2、5–7。 [原刊 PDF](https://air.unimi.it/retrieve/33cc1cb1-8a51-4734-8afa-7398e36677cc/2023_SciRep_GoodEncodings_Ceselli_Premoli.pdf) |
| [4] Barber et al. | 边际覆盖不足以推出亚组条件覆盖，§§1.1、2.1–2.2。 [原文](https://www.stat.berkeley.edu/~ryantibs/papers/limits.pdf) |
| [5] Friedman | 加性提升模型及逐步更新，§3 算法 1。 [原刊 PDF](https://www.cmi.ac.in/~madhavan/courses/dmml2025/literature/Friedman-Gradient-Boosting-Machine-2001.pdf) |
| [6] Goodall and Lee | 化学计量结构可用于材料物性预测，pp. 2–5。 [机构版全文](https://api.repository.cam.ac.uk/server/api/core/bitstreams/17524075-ab9a-4f2f-bb2f-9ca6dee6d6d1/content) |
| [7] Inagaki et al. | 光学相干 Ising 机的可编程耦合先例，p. 603 图 1 及旁文。 [原刊 PDF](https://kaiwu.qboson.com/docs/CIMsience.pdf) |
| [8] Isayev et al. | 晶体结构输入、金属/绝缘体分类及绝缘体带隙回归，图 2 和 pp. 4–5。 [原刊 PDF](https://s4e.ai/media/publications/10.1038_ncomms15679.pdf) |
| [9] Lei et al. | Split conformal 的拟合与校准分离，§2.2 算法 2 和定理 2。 [原刊 PDF](https://www.stat.berkeley.edu/~ryantibs/papers/conformal-jasa.pdf) |
| [10] Li et al. | 材料分布变化影响迁移，pp. 2–6、表 II 和图 1、6。 [NIST 作者稿](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=935648) |
| [11] Lucas | 用平方罚项编码离散独热选择，§§5.2、6.1。 [原文](https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2014.00005/full) |
| [12] Mücke et al. | 系数量化改变能量差，保留最优与保留完整排名的条件不同，§2.1 定义 3、§3 定理 1。 [原文](https://link.springer.com/article/10.1007/s42484-024-00219-3) |
| [13] Roberts et al. | 按依赖结构分块验证，Box 1、Box 3、Step 3。 [原文](https://nsojournals.onlinelibrary.wiley.com/doi/10.1111/ecog.02881) |
| [14] Touati et al. | ABX3 中区分零带隙金属与非金属，以及非金属带隙回归，§§3.3.1、3.3.2.2。 [原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11618430/) |
| [15] Varma and Simon | 用同一数据选模并报告误差有偏差风险，方法段、表 1、图 1–4。 [原文](https://link.springer.com/article/10.1186/1471-2105-7-91) |
| [16] Ward et al. | 由元素属性统计构建组成描述符，pp. 2–4。 [原刊 PDF](https://ece.northwestern.edu/publications/pdf/WAC16.pdf) |

## PDF、图表和 2026 官方合规

| 项目 | P6 实测或规则核对 |
| --- | --- |
| A4／页数 | 27 个物理页。Summary Sheet 1 页、目录 2 页、正文 22 页、参考文献 2 页。正文加参考文献 24 页。 |
| 25 页口径 | 2026 英文说明写正文 25 页内，附录不限页，未单独定义参考文献计页。采用正文加书目的保守检查，现有 24 页，留 1 页余量。P6 保留论证与引用。 [组委会格式通知](https://m.saikr.com/contest/notice_detail/50844) · [英文提交规范](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf) |
| 结构及页眉 | 摘要、目录、正文和书目顺序正确。第 4 个物理页为正文 Page 1，书目从 Page 23 起。书面规则要求每页顶部标队号和页码，官方样例的前置页只有队号。P6 的本地主入口采用 i–iii 与正文阿拉伯页码两套连续编号。 [规则附件，第 4 页 §3(7)](https://publicqn.saikr.com/contest/1792484267341/o5PeSBHHWQBqU2TJwntgOtiRbSHllMrt.pdf) |
| 构建与排版 | pdfLaTeX、Latexmk、BibTeX 构建通过。13 个字体资源均嵌入，引用编号和公式/章节/图表交叉引用均解析。最终日志无致命错误、未定义引用、页眉高度警告、缺字或 Overfull/Underfull。逐页使用 Poppler 渲染并查看，无裁切或重叠。 |
| P4 图表 | 核对 F01/F02/F03/F04/F05/F08/F09 的正文、图注和数字归属。全部 7 个 PDF 实际嵌入。原图 6 个不同源脚本、21 个 PDF/SVG/PNG 导出和清单指向的证据哈希通过，SVG 可解析，PNG 像素尺寸及文件完整性符合清单。 [P4 图清单](../manifests/P4_FIGURE_MANIFEST.json) |
| 提交文件 | Control Sheet 独立一页单交，真实成员签署。参考文献数字方括号符合已查要求，条目类型、顺序和网络引用日期、软件与代码附录以及终版文件命名待封版。 [官方提交方式](https://m.saikr.com/contest/notice_detail/50843) · [英文提交规范](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf) |

## AI 披露及保护核验

对照 `EXPERIMENT_LOG.md`、`DECISIONS.md`、历阶段报告及迁移写作规范，已在 [AI_USAGE_LEDGER.md](../ai_disclosure/AI_USAGE_LEDGER.md) 补录可追溯历史及 P6 使用。保留从研究、数据核验、代码、实验辅助到图表、文献和语言工作的实际范围。用户仍需确认真实采纳与人工修改、核心工作归属及人类核验、关键真实提示及回复、具体工具型号、论文对应标记、工具参考文献和单独的详情 PDF。官方关于核心工作独立完成的要求由用户按实际记录核验。迁移 Word 示例中的豁免和预填声明未作为官方规则。 [组委会 AI 工具规定](https://m.saikr.com/contest/notice_detail/50212)

原工作区 P5 的 92 个路径重新做 SHA-256 对照，全部一致，含 P0–P5 记录、P5 原始 LaTeX 与 22 条原始书目。P5 原 PDF SHA-256 为 `3403a200ff59b98f6cb4f5a045ef4527e2f73dd8be114738ffe7faf7725fb7ca`。P6 只修改论文工作副本，版本对照确认冻结科学目录、模型、预测、正式矩阵、硬件回执与官方模板原件无差异。P6 使用归档核对，未重训、预测、重建矩阵、运行 SA、提交 SPQC 或上传 GitHub。

**P6 PDF SHA-256** `d048cef8722ce0e2d8839749026e506c52bead9056f045b1728750dc25d4b820`

从 P6 工作副本的 `paper_v2/` 构建到专用输出目录：

```sh
latexmk -pdf -interaction=nonstopmode -file-line-error -halt-on-error -outdir=build/p6 main.tex
```

技术验收完成。用户核验修改及 [待办事项](P6_UNRESOLVED_ITEMS.md) 后决定是否进入最终封版。
