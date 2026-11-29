# V2.2 统一最终交付验收说明 (`handoff/final/FINAL_ACCEPTANCE.md`)

1. **正式代理架构定型**：唯一正式主方法为 **`PlanC_C5__bag5`**（74 维，5 种子 `mf=0.85`：`02`-only 用于 Q1 `04`；`02+03` 重训用于 Q2/Q3 `07/11/08/12`），伴随零外部数据备选 `PlanB_B2__single` 及外挂 `5` 种子不确定性/Conformal/对偶风控层。
2. **预测与哈希一致性**：`predictions/` 下 7 个官方 CSV 与冻结 `handoff/v2/` 逐字节完全一致（最大重放误差 `0.0`），并全部登记于 [FINAL_MANIFEST.json](FINAL_MANIFEST.json) 与 [OUTPUT_HASHES.json](OUTPUT_HASHES.json)。
3. **不确定性与真值边界合规**：区分`02`经验OOF诊断（`89.99%`、低尾`81.23%`）与独立`fit->cal->eval` Split Conformal（`02`总体/低尾`90.13%/85.66%`；`02+03`为`89.75%/80.70%`）。原`0.9896 -> 0.7584 (-23.4%)`严格嵌套Top-1改善因外折信息进入全局OOF与shortlist构造而撤回，原文件仅作无效历史证据。`07/08`与训练集分别重合`2,175/2,704`和`6,525/8,112`；无标签池预测不能解释为真实性能。
4. **Q2 / Q3量子实证与补充编码边界**：[spqc_hardware_ledger.csv](quantum/spqc_hardware_ledger.csv)登记4项SPQC任务；gap16同一批10样本在`08/12`掩码下分别`7/10`与`4/10`合法，并由同一`sample_index=0`命中`-17796`。`prelocked_L3_phys`是观察Pool-08后的事后固定阈值敏感性；`prelocked_L3_devq`使用02+03训练内预测；`blind12...`仅在矩阵/掩码上隔离且使用Pool-12预测定位零成本态。三者仅属本地SA/8-bit预检，V2.2未提交新SPQC任务。
5. **版本隔离与仓内自包含**：原 V1 仓库、`V2 main` (`6e0542127e19`) 及 `V2.1` (`4ca52a8eb5f2`) 保持完全只读、零修改；元素表溯源闭合于 [provenance/](provenance/)，支持独立路径克隆直接验算。
