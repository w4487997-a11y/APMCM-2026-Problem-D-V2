# 最终候选版微调记录

未找到字面名为 `Dapmcm26312030(7).pdf` 的文件或本聊天附件。母版采用上一轮 30 页《附录轻量精修》，SHA-256 为 `0a3ff10f18aa2b5dd46cf617d4a809f653f10b92e7c5f35da282aec825f407f0`。

- **第 1 页。** Summary Sheet 开头改为 “We rank-order perovskite compositions”。全文提取比对确认首页文字只有指定短语发生变化。
- **第 26 页。** 明确 ZIP 在 `01_Source_Code/` 下存放完整程序，在 ZIP 根目录按同一相对路径保留等字节副本。S01–S71 的两套路径逐项读取，大小、字节和 SHA-256 均与清单一致。
- **A.1。** Windows 严格预测重放记录 `audit/reviews/windows_prediction_replay/windows_replay_report.md` 载明 Python 3.10.11。P4 图表清单 `02_LaTeX_Source/manifests/P4_FIGURE_MANIFEST.json` 载明最终七幅图使用 Python 3.12.14。现有环境表述得到记录支持。
- **第 27 页及 A.3–A.5。** S35–S71 共 37 行，行间距约 11.49 pt，字号和渲染保持原样。8 段共 130 行摘录与 Git 原文件及 ZIP 逐字节核对，原行号、续行和格式通过检查。

重编译、渲染并检查后，PDF 仍为 30 页 A4，附录 5 页。只有第 1、26 页图像变化，其他各页与母版逐页像素一致。65 个目录链接和 7 个嵌入字体资源通过检查。LaTeX 仅变更 `main.tex` 与 `appendix/appendix_a.tex` 两处文字。交付为独立本地候选版。

- PDF SHA-256 `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3`
- 支撑 ZIP SHA-256 `4adbed5bac5281b0251f1477ef1f5083953a0461551dcb534fb149f12477f86d`
