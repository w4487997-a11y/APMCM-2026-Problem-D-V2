# V2.2 论文前科学口径专项勘误

2026-11-29，北京时间。远程 `main` 已在用户给出的 `f22a4651e8bb14dabac2650883e857767a0ec34a` 后新增正式写作计划。本分支从实际最新主干 `678a817ba78cbcbd2d3f8a987eba37315e865d05` 创建。现有 P1 工作区中的未跟踪就绪材料仅用于对照。

## 1. 真值带隙罚与代理零分支

题面第 3 页表 2 把带隙上下偏差定义为 `1.4−g` 和 `g−3.1`，分别施加尺度为 0.5 eV 的平方铰链后求和。对真实带隙使用原始有符号数值。$g=0$ 时带隙项为 7.84；$g<0$ 时下限罚随负值幅度增加，例如 $g=-0.5$ eV 得 14.44。结果均为无量纲。[官方题面](../../2026%20APMCM%20Problem%20D/2026%20APMCM%20Problem%20D.pdf) · [公开数据说明](../../2026%20APMCM%20Problem%20D/date/README_数据集说明.md)

| 公开带标签数据 | 负带隙 | 零带隙 | 正带隙 | 最小带隙 |
|---|---:|---:|---:|---:|
| 02 · 11,256 行 | 0 | 10,824 | 432 | 0 eV |
| 03 · 3,969 行 | 0 | 3,828 | 141 | 0 eV |

原始 CSV 读取时校验公开哈希与字段。`xy` 将 `gap` 直接转为数值并调用 `violation_degree`，独立 Decimal 实现也直接使用有符号输入。`04/07/08/11/12` 仅有组成字段，无法观察其真实带隙。[读取及标签路径](../../q1/experiments.py#L29) · [真值公式](../../q1/violation.py#L10) · [独立对账](../baseline_check.py#L30)

C5、B2 在 02 拟合；Q23 在 02+03 源标签上拟合。正带隙分类走 `gap > 0`，其补集在这些数据中全为真实零值。组装时的 `max(0, g_hat_pos)` 是对正带隙条件回归头的非负域投影。`(1−p) × 7.84` 对应模型的零带隙分支。Q1 和 Q23 按冻结模型、组成字段和同一组装路径得到 `V_hat`，正式矩阵继续取已冻结的 Q23 点预测。[拟合与推理](../../q1_v2/v2_08_pipeline.py#L274) · [组装](../../q1_v2/opt_harness.py#L142) · [Q1 导出](../../q1_v2/delivery_v2.py#L63) · [Q23 拟合与导出](../../q1_v2/q23_staging.py#L350) · [Q23 发布](../../q1_v2/publish_v2.py#L170)

**根因及处理。** 旧公式把代理零分支的 7.84 写成了真值 `g≤0` 的罚。现已恢复题面公式并分开解释代理投影。公开带标签数据中无负带隙，真值计算与生产预测路径无需改动。未来若正式标签加入负值，须另评估分类补集和带边头分组的适用性。

## 2. OOF 与独立校准

**根因。** 历史文字把对其他 OOF 折残差取线性 90 分位的诊断称为独立 Split Conformal 保证。残差来自不同拟合模型；其中一些模型的训练可包含当前评估折。因此该结果只报告经验覆盖和宽度。`12.556834` 是三个划分各五折诊断分位的均值，用于无标签池的冻结辅助区间，而单折经验覆盖使用各自的分位。`9.31` 为总体未截断平均宽度，无量纲。04 CSV 的既有 `CALIBRATED_02_OOF_NORM_SPLIT_CONFORMAL` 仅作旧范围标识，清单已注明含义。[OOF 实现](../../v2_2/run_model_and_uncertainty_audit.py#L99) · [OOF 结果](../../handoff/final/uncertainty/conformal_02_validation.json)

| 评估 | 总体经验覆盖 | 真低尾 `V_true<5` |
|---|---:|---:|
| 02 OOF · 三套五折 | 89.99% | 81.23% |
| 独立 02 · 三个组隔离划分 | 90.13% | 85.66% |
| 独立 02+03 · 组隔离划分 | 89.75% | 80.70% |

独立实验用同一拟合模型分别预测校准和评估组。已核对各组的有序 `(A,B)` 键无交集。02 三次各有 `6762/2247/2247` 条 fit/cal/eval，02+03 为 `9135/3045/3045`。组隔离不足以证明组内逐行可交换性。90% 是目标线，低尾、单材料与无标签池均无覆盖保证。[独立实验实现](../../v2_2/run_nested_top1_and_conformal.py#L342) · [归档指标](../../handoff/final/uncertainty/independent_conformal_audit.json)

**数值口径及未解决项。** 归档调用 `np.quantile(scores, ceil((n+1)*0.90)/n, method="higher")`，以零基 `ceil((n−1)q)` 取值。校准样本量 2,247 及 3,045 对应名义一基秩 2,024、2,742，归档实际取 2,025、2,743。名义秩可能给出相同或更低的分位，实测覆盖影响未核定。已更正「精确名义秩」注释并保留归档算法和数值。若未来采用名义秩或主张组级覆盖保证，需要另行批准针对性方法验证，影响范围为该补充实验的覆盖与区间宽度。正式 `V_hat`、四池排序和矩阵不依赖此对照。[分位规则及限制](../../handoff/final/uncertainty/independent_conformal_audit.json#L2)

## 3. 历史 Pool 12 与 gap16 的残差

**根因。** 旧 P0-04 把 SDK 残差写成 QUBO 回算差，公式又将数值放进 gap16 一节。历史 Pool 12 的 1,587 行 `ising_equivalence.csv` 与 `check_kaiwu` 的两个比较式对账一致。

| 记录 | 比较对象 | 最大绝对差 |
|---|---|---:|
| 历史 Pool 12 浮点 `maximum_sdk_residual` | SDK 哈密顿量与直接 $-s^\top Js$ | `1.0913936421275139e-11` |
| 历史 Pool 12 浮点 `maximum_qubo_residual` | 原 QUBO 能量与 Ising 加回 bias、offset 的回算 | `5.3583804060508555e-12` |
| gap16 `max_reported_energy_diff` | 同批 10 条 SPQC 自旋的整数回算能量与报告能量 | `0.0` |

历史 Pool 12 的 `ising_float.npz` SHA-256 为 `54146951333c036758018c663c447acadcbe48604b914ea5465d862670561e51`，其浮点容差为 `1e-8`。gap16 的 08/12 共用另一份整数矩阵，SHA-256 为 `5835ea660d4eaa6c0a109d92d3d62a5fba36a567281ae5a4e346b60155573099`，合法最优为 `-17796`。将数学放大倍数、SDK 检查 multiplier、dtype、术语和容差分别报告。原矩阵、日志、证书、SPQC 样本及回执全部保留。[历史映射](../../experiments/q3/pool_12/ising_mapping.json) · [原计算记录](../../experiments/q3/pool_12/ising_equivalence.csv) · [原比较实现](../../q2/precision.py#L37) · [gap16 证据索引](../../handoff/final/paper/PAPER_EVIDENCE_INDEX.md)

## 修复位置

| 范围 | 文件与行号 |
|---|---|
| 真值、代理路径、覆盖与能量公式 | `handoff/final/paper/MATHEMATICAL_FORMULAS.md:17–70` |
| 覆盖标签和算法说明 | `v2_2/run_model_and_uncertainty_audit.py:100,116,377,404,551`、`v2_2/run_nested_top1_and_conformal.py:343,364,448`、`v2_2/build_final_handoff.py:140,257` |
| OOF 和独立对照 JSON | `handoff/final/uncertainty/conformal_02_validation.json:220`、`independent_conformal_audit.json:2`，两份 `formal_model_selection_evidence.json:688`，`handoff/final/FINAL_MANIFEST.json:26–28` |
| P0-03、04 与派生表 | `v2_2/run_quantum_and_p0_audit.py:328–351`。P0 对账的正式表与派生镜像各第 4–5 行，最终对比的三份镜像各第 7 行。 |
| 正式表述、索引、历史勘误 | `FINAL_MODEL_SPECIFICATION.md:27–32`、`FINAL_PAPER_HANDOFF.md:21,29`、`LIMITATIONS.md:4`、`PAPER_EVIDENCE_INDEX.md:11–13`、`SCIENTIFIC_CLAIMS_REGISTER.md:9,11`。V2.1 历史风险报告第 3 行附勘误，旧段落原样保留。 |
| 写作及图表计划 | `paper_v2/notes/INITIAL_CHAPTER_OUTLINE.md:73,169–170,263–265`、`INITIAL_FIGURE_PLAN.md:15,18`、`SCIENCE_LEARNING_SUMMARY.md:20,24,44`、`CHAPTER_EVIDENCE_MAP.csv:8,24,45`、`INITIAL_EVIDENCE_MAPPING.csv:7,17,27`。F05 和 F08 尚无成图，本次校正出图口径与证据指针。 |
| 状态、决策和日志 | `PROJECT_STATUS.md:3,12,19`、`DECISIONS.md:34–37`、`EXPERIMENT_LOG.md:131–134` |

## 验收及冻结保护

- [新增定向回归](../../tests/test_pre_paper_scientific_scope.py)为 3 项，覆盖有符号真值和代理域、OOF 与独立分位、历史及 gap16 残差归属。修复前各复现相应旧问题，修复后全部通过。相关套件为 34 项通过、43 个子用例通过。唯一排除项会调用冻结模型重放，已有 Windows 零误差证据和资产 SHA-256 供复核。
- 定向复现命令为 `python -B -m unittest discover -s tests -p test_pre_paper_scientific_scope.py -v`。正式 `python -B audit/reviews/scripts/verify_v22_fix_acceptance.py` 退出 0，正式证据门禁通过。
- 对照最新主干逐文件核验 779 项 SHA-256。范围为 11 项官方附件、34 项冻结 V2 和 Q1 交接、24 项正式预测/量子/来源及冻结诊断 CSV、652 项实验归档、50 项模型与求解源码、8 项 Windows 复验证据。结果全部一致。数值 JSON 的唯一差异为说明元数据。当前 `FINAL_MANIFEST.json` 的输入、模型、预测及量子引用不变。
- `OUTPUT_HASHES.json` 的 47 项中，13 项文档与派生证据元数据更新摘要，34 项原摘要保留。原始历史文件及勘误前的派生说明可由基线 Git 对象复查。原有 Top-K 撤回与 Q3 实验等级维持原判。
- 校验采用读取、合成罚值单测和归档数值对账，未训练、预测、构建矩阵、运行 SA 或提交 SPQC。

## Git 溯源

工作分支为 `codex/v2-prepaper-scientific-fixes`，实现提交为 `bfc9b80497094aa0cbfdcd1ade2f743ef6b3d378`。独立 PR 以 `main` 为目标。[PR #3](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/pull/3)
