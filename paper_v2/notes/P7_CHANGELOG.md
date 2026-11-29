# P7 最终封版变更记录

**2026-11-30（北京时间） · `codex/v2-paper-p7` · 科学基线 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`**

| 位置 | 改动和依据 |
| --- | --- |
| `main.tex` | 写入用户确认的 `apmcm26312030`，保留题号 D、Summary Sheet、目录和正文页码安排。声明匿名 PDF 元数据；增加 AI 标注说明并接入新书目和附录。 |
| 九章及图表标题 | 九章标题和七幅图、两张表的相应图表题加 AI 标记。引言解释 Codex 参与起草、修订和制作图表，ChatGPT 协助复核与规划。正式科学文字、公式、数据与七幅图原件保持。 [AI 规则](https://m.saikr.com/contest/notice_detail/50212) |
| `apmcm2026.bst`、`ai_disclosure/tool_reference.bib` | 期刊 [J] 与会议 [C] 分类、作者、出版年、卷期、页码或文章号及 DOI。学术文献沿用原 [1]–[16]。单独追加 Codex [17]、ChatGPT [18]，据实记录机构、日期及未核具体型号。原 22 条 `references.bib` 内容保持字节一致。 [论文格式规范第 2 页](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf) |
| `ai_disclosure/AI_USAGE_LEDGER.md`、`AI_USAGE_DETAILS.md` | 追补相关 ChatGPT 对话、P7 实际活动、已有人工贡献证据与本地采用，按四类技术案例整理关键互动原文节选。早期具体版本、缺失原文、最终采纳及人工修改单列待核。输出独立《AI工具使用详情》。 |
| 软件及代码附录、可选源代码包 | 依英文规范列软件与用于论文结果的代码，供核对和支持材料准备。研究源文件以原始字节另存到源代码 ZIP，附录展示范围和文件清单可对照。 [英文格式规范第 2 页](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf) |
| Control Sheet | 用户确认已签收。可访问候选经核对为空白表，未取得实际签署原件，无签名文件生成或合并到论文。 |
| 输出及核验 | 使用独立 `build/p7/`，按官方题号加队号命名，复核摘要、正文、引用、附录、披露 PDF 和数字边界。验收报告列哈希、页数、确认项和提交边界。 |

P6 保存在原工作区及 P7 继承的历史输出目录。冻结模型、数据、预测、矩阵、回执和官方模板原件不在本轮变更中。无重训、预测、矩阵重建、求解或平台提交操作。

## 原模板修订

按用户要求改用 V1 原 Word 模板。保留四个部分、七张表及原确认声明，录入可核证内容并列出待补事项。对跨页表格重复表头且保持各行完整。现行 [DOCX](../build/p7/AI工具使用详情.docx) 配套 [五页 PDF](../build/p7/AI工具使用详情.pdf)，早期概述 PDF 已归档。论文 PDF、引用与源码包沿用已有验收结果。
