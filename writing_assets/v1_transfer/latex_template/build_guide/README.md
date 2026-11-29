# LaTeX 构建说明

从仓库根目录运行。把可编辑的副本和编译中间文件放在临时目录。将 `working_template/main.tex` 的章节按分工拆为 `sections/*.tex` 时，从工作副本用 `\input` 引入。表单与官方源文件留在归档目录。

```sh
assets="$PWD/writing_assets/v1_transfer/latex_template"
paper_work="$(mktemp -d)"
cp -R "$assets/working_template/." "$paper_work/"
mkdir -p "$paper_work/scripts"
cp "$assets/build_guide/build.sh" "$assets/build_guide/check_pdf.py" "$paper_work/scripts/"
(cd "$paper_work" && bash scripts/build.sh)
```

- **环境**。使用 TeX Live 或 TinyTeX，路径应能找到 `pdflatex`、`latexmk` 和 `bibtex`。保留 [原类](../official_template/apmcmthesis.cls) 引入的宏包，包括 CJK、几何版式、数学、表格、页眉和目录相关包。Python 3 的 PDF 结构检查需要 `pypdf`，建议装在单独的虚拟环境中。V1 环境记录见 [环境报告](../../formatting_compliance/latex_environment_report.md)。
- **排版**。现有类提供 A4、12 pt、摘要与页眉机制。PDFLaTeX 用官方默认字体路径。文件保存为 UTF-8，图注、表头和正文使用英文。检查 PDF 中字体嵌入、符号和裁切，参见 [2026 规则核对](../../formatting_compliance/2026_RULES_VERIFICATION.md)。
- **参考文献**。从 [候选 BibTeX](../../literature_reference/references.bib) 选经复核的条目生成工作副本的 `references.bib`。启用 `\bibliographystyle{plain}` 与 `\bibliography{references}`，用 `\cite` 引用。成稿逐项核对当届参考文献格式，尤其是访问日期和页码。
- **控制页**。使用 [官方 Word 空表](../official_template/Control%20Sheet.docx) 或复制 [TeX 空表](../official_template/ControlSheet.tex) 及其类和配置到单独目录构建。只在队内成稿阶段填写真实信息和签名，单独交付。
- **原件保护**。组委会的示例 `main.tex` 引用 ZIP 中缺失的两个示例图，直接构建原件会遇到缺图。工作副本保留版式，移除了示例内容。按 [迁移清单](../../MIGRATION_MANIFEST.md) 验证原件。
- **验证范围**。`scripts/check_pdf.py` 检查 A4、摘要、目录和正文页码起点。正文计页、最终队号、前置页页眉、控制页和呈交平台字段由队员按 [终稿检查表](../../checklists/FINAL_SIGNOFF.md) 复核。

`build/main.pdf` 是临时构建结果。工作模板中仅有章节与占位符。
