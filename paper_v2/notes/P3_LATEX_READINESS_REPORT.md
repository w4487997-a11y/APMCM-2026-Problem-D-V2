# APMCM 2026 Problem D V2 · P3 LaTeX 工程就绪报告

**2026-11-29（北京时间） · 九章工程编译通过 · 建议进入 P4**

已核对 GitHub `main` 的实际 HEAD 为 `678a817ba78cbcbd2d3f8a987eba37315e865d05`。从该提交的只读快照使用 `writing_assets/v1_transfer/latex_template/working_template/`，以同目录的 `build_guide/README.md` 为构建依据。工程在保留 P0–P2 产物的本地工作区搭建，本地分支 `codex/v22-audit-and-fixes` 仍指向 `cfb48f87455a229421676367be120a9d9a96fff0`。 [main 提交](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/commit/678a817ba78cbcbd2d3f8a987eba37315e865d05) · [迁移模板与构建说明](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/678a817ba78cbcbd2d3f8a987eba37315e865d05/writing_assets/v1_transfer/latex_template)

## 1. 工程结构与引用机制

- [主入口](../main.tex) 用九个 `\input` 接入 `sections/` 的独立章节。节标题和顺序与[九章大纲](INITIAL_CHAPTER_OUTLINE.md)一致。各文件只有标题和标签，可直接承接正式写作。
- 用 `sec:`、`eq:`、`fig:`、`tab:` 作为稳定标签前缀。章节、图和表用 `\ref`，公式用 `\eqref`。图表标签放在 `\caption` 之后。图源留在 `figures/source/`，LaTeX 从 `figures/exports/` 取图，表源由 `tables/` 接入。
- 接入 P2 的 [references.bib](../references.bib) 及 [引用审计](../literature/citation_audit.md)。预览使用 `plain` 和临时 `\nocite{*}`，显示全部 22 条。正文开始引用经用户确认的来源后，移除 `\nocite{*}`，保留单一书目入口。官方类将 `References` 单独列为第 10 节，正文骨架为 I–IX 九章。
- `literature/`、`notes/` 和先前三阶段产物保留。`ai_disclosure/`、`compliance/` 已预留。`scripts/` 保存构建与验收入口，`build/` 保存本地输出，`manifests/` 保存模板哈希。

## 2. 可重复构建与 PDF 验收

从 `paper_v2/` 运行：

```sh
bash scripts/build.sh
bash scripts/build.sh --smoke
```

[构建脚本](../scripts/build.sh) 以 pdfLaTeX、Latexmk 和 BibTeX 构建，检测最终日志并调用 [PDF 检查脚本](../scripts/check_pdf.py)。默认 Python 缺 `pypdf` 时自动使用本机已有的 Codex 捆绑运行时，也可用 `PAPER_PYTHON` 指定已有解释器。本轮用 pdfTeX 1.40.29、Latexmk 4.89、BibTeX 0.99e、`pypdf` 6.21.4 和 Poppler 26.11.0。两种模式均完成首次构建和重复运行。

| 构建 | 物理页数与结构 | 页码、书目与字体 |
| --- | --- | --- |
| [工程预览](../build/main.pdf) | 5 页。第 1 页 Summary Sheet，第 2 页目录，第 3 页正文起页 | `Page 1 of 3` 至 `Page 3 of 3`，22 条 BibTeX，3/3 字体资源嵌入。 |
| [排版验收版](../build/smoke/p3-smoke.pdf) | 7 页。Summary Sheet、目录和正文起页相同，独立小样位于 PDF 第 4 页 | `Page 1 of 5` 至 `Page 5 of 5`，22 条 BibTeX，6/6 字体资源嵌入。 |

全部 12 页均为 A4（595.276 × 841.890 pt），已用 `pdftoppm` 逐页渲染并检查。页眉、目录、章节标题、公式、图表标题和书目未见遮挡、裁切或缺字。前置两页沿用模板的队号页眉，正文从 1 开始连续编号。工程预览只含队号、摘要和关键词占位。验收版解析出章节 `1`、公式 `(1)`、图 `1`、表 `1`、引文 `[4]`，引文对应 Ceselli 与 Premoli。最终 LaTeX 与 BibTeX 日志无致命错误、未定义引用、页眉警告或溢出提示。

## 3. 页眉修复和原件保护

P1 日志显示页眉盒高度为 12 pt，`fancyhdr` 需要至少 13.6 pt。仅在工作 `main.tex` 中应用 `\geometry{headheight=14pt}`。`geometry` 重新计算页眉区，保留模板正文高度 694.81635 pt 和页眉至正文的距离 25 pt。两种构建的最终日志均无原页眉高度警告，渲染页眉未见裁切或重叠。

| 文件 | 官方原件、迁移工作模板和 V2 副本的共同 SHA-256 |
| --- | --- |
| `apmcmthesis.cls` | `22bb5c34ee56760d2cd6af3286083e05084ea5bddf78160d8e7a4ef9b7220f26` |
| `apmcmthesis.cfg` | `5977897c04bcdcf0e34dbd7958ddbf636cd9d2413f2250a126e8b0bbd5fc882a` |

三个位置的 class/config 均通过逐字节对照。构建前后官方目录 14 项、整套模板与构建源 23 项的 SHA-256 均一致。项目已有的 15 份规划、P0–P2 报告及文献资料也逐项匹配本轮前的 SHA-256。两份校验清单分别以模板快照仓库根目录和 `paper_v2/` 为基准。 [官方原件哈希](../manifests/official_template.sha256) · [工作 class/config 哈希](../manifests/working_class_config.sha256)

## 4. 保留的待核事项与下一阶段

- Papadopoulos、Zhuo、Körbel 和 Solecki–Zhu 四篇保留在 P2 的补查记录中。22 条工作书目直接复用，无重复检索和核验。
- 负带隙罚值继续待核，保留 `g=0` 的 7.84 适用边界。OOF 仅作经验覆盖率表述。`1.091e-11` 仍归属历史 Pool 12 SDK 浮点映射，gap16 使用自身证书。三项均未进入论文骨架或结论。
- 工程预览的页数用于验收。正式稿的参考文献计页口径、真实队号、真实签署和书目样式按总计划在封版阶段确认。

**建议进入 P4 图表制作。** 图源和导出路径已就位，待用户决定启动。`handoff/final/` 和其他冻结资产没有修改。未写正式章节正文，未制作最终图表，未运行实验或提交 SPQC，未安装 Skills 或上传 GitHub。
