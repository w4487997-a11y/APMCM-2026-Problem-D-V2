# 环境依赖清单 (`ENVIRONMENT.md`)

1. **物理建模、统计验证与验收环境（沙盒内可运行）**：
   - Python: project virtual environment or another interpreter satisfying the locked versions below; no external absolute path is part of the artifact contract.
   - 核心依赖：`numpy 2.2.6`、`scikit-learn 1.7.2`、`scipy 1.15.3`、`joblib 1.5.2`、`pytest`
   - **Windows 关键设置**：凡调用 `scikit-learn` / `joblib` 时请设置 `$env:LOKY_MAX_CPU_COUNT='1'`，防止 `loky` 在探测 CPU 核数时挂起。
2. **Kaiwu SDK 本地 SA 与 8-bit 精度预检环境（工作区外独立虚拟环境）**：
   - Python: optional external Kaiwu environment supplied by the operator (for example through `KAIWU_PYTHON`); it is not needed for the deterministic audit correction.
   - 核心依赖：`kaiwu 1.4.3` (`kaiwu-community 1.0.7`)、`numpy`（无 `scipy/sklearn`）
   - 授权校验：`kw.license.verify_license(209)` 本地预检通过；V2.2 整合阶段未向远端 SPQC 平台提交任何付费真机任务 (`spqc_submission_executed_in_v2_2 = false`)。
