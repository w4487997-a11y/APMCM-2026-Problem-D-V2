# APMCM26312030 30 页论文配套支撑材料封版验收

## 本次定向封版交叉验收

核验日期为北京时间 2026-11-30。当前配对以两个制品的 SHA-256 为准。科学基线为 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。

| 制品 | 位置与版本 | SHA-256 |
| --- | --- | --- |
| 当前最终候选 PDF | `codex/v2-paper-final-candidate`。30 页，正文和参考文献 22 页，附录 5 页。[固定 PDF 制品提交](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/2054c9cb8be175e6fd627417109f647cc3c0fd9c/paper_v2/release/final-candidate/01_Final_PDF/Dapmcm26312030.pdf) | `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3` |
| 独立支撑 ZIP（提交版） | `submission/supporting_materials_30p/Dapmcm26312030fj.zip`，308 个成员，52,043,766 字节（49.63 MiB）。[已核验的 GitHub 下载](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/a3b12e0bd0eb31f2c4f6c166bb7baac363d21dd5/submission/supporting_materials_30p/Dapmcm26312030fj.zip) | `4f25693bd2af30b5f4032aba892fa845e89304697aaf9a24cdf8fc78bc06a2a3` |
| 正式 04 预测 | ZIP 成员 `09_04_Predictions/q1_holdout_predictions.csv`，3,703 条记录、10 列。 | `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b` |

- **论文。** 既有定向封版记录保留了洁净重编译和逐页验收。本次重新下载固定提交的 30 页 PDF，与 Git 制品及指定 SHA-256 核对一致。摘要已写为 “We rank-order perovskite compositions”。第 26 页说明 `01_Source_Code/` 与 ZIP 根目录的对应路径。第 28–30 页当前 8 段、130 行的行号、续行、运算符和首行缩进均逐行对照原文件核验。[当前附录清单](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/2054c9cb8be175e6fd627417109f647cc3c0fd9c/paper_v2/release/final-candidate/APPENDIX_SOURCE_MANIFEST.json)
- **源码与 ZIP。** 71 个程序的编号、路径、分类、字节数及 SHA-256 在两边清单一致。ZIP 的 71 组两路径副本逐字节相等，当前 8 段摘录可从 ZIP 的完整程序按原始行号取得。ZIP CRC 和内部清单的 307 个成员 SHA-256 均通过。
- **04 与冻结资产。** 04 的完整 CSV 与 `main` 冻结版逐字节相同，前六列与原公开输入顺序一致。两分支的冻结资产均与 `main` 一致。核验 `main` 的 47 项正式交付、ZIP 收录的 46 项、3 份冻结权重及 30 个有归档映射的矩阵或回执路径。1 项混合元素表按原记录暂缓入包。
- **历史版本。** 打包时所用《首页排版优化》PDF SHA-256 为 `21fdd7bab069eca9425a0cf00daf071c491a08aeab143f59345610af8d111640`。ZIP 内的 README、5 段共 94 行摘录和打包清单记录这一历史版本。当前 PDF 以表中哈希为唯一版本标识。这一差异限于历史文档和展示摘录，完整程序、预测和科学资产对账通过。按发布版本记录的包内链接调整见下节。

## ZIP 发布和下载复验

提交版 ZIP 位于 `codex/v2-supporting-materials-30p` 的 `submission/supporting_materials_30p/Dapmcm26312030fj.zip`。制品提交为 `a3b12e0bd0eb31f2c4f6c166bb7baac363d21dd5`。从 GitHub 固定地址重新下载后，实测 **52,043,766 字节（49.63 MiB）**，CRC 通过，与本地制品逐字节一致。SHA-256 为 `4f25693bd2af30b5f4032aba892fa845e89304697aaf9a24cdf8fc78bc06a2a3`。[下载提交版 ZIP](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/a3b12e0bd0eb31f2c4f6c166bb7baac363d21dd5/submission/supporting_materials_30p/Dapmcm26312030fj.zip)

- 本次对照的上一版 SHA-256 为 `cbc97457775b46471cdf7d89e65772384a7917f0a03e739589fc32c4c12f8859`。本次包内只将 `MANIFEST_SHA256.json` 的项目来源网址改为离线说明 `V2.2 frozen release, revision 55017b6`。完整科学基线 SHA、第三方许可证、DOI、官方引用和历史记录保持原字节。308 个成员的 CRC、独立解压和 307 条包内清单记录通过。与上一版对照仅 1 个清单成员有变化，其余 307 项，包括 71 组程序、3 份权重、04 预测、矩阵、实验结果及硬件回执均逐字节相同。[上一版归档](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/8d2184eeeac9ddfcd790763ffc6648f2369544d6/submission/supporting_materials_30p/Dapmcm26312030fj.zip)
- 上一版下载并校验原版后，备份原件，在副本中删除根目录 `README.md` 的项目浏览链接，并将 `05_Validation_and_Audit/audit/reviews/PRE_PAPER_SCIENTIFIC_CORRECTION_REPORT.md` 中的项目 PR 浏览链接改为保留编号的纯文本。原科学基线 SHA、PR 编号和来源信息保留。
- 上一版包内 `MANIFEST_SHA256.json` 只重算当时两个改动成员的大小和 SHA-256，其余 305 项与原包逐字节一致。308 个成员的 CRC、完整解压和包内 307 条大小及 SHA-256 记录均通过。71 个程序的两组路径、源程序清单、冻结模型、矩阵、实验结果、正式 04 预测、第三方来源和历史 AI 记录字节相同。
- 本次验证只读取既有制品，未运行训练、预测或实验。

当前 30 页论文以 `codex/v2-paper-final-candidate` 的 `2054c9cb8be175e6fd627417109f647cc3c0fd9c` 为准，PDF SHA-256 为 `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3`。04 预测为 3,703 条记录、10 列，SHA-256 为 `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b`。[固定 PDF](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/2054c9cb8be175e6fd627417109f647cc3c0fd9c/paper_v2/release/final-candidate/01_Final_PDF/Dapmcm26312030.pdf)

本次逐条核对 PDF 第 26–27 页的 71 个程序索引及 ZIP 内 71 组同字节程序路径。第 28–30 页八段 130 行按原始行号与固定提交 LaTeX 摘录及 ZIP 完整程序核验。308 个 ZIP 成员通过 CRC，307 项包内文件的 SHA-256 与清单一致。04 CSV 与冻结版逐字节一致，11 件官方原始材料均无同字节副本，04 表无隐藏真值列。已逐项复核 46 项收录的正式交付、3 份冻结模型、22 条矩阵逻辑路径与 35 条回执及样本逻辑路径，均与科学基线一致。

论文分支的 `RELEASE_MANIFEST.json` 保留当时配对的历史 ZIP 哈希。当前提交版 ZIP 以本报告所列固定地址和哈希为准，配对论文 PDF 未变。原始 ZIP 保留于提交 `e149b8455d3ca3718a272cb91661a981cccd9ec8`，SHA-256 为 `4adbed5bac5281b0251f1477ef1f5083953a0461551dcb534fb149f12477f86d`。[下载原始归档 ZIP](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/e149b8455d3ca3718a272cb91661a981cccd9ec8/submission/supporting_materials_30p/Dapmcm26312030fj.zip)

待人工核对事项包括实际 04 栏位与提交回执、原始组分公开列及混合元素属性的许可边界。论文附录清单继续将论文内完整源码条款标为待处理。竞赛平台状态仍为未提交。见[待确认清单](SUPPORTING_MATERIALS_UNRESOLVED.md)与[发布文件 SHA-256](SUPPORTING_MATERIALS_SHA256.txt)。

## 历史打包验收

核验日期为北京时间 2026-11-30。科学资产以 GitHub 最新 `main` 的 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5` 为准。用于对账的 30 页 PDF 位于「首页排版优化」，SHA-256 为 `21fdd7bab069eca9425a0cf00daf071c491a08aeab143f59345610af8d111640`。PDF 的物理第 4–25 页为正文及参考文献，第 26–30 页为附录 A，第 29–30 页列程序索引。[固定 GitHub 基线](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/55017b64119a330fd423ccdc83e7dfbf1ba63ef5)

### 交付验证

| 项目 | 独立结果 |
| --- | --- |
| 原始 ZIP | `Dapmcm26312030fj.zip`，308 项，52,058,183 字节（49.65 MiB），通过 200 MB 上限 |
| ZIP SHA-256 | `4adbed5bac5281b0251f1477ef1f5083953a0461551dcb534fb149f12477f86d` |
| 04 预测 | `09_04_Predictions/q1_holdout_predictions.csv`，3,703 条记录、10 列，ID、顺序与数值逐字节匹配 GitHub 冻结版本 |
| 04 SHA-256 | `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b` |
| 原始数据检查 | 11 份主办方赛题原件及附随文件（含 8 张原 CSV）未进入 ZIP。复查未发现原始 04 文件的同字节副本，04 预测列不含隐藏真值 |
| 保护资产 | 3/3 份正式冻结权重、46/46 项实际收入的正式交付匹配正式哈希。源清单仍为 47 项，暂缓一份混合元素表 |
| 完整性检查 | ZIP CRC、独立解压、逐条清点与 SHA-256 均通过，无大小写碰撞。最长包内文件路径 188 字符 |

### Appendix A 对账

实际读取 30 页 PDF，渲染附录 5 页，逐条将 PDF 编号、路径与角色对照 LaTeX 两张索引、已有 `APPENDIX_SOURCE_MANIFEST.json` 及论文配套 128 项 ZIP 的源清单。**S01–S71 全部通过**，16,436 行。具体类别为核心 26、验证 21、依赖 14、绘图 6、历史对照 4。已核验的外部附录清单 SHA-256 为 `b6c3e7258237d9bebb7674ce8267c092f36adbefa2b5c1ade5ead110a38a1189`。

Program manifest 的 71 份源记录和 5 段摘录记录保持论文配套清单的原字段和哈希，封装元数据另列。新包 `SOURCE_MANIFEST.json` SHA-256 为 `1a7ab61f3eb3d256b88b3c8e462d36d7a5444c6127f17f06b55f06a76f8a2720`。程序实体存于 `01_Source_Code/`，另有 71 个等字节的 ZIP 根路径副本，满足 PDF 的字面路径引用。重复体检只发现这 71 组有意的程序路径副本。

| PDF 物理页 | 摘录核对 |
| --- | --- |
| 26 | S33 第 274–301 行 |
| 27 | S35 第 99–107 行，S40 第 47–73 行 |
| 28 | S36 第 11–29 行，S40 第 97–107 行 |

五段共 94 行，LaTeX 摘录原件与 ZIP 程序的原始行切片逐字节相等。另从 PDF 按渲染坐标提取每个打印行，忽略排版换行和空白后逐行比对通过。

上一轮 741 项 ZIP 缺 S09–S14，S23 与 S28 的版本也与该论文配套清单不同。S09–S14 已与清单所列论文分支提交 `cb6acc47780a9fc3caa229efa6c992bb48ee616f` 的公开 GitHub 文件逐字节核验。另 65 项已核对科学 `main` 上的原哈希。S23 第 308 行、S28 第 148 行保留论文配套清单已有的示例路径脱敏，均为说明行。此次打包采用既有论文配套程序原件，程序和论文均未编辑。

### SM-01 至 SM-08

| 编号 | 独立复核与处理 | 状态 |
| --- | --- | --- |
| SM-01 | 验证两份历史 Codex 日志和一份前置历史数据目录已用通用占位符。重核 280 份文本及 28 份二进制的可检查字节，未命中所检 AI 工作环境路径、未遮蔽用户目录或常见凭据。源、副本哈希见包级清单 | 已通过 |
| SM-02 | `EXPERIMENT_LOG.md`、`DECISIONS.md` 与 Git 源逐字节一致。保留实际 AI 参与及分工记录 | 工具细节、实际采纳、人工复核和独立 AI 详情 PDF 由队员确认 |
| SM-03 | 与原件哈希比较，移出重复历史组分材料与原始赛题数据。保留 04 完整冻结输出及离线核验所必需的正式衍生数据 | 原件和隐藏标签检查通过，公开组分分发范围待队长确认 |
| SM-04 | 核对 94、128、741 项先前 ZIP，以及最初 781 项归档。新 ZIP 使用准确文件名，置于 30 页版独立上传暂存目录 | 本地通过，实际平台页面和回执待核 |
| SM-05 | 保留已公开的 GitHub 来源、版本与必要任务证据。程序、文档、二进制静态扫描未命中所检私人账号和凭据模式 | 包内检查通过 |
| SM-06 | S23 既有示例路径修订保持论文清单字节。说明旧 `audit/plot_final.py` 与 `v2_1/verify_v2_1_protection.py` 的外部依赖。实际运行三个只读核验入口 | 离线通过，完整重放需另备授权输入和环境 |
| SM-07 | 四项真机账本及矩阵、检查点哈希核对通过。前三项设备/任务 ID 未公开。gap16 为 SPQC-550 一批 10 样本，08/12 共用，7/10、4/10 合法，同为样本 0 命中。与 30 页稿硬件小节一致 | 证据范围已核对 |
| SM-08 | 核对 `V2_ELEMENT_SOURCE_AND_CONVENTION.md`。混合元素表及副本暂缓，仅保留来源、单位、固定哈希、MIT 通知和 CIAAW 致谢。混合表再分发未确认 | 待许可确认，C5 完整重放需授权表 |

### 复现限制和提交

从新 ZIP 实际解压、按清单恢复路径后，Q2 模型与求解、Q3 能量一致性、Q3 历史摘要勘误三个独立核验器均通过。Q2 合法态最低能量为 -10510 与 -11238，各有一次硬件命中。Q3 历史合法最优 -14310，真机非法样本最低 -14306，gap16 两池共享样本复核通过。训练、推理及矩阵重建属于独立工作。完整 C5 重放需要授权官方输入、元素属性表、匹配环境和历史 Git 版本。本地求解另需 Kaiwu SDK，真机另需平台授权。

完成打包后，另核对论文聊天更新的「完整源码附录」清单，SHA-256 为 `685f8b9d9776e89cf18aec8777fe4ee903da4be4b97127470318e330bf4d4a07`。该清单绑定 307 页另稿，其 PDF SHA-256 为 `73aba608ca51ea702f4a3aa47d5c354d5e52099ea30d368f2e7cd832e6aac4e6`。新版按模块调整清单排列，按 S 编号比较，71 个路径、文件名、角色、源版本、SHA-256、字节数和行数与 30 页包一致。又逐一读取最终 ZIP 的两套实际程序路径，71 个哈希均与新版清单相同。这项历史核验只说明打包时 30 页稿及 307 页稿的程序清单兼容性。当前配对见本报告开头。307 页稿及其排版未纳入本包。竞赛平台操作仍待队长。官方公开示例的「文档4」是支撑材料栏，未显示独立 04 栏。队长登录实际 D 题页面确认后再选择提交方式，并保存真实回执。[官方提交说明](https://m.saikr.com/contest/notice_detail/50843) · [公开上传示例](https://publicqn.saikr.com/saikr/contest/img/1795593532303/17955935323030mgcdrlf7ri.png)
