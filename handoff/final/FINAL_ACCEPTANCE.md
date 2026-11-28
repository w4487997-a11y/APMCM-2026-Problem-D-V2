# V2.2 统一最终交付验收说明 (`handoff/final/FINAL_ACCEPTANCE.md`)

1. **正式代理架构定型**：唯一正式主方法为 **`PlanC_C5__bag5`**（74 维，5 种子 `mf=0.85`：`02`-only 用于 Q1 `04`；`02+03` 重训用于 Q2/Q3 `07/11/08/12`），伴随零外部数据备选 `PlanB_B2__single` 及外挂 `5` 种子不确定性/Conformal/对偶风控层。
2. **预测与哈希一致性**：`predictions/` 下 7 个官方 CSV 与冻结 `handoff/v2/` 逐字节完全一致（最大重放误差 `0.0`），并全部登记于 [FINAL_MANIFEST.json](FINAL_MANIFEST.json) 与 [OUTPUT_HASHES.json](OUTPUT_HASHES.json)。
3. **不确定性与对偶排序合规**：[uncertainty/conformal_02_validation.json](uncertainty/conformal_02_validation.json) 基于冻结 5 种子自身分布计算；`02` 五折 CV 边际覆盖率为 `89.99%`（均值宽度 `9.31` eV），并在 `V_true < 5` (`81.23%`) 与 `V_hat < 5` (`81.93%`) 区间明确披露条件覆盖差异。全部 5 个无标签池（`04/07/11/08/12`）在 `V_hat` 与伴随风控排序（`aux_ucb_vstd5_a1`、`aux_q80_5`）下均一致排名 **`13153 LaTiO2N` 第 1**。
4. **Q2 / Q3 量子实证分级**：Q2 (`07/11`) 与 Q3 (`apmcm_q3_gap16_b6`: `08` 7/10 合法命中 `13153 @ -17796`，`12` 4/10 合法命中 `13153 @ -17796`) 列为 `PRIMARY` 正式证据；V2.1 `L3_a4_b32` (`gap_lb=20`) 与固定门槛 `v_cap=0.02` (`gap_lb=80`, 1.61% 合法率) 仅完成本地 SA 与 SDK 预检，明确列为 `SUPPLEMENTARY`，未提交 SPQC 真机付费任务。
5. **版本隔离保护**：原 V1 仓库、`V2 main` (`6e0542127e19`) 及 `V2.1` (`4ca52a8eb5f2`) 保持完全只读、零修改。
