# Q2/Q3 QUBO Foundations — Literature and Repository Boundary

This note records foundational sources for binary quadratic optimization and constraint-to-penalty encodings. It is not yet a final literature review of the project's completed Q2/Q3 implementation.

## 1. Core sources

### Lucas (2014)
Andrew Lucas, “Ising formulations of many NP problems,” *Frontiers in Physics* 2 (2014), article 5. DOI: https://doi.org/10.3389/fphy.2014.00005

Open-access review covering mappings of NP-hard/NP-complete problems to Ising Hamiltonians. It shows how equality and inequality constraints can be represented by penalty Hamiltonians, discusses auxiliary binary variables for inequalities, and emphasizes choosing penalty coefficients so that violating a constraint cannot become energetically preferable to improving the objective. This is the primary theoretical source for explaining why one-hot constraints are squared and converted into quadratic penalties.

### Glover, Kochenberger & Du (2019)
Fred Glover, Gary Kochenberger, and Yu Du, “Quantum Bridge Analytics I: a tutorial on formulating and using QUBO models,” *4OR* 17 (2019), 335–371. DOI: https://doi.org/10.1007/s10288-019-00424-y

A tutorial/survey on QUBO as a unified model for combinatorial optimization and quantum/hybrid optimization. Use it to define the QUBO form, variable conventions, and the modeling workflow. It is a general optimization reference, not proof that a particular hardware backend provides a quantum speedup.

## 2. Four-dimensional comparison framework for Q2/Q3

- **Prior methods:** QUBO/Ising formulations and penalty-based constraint encoding.
- **Theoretical foundations:** binary decision variables, quadratic objective, one-hot constraints, penalty dominance, and energy-minimization interpretation.
- **Problem-specific adaptation:** the project encodes A/B or A/B/X candidate choices, combines candidate costs with one-hot constraints, and later connects the QUBO to the actual Kaiwu solving workflow. Exact final mapping must be sourced from the latest accepted code.
- **Empirical contribution:** report only verified matrix equivalence, feasible-solution checks, solver output, energy, constraint satisfaction, quantization and hardware precision audits from the final handoff.

## 3. Writing cautions

1. Do not claim quantum advantage merely because a QUBO or Ising representation is used.
2. Distinguish mathematical QUBO correctness from solver optimality and from hardware execution.
3. State the penalty coefficient rationale and show that feasible minima are preserved; do not rely on an arbitrary lambda without a bound or empirical verification.
4. State the exact binary-variable order and Q-matrix convention to avoid factor-of-two errors in off-diagonal terms.
5. If the final solver is classical simulated annealing or hybrid, name it accurately; do not call it quantum annealing unless the execution logs show that backend.
6. Separate exact enumeration on toy instances from full-scale optimization results.


## 4. Additional literature on finite precision

### Optimum-preserving parameter compression
Mücke, Gerlach and Piatkowski (2025) formalize how QUBO coefficient changes can preserve a set of minimizing binary vectors, derive allowable parameter-update bounds, and use greedy updates to reduce dynamic range. This is the strongest identified theoretical lead for testing coefficient compression on the project's matrix. It is not a drop-in routine: its guarantees require bounds for the actual QUBO instance and must preserve the full feasible optimum set.

### Precision after minor embedding
Ohno and Togawa (2026) emphasize that coefficient precision must be examined after minor embedding, including chain-strength effects. Their experiments are on D-Wave Advantage. The project must first determine the actual Kaiwu SPQC mapping pipeline; do not assume the same embedding or chain-strength controls.

### Penalty strength as an encoding design variable
Doucet et al. (2026) show on a Job Shop QUBO that weak penalties permit infeasible low-energy states, while overly strong penalties can suppress the effective objective scale. This supports sweeping penalty pairs and measuring feasibility, original-objective regret and coefficient resolution jointly.

### Alternative encodings and feasibility
Ceselli and Premoli (2023) compare different constraint encodings and show that QUBO solutions require post-solve feasibility checks. Their results support a controlled encoding comparison but do not directly prescribe a replacement for the project's one-hot encoding.

## 5. Evidence to check before writing

For final methods, record the mathematical equivalence, penalty bounds, legal and illegal states, original and transformed objectives, ranking after quantization, decoded regret, repeatability and comparable budgets. Use the [V2 paper evidence index](../../../handoff/final/paper/PAPER_EVIDENCE_INDEX.md) to locate the frozen evidence and explain the practical constraints of each backend.
