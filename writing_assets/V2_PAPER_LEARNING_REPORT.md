# V2 论文写作学习报告

2022 样例的可借鉴做法是用摘要逐问回答，并在每问中串联假设、推导、参数变化和结果解释。2024 样例有一条便于复核的顺序，由原目标与约束出发，经过变量编码和惩罚构造，给出求解配置、解码、合法性和稳定性检验。原论文的文字、图表和数据留在原资料中。章节对照见 [结构映射](v1_transfer/paper_review/sample_paper_structure_mapping.md)。

| 写作环节 | 组织方式 | V2 取证入口 |
| --- | --- | --- |
| 摘要与引言 | 每问用一项已核实结果回应题面。明确数值的样本范围，并为主要限制留一处简洁表述 | [论文交接](../handoff/final/paper/FINAL_PAPER_HANDOFF.md)、[正式结果表](../handoff/final/paper/FINAL_RESULTS_TABLE.csv) |
| 数据、Q1 代理与风险 | 一张流程图展示数据角色。在评价中标清分组验证、非独立历史回测、盲池预测及独立校准的层级 | [正式模型](../handoff/final/FINAL_MODEL_SPECIFICATION.md)、[独立校准审计](../handoff/final/uncertainty/independent_conformal_audit.json) |
| Q2、Q3 与硬件 | 先定义约束、代价和能量，再写映射、求解配置、解码与合法性。图表分栏展示枚举、本地 SA 和 SPQC | [公式](../handoff/final/paper/MATHEMATICAL_FORMULAS.md)、[硬件账本](../handoff/final/quantum/spqc_hardware_ledger.csv) |
| 讨论与结论 | 对比对象应有可比的候选池、预算和分母。区分预测最优、排序保真度与物理可行性，逐条核对主张的适用范围 | [科学主张登记](../handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md)、[局限](../handoff/final/paper/LIMITATIONS.md) |

绘图先定结论和证据，再选形式。可优先考虑真实数据流图、候选池与编码关系图、同预算分面比较图，并给每幅图登记来源和复核人。参考 [绘图指南](v1_transfer/visualization_templates/VISUALIZATION_REFERENCE_GUIDE.md)。

文献按题目、数据、变量、方法与验证协议比较，逐条核实作者、题名、年份、期刊、DOI 和原文支持的命题。团队用 [L3 证据表](v1_transfer/writing_workflow/evidence_index.md) 跟踪待核的正文主张。开稿准备可以从 V2 正式交接与可编译工程开始，队长按终稿检查表验收实际 PDF、AI 披露和平台提交。
