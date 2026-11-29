# APMCM D 题 apmcm26312030 支撑材料

本提交副本基于 V2.2 正式交付入口 `handoff/final/`。来源锁定到 GitHub `main` 的 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。包级 `MANIFEST_SHA256.json` 逐项记录用途、仓库路径、原字节哈希、提交副本哈希及排除理由。[固定源提交](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/55017b64119a330fd423ccdc83e7dfbf1ba63ef5)

## 04 盲测预测

`09_04_Predictions/q1_holdout_predictions.csv` 是正式 Q1 C5 模型对 D 题 04 盲测的预测输出。文件为 **3,703 条记录、10 列**，按冻结版顺序保存六列公开组分和四列团队输出 `V_hat,pool,model_version,source_pool`。`V_hat` 为预测分数。SHA-256 为 `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b`。冻结输出只存一份，可由清单恢复原 `handoff/final/predictions/` 路径。ZIP 排除了组委会原始 04 输入文件和各官方原始 CSV，04 冻结输出不含盲测真值。

「04」是题目盲测输入编号。「文档4」是官方公开提交示例的支撑材料栏，示例注明不超过 200 MB，未显示独立 04 预测栏。队长须在真实账户确认 D 题实际表单。有独立栏时按该栏要求单独提供冻结预测，若平台指定其他格式，只另存视图并记录字段映射、行数和哈希。没有独立栏时，将整个 `Dapmcm26312030fj.zip` 交至「文档4」支撑材料栏。点击正式确认按钮后保存实际回执、时间和所传文件校验值。[官方提交说明](https://m.saikr.com/contest/notice_detail/50843) · [官方公开示例](https://publicqn.saikr.com/saikr/contest/img/1795593532303/17955935323030mgcdrlf7ri.png)

提交材料保留正式预测和 Q2/Q3 独立核验所需的公开组分与团队预测字段。六张正式预测可按组分列提取原公开输入投影。重复历史组分表及含少量公开物性真值的历史案例已按清单排除。官方须知排除赛题原始数据，未明确说明保留公开组分列的团队预测如何归类，队长仍须确认适用口径。[支撑材料数据范围说明](https://m.saikr.com/contest/notice_detail/47643)

## 目录与运行入口

| 目录 | 内容 |
| --- | --- |
| `01_Source_Code/` | Q1 特征、训练和推理，Q2/Q3 编码、精度、求解与绘图 |
| `02_Model_Artifacts/` | Q1 C5 主模型、Q1 B2 备选以及 Q2/Q3 C5 三份冻结权重 |
| `03_Derived_Data/` | 除主 04 之外的冻结预测、风险评分、派生特征和矩阵 |
| `04_Experiment_Results/` | 历史实验、经典枚举、本地 SDK/SA、来源说明和分层对照 |
| `05_Validation_and_Audit/` | 独立验证器、审计、科学边界和已归档的严格重放 |
| `06_Hardware_Evidence/` | 真实硬件账本、各任务回执、样本、解码与成本证据 |
| `07_Configuration_and_Dependencies/` | 冻结交付 Manifest、哈希、环境锁和适用的许可通知 |
| `08_Reproduction_Guide/` | 包核验与原路径恢复工具、历史日志、复现说明 |
| `09_04_Predictions/` | 逐字节保留的正式 04 盲测预测结果 |

在解压后的包根目录运行。Windows 建议解压至短根目录，如 `C:\apmcm`，避免深层路径超过系统设置。第二条命令要求目标目录尚未存在。

```text
python 08_Reproduction_Guide/verify_and_materialize.py .
python 08_Reproduction_Guide/verify_and_materialize.py . --materialize ../review_tree
cd ../review_tree
python -B audit/reviews/scripts/verify_q2_model_solver.py
python -B audit/reviews/scripts/verify_q3_energy_consistency.py
python -B audit/reviews/scripts/verify_q3_summary_correction.py
```

包校验与后三条离线核验只用 Python 标准库及所附数据，输出到终端。原 `handoff/final/OUTPUT_HASHES.json` 保留 47 项源交付哈希，上一版完整包通过 47/47。本提交副本保留其中 46 项，外部混合元素表因再分发许可待确认而暂缓，三份冻结权重仍全部保留。请通过包级验证器校验实际交付范围。历史 `deliverable/MANIFEST.json` 的哈希对应源数据版本。三个仅脱敏机器路径的历史文件以本包清单为准。

### 需要另行准备的环境和数据

- **正式训练、预测与严格重放**。代码见 `q1_v2/run_v2_08.py`、`q1_v2/q23_staging.py`、`q1_v2/delivery_v2.py` 和 `q1_v2/publish_v2.py`。运行需授权取得官方输入和冻结属性表（C5）及相容 Python 环境，须使用独立工作目录。Windows 归档的严格重放采用 Python `3.10.11` 和固定 Git 基线 `a08a295b9b969f60039b3869b0cf8fd7bd913180`。参阅 `requirements-baseline.txt` 与 `handoff/final/reproducibility/ENVIRONMENT.md`。已归档结果是该特定 Windows 环境的 6/6 严格零误差。
- **历史与诊断入口**。`q1_v2/delivery_v2.py` 的原始导出使用阶段模型路径。`audit/plot_final.py` 依赖另外保管的逐行历史验证表及 Matplotlib。`v2_1/verify_v2_1_protection.py` 依赖历史 Windows 目录和多仓库布局。`audit/reviews/scripts/verify_v22_fix_acceptance.py` 是完整仓库和历史 bundle 的门禁。这些入口按原样归档，提交副本适用上面的离线核验路径。
- **本地优化**。`q2/model.py`、`q3/model.py` 为编码，`q2/precision.py`、`q3/precision.py` 为精度核验，`q2.run`、`q3.run` 的本地求解需相容 Kaiwu SDK（历史 `1.4.3`、`kaiwu-community 1.0.7`）、输入和许可。已有 SA 与经典枚举结果可以查阅。量化检查、代理预测、经典枚举、本地 SDK/SA 与真实硬件是不同层级的证据。

## 硬件、AI 使用和外部数据的说明

`handoff/final/quantum/spqc_hardware_ledger.csv` 归档四条真机记录。前三条的平台任务 ID 与设备未在公开记录披露。gap16 有平台任务 ID 与 SPQC-550 设备记录，Pool 08 和 Pool 12 共用该任务的 10 条样本，分别 7/10 和 4/10 合法，命中均是样本 0。真实硬件记录、SDK 计时、模拟退火及经典枚举分别解释。源文件和样本保留原字节。

`EXPERIMENT_LOG.md` 和 `DECISIONS.md` 保留真实 AI 使用与分工记录。两份 Windows 日志的 Codex 沙箱路径和一份前置历史 JSON 的机器数据目录已替为通用占位符。路径痕迹本身不能证明实际采用或人工贡献，由队员按原记录确认。[当届 AI 使用规定](https://m.saikr.com/contest/notice_detail/50212)

元素表来源见 `handoff/final/provenance/V2_ELEMENT_SOURCE_AND_CONVENTION.md`，状态仍为 `LOW_RISK_PENDING_OFFICIAL_CONFIRMATION`。混合元素表的所有镜像从提交包暂缓，冻结源哈希仍为 `94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84`。元素表权利需按来源确认。mendeleev-data 的 MIT 通知已附于 `07_Configuration_and_Dependencies/third_party/`，其许可只覆盖对应发布。CIAAW 来源致谢为 © CIAAW, 2007–2022。Rahm 作者下载页面没有明确声明混合表的整体再分发许可。[mendeleev-data 许可](https://github.com/lmmentel/mendeleev-data/blob/main/LICENSE) · [CIAAW 版权说明](https://ciaaw.org/impressum.htm) · [NIST ASD](https://www.nist.gov/pml/atomic-spectra-database) · [Rahm 作者数据](https://rahmlab.com/radii-of-the-elements/)
