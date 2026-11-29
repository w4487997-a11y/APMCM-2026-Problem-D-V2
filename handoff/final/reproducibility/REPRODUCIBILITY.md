# V2.2 验收与复现指南

正式交付位于 [handoff/final/](../)。从待验提交的仓库根目录运行。历史标签 `v2.2.0` 固定在原始发布基线 `803a832`，PR #1 的文件以 PR 所指提交为准。

## A. 冻结资产只读验收

```bash
python -B audit/reviews/scripts/verify_v22_fix_acceptance.py
python -B -m v2_2.final_acceptance
```

第一个命令只需 Python 标准库和 Git。第二个命令使用[兼容分析环境](ENVIRONMENT.md)，从冻结的 joblib 权重和仓内锁定元素表重放预测，默认只输出至终端。需要保存报告时，在独立副本中使用 `--report <路径>`。独立克隆没有原 Antigravity 保护基线时，历史兄弟工作树检查显示 `SKIPPED_NO_PRETASK_BASELINE`。对仓内冻结资产以原始 main 的 Git 路径、模式、对象及文件散列独立核对。Kaiwu 预检 JSON 属于归档记录。

源码 Bundle 是历史记录，与当前 GitHub main 和 PR 各有独立提交标识。归档 ref 为 `refs/heads/v2`，提交为 `5e07a00b998cd9298fcbbe957b4b05ce30b8993e`，tree 为 `f808ca6b6d5fcd2931c76ffab11c86971a761007`。文件摘要见 [FINAL_MANIFEST.json](../FINAL_MANIFEST.json)。

```bash
git bundle verify handoff/v2/v2_source.bundle
git bundle list-heads handoff/v2/v2_source.bundle
restore_dir="$(mktemp -d)"
git clone -b v2 handoff/v2/v2_source.bundle "$restore_dir/v2-source"
git -C "$restore_dir/v2-source" rev-parse HEAD 'HEAD^{tree}'
git -C "$restore_dir/v2-source" cat-file -e '5e07a00b998cd9298fcbbe957b4b05ce30b8993e^{commit}'
```

## B. 派生交付生成

在独立副本中从仓库根目录运行。账本从锁定输入和既有回执读取，交付生成器重新写入派生表、溯源和哈希清单。预测和元素表原位核验。

```bash
python -B -m v2_2.generate_ledgers
python -B -m v2_2.build_final_handoff
python -B audit/reviews/scripts/verify_v22_fix_acceptance.py
```

`prelocked_L3_phys` 是观察 Pool 08 后采用的固定阈值敏感性。 `prelocked_L3_devq` 来自 02+03 训练内预测分位数。 `blind12_independent_gap8` 是掩码隔离、oracle-informed 本地 SA。gap16 真机为同一批10条样本，08/12 仅切换掩码，命中均为 `sample_index=0`。

## C. 历史研究复现

历史模块 `v2_2.run_model_and_uncertainty_audit`、`v2_2.run_nested_top1_and_conformal`、`v2_2.run_q3_prelocked_and_blind12` 与 `v2_2.kaiwu_q3_fair_benchmark` 可能重新拟合、生成研究矩阵或执行本地 SA，仅用于另行授权的研究环境。旧 Top-1/Top-K 归档评价标记 `INVALID_FOR_STRICT_NESTED_CLAIMS`。03 风险排序仅作非独立历史回顾，冻结 `V_hat` 是正式排序。

历史 `experiments/q1_v2/tests/test_v2_09.py` 的 staging QUBO 检查由 `q1_v2/run_q23_qubo_staging.py` 读取兄弟仓库 `apmcmdq1/q2/model.py`。部分历史 Q1 测试由 `q1_v2/__init__.py` 默认读取兄弟 `independent_audit` 元素表。正式验收显式使用仓内锁定表。历史测试状态见[本轮整改报告](../../../audit/reviews/V2_2_PR1_FINAL_REMEDIATION_REPORT_20261129.md)。

`02` 为训练与分组交叉验证。 `03` 参与过选型，历史回测标记 `NON_INDEPENDENT_HISTORICAL_03`。 `04/07/11/08/12` 的预测文件无标签，重放检验可复现性和矩阵对齐。
