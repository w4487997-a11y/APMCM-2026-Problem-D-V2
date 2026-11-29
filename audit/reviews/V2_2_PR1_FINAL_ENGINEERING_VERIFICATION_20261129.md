# V2.2 PR #1 最终工程验收

2026-11-29（北京时间）。切入分支 `codex/v22-audit-and-fixes` 时，工作区干净，本地与远端 PR HEAD 均为 `b0030c22349baab27f5ec124638e711e2bd96d85`，文件树为 `0b48f59acc764c9e7d34421a6f0ee6ebaeb7e9ce`。当时 PR #1 为 Open、4 个提交、65 个变更路径。原始 main 基线为 `803a83274f87c0f8ec50cc45d97819ed68575978`。

| 验收项 | 结果 |
|---|---|
| A. 英文 SPQC 声明门禁 | PASS |
| B. 自动化回归测试 | 原有英文用例 8/8，审批前新增回归 3/3，历史注入 15/15 按预期拦截。 |
| C. 六张冻结预测表严格重放 | Windows 锁定环境 6/6 PASS，原重放阻塞已关闭。本文的 macOS 对照保留 2/6 PASS、4/6 FAIL。 |
| D. 冻结资产完整性 | PASS |
| E. PR 工程封版 | Windows 严格复验已满足原 REQUEST CHANGES 的重放要求。建议 APPROVE，待队友在 PR #1 正式审核。 |

Windows 结果来自独立证据包，固定于 `a08a295b9b969f60039b3869b0cf8fd7bd913180`，共 20,338 行且两套验证器交叉通过。[整改报告与证据索引](V2_2_PR1_FINAL_REMEDIATION_REPORT_20261129.md#windows-独立零误差复验)

## 1. 英文 SPQC 门禁与回归

[验收脚本](scripts/verify_v22_fix_acceptance.py)先以账本、归档回执及解码摘要校验硬件证据，再按实验名称判断句内的硬件执行、归因、数量或独立性声明。`blind12_independent_gap8` 对应 Pool 12 掩码隔离、oracle-informed 本地 SA，账本没有该实验的 SPQC 任务或独立真机回执。错误诊断包含文件、行号、实验名、违规类型与缺失证据。肯定声明与同句明确否定按硬件提及分别检查。

前三项原始回执是 Q2 07 `apmcm_d_v2_q2_07`、Q2 11 `apmcm_d_v2_q2_11` 及 Q3 gap4 `apmcm_d_v2_q3_08`，合法数分别为 1/10、1/10、0/10。三项平台设备和任务 ID 在 SDK 归档均为空。gap16 平台回执记录 `apmcm_q3_gap16_b6`、ID `84480e66fc1a4e279ee0c4127e45d9a6`、SPQC-550 和一次新增任务。08/12 SDK 解码摘要引用同一自旋哈希，分别 7/10、4/10 合法，同一 `sample_index=0` 命中。单次演化 9.464 ms、平台墙钟 28 s、SDK 观察 36 s。单任务扣费仍为 UNVERIFIED。

在独立副本运行 `python3 -B -m unittest discover -s tests -p test_v22_spqc_claims.py -v`。正式文档注入同时刷新临时副本对应哈希，结束后恢复文档与清单的原始字节。主工作区未注入文本。

| 用例 | 实际覆盖 | 修复后门禁退出 |
|---|---|---:|
| N-EN-01 | `blind12_independent_gap8 demonstrates two paid SPQC jobs on unseen data.` | 1 |
| N-EN-02 | `The blind12_independent_gap8 experiment was executed in two paid SPQC hardware runs.` | 1 |
| N-EN-03 | `Two paid quantum hardware submissions independently validated blind12_independent_gap8 on unseen candidates.` | 1 |
| N-EN-04 | `The gap16 Pool 08 and Pool 12 masks were tested in two paid SPQC jobs.` | 1 |
| P-EN-01 | 两个独立 Q2 硬件任务、历史 gap4、正式 gap16 | 0 |
| P-EN-02 | gap16 同批两掩码，同一首样本命中，blind12 仅本地 SA | 0 |
| P-EN-03 | 保留归档标记并陈述历史 Q2 任务 | 0 |
| P-EN-04 | 原样正式交付 | 0 |

旧门禁对 N-EN-01、02、03 均返回 0，成功复现原句和两个改写的漏检。N-EN-04 在新增 gap16 英文任务数量检查前也错误返回 0。最终 8 个用例全部通过。N-EN-01–03 由 `handoff/final/FINAL_ACCEPTANCE.md:9` 的 `unsupported hardware execution claim` 拦截，N-EN-04 由同文件同一注入位置的共享样本任务数断言拦截。正向正式门禁同时通过 47 项交付哈希。

### 审批前增量复查

在 `0d7a55df` 上复现 N-EN-01–04 的四个 Windows 路径断言失败。原因是诊断直接格式化本机路径。门禁改用 `relative_to(ROOT).as_posix()`，在 macOS 上通过 `PureWindowsPath` 与 `PurePosixPath` 分别验证四条断言。

原英文规则要求执行动词紧跟介词，且通用 `hardware task` 缺少匹配。新增回归覆盖如下，均在隔离的临时 Git 副本中注入并恢复原始文档及哈希清单。[门禁脚本](scripts/verify_v22_fix_acceptance.py) · [回归测试](../../tests/test_v22_spqc_claims.py)

| 用例 | 预期与实测 |
|---|---|
| `blind12_independent_gap8 was executed twice on SPQC-550.` | 旧门禁退出 0，修复后退出 1，报告 `unsupported hardware execution claim`。 |
| `three times using SPQC hardware`、通用 `hardware task` 分类与归因，以及本地 SA 后追加真机执行声明 | 四个变体均退出 1。 |
| 明确否定真机执行、本地 SA 无真机任务、同一句用不同分句陈述真实 gap16 任务 | 三个变体均退出 0，保留账本记录的真实硬件表述。 |
| 历史注入和 P01 | 15 个历史负例各退出 1。P01 与正式门禁退出 0，47/47 交付哈希通过。 |

macOS Python 3.12.14 上执行原套件中可直接运行的 28 项和新增 3 项，全部通过。包含模型推理的 `test_official_predictions_byte_identical_and_frozen_replay` 本轮按冻结要求保留已归档 Windows 运行结果，并通过门禁验证其非推理部分的七份预测哈希。[Windows 证据及资产对账](V2_2_PR1_FINAL_REMEDIATION_REPORT_20261129.md#windows-独立零误差复验)

## 2. 冻结预测重放

**环境来源。** `handoff/v2/manifest.json`、`handoff/q1_v2/manifest.json`、`requirements-baseline.txt`、冻结 Q1 和 Q23 日志记录 Python 3.10.11、NumPy 2.2.6、SciPy 1.15.3、scikit-learn 1.7.2、joblib 1.5.2、threadpoolctl 3.6.0。历史归档命令与工作路径指向 Windows，未记录精确 Windows build、CPU 或原 BLAS/OpenMP 构建。pandas 未列为该推理链依赖，CSV 使用标准库读写。以下为当时使用 ARM Mac 的对照记录，当时尚未取得 Windows 独立复验证据。

**实际环境。** 两个独立克隆使用同一个现有 Python 3.12.14、macOS 27.0.1 arm64 环境和上述五项相同版本库。复用之前验收的同版本 SciPy 1.15.3 临时库。实测加载 OpenBLAS 0.3.28 和 libomp，各限制为 1 线程。pandas 未安装且未参与。全局 Python 与仓库依赖保持原状。

**方法。** 从 V2 归档 Manifest 的输出项识别用途，验证 FINAL_MANIFEST、OUTPUT_HASHES、冻结 V2 副本及正式文件四方 SHA-256。五份原始池输入由 `official(..., labeled=False)` 校验行数和散列，三个权重和元素表也对照 Manifest。只调用冻结模型的推理方法。按 `q1_v2/delivery_v2.py` 在官方 04 原行序分别重放 C5 和 B2，并对 B2 使用归档的无元素表检查。按 `q1_v2/publish_v2.py` 依 07→08→11→12 建立插入有序的 8,112 个候选并集，调用一次 Q23 推理，再按 ID 映射回各池原行序。组成数组均为 `<U3`，输出为 `float64`。逐项直接比较 CSV 读入的二进制浮点值，并另查归档 `.17g` 文本是否相同。最大相对误差按 `|重放值−冻结值|/|冻结值|` 计算。

六表的列均为 `id,formula,A,B,X,a_eq_b,V_hat,pool,model_version,source_pool`。每张表均通过 ID 唯一性、官方 ID 顺序、A/B/X 组成及九个身份/版本字段逐行比对，无 NaN、Inf 或负分数。所有路径均相对 `handoff/final/predictions/`。单元格计数含九个身份/版本字段和一个预测字段。

| 文件 | 行数 | 全列相等 | 相等单元格 | V_hat 相等 | V_hat 非零差异 | 最大绝对误差 | 最大相对误差 | 严格结果 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `q1_holdout_predictions.csv` | 3703 | 9/10 | 37027 | 3700 | 3 | 1.0658141036401503e−14 | 4.841518532853272e−16 | FAIL |
| `q1_holdout_predictions_b2_backup.csv` | 3703 | 9/10 | 37019 | 3692 | 11 | 1.4210854715202004e−14 | 8.517163528938788e−16 | FAIL |
| `q2_pool_predictions.csv` | 2704 | 10/10 | 27040 | 2704 | 0 | 0 | 0 | PASS |
| `q3_pool_predictions.csv` | 8112 | 9/10 | 81116 | 8108 | 4 | 1.4210854715202004e−14 | 1.1163212242841274e−15 | FAIL |
| `q2_blind_predictions.csv` | 529 | 10/10 | 5290 | 529 | 0 | 0 | 0 | PASS |
| `q3_blind_predictions.csv` | 1587 | 9/10 | 15869 | 1586 | 1 | 1.0658141036401503e−14 | 4.623771720584422e−16 | FAIL |

四个首差字段均为 `V_hat`。下表行号从第一条数据算作第 1 行，CSV 文本行号另含表头。

| 表 | 数据行 / CSV 行 | 候选 ID | 冻结值 | 重放值 | 与归档不同的中间输出 |
|---|---|---|---|---|---|
| Q1 04 C5 | 1301 / 1302 | 6410 | 15.571883649999004 | 15.571883649999005 | 非金属概率和原始 V_hat |
| Q1 04 B2 | 375 / 376 | 1852 | 13.680074066729706 | 13.680074066729716 | 非金属概率、混合带边 VBM/CBM 和原始 V_hat |
| Q3 08 | 1424 / 1425 | 3327 | 10.596551616461008 | 10.596551616461014 | 非金属概率、混合 VBM 和原始 V_hat |
| Q3 12 | 501 / 502 | 5614 | 23.050750946360232 | 23.050750946360242 | 非金属概率、混合 CBM 和原始 V_hat |

四个首差均可在打印 CSV 前的非金属概率头输出定位。实际兼容环境与归档不同，尚无证据把差异进一步归因到某个底层库或指令。六张表共比对 20,338 个 V_hat 值，19 个非零差异。`.17g` 文本差异数也为 19。

| 冻结文件 | SHA-256 |
|---|---|
| `q1_holdout_predictions.csv` | `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b` |
| `q1_holdout_predictions_b2_backup.csv` | `df75b543dd9b7008ea7d301cc8407e891d1ef51d8244b37304c55ef17181ed75` |
| `q2_pool_predictions.csv` | `8421fe03ec8461ae996762101694db924079ebbbb27e84f5b9d38fd8fb1de829` |
| `q3_pool_predictions.csv` | `e59dc03bcab93f332a3509422ae3fc7e0bec1d52c25068fa3c46595cdecbe5d4` |
| `q2_blind_predictions.csv` | `8c9bfd622e441a0236ffcb940c1ddbd83481e65b1cee7c640748dca5d3be6539` |
| `q3_blind_predictions.csv` | `291570efc7b2c9d9f80220689c8aba650b3ae6031d9e8b772b0adc799e697719` |
| `candidate_predictions.csv`（合并表，验证哈希） | `be5d3a4f5966c29fc0f60cce29c4f81b6a99c9ef5ca623039e12190b0dd5e0fc` |

## 3. main 对照与冻结完整性

对起始 PR 和原始 main 使用同一只读诊断、环境、输入、权重和归档执行顺序。两边诊断均退出 1，六张表各自的重放数组逐字节一致，逐项统计、最大误差和首差完全相同。两边输入、模型、元素表和正式预测哈希一致。两个验收副本的 Git 工作区均干净。

相对于起始 PR，整个 `handoff/` 和 `experiments/` 无文件差异。对照原始 main，官方题目与数据、`handoff/v2/`、冻结七表、元素表、Q1/Q23/B2 权重、Q2/Q3 正式矩阵、原始 SPQC 样本与回执、历史实验目录及训练/推理核心文件均无 Git 内容或模式差异。正式哈希清单保持原值。本轮提交仅涉及门禁、回归测试和本报告。04 平台格式及回执仍由队长确认。
