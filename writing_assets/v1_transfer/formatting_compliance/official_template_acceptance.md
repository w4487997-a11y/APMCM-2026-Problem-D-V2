# 官方模板保护与验收

从组委会的原始 ZIP 提取模板内容，通过 SHA-256 与 [V1 模板保护清单](template_manifest.json) 比较对应条目。保留 PDF 预览、Word 空表、TeX 源材料与提交说明。ZIP 缺少论文演示中引用的两张示例图，预览文件提供原件版式参考。

在工作副本构建后，记录 PDFLaTeX 和 Latexmk 版本、编译命令、页面结构、字体、页眉与最终的产物 SHA-256。分别检查 Summary Sheet 和单页 Control Sheet，签署状态由团队在交付环节确认。 [原件目录](../latex_template/official_template/) · [构建说明](../latex_template/build_guide/README.md)
