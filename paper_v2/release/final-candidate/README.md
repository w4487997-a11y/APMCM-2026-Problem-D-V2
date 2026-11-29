# APMCM 2026 Problem D V2 最终候选稿

科学基线为 `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`。论文共 30 页，包含 5 页核心源码附录。

- [候选论文 PDF](01_Final_PDF/Dapmcm26312030.pdf)
- [LaTeX 工程](02_LaTeX_Source)
- [最终审核报告](04_Reviews/FINAL_REVIEW_REPORT.md)与[候选稿变更记录](04_Reviews/FINAL_CANDIDATE_CHANGELOG.md)
- [附录源码清单](APPENDIX_SOURCE_MANIFEST.json)与[P4 图源清单](02_LaTeX_Source/manifests/P4_FIGURE_MANIFEST.json)
- [发布文件列表](RELEASE_FILES.txt)与[SHA-256 清单](SHA256SUMS)
- [最终发布清单](RELEASE_MANIFEST.json)与[论文和支撑材料交叉验收](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/blob/8d2184eeeac9ddfcd790763ffc6648f2369544d6/submission/supporting_materials_30p/SUPPORTING_MATERIALS_AUDIT_REPORT.md)
- [上一版 AI 标记核对记录](04_Reviews/AI_MARK_REMOVAL_CHANGELOG.md)与[固定论文 SHA-256](FINAL_PDF_SHA256.txt)

本次审核通过的 PDF SHA-256 为 `687fef7062d239e3109e39f42089b5bbd5b875c6bff05b0e764b1434890b7429`。打包时引用的早期 PDF 记录在最终发布清单的历史参照栏。附录清单保留本地独立支撑包的核验记录。支撑 ZIP 由独立工作线管理。本目录的源文件和七幅图的既有导出用于论文构建。历史论文分支另有留存。

## 编译论文

从本目录进入 `02_LaTeX_Source` 并运行 `bash scripts/build.sh`。使用 XeLaTeX、Latexmk、BibTeX、Times New Roman 和 Menlo。PDF 检查需要带 pypdf 的 Python，可用 `PAPER_PYTHON` 指定。生成的 PDF 位于该工程的 `build/final/`。

## 复绘七幅图

图源使用原仓库中 `paper_v2/figures/source/`、`handoff/final/` 和 `experiments/` 的相对位置。可在临时目录复现该布局，将输出留在临时目录。从仓库根目录运行：

```bash
candidate_dir=paper_v2/release/final-candidate
figure_work="$(mktemp -d)"
mkdir -p "$figure_work/paper_v2/figures"
ln -s "$PWD/handoff" "$figure_work/handoff"
ln -s "$PWD/experiments" "$figure_work/experiments"
cp -R "$candidate_dir/02_LaTeX_Source/figures/source" "$figure_work/paper_v2/figures/"
python -B "$figure_work/paper_v2/figures/source/build_figures.py" --output-dir "$figure_work/exports"
```

绘图环境及原始证据哈希见 P4 图源清单。随稿提供的 PDF、SVG 和 PNG 文件位于 `02_LaTeX_Source/figures/exports/`。

## 校验发布文件

在本目录运行 `shasum -a 256 -c SHA256SUMS`。
