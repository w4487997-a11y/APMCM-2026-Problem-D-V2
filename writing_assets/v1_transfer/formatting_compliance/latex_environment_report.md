# LaTeX 环境诊断与验收

## V1 历史环境

V1 在 macOS arm64 使用用户级 TinyTeX / TeX Live 2026。历史记录为 pdfTeX 1.40.29、Latexmk 4.89、XeTeX 0.999998。模板的 PDFLaTeX 路径使用 `newtxtext`、`newtxmath`，PDF 中采用 TeX Gyre Termes / NewTX 字体。依赖包括 CJK、titlesec、titletoc、lastpage、multirow、cprotect、listings、caption、enumitem、ulem、appendix、fancyhdr。

原始示例源码引用两个未随 ZIP 提供的图。V1 的 Tectonic/XeTeX 验证还遇到旧版 `\CJK` 命令。工作副本采用原件推荐的 PDFLaTeX 路径，构建前将 TeX 程序加入 PATH。

## V2 环境核对

```sh
command -v pdflatex latexmk bibtex
pdflatex --version
latexmk --version
kpsewhich newtxtext.sty
kpsewhich CJK.sty
```

按 [构建说明](../latex_template/build_guide/README.md) 在副本执行。记录实际命令、编译器版本、日志、页数和哈希。检查公式、图表、字体、交叉引用与目录。控制页与论文分别构建与验收。
