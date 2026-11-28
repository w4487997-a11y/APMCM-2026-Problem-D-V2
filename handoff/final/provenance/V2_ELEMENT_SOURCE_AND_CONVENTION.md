# Q1 V2 元素实际数据来源、取值口径与物理假设核验（V2_ELEMENT_SOURCE_AND_CONVENTION）

> **对应数据文件**：[V2_ELEMENT_PROPERTIES_CANDIDATE.csv](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/V2_ELEMENT_PROPERTIES_CANDIDATE.csv)（共 `56` 行 × `37` 列；`SHA-256 = 94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84`）  
> **数据完整性校验脚本**：[verify_element_table.py](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/verify_element_table.py)（已修复全量 56 元素范围校验、全 s/p/d/4f 壳层校验与 A/B/C 三组无计数碰撞检查，退出码 `0`；严格区分 `primary_open_verified_props` 与 `curated_crosscheck_paywalled_primary_props`）  
> **`P08` 专项原始核验报告**：[V2_P08_ATOMIC_RADIUS_VERIFICATION.md](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/V2_P08_ATOMIC_RADIUS_VERIFICATION.md)  
> **赛规状态**：所有外部元素属性均标为 `LOW_RISK_PENDING_OFFICIAL_CONFIRMATION`。

---

## 一、原始来源直接核实 vs 二次库交叉验证矩阵（诚实分级）

针对“严禁仅依赖二手网页或既存 CSV 自洽检查”的要求，本次已完成原始开源文献/官方数据库的直接下载与全量逐元素交叉验证（本地只读缓存位于 `independent_audit\scratch\`），明确区分**第一手原始/官方来源已核实**与**因原刊付费墙限制暂由权威开源科学数据集交叉锁定**两类状态：

| 属性 | 第一手官方/作者原始数据直接下载与检验 | 交叉参考数据库 | 本表覆盖率 | 真实核验分级与待核项 |
| :---: | :--- | :--- | :---: | :--- |
| **`P01–P03`** (`Z, period, group_iupac`) | 周期表基准定义 + NIST ASD / CIAAW 核对 | `mendeleev_elements.csv`（`0` 差异） | **56 / 56** | **已核实且已确定口径**（`P02` 为 IUPAC 周期表横行周期序数 `2–6`，不简单等同于反常填充如 `Pd 4d10` 的实际最高占据主壳层；`La` 统一按 `group_iupac = 3` 并单列约定） |
| **`P04`** (`atomic_weight`) | **IUPAC CIAAW 官方网页** `ciaaw.org/atomic-weights.htm` & `abridged-atomic-weights.htm` 直接解析 | `mendeleev_elements.csv`（捕获 `Hf, Rh, Zr, Tl, Pb, Te` 等最新版本精度差异） | **56 / 56**（区间 + 简表标准单值） | **已第一手官方核实且已确定口径**：统一采用 CIAAW 简表单一代表值（`atomic_weight_ciaaw_abridged`） |
| **`P05`** (`pauling_electronegativity`) | `J. Inorg. Nucl. Chem.` 1961 原刊受付费墙限制未直读 PDF；已用 `mendeleev` 原表与双版本记录对比 | `mendeleev_elements.csv` (`en_pauling`) | **56 / 56** | **已确定采用口径，核验限制如实留痕**：团队确定选用 **Allred (1961) Pauling 口径**（`pauling_en_allred1961`）；因 `Z <= 52` 与 `mendeleev` 一致而 `Z >= 74`（7 元素）与 `mendeleev` 回退的 Pauling 1960 存在差异，且 1961 原刊 PDF 受限于付费墙未直读，论文与交接须如实标注此核验边界 |
| **`P06`** (`first_ie_nist_eV`) | **NIST ASD (`physics.nist.gov`)** `nist_asd_ie.csv` 直接抓取解析（精度 `< 0.001 eV`） | `mendeleev` / 旧版网页（纠偏 `Hf, Ta` 等陈旧估值） | **56 / 56** | **已第一手官方核实且已确定口径**（单位锁定 `eV`） |
| **`P07`** (`covalent_radius_cordero2008`) | *Dalton Trans.* 2008 (`10.1039/b801115j`) 原刊受付费墙限制未直读 PDF | `mendeleev_elements.csv` (`covalent_radius_cordero` 逐元素 `0` 差异；确认 `Ir = 141 pm` 非 Pyykkö `137 pm`) | **56 / 56** | **通过权威科学数据库全量交叉锁定**：**团队建议采用与 `mendeleev` 一致的 `mid` 列（`covalent_radius_cordero2008_mid_pm`）**，具体入模列待团队正式锁版；原刊 PDF 付费墙限制须如实注明 |
| **`P08`** (`atomic_radius_rahm_pm` 等) | **Rahm Lab 作者官网完整 Excel** `rahm-hoffmann-ashcroft-atomic-and-ionic-radii.xlsx`（`2016 + 2017 Corrigendum`，17,777 B）直接抓取解析 | `mendeleev_elements.csv` (`atomic_radius_rahm` 56/56 `0` 差异)；另核查 `Clementi` / `Slater` / `Ghosh-Biswas` | **Rahm 56 / 56**（Clementi `55/56` 缺 `La`） | **已第一手原始核实且已确定口径**：采用 **Rahm 2016/2017 修订后的中性原子半径（统一单位 `pm`，`atomic_radius_rahm_pm`）**；不采用缺失 `La` 的 Clementi，不混拼 Slater |
| **`P09`** (`ground_state_shells_nist` 与价电子) | **NIST ASD (`physics.nist.gov`)** `Ground Shells (a)` 原始 CSV 直接校验 | Ward et al. (2016) Magpie 规则与电子总和守恒代码断言 | **56 / 56** | **已第一手官方核实**：**团队建议采用 NIST 基态构型的 `s, p, d, 4f` 亚层拆分（`outer_s, outer_p, outer_d, inner_4f`）**，最终入模是否附加闭合壳层总价电子数待团队正式锁版 |

> **运行环境提醒**：本地 `apmcmdq1\.venv-q1`（Python `3.10.11`）仅预装 [requirements-baseline.txt](file:///c:/Users/diana/Desktop/APMCM_D_Q1/apmcmdq1/requirements-baseline.txt) 中 5 个包（`numpy, scipy, scikit-learn, joblib, threadpoolctl`），无 `mendeleev` 等外包。V2 代码只允许读取经过校验落盘的静态版本化元素表并校对 `SHA-256`。

---

## 二、完整性、向量碰撞与数值合理性校验结果

[verify_element_table.py](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/verify_element_table.py) 在更新 `56 × 37` 表后已重新执行全量检查，输出核心结论：
1. **数据集覆盖对齐**：`56` 种元素符号与 `02_castelli_train.csv`、`03_castelli_val.csv`、`04_castelli_test_holdout.csv` 中提取的 `52` A/B 元素和 `4` X 组分元素（`F, N, O, S`）100% 匹配。
2. **字段非空统计**：`Rahm 2016/2017 = 56/56`，`NIST IE1 & shells = 56/56`，`Cordero = 56/56`，`Clementi (La 除外) = 55/56`。
3. **数值合理性与电子守恒**：全部 `56` 行严格满足 `core_electrons + outer_s + outer_p + outer_d + inner_4f == atomic_number_Z`；周期、族、电负性、电离能、共价半径、Rahm 原子半径均落在对应物理定义有效区间内。
4. **特征向量零碰撞测试**：
   - `A/B` 位（52 元素）在不含 `Z`、`period` 与原子量、仅用 `(P03, P05, P06, P07, P08, P09)` 的组合下碰撞数为 `{}`（**52 元素完全唯一可分**）；
   - `X` 位（7 基团）在 `(P05–P08)` 化学计量均值/标准差空间下碰撞数为 `{}`（**7 基团完全唯一可分**）。

---

## 三、九项口径争议与逐项交叉核验详情

### 1. `La`（$Z=57$）的族归属及 `P02` 周期定义澄清
- **`La` 原始事实与已定约定**：NIST ASD 直接核实 `La` 基态组态为 `[Xe].5d.6s2`（无 $4f$ 电子）。本集 `52` 个 A/B 元素中 **`La` 是唯一第 6 周期 f 区入口元素（无 `Ce–Lu`）**；团队已确定将 `La` 统一归入 `group_iupac = 3` 并注明分类约定（CSV 中同时记录 `block_convention = f_series_or_d_slot` 与 `inner_4f_electrons = 0`，不将说明文字直接喂入模型）。
- **`P02` 周期的严谨定义修正**：`period` 应严谨表述为**元素在 IUPAC 标准元素周期表中的横行周期序数（整数 `2–6`）**，不可简单定义为“基态原子最高占据电子主量子层”——因为个别电子结构反常元素如 **`Pd` ($Z=46$)**，NIST 实测基态为 `[Kr].4d10`（`outer_s = 0`，实际最高占据主壳层仅 `n=4`），而在标准周期表中仍位于第 **`5`** 周期。

### 2. CIAAW 标准原子量（`P04`）官方最新精度更新与区间口径
直接抓取比对 `ciaaw.org` 实时官方标准表与简表（`atomic-weights.htm` / `abridged-atomic-weights.htm`），发现较早期快照与 `mendeleev` 数据库存在多项正式精度修订与数值更新：
- **精度与数值变化**：`Hf = 178.486(6)`（较旧值 `178.49` 更新）、`Rh = 102.90549(2)`（较 `102.9055` 更新）、`Zr = 91.222(3)`（较 `91.224` 更新）、`Tl = [204.382, 204.385]`（标准区间已细分至三位小数；简表单值为 `204.38 ± 0.01`）、`Pb = [206.14, 207.94]`（简表单值 `207.2 ± 1.1`）、`Te = 127.60(3)`（单值非区间）；另 `F (18.998403162)`, `Al (26.9815384)`, `Sc (44.955907)`, `Mn (54.938043)`, `Y (88.905838)`, `Au (196.966570)` 亦已同步更新至当前 CIAAW 精度。
- **9 个官方区间元素**：`Li, B, Mg, Si, Tl, Pb`（A/B 位 6 个）及 `N, O, S`（X 位 3 个）。CSV 中分列保存原始文本 `atomic_weight_ciaaw_raw`、常规/标准列 `atomic_weight_conventional_or_std`、以及完整 `56/56` 的 **`atomic_weight_ciaaw_abridged`** 简表推荐单值，供选用 `P04` 时统一对齐单一口径。

### 3. Pauling 电负性（`P05`）双版本并行与第 6 周期 `Z >= 74` 分歧实测
交叉对比揭示 **`mendeleev_elements.csv` (`en_pauling`) 并非整表使用 Allred (1961)**：
- **`Z <= 52`**：两表逐元素 **0 差异**（均采用 Allred 1961 对 `Ga, Ge, As, Mo, In, Sn, Sb` 等的修订值）。
- **`Z >= 74`（7 个重元素明显分歧）**：`mendeleev` 从钨开始回退采用 Pauling (1960) 原值，而 Allred (1961) / CRC 热化学表明显不同：
  - `W`: `2.36` (Allred) vs `1.7` (`mendeleev`/Pauling)
  - `Pt`: `2.28` vs `2.2`
  - `Au`: `2.54` vs `2.4`
  - `Hg`: `2.00` vs `1.9`
  - `Tl`: `1.62` ($\text{Tl(I)}$; 另 $\text{Tl(III)} = 2.04$) vs `1.8` (`mendeleev`/Pauling)
  - `Pb`: `2.33` ($\text{Pb(IV)}$; 另 $\text{Pb(II)} = 1.87$) vs `1.8` (`mendeleev`/Pauling)
  - `Bi`: `2.02` vs `1.9`
- **落盘处理**：CSV **同时保留 `pauling_en_allred1961` 与 `pauling_en_mendeleev` 两列** 及 `pauling_en_convention_note`，防止不知情情况下发生混表。

### 4. 第一电离能（`P06`）NIST ASD 精密光谱全量校验
通过 `nist_asd_ie.csv` 直接校验全集 **`56/56`**，与 NIST 精密光谱值误差均 `< 0.001 eV`，修正常见二手网站对 `Hf`（误作 `6.65`）、`Ta`（误作 `7.89`）的旧估值；单位全部锁定 **`eV`**（例如 `Hf=6.8251 eV, Ta=7.5496 eV, La=5.5769 eV, W=7.8640 eV, Re=7.8335 eV, Os=8.4382 eV, Ir=8.9670 eV, Pt=8.9588 eV, Au=9.2256 eV`）。

### 5. Cordero (2008) 共价半径（`P07`）自旋分支与 `Ir` 锁定
已用 `mendeleev_elements.csv` (`covalent_radius_cordero`) 全量核对 **`56/56`**（0 差异）：
- 明确确认 `Ir = 141 pm`（属于 Cordero 2008 口径，而非 Pyykkö 2009 提出的 `137 pm`）；
- `Mn (139 / 161 / 150 pm)`、`Fe (132 / 152 / 142 pm)`、`Co (126 / 150 / 138 pm)` 分别拆列存放低自旋 (`ls`)、高自旋 (`hs`) 及中点 (`mid`)，推理阶段不得依据标签挑自旋，必须全集锁定三列之一。

### 6. `P08` 理论原子半径突破与三套体系对比（详报告另见专项文档）
- **Rahm et al. (2016 + 2017 Corrigendum) 第一手打通**：直接从 Rahmlab 官网获取原始 Excel 工作簿，以统一的孤立原子电子密度 $\rho = 0.001\,e/\text{bohr}^3$（PBE0/ANO-RCC/DKH2）定义实现 **`56/56` 100% 原生无缺失覆盖**，并已纳入 2017 年 *Chem. Eur. J.* 23, 4017 勘误对本集 **`Fe (226→237 pm)`、`Co (222→233 pm)`、`Ni (219→229 pm)`、`Zr (268→269 pm)`、`Ir (233→240 pm)`** 五个元素的修正；V2 仅取中性原子（`E=0`），规避了原表提及阳/阴离子表未对勘误的风险。
- **其他三体系局限明示**：Clementi (1963/1967) 仅 `55/56`（`La` 因基组限制缺失）；`mendeleev` `atomic_radius` 实为 Slater (1964) `5 pm` 步长经验值（`La = 195 pm`，严禁悄悄拼接给 Clementi）；Ghosh & Biswas (2002) 第 6 周期存在 `La 3.8102 Å -> Hf 1.0079 Å .. Au 0.7492 Å -> Hg 3.0656 Å` 非物理骤降，不予采纳。详情参见 [V2_P08_ATOMIC_RADIUS_VERIFICATION.md](file:///c:/Users/diana/Desktop/APMCM_D_Q1/independent_audit/V2_P08_ATOMIC_RADIUS_VERIFICATION.md)。

### 7. 基态电子构型、反常填充与 $d^{10}$ 价电子计数（`P09`）
- 结合 NIST ASD `Ground Shells (a)` 核实 `52` 个 A/B 元素中共有 **11 个反常填充元素**（`Cr, Cu, Nb, Mo, Ru, Rh, Pd [4d10 5s0], Ag, La [5d1 6s2], Pt [5d9 6s1], Au [5d10 6s1]`）。
- CSV 拆分输出 `outer_s_electrons`, `outer_p_electrons`, `outer_d_electrons`, `inner_4f_electrons`，以及闭壳层两种计数 `valence_electrons_incl_d10` vs `valence_electrons_active_excl_d10`。

---

## 四、团队数据口径决定与使用约束（区分已定 vs 待终锁）

1. **已确定口径**：`P01–P02`（IUPAC 标准值 + 上述 `P02` 严谨定义）、`P03`（`La=3` + 注明约定）、`P04`（`atomic_weight_ciaaw_abridged`）、`P05`（`pauling_en_allred1961`，论文须如实标注 1961 原刊 PDF 受付费墙限制及 `Z >= 74` 与 `mendeleev` 回退 Pauling 1960 之差异）、`P06`（NIST `first_ie_nist_eV`，单位 `eV`）、`P08`（Rahm 2016/2017 中性原子 `atomic_radius_rahm_pm`，单位 `pm`）。
2. **团队建议落实、待最终确认锁定的具体入模列（不开展大规模新搜集）**：
   - **`P07` 共价半径**：建议采用与 `mendeleev` 一致的 **`covalent_radius_cordero2008_mid_pm`**（`Mn=150, Fe=142, Co=138`；须同步保留原刊 PDF 付费墙核验边界说明）；
   - **`P09` 电子轨道属性**：建议采用 NIST 基态电子构型的 **`outer_s_electrons, outer_p_electrons, outer_d_electrons, inner_4f_electrons`** 亚层拆分（最终锁版时确认是否附带闭壳层价电子总和列）。
3. **数据使用强制约束**：
   - 所有训练、验证和预测使用同一静态版本文件（`SHA-256 = 94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84`）；
   - 不混用不同物理定义（禁拼 Clementi/Slater）或未经声明版本；不根据模型分数反向修改数据口径；严禁将来源说明、勘误备注、合规状态等元数据列直接作为模型特征输入。
