# APMCM D 题 apmcm26312030 支撑材料

当前配对 PDF 的 SHA-256 为 `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3`，支撑 ZIP 提交版的 SHA-256 为 `4f25693bd2af30b5f4032aba892fa845e89304697aaf9a24cdf8fc78bc06a2a3`。打包时引用的 30 页「首页排版优化」是历史参照。当前配对及源码、04 和冻结资产对账见[交叉验收报告](SUPPORTING_MATERIALS_AUDIT_REPORT.md)。论文正式数据与模型来自 GitHub `main` 提交 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。附录 A 的 71 个程序按已核验的论文清单保存。[固定源提交](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/55017b64119a330fd423ccdc83e7dfbf1ba63ef5)

## GitHub 发布

提交版 ZIP 位于 `codex/v2-supporting-materials-30p` 的 `submission/supporting_materials_30p/Dapmcm26312030fj.zip`。制品提交为 `a3b12e0bd0eb31f2c4f6c166bb7baac363d21dd5`。从 GitHub 固定地址重新下载后，实测 **52,043,766 字节（49.63 MiB）**，CRC 通过，与本地制品逐字节一致。SHA-256 为 `4f25693bd2af30b5f4032aba892fa845e89304697aaf9a24cdf8fc78bc06a2a3`。[下载提交版 ZIP](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/a3b12e0bd0eb31f2c4f6c166bb7baac363d21dd5/submission/supporting_materials_30p/Dapmcm26312030fj.zip)

本次包内只将 `MANIFEST_SHA256.json` 的项目来源网址改为离线说明 `V2.2 frozen release, revision 55017b6`。完整科学基线 SHA、第三方许可证、DOI、官方引用和历史记录保持原字节。此前同为 308 项的 ZIP SHA-256 为 `cbc97457775b46471cdf7d89e65772384a7917f0a03e739589fc32c4c12f8859`。[上一版归档](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/8d2184eeeac9ddfcd790763ffc6648f2369544d6/submission/supporting_materials_30p/Dapmcm26312030fj.zip)

当前 30 页论文以 `codex/v2-paper-final-candidate` 的 `2054c9cb8be175e6fd627417109f647cc3c0fd9c` 为准，PDF SHA-256 为 `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3`。04 预测为 3,703 条记录、10 列，SHA-256 为 `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b`。[固定 PDF](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/2054c9cb8be175e6fd627417109f647cc3c0fd9c/paper_v2/release/final-candidate/01_Final_PDF/Dapmcm26312030.pdf)

论文分支的 `RELEASE_MANIFEST.json` 保留当时配对的历史 ZIP 哈希。当前提交版 ZIP 以本页所列固定地址和哈希为准，配对论文 PDF 未变。原始 ZIP 保留于提交 `e149b8455d3ca3718a272cb91661a981cccd9ec8`，SHA-256 为 `4adbed5bac5281b0251f1477ef1f5083953a0461551dcb534fb149f12477f86d`。[下载原始归档 ZIP](https://raw.githubusercontent.com/w4487997-a11y/APMCM-2026-Problem-D-V2/e149b8455d3ca3718a272cb91661a981cccd9ec8/submission/supporting_materials_30p/Dapmcm26312030fj.zip)

平台上传和实际 04 栏位仍由队长确认。[发布文件 SHA-256](SUPPORTING_MATERIALS_SHA256.txt) · [待确认事项](SUPPORTING_MATERIALS_UNRESOLVED.md)

## 附录程序与目录

`01_Source_Code/` 存放全部 71 个独立程序，保留其仓库相对路径。ZIP 根下另提供这 71 个程序的等字节路径副本，以便直接使用 PDF 表中的路径。副本只为兼容附录路径。总计仍是 71 个独立程序。根目录 `SOURCE_MANIFEST.json` 列出 S01–S71 的路径、用途、分类、依赖与 SHA-256。打包时的历史附录五段 94 行摘录放在 `05_Validation_and_Audit/appendix/excerpts/`，这些历史摘录与程序原行逐字节一致。当前论文的 8 段共 130 行摘录对照同一套完整源码核验。

| 附录分类 | 程序数 |
| --- | ---: |
| Core 核心 | 26 |
| Verification 验证 | 21 |
| Dependency 依赖 | 14 |
| Figure 绘图 | 6 |
| Comparison 历史对照 | 4 |

| 目录 | 用途 |
| --- | --- |
| `01_Source_Code/` | 71 个附录列出的完整程序 |
| `02_Model_Artifacts/` | 三份冻结权重和模型交付配置 |
| `03_Derived_Data/` | 正式预测、风险评分、QUBO/Ising 矩阵等团队产物 |
| `04_Experiment_Results/` | 正式汇总、经典枚举及本地 SDK/SA 证据 |
| `05_Validation_and_Audit/` | 验证证据、排版摘录及科学来源说明 |
| `06_Hardware_Evidence/` | 真机账本、回执、样本、检查点和解码 |
| `07_Configuration_and_Dependencies/` | 环境锁、交付清单及第三方许可通知 |
| `08_Reproduction_Guide/` | 复现环境、数据契约和日志 |
| `09_04_Predictions/` | 唯一一份与 GitHub 冻结文件完全一致的 04 主预测 |
| `MANIFEST_SHA256.json` | 文件字节数、哈希、源路径以及去重映射 |

PDF 引用的 `handoff/final/reproducibility/REPRODUCIBILITY.md` 也位于 ZIP 的原路径。

## 04 预测与提交栏位

`09_04_Predictions/q1_holdout_predictions.csv` 包含正式 Q1 C5 的 **3,703 条记录、10 列**，SHA-256 为 `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b`。保留六列公开组分和四列团队输出，`V_hat` 是代理预测。组委会原始 04 输入 CSV、赛题原件和盲测真值均不随包提交。正式预测和 Q2/Q3 核验所需的公开组分字段保留，仍可提取公开组分投影。

「04」是题目数据编号。「文档4」是公开示例中的支撑材料栏（200 MB 上限）。公开示例未见独立 04 栏。请队长核对真实 D 题页面。有独立栏时按账户页面要求提交冻结预测，若需要字段转换，仅另存视图并记录哈希。没有独立栏时把当前 ZIP 交至「文档4」。点击正式提交确认并保存回执。[官方提交说明](https://m.saikr.com/contest/notice_detail/50843) · [官方示例](https://publicqn.saikr.com/saikr/contest/img/1795593532303/17955935323030mgcdrlf7ri.png) · [官方原始数据排除说明](https://m.saikr.com/contest/notice_detail/47643)

## 离线核验与运行限制

ZIP 从短目录解压，如 Windows 下 `C:\apmcm`，避免路径过长。主清单逐项核验后，可在独立目录按 `repo_paths` 还原仓库相对结构。以下 Python 片段在含 `MANIFEST_SHA256.json` 的解压根目录逐项校验并恢复到新目录。Windows PowerShell 可把代码粘贴进 Python 解释器，或临时另存为脚本运行。

```python
import hashlib
import json
from pathlib import Path

root = Path.cwd()
manifest = json.loads((root / 'MANIFEST_SHA256.json').read_text(encoding='utf-8'))
destination = root.parent / 'review_tree'
destination.mkdir(exist_ok=False)
for entry in manifest['files']:
    data = (root / entry['path']).read_bytes()
    assert len(data) == entry['bytes']
    assert hashlib.sha256(data).hexdigest() == entry['sha256'], entry['path']
    for name in entry.get('repo_paths', []):
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)
```

在还原目录可执行三个 Python 标准库核验器：

```text
python -B audit/reviews/scripts/verify_q2_model_solver.py
python -B audit/reviews/scripts/verify_q3_energy_consistency.py
python -B audit/reviews/scripts/verify_q3_summary_correction.py
```

- **Q1 正式导出与重放**。S23 `q1_v2/delivery_v2.py` 的历史导出依赖阶段模型路径、授权官方输入和 C5 元素表。保留三份正式权重。冻结严格重放另需 Windows、Python `3.10.11`、固定 Git 版本、匹配依赖和原输入。环境见 `requirements-baseline.txt` 和正式复现说明。
- **历史与绘图**。S09–S14 是附录绘图程序，进一步重建需要论文图形环境及部分历史诊断输入。旧 `audit/plot_final.py` 依赖未分发的逐行历史物性和 Matplotlib，`v2_1/verify_v2_1_protection.py` 依赖历史 Windows 目录与并列仓库。这两个旧入口不在附录 71 项索引。
- **Q2/Q3 优化与硬件**。重新运行本地求解需要授权输入、Kaiwu SDK（归档为 `1.4.3` 和 `kaiwu-community 1.0.7`）与匹配环境。实时 SPQC 任务需平台权限。本包四条真机记录前三条未公开设备和任务 ID，gap16 记录 SPQC-550。Pool 08 和 Pool 12 共用一个 10 样本任务，分别 7/10、4/10 合法，均命中样本 0。本地 SDK、SA、经典枚举和真机结果分开。
- **数据来源与许可**。混合元素表的再分发仍待确认，提交副本暂缓该表及其全部副本。正式 `OUTPUT_HASHES.json` 仍保留 47 项，实际可核的 46 项均保持原字节。元素来源、单位和使用口径见 `V2_ELEMENT_SOURCE_AND_CONVENTION.md`，状态为 `LOW_RISK_PENDING_OFFICIAL_CONFIRMATION`。mendeleev-data MIT 通知仅适用于对应发布。CIAAW 来源致谢为 © CIAAW, 2007–2022。[许可通知](https://github.com/lmmentel/mendeleev-data/blob/main/LICENSE) · [CIAAW](https://ciaaw.org/impressum.htm) · [NIST ASD](https://www.nist.gov/pml/atomic-spectra-database) · [Rahm 作者数据](https://rahmlab.com/radii-of-the-elements/)
- **AI 使用记录**。`EXPERIMENT_LOG.md` 和 `DECISIONS.md` 保留真实工作记录。包内历史文本的机器工作目录继续使用占位符。队员采纳、人工修改和工具细节按实际情况核实。[当届 AI 使用规定](https://m.saikr.com/contest/notice_detail/50212)
