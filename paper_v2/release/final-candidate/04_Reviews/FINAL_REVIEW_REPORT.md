# V2 最终候选稿发布审核

科学基线为 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`，与发布前核对的远端 `main` 一致。本次发布使用独立分支及新目录。PDF 沿用本地已核验的最终候选版，摘要采用 “We rank-order perovskite compositions”，附录说明了独立支撑 ZIP 中 `01_Source_Code/` 和根目录对应路径的关系。具体文字变更见[候选稿变更记录](FINAL_CANDIDATE_CHANGELOG.md)。

| 核验项 | 结果 |
| --- | --- |
| PDF 和 LaTeX | 在洁净临时目录重编译。30 张页面的 110 dpi 渲染与发布 PDF 逐页一致。65 个目录链接和 7 个嵌入字体资源通过检查。 |
| 页数 | 30 页 A4，包含摘要 1 页、目录 2 页、正文 20 页、参考文献 2 页、Appendix A 5 页。 |
| 图表 | 七幅原图保留 PDF、SVG、PNG 共 21 个导出，并提供 6 个复绘源文件。在临时目录复绘的 21 个导出与原件逐字节一致。 |
| 源码附录 | S01–S71 保持原索引。8 段摘录共 130 个源文件行，行号、文件路径和 SHA-256 见[附录清单](../APPENDIX_SOURCE_MANIFEST.json)。 |
| 发布范围 | 候选论文、LaTeX、图表和复绘源、附录清单、审核记录及校验文件集中在同一目录。变更仅新增该目录中的文件，未改动科学资产或历史论文。 |

精简附录供审核。当届规范第 2 页的完整源码条款仍适用于正式提交，支撑 ZIP 不属于本次论文工程同步。该审核结论沿用前次对原件的核对。[当届格式原件](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/55017b64119a330fd423ccdc83e7dfbf1ba63ef5/writing_assets/v1_transfer/latex_template/official_template/official_submission_specifications.pdf)

候选 PDF SHA-256 `57acf096c2eddc7688f95febbf5736ba36ecd2b2343afde5281ebb4b4004daa3`。其余发布文件见[校验清单](../SHA256SUMS)。

## 定向封版交叉验收

本轮未发现字面名为 `Dapmcm26312030(7).pdf` 的独立文件或聊天附件，使用已经发布的 30 页候选制品 `309fb987e7abe070ed86676e3f36559a32cc3c38` 核验两处文字。以该提交 LaTeX 洁净重编译，30 页渲染逐页相同。第 28–30 页 8 段、130 个源码逻辑行通过原始行号、运算符、续行及缩进对照。纸面和 LaTeX 保持已核验的发布字节。

本地支撑 ZIP 的 SHA-256 为 `4adbed5bac5281b0251f1477ef1f5083953a0461551dcb534fb149f12477f86d`。71 组源码副本全数匹配。04 的 3,703 条记录整表与科学基线一致，SHA-256 为 `bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b`。科学 `main` 的 47 个清单哈希、入包的 46 项正式交付、3 份冻结权重和 30 个矩阵或回执路径通过对账。混合元素表仍按原记录暂缓入包。

当前配对见[最终发布清单](../RELEASE_MANIFEST.json)。打包时的 30 页 PDF `21fdd7bab069eca9425a0cf00daf071c491a08aeab143f59345610af8d111640` 属于历史参照，与当前 30 页候选 PDF 各自拥有不同 SHA-256。[支撑分支交叉验收报告](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/f70330dad9b67289bb6ba292c44b01f1292d0f8d/submission/supporting_materials_30p/SUPPORTING_MATERIALS_AUDIT_REPORT.md)
