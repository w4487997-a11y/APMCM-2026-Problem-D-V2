# V2.2 科学学习摘要

这是写作取证笔记，基于实查的 `main=f22a4651e8bb14dabac2650883e857767a0ec34a`。从静态 Git 快照读取得到 `handoff/final/OUTPUT_HASHES.json` 所列 **47/47** 个文件 SHA-256 一致。V2.2 正式结果从 `handoff/final/` 进入，其他日志用于交叉复核、追溯来源与识别历史状态。全文仓库路径均相对 V2 根目录。 [固定交付目录](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/f22a4651e8bb14dabac2650883e857767a0ec34a/handoff/final)

## P0 证据确认的阅读顺序和完成检查

科学初学已完成。下表用于定位当前小节及未决事项所需的证据，按需要查阅。

| 顺序 | 应读材料 | 读完核对 |
| --- | --- | --- |
| 1 项目治理 | `AGENTS.md`、`README.md`、`PROJECT_STATUS.md`、`DECISIONS.md`、`EXPERIMENT_LOG.md`、`DATA_CONTRACT.md`、`V2_2_FINAL_INTEGRATION_ACCEPTANCE.md` | 主线版本、提交边界、旧日志与 AI 使用情况 |
| 2 正式入口 | `handoff/final/README.md`、`FINAL_ACCEPTANCE.md`、`FINAL_MODEL_SPECIFICATION.md`、`FINAL_MANIFEST.json`、`OUTPUT_HASHES.json`（均在正式交付目录） | 两套正式训练范围、备选、七份预测和 47 项交付哈希 |
| 3 论文依据 | 正式交付 `paper/` 下的 `FINAL_PAPER_HANDOFF.md`、`FINAL_RESULTS_TABLE.csv`、`MATHEMATICAL_FORMULAS.md`、`SCIENTIFIC_CLAIMS_REGISTER.md`、`PAPER_EVIDENCE_INDEX.md`、`LIMITATIONS.md` | 模型公式、单位、正式表、允许与撤回的主张 |
| 4 机器证据 | 正式交付的 `evaluation/pool_truth_boundary.csv`、`quantum/spqc_hardware_ledger.csv`、`quantum/timing_and_cost_breakdown.csv`、`reproducibility/ENVIRONMENT.md` | 池标签边界、任务账本、硬件计时和环境 |
| 5 争议与细节 | `audit/reviews/V2_FINAL_ISSUE_REGISTER_20261129.csv`、正式交付的 `evaluation/p0_conflict_reconciliation.csv`、`evaluation/formal_model_selection_evidence.json`、`evaluation/shortlist_03_and_pools_check.json`、`uncertainty/conformal_02_validation.json`、`uncertainty/independent_conformal_audit.json`、`quantum/q2_summary.json`、`quantum/q3_primary_spqc_summary.json` | 用键和表行解决措辞或数值冲突，按证据索引追到只读原档案 |
| 6 写作资产 | `writing_assets/README.md`、学习报告、执行书、样例笔记、绘图指南、PPT、LaTeX 示例、AI 指南和复核表 | 确定布局、引用记录和复核清单。用户负责终审，Codex 辅助核查 |

## 目标函数与 Q1

- 四物性输入为形成能、带隙、VBM 与 CBM，源字段单位为 eV。用 0.5 eV 归一化，`H(d)=[max(0,d)/0.5]²`，五项偏差分别为 `e_form−0.21`、`1.4−gap`、`gap−3.1`、`5.73−VBM`、`CBM−4.50`。全库官方汇总为 19 条 V=0、15 条满足严格不等式。真实带隙按有符号 g 求值。零带隙罚 7.84，负带隙真值的罚更大。V、V̂、V 的 MAE 与区间宽度均无量纲。依据 `handoff/final/paper/MATHEMATICAL_FORMULAS.md`。
- `PlanC_C5__bag5` 使用 74 名义特征（69 个不同取值列），包括有序组成编码、元素属性、化学计量和 17 维价电子特征。五个种子 42、1729、31415、2026、777，`max_features=0.85`。七头为正带隙分类、形成能回归、正带隙回归和两种物理体制下各自 VBM/CBM 回归。先对头预测集成，再用正带隙概率混合带边和带隙罚，以正式公式组装 V̂。成员 V̂ 的离散度用于风险。B2 为 3 维序数组成、单种子零外部属性备选。58 维版本为受控对照，主模型及其下游矩阵链保持冻结。
- Q1 的 02-only 权重对 04 推理。Q23 权重以同架构在 02+03 拟合，供四个候选池使用。`FINAL_MANIFEST.json` 锁定两个权重、B2、输入及输出；元素来源、版本、取值语义与 P05/P07 原文限制按 `provenance/` 逐项披露。
- 02 的三套按有序 (A,B) 分组五折（42/1729/31415）验收，ALL_02 的 MAE 2.1980、RMSE 4.3492、Spearman 0.9526、Low-V MAE 3.7009、Scr 0.4400。Low-V 为真实 V<5，Scr 以 Top-25 和 Top-50 重合率等权汇总（0.36 与 0.52）。Top-K 重合、命中、真实达标召回各自保持定义。03 的历史 MAE 2.0724、Low-V MAE 3.2794、Scr 0.6600、R² 0.8512，03 参与过选型。对照图分开表示。字段见 `evaluation/formal_model_selection_evidence.json` 与 `paper/FINAL_RESULTS_TABLE.csv`。
- 02 OOF 为经验风险诊断。成员标准差 `σ₅`、尺度下界 0.05、经验分位 12.556834 构造诊断区间，下界截到零。独立 Split Conformal 使用组隔离 fit/cal/eval，保留划分的样本、覆盖和区间宽度。总体与真低尾覆盖依次是 OOF **89.99%/81.23%**、独立 02 **90.13%/85.66%**、独立 02+03 **89.75%/80.70%**。OOF 无独立校准保证。独立对照也只报告给定组隔离划分的实测结果，90% 为目标。UCB/q80 伴随排序只作复核参照。
- 历史 03 的 ID 1449（正式索引拼写 BaAlFO2，旧日志有 BaAlO2F 写法）预测约 0.01406、真实 V=46.24。正式分数不改。全局 OOF 拟合与 shortlist 构造曾引入外折信息，撤回相关严格嵌套 Top-1/5/50 与 UCB/q80 验证主张，原表标 `INVALID_FOR_STRICT_NESTED_CLAIMS`。保留失效机制和真实失败案例，摘要和图表不采用撤回的收益数字。

## 数据角色与真值

| 池 | 行数 | 在研究中的角色及真值约束 |
| --- | ---: | --- |
| 02 | 11,256 | Q1 拟合与组内验证，Q23 拟合 |
| 03 | 3,969 | Q1 选模相关历史对照，加入 Q23 训练 |
| 04 | 3,703 | Q1 只预测。与 02+03 精确重合 0，反向 (B,A,X) 相关组成 2,989/3,703，无公开真值 |
| 07 | 2,704 | Q2 完整 NO2 候选。2,175 与 02+03 精确重合（02 1,608，03 567），529 未知 |
| 11 | 529 | Q2 盲池，07 与 04 的对应子集。精确重合 0，无公开真值 |
| 08 | 8,112 | Q3 完整 O3、NO2、FO2 候选。6,525 与 02+03 精确重合（02 4,824，03 1,701），1,587 未知 |
| 12 | 1,587 | Q3 盲池，08 与 04 的对应子集。精确重合 0，无公开真值 |

以有序 (A,B,X) 对账并保留 A=B。反向关联构成泛化风险，和逐行真值泄漏分别呈现。07/08 的冻结预测表给出模型值，部分组成可与训练标签对账。ID、行号、池身份用于核对而非模型输入。13153 LaTiO2N 在五个候选／预测池均为冻结代理首选，04 V̂ 约 0.009173，07/08/11/12 约 0.009086（Q23 精确记录 0.009086168073952993）。13153 无公开标签，需 DFT、实验或授权官方结果验证。依据 `handoff/final/evaluation/pool_truth_boundary.csv` 和 `shortlist_03_and_pools_check.json`。

## Q2、Q3、映射与硬件

- Q2 固定 NO2，A、B 各 52 位，多于盲池的格由掩码剔除。浮点合法代价用池内 min–max，常值域为 0，非法格为 2。两组独热惩罚各为 2，存储上三角 Q 且 offset=4，跨组项只计一次；用归档逐一核验 2,704 / 529 个合法状态。Q2 为 104 变量、105 自旋，参考位索引 104（0 基）。Q2 浮点 SDK 回算核对 `E_Q=E_I+bias+offset`，换到整数方案按其证书尺度。正式整数目标只支持约束满足和代理最优保持。证据来自 `handoff/final/quantum/q2_summary.json`、`handoff/final/evaluation/q23_dependency_audit.json`，再下钻 `experiments/q2/pool_07/`、`pool_11/` 的 mapping 与 energy audit。
- Q3 为 156 个 (A,X) 与 52 个 B，一共 208 变量、209 自旋。令 d_U=Σu−1、d_B=Σb−1。主硬件 gap16 的 `E_Q=Σ C_ij u_i b_j + 0.5d_U²+3d_B²−3d_Ud_B−0.5d_U`，C 由 scaled 取 ceil 为二档，已枚举的首选为零档。对称零对角 `E_I=−sᵀJs`，增广参考自旋（索引 208）支持解码。数学放大 ×16，J 范围 [−110,14]，非法能量下界差 16。gap16 的 10 条共享样本整数能量与回执最大差为 0.0。历史 Pool 12 的 SDK 浮点差为 1.0913936421275139×10⁻¹¹，QUBO 回算差为 5.3583804060508555×10⁻¹²，均低于历史浮点容差 10⁻⁸。分清数学尺度、SDK multiplier、bias 与 offset。历史合法最优 −14,310，最低返回 −14,306 为非法，−14,302 不能作最优。Gap16 正式回算 −17,796。107 变量投影和其余替代编码按归档等级披露。
- 补充编码 `prelocked_L3_phys` 源于观察 08 后选定的 0.02 阈值，`prelocked_L3_devq` 用 02+03 训练内预测分位数，`blind12_independent_gap8` 只做矩阵／掩码隔离但使用已知预测最优，归入 oracle-informed 本地 SA。后者 1,070/3,840 合法、2 次命中。L≥5（六档或更多）不可行只限稀疏 Top-50 及特定对称零偏置有符号 int8 参数域，L=4 对应五档。SDK dtype 成功与系数落在 int8 范围各自核对。
- 本地 SA、SDK 预检、SPQC 真机分开。4 个已归档真机任务中，Q2 的 07、11 各 1/10 合法且命中；早期 Q3 08 是 0/10 合法。前三项的平台设备型号及平台 ID 缺证。gap16 确认为 SPQC-550，一批 10 条样本，08 掩码 7/10 合法、12 掩码 4/10 合法，均由同一 `sample_index=0` 命中。V2.2 整合阶段无新增真机提交。Q2 07 direct_int8 本地 SA 合法分母为返回去重数 3,516（410/3,516），名义预算 3,840。
- 四层误差由代理、映射、量化、采样分别解释。代理层使用有标签评估和低尾风险，映射层读整数与浮点残差，量化层看秩、并列和最优保持，采样层用合法率、已知最优命中及原代理分差。量纲及样本不同，分别展示。成本分别记录构建与解码、本地 SA、平台壁钟、SDK 轮询、设备演化。gap16 证据为 9.464 ms 单次演化、28 s 平台、36 s SDK，余额 159→155 为观察，单任务扣费和货币成本待核。此类证据只能表明已知代理最优在归档条件下可达。

## 冲突处理与工程范围

- 个别旧摘要将 MAE 差值、风险区间宽度或 0.02 阈值描述为 eV 或 eV/atom。公式与正式结果表为无量纲 V。模型主线采用 `MATHEMATICAL_FORMULAS.md` 与 `SCIENTIFIC_CLAIMS_REGISTER.md`，旧字段和原资料保留供核对。
- `README.md`、`PROJECT_STATUS.md` 和部分验收表仍带 PR #1 合并前说明。实际 main 已含 PR #1 和 #2，历史标签 `v2.2.0` 仍固定于旧发布点。用实查 HEAD 及 `FINAL_MANIFEST.json` 定位目标版本。
- 既有 Windows 记录为固定 `a08a295`、6/6 表、20,338 个预测值严格一致，26/26 资产哈希不变。macOS 兼容对照有 19 处严格非零差异，最大约 1.42×10⁻¹⁴。出处为 `audit/reviews/V2_2_PR1_FINAL_REMEDIATION_REPORT_20261129.md` 的 Windows 复验段。当前取证只核对既有档案与哈希。
- 官方 04 专用文件名、表头、字段顺序、允许的附加列和实际回执保持 `UNVERIFIED`。用户依 `audit/submission_format_check.md` 核对并确认平台要求与实际回执，Codex 辅助查清单、追溯冻结十列源文件。
