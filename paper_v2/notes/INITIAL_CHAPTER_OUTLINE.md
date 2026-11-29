# 英文论文九章三级大纲

P5 按章、节、小节起草。每个叶子小节列计划采用的材料，Codex 按 [逐节证据表](CHAPTER_EVIDENCE_MAP.csv) 辅助定位，用户核对证据并决定取舍。L01–L11 为 [检索主题](INITIAL_LITERATURE_SEARCH_PLAN.md)，F、T、A 为 [图表及附表](INITIAL_FIGURE_PLAN.md)。所有科学路径均相对于 `handoff/final/`。引用、图表及写作尚在规划。

| 章节 | 预计正文页数 |
| --- | ---: |
| 1 Introduction and Problem Restatement | 1.5 |
| 2 Problem Formulation | 2.0 |
| 3 Data and Audit | 2.0 |
| 4 Q1 Surrogate Modeling and Screening | 3.2 |
| 5 Q2 Fixed-X Optimization | 2.4 |
| 6 Q3 Joint Optimization | 2.6 |
| 7 Ising Mapping, Hardware Precision and Cost | 3.0 |
| 8 Results, Discussion and Limitations | 2.5 |
| 9 Conclusion | 1.0 |
| **正文合计** | **20.2** |

官方规定正文不超过 25 页，附录不限页。规范未单列参考文献计页方式，后续如有官方补充说明，由用户核实后更新。内部按正文 20.2 页、参考文献约 2 页、机动 2.8 页排版。各小节页数可通过合并图、缩减重复内容和将补充材料移至附录调整。 [组委会模板与提交规定](https://m.saikr.com/contest/notice_detail/50844)

## 1 Introduction and Problem Restatement

### 1.1 Problem context

#### 1.1.1 Screening objective and tasks（0.3 页）

- **目的与问题**　交代材料筛选需求与 Q1–Q3 分工，回答三问如何承接。
- **公式与实证**　min V̂；完整定义见第 2 章。取证内容为 Q1 预测 04；Q2 固定 X；Q3 联合选 A、B、X。
- **参考与图表**　L01、L02 与官方题面。图表安排 F01。
- **正式来源**　`handoff/final/paper/FINAL_PAPER_HANDOFF.md`。§一 Q1–Q3；官方题面用于问题定义。
- **主张边界**　可写范围为「一条从组成评分到候选验证的路线」。禁用表述为「已经发现可行材料」。

#### 1.1.2 Scientific context（0.3 页）

- **目的与问题**　确定相关研究边界，回答组成代理和组合优化各借鉴什么。
- **公式与实证**　无新增公式。取证内容为 引用核验后提取相关方法背景。
- **参考与图表**　L01、L02、L04、L07、L09。图表安排 无。
- **正式来源**　`handoff/final/FINAL_MODEL_SPECIFICATION.md`。§一模型规格；背景文献待原文核验。
- **主张边界**　可写范围为「组成建模和 Ising 编码各有先例」。禁用表述为「首创通用代理算法」。

### 1.2 Workflow and contribution

#### 1.2.1 Research workflow and contributions（0.5 页）

- **目的与问题**　定义论文贡献和证据层次，回答主模型、编码和真机各自解决什么。
- **公式与实证**　V̂ → C → E_Q → E_I。取证内容为 冻结评分、经典枚举、硬件可达性。
- **参考与图表**　L02、L07、L08、L09。图表安排 F01。
- **正式来源**　`handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md`。SC-01、SC-06。
- **主张边界**　可写范围为「贡献聚焦任务链和有限精度验收」。禁用表述为「量子加速或独立发现」。

#### 1.2.2 Paper roadmap and boundaries（0.4 页）

- **目的与问题**　给读者章节导航，回答验证与局限在哪里。
- **公式与实证**　无新增公式。取证内容为 五个预测池和四个真机任务的角色。
- **参考与图表**　官方题面，技术细节移至方法章。图表安排 F01。
- **正式来源**　`handoff/final/paper/PAPER_EVIDENCE_INDEX.md`。整表，章节与文件对应。
- **主张边界**　可写范围为「后续章节给出逐层证据」。禁用表述为「凭设计流程推断未经核验的成果」。

## 2 Problem Formulation

### 2.1 Decision space and target

#### 2.1.1 Decision variables and legal domains（0.4 页）

- **目的与问题**　列候选域、下标和掩码，回答 A/B 次序是否保留。
- **公式与实证**　x=(A,B,X)；掩码 M^(p)。取证内容为 A=B 合法；Q2 52×52；Q3 156×52。
- **参考与图表**　官方题面、L07。图表安排 T01 与 F06/F07。
- **正式来源**　`handoff/final/evaluation/pool_truth_boundary.csv`。pool_code 07/11/08/12，role 与 total_rows。
- **主张边界**　可写范围为「固定 X 和联合 X 的合法域不同」。禁用表述为「交换 A/B 等价或删除 A=B」。

#### 2.1.2 Physical thresholds and violation score（0.7 页）

- **目的与问题**　统一四物性和五项罚，回答零违约与严格达标怎样区分。
- **公式与实证**　H(d)=[max(0,d)/0.5]²。真值带隙罚为 H(1.4−g)+H(g−3.1)，按有符号真值直接计算。GapPen(0)=7.84，假设 g=−0.5 eV 时为 14.44。V 无量纲。19 条 V=0，15 条严格达标。
- **参考与图表**　官方题面与附件字段说明。图表安排 T01。
- **正式来源**　`handoff/final/paper/MATHEMATICAL_FORMULAS.md`。§一 H、V、GapPen、零违约口径。
- **主张边界**　可写范围为「阈值等号可使罚为零」。禁用表述为「V̂≈0 即达到严格条件或把 V 写成 eV」。

### 2.2 Prediction and evaluation conventions

#### 2.2.1 Surrogate-to-optimization interface（0.5 页）

- **目的与问题**　定义监督目标、预测排名和整数代价三种变量，回答下游实际最小化什么。
- **公式与实证**　V̂；排序 argmin；缩放代价 C。取证内容为 02-only 和 02+03 是同结构不同权重。
- **参考与图表**　L02、L07。图表安排 F01/T01。
- **正式来源**　`handoff/final/FINAL_MANIFEST.json`。formal_primary_model、inputs、official_predictions。
- **主张边界**　可写范围为「预测分不同于编码后的优化代价」。禁用表述为「用真值替换候选池分数」。

#### 2.2.2 Evaluation criteria and assumptions（0.4 页）

- **目的与问题**　预先定义评价算式、适用分母和假设，回答哪些量能比较。
- **公式与实证**　MAE、RMSE、Spearman、Scr=(O25+O50)/2；合法率和命中率分别报分母。取证内容为 固定低尾 V_true<5；报告 CV 分组和稳定同分规则。
- **参考与图表**　L06、L11。图表安排 T01/T02。
- **正式来源**　`handoff/final/evaluation/formal_model_selection_evidence.json`。cv_02_3split_comparison；指标实现下钻 q1_v2/opt_harness.py 与其调用。
- **主张边界**　可写范围为「固定口径下比较总体误差和筛选能力」。禁用表述为「真实目标召回等同 Top-K 重合率」。

## 3 Data and Audit

### 3.1 Splits and candidate pools

#### 3.1.1 Development and prediction splits（0.6 页）

- **目的与问题**　画数据角色，回答 02、03、04 如何参与模型流程。
- **公式与实证**　有序组 g=(A,B)。取证内容为 02=11,256；03=3,969；04=3,703；Q23 训练共15,225。
- **参考与图表**　官方数据说明、L11。图表安排 F02。
- **正式来源**　`handoff/final/evaluation/pool_truth_boundary.csv`。pool_code 02/03/04；used_for_q1_fit 与 used_for_q23_fit。
- **主张边界**　可写范围为「03参与选型，04仅推理」。禁用表述为「03作为独立测试；04准确率」。

#### 3.1.2 Full and blind candidate pools（0.6 页）

- **目的与问题**　确定两问候选池边界，回答训练重合与无标签子集如何共存。
- **公式与实证**　11=07∩04；12=08∩04（按组成）。取证内容为 07/11=2,704/529；08/12=8,112/1,587；训练重合2,175和6,525。
- **参考与图表**　官方数据说明、L11。图表安排 F02/T01。
- **正式来源**　`handoff/final/evaluation/pool_truth_boundary.csv`。pool_code 07/11/08/12；overlap_with_02_or_03 与 unlabeled_unknown_rows。
- **主张边界**　可写范围为「07和08混合已知及未知组成，盲子集无公开标签」。禁用表述为「全07/08完全未见；盲池精度」。

### 3.2 Dependence and data provenance

#### 3.2.1 Exact and reverse-orientation overlap（0.4 页）

- **目的与问题**　核查泛化边界，回答反向关联与同一行泄漏怎样区分。
- **公式与实证**　精确键 (A,B,X)；反向键 (B,A,X)。取证内容为 04/11/12 精确重合 0；04反向关联2,989/3,703。
- **参考与图表**　L11。图表安排 F02/T01。
- **正式来源**　`handoff/final/evaluation/pool_truth_boundary.csv`。04 scientific_claim_boundary；11/12 overlap_with_02_or_03。
- **主张边界**　可写范围为「反向组成相关性需披露」。禁用表述为「完全无关化学域或将反向关联称逐行标签泄漏」。

#### 3.2.2 Feature provenance and leakage checks（0.4 页）

- **目的与问题**　列允许输入及版本，回答外部元素属性的范围与证据。
- **公式与实证**　56 元素字典按 A/B 查表；只读哈希核对。取证内容为 P05/P07 原文获取受限；元素表锁定。
- **参考与图表**　L02、L03 与逐项原始属性来源。图表安排 T01；完整溯源进附录。
- **正式来源**　`handoff/final/provenance/element_provenance.json`。锁定属性条目、来源和限制；P05/P07 原文边界。
- **主张边界**　可写范围为「锁定表有来源和适用边界」。禁用表述为「属性原文全核实或反向查找04标签」。

## 4 Q1 Surrogate Modeling and Screening

### 4.1 Frozen surrogate architecture

#### 4.1.1 Composition features and model selection（0.7 页）

- **目的与问题**　展示正式架构、特征组和备选，回答保留 C5 的依据。
- **公式与实证**　3+48+6+17=74；五种子 mf=0.85。取证内容为 74 名义列/69 不同取值列；58维对照仅补充；B2 仅零外数备选。
- **参考与图表**　L02、L03、L04。图表安排 F03/T02。
- **正式来源**　`handoff/final/FINAL_MODEL_SPECIFICATION.md`。§一；74/69 区别见 LIMITATIONS 条目 6。
- **主张边界**　可写范围为「受控区别和硬件证据连续性」。禁用表述为「所有特征独立或58维已替换」。

#### 4.1.2 Seven heads and penalty assembly（0.8 页）

- **目的与问题**　逐头映射到 V̂，回答零带隙与正带隙怎样组合。
- **公式与实证**　p=mean_s p_s；带边按 p 混合；带隙罚=(1−p)7.84+p GapPen(g₊)。取证内容为 5种子 42/1729/31415/2026/777；7头。
- **参考与图表**　L04、L05。图表安排 F03。
- **正式来源**　`handoff/final/paper/MATHEMATICAL_FORMULAS.md`。§一 PlanC_C5__bag5 两相组装小节。
- **主张边界**　可写范围为「写清先头级集成再组装 V̂」。禁用表述为「直接平均成员违约度等同正式输出」。

### 4.2 Validation and uncertainty

#### 4.2.1 Grouped validation and screening metrics（0.8 页）

- **目的与问题**　报告正式比较，回答全局与低尾表现分别如何。
- **公式与实证**　MAE、V_true<5 的 Low-V MAE、Scr、Top-K overlap。取证内容为 02 3划分 CV 为2.1980/3.7009/0.4400；03历史MAE 2.0724。
- **参考与图表**　L04、L11。图表安排 F04/T02。
- **正式来源**　`handoff/final/paper/FINAL_RESULTS_TABLE.csv`。02 3-Split 三行、03 Historical Benchmark；历史拆为独立证据行。
- **主张边界**　可写范围为「02分组 CV 与 03非独立历史分栏」。禁用表述为「03为完全未见测试或撤回的严格嵌套改善」。

#### 4.2.2 Risk diagnostics and split conformal（0.9 页）

- **目的与问题**　比较组隔离校准与历史诊断，回答覆盖与低尾误筛限制。
- **公式与实证**　σ_safe=max(σ₅,0.05)；诊断区间下界截零；coverage=覆盖数/n。取证内容为 总体/低尾 OOF 89.99/81.23%，独立02 90.13/85.66%，02+03 89.75/80.70%；BaAlFO2约0.01406对46.24。
- **参考与图表**　L05、L06、L11。图表安排 F05/T02。
- **正式来源**　OOF 数字来源为 `handoff/final/uncertainty/conformal_02_validation.json`。独立组隔离实验用 `handoff/final/uncertainty/independent_conformal_audit.json`。03 假阳性另引用 `handoff/final/evaluation/shortlist_03_and_pools_check.json`。
- **主张边界**　90% 是目标。OOF 和独立实验各报自身总体与低尾经验覆盖，低尾、单材料和无标签池缺少 90% 保证。V̂ 仍为主排序。

## 5 Q2 Fixed-X Optimization

### 5.1 Fixed-X formulation

#### 5.1.1 Fixed NO2 variables and masks（0.6 页）

- **目的与问题**　建立 Q2 域，回答完整矩阵如何表达盲池。
- **公式与实证**　A_i、B_j 各52；Σ A_i=Σ B_j=1。取证内容为 07 2,704；11 529；104逻辑变量、105自旋见第7章。
- **参考与图表**　官方题面、L07。图表安排 F06。
- **正式来源**　`handoff/final/quantum/q2_summary.json`。07/11 的 rows、spins；掩码从 q23 依赖审计下钻。
- **主张边界**　可写范围为「相同轴、分池掩码、位点有序」。禁用表述为「按盲池缩小编码轴或省略候选掩码」。

#### 5.1.2 Scaling, QUBO and legal energies（0.8 页）

- **目的与问题**　拆解代价和惩罚，回答合法态的能量如何对应代理分。
- **公式与实证**　C=(V̂−min)/(max−min)（常数域0）；非法格2；E_Q=ΣC_ij A_iB_j+2(ΣA−1)²+2(ΣB−1)²；offset=4。取证内容为 合法枚举 2,704/529；Q2 验收容差1e−8。
- **参考与图表**　L07、L08。图表安排 F06/T03。
- **正式来源**　`handoff/final/evaluation/q23_dependency_audit.json`。Q2 07/11 溯源；对照归档 q2_mapping.json 和 q2_energy_audit.json。
- **主张边界**　可写范围为「浮点等价按官方掩码和上三角口径核验」。禁用表述为「把量化结果默认等同原始精细排序」。

### 5.2 Enumeration and solver evidence

#### 5.2.1 Enumeration and independent verification（0.5 页）

- **目的与问题**　核实枚举解、合法性和独立复算，回答哪一层得到首选。
- **公式与实证**　argmin over M^(p)；(V̂,id) 排序。取证内容为 07/11 均为13153，Q23 V̂=0.009086168073952993。
- **参考与图表**　L07。图表安排 T03。
- **正式来源**　`handoff/final/quantum/q2_summary.json`。07/11 enumerated_opt_id、enumerated_opt_v_hat。
- **主张边界**　可写范围为「经典代理枚举给出候选首选」。禁用表述为「求解器独立发现或真实物性最优」。

#### 5.2.2 Certified encoding and observed samples（0.5 页）

- **目的与问题**　读表解释本地 SA 和任务结果，回答测到了什么。
- **公式与实证**　合法数/实际返回数；命中数/实际返回数。取证内容为 07 direct_int8 410/3,516，名义3,840；真机07/11各1/10合法并命中，能量−10,510/−11,238。
- **参考与图表**　L08–L10。图表安排 T03/F11。
- **正式来源**　`handoff/final/quantum/q2_summary.json`。07/11 sa_summaries 与 spqc_hardware 对象。
- **主张边界**　可写范围为「粗粒度目标保持候选首选并有回传可达记录」。禁用表述为「早期设备实证具体型号或独立发现」。

## 6 Q3 Joint Optimization

### 6.1 Joint formulation

#### 6.1.1 Joint A–X and B encoding（0.6 页）

- **目的与问题**　说明复合变量，回答怎样覆盖三个阴离子和官方盲池。
- **公式与实证**　u_(A,X) 156；b_B 52；m=Σu、n=Σb。取证内容为 08=8,112；12=1,587；208变量、209自旋。
- **参考与图表**　官方题面、L07。图表安排 F07。
- **正式来源**　`handoff/final/paper/MATHEMATICAL_FORMULAS.md`。§三 208/209 联合变量定义。
- **主张边界**　可写范围为「用两组独热表达三位点决策」。禁用表述为「107 投影是正式主编码」。

#### 6.1.2 Floating target and gap16 construction（0.8 页）

- **目的与问题**　区分浮点目标与主硬件代价，回答零档如何形成。
- **公式与实证**　d_U=m−1、d_B=n−1；gap16 E_Q=ΣC_ij u_i b_j+0.5d_U²+3d_B²−3d_Ud_B−0.5d_U；C=ceil(scaled)。取证内容为 gap16 唯一零成本点 (67,45)；计数域 157×53。
- **参考与图表**　L07、L08、L10。图表安排 F07/F08。
- **正式来源**　`handoff/final/paper/MATHEMATICAL_FORMULAS.md`。§三正式主方案 C、两个占位偏差和能量。
- **主张边界**　可写范围为「正式硬件矩阵为两层且由代理枚举引导」。禁用表述为「二值代价保持全域排序」。

### 6.2 Primary and supplementary evidence

#### 6.2.1 Legal energies and historical correction（0.7 页）

- **目的与问题**　分清合法最优、返回样本与勘误，回答为何主证据为 gap16。
- **公式与实证**　gap_lb=min 非法能量−合法最优；保留各矩阵独立尺度。取证内容为 历史合法最优−14,310、最低返回−14,306且非法；正式 gap16 最优−17,796、gap_lb=16。
- **参考与图表**　L08、L10。图表安排 T03。
- **正式来源**　`handoff/final/quantum/q3_primary_spqc_summary.json`。v2_baseline_spqc、v2_followup_spqc_primary。
- **主张边界**　可写范围为「记录历史失败与正式尺度下证据」。禁用表述为「把−14,302当最优或比较跨矩阵绝对能量」。

#### 6.2.2 Supplementary encodings and scope（0.5 页）

- **目的与问题**　按来源分层，回答阈值、掩码和定理各支持哪些解释。
- **公式与实证**　L≥5 仅特定稀疏 Top-50 参数域；L=5需174>127。取证内容为 0.02为事后，devq为训练内，blind12仅掩码隔离；后者本地SA 1,070/3,840合法、2命中。
- **参考与图表**　L08、L10。图表安排 附表 A2。
- **正式来源**　`handoff/final/quantum/q3_rank_fidelity_benchmark.csv`。按 encoding 对照 phys、devq 与 blind12；定理另见 SC-03。
- **主张边界**　可写范围为「补充敏感性或局部保序，与正式账本区分」。禁用表述为「严格预注册、独立盲发现、普适5档禁限」。

## 7 Ising Mapping, Hardware Precision and Cost

### 7.1 Energy mapping and precision

#### 7.1.1 QUBO-to-Ising mapping（0.7 页）

- **目的与问题**　说明符号和双计数约定，回答如何从参考自旋复原变量。
- **公式与实证**　E_Q=xᵀQx+offset；E_I=−sᵀJs；x_i=(s_i s_ref+1)/2；按证书反变换。取证内容为 参考位 Q2=104、Q3=208（0基）；gap16 相对正式 QUBO ×16。
- **参考与图表**　L08、L09、Kaiwu文档。图表安排 F08。
- **正式来源**　`handoff/final/paper/MATHEMATICAL_FORMULAS.md`。§三 Q3 增广自旋；Q2 指向 P0-04 及映射归档。
- **主张边界**　可写范围为「分清浮点 offset、SDK bias、整数缩放」。禁用表述为「混用参考自旋、符号和跨矩阵 scale」。

#### 7.1.2 Integer precision and acceptance（0.7 页）

- **目的与问题**　拆开算术、量化和预检，回答各残差是否同义。
- **公式与实证**　gap16 系数范围 [−110,14]，十条整数样本与回执最大差 0.0。历史 Pool 12 浮点 SDK 与直接 Ising 最大差 1.0913936421275139e−11，另有 QUBO 回算差 5.3583804060508555e−12。历史浮点容差为 1e−8，SDK dtype 影响按具体配置披露。
- **参考与图表**　L08、L10、Kaiwu文档。图表安排 F08/T03。
- **正式来源**　P0-04 分别索引历史 `experiments/q3/pool_12/ising_mapping.json` 和 gap16 证书、回执对账。[正式证据索引](../../handoff/final/paper/PAPER_EVIDENCE_INDEX.md)
- **主张边界**　可写范围为「分别报告整数残差、浮点残差、容差和 dtype」。禁用表述为「零残差意味着无代理误差或全排序保真」。

### 7.2 Execution and cost

#### 7.2.1 Local SA and SPQC workflow（0.9 页）

- **目的与问题**　展示本地和云端泳道，回答四项任务怎样对应池。
- **公式与实证**　解码→独热→池掩码→能量回算。取证内容为 前三任务设备/ID缺证；gap16 SPQC-550 单批10条，08 7/10、12 4/10合法，同一 index 0 命中。
- **参考与图表**　L09、Kaiwu官方文档。图表安排 F09/T03。
- **正式来源**　`handoff/final/quantum/spqc_hardware_ledger.csv`。task_order 1–4；shared_batch_disclosure。
- **主张边界**　可写范围为「四任务和共享解码，按任务标明证据级别」。禁用表述为「两个独立gap16任务或全四台均为已证SPQC-550」。

#### 7.2.2 Time accounting and cost evidence（0.7 页）

- **目的与问题**　定义计时起止与单位，回答可比较的成本量有哪些。
- **公式与实证**　t_evol、t_platform、t_SDK 口径分别报。取证内容为 gap16 9.464 ms、28 s、36 s；余额159→155为观察。
- **参考与图表**　L09、Kaiwu官方文档。图表安排 T04/F09。
- **正式来源**　`handoff/final/quantum/timing_and_cost_breakdown.csv`。Q3_08_12_SPQC_gap16 行；时间与说明字段。
- **主张边界**　可写范围为「分列本地时间、平台窗口、演化和已知资源」。禁用表述为「用9.464 ms作端到端时间或推算扣费」。

## 8 Results, Discussion and Limitations

### 8.1 Task results and error attribution

#### 8.1.1 Results overview across tasks（0.8 页）

- **目的与问题**　提炼三问各自的结果及边界，回答读者应怎样联合阅读。
- **公式与实证**　同池同预算对比；并列时明确分母。取证内容为 02 CV关键指标；五池13153代理首选；Q2与Q3任务观察。
- **参考与图表**　L02、L06、L09。图表安排 F11/T02/T03。
- **正式来源**　`handoff/final/paper/FINAL_RESULTS_TABLE.csv`。02 3-Split、Unlabeled Pools、Q2 Optimization、Q3 Optimization。
- **主张边界**　可写范围为「按Q1性能、代理排序和真机回执分面」。禁用表述为「统一平均跨池成绩或混合不同证据等级」。

#### 8.1.2 Four-layer error attribution（0.7 页）

- **目的与问题**　组织误差来源，回答哪个环节发生变化。
- **公式与实证**　代理误差、映射残差、量化保序、采样差距和合法率。分别查校准记录、既有 P0 争议对账、保序表及任务账本。
- **参考与图表**　L06、L08、L10。图表安排 F10。
- **正式来源**　`handoff/final/paper/PAPER_EVIDENCE_INDEX.md`。既有 P0 争议对账、硬件、保序与不同层的来源路径。
- **主张边界**　可写范围为「不同层评估量各有定义和单位」。禁用表述为「异质误差相加、将可达性归因于量子加速」。

### 8.2 Reliability and reproducibility

#### 8.2.1 Reliability, limitations and rejected claims（0.6 页）

- **目的与问题**　集中披露科学红线，回答哪些证据暂不允许外推。
- **公式与实证**　覆盖率与样本条件；冻结 V̂。取证内容为 Top-K 撤回；03 非独立；04 无标签；低尾覆盖较低；缺设备与成本信息。
- **参考与图表**　L06、L09、L11。图表安排 T04/F05。
- **正式来源**　`handoff/final/paper/SCIENTIFIC_CLAIMS_REGISTER.md`。SC-01–SC-06。
- **主张边界**　可写范围为「明确撤回、样本共享和未知真值」。禁用表述为「用辅助排名作独立证据或推断物理可行」。

#### 8.2.2 Reproducibility and next verification（0.4 页）

- **目的与问题**　给复核入口和条件，回答什么已复验、什么仍待查。
- **公式与实证**　哈希、版本、列定义与容差；无新推导。取证内容为 Windows参考环境6表20,338值零差异；macOS对照差异保留。
- **参考与图表**　软件版本、比赛说明。图表安排 附表 A3。
- **正式来源**　`handoff/final/reproducibility/REPRODUCIBILITY.md`。A 冻结验收；Windows 报告为正式入口指向的追溯档案。
- **主张边界**　可写范围为「按环境与文件精确描述复验范围」。禁用表述为「宣称任意环境严格重放或已获得04平台回执」。

## 9 Conclusion

### 9.1 Answers and limits

#### 9.1.1 Answers to Q1, Q2 and Q3（0.4 页）

- **目的与问题**　逐问回收研究结论，回答正式交付提供了什么。
- **公式与实证**　引用前文定义。取证内容为 每问选一个终稿已复核结果及条件。
- **参考与图表**　沿用相应章节已核验文献。图表安排 回引 F11，无新图。
- **正式来源**　`handoff/final/paper/FINAL_RESULTS_TABLE.csv`。V2.2 正式列及 source_and_disclosure。
- **主张边界**　可写范围为「评分、枚举与约束验证按任务陈述」。禁用表述为「新增测量数字或升级证据」。

#### 9.1.2 Scope of practical interpretation（0.3 页）

- **目的与问题**　交代应用和未知，回答下一步要何种独立验证。
- **公式与实证**　无新增公式。取证内容为 13153只有代理排名，缺真实物性。
- **参考与图表**　L01、L06。图表安排 无。
- **正式来源**　`handoff/final/paper/LIMITATIONS.md`。局限条目 1。
- **主张边界**　可写范围为「候选可进入独立物性验证队列」。禁用表述为「真实最优、可工业部署或量子优势」。

### 9.2 Evidence and future verification

#### 9.2.1 Evidence available for review（0.2 页）

- **目的与问题**　给评审可追溯入口，回答附录如何对应正文。
- **公式与实证**　索引和版本记录。取证内容为 公式、数据表、任务记录和源哈希。
- **参考与图表**　沿用项目或平台原始记录。图表安排 附表 A3。
- **正式来源**　`handoff/final/paper/PAPER_EVIDENCE_INDEX.md`。索引与附录输出。
- **主张边界**　可写范围为「可回查已登记的对账数据」。禁用表述为「缺证步骤已经闭合」。

#### 9.2.2 Remaining validation questions（0.1 页）

- **目的与问题**　列以后需回应的学术问题，回答低尾和真机验证还缺什么。
- **公式与实证**　无新增公式。取证内容为 独立真实物性；硬件重复；仍待核的费用字段。
- **参考与图表**　L06、L09、L10。图表安排 无。
- **正式来源**　`handoff/final/paper/LIMITATIONS.md`。局限条目 1–6；研究问题留作未来验证。
- **主张边界**　可写范围为「未来验证作为待办」。禁用表述为「把未来设想写为已完成实验」。

## 前置页、尾部和单独附件

| 材料 | 定稿安排 | 验收 |
| --- | --- | --- |
| Summary Sheet | 1 页，论文物理第一页，最后写。按 Q1、Q2、Q3 交代目标、方法、已证结果和限制。关键词统一 | 摘要数字来自主结果表，明确 03 非独立和硬件可达性；队号与题号核对 |
| Table of Contents | 自动生成，从第 2 页起 | 顺序、英文标题、起页、前置页页眉按规则验收 |
| References | 约 2 页，方括号编号，正文双向核对 | 用户核对学术来源和 AI 工具均对应实际使用，并按内部页预算检查 |
| Appendices | A1 属性与符号、A2 补充编码及明细、A3 复现环境、源代码与哈希 | 主张范围在正文可见，表明补充与历史层级，附录记录软件和代码并单独计页 |
| Control Sheet | 从官方空表另出单页，所有实际报名队员签名后单独提供。当届公告允许电子签名 | 用户核对题号、签名及平台格式 |
| AI 工具使用详情 | 从真实台账导出单独 PDF | 用户核对具体工具、环节、关键互动、采用情况和人工修改 |
