# V2.1 GitHub 发布与远程验收报告 (`APMCM-2026-Problem-D-V2`)

> **历史归档声明**：本文件记录V2.1发布时的历史状态；其中当时的`main`、模型冻结状态、分支及真机执行情况均为当时事实，不代表当前V2.2正式版本。当前论文和正式交付必须以 [handoff/final/](handoff/final/) 为唯一入口。下文保留历史实验事实，但本机工作区路径不构成可复现证据。

> **执行时间**：2026-11-28 北京时间  
> **核心结论**：全部 V2.1 专项研究、可复现代码、15 组 Q3 矩阵、基准汇总、论文手交接材料均已安全推送至 `https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2.git` 的独立分支 **`feat/v2.1-targeted-optimization`**（并建立版本标签 `v2.0.0` 与 `v2.1.0`）。**正式 `main` 分支与 V1 仓库均保持字节级零修改。**

---

## 一、仓库地址、分支、提交与标签清单

| 仓库 / 角色 | 地址 / 路径 | 分支 / 标签 | 核验提交哈希 | 状态 |
|---|---|---|---|---|
| **V2 目标仓库正式主分支** | `https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2.git` | `main` / tag `v2.0.0` | `6e0542127e198cab216499f30b8cbe41103e22d3` | **完整冻结保留（未覆盖）** |
| **V2.1 研究与交付分支（标签锚点）** | `https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2.git` | `feat/v2.1-targeted-optimization` / tag `v2.1.0` | `355735ed0d01f6002879e403b34f071c74866076` | **已推送并远程哈希对齐** |
| **V1 历史与队友工作区（严格只读）** | `https://github.com/w4487997-a11y/APMCM-2026-Problem-D.git`（历史本地工作区未纳入制品） | `main` (`6c15909...` 本地 / `f274362...` 远程) | 本地 `6c1590955c4fdfa9875640a119996888cb31a4e2` | **0 修改、0 提交、0 推送** |
| **V2 正式历史工作树** | 仓库内历史记录 | `main` | `6e0542127e198cab216499f30b8cbe41103e22d3` | **当时工作区干净、0 修改** |
| **V2.1 历史工作树** | 仓库内历史记录 | `feat/v2.1-targeted-optimization` | `355735ed...` + 本验收文档提交 | 当时已同步追踪远程分支 |

### 为何 V2.1 未合入 `main`？
依据任务规则第八部分第五步（“如果优化实验尚未证明 V2.1 应当替换原 V2 正式模型，则仍然保留原 V2 为正式主版本，将全部 V2.1 研究成果上传至独立实验分支”）：
1. Track 1 中深树/尾部加权/ExtraTrees 等纯 `V_hat` 变体未在 `02`+`03`+`08` 联合稳定超越冻结 `PlanC_C5__bag5`；而 `R4_C5_7seed_q80` 属于辅助保守风险排序，Normalized Conformal 属于不确定性区间补充，`A1_58d_bag7` 为特征精简与集成核验成果。
2. Track 3 中 V2.1 仅在本地 Kaiwu `SimulatedAnnealingOptimizer` 完成多批次基准与 SPQC 提交前预检（`spqc_submission_executed_in_v2_1 = false`），未执行付费 SPQC 真机任务；唯一经真机实测验证的 Q2/Q3 结果仍来自 V2 `main`（`6e05421`）。
因此，**保留 `main` (`v2.0.0`) 为正式冻结模型主版本，将全部 V2.1 成果规范交付于 `feat/v2.1-targeted-optimization` (`v2.1.0`)。**

---

## 二、本次上传文件数量与核心成果

- **发布提交 `355735ed0d01f6002879e403b34f071c74866076`**：共变更 **`74` 个文件**（新增 `12,342` 行，更新 `27` 行），包含：
  - **V2.1 源码与校验（14 个文件，`v2_1/`）**：`track1_track2_cache.py`、`track1_reliability_analysis.py`、`track1_model_variants.py`、`track1_posthoc_03.py`、`track2_redundancy.py`、`track3_quantum_audit.py`、`track3_advanced_opt.py`、`track3_kaiwu_sa_eval.py`、`track3_scale_and_license.py`、`track3_sa_occupancy_diag.py`、`track3_spqc_preflight.py`、`test_v2_1.py`、`verify_v2_1_protection.py`、`__init__.py`。
  - **V2.1 实验数据、15 组验证后 Q3 矩阵与交付报告（`experiments/v2_1/` 下 55 个已跟踪产物，不含大缓存 `.npz`）**：涵盖 `V2_1_RESEARCH_SUMMARY.md`、`TOP1_RELIABILITY_REPORT.md`、`FEATURE_MARGINAL_CONTRIBUTION.md`、`QUANTUM_STABILITY_REPORT.md`、`V2_VS_V2_1_COMPARISON.csv`、`FAILED_EXPERIMENTS.md`、`V2_1_REPRODUCIBILITY.md`、`VERSION_ISOLATION_VERIFICATION.md`、`PAPER_SUPPLEMENT_FOR_WRITERS.md` 及完整 CSV/JSON 证据表与 `candidates/` 矩阵。
  - **项目级发布与论文手交接入口**：`V2_1_PAPER_HANDOFF.md`、`CHANGELOG.md`、更新后的分支版 `README.md` 与 `PROJECT_STATUS.md`。
- **随同保留的 V2 原有正式权重与证据**（自 `6e05421` 完整继承）：`handoff/v2/models/q1_v2_final.joblib`、`q1_v2_backup_b2.joblib`、`q23_v2_final.joblib`、`handoff/v2/` 全套预测及 `experiments/q2/`、`experiments/q3/`（含 `apmcm_q3_gap16_b6` SPQC 原始回执与解码）。

---

## 三、未上传文件及原因说明

1. **`experiments/v2_1/01_top1_reliability/oof_member_cache_02.npz`（`77.43 MB`）**：
   - **未上传原因**：属于超过 GitHub `50 MB` 单文件警告阈值、且完全可由脚本复现的中间 OOF 原始数值矩阵缓存。已在 `.gitignore` 中明确排除（`track1_extra_model_oof_02.npz` 仅 `0.70 MB` 已正常上传；所有基于该缓存计算的三划分指标、子模型汇总、配对自助法结果、宽带隙诊断与共形校准表均以轻量 CSV/JSON 完整上传；本地保留完整缓存且可通过 `v2_1/track1_track2_cache.py --rebuild` 一键重建）。
2. **`__pycache__/`、`*.pyc`**：按 Python 与 `.gitignore` 规范排除。

---

## 四、安全审计与数据公开权限核查结果

- **凭证与敏感信息全量扫描（`0` 泄漏）**：
  - 扫描全部项目源码、JSON、CSV、Markdown、日志、Git 提交历史文件清单及 SPQC `checkpoints/*.pkl` / `spqc_hardware/*.json`：
    - `.env` / 凭据类文件名命中：`0`；
    - GitHub PAT / OpenAI / AWS AKIA / JWT / 私钥 / Cookie / Kaiwu `sdk_code` / `access_token` / OSS 带签名 URL 命中：`0`；
    - 仅有的非数值文本邮箱命中为公开文档中的 Kaiwu 官方技术支持邮箱 `developer@boseq.com`（原 V2 已有文件 `Kaiwu_Precheck_Phase1_Summary.md`）。
- **赛事公开权限特别提示**：
  - 原 V2 `main`（`6e05421`）已包含题面文件夹 `2026 APMCM Problem D/` 及相关解析文档；鉴于组委会规则（`DECISIONS.md` `D007` 引用亚太赛〔2026〕07 号：赛事期间禁止向队外分享或讨论解题内容），**强烈建议在竞赛评审完全结束前将 GitHub 仓库 `APMCM-2026-Problem-D-V2` 维持为 `Private`（私有）状态**，仅限团队内部与论文手访问。

---

## 五、远程独立核验与文件一致性记录

### 1. 远程分支与标签核验（`git ls-remote`）
- `refs/heads/main`：`6e0542127e198cab216499f30b8cbe41103e22d3`（与 `refs/tags/v2.0.0^{}` 完全一致）
- `refs/heads/feat/v2.1-targeted-optimization`：`355735ed0d01f6002879e403b34f071c74866076`（与 `refs/tags/v2.1.0^{}` 完全一致）
- `APMCM-2026-Problem-D.git`（V1 远程）：`main` (`f274362...`)、`codex/latex-environment-audit` (`a85632f...`) 未受任何接触或推送。

### 2. 浅克隆下载与 SHA-256 逐字节校验
- 从 `https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2.git` 执行 `git clone --depth 1 --branch feat/v2.1-targeted-optimization` 至临时沙盒外目录：
  - 抽检的 `20` 项核心交付物（含 3 个 `.joblib` 模型权重、Q3 `L3_a4_b32` 与 `v_cap=0.02` 矩阵、核心代码、单测、三专题报告及 `V2_1_PAPER_HANDOFF.md`）**SHA-256 与本地工作区 `100%` 一致（`MISMATCHES = 0`）**，且均无 Git LFS 空指针异常。
  - **Windows 路径长度工程提示**：在较长路径（前缀 >105 字符）浅克隆全仓时，原 V2 深层 SPQC checkpoint 文件 `experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2/apmcm_q3_gap16_b6/pool_08/spqc_hardware/checkpoints/apmcm_q3_gap16_b6_a27dc0e5e57d4182b7eb388d147a85cd_results.pkl`（相对路径 154 字符）在未开启 `core.longpaths` 的默认 Windows 环境会触发 `Filename too long`（`840/841` 检出，其余 840 个文件全部完整检出）。建议队友在 Windows 克隆至短路径（如 `C:\work\APMCM-D-V2`）或开启 `git config --global core.longpaths true`。

---

## 六、论文手获取最新成果入口

1. **仓库与分支**：`https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2` -> 切换至分支 **`feat/v2.1-targeted-optimization`**（或检出标签 `v2.1.0`；正式冻结模型基准在 `main` / `v2.0.0`）。
2. **首读交接文档**：根目录 [V2_1_PAPER_HANDOFF.md](V2_1_PAPER_HANDOFF.md)（含全部 11 项论文引用规范、指标边界与图表文件路径）。
3. **本地复现与保护验证命令**：`python -B v2_1/test_v2_1.py`（5/5 `OK`）与 `python -B v2_1/verify_v2_1_protection.py`（`V1` 与 `V2 main` 均严格一致）。
