# V2.2 PR #1 (`a08a295`) 两套独立验证工具交叉对照与资产保护证据

> 本文件仅作交叉对照与补充保护记录；队友原始脚本生成的 [windows_replay_report.md](windows_replay_report.md) 与 [windows_replay_result.json](windows_replay_result.json) 未作任何修改。

## 一、两套独立验证器核心结果对照

| 冻结预测表 | 行数 | 首次复验 (`V2_PR1_REPLAY_A08A295`) | 第二次队友工具复验 (`verify_frozen_predictions.py`) | 是否双轨完全一致 |
|---|---:|---|---|---|
| **Q1 04 正式模型 (`q1_holdout_predictions.csv`)** | `3,703` | `PASS`, `mismatched=0`, `max_abs=0.0`, `byte_exact=True` | `PASS`, `nonzero=0`, `max_abs=0.0`, `max_rel=0.0`, `id_order=True` | **完全一致（双零误差）** |
| **Q1 04 备用模型 (`q1_holdout_predictions_b2_backup.csv`)** | `3,703` | `PASS`, `mismatched=0`, `max_abs=0.0`, `byte_exact=True` | `PASS`, `nonzero=0`, `max_abs=0.0`, `max_rel=0.0`, `id_order=True` | **完全一致（双零误差）** |
| **Q2 07 主池 (`q2_pool_predictions.csv`)** | `2,704` | `PASS`, `mismatched=0`, `max_abs=0.0`, `byte_exact=True` | `PASS`, `nonzero=0`, `max_abs=0.0`, `max_rel=0.0`, `id_order=True` | **完全一致（双零误差）** |
| **Q2 11 盲池 (`q2_blind_predictions.csv`)** | `529` | `PASS`, `mismatched=0`, `max_abs=0.0`, `byte_exact=True` | `PASS`, `nonzero=0`, `max_abs=0.0`, `max_rel=0.0`, `id_order=True` | **完全一致（双零误差）** |
| **Q3 08 主池 (`q3_pool_predictions.csv`)** | `8,112` | `PASS`, `mismatched=0`, `max_abs=0.0`, `byte_exact=True` | `PASS`, `nonzero=0`, `max_abs=0.0`, `max_rel=0.0`, `id_order=True` | **完全一致（双零误差）** |
| **Q3 12 盲池 (`q3_blind_predictions.csv`)** | `1,587` | `PASS`, `mismatched=0`, `max_abs=0.0`, `byte_exact=True` | `PASS`, `nonzero=0`, `max_abs=0.0`, `max_rel=0.0`, `id_order=True` | **完全一致（双零误差）** |

- 两次独立复验采用不同实现路径（第一次按逐表直接推理 + 内存 `.17g` 序列化字节比对；第二次按 `verify_frozen_predictions.py` 对 Q2/Q3 并集 `8,112` 行统一推理回填 + `float == float64` 逐项严格相等与相对误差比对），均在固定提交 `a08a295b9b969f60039b3869b0cf8fd7bd913180` 与原始 `Windows 10.0.26200` / `Python 3.10.11` 环境下取得 **6/6 全票严格零误差 `PASS`**。

## 二、补充保护审计证据

- 运行前后 26 项冻结资产 `SHA-256` 全部一致（`all_frozen_assets_unchanged = true`），详见 [FROZEN_ASSET_SHA256_AUDIT.json](FROZEN_ASSET_SHA256_AUDIT.json)。
- 本地 V1（`apmcmdq1 @ 6c1590955c4fdfa9875640a119996888cb31a4e2`）与 V2 原有工作区（`apmcmdq1-v2*`）运行前后零改动（`sibling_worktrees_unchanged = true`）。
