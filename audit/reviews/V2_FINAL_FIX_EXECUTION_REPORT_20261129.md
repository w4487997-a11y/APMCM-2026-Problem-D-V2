# V2.2集中修复执行报告

日期：2026-11-29  
分支：`codex/v22-audit-and-fixes`  
修复前审计结论：**B**（正式路线可用，需局部代码/汇总修复和证据边界更正）  
本报告对应提交：`cabd07e7832b41793e4fbdfeadb7f0a5431cc02f`

## 1. 重新实验需求判断

无需重新训练正式模型、重建QUBO/Ising矩阵、重跑SA、重新提交SPQC或新增统计实验；无需搭建Kaiwu/SPQC环境。唯一数值重算是T-A01：从冻结历史矩阵、合法状态和原始硬件自旋确定性恢复Q3汇总，不调用求解器。

当前系统`python3`没有NumPy，因此未安装新依赖，也未运行原整合生成器。改用仓库内纯标准库独立审计脚本复算8,112个合法状态和10条原始自旋，再对两个逻辑汇总进行字段级重建。完整判断见`V2_EXPERIMENT_RERUN_ASSESSMENT_20261129.md`。

## 2. 已执行任务与关键差异

### T-A01：Q3历史汇总

- 生成代码：`v2_2/run_quantum_and_p0_audit.py`由`int(-energy(...).min())`改为`int((-energy(...)).min())`。
- 修改前代码可由Git提交`803a83274f87c0f8ec50cc45d97819ed68575978`恢复；原文件Git blob为`ab3fb9d379c950841bcfc2ec702ded02c57a7cc1`，SHA-256为`dc8734d95778c07507147c5adfb435a82f6a4af18868173d0fc934d3a14aab3f`。
- 两个逻辑汇总已更正：`handoff/final/quantum/q3_primary_spqc_summary.json`；`experiments/final_integration/Q23_DEPENDENCY_AUDIT.json`及其handoff副本。
- 历史基线合法最优由错误记录`-14302`恢复为`-14310`；原始硬件最低能量保持`-14306`且样本非法（U独热计数0、B计数1）；10条历史硬件样本仍全部非法。
- 未修改原矩阵、NPZ/NPY、SPQC回执，也未运行SA/SPQC。

### T-B01：Top-1辅助评价撤回

- 原`0.9896 -> 0.7584 (-23.4%)`不再作为严格嵌套改善证据；标记为`INVALID_FOR_STRICT_NESTED_CLAIMS`。
- 原CSV/JSON数值保留为历史记录；未伪造替代成绩，未修改正式Q1权重及Q2/Q3预测。
- 生成器、manifest、验收说明、模型规格、结果表、论文交接、证据索引和主张登记已同步。

### T-B02：Q3补充实验定位

- `prelocked_L3_phys`：更名义为观察Pool-08后的事后固定阈值敏感性实验。
- `prelocked_L3_devq`：明确阈值来自02+03训练内预测，不是OOF预锁定。
- `blind12_independent_gap8`：明确仅矩阵/掩码隔离，使用`pool12.scaled`定位零成本态，属于oracle-informed，不能称独立盲发现。
- 三者统一标为本地Kaiwu SA/8-bit预检，非SPQC。数值`698/3814`、`1070/3840`、Top-25 `0.84`和Top-100 Spearman `0.9308204`未改变。

### T-C01：局限性、数据与溯源

- 统一披露BaAlFO2严重假阳性、低尾Conformal覆盖下降、07/08训练重叠、04反向A/B相关性、隐藏标签未知、`V=0` 19条与严格不等式15条的差异。
- 统一披露Q2/Q3粗粒度及oracle-informed整数化、最优保持不等于整体排序保持、gap16一次任务共享10条样本、同一sample 0命中、单任务扣费未核实。
- 元素属性路径改为仓库相对路径；P07/P09锁定列与`element_provenance.json`一致；P05/P07付费墙边界继续保留。
- 复现文档删除对历史个人Windows绝对路径的运行依赖。

### T-B03：04平台格式

`audit/submission_format_check.md`已更新为队长人工核对清单。平台文件名、表头、字段顺序、上传入口、回执及最终状态仍为`UNVERIFIED`；未登录平台，未生成猜测性提交视图。

## 3. 问题登记表状态

20项历史问题全部保留，优先级与分类总数不变：P0/P1/P2=`0/8/12`；Confirmed Error/Potential Risk/Evidence Missing/No Action Required=`5/9/3/3`。

当前处理状态：

| 状态 | 数量 |
|---|---:|
| Fixed | 2 |
| Resolved - claim withdrawn | 1 |
| Resolved - reclassified | 2 |
| Document | 8 |
| Accepted limitation | 2 |
| Closed | 3 |
| No Action Required | 1 |
| UNVERIFIED - team leader action | 1 |

按20项问题的最终类别为A/B/C/D=`1/6/9/4`；按集中任务包为A/B/C/D=`1/3/1/1`，共6个任务包，其中B03只完成了内部检查与人工清单，外部平台核验仍待队长。

## 4. 定向验证结果

- `verify_q3_summary_correction.py`：PASS；三个存储位置均为合法最优`-14310`、非法样本最低`-14306`、历史合法率`0/10`。
- `verify_q3_energy_consistency.py`：PASS；基线矩阵SHA `3cfd...bed8e`，gap16 SHA `5835...3099`、合法最优`-17796`。
- Q1模型/特征、Q2模型/求解、最终数据合规三个独立脚本均退出码0。
- `verify_v22_fix_acceptance.py`：PASS；20个唯一Issue ID、历史分类计数、撤回标记、补充实验标签、相对溯源路径及`OUTPUT_HASHES.json`全部一致。
- 受保护文件修改前后哈希完全相同：Q1/Q23权重、Q1/Q2/Q3正式预测、历史基线矩阵、原始SPQC自旋和gap16矩阵均未变化。

关键保护哈希包括：Q1模型`0d9fdcbf...b0a3c7`、Q23模型`c7c64f16...59c60`、历史矩阵`3cfd67dc...bed8e`、历史原始自旋`c20abd8e...58c5c`、gap16矩阵`5835ea66...3099`。

## 5. 修改范围

修改集中在三类：

1. 三个生成/元数据源文件：`run_quantum_and_p0_audit.py`、`run_q3_prelocked_and_blind12.py`、`build_final_handoff.py`；
2. 两个逻辑Q3汇总及其handoff副本、补充实验标签/边界表和最终hash清单；
3. 最终handoff、论文证据边界、溯源/复现说明、人工提交清单和审计报告/登记表。

没有修改模型代码、模型权重、元素属性CSV、正式预测、QUBO/Ising矩阵、NPZ/NPY或原始硬件样本。

## 6. 未解决与人工事项

- `DATA-M001`：队长登录官方平台确认04提交schema并保存回执；这是唯一未关闭的交付门槛。
- `Q1-M001`：P05/P07原始论文付费墙限制作为已接受局限保留。
- `HW-M001`：早期3项硬件task ID/device及精确单任务扣费缺证，继续标记NULL/UNVERIFIED；不需要因此新建SPQC任务。

## 7. 冻结建议

V2.2正式模型、预测、矩阵和实验记录可以冻结并进入论文写作。论文必须使用本次更正后的汇总与证据边界，不得恢复已撤回的严格嵌套改善或独立盲发现表述。发布/平台提交层面的最终封板仍以队长完成04平台人工核验为条件。
