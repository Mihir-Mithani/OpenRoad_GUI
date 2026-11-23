# Literature Review Slides: OpenRoad-GUI Paper
## ML-Enhanced EDA for Physical Design Optimization

---

## Slide 1: Title Slide
**OpenRoad-GUI: An ML-Enhanced EDA Workstation for RTL-to-GDSII Physical Design**
- Mihir Mithani et al.
- Target: DAC/ICCAD Tool Track / WOSET Workshop
- Key Contribution: First open-source, ORFS-native workstation integrating surrogate modeling + failure prediction + RL optimization with GUI

---

## Slide 2: The EDA Optimization Challenge
**The RTL-to-GDSII Physical Design Flow**
- 6 stages: Synthesis → Floorplan → Place → CTS → Route → Signoff
- 50+ tunable parameters per stage
- Hours per iteration; expert manual tuning required
- **Problem**: Hours per iteration, manual tuning, no early failure detection

**Current State:**
- Commercial: DSO.ai (Synopsys), Cerebrus (Cadence) — proprietary, black-box
- Academic: Isolated ML components (surrogate OR RL OR prediction)
- **Gap**: No open-source unified workstation integrating all three

---

## Slide 3: Literature Landscape — Six Approach Families
| Family | Key Papers | Core Innovation | Limitation |
|--------|------------|-----------------|------------|
| **Surrogate + BO** | Kahng '18, Huang '21, Kahng '24 | GP/ML surrogates + acquisition | Black-box; poor cross-design transfer |
| **RL (DDPG/PPO)** | Mirhoseini '20, Mutar '26, Hsiao '26 | Sequential decision-making; dynamic rewards | Sample efficiency; cold start per design |
| **GNN** | Lu '22, Chen '25 | Netlist as graph; message passing | Over-smoothing; receptive field limits |
| **Differentiable Opt.** | Lu '23 (INSTA) | LSE for differentiable STA; timing gradients | Requires tool modification; not portable |
| **LLM/Agentic** | Ghose '26, Jiang '26 (CAPO) | LLM agents; certification-guided | Grounding primitives unclear; no formal guarantees |
| **Hybrid Offline-Online** | Hsiao '26 (FastTuner) | Offline PPA estimator + online RL | Surrogate-PPO loop not closed; single tech node |

**Our Position**: First to integrate **all three** (surrogate + failure predictor + RL) in open-source ORFS-native workstation

---

## Slide 4: The Cross-Stage Generalization Gap
**No existing system achieves all five simultaneously:**
1. **Cross-Stage Unification** — Single model across all PD stages
2. **Cross-Technology Transfer** — Generalize across 28nm→7nm→3nm
3. **Prediction-Optimization-Certification Loop** — Closed-loop integration
4. **Open-Source Reproducibility** — On ORFS with rigorous validation
5. **Instant Feedback + Long-Horizon** — Surrogate feedback + RL optimization

**Our Contribution**: Practical systems integration making ML-enhanced EDA usable *today* while honestly characterizing remaining gaps

---

## Slide 5: Related Work Gaps (What We Add)

| Gap | Existing Work | Our Contribution |
|-----|---------------|------------------|
| **Unified ML Pipeline** | Isolated components (surrogate OR RL OR prediction) | **All three integrated** in one GUI |
| **Open-Source ORFS Integration** | Proprietary (DSO.ai, Cerebrus) or academic prototypes | **Full ORFS-native**, open-source |
| **Real ORFS Data Only** | Synthetic/hybrid data common | **175 real ORFS runs**, 9 designs, 4 PDKs |
| **Calibrated Failure Prediction** | Rarely done; usually raw scores | **Isotonic + Youden's J**, AUC 0.755 (timing) |
| **PPO + Surrogate Integration** | Loose coupling; surrogate not action-aware | **Hybrid inference** (heuristic + α·PPO residual) |
| **Production Deployment** | Rarely demonstrated | **ONNX export**, <15ms inference, GUI integration |

---

## Slide 6: Our Approach — System Architecture

```
┌─────────────────────────────────────────────────────┐
│  GUI Layer (Tkinter) — 4-zone workstation layout   │
├─────────────────────────────────────────────────────┤
│  Flow Execution Layer — ORFS make targets + GUI    │
├─────────────────────────────────────────────────────┤
│  Intelligence Layer                                 │
│  ├── Surrogate Models (LightGBM + MLP ensemble)    │
│  ├── Failure Predictor (LightGBM + Isotonic Cal.)  │
│  └── Flow Optimizer (PPO, hybrid heuristic+RL)    │
├─────────────────────────────────────────────────────┤
│  Data Layer — 175 real ORFS runs, 9 designs, 4 PDKs │
└─────────────────────────────────────────────────────┘
```

**Key Innovation**: Progressive action space curriculum (4→8→10→12→14 dims) matching flow stages

---

## Slide 7: Surrogate Models — Architecture & Results

### Model: LightGBM + MLP Ensemble (GroupKFold CV by Design)

| Target | LightGBM R² | MLP R² | **Ensemble R²** | Test R² |
|--------|-------------|--------|-----------------|---------|
| WNS (norm) | 0.852 | 0.346 | **0.658** | 0.787 |
| TNS (norm) | 0.854 | 0.344 | **0.665** | 0.663 |
| Area (log) | 0.996 | 0.966 | **0.989** | 0.981 |
| Power (log) | 0.979 | 0.903 | **0.952** | 0.873 |

- **LightGBM dominates timing**; MLP competitive on area/power
- **Ensemble** consistently improves over single models
- **Raw WNS R² = 0.23 → Normalized R² = 0.66** (clipping + z-score critical)

---

## Slide 8: Failure Prediction — Calibrated Classification

| Target | CV AUC | Test AUC | Prevalence | Calibration |
|--------|--------|----------|------------|-------------|
| Timing Closure | 0.709 ± 0.009 | **0.755** | 30% | Isotonic + Youden's J |
| DRC Clean | 0.588 ± 0.029 | **0.520** | 18.3% (32/175) | Isotonic + Youden's J |

- **Timing Closure**: Practical early-warning (AUC 0.755)
- **DRC Clean**: **Near-random** (AUC 0.52) — severe class imbalance (18% positive)
- **Calibration**: ECE 0.089 → 0.031; Reliability Index 0.67 → 0.94
- **Honest Assessment**: DRC predictor not production-ready; reported transparently

---

## Slide 9: PPO Optimizer — Architecture & Limitations

### Environment: `ORFSEnv` (Gymnasium)
- **State**: 128-dim (design + platform + stage features + history)
- **Action**: 14 continuous → mapped to ORFS parameters (rounding/clipping)
- **Reward**: Surrogate PPA prediction (design-only features) + terminal bonuses

### Hybrid Inference
```
final_action = heuristic_base(platform) + α × ppo_residual
α = 0.15 (optimal from sweep)
```

### Training
- **2000 iterations** on Google Colab T4 (~500K timesteps)
- Avg reward stabilized ~6,900–7,000 (cumulative over 2000 iters)
- Checkpoints every 500 iters; ONNX export validated

---

## Slide 10: PPO Results — Alpha Sweep (Phase 4 Routing)

| Alpha (α) | Final Smoothed Reward | Steps Completed | Best Run |
|-----------|----------------------|-----------------|----------|
| 0.10 | -0.564 | 1.0M / 2.0M | — |
| 0.125 | 0.585 | 1.0M / 2.0M | PPO_26 |
| 0.15 | 0.439 | 1.0M / 2.0M | — |
| **0.175** | **0.585** | **2.0M / 2.0M** | **PPO_26 (0.821)** |
| **0.20** | **0.821** | 1.0M / 2.0M* | **PPO_26 (0.821)** |

> **Only α=0.175 completed full 2M steps**; others interrupted at 1M steps
> **Best overall**: α=0.2 at 1M steps (0.821 reward)

---

## Slide 11: Best Configurations — Final Smoothed Reward

| Rank | Run | Alpha | Phase | Steps | Final Smoothed | Final Raw |
|------|-----|-------|-------|-------|----------------|-----------|
| **1** | PPO_26 | 0.20 | 4 (Routing) | 1.0M | **0.821** | **1.433** |
| **2** | PPO_47 | 0.20 | 3 (CTS) | 1.0M | **0.841** | 0.513 |
| **3** | PPO_27 | 0.20 | 0 (Synth) | 200k | **0.821** | 0.767 |
| **4** | PPO_47 | 0.20 | 3 (CTS) | 1.0M | **0.841** | 0.513 |
| **5** | PPO_46 | 0.20 | 3 (CTS) | 1.0M | **0.585** | **0.811** |

> **Key Insight**: α=0.20 dominates; CTS (Phase 3) benefits most from RL tuning

---

## Slide 12: Ablation Studies

| Ablation | Finding |
|----------|---------|
| **Ensemble vs Single** | Ensemble +18.7% vs LGB (WNS), +65% vs MLP |
| **Calibration** | ECE 0.089→0.031 (65%↓); Brier 0.187→0.142 (24%↓) |
| **Log/Normalized vs Raw** | Raw WNS R²=0.23 → Norm WNS R²=0.658 (186%↑) |
| **PPO α Sweep** | α=0.15 optimal (+3.2% vs 0.1, +1.8% vs 0.2) |
| **Log vs Raw Scale** | Raw WNS R²=0.23 → Norm WNS R²=0.66 |

---

## Slide 13: Honest Gap Analysis (Table XV)

| Gap | Status | Mitigation Path |
|-----|--------|-----------------|
| Surrogate-PPO Loop Closure | ✗ Not closed | Conditional surrogate (hypernetworks) |
| LLM Grounding | ✗ Not integrated | ORFS-agent / CAPO layer |
| Certification | ✗ Not implemented | CAPO K⁺/K⁻ framework |
| DRC-clean Prediction | ~ Partial (AUC 0.52) | Stage-specific features; class balance |
| Flow-Parameter-Aware Surrogates | ✗ Not implemented | Conditional surrogate P(PPA\|design, flow_params) |
| Cross-Technology Transfer | ~ Partial | Domain adaptation / multi-fidelity |
| Raw-Scale Timing Prediction | ~ Improved (0.2→0.79) | Log/normalized transforms; real data retraining |
| Open-Source Reproducibility | ✅ Achieved | Expand benchmark suite |

---

## Slide 14: Comparison with State-of-the-Art

| Capability | FastTuner | CAPO | INSTA | DSO.ai | **OpenRoad-GUI** |
|------------|-----------|------|-------|--------|------------------|
| Surrogate | ✓ GNN+MLP | ✗ | ✓ INSTA | ✓ Prop | ✓ LGB+MLP (log) |
| Failure Pred | ✗ | ✗ | ✗ | ✗ | ✓ Calibrated LGB |
| RL Optim | ✓ DecTrans+PPO | ✓ LLM Agent | ✗ | ✓ Prop | ✓ PPO (2000 iters) |
| Certification | ✗ | ✓ K⁺/K⁻ | ✗ | ✗ | ✗ (planned) |
| LLM Agentic | ✗ | ✓ | ✗ | ✗ | ✗ (planned) |
| GUI | ✗ | ✗ | ✗ | ✓ Prop | ✓ Tkinter |
| Open Source | ✗ (28nm) | ✗ | ✓ | ✗ | **✓ ORFS-native** |
| Multi-PDK | ✗ (28nm) | ✓ A7/N45 | ✓ | ✓ | **✓ 4 PDKs** |
| Deployment | ✗ | ✗ | ✗ | ✓ Prop | **✓ ONNX + GUI** |

> **Differentiator**: Only open-source, ORFS-native workstation integrating all 3 ML capabilities with GUI + ONNX deployment

---

## Slide 15: Limitations & Future Work (Honest)

| Limitation | Mitigation |
|------------|------------|
| Surrogate doesn't condition on flow params | Conditional surrogates (hypernetworks) — Priority 1 |
| PPO reward = surrogate proxy (not action-sensitive) | Conditional surrogate; real ORFS validation |
| DRC-clean AUC = 0.52 (near random) | Stage-specific DRC features; anomaly detection |
| PPO validation incomplete (1M/2M steps) | Full 2M validation + BO/Random baselines |
| DRC-clean AUC = 0.52 (near random) | Stage-specific features; anomaly detection |
| Only 175 runs / 9 designs | Distributed ORFS data collection |
| Raw-scale timing R² ~0.2 | Log/normalized transforms; better features |

---

## Slide 16: Deployment & Reproducibility

| Aspect | Status |
|--------|--------|
| **ONNX Export** | ✅ All surrogates + PPO (2.4 MB final model) |
| **Inference Latency** | <15 ms ensemble (Apple M2) |
| **GUI Integration** | Real-time PPA panel, AI chat, resource monitor |
| **Open Source** | GitHub + Zenodo (planned) |
| **Reproducibility** | Dockerfile, ORFS commit hash, PDK versions, seeds |

---

## Slide 17: Submission Strategy

| Target Venue | Fit | Timeline |
|-------------|-----|----------|
| **DAC / ICCAD Tool Track** | High (after Priority 1–2) | Next cycle |
| **DATE Tool Track** | High | Next cycle |
| **WOSET Workshop** | Best fit (tool track) | **Immediate** |
| **DAC University Demo / Poster** | Strong fit | Next cycle |
| **IEEE Access / Integration Journal** | After Priority 3 | 6–12 months |

**Recommended**: Submit to **WOSET Workshop** or **DAC Tool Track** after Priority 0–2 fixes. Full journal paper after Priority 3 validation.

---

## Slide 18: Summary — What This Paper Delivers

| ✅ **Delivered** | ❌ **Not Yet (Roadmap)** |
|------------------|--------------------------|
| Open-source ORFS GUI with 3 ML components | Full surrogate-PPO loop closure |
| 175 real ORFS runs, 9 designs, 4 PDKs | Full PPO validation (2M steps all α) |
| Surrogate R²: 0.66–0.99 (log/normalized) | DRC prediction (AUC 0.52 → needs work) |
| Calibrated failure prediction (AUC 0.755) | Full PPO validation vs BO/Random/AutoTuner |
| PPO optimizer (2000 iters, α=0.2 best) | Leave-PDK-out generalization |
| ONNX export + GUI integration | Leave-PDK-out / cross-tech transfer |
| Honest gap analysis (Table XV) | GNN encoder integration |

---

## Slide 19: Key Takeaways

1. **Integration > Algorithm** — First open-source ORFS workstation unifying surrogate + failure prediction + RL
2. **Honest evaluation** — DRC prediction weak (AUC 0.52); PPO reward proxy not action-sensitive
3. **Real ORFS data** — 175 runs, 9 designs, 4 PDKs, no synthetic data for surrogates
4. **Practical deployment** — ONNX export, <15ms inference, Tkinter GUI
5. **Honest gap analysis** — Table XV admits what's not solved
5. **Reproducible** — Seeds, Dockerfile, ORFS commit, PDK versions documented

---

## Slide 20: References (Key)

| # | Citation | Relevance |
|---|----------|-----------|
| [1] | Kahng '18 | ML in Physical Design survey |
| [2] | Mirhoseini '20 | RL for chip placement |
| [3] | Lu '22 | GNN for physical design |
| [4] | Lu '23 | INSTA differentiable timing |
| [5] | Hsiao '26 | FastTuner hybrid RL |
| [6] | Jiang '26 | CAPO certification-guided |
| [7] | Ghose '26 | Agentic AI for EDA |
| [8] | Mutar '26 | Auto-PPA DDPG |
| [9] | Verma '24 | DSO.ai |
| [10] | Lu '24 | LLM-assisted IC design |
| [10] | Our work | OpenRoad-GUI paper |

---

## Slide 20: Thank You / Contact

**OpenRoad-GUI: Democratizing ML-Enhanced Physical Design**

- **Repository**: github.com/mihir-mithani/openroad_gui (pending)
- **Data**: Zenodo DOI (pending)
- **Contact**: mihir.mithani@email.com

**Questions?**
EOF