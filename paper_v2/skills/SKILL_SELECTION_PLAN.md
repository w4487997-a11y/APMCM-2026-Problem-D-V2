# Skills 可选筛选、分批试用与回退计划

2026-11-29 会话可见能力已核对。P1 按任务需要选用 Skills。文献、排版、绘图和写作可直接用现有工具推进，任何一批都可跳过。Codex 辅助搜寻候选、检查脚本及评估替代工具，用户决定是否安装或采用。

## 安装渠道与现有工具

Codex 官方资料说明，独立 Skill 由含 `SKILL.md` 的目录提供，可能带脚本、参考文件和资产。共享分发可通过受支持的插件。个人本地可使用已带的 `$skill-installer` 检查官方 curated 列表或指定已审查的仓库路径，先固定来源与提交。受信任仓库的 `.agents/skills` 属于项目范围，按仓库策略和写入边界检查。安装后在届时会话检查是否已发现，再按官方资料处理刷新或重启。 [OpenAI Codex Skills 官方文档](https://developers.openai.com/codex/skills) · [OpenAI Skills 官方仓库](https://github.com/openai/skills)

本会话已有 `pdf:pdf`、`spreadsheets:Spreadsheets`、`documents:documents` 及 Superpowers 的计划和验证技能。还有论文检索入口及 GitHub 只读检索能力。主机 PATH 已见 `latexmk`、`pdflatex`、`bibtex`。代码审阅、原始文献核验和差异比对优先复用现有能力。图表阶段重新检查 `matplotlib`、TikZ、Graphviz `dot` 或 draw.io 的实际可用性。本轮 PATH 未发现 `dot`，可用所需的现有替代路线。

## 候选与筛选标准

下表的英文名称是待搜索的工作能力。明确标为已可用的条目才表示本会话已有 Skill。所有候选先对照官方目录、可信发布者及许可证，读取 `SKILL.md`、它引用的文件和关联脚本后再决定。

| 名称或搜索词 | 来源与阶段 | 能力、输入及输出 | 依赖和最小权限 | 重复、必要性、优先级及替代 |
| --- | --- | --- | --- | --- |
| Academic Research / Literature Review / Paper Discovery | 待查官方 curated 或可信论文工具发布者。第一批 | 英文检索式与筛选条件 → 查找原始论文、导出检索日志和阅读候选 | 官方数据库或浏览能力，网络只读，论文目录可写 | 与现有论文检索及公开数据库重合。优先复用现有检索能力，由用户筛选 |
| Citation Verification / DOI Lookup / Reference Audit | 待查官方目录。第一批 | DOI 或题名与正文命题 → 出版社链接、偏差与实际支持范围 | Crossref 和出版社网络只读，审计目录可写 | 与文献检索相关但需要逐条校验。优先逐条核查并登记 CSV。可审计的批量能力能提高覆盖时才考虑安装 |
| LaTeX Paper Writing / BibTeX | 待查官方或 TeX 社区可信来源。第二批 | 已归档模板与已核验书目 → 模块工程、构建和引用诊断 | TinyTeX/TeX Live，BibTeX，写入只限工作工程 | 与仓库模板和构建工具重合。直接使用 `latexmk`、`bibtex`、编译日志 |
| `pdf:pdf` / PDF Build and QA / PDF Review | 已可用官方 PDF Skill。第二批 | 工作版 PDF → 逐页渲染、文本、页数和表单检查 | Poppler 或兼容工具，暂存渲染可写 | 复用已可用 Skill。可直接使用 `pdfinfo`、`pdffonts`、渲染后人工审阅 |
| Scientific Visualization / Matplotlib / Statistical Plotting | 待查官方目录或可信科学计算资源。第三批 | 冻结 CSV/JSON + 字段声明 → 可复画的统计图与脚本 | 本地 Python/Matplotlib，只读输入，图目录可写 | 优先用 Matplotlib 和 CSV 脚本绘图，由用户核验导出图 |
| Diagram Generation / TikZ / Graphviz | 待查官方目录与可信 TeX/绘图来源。第三批 | 架构及依赖列表 → 技术流程和数学示意图 | TikZ、Graphviz 或 draw.io；输入只读，输出写图目录 | 优先用现有工具输出本地矢量图。有复杂布局且现有工具无法满足时再考虑安装 |
| Scientific Writing / Academic Editing / Research Paper Writing | 待查官方目录与可信出版工具。第四批 | 用户初稿、证据表、风格规则 → 带差异的表达意见 | 工作稿可读，编辑仅限明确文件，无需提交凭证 | 与英语润色共用一个审校流程。用户主笔，Codex 按证据辅助编辑 |
| Academic Proofreading / English Academic Editing / Scientific Language Review | 待查可信语言编辑能力。第四批 | 英文段落与锁定数字、公式 → 语法、术语及限定词差异 | 工作稿只读或指定段可写，不把敏感稿件发送至额外服务 | 与上一行共用一个审校流程。可用仓内语言自查并由用户复核 |
| Paper Review / Reproducibility Audit / Code Review | 现有论文复核表及验证技能。交付阶段补缺 | 证据表、稿件和构建日志 → 分级问题、定位和关闭结果 | 证据只读，复核日志可写 | 优先复用哈希、构建和差异核查，由用户验收。确有技术增益时才考虑安装 |
| 额外图形或自动排版 Skill | 候选池，非关键路径 | 改进特定版面或交互预览 | 审查许可证、依赖、文件及网络范围 | 有余量时试用。优先使用本地矢量和基础工具 |

## 四批可选试用与验证

1. **文献与引用**。用一篇公开有 DOI 的论文和一个故意不匹配的题名，确认能找出版社原页、拒绝不匹配、记录出处及阅读状态。失败则使用官方数据库并由用户核验。
2. **LaTeX 与 PDF**。用公开空白骨架编一个三页 A4 PDF，测试 TOC、一个公式交叉引用和一条核实书目。确认同一编译命令可重跑、原件哈希保持。失败回仓库脚本和 PDF 工具。
3. **科学统计图与流程图**。用公开数表或明确标为练习的数据做一张分面图和一个简图，核对分母、字体、矢量边界及可复绘命令。失败用 Matplotlib、TikZ 或 draw.io。
4. **英文写作与润色**。用公开示例和几个锁定的数字、数学符号及限定词比对修改前后。若改变事实或去掉条件，停用，由用户修订并核对差异。

需要试用时先记任务、当前等效能力及安装必要性。候选须有来源和许可证、完整 `SKILL.md`、可检查的脚本和依赖、明确输入输出。审查下载执行、访问范围、额外账号及写入路径，拒绝来历不明、权限超额或依赖无法说明的候选。通过后记录版本、提交、安装范围、依赖、测试输入、预期/实际、结果、替代方案。以临时公开素材测试，正常使用时仅读取所需文件。已有等效工具时直接复用。

Skills 的输出用于工作辅助。文献回到原始资料，绘图采用真实记录，编辑保留数学含义，PDF 验收看实际产物，最终由用户核验。本轮仅定方案，现有 Skills 配置照常使用。
