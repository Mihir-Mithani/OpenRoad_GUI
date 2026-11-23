# Literature Review — 2 Slides
## OpenRoad-GUI: ML-Enhanced EDA Workstation for RTL-to-GDSII Physical Design

---

## Slide 1: The Landscape & Our Position

### Six Approach Families in ML for Physical Design
| Family | Key Papers | Core Idea | Limitation |
|--------|------------|-----------|------------|
| **Surrogate + BO** | Kahng '18, Huang '21, Kahng '24 | GP/ML surrogates + acquisition | Black-box; poor cross-design transfer |
| **RL (DDPG/PPO)** | Mirhoseini '20, Mutar '26, Hsiao '26 | Sequential decision-making | Sample efficiency; cold start per design |
| **GNN** | Lu '22, Chen '25 | Netlist as graph; message passing | Over-smoothing; receptive field limits |
| **Differentiable Opt.** | Lu '23 (INSTA) | LSE for differentiable STA | Requires tool modification; not portable |
| **LLM/Agentic** | Ghose '26, Jiang '26 (CAPO) | LLM agents; certification | Grounding unclear; no formal guarantees |
| **Hybrid Offline-Online** | Hsiao '26 (FastTuner) | Offline PPA estimator + online RL | Surrogate-PPO loop not closed; single tech |

### The Cross-Stage Generalization Gap
No existing system achieves all five:
1. **Cross-Stage Unification** — Single model across all PD stages
2. **Cross-Technology Transfer** — Generalize 28nm→7nm→3nm
3. **Prediction-Optimization-Certification Loop** — Closed-loop integration
4. **Open-Source Reproducibility** — On ORFS with rigorous validation
5. **Instant Feedback + Long-Horizon** — Surrogate feedback + RL optimization

**Our Contribution**: First open-source, ORFS-native workstation integrating **all three** ML capabilities (surrogate + failure prediction + RL) with GUI + ONNX deployment — a practical systems integration, not an algorithmic breakthrough.

---

## Slide 2: Honest Gap Analysis — What We Achieved vs. What Remains

| Gap | Existing Work | OpenRoad-GUI Status | Mitigation Path |
|-----|---------------|---------------------|-----------------|
| **Surrogate-PPO Loop Closure** | FastTuner: offline surrogate not action-conditioned | ✗ Not closed | Conditional surrogate (hypernetworks) |
| **LLM Grounding** | ChatEDA/ORFS-agent: LLMs for high-level reasoning | ✗ Not integrated | Integrate ORFS-agent/CAPO layer |
| **Certification** | CAPO: K⁺/K⁻ trajectory validation | ✗ Not implemented | Adopt CAPO K⁺/K⁻ framework |
| **DRC Prediction** | Mutar '26: AUC 0.59; ours 0.52 | ~ Partial (AUC 0.52) | Stage-specific features; anomaly detection |
| **Flow-Parameter-Aware Surrogates** | FastTuner: GNN+params; we use handcrafted | ✗ Not implemented | Conditional surrogate P(PPA\|design, flow_params) |
| **Cross-Technology Transfer** | CAPO: A7/N45; FastTuner: 28nm only | ~ Partial | Domain adaptation / multi-fidelity |
| **Raw-Scale Timing Prediction** | All methods struggle (R²~0.2) | ~ Improved (0.2→0.79) | Log/normalized transforms; real data retraining |
| **Open-Source Reproducibility** | DSO.ai/FastTuner: proprietary/closed | ✅ Achieved | Expand benchmark suite |

### What We Actually Deliver (Honest Framing)
| ✅ **Delivered** | ❌ **Not Yet (Roadmap)** |
|-------------------|--------------------------|
| Open-source ORFS GUI with 3 ML components | Full surrogate-PPO loop closure |
| 175 real ORFS runs, 9 designs, 4 PDKs | DRC prediction (AUC 0.52 → needs work) |
| Surrogate R²: 0.66–0.99 (log/normalized) | Full PPO validation vs BO/Random/AutoTuner |
| Calibrated failure prediction (AUC 0.755) | Leave-PDK-out / cross-tech transfer |
| Trained PPO (2000 iters, α=0.2 best) | GNN encoder integration |
| ONNX export, <15ms inference, GUI | Distributed ORFS data collection |

**Honest Framing**: *"OpenRoad-GUI is a practical systems integration making ML-enhanced EDA usable today, while honestly characterizing the gaps that remain for the research community."* — Not a breakthrough RL optimizer, but a practical systems integration.

---

## Key Takeaway for Reviewers
> **"Integration > Algorithm"** — Our contribution is **systems engineering**: unifying surrogate modeling, failure prediction, and RL optimization into a deployable, open-source ORFS workstation. The ML components are standard (LightGBM, MLP, PPO); the novelty is the **systems integration** that makes ML-enhanced EDA usable *today* on real ORFS runs, with honest gap characterization for future work.
EOF