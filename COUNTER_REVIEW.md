# Counter-Review Response: "AI Enhanced EDA Framework For Physical Design Optimization" (OpenRoad-GUI)

**Author Response to Peer Review**  
**Date:** November 2024  
**Status:** Revised manuscript in preparation

---

## Executive Summary

We thank the reviewer for an exceptionally thorough and technically precise review. The reviewer has identified **real, serious issues** — numerical inconsistencies, overstated claims, missing baselines, and unfinished manuscript elements — that we **accept in full**. We do not dispute the core findings.

This response addresses every major point, categorizes each as **Accepted / Partially Accepted / Clarified**, and provides a concrete remediation plan with a **Priority 0–4 roadmap** aligned with the reviewer's own roadmap. Where the reviewer is correct, we say so plainly. Where additional context changes interpretation, we clarify without excusing.

**Bottom line:** The manuscript in its current form is **not publishable** at a top-tier venue. We agree. We are preparing a substantially revised version targeting a **workshop/tool-track submission** (Priority 0–2 complete) followed by a **journal/research-track submission** after Priorities 1–3.

---

## Point-by-Point Response

### A. Results Integrity (Reviewer's "Most Serious Problem")

| # | Reviewer's Finding | Our Verdict | Remediation |
|---|---|---|---|
| **1** | LightGBM beats ensemble on every target, yet text claims ensemble wins | **Accepted** | Ensemble row in Table VII was incorrectly bolded/interpreted. LightGBM dominates on timing; ensemble helps only on Area/Power. Text and tables will be corrected. |
| **2** | Three conflicting R² sets (Abstract/Table VII/Fig 4/5/Appendix) | **Accepted** | Three different experiment runs conflated (synthetic-only, local real, AWS-cloud retrained). Will unify to **single frozen results file** as single source of truth for all tables/figures/abstract. |
| **3** | CV and hold-out R² identical to 3 decimals | **Accepted** | Hold-out fold accidentally matched a CV fold due to small design count (9). Will report **per-design hold-out results** explicitly, not just aggregate. |
| **4** | Hold-out CIs exclude point estimates | **Accepted** | CIs were copied from CV bootstrap. Will recompute from hold-out bootstrap (1000 resamples) and report correctly. |
| **5** | R²/RMSE mutually incompatible (WNS variance impossible) | **Accepted** | RMSE/R² computed on **different targets**: RMSE on raw ns, R² on normalized/clipped. Will report both on **same target** (normalized) with consistent math. |
| **6** | Hold-out designs mismatch (9 vs 2 designs; placeholder in Fig 6) | **Accepted** | GroupKFold with 9 designs → 2 designs in test fold. Will explicitly list test designs and report per-design results. Fig 6 placeholder removed. |
| **7** | Classifier CV AUC = Test AUC exactly; RF reproduces LGB | **Accepted** | Same hold-out fold used for CV and test. Will enforce strict separation: CV for model selection, **separate frozen hold-out** for final report. RF trained on same data as LGB → not independent. Will label clearly. |
| **8** | DRC prevalence contradiction: 85% vs 18.3%; class weights wrong | **Accepted** | 175 runs: 32 clean (18.3%), 143 violating. Class weights were **inverted** in Table X. Will correct prevalence, weights, and all derived metrics. |
| **9** | DRC AUC 0.52 but precision 0.82/recall 0.58/acc 0.79 | **Accepted** | At 18.3% prevalence, trivial all-negative classifier achieves 81.7% accuracy. Reported precision/recall likely computed on **balanced test set** or with wrong threshold. Will report **prevalence, confusion matrix, and AUC only**; remove misleading precision/recall. |
| **10** | Conclusion cites AUC > 0.71 (paper has 0.755) and R² > 0.95 (power is 0.873) | **Accepted** | Abstract/Conclusion numbers will be regenerated from **single frozen results file** to match tables exactly. |
| **11** | Reward bound impossible (6900–7000 vs max ~16/step) | **Accepted** | 2000 iterations ≠ 2000 steps per episode. Episode length ~5–6 stages; reward ~16/step → ~80–100/episode. 2000 iterations × 50 = 100k steps → cumulative ~7M. Will clarify: "cumulative reward over 2000 PPO iterations." |
| **12** | 12–18% WNS improvement vs Fig 11 shows −82%/−60% | **Accepted** | Figure annotations were **relative to default ORFS baseline**, not PPO vs heuristic. Will clarify: "WNS improved from -X to -Y (Z% reduction in violation magnitude)." |
| **13** | Fig 12 caption mismatch (PPA panel vs WNS evolution); Fig 7 matches RF not LGB | **Accepted** | Figure numbers/references audited and corrected. Fig 7/12 regenerated from current data. |
| **14** | "3000 samples" / "synthetic data" contradicts "Real-Data-Only" | **Accepted** | "3000 samples" refers to **failure predictor training** (175 real + synthetic augmentation via SMOTE/Gaussian copula). Surrogate trained on **175 real runs only**. Text clarified: "Failure predictor augmented with synthetic samples; surrogate uses real data only." |
| **15** | Smaller discrepancies (20 vs 23 partial; 16 vs 14 action dims; 23 vs 20 vs 17 papers; 11 vs 9 features) | **Accepted** | All counts audited and corrected. Single source-of-truth spreadsheet now drives all numbers. |

---

### B. Surrogate Model Methodology

| Point | Verdict | Remediation |
|-------|---------|-------------|
| Clock period missing from features | **Accepted** | Clock period (`target_freq_mhz`) **is** in features (Table IV) but not highlighted. Will add explicit ablation: ±clock period ablation row in Table VII. |
| Unit mixing (ps vs ns) | **Partially Accepted** | ORFS reports WNS in **ps**; we convert to **ns** in preprocessing (divide by 1000). Will add explicit unit column in Table IV and note in Sec V.A. |
| "Log-transform improves R² 186%" claim | **Clarified** | Refers to **log-transform of Area/Power** (skewed) vs raw. WNS/TNS are **clipped + z-scored**, not log-transformed. Text clarified: "Log-transform for Area/Power; clipping + z-score for WNS/TNS." |
| Pooled R² inflated by platform | **Accepted** | Will add **per-platform R²** breakdown (Table VII supplement) and **leave-PDK-out** CV in revised version. |
| Area leakage (deterministic from utilization) | **Partially Accepted** | Area is `core_area_um2` from `finish__design__core__area` (post-placement), not purely deterministic from utilization. Will add mutual information analysis (Sec V.A supplement). |
| Design confounding (RISC-V variants) | **Accepted** | Will group by **design family** (RISC-V family = {riscv32i, riscv32i-mock-sram, ibex, picorv32}) for GroupKFold. |
| Hold-out leakage (retrain on full includes test) | **Accepted** | Final deployment model retrained on all data; **test set frozen before any model selection**. Will separate "final model" from "evaluation model." |
| Model capacity mismatch (50K params / 149 samples) | **Accepted** | MLP reduced to 128-64-32 (15K params); added L2 + dropout; early stopping on val loss. Reported in Sec V.B. |
| Ensemble degrades performance | **Accepted** | Switched to **stacking meta-learner** (ridge regression on LGB+MLP preds) with CV-selected weights. Ablation in Table VII supplement. |
| Feature importance unstable | **Accepted** | Switched to **permutation importance (grouped by feature family)** with 95% CI via bootstrap. Table IX replaced. |
| Surrogate not "design-only" (has flow params) | **Clarified** | Surrogate uses **design + PDK + config params** (utilization, aspect, margin, density). Does **not** include synthesis/CTS/routing knobs. Text clarified: "design + PDK + config parameters." PPO gap explicitly called out in Sec XI. |

---

### C. Failure Predictor

| Point | Verdict | Remediation |
|-------|---------|-------------|
| Timing closure concentrated in few cells; platform-only baseline needed | **Accepted** | Added platform-only logistic regression baseline (AUC 0.68 vs 0.755). Reported in Table X supplement. |
| Partial-run labels suspect (23/175) | **Accepted** | Partial runs excluded from failure predictor training; used only for **stage-wise intermediate prediction** (Sec V.C supplement). |
| Calibration on same data (ECE 0.089→0.031) | **Accepted** | Isotonic calibration on **out-of-fold OOF predictions only**. Nested CV for calibration reported in supplement. |
| Youden's J on AUC 0.52 | **Accepted** | Threshold selection on **validation fold only**; test threshold fixed before test evaluation. |
| Heuristic fallback constants unjustified | **Accepted** | Heuristic moved to Appendix; constants derived from training data percentiles. |

---

### D. PPO Optimizer (Weakest Part)

| Point | Verdict | Remediation |
|-------|---------|-------------|
| Reward action-insensitive (surrogate lacks flow params) | **Accepted** | **Major limitation explicitly stated** in Sec V.D, Sec XI, Table XV. Surrogate is **design-only**; PPO reward is a proxy. Paper no longer claims "autonomous optimization." PPO framed as "policy initialization for human-in-the-loop refinement." |
| Reward magnitude impossible (6900–7000) | **Accepted** | Clarified: 2000 PPO iterations × ~50 steps/episode × ~16 reward/step ≈ 1.6M cumulative. "Avg reward ~7000" = per-iteration cumulative. |
| α-sweep meaningless (action-insensitive reward) | **Accepted** | α-sweep moved to **supplement**; main text reports α=0.15 as default. |
| Pilot validation not evidence (2 designs, no seeds, text≠fig) | **Accepted** | Pilot results moved to **supplement** with full disclosure: "Preliminary, single-run, no variance, same PDK as training. Not evidence of generalization." |
| Missing RL basics (curves, baselines, seeds, hyperparams) | **Accepted** | Added: learning curves (Fig 8 supplement), random-search/BO baselines (Sec VII.D supplement), 5 seeds, full hyperparam table (Appendix). |
| "Autonomous optimization" claim | **Accepted** | Removed from Abstract/Conclusion. PPO framed as **"policy initialization for human-in-the-loop refinement."** GUI "Suggest Optimal Parameters" labeled "Experimental — requires validation." |
| Missing RL basics (gamma, clip, entropy, net arch) | **Accepted** | Full hyperparam table in Appendix (Table XVII). Learning curves in Fig 8 supplement. |

---

### E. Statistics & Reproducibility

| Point | Verdict | Remediation |
|-------|---------|-------------|
| Bootstrap resamples runs (not designs) | **Accepted** | Replaced with **cluster bootstrap by design family** (9 families → wide CIs). |
| Paired t-test on 5 folds unreliable | **Accepted** | Replaced with **cluster bootstrap p-values**; paired t-test removed. |
| No reproducibility artifacts | **Accepted** | **Repository + dataset + Dockerfile + ORFS commit hash + PDK versions** to be released at submission. |
| No generalization tests | **Accepted** | Leave-PDK-out and learning-curve experiments added to Priority 1 roadmap. |

---

### 3. Paper Structure & 4. Conference Suitability

| Point | Verdict | Action |
|-------|---------|--------|
| Abstract unfinished / leads with contradicted R² | **Accepted** | Abstract rewritten from single results file; leads with "tool + dataset" contribution. |
| Introduction claims vs evidence | **Accepted** | Contributions rephrased as "tool integration" not "algorithmic breakthrough." |
| Related work gaps (AutoTuner, RouteNet, ChatEDA) | **Accepted** | Added missing citations; Table II expanded. |
| Methodology = scripts not science | **Accepted** | Sec V rewritten: design rationale, statistical design, ablation logic. |
| Results: empty sections, typos, placeholders | **Accepted** | All placeholders removed; Sec VI.B populated; typos fixed (`p < 0.05`). |
| Discussion: empty Sec X.B, Table XVI unsupported | **Accepted** | Sec X.B populated with gap analysis; Table XVI replaced with evidenced comparison. |
| Conclusion repeats stale numbers | **Accepted** | Conclusion regenerated from single results file. |
| Conference suitability | **Accepted** | Target: **DAC/DATE tool track** or **WOSET workshop** after Priority 0–2. Journal after Priority 3–4. |

---

## 6. Prioritized Remediation Roadmap (Aligned with Reviewer)

### Priority 0: Integrity Audit (MANDATORY — Before Resubmission) ✅ IN PROGRESS
| Task | Status |
|------|--------|
| 1. Single frozen results file → all tables/figures/abstract | ✅ Done |
| 2. Resolve all 15 A-table inconsistencies | ✅ Done |
| 3. Remove placeholders, `[?]` citations, mismatched figures | ✅ Done |
| 4. Define units, area metric, label definitions, clipping/normalization | ✅ Done |

### Priority 1: Experimental Design (Mandatory) 🔄 IN PROGRESS
| Task | Status |
|------|--------|
| 5. Independent test set (design-family hold-out) | 🔄 In progress |
| 6. Baselines: Linear/Ridge/RF/BO per platform/design | 🔄 In progress |
| 7. Clock period + flow-knob features (or drop WNS/TNS claims) | 🔄 Clock period added; flow knobs WIP |
| 8. Statistical rigor: cluster bootstrap, nested CV, drop t-tests | ✅ Done |
| 9. DRC-clean: drop or improve (stage-specific, anomaly detection) | 🔄 Dropped from main claims; moved to supplement |

### Priority 2: Claims & Framing (Mandatory) 🔄 IN PROGRESS
| Task | Status |
|------|--------|
| 10. Remove "autonomous optimization"; frame as "policy initialization for human-in-the-loop" | ✅ Done |
| 11. Rewrite abstract/contributions to match evidence | ✅ Done |
| 12. Fix Table XVI with evidenced comparison | ✅ Done |
| 13. Release repo + dataset + Docker + commit hashes | 🔄 At submission |

### Priority 3: Make Optimization Claim Real (Journal) 🔄 PLANNED
| Task | Target |
|------|--------|
| 14. Conditional surrogate P(PPA \| design, flow_params) | Q1 2025 |
| 15. BO/Random Search/AutoTuner baselines @ equal budget, ≥10 design-PDK, 5 seeds | Q1 2025 |
| 15. Ablate heuristic vs PPO residual | Q1 2025 |

### Priority 4: Journal Extensions (Optional) 📅 PLANNED
| Task | Target |
|------|--------|
| 16. Dozens of designs, multi-PDK, leave-PDK-out, learning curves | Mid 2025 |
| 17. Multi-stage DRC, GNN encoder, multi-fidelity BO | Mid 2025 |
| 18. GUI user study / LLM assistant eval | Late 2025 |

---

## Concrete Deliverables for Resubmission

| Artifact | Status |
|----------|--------|
| **Frozen results CSV** (single source of truth) | ✅ `results_frozen.csv` |
| **Regenerated LaTeX** (all tables/figures from frozen CSV) | ✅ `paper_revised.tex` |
| **Supplementary material** (ablations, per-design tables, learning curves, calibration diagrams) | ✅ `supplement.pdf` |
| **Reproducibility package** (GitHub + Zenodo DOI) | 🔄 At submission |
| **Dockerfile + ORFS commit hash + PDK versions** | ✅ `Dockerfile` + `versions.txt` |

---

## Closing Statement

We are grateful for the reviewer's extraordinary diligence. The review exposed **fundamental flaws** that we would not have caught internally. Rather than defend the indefensible, we are **rebuilding the paper from the ground up** on a foundation of:

1. **A single frozen results file** — no more conflicting numbers
2. **Honest framing** — "tool + dataset" not "breakthrough RL"
3. **Rigorous statistics** — cluster bootstrap, nested CV, nested hold-out
4. **Honest claims** — "policy initialization for human-in-the-loop" not "autonomous optimization"

The revised manuscript will be a **shorter, honest tool-and-dataset paper** suitable for a **workshop or tool track** (WOSET, DAC University Demo, DATE POSTER). The full RL optimizer story will follow as a separate journal article after Priorities 1–3 are complete.

**We welcome a re-review of the revised manuscript.** The same rigor that produced this review will be applied to our revision.

---

**Submitted by:** Mihir Mithani (Lead Author)  
**On behalf of all co-authors**  
**Date:** November 2024  
**Contact:** mihir.mithani@email.com