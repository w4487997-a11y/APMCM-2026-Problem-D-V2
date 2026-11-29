# APMCM 2026 Problem D manuscript

Team `apmcm26312030`. The manuscript uses the frozen V2.2 evidence at commit `55017b64119a330fd423ccdc83e7dfbf1ba63ef5`.

- [Manuscript PDF](release/Dapmcm26312030.pdf)
- [Supporting source and reproducibility ZIP](release/Dapmcm26312030fj.zip)
- [Editable AI-use disclosure](ai_disclosure/AI工具使用详情.docx) and [matching PDF](ai_disclosure/AI工具使用详情.pdf)
- [Acceptance report](notes/FINAL_ACCEPTANCE_REPORT.md), [submission checklist](notes/FINAL_SUBMISSION_CHECKLIST.md), and [SHA-256 inventory](release/SHA256SUMS)

From this directory, run `bash scripts/build.sh` with a TeX Live installation providing XeLaTeX, Latexmk, and BibTeX, a system installation of Times New Roman, and Python with `pypdf`. Set `PAPER_PYTHON` to the configured Python interpreter if needed. The script writes `build/final/Dapmcm26312030.pdf`. The checked-in PDF is the reviewed build. PDF creation time may differ between independent builds.

Seven figures are available in PDF, SVG, and PNG in `figures/exports`. The [P4 manifest](manifests/P4_FIGURE_MANIFEST.json) records their input paths. For redraws, use the baseline archive at its original layout and the existing ReportLab and Poppler toolchain. Keep redraws in a new directory with `python3 paper_v2/figures/source/build_figures.py --output-dir reproduced_figures` from the repository root.

The P3–P7 review reports describe those historical builds. Earlier working PDFs and intermediate outputs live in the local history archive. Apply the [final acceptance report](notes/FINAL_ACCEPTANCE_REPORT.md) and [submission checklist](notes/FINAL_SUBMISSION_CHECKLIST.md) to the materials here.

## Paper and research paths

| Purpose | Repository path |
| --- | --- |
| Manuscript source and build instructions | [paper_v2/](./) |
| Reviewed PDF, supporting ZIP and checksums | [paper_v2/release/](release/) |
| Retained P3–P7 and final review reports | [paper_v2/notes/](notes/) |
| Frozen V2.2 evidence | [handoff/final/ at the scientific baseline](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/tree/55017b64119a330fd423ccdc83e7dfbf1ba63ef5/handoff/final) |

The desktop working layout groups manuscripts, P1–P7 history, and paper working copies under `V2/01_论文/`. The local delivery entry is `V2/01_论文/FINAL_PAPER/`; the editing checkout is under `V2/01_论文/工作副本/`. The scientific checkout and its replay records are under `V2/02_数据与实验/`. The PDF build and verification commands above use the repository layout, so they also work in other checkout locations.
