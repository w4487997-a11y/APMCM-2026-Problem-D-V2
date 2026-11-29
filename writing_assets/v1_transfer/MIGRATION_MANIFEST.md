# 迁移来源与 SHA-256 清单

V1 写作分支 `codex/latex-environment-audit` 固定于 [`933342ec340f00c311966c0886483781d11e4a1d`](https://github.com/w4487997-a11y/APMCM-2026-Problem-D/tree/933342ec340f00c311966c0886483781d11e4a1d)。基线为 [V2 `bc7b32d`](https://github.com/w4487997-a11y/APMCM-2026-Problem-D-V2/commit/bc7b32dbc43b9dd9afbe30a29807fe91b300814b)。

共归档 **76 个有源文件**。其中 V1 74 个，PPT 附件和现有空白 AI 披露表各 1 个。共 41 个按原字节保留、35 个提取流程或改编。新增的导航、规则核对、迁移计划等独立说明另计。V2 目标路径相对于 `writing_assets/v1_transfer/`。原件、编译工具和检查表供写作与工程参考。

## PPT 原件

- 文件名 `数学建模论文超精美【绘图模板】VIP优选资料！.pptx`
- 对话 Source Files ID `file_0000000066688212bfad2ea93240a051`
- 大小 920,440 字节
- SHA-256 `ed4e7395497509e8e4223ab425b39a5598a131c962ef5c837b37387c853065a9`
- 用途为历届论文的图表布局、信息层级和方法呈现参考。见 [绘图指南](visualization_templates/VISUALIZATION_REFERENCE_GUIDE.md)。

## 逐文件清单

原始 SHA-256 针对来源字节。运行 `shasum -a 256 -c SHA256SUMS.txt` 逐项核对 V2 归档字节。在 V2 的本目录执行。改编项的目标哈希见 [目标校验表](SHA256SUMS.txt)。

| 原始路径或文件名 | 来源分支或出处 | 原始 SHA-256 | V2 目标路径 | 用途 | 完整迁移 | 参考 | 需重新核实 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `AI 工具使用详情写作Word模板！.docx` | `用户工作区现有资料` | `00cb1a33c52bbb03487fa495477464fed55100de1b953e7fc857257e7b70ba67` | `ai_writing_guidance/AI 工具使用详情写作Word模板！.docx` | 空白披露字段示例 | 是 | 是 | 是 |
| `paper/reference_materials/review_prompts/AI痕迹检测提示词_V5.0_执行要点.md` | `codex/latex-environment-audit` | `a0103d473f3e6c9bcc24dfef2ed7c2ec096921d6a250dca8ed392136353298ab` | `ai_writing_guidance/review_prompts/AI痕迹检测提示词_V5.0_执行要点.md` | 语言诊断与审查方法 | 是 | 是 | 是 |
| `paper/reference_materials/review_prompts/APMCM论文16维度自查_V1.3_执行要点.md` | `codex/latex-environment-audit` | `716c3a41897b0bbbc151c554667fdd59ff1aa2cbda0f7f7ce5b17126b94808f0` | `ai_writing_guidance/review_prompts/APMCM论文16维度自查_V1.3_执行要点.md` | 语言诊断与审查方法 | 是 | 是 | 是 |
| `paper/reviews/Q1_manual_signoff_checklist.md` | `codex/latex-environment-audit` | `8aa4b1421c996ec97c4aa5138d12d59ed9a88cdada46766ed025452c0e1f6ec1` | `checklists/Q1_manual_signoff_checklist.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reviews/key_results_two_person_verification.md` | `codex/latex-environment-audit` | `7401477cfef360f11ae33fa503f963c81f8973576e5e1136eefb967877ec5ca5` | `checklists/key_results_two_person_verification.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reference_materials/README.md` | `codex/latex-environment-audit` | `16dbcbbd01138a16b45346e91291afa81c8d4011e976fdb06fed1dc19d91f4ec` | `excellent_papers/README.md` | 优秀论文和审查资料导航 | 部分，改编 | 是 | 是 |
| `paper/reference_materials/sample_papers/2022_D题优秀论文_结构分析.md` | `codex/latex-environment-audit` | `18b796391639a5b7ffe6f87e1e7e1a0f139ff42df07b3f6f90ba5f086e64b1e8` | `excellent_papers/sample_papers/2022_D题优秀论文_结构分析.md` | 历届论文分析，移除样例队号 | 部分，改编 | 是 | 是 |
| `paper/reference_materials/sample_papers/2024_D题优秀论文_结构分析.md` | `codex/latex-environment-audit` | `b1f11cbd8d38e5f234006cee1b9a9ce337a4f2f78c5cb21b95264d5d065bf0f9` | `excellent_papers/sample_papers/2024_D题优秀论文_结构分析.md` | 历届论文分析，移除样例队号 | 部分，改编 | 是 | 是 |
| `paper/compliance/L2_format_acceptance.md` | `codex/latex-environment-audit` | `dca379c1a1808f2ec9df1d04bd8c0fbe22177e564bf905de3eb153d8659e88ce` | `formatting_compliance/L2_format_acceptance.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/final_pdf_checklist.md` | `codex/latex-environment-audit` | `a90b322d2811b70797dcbeec3373770abaf96207fbc03ad016326a48bc1c88b1` | `formatting_compliance/final_pdf_checklist.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/latex_environment_report.md` | `codex/latex-environment-audit` | `5035df01f36c69087562f805cb119a8c272e579ccaefc150f066ff9092e00382` | `formatting_compliance/latex_environment_report.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/official_rules_checklist.md` | `codex/latex-environment-audit` | `f31c3fe044a5ed74378750da840ea26c8bf717140d62feb3eb15c0193df9b6d3` | `formatting_compliance/official_rules_checklist.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/official_template_acceptance.md` | `codex/latex-environment-audit` | `08ef344b040af6e14781174a8fe81cfdfdbe0b714407dd865622ead098af9e7f` | `formatting_compliance/official_template_acceptance.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/page_count_check.md` | `codex/latex-environment-audit` | `ac887f550b59059c61dce3352342608c31b63699476bc521b2357f2228688e8d` | `formatting_compliance/page_count_check.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/reference_audit.md` | `codex/latex-environment-audit` | `39ca8ede20ad35326043895de1531b7361325db55187646dc26b504b2047cf26` | `formatting_compliance/reference_audit.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/compliance/template_manifest.json` | `codex/latex-environment-audit` | `62ed3ab200d802ae92d2c8017d9788f04c41435e9d5034c9bdee0a8cf0815e4a` | `formatting_compliance/template_manifest.json` | 原件保护记录 | 是 | 是 | 否 |
| `paper/compliance/template_working_copy_diff.md` | `codex/latex-environment-audit` | `74de3415313b90c0b1f76661e54d6f0e81a5f816142c2b7709b4fee6b0ebfa27` | `formatting_compliance/template_working_copy_diff.md` | 排版及合规核对 | 部分，改编 | 是 | 是 |
| `paper/README.md` | `codex/latex-environment-audit` | `ed78a94f3ea88ef091408292676648a1a2b1359aecd99075c62b7c1f6c25aa07` | `latex_template/build_guide/README.md` | 可执行编译、引用与字体说明 | 部分，改编 | 是 | 是 |
| `paper/scripts/build.sh` | `codex/latex-environment-audit` | `81325045ccc6679c62e93f74bd2d3013c0b7e78ff88b89c3bf00397090a94afb` | `latex_template/build_guide/build.sh` | 构建及 PDF 结构核验 | 是 | 是 | 否 |
| `paper/scripts/check_pdf.py` | `codex/latex-environment-audit` | `e0f1d0e6521ad6e215c1a45d4ee26e3da276e877af813a1218608887a0c3e5b0` | `latex_template/build_guide/check_pdf.py` | 构建及 PDF 结构核验 | 是 | 是 | 否 |
| `2026 APMCM 论文提交规范、论文模板、承诺书.zip` | `codex/latex-environment-audit` | `8afaef1208964095f5bae06e2a47d294fe3affd979d6b05ade4c91973f0aee7c` | `latex_template/official_template/2026 APMCM 论文提交规范、论文模板、承诺书.zip` | 组委会发布包，保护基线 | 是 | 是 | 否 |
| `official_template/Control Sheet.docx` | `codex/latex-environment-audit` | `4481243991499fba7a41b906f1bcb0ae15f872231c3ec9a38e43abdd2de887a4` | `latex_template/official_template/Control Sheet.docx` | 官方控制页空表 | 是 | 是 | 是 |
| `official_template/ControlSheet.pdf` | `codex/latex-environment-audit` | `4ec4731d93225480e387247977a6c343f39f762087e966147324ee8857f31da3` | `latex_template/official_template/ControlSheet.pdf` | 官方控制页示例预览 | 是 | 是 | 否 |
| `official_template/ControlSheet.tex` | `codex/latex-environment-audit` | `4ee85a304372f31f2b1a1effbcedcc0ce4ba57100069190c75655c81d104d89c` | `latex_template/official_template/ControlSheet.tex` | 官方 TeX 源文件 | 是 | 是 | 是 |
| `official_template/README.md` | `codex/latex-environment-audit` | `e5031ae4f699f183bb40b88b939b27d0ccb1024f9f861dd64d2bc511844981eb` | `latex_template/official_template/README.md` | 原件保护及导航 | 部分，改编 | 是 | 是 |
| `official_template/Summary Sheet.docx` | `codex/latex-environment-audit` | `ea025a124a2c366da26c91ed94f20ec393145297b623300d134ad649a5d3a1b4` | `latex_template/official_template/Summary Sheet.docx` | 官方摘要空表 | 是 | 是 | 否 |
| `official_template/apmcmthesis.cfg` | `codex/latex-environment-audit` | `5977897c04bcdcf0e34dbd7958ddbf636cd9d2413f2250a126e8b0bbd5fc882a` | `latex_template/official_template/apmcmthesis.cfg` | 官方 TeX 源文件 | 是 | 是 | 否 |
| `official_template/apmcmthesis.cls` | `codex/latex-environment-audit` | `22bb5c34ee56760d2cd6af3286083e05084ea5bddf78160d8e7a4ef9b7220f26` | `latex_template/official_template/apmcmthesis.cls` | 官方 TeX 源文件 | 是 | 是 | 否 |
| `official_template/main.pdf` | `codex/latex-environment-audit` | `040a9e0a002bc25d2305c72a07a7aec4890984cc085d5f794eba0d1503cc8a6e` | `latex_template/official_template/main.pdf` | 官方论文示例预览 | 是 | 是 | 否 |
| `official_template/main.tex` | `codex/latex-environment-audit` | `35ef7b39a32b6ddd7bf851a732644d0fba972f7d1251881489c717214b8fc5bf` | `latex_template/official_template/main.tex` | 官方 TeX 源文件 | 是 | 是 | 否 |
| `official_template/official_submission_specifications.pdf` | `codex/latex-environment-audit` | `fd4171d3d379893351f267c2b1f78a4d347a4fe92767af765b7897ea63ef6fc5` | `latex_template/official_template/official_submission_specifications.pdf` | 2026 英文提交说明 | 是 | 是 | 否 |
| `paper/template_original/apmcmthesis.cfg` | `codex/latex-environment-audit` | `5977897c04bcdcf0e34dbd7958ddbf636cd9d2413f2250a126e8b0bbd5fc882a` | `latex_template/official_template/template_original/apmcmthesis.cfg` | V1 留存官方 TeX 快照 | 是 | 是 | 否 |
| `paper/template_original/apmcmthesis.cls` | `codex/latex-environment-audit` | `22bb5c34ee56760d2cd6af3286083e05084ea5bddf78160d8e7a4ef9b7220f26` | `latex_template/official_template/template_original/apmcmthesis.cls` | V1 留存官方 TeX 快照 | 是 | 是 | 否 |
| `paper/template_original/main.tex` | `codex/latex-environment-audit` | `35ef7b39a32b6ddd7bf851a732644d0fba972f7d1251881489c717214b8fc5bf` | `latex_template/official_template/template_original/main.tex` | V1 留存官方 TeX 快照 | 是 | 是 | 否 |
| `paper/template_reference/2026 APMCM亚太地区数学建模竞赛论文写作模板2.doc` | `codex/latex-environment-audit` | `423a149d53d2749d7e627b3adf44c471de9190f233157771134376174d460dc8` | `latex_template/template_reference/2026 APMCM亚太地区数学建模竞赛论文写作模板2.doc` | 第三方 Word 版式参考 | 是 | 是 | 是 |
| `paper/template_reference/README.md` | `codex/latex-environment-audit` | `c0bdd7eceb055740ec770b1724bff0d833787b2da56440cc79ee384dc35a90c0` | `latex_template/template_reference/README.md` | 第三方 Word 版式参考 | 部分，改编 | 是 | 是 |
| `paper/template_reference/word_template_analysis.md` | `codex/latex-environment-audit` | `7451f04fecacec31a8f8450ab7ae124e985fa7cd98d2442440e123458293ce85` | `latex_template/template_reference/word_template_analysis.md` | 第三方 Word 版式参考 | 是 | 是 | 是 |
| `paper/apmcmthesis.cfg` | `codex/latex-environment-audit` | `5977897c04bcdcf0e34dbd7958ddbf636cd9d2413f2250a126e8b0bbd5fc882a` | `latex_template/working_template/apmcmthesis.cfg` | 工作模板类与配置 | 是 | 是 | 否 |
| `paper/apmcmthesis.cls` | `codex/latex-environment-audit` | `22bb5c34ee56760d2cd6af3286083e05084ea5bddf78160d8e7a4ef9b7220f26` | `latex_template/working_template/apmcmthesis.cls` | 工作模板类与配置 | 是 | 是 | 否 |
| `paper/main.tex` | `codex/latex-environment-audit` | `211a2ae1212104495ff10523325755e11951d54a5a1b52144d54eda8a857401a` | `latex_template/working_template/main.tex` | 工作模板骨架，去除旧稿 | 部分，改编 | 是 | 是 |
| `paper/literature/README.md` | `codex/latex-environment-audit` | `e8e9ebfead9ee99d0db36d04de9d46c62859d80ae0346731eda2d459acb301ce` | `literature_reference/README.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/individual_papers/ceselli2023_qubo_encodings.md` | `codex/latex-environment-audit` | `d0f28c255c7b956f199c264df084593c7f33fc93fae541884b19f5ff90e893f1` | `literature_reference/individual_papers/ceselli2023_qubo_encodings.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/chen2024_perovskite_ml.md` | `codex/latex-environment-audit` | `c32c77735851250f4981598d7a5b095272f3d85eb6a86b76981f4fd9e356da4b` | `literature_reference/individual_papers/chen2024_perovskite_ml.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/chenebuah2021_perovskite_electronic_properties.md` | `codex/latex-environment-audit` | `5973cd8a0106188c2d103b92b946bfff68596039f9136eed4d9d02651605aec9` | `literature_reference/individual_papers/chenebuah2021_perovskite_electronic_properties.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/chenebuah2023_abx3_dataset_preprint.md` | `codex/latex-environment-audit` | `43ed0c285eac194e1ea43b1339f9ea278eda01786e8a0f7f9ebdfcd10f87de9d` | `literature_reference/individual_papers/chenebuah2023_abx3_dataset_preprint.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/deng2025_abx3_formation_energy.md` | `codex/latex-environment-audit` | `68b6d5278977f6397a1a2fe69cd1e955a9554206db242f1fac0d6999edc640e8` | `literature_reference/individual_papers/deng2025_abx3_formation_energy.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/doucet2026_qubo_penalty_thermodynamics.md` | `codex/latex-environment-audit` | `3dcdd3531e0ca19b7cddcc49fe6a3350851fab7088ce21f0c2f516e977f153fb` | `literature_reference/individual_papers/doucet2026_qubo_penalty_thermodynamics.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/individual_papers/fang2023_perovskite_ensemble_screening.md` | `codex/latex-environment-audit` | `c440fe663027ff23bb4bed5edb78209338b97b94fa107e575f6046d1ae79e37c` | `literature_reference/individual_papers/fang2023_perovskite_ensemble_screening.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/ghosh2024_abn3_bandgap.md` | `codex/latex-environment-audit` | `9130b4d172251e33f0ede639f1b4c2eef2ab87c75cc4cabcffe105fedda8f4e2` | `literature_reference/individual_papers/ghosh2024_abn3_bandgap.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/gladkikh2020_abx3_bandgap_elemental_properties.md` | `codex/latex-environment-audit` | `cc3b754b4c326ee398a6d0a8bddcc48a381f1aab3c85ce4bd3cdf87dee983a2b` | `literature_reference/individual_papers/gladkikh2020_abx3_bandgap_elemental_properties.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/kusuma_2025_mult_properties.md` | `codex/latex-environment-audit` | `765f33f398bf00cf7dbdd2b2adc13a6ea45a85545df53641f676815108c24e96` | `literature_reference/individual_papers/kusuma_2025_mult_properties.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/liu2022_experimental_abx3_bandgap.md` | `codex/latex-environment-audit` | `fb5ad86a646ef8f8f1c90535b8d848cef108dda11cb420e1105513d6ba2e182f` | `literature_reference/individual_papers/liu2022_experimental_abx3_bandgap.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/manon2026_shap_abx3_inverse_design.md` | `codex/latex-environment-audit` | `bd702e4a25bad288bd6e9e1879be744ecf5b6d6d8e44df9fd2a83dcf916f415e` | `literature_reference/individual_papers/manon2026_shap_abx3_inverse_design.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/muecke2025_optimum_preserving_qubo_compression.md` | `codex/latex-environment-audit` | `6b3857b74cbcf304684122e483fe0c2eec70f2ad9607dd44d070ad8555f19cba` | `literature_reference/individual_papers/muecke2025_optimum_preserving_qubo_compression.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/individual_papers/obada2023_abx3_zero_nonzero_bandgap.md` | `codex/latex-environment-audit` | `64a1edbf88c61f67dcedccd9d70c46ca1753870fb405eaaf54e402f1dfc0a53c` | `literature_reference/individual_papers/obada2023_abx3_zero_nonzero_bandgap.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/ohno2026_quantum_annealing_precision.md` | `codex/latex-environment-audit` | `93469175817f3848cd31e8c20852e606b2b448d334f5212b855c6b3499539ca1` | `literature_reference/individual_papers/ohno2026_quantum_annealing_precision.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/individual_papers/persaud2024_materials_informatics_reproducibility.md` | `codex/latex-environment-audit` | `0d9af7156adcb52ca8b779d234c4f0722c6247a3e8ac30fa46248541cc9710dd` | `literature_reference/individual_papers/persaud2024_materials_informatics_reproducibility.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/solecki2026_two_stage_bandgap_zero_inflation.md` | `codex/latex-environment-audit` | `d08b665315ce62f185a4550c04a29b1ec628181d2e672d715b4b87364884ebfc` | `literature_reference/individual_papers/solecki2026_two_stage_bandgap_zero_inflation.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/individual_papers/ward2016_magpie_framework.md` | `codex/latex-environment-audit` | `f6258dcf38d9512e42c820fe11965f664d879bb1f4a4a5774d6bf19805e306ae` | `literature_reference/individual_papers/ward2016_magpie_framework.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/literature_catalog.md` | `codex/latex-environment-audit` | `3aa749cff6984bc6ebf1ce8c5266369f37c4448c81185211e0498cdd12d7d6a2` | `literature_reference/literature_catalog.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/literature_comparison.md` | `codex/latex-environment-audit` | `60e63c6d64d1ca0e08e990f02df78e5b7ef94733d54f5d60b948e2b69a7a80bb` | `literature_reference/literature_comparison.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/literature_status_matrix.md` | `codex/latex-environment-audit` | `ea3c98f56a10d46b85b6652270a352eda2bb0c8a8e2ab7fad8578877a07910c4` | `literature_reference/literature_status_matrix.md` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/literature/q1_academic_positioning.md` | `codex/latex-environment-audit` | `448bae9b99cc4cee4f16bd5e3b09f8225d639562ae7f50eb870dff86ffc494f9` | `literature_reference/q1_academic_positioning.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/q2_q3_qubo_foundations.md` | `codex/latex-environment-audit` | `1df6f2c4118d40e88c7faf5ddfe2c6e019855bb59ddfad57375b09c0ceb49707` | `literature_reference/q2_q3_qubo_foundations.md` | 文献线索，引用前复核原文 | 部分，改编 | 是 | 是 |
| `paper/literature/references.bib` | `codex/latex-environment-audit` | `f3845c29d0591d6835733681afc495c3b85aa304b57b8cb326f7a774e62fb177` | `literature_reference/references.bib` | 文献线索，引用前复核原文 | 是 | 是 | 是 |
| `paper/reviews/APMCM_16_dimension_self_review.md` | `codex/latex-environment-audit` | `45a7501d399de748a695fe4a24b9d7c8129eab59c36f5bc71c47d9dbfc9a1dc9` | `paper_review/APMCM_16_dimension_self_review.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reviews/ai_trace_diagnostic.md` | `codex/latex-environment-audit` | `481cc42139d88abdb604213253c5df1df3fe19cdd3e4a6886d511b85397c4dd5` | `paper_review/ai_trace_diagnostic.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reviews/experiment_update_audit_20261128.md` | `codex/latex-environment-audit` | `efab828f94316e2cba59996d10eeea4ba89df38d3246a87ca0e855ca132cedab` | `paper_review/experiment_update_audit_20261128.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reviews/sample_paper_structure_mapping.md` | `codex/latex-environment-audit` | `78f1ba6a3b5f569afc1ca7bc552b8225bb213b01d670adf830f57b4e5860df0e` | `paper_review/sample_paper_structure_mapping.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reviews/scientific_evidence_review_v2.md` | `codex/latex-environment-audit` | `ccb5feb7ad3fa222b048d8fe707ef7228274fd1405cbe208bed98255d598c10a` | `paper_review/scientific_evidence_review_v2.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `paper/reviews/team_followup_tasks.md` | `codex/latex-environment-audit` | `32149fdc9bd66bae956b4da96c98f25edebb8e43707a33c25a480e46c3fdaca1` | `paper_review/team_followup_tasks.md` | 审查方法或待填复核表 | 部分，改编 | 是 | 是 |
| `数学建模论文超精美【绘图模板】VIP优选资料！.pptx` | `本次对话附件` | `ed4e7395497509e8e4223ab425b39a5598a131c962ef5c837b37387c853065a9` | `visualization_templates/数学建模论文超精美【绘图模板】VIP优选资料！.pptx` | 历届论文的可视化版式参考 | 是 | 是 | 是，绘图适用性 |
| `APMCM_D_final_execution_V1.2.md` | `codex/latex-environment-audit` | `844ee806fb035cb0f52671920d338de4876cdbd6225c6f57570a9ceca1d110f1` | `writing_workflow/APMCM_D_final_execution_V1.2.md` | 章节任务、交接与验收方法 | 部分，改编 | 是 | 是 |
| `APMCM_D_论文写作项目执行书_V1.2.md` | `codex/latex-environment-audit` | `d3d20e0bf380ee15223d36e8a6293f96c279a20f55182427d4d5d45a1e8de2d7` | `writing_workflow/APMCM_D_论文写作项目执行书_V1.2.md` | 章节任务、交接与验收方法 | 部分，改编 | 是 | 是 |
| `paper/L1_completion_report.md` | `codex/latex-environment-audit` | `04f60ee7f89009bf4c4551b4f9c562d3e6dfcff811974b9b2b9411aadda796d0` | `writing_workflow/L1_completion_report.md` | 证据与验收空表 | 部分，改编 | 是 | 是 |
| `paper/evidence_index.md` | `codex/latex-environment-audit` | `2d4ab0b5f67542b9b69ee6ba93ad54d26acce174e2494e8e8a659a4aff607139` | `writing_workflow/evidence_index.md` | 证据与验收空表 | 部分，改编 | 是 | 是 |

## 留在来源的资料

| 路径或类别 | 原因 |
| --- | --- |
| `paper/sections/`、`paper/appendix/`、`paper/figures/`、`paper/build/main.pdf`、旧提交包 | 已填稿件、成稿图、稿件附件及旧 PDF 对应历史版本。工作模板只提取工程骨架 |
| `APMCM_D_final_execution.md` | 总执行书更早版本。采用指定 V1.2 的写作验收内容 |
| 训练/测试数据、权重、预测、矩阵、实验结果及硬件回执 | V2 写作从正式交付取证 |
| 已填队号、签名或实际签收 | 沿用空表字段，V2 由队员按实际情况填写 |
| 2022/2024 样例 PDF 与原始审查提示词 DOCX | 采用 V1 分析和审查笔记 |
| V1 分支上的独立 AI 披露 Word 空表 | 指定提交的 Git 路径清单无此文件，已补充标明来源的工作区空白范本 |
| 官方 ZIP 内发行方附带的中间文件和元数据 | 保存在原字节 ZIP 中，未另行展开迁移 |
