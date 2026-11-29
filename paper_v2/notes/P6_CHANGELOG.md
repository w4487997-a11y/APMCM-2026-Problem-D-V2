# P6 全文修订记录

**日期** 2026-11-30，北京时间 · **科学基线** `55017b64119a330fd423ccdc83e7dfbf1ba63ef5` · **本地分支** `codex/v2-paper-p6`

下表按主题记录具有科学、语言或合规影响的改动。P5 源稿、PDF 和原始书目留在原工作区。P6 的 LaTeX 证据注释继续标记与正文相邻的证据路径。

| 修改位置 | 修改与原因 | 核验依据 |
| --- | --- | --- |
| `main.tex`，Summary Sheet 和页眉 | 摘要按任务给出数据范围、代理最优和共享硬件命中。保留题号 `D` 与队号 `TEAM-ID`，前置页增加 i–iii，正文仍从 1 起。仅在主入口覆盖前置页样式。 | 正式结果表、Q2/Q3 真机汇总。书面规则要求每页顶部显示队号和页码，随附示例前置页只显示队号。[组委会格式通知](https://m.saikr.com/contest/notice_detail/50844) · [规则附件，第 4 页](https://publicqn.saikr.com/contest/1792484267341/o5PeSBHHWQBqU2TJwntgOtiRbSHllMrt.pdf) |
| 第 1、2 章 | 把 19 个零违约、15 个严格达标样本归回官方全库汇总，说明公开 02/03 两类计数均为零。用历史假阳性说明尾部准确性的动机，按预测、编码、求解设置研究贡献。 | [正式真值公式](../../handoff/final/paper/MATHEMATICAL_FORMULAS.md) §I、官方 D 题第 2–3 页和表 1、[原始标签审计](../../audit/q1_label_audit.json)。 |
| 第 2、3 章 | 保留 eV 单位、无量纲罚值、真实低尾 MAE 与 Top-K overlap 分母。说明 03 的选择集用途、04 的预测用途和 A/B 对调的依赖边界。把统计学引文放在所支持的通用命题上。 | [池角色与行数](../../handoff/final/evaluation/pool_truth_boundary.csv)、[选模证据](../../handoff/final/evaluation/formal_model_selection_evidence.json)、[元素属性表口径](../../handoff/final/provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md)。 |
| 第 4 章 | 明示 Isayev 等先分类金属与绝缘体，只对后者预测带隙，V2 则用组成输入进行概率混合。统一 `V` / `\widehat V` 与形成能 `f` 的符号。明确成员展开用总体标准差，把理论名义秩 2,024/2,742 与归档秩 2,025/2,743 分列。引文只支持通用 split conformal 方法。 | [Isayev 出版版第 4–5 页及图 2](https://s4e.ai/media/publications/10.1038_ncomms15679.pdf)、[正式公式](../../handoff/final/paper/MATHEMATICAL_FORMULAS.md) §§I–II、[独立校准归档](../../handoff/final/uncertainty/independent_conformal_audit.json)。 |
| 第 5 章 | 增加 Q2 浮点和 certified int8 参数表，给出合法缩放、掩码、独热权重、offset、整数化、Ising bias/尺度和上三角展开。说明最优点与最小非法态隔离，仅凭能量不能判定每条样本是否合法。保留全部 SA/真机分母。 | [正式依赖审计](../../handoff/final/evaluation/q23_dependency_audit.json) `q2`、[Pool 07 参数归档](../../experiments/q2/pool_07)、[Pool 11 参数归档](../../experiments/q2/pool_11)。 |
| 第 6 章 | 把 gap16 对合法格点向上取整与掩码固定成本分列，说明空状态达到最小非法 QUBO 能量 1、整数 Ising 最优间隔为 16。保留 oracle-informed、历史 gap4 与补充本地 SA 的边界。 | [gap16 证书](../../experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/certificate.json)、[正式 Q3 汇总](../../handoff/final/quantum/q3_primary_spqc_summary.json)。 |
| 第 7 章 | 从上三角 Q 展开参考自旋 Ising 系数，说明 1、8、16 三种尺度、双计数符号和 bias/offset。区分历史浮点残差、整数回执和计时端点，保留单任务成本的证据边界。 | [数学公式](../../handoff/final/paper/MATHEMATICAL_FORMULAS.md) §III、[历史 Pool 12 映射](../../experiments/q3/pool_12/ising_mapping.json)、[硬件账本](../../handoff/final/quantum/spqc_hardware_ledger.csv)、[计时归档](../../handoff/final/quantum/timing_and_cost_breakdown.csv)。 |
| 第 8、9 章 | 引入 D4 消融的全局/低尾误差差异，解释两次代理拟合具有共享规格与训练数据，分析代理偏差、映射验证、量化并列、掩码和共用批次。结论逐一回答三问并压缩重复的实验说明。 | [正式结果表](../../handoff/final/paper/FINAL_RESULTS_TABLE.csv)、[主张登记](../../handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md)、[局限](../../handoff/final/paper/LIMITATIONS.md)。 |
| `references.bib` | 只为 Alqahtani 条目的元素与位点符号补大小写保护，检查其他题名的化学式和缩写。重新运行 BibTeX，22 份元数据、16 个引用键均保留。 | [P2 引用审计](../literature/citation_audit.md)、P2 保存的 Crossref 响应与本次 `.bbl`/PDF。 |
| `ai_disclosure/AI_USAGE_LEDGER.md` | 在原 P5 段落后补可追溯历史索引和 P6 的实际活动，把模型、代码、实验辅助、图表、文献、英文起草及润色纳入披露范围。 | [实验日志](../../EXPERIMENT_LOG.md)、[决策记录](../../DECISIONS.md)、阶段报告及[当届 AI 规则](https://m.saikr.com/contest/notice_detail/50212)。 |

新增 P6 构建目录与三份 P6 审核文件。源文件的重点差异集中在 `main.tex`、九个章节、`references.bib` 和 AI 台账。其余继承内容按原路径保留。
