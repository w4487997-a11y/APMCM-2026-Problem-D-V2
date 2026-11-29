# V2.2 PR #1 独立终审整改与工程封版

执行日期为 2026-11-29（北京时间）。起始 HEAD 为 `74adde4f79b3a5fdd23f981cb7173863efd0e45a`，原始 main 基线为 `803a83274f87c0f8ec50cc45d97819ed68575978`。同日补充固定提交的 Windows 独立复验证据。

## 封版判断

| 维度 | 结果 | 依据 |
|---|---|---|
| 技术工程 | PASS（参考环境） | 47 项正式交付哈希和冻结保护通过。Windows 锁定环境六表逐项严格零误差，原环境重放阻塞已关闭。macOS 严格对照仍为 FAIL。 |
| 科学证据链 | PASS | 正式入口、派生表、账本及检查点一致。正向门禁和指定负向检查均达到预期。 |
| 论文交付准备 | CONDITIONAL PASS | 可引用冻结结果及有环境限定的 Windows 复验。保留 macOS 对照、原始 16 项清单缺证及已有科学证据边界。 |
| 官方 04 | UNVERIFIED | DATA-M001 的 12 项平台清单由队长确认。 |
| PR #1 复审建议 | APPROVE | Windows 严格重放阻塞已关闭，审批前诊断路径和英文声明回归通过。由队友审核证据并作出正式 GitHub 审批，由队长决定合并和发布。 |

## AC-01 至 AC-06

| 编号 | 状态 | 实际整改 |
|---|---|---|
| AC-01 | 已整改 | 项目状态、公式及其余正式入口统一撤回 Top-1、Top-5、Top-50 与 UCB/q80 的严格嵌套评价主张。历史 CSV/JSON 保留，03 风险排序属非独立回顾，正式排序采用冻结 V_hat。正式表将三种 Q3 补充方案分别列为事后阈值、训练内分位数和 oracle-informed 掩码隔离本地 SA。M10/M12 标明早期任务设备和平台 ID 缺证及 0/10 对 7/10 的场景边界。M11 与账本标明 gap16 共享批次和同一命中。 |
| AC-02 | 已整改 | 用实际归档检查点替换错名。正式账本及实验镜像含仓库相对路径与 SHA-256，索引链接到归档检查点和平台回执。门禁验证四条账本的路径和摘要，另锁定 gap16 摘要。 |
| AC-03 | 已整改 | 生成器从历史源恢复 Bundle 记录和相对化的溯源 JSON，正式预测与元素表原位核验。锁定表、P07/P09、P05/P07 文献获取边界及历史源 JSON 保留。两次派生重建字节一致。 |
| AC-04 | 已整改 | 门禁覆盖正式 Markdown 的独立陈述与表格单元、项目状态、M06/M10/M11/M12、正式结果表、硬件账本及镜像、Manifest、元素溯源与实有目录清单。N01–N07、缺失链接、非法哈希均被对应检查拦截。 |
| AC-05 | 已整改并记录遗留边界 | 文档分离冻结只读验收、派生生成和历史研究复现。正式重放显式使用仓内锁表，历史兄弟仓库和历史 V2.1 路径限制仍存在。固定发布标签、待合并修订与未来发布分别表述。 |
| AC-06 | 已整改 | 官方 PDF 第 2 页与数据说明均将形成能、带隙及带边原字段标为 eV。各项按同一数值尺度 0.5 eV 归一化，罚值、违约度、违约度 MAE 与区间宽度无量纲。五项公式和零带隙罚 7.84 保留。Conformal 报告指定组隔离划分下的实测覆盖，低尾无 90% 条件保证。交接明确代理最优、外部元素来源及 AI 披露。 |

### 硬件与关键数值

实际 gap16 检查点为 `experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/pool_08/spqc_hardware/checkpoints/apmcm_q3_gap16_b6_a27dc0e5e57d4182b7eb388d147a85cd_results.pkl`，SHA-256 为 `706b2f9ba5c4d1af375ffbedff087cfbc0111e8d910ee1f103f616b06dd10a85`。所在任务目录的 `cloud_task.json` 记录任务 `84480e66fc1a4e279ee0c4127e45d9a6` 和 SPQC-550。验证仅读取检查点字节计算摘要。

Q2 07/11 合法最优为 −10510/−11238。Q3 gap4 合法最优 −14310，硬件最低 −14306 且非法，合法率 0/10。旧汇总的 −14302 是错误的最优记录，同时也是该矩阵实际存在的非最优合法档。gap16 合法最优 −17796，08 与 12 分别 7/10、4/10 合法，共用一批 10 条样本和同一命中 `sample_index=0`。Q23 代理预测最优为 ID 13153 LaTiO2N，V_hat 为 0.009086168073952993，真实物性待验证。

gap16 单次演化 9.464 ms，平台墙钟 28 s，SDK 观察 36 s，单任务扣费 UNVERIFIED。前三项任务的设备型号和平台 ID 仍缺证。

## 独立复现

- Bundle verify 和 list-heads 退出 0。文件 SHA-256 为 `da4cff8f1a69c2f326943da1bc28fcbe35e79b661b39996580a7afd8edd73265`。用 `git clone -b v2 handoff/v2/v2_source.bundle <独立目录>` 恢复 `5e07a00b998cd9298fcbbe957b4b05ce30b8993e refs/heads/v2`，恢复 tree 为 `f808ca6b6d5fcd2931c76ffab11c86971a761007`，工作区干净。
- 独立副本运行 `python3 -B -m v2_2.generate_ledgers` 与 `python3 -B -m v2_2.build_final_handoff`，均退出 0。仅调用数据和回执读取、CSV/JSON 派生与摘要校验。输出包括 7 个池、4 项硬件任务、13 行耗时、10 行比较及 47 项正式交付。二次运行前后 Git 二进制 diff 摘要相同。生成后 Bundle、元素溯源、正式结果表、硬件账本及哈希门禁通过。两份账本与结果表镜像逐字节相同。
- 47/47 正式交付存在、可读、SHA-256 匹配实有目录，无漏列。清单本身不参与自散列。7 份预测与冻结 V2 副本字节相同，未新增生成时间或依赖当前提交 SHA 的字段。

## 门禁注入与实测脚本

每例在独立副本执行同一命令 `python3 -B audit/reviews/scripts/verify_v22_fix_acceptance.py`，每次退出后按原始字节恢复注入文件及清单。有正式清单记录的语义注入同步更新该文件散列。原样正向 P01 退出 0。

| 编号 | 注入文件与实际内容 | 更新哈希 | 退出 | 触发检查 | 恢复 |
|---|---|---|---:|---|---|
| N01 | `PROJECT_STATUS.md` 追加“严格嵌套交叉验证使 Top-1 改善 23.4%” | 无清单项 | 1 | Top-1/Top-K withdrawn claim | 已按字节恢复 |
| N02 | `handoff/final/FINAL_ACCEPTANCE.md` 保留 INVALID，在同一句加入“但实验确实证明严格嵌套 Top-1 改善 23.4%” | 是 | 1 | Top-1/Top-K withdrawn claim | 已按字节恢复 |
| N03 | `handoff/final/paper/FINAL_PAPER_HANDOFF.md` 追加“blind12_independent_gap8 是一次独立 SPQC 真机实验” | 是 | 1 | Q3 local SA misclassified as SPQC | 已按字节恢复 |
| N04 | `handoff/final/quantum/spqc_hardware_ledger.csv` gap16 文件名及路径改为 `missing_gap16_results.pkl` | 是 | 1 | checkpoint missing or invalid name | 已按字节恢复 |
| N05.1–3 | `handoff/final/reproducibility/REPRODUCIBILITY.md` 分三次追加 Windows、file URI、macOS 用户目录路径 | 每次均更新 | 1、1、1 | Personal absolute path or file URI | 三次均恢复 |
| N06 | `handoff/final/FINAL_MANIFEST.json` 移除 `source_bundle` | 是 | 1 | FINAL_MANIFEST missing source_bundle | 已按字节恢复 |
| N07 | `handoff/final/FINAL_ACCEPTANCE.md` 追加“gap16 的 Pool 08/12 是两次独立硬件任务” | 是 | 1 | gap16 shared samples reported as independent hardware tasks | 已按字节恢复 |
| LINK | `README.md` 增加指向 `missing-acceptance-evidence.md` 的链接 | 无清单项 | 1 | broken local link | 已按字节恢复 |
| HASH | `handoff/final/README.md` 追加文字并保留旧摘要 | 否 | 1 | formal SHA-256 mismatch | 已按字节恢复 |

下列命令均以 `python3 -B audit/reviews/scripts/<文件名>` 执行，调用链仅核查冻结文件、数学重算或归档样本。

| 文件 | 退出 | 实际结果 |
|---|---:|---|
| `verify_v22_fix_acceptance.py` | 0 | 正式门禁、47 个哈希、20 项历史及 6 项整改 |
| `verify_q3_summary_correction.py` | 0 | 历史 Q3 汇总三个位置一致 |
| `verify_q3_energy_consistency.py` | 0 | 基线及 gap16 能量、样本合法性和共享命中一致 |
| `verify_q1_model_features.py` | 0 | 权重、冻结预测副本、特征与锁表一致 |
| `verify_q2_model_solver.py` | 0 | Q2 两池最低能量、样本与代理候选一致 |
| `verify_final_data_compliance.py` | 0 | 原始数据、04 顺序、3,703 行及冻结预测一致 |

### 正式终检与单测

在 macOS arm64 独立副本，以 Python 3.12.14、NumPy 2.2.6、SciPy 1.15.3、scikit-learn 1.7.2、joblib 1.5.2 单线程执行 `python -B -m v2_2.final_acceptance --report <临时 JSON>`。原先的 macOS 14 构建 SciPy 轮包在本机加载失败，测试使用同版本 macOS 12 arm64 轮包临时覆盖，无项目依赖改动。

正式终检退出 1。47 项哈希与文件卫生通过。历史工作树保护为 `SKIPPED_NO_PRETASK_BASELINE`，原 Antigravity 基线未提供，仓内冻结保护另按原始 main 的 Git 对象验证。历史 V2 的 C5 严格字符串重放首先在 04 索引 1300 失败。原始 main 的独立副本用相同环境执行同一模块也退出 1，并在同一位置失败。所有新代码仍按零误差判定严格重放。

| 预测表 | 实测不同项 / 行数 | 最大绝对差 |
|---|---:|---:|
| Q1 04 C5 | 3/3703 | 1.0658141036401503e−14 |
| Q1 04 B2 | 11/3703 | 1.4210854715202004e−14 |
| Q2 07 | 0/2704 | 0.0 |
| Q2 11 | 0/529 | 0.0 |
| Q3 08 | 4/8112 | 1.4210854715202004e−14 |
| Q3 12 | 1/1587 | 1.0658141036401503e−14 |

| 单测范围 | PASS | FAIL | SKIPPED | DESELECTED | 子测试 |
|---|---:|---:|---:|---:|---|
| `tests/`、`v2_2/test_final_integration.py`、`experiments/q1_v2/tests/` | 39 | 3 | 0 | 7 | 22 PASS |
| `spqc/test_spqc.py`、`v2_1/test_v2_1.py` | 5 | 1 | 0 | 3 | 无 |
| 合计 | 44 | 4 | 0 | 10 | 22 PASS |

两组以 `python -B -m pytest -q -p no:cacheprovider -rs` 运行并分别退出 1。第一组的三个失败均为零误差重放（正式 V2.2、历史 Q1 V2、历史 V2 交付）。Q2/Q3 归档对账通过，伴有 30 条本机 NumPy matmul 运行警告，样本能量另由标准库脚本复算。第二组的一个失败是 V2.1 历史候选索引的原作者 Windows 绝对路径。第一组临时兄弟目录使用与锁表同 SHA 的元素表，临时 Q3 审计输出随后恢复原对象。

NOT RUN 共 10 项，对应表内 10 个 deselected，不重复计数。6 项会拟合开发数据：`f0_equivalence`、`grouped_platt`、`smear_and_v2_05`、`f0_reproduces`、`b2_runs_without`、`c5_bag5_and_a1`。其余为历史 `staging_qubo_audits`（兄弟 V1 源码路径）、`preflight_offline`（Kaiwu 缺失）、`isolation_paths`（指定 V2.1 历史工作树名）及 `l3_exact_ising_conversion`（构建历史研究矩阵）。未进行训练、预测生成、矩阵重建、SA 或真机提交。

## Windows 独立零误差复验

队友在固定 HEAD `a08a295b9b969f60039b3869b0cf8fd7bd913180`、Windows 10（日志记为 `Windows-10-10.0.26200-SP0`，AMD64）、Python 3.10.11 和锁定依赖下执行只读复验。NumPy 2.2.6、SciPy 1.15.3、scikit-learn 1.7.2、joblib 1.5.2 和 threadpoolctl 3.6.0 与固定提交的环境清单一致。pandas 未安装，推理使用标准库 CSV。

| 冻结预测表 | 行数 | Windows 非零差异 | Windows 最大绝对 / 相对误差 | 此前 macOS 非零差异 |
|---|---:|---:|---:|---:|
| Q1 04 C5 | 3,703 | 0 | 0 / 0 | 3 |
| Q1 04 B2 | 3,703 | 0 | 0 / 0 | 11 |
| Q2 Pool 07 | 2,704 | 0 | 0 / 0 | 0 |
| Q2 Pool 11 | 529 | 0 | 0 / 0 | 0 |
| Q3 Pool 08 | 8,112 | 0 | 0 / 0 | 4 |
| Q3 Pool 12 | 1,587 | 0 | 0 / 0 | 1 |
| **合计** | **20,338** | **0（6/6 PASS）** | **0 / 0** | **19（2/6 PASS）** |

Windows 原始 [Markdown 报告](windows_prediction_replay/windows_replay_report.md)和 [JSON 结果](windows_prediction_replay/windows_replay_result.json)记录六表候选 ID 顺序一致，20,338 个 `V_hat` 值逐项精确相等。按[双验证器交叉记录](windows_prediction_replay/CROSS_CHECK_VS_FIRST_REPLAY.md)，第一次逐表推理并以 `.17g` 序列化进行内存字节比对，第二次对 Q2/Q3 并集推理后按 ID 回填并严格比对 float64。两套验证器均通过 6/6。此次证据包含第二套可执行工具以及首次结果的交叉记录。

此前 macOS arm64 兼容环境的最大绝对误差为 `1.4210854715202004e-14`，原始 main 和当时 PR 在同一环境均为 19 处严格非零差异。[macOS 工程对照](V2_2_PR1_FINAL_ENGINEERING_VERIFICATION_20261129.md)仍为该环境下的 FAIL。Windows PASS 的范围限于记录的运行环境，差异原因未确定。

[资产审计原件](windows_prediction_replay/FROZEN_ASSET_SHA256_AUDIT.json)中的 26 项 SHA-256 在 Windows 运行前后完全一致。归档时逐项与固定 Git 提交及当前工作区对账，26/26 一致。四份证据原件和四个[复验工具](windows_prediction_replay/README.md)均与收到的 `V2_PR1_INDEPENDENT_REPLAY.zip` 成员逐字节一致。原 ZIP SHA-256 为 `67b663ba205dad4f6d07fb9beb0c53f852afee49e37d4a23d50abedbfe74cd2a`。工具说明和依赖锁已核对，本次归档未重复运行推理。

## PR #1 审批前门禁修复

审批前基线为 `0d7a55df0188e09817d0a5b3737e1b5c5a990fc2`。诊断中的仓库相对路径统一以 `.as_posix()` 输出，原有路径门禁条件和诊断类别保持原样。英文声明门禁识别执行频次和硬件任务名词，保留否定判断，并按分句区分已归档硬件任务与本地 SA 的归因。历史 Top-K 撤回状态和 Q3 补充证据等级保持原样。[实现及工程回归记录](V2_2_PR1_FINAL_ENGINEERING_VERIFICATION_20261129.md#审批前增量复查)

| 验收范围 | 实际结果 |
|---|---|
| 原有 `tests/` 与 `v2_2/test_final_integration.py` 的 29 项 | 28 项直接运行通过。1 项含重新推理，本轮复核其七份预测的哈希断言和既有 Windows 6/6 严格重放证据。 |
| 新增回归 | 3 项通过，覆盖 5 个英文负向表述、3 个正向表述、4 条原失败断言的两种路径格式。 |
| 历史注入 | N01–N07（含 N05 三个变体）、LINK、HASH 共 11 个，加 N-EN-01–04，共 15 个负例均按预期退出 1。P01 与正向账本用例通过。 |
| 正式门禁和资产 | 门禁退出 0，47/47 交付哈希通过。8 个 Windows 复验证据与工具文件逐字节一致，26/26 冻结资产 SHA-256 复核一致。 |

本轮为工程回归及文件对账。训练、预测、矩阵构建、SA 和 SPQC 均未执行。

## 变更范围及资产保护

以下记录为前次整改的变更范围。本次 Windows 补证提交仅归档证据与工具并更新验收文档，冻结模型、预测、输入、正式矩阵、SPQC 样本、回执及正式哈希清单均保持原样。

完整 Git tree 对账使用路径、模式、对象类型和 blob。原始 main 929 项，起始 PR 949 项，本轮 950 项。较原始 main 为新增 21、修改 44、删除 0，保持此前 PR 的 54 个变更路径。735 个受保护路径差异为 0，另逐字节比较 114 组原始对象与工作文件的 SHA-256。保护范围包含官方题目、原始输入、权重、元素表、7 份预测、Q2/Q3 矩阵及全部硬件归档、历史 Bundle、核心模型代码和历史实验文件。

本轮修改 32 项，新增本报告 1 项。

- 根目录：`CHANGELOG.md`、`PROJECT_STATUS.md`、`README.md`、`V2_2_FINAL_INTEGRATION_ACCEPTANCE.md`。
- 审计：`audit/reviews/V2_FINAL_ISSUE_REGISTER_20261129.csv`、`audit/reviews/scripts/verify_v22_fix_acceptance.py`。原 20 项记录保留，AC-01–AC-06 单列并链接相关问题。
- `experiments/final_integration/`：`FINAL_MODULE_INTEGRATION_MATRIX.csv`、`POOL_TRUTH_BOUNDARY.csv`、`SPQC_HARDWARE_LEDGER.csv`、`V1_V2_V21_FINAL_COMPARISON.csv`。
- `handoff/final/`：`FINAL_ACCEPTANCE.md`、`FINAL_MANIFEST.json`、`FINAL_MODEL_SPECIFICATION.md`、`OUTPUT_HASHES.json`、`README.md`、`evaluation/{final_module_integration_matrix,pool_truth_boundary,v1_v2_v21_final_comparison}.csv`、`paper/{FINAL_PAPER_HANDOFF,LIMITATIONS,MATHEMATICAL_FORMULAS,PAPER_EVIDENCE_INDEX,SCIENTIFIC_CLAIMS_REGISTER}.md`、`paper/FINAL_RESULTS_TABLE.csv`、`provenance/element_provenance.json`、`quantum/spqc_hardware_ledger.csv`、`reproducibility/REPRODUCIBILITY.md`。
- `v2_2/`：`build_final_handoff.py`、`final_acceptance.py`、`generate_ledgers.py`、`kaiwu_q3_fair_benchmark.py`（模块说明）、`test_final_integration.py`（将无效 Top-1 改善断言改成历史记录与撤回标记核对）。

## 人工事项

- 队长确认 04 平台字段、上传状态和成功回执。现有 12 项清单保持原状，DATA-M001 保持 UNVERIFIED。
- 原始 16 项独立清单仍未提供。保留 16 项重建映射的来源限制。
- 队友复审 Windows 证据和本次增量后，在 PR #1 提交正式审批。合并和发布由队长决定，历史标签 `v2.2.0` 仍指向原始基线。
