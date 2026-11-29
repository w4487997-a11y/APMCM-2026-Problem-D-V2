# APMCM 2026 D 题精简源码附录审核稿

本工程从首页排版优化稿的 LaTeX 派生。正文、参考文献和原图与 307 页完整附录版对照保留。附录入口为 `appendix/appendix_a.tex`，核验后的源码摘录位于 `appendix/excerpts/`。根交付目录的 `APPENDIX_SOURCE_MANIFEST.json` 记录摘录和 S01–S71 在支撑 ZIP 中的对应关系。

## 构建

使用 XeLaTeX、Latexmk、BibTeX、Times New Roman 和 Menlo。PDF 检查需要带 pypdf 的 Python，可用 `PAPER_PYTHON` 指定。

```bash
bash scripts/build.sh
```

输出 `build/final/Dapmcm26312030.pdf`。附录所引用的 71 个完整程序位于原有独立支撑 ZIP。
