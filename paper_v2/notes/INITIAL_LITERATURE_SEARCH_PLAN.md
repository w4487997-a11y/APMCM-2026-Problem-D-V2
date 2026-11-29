# 初始文献检索与核验计划

P2 按本页检索式及审核规则开展。L01–L11 指检索主题，完成引用核验后再分配 BibTeX 键。首批筛选约 15–25 篇高相关候选，最终引用数量按正文主张和实际阅读证据决定。用户负责阅读、核验和引用取舍，Codex 辅助检索、元数据比对和登记。V1 笔记仅供找题名、作者和关键词，查到的实际阅读范围需重新登记。

## 主题与英文检索式

| 主题 | 可复制检索式 | 对应章节与核验重点 |
| --- | --- | --- |
| L01 Perovskite materials informatics | `("inorganic perovskite" OR "ABX3 perovskite") AND ("materials informatics" OR "high-throughput screening") AND ("formation energy" OR "electronic properties")` | 1、9；材料筛选背景，用原始材料空间与物性定义判断适用范围 |
| L02 Composition-based property prediction | `("composition-only" OR "composition-based" OR "chemical formula") AND ("property prediction" OR "materials screening") AND (perovskite OR "inorganic materials")` | 1–4、8–9；确认输入有无结构信息、目标、单位和切分 |
| L03 Magpie elemental descriptors | `(Magpie OR "Materials Agnostic Platform for Informatics and Exploration") AND ("composition descriptors" OR "elemental properties")` | 3–4；优先原始 Ward 等文章，由锁定映射表判断实际重合，另核验 P01–P09 属性来源 |
| L04 Ensemble learning for materials screening | `("histogram gradient boosting" OR "tree ensemble" OR "feature subsampling") AND ("materials screening" OR perovskite OR "materials property prediction")` | 1、4；查模型结构、随机性、同条件对照适用性与训练评价口径 |
| L05 Zero-inflated band-gap modeling | `("band gap" OR bandgap) AND ("two-stage model" OR "zero-inflated" OR "zero band gap" OR "metal nonmetal classification") AND ("machine learning" OR regression)` | 4；区分带隙分类、条件回归、物理零值、概率混合和官方违约罚 |
| L06 Split conformal prediction | `("split conformal prediction" OR "inductive conformal prediction") AND ("normalized residual" OR "marginal coverage" OR "conditional coverage" OR "grouped data")` | 2、4、8–9；读分割、分位和覆盖的假设，另查分组和重用限制 |
| L07 QUBO and one-hot encoding | `("quadratic unconstrained binary optimization" OR QUBO) AND ("one-hot" OR "one hot" OR "penalty Hamiltonian") AND (formulation OR constraints)` | 1–2、5–6；变量定义、惩罚系数的充分条件、合法状态和偏置 |
| L08 QUBO-to-Ising mapping | `("QUBO to Ising" OR "QUBO-to-Ising" OR "Ising formulations") AND ("energy offset" OR "reference spin" OR equivalence OR "constant term")` | 1、5–8；自旋符号、矩阵计数及常数项。设备约定另查官方文档 |
| L09 Quantum annealing | `("quantum annealing" OR "coherent Ising machine" OR "photonic Ising machine") AND ("hardware benchmark" OR "ground state" OR "time to solution")` | 1、5、7–9；区分退火模型、光学／相干 Ising 机与本地 SA，不按一般综述推断 SPQC 机理 |
| L10 Coefficient quantization and penalty scaling | `(QUBO OR Ising) AND ("coefficient quantization" OR "finite precision" OR "dynamic range") AND ("penalty scaling" OR "rank preservation" OR "optimum preserving")` | 5–8；读适用硬件、系数界、变换、合法能隙与精度比较 |
| L11 Grouped validation and data leakage | `("grouped cross-validation" OR "grouped validation" OR "nested cross-validation") AND ("data leakage" OR "composition split" OR "materials informatics")` | 2–4、8；查有序组、折间隔离、数据重用、OOF 与嵌套选型边界 |

Google Scholar 可分拆过长的 OR 表达式，保留检索词和记录。Crossref、OpenAlex 与 Semantic Scholar 用来查元数据、扩展引文。若可访问 Web of Science 或 Scopus，按各自字段语法在题名、摘要、关键词复跑关键式。arXiv 用于找原始预印本，登陆出版社页面核对期刊版本。Kaiwu 的 SDK 约定以版本对应的官方文档为准，仓内回执核验实际任务。

## 检索、筛选和全文阅读

1. 从 L02、L06、L07、L08、L10、L11 及 Kaiwu 官方约定先闭合主干引用，再扩展其余主题。每次记录北京时间、数据库、原始查询、过滤条件、命中数、候选数和排除原因。保留经典方法及近年直接相关研究，按主题补漏。
2. 题名摘要初筛要求与对应章节有一条明确证据关系。排除无法溯源、题材或目标偏离、缺少可核验版本、只重复前人且无必要新增解释的条目。摘要可用于筛选或宽泛背景；细节、数值、因果及模型优越性应有原文相应段落。
3. 对通过初筛的关键来源阅读方法、数据集、切分、报告的指标和局限。有补充材料时注明读到的章节、图表页码及版本。将“文献报告的事实”“项目采用的部分”和“V2 证据”分别登记。付费或尚未获取的正文，标明实际读取边界并寻找同一论文的合法作者版。刊名、页码和单位均从原文复核。
4. 工程约定以官方规范或 SDK 文档为准。期刊原论文用于技术或实证主张，同行评议综述用于背景。原始预印本注明版本、访问日期和同行评议状态。数据库、搜索摘要和 V1 笔记只作定位。写作从实际可得的证据选择措辞。
5. 搜索材料属性限在合法公开的元素级描述符和方法相关资料。保持 04 标签隔离，避免同源候选级物性或按材料反查隐藏真值。

## DOI、去重和 BibTeX

1. 将 DOI 规整为小写、去除 `https://doi.org/` 前缀及末尾标点，解析到登记方和出版社。以作者、题名、年份、刊名、卷期、页或文章号交叉核对，正确区分 online-first 与卷期年份。无 DOI 放官方稳定 URL、版本和访问日期，保留核验结果。
2. 同 DOI 合并命中记录。无 DOI 时按规范题名、第一作者、年份和版本近似匹配，再由用户复核。区分预印本与正式版本、有实质区别的会议扩展、勘误和撤稿。正式版可用时用正式版，必要时独立登记修订。
3. 唯一工作库 `paper_v2/references.bib`，键推荐 `AuthorYearShortTitle`，大小写固定。期刊、作者、网址、DOI、访问日期等字段存齐，保护 `{QUBO}` 与 `{ABX3}` 的大小写。条目进入库前通过 DOI/官方页核对。正文以单一 BibTeX 文件编译，检查引用方式与当届格式。
4. 每次增加、替换或删除引用登记理由、旧新键、受影响小节和用户核验结果。稿件冻结前对 `\cite` 与 BibTeX 双向比对，清理悬空引用、重复条目和未证实的来源。每条关键引用须有原文定位、正文命题和用户核验记录。

## 后续输出

| 文件 | 内容与通过条件 |
| --- | --- |
| `paper_v2/literature/search_log.md` | 每次查询、筛选数、排除及补查。可复查命中来源 |
| `paper_v2/literature/literature_matrix.csv` | 主题、作者、题目、年份、期刊、DOI/URL、文献等级、阅读范围、数据/目标/切分、证据页、可引命题、风险、对应小节、审核状态 |
| `paper_v2/literature/citation_audit.md` | 正文命题、BibTeX 键、原文位置、支持范围、用户核验和变更决定 |
| `paper_v2/references.bib` | 只收可核实出处，保留原始版本与字段，编译检查通过后定稿 |

初始线索取自迁移的 `writing_assets/v1_transfer/literature_reference/`。本页本轮只设计搜索与核验，不分配已审阅状态。
