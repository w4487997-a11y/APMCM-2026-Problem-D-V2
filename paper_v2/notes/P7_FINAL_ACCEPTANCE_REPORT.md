# APMCM 2026 Problem D V2 · P7 最终验收报告

**2026-11-30（北京时间） · D 题 · 队号 `apmcm26312030`**

P7 论文、代码附录和独立披露已在本地生成并通过技术检查，现交用户审核。AI 使用详情按最新要求提供完整审核草稿。签署文件定位、披露待补信息和平台字段仍待确认。工作分支为 `codex/v2-paper-p7`，科学基线为 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。

[论文 PDF](../build/p7/Dapmcm26312030.pdf) · [AI 使用详情 PDF](../build/p7/AI工具使用详情.pdf) · [可编辑 AI 披露 Word](../build/p7/AI工具使用详情.docx) · [提交清单](P7_SUBMISSION_CHECKLIST.md) · [变更记录](P7_CHANGELOG.md)

## 队号、文件名与匿名性

Summary Sheet 题号为 D，队号栏与全部 342 页页眉均为 `apmcm26312030`。有效论文源和 PDF 中没有 `TEAM-ID`，历史报告及 P5/P6 PDF 原样保留。论文元数据的标题是英文论文标题，主题仅标比赛、题号及队号，作者为空。检查了正文、书目之外的身份字段和附录，未发现参赛者姓名、个人邮箱或学校字段；源代码中有 `example.invalid` 域的 Git 示例占位符。按照官方题号加队号的格式命名 `Dapmcm26312030.pdf`，保留匿名页眉。 [当届提交说明](https://m.saikr.com/contest/notice_detail/50843) · [英文提交规范](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf)

## AI 使用披露

现行审核稿直接填写 V1 迁移的原始 Word 模板。原模板四部分、七张表、结构与确认声明均保留。填写七个工作环节、五种交互方式、两组技术案例、六类采纳与核验情况，以及五项核心工作人工贡献。两组案例为队员 Windows 复验与 Q2 数学可复现性，交互依据为真实对话。具体型号、早期分工、最终采纳、人工修改及核验注为待补，核心工作主导确认由本队据实填写，声明为待签署状态。暂存的概述版归档为历史稿。

论文在 Summary Sheet、九个章标题和对应图表旁做可见标记。Introduction 解释标识，代码附录说明其 AI 辅助。单独工具书目列 Codex [17] 和 ChatGPT [18] 的开发者与可核用期，具体会话型号列待确认。用户需核对最终采用和人工修改、关键历史请求与回复、人工阅读和验证，以及竞赛关于核心工作独立完成的实际证据。草稿已明确区分既有人工实验复验、本地稿件采用与最终用户审核。 [AI 使用规定 §2、§6–7](https://m.saikr.com/contest/notice_detail/50212) · [内部台账](../ai_disclosure/AI_USAGE_LEDGER.md)

## Control Sheet 与 04 提交

用户已确认 Control Sheet 签收完成。工作区、可访问的历史提交目录、压缩包索引及下载目录只定位到官方样表或空白表，实际签署扫描件未找到。现有证据可确认用户报告的签收状态，无法核对签署原件的成员信息、队号、题号、笔迹及扫描清晰度。待取得已签单页原件后独立提供 `Dapmcm26312030cns.pdf` 或 `.jpg`，无需重新签名。 [Control Sheet 通知](https://m.saikr.com/contest/notice_detail/50844) · [当届提交方式](https://m.saikr.com/contest/notice_detail/50843)

D 题题面要求 04 作为最终测试提交，公开规则没有给出专用表头、文件名或账号内入口。本地 [冻结 04 预测表](../../handoff/final/predictions/q1_holdout_predictions.csv) 可在确认平台字段后提供对应视图。提交状态和回执尚无可核证据。公开公告截止为北京时间 2026-11-30 09:00。 [当届赛题公告](https://www.apmcm.org/detail/2514) · [平台提交说明](https://m.saikr.com/contest/notice_detail/50843)

## 参考文献与代码附录

保留 [1]–[16] 的学术引用和 P6 核验结果，显示完整作者、标题、期刊或会议集、年份、卷期、页范围或文章号及 DOI。15 条期刊文献标 [J]。Ayodele 一条使用 [C] 标识会议论文并保留卷、页与出版社，英文原件未另列会议项示例。核对了 [1] 的 Li、Na、K、Rb、Cs、Tl、Be、Mg、Ca、Ge、Sr、Sn、Pb、F、Cl、Br、I，BibTeX 实际渲染大小写正确。22 条科学候选书目与 P6 字节一致，工具书目单列。样式支持在线资料使用日期；该版学术引文均为刊会出处。 [英文提交规范第 2 页](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf) · [P6 引用复核](P6_FULL_REVIEW_REPORT.md)

附录列 Python、数值与模型库、Kaiwu、绘图和 LaTeX 软件，逐份展示 60 个经归档确认的相关 Python 文件，覆盖代理模型、优化、回执、补充诊断、接受审计和制图。原始源码共 14,673 行，附录中非 ASCII 字符以转义显示。可选 [源代码 ZIP](../build/p7/Dapmcm26312030fj.zip) 内含这 60 个原字节源码、依赖清单、说明和 [源码清单](../compliance/source_manifest.json)，共 63 项。逐项通过 CRC 与哈希对照，未打包原始竞赛数据、04 预测或标签、模型二进制、凭据或签署文件。源码包已本地准备，依据平台或赛题要求决定是否单交。 [英文提交规范](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf)

## 最终 PDF 检查与科学保护

| 项目 | 核验结果 |
| --- | --- |
| 计页 | 342 个 A4 物理页，含 Summary Sheet 1、目录 2、正文 22、References 3、附录 314。正文从物理第 4 页起，正文和参考文献连续编号 1–25，附录从物理第 29 页起单独编号 A-1 至 A-314。 |
| 当届上限 | 英文原件写正文不超过 25 页、附录不限页，未单列 References 是否计入。保守把正文 22 页和参考文献 3 页全部计入，共 25 页。保持 P6 科学正文和学术引文。 [英文提交规范](../../writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf) |
| 编译与渲染 | pdfLaTeX、Latexmk、BibTeX 通过。论文 13 个字体资源嵌入，AI 披露 PDF 从原模板 Word 审核版在 WPS 通过系统打印导出，保留模板 Letter 纸型，共 5 页，文字为轮廓显示，编辑或全文检索使用 DOCX。编译无缺字、未定义引用、页眉警告或 Overfull/Underfull。全部页面渲染并检查页边界和非空。摘要、目录、正文及书目逐页目视检查，附录检查 60 个文件标志、页码连续性并抽看版面。 |
| 图表与公式 | 七幅 P4 图原图、脚本与导出哈希一致，编译实际读取。公式、表、图、章节与书目交叉引用正常。去除新增披露标记与说明后，Summary Sheet 与九章均与 P6 源文一致。 |
| 科学边界 | 保持 19/15 全库与公开 02/03 零计数、有符号带隙、OOF 经验口径、名义秩待核、03 选模、04 无公开标签、13153 代理最优、嵌套 Top-K 撤回、残差分列和共享 SPQC 批次。维持量子优势、单任务费用和同口径性能的证据边界。 |
| 版本保护 | P6 原工作区的 103 个路径全部通过 SHA-256，对照原 P5/P6 PDF、书目和 P0–P6 报告。冻结模型、数据、矩阵、原始回执和官方模板相对科学 HEAD 无差异。P7 独立工作副本只修改论文与披露工程。 |

## 文件摘要

| 本地文件 | SHA-256 |
| --- | --- |
| [Dapmcm26312030.pdf](../build/p7/Dapmcm26312030.pdf) | `6045e6486b2d3f90aa251052f9df5adfa4d6e10e1d01de6fa171b133949ada0e` |
| [AI工具使用详情.docx](../build/p7/AI工具使用详情.docx) | `06d6536bcf3efa05d85537ce50194350b5797f819af03b93e35a43de351532b5` |
| [AI工具使用详情.pdf](../build/p7/AI工具使用详情.pdf) | `fb1f93c7c4868a3e902c4c5a50b4394c1a40464f20efea51eecc7c853ef9715f` |
| [Dapmcm26312030fj.zip](../build/p7/Dapmcm26312030fj.zip) | `4027ca44834a561a07020e7f085718bc5f6917e8226d07cf7cd91b09014c6e6f` |

原 P6 论文 SHA-256 `d048cef8722ce0e2d8839749026e506c52bead9056f045b1728750dc25d4b820`，原 P5 论文 SHA-256 `3403a200ff59b98f6cb4f5a045ef4527e2f73dd8be114738ffe7faf7725fb7ca`。

重编论文时从 P7 工作副本的 `paper_v2/` 运行：

```sh
latexmk -pdf -interaction=nonstopmode -file-line-error -halt-on-error -outdir=build/p7 -jobname=Dapmcm26312030 main.tex
```

源代码附录和 ZIP 由 `scripts/prepare_source_appendix.py` 生成。独立披露编辑以 `build/p7/AI工具使用详情.docx` 为准。修改后从该 Word 文件重新导出 PDF 并更新 SHA-256。待用户核准最终披露和实际签收原件，再确认平台录入字段和回执。P7 无训练、预测、矩阵构建、SA 或 SPQC 任务执行，无 GitHub 上传、PR 或比赛提交。
