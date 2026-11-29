# V2 原创图表计划

已读用户 PPT 的 10 页与迁移绘图指南。第 1、2、8、9 页的输入到结果布局用于总体路线和数据流，第 3、5、10 页的层次用于代理模型，第 6、9 页的依赖布局用于映射和设备链，第 4、7 页的对照方式用于讨论。图、文字和数据都使用团队自己的材料。用户决定图表取舍并验收，Codex 辅助编写可复绘脚本、核对字段和检查导出件。

P4 从下表 11 幅候选图中优先制作 5–7 幅承载核心科学证据的正文图。先保留总体路线、数据切分、代理结构、模型性能、经验覆盖和硬件流程，可按篇幅合并相关面板并补一张 QUBO 与 Ising 示意。其余项目可用表格或附录交代。合并面板时保留逻辑编号用于追溯。

下表来源均相对于 `handoff/final/`。字段、单位和主张边界对应 [逐节证据表](CHAPTER_EVIDENCE_MAP.csv)。制图可直接使用表中所列现有工具，候选 Skill 按需采用。

| ID 与英文题目 | 目的和主要信息 | 正式源及关键字段 | 工具、Skill、格式 | 位置与逐图验收 |
| --- | --- | --- | --- | --- |
| F01 Overall Research Framework（主图优先） | 说明三问依赖。组成输入 → 分别拟合 Q1/Q23 → 冻结评分 → 合法枚举与矩阵 → 样本审计 | `FINAL_MANIFEST.json` 模型分工，`paper/FINAL_PAPER_HANDOFF.md`，`evaluation/q23_dependency_audit.json` | draw.io 或 Graphviz，Diagram Generation（待选），矢量 PDF | §1.2。两套权重、同源证据、主顺序和伴随风险旁路明确 |
| F02 Dataset Split Diagram（主图优先） | 02/03/04、07/11 和 08/12 数据角色，精确与反向关联 | `evaluation/pool_truth_boundary.csv` 的 total_rows、overlap_with_02_or_03、unlabeled_unknown_rows | TikZ/draw.io，Diagram Generation（待选），矢量 PDF | §3。七个行数核对，03 选模和 04 无真值标清，重合与反向关联用不同图例 |
| F03 Q1 Surrogate Architecture（主图优先） | 74 维特征、五种子、七头、两相罚，主预测与辅助离散度分支 | `FINAL_MODEL_SPECIFICATION.md`、`paper/MATHEMATICAL_FORMULAS.md`、`provenance/element_provenance.json` | TikZ/Graphviz，LaTeX 或 Diagram Generation（待选），矢量 PDF | §4.1。头级先均值再组装，V̂ 和辅助风险不同路径，符号与正文一致 |
| F04 Q1 Performance Comparison（主图优先） | 比较 MAE、Low-V MAE、Scr，02 同协议，03 历史另分面 | `evaluation/formal_model_selection_evidence.json` 的 cv_02_3split_comparison 与历史键，`paper/FINAL_RESULTS_TABLE.csv` | Matplotlib，Statistical Plotting（待选），矢量 PDF 或 SVG | §4.2。无量纲误差及比例轴标清，有实证时加误差标，58维对照标补充 |
| F05 Uncertainty Calibration（主图优先） | 并列 02 OOF、独立 02 和独立 02+03 的总体／真低尾经验覆盖 | `uncertainty/conformal_02_validation.json`、`uncertainty/independent_conformal_audit.json` 的 overall 与 V_true_lt_5 | Matplotlib，Statistical Plotting（待选），矢量 PDF 或 SVG | §4.2。90% 参考虚线、分母和目标明确，OOF 独栏，不标低尾或个体保证 |
| F06 Q2 QUBO Encoding（可合并） | A/B 两个 52 变量块、代价格、候选掩码与参考自旋示意 | `quantum/q2_summary.json`、`evaluation/q23_dependency_audit.json`、`evaluation/pool_truth_boundary.csv` | TikZ，Diagram Generation（待选），矢量 PDF | §5.1。体现 A=B 合法及掩码，示意格和真实系数分别标注 |
| F07 Q3 Joint Encoding（可合并） | 三种 X 合成 156 行，B 为 52 列，08/12 同一矩阵与不同掩码 | `paper/MATHEMATICAL_FORMULAS.md`、`quantum/q3_v22_matrix_catalog.csv` 的 PRIMARY gap16 | TikZ/Graphviz，Diagram Generation（待选），矢量 PDF | §6.1。标 208/209、0/1 代价与已枚举零档，区分 107 投影 |
| F08 QUBO-to-Ising Mapping（可合并） | Q、offset、参考自旋、J、回算能量，Q2 与 gap16 尺度分列 | `paper/MATHEMATICAL_FORMULAS.md`、`evaluation/p0_conflict_reconciliation.csv` P0-04、`quantum/q3_v22_matrix_catalog.csv` | TikZ，LaTeX 或 Diagram Generation（待选），矢量 PDF | §7.1。核对负号、计数、参考位、偏置和缩放。必要时并 F06/F07 |
| F09 Hardware Workflow（主图优先） | 本地 SA、SDK、平台演化与回执的独立泳道，展示 08/12 共享解码 | `quantum/spqc_hardware_ledger.csv` 的 task_order、raw_samples、device、shared_batch_disclosure，`quantum/timing_and_cost_breakdown.csv` | draw.io/TikZ，Diagram Generation（待选），矢量 PDF | §7.2。四任务，一个 gap16 批次。三种计时单位和缺证型号注明 |
| F10 Four-layer Error Attribution（可合并） | 四个独立面板或指标矩阵。预测、映射、量化、采样 | `paper/PAPER_EVIDENCE_INDEX.md`、`evaluation/p0_conflict_reconciliation.csv`、`quantum/q3_rank_fidelity_benchmark.csv`、`quantum/q2_summary.json` | Matplotlib/TikZ，Scientific Visualization（待选），矢量 PDF | §8.1。轴、量纲、样本和分母分开。无真值留空并说明，不能用堆叠暗示可相加 |
| F11 Results Overview（表格或附录备选） | 分面展示 Q1 指标、候选代理首选和硬件观察 | `paper/FINAL_RESULTS_TABLE.csv`、`evaluation/shortlist_03_and_pools_check.json`、`quantum/spqc_hardware_ledger.csv` | Matplotlib 或 LaTeX 表，Statistical Plotting（待选），矢量 PDF | §8.1。缺空间用 T02/T03。13153 标代理最优，保留物性未知标识 |

## 表格与附录

| ID | 位置与内容 |
| --- | --- |
| T01 | §2–3 符号、物性阈值、数据角色及训练重合。源为 `paper/MATHEMATICAL_FORMULAS.md`、`evaluation/pool_truth_boundary.csv` |
| T02 | §4 02 分组 CV 与 03 历史性能分块，附评价池、版本、单位及主要误筛。源为 `paper/FINAL_RESULTS_TABLE.csv`、`evaluation/formal_model_selection_evidence.json` |
| T03 | §5–7 代理枚举、浮点／整数映射及回执。按任务列出，源为 `quantum/q2_summary.json`、`quantum/q3_primary_spqc_summary.json`、`quantum/spqc_hardware_ledger.csv` |
| T04 | §7–8 成本与缺证。分别列本地、SDK 和平台时间。源为 `quantum/timing_and_cost_breakdown.csv` |
| A1–A3 | 元素来源、补充编码和复现哈希，见 [逐节证据表](CHAPTER_EVIDENCE_MAP.csv) |

## 复绘与视觉验收

1. 在 `figures/source/` 保留 .py/.tex/.dot/.drawio 原始文件及可复绘命令，在 `figures/exports/` 保存 PDF，适用时保存 SVG。PDFLaTeX 用矢量 PDF。若必须栅格化，在印刷尺寸检查清晰度。
2. 在 `manifests/` 记录 Figure ID、源路径、提交及 SHA-256、选取字段、单位、分组、分母、图源与导出 SHA-256、工具版本和用户核验结果。按键和列名读取正式数据，保留池代码前导零。
3. 用英文、简短图例及一致的色彩和字体。按实际插图宽度检查约 8–10 pt 或更大，使用线型或符号作冗余，灰度可读。复核轴起点、区间、负号、图例和裁切。
4. 图注标明样本、切分、历史状态、分母及计时定义。每图放于首次引用附近。先对账正式数据，再在成稿 PDF 逐图放大检查。
