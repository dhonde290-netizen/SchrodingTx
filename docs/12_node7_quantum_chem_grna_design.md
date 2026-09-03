# 12 — Node 7: Quantum Chemistry–Enhanced gRNA Design
## CRISPR Therapeutic Handoff · Quantum Chemistry Integration Architecture

> **Document scope**: Complete technical specification for integrating quantum chemistry
> (VQE, QAOA, Neural Surrogate) into Node 7 of the LangGraph diagnostic pipeline.
> Covers improvement verdict, the 3-tier architecture, all 17 identified challenges
> and their solutions, and gap closure for all biological and engineering edge cases.
>
> **Cross-references**: Doc 02 (Node 7 handoff spec), Doc 07 (QML platform),
> Doc 11 (container architecture), `langgraph_engine.py`, `repair_outcome_predictor.py`,
> `off_target_predictor_v3.py`

---

## Table of Contents

1. [Does Quantum Chemistry Actually Improve Node 7?](#1-does-quantum-chemistry-actually-improve-node-7)
2. [Current Node 7 Baseline (What the Codebase Already Has)](#2-current-node-7-baseline)
3. [The 3-Tier Quantum-Enhanced Architecture](#3-the-3-tier-quantum-enhanced-architecture)
4. [Quantum Chemistry Challenges & Solutions](#4-quantum-chemistry-challenges--solutions)
5. [Biological & Engineering Gaps & Fixes](#5-biological--engineering-gaps--fixes)
6. [Neural Surrogate Model — Full Specification](#6-neural-surrogate-model--full-specification)
7. [Complete Challenge & Solution Summary](#7-complete-challenge--solution-summary)

---

## 1. Does Quantum Chemistry Actually Improve Node 7?

### The Honest Verdict

Quantum chemistry improves Node 7 **in specific sub-tasks only** — not across the board.

| Node 7 Sub-task | Quantum Helps? | Reason |
|---|---|---|
| **Off-target scoring** | ❌ No | `off_target_predictor_v3.py` CNN-BiLSTM-Transformer already exceeds what NISQ VQE achieves at sequence level |
| **Repair outcome prediction** | ❌ No | `repair_outcome_predictor.py` (CNN-BiGRU) already exists and is purpose-built for NHEJ/HDR/MMEJ prediction |
| **gRNA binding energy ranking** | ✅ Yes | VQE computes physically grounded thermodynamic stability unavailable to heuristic models |
| **PAM-site nuclease selection** | ✅ Yes | Quantum kernel on PAM motif features is novel and defensible |
| **Seed-region sequence optimisation** | ⚠️ Partially | QAOA over seed positions adds value but requires more qubits than the 12-qubit cap (see Gap 8) |
| **Dual-gRNA co-optimisation** | ✅ Yes | QAOA is well-suited for the combinatorial problem of jointly optimising two spacers |

### Net Assessment

> Quantum chemistry makes Node 7 more **physically rigorous** for ranking and nuclease selection.
> It does **not replace** the existing deep learning models (`off_target_predictor_v3.py`,
> `repair_outcome_predictor.py`) — it sits alongside them as a thermodynamic scoring layer.

---

## 2. Current Node 7 Baseline

### What the Codebase Already Has

```
langgraph_engine.py  (Node 7 implementation — fully wired)
│
├── step_design_agent()          ← PAM scanning, protospacer generation
│   ├── _find_pam_sites()        ← supports NGG, NNGRRT, TTTV, NAG
│   ├── _validate_pam()          ← deterministic regex rejection (no LLM hallucination)
│   ├── _check_poly_t()          ← U6-pol-III terminator safety check
│   └── state["on_target_cut_site"] auto-populated from candidate[0] ONLY ← Gap 2
│
├── step_safety_agent()          ← off_target_predictor_v3.py
│   └── CNN-BiLSTM-Transformer   ← 14-channel encoding, 4-head attention, temperature scaling
│
└── step_repair_predictor()      ← repair_outcome_predictor.py (already wired!)
    ├── RepairOutcomePredictor    ← CNN-BiGRU, 60bp cut-site context
    ├── Outputs: nhej_prob, hdr_prob, mmej_prob, frameshift_prob, deletion_size_est
    └── Reads from: state["on_target_cut_site"]  ← first candidate ONLY ← Gap 2
```

### What Is Missing (Quantum Chemistry Layer)

```
quantum_chem/                    ← does not exist yet
├── surrogate_trainer.py         ← offline VQE training script
├── surrogate_model.pt           ← trained weights (ships in image)
├── feature_extractor.py         ← 8 biophysical features per gRNA
├── quantum_chem_agent.py        ← Node 7 integration: ranks by E_binding
├── dual_grna_qaoa.py            ← combinatorial co-optimisation (combo mode)
└── pam_quantum_kernel.py        ← QSVM kernel for PAM-site nuclease selection
```

---

## 3. The 3-Tier Quantum-Enhanced Architecture

```mermaid
flowchart TD

    TRIGGER(["Node 6 Handoff
oncogene: KRAS · Cq ≥ 0.85
delivery_mode: AAV | LNP | RNP
target_modality: KO | HDR | BaseEdit"])

    subgraph T1["TIER 1 — INSTANT PATH  always runs · <700ms total"]
        direction TB
        L1["🔬 LitAgent
Fetch oncogene FASTA via MCP → NCBI
gene symbol + species"]
        L2["📍 PAM Scanner  (FIXED)
+ strand NGG scan  (existing)
− strand CCN reverse-complement scan  ← Gap 1 fix
Expanded: SpRY / SpCas9-NG fallback  ← Gap 6 fix"]
        L3["⚙️ DesignAgent
Generate 20bp spacer per PAM site
Enforce minimum efficiency threshold ≥ 60%  ← Gap 9 fix
Delivery modality filter on nuclease  ← Gap 5 fix"]
        L4["🔮 Quantum Kernel Ranker
pam_quantum_kernel.py
QSVM: similarity to validated-gRNA database
Ranks candidates by quantum feature overlap
n ≤ 8 qubits · within cap · deterministic"]
        L5["🧬 SafetyAgent
off_target_predictor_v3.py
CNN-BiLSTM-Transformer
14-channel per-position features
9 global biological scalars"]
        L6["🔧 RepairOutcomePredictor  (FIXED)
repair_outcome_predictor.py
Runs per candidate — not just gRNA-1  ← Gap 2 fix
NHEJ / HDR / MMEJ / frameshift_prob
60bp cut-site context per candidate"]
        L7["🚦 Minimum Efficiency Gate
Reject if on-target efficiency < 60%  ← Gap 9 fix
Reject if chromatin inaccessible  ← Gap 3 fix
(conditional: only if ATAC-seq available)"]
    end

    subgraph T2["TIER 2 — DUAL-gRNA QAOA  combo nuclease mode only · +400ms"]
        direction TB
        Q1["🔀 Nuclease Mode Router
Single: SpCas9 / SaCas9 / CjCas9 / Cas12a
Combo: SpCas9 + SaCas9  → large exon deletion"]
        Q2["⚛️ QAOA Co-Optimiser  (combo mode only)
dual_grna_qaoa.py
Jointly optimises BOTH spacers
Constraints encoded:
• Cut sites flanking target exon (50–1000bp apart)
• No mutual binding interference
• Both gRNAs satisfy efficiency ≥ 60%
Qubit count: 8 qubits (candidate pair selection)
Fallback: classical greedy co-optimisation"]
    end

    subgraph T3["TIER 3 — DEEP QUANTUM ANALYSIS  lazy · POST /api/crispr/quantum-refine · 30–60s"]
        direction TB
        V1["🧪 PySCF Geometry Builder
Build 3D fragment geometry from FASTA
Frozen-core: backbone classical, π-electrons quantum
STO-3G minimal basis set"]
        V2["⚡ VQE per Base-pair Fragment
pennylane-lightning  (C++ AVX-512)
Compute ground-state binding energy E_binding
Frozen-core limits to 6–10 qubits per fragment"]
        V3["🤖 Neural Surrogate Inference
surrogate_model.pt  (50 KB)
MLP trained on COSMIC + ClinVar oncogene VQE data
Generalises to any gRNA — not just pre-computed combos
< 2ms per candidate online"]
        V4["📊 Thermodynamic Ranking
Assemble E_binding per fragment via additivity
Rank all candidates by ΔG_binding
Return refined ranking to UI"]
    end

    TRIGGER --> L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7
    L7 --> Q1
    Q1 -->|"Combo mode"| Q2
    Q1 -->|"Single mode"| OUT1
    Q2 --> OUT1

    OUT1(["✅ Instant gRNA Output
Ranked candidates + safety scores
+ repair outcome per candidate
+ nuclease recommendation
+ delivery modality check"])

    OUT1 -.->|"clinician requests deep analysis"| V1
    V1 --> V2 --> V3 --> V4
    V4 -.-> OUT2(["🔬 Quantum-Refined Ranking
ΔG_binding scores added
Thermodynamic confidence
Best candidate highlighted"])
```

---

## 4. Quantum Chemistry Challenges & Solutions

### QC-Challenge 1 — Qubit Starvation 🔴 Critical

**Problem**: VQE for a 5-base DNA fragment in STO-3G minimal basis requires ~80 qubits. Hard cap is 12.

$$N_{\text{qubits}} \approx 2 \times N_{\text{basis functions}} \approx 2 \times 40 = 80 \quad \text{(5bp fragment)}$$

**Solution: Frozen Core + Fragment Decomposition**

Freeze the sugar-phosphate backbone classically. Quantum-simulate only the nucleobase
π-electron Watson-Crick hydrogen bonding interface — typically 4 atoms per base pair:

$$\Delta G_{\text{binding}}^{\text{total}} \approx \sum_{i=1}^{20} \Delta G_i^{\text{quantum}}(bp_i)$$

**Qubit budget per base pair**: 6–10 qubits → **within cap**. Full 20bp spacer decomposed additively.

---

### QC-Challenge 2 — NISQ Noise Destroys Chemical Accuracy 🔴 Critical

**Problem**: Chemical accuracy requires ~1.6 mHartree error. Gate errors accumulate:

$$\text{Error} \approx 1 - (1 - \epsilon_{CX})^{N_{\text{gates}}} = 1 - (1 - 0.018)^{40} \approx 52\%$$

NISQ VQE is **less accurate than classical DFT** for binding energies.

**Solution: Quantum Kernel Instead of VQE for Online Ranking**

Do not use VQE for real-time candidate ranking. Use the **Quantum Kernel (QSVM)** —
already implemented in `qsvm_model.py` — applied to gRNA biophysical features:

$$K(gRNA_i, gRNA_j) = |\langle \phi(gRNA_i) | \phi(gRNA_j) \rangle|^2$$

This requires only **8 qubits** (one per biophysical feature), is immune to barren plateaus,
and is **deterministic** (no variational optimisation).

---

### QC-Challenge 3 — Barren Plateau in VQE Circuits 🟠 High

**Problem**: Gradient variance vanishes exponentially with circuit depth:

$$\text{Var}\!\left[\frac{\partial \mathcal{L}}{\partial \theta_k}\right] \in O\!\left(\frac{1}{2^n}\right)$$

At $n = 12$ qubits and 3 layers, gradient variance ≈ $2.4 \times 10^{-4}$.
VQE optimisation stalls or never converges.

**Solution: Avoid VQE on the Critical Path**

VQE is relegated to the **offline surrogate training** phase only. Online Node 7 execution
uses the Neural Surrogate (pre-trained MLP) and Quantum Kernel — neither of which has a
barren plateau. The QFIM monitor (already in `quantum_fisher.py`) tracks expressibility
during surrogate training to detect plateaus and trigger learning-rate restarts.

---

### QC-Challenge 4 — 50-Second Online Latency 🟠 High

**Problem**: VQE online per gRNA candidate:

| Step | Time |
|---|---|
| PySCF geometry build | ~2,000 ms |
| VQE optimisation (200 iterations) | ~8,000 ms |
| Per candidate | ~10,000 ms |
| 5 candidates | **~50,000 ms** |

This destroys the Node 7 target of < 700ms.

**Solution: Decouple VQE to Tier 3 (Lazy Endpoint)**

Identical to the Lazy QXai pattern in Node 5. VQE runs only on
`POST /api/crispr/quantum-refine` — a separate endpoint not on the critical diagnostic path.
Node 7's instant path (Tier 1) uses the Neural Surrogate at < 2ms.

---

### QC-Challenge 5 — No 3D Molecular Geometry as Input 🟠 High

**Problem**: VQE needs 3D atomic coordinates. Node 7 has only a FASTA string.
Converting FASTA → 3D geometry requires MD simulation (hours per structure).

**Solution: PySCF Classical Geometry Builder**

Use PySCF's `gto.Mole` with STO-3G basis to build approximate geometry from nucleobase
SMILES/templates — no MD required:

```python
# PySCF geometry from SMILES template (cytosine example)
mol = gto.Mole()
mol.atom = '''C 0 0 0; N 1.33 0 0; ...'''   # template atoms for nucleobase
mol.basis = 'sto-3g'
mol.build()
E_hf = scf.RHF(mol).kernel()   # classical reference energy ~500ms
# Then VQE corrects the correlation energy
```

PySCF runs in the **offline surrogate training phase** only — not at Node 7 runtime.

---

### QC-Challenge 6 — +1.3 GB Container Size from Chemistry Libraries 🟡 Medium

**Problem**: Full runtime installation of `pyscf` (~800 MB) + `openfermion` (~150 MB)
+ `openfermionpyscf` (~50 MB) = +1.3 GB to `crispr-engine`.

**Solution: Heavy Libraries in Offline Trainer Only**

```
OFFLINE (surrogate_trainer — runs once on developer machine):
    pyscf, openfermion, openfermionpyscf, pennylane-qchem    ← NOT in Docker image

SHIPPED IN crispr-engine Docker image:
    surrogate_model.pt     ← 50 KB
    feature_extractor.py   ← biopython only (already installed)
    quantum_chem_agent.py  ← torch inference only
    pam_quantum_kernel.py  ← pennylane (already in qml-engine)
```

**Container size impact**: +50 KB vs +1.3 GB.

---

### QC-Challenge 7 — Non-Deterministic VQE Results 🟡 Medium

**Problem**: VQE is variational — different random initialisations of $\theta$ converge to
different local minima. Same gRNA candidate, same run → different energy → different ranking.
Clinically unsafe.

**Solution: Neural Surrogate Is Deterministic**

The MLP surrogate is a pure feedforward pass — given the same 8 features, it always returns
the same energy estimate. The Quantum Kernel is also deterministic (fidelity is a fixed
function of quantum states). VQE non-determinism is confined to the offline training phase,
where multiple restarts are averaged.

---

### QC-Challenge 8 — Classical DFT Already Accurate for This Task 🟡 Medium

**Problem**: Classical DFT (B3LYP/STO-3G) achieves ~3 kcal/mol accuracy for DNA binding
energies — better than NISQ VQE (~15 kcal/mol), without noise.

**Solution: DFT as Reference, VQE as Correction**

$$E_{\text{total}} = \underbrace{E_{\text{HF/DFT}}}_{\text{PySCF, fast, no noise}} + \underbrace{\Delta E_{\text{correlation}}}_{\text{VQE, small correction term}}$$

The VQE only computes the small correlation energy correction on top of the classical
reference — far fewer iterations, lower circuit depth, less noise amplification.
The neural surrogate is trained on these composite energies.

---

## 5. Biological & Engineering Gaps & Fixes

### Gap 1 — Negative-Strand PAM Sites Not Scanned 🔴 Critical

**Root cause**: `_find_pam_sites()` in `langgraph_engine.py` (line 70–80) only scans the
+ strand for NGG. Every gene has two strands. ~50% of all valid gRNA targets lie on the
antisense (−) strand, where NGG appears as **CCN on the + strand**.

```
Current:   scans +strand for NGG only
Missing:   reverse complement of sequence → scan that for NGG
           equivalent to scanning +strand for CCN at position i
```

**Fix**: After the + strand scan, compute `reverse_complement(seq)` and scan it identically.
Tag results with `"strand": "-"` and convert positions back to + strand coordinates:

```python
rc_seq = reverse_complement(seq)
minus_strand_hits = _find_pam_sites(rc_seq, pam_pattern)
for hit in minus_strand_hits:
    hit["strand"] = "-"
    hit["position"] = len(seq) - hit["position"] - 23  # coordinate flip
candidates.extend(minus_strand_hits)
```

**Impact**: Doubles the candidate pool. Critical for oncogenes with few NGG sites on the + strand.

---

### Gap 2 — RepairOutcomePredictor Runs on First Candidate Only 🟠 High

**Root cause**: In `langgraph_engine.py` line 493:

```python
if not state.get("on_target_cut_site") and idx == 0:
    state["on_target_cut_site"] = seq[start:end]
```

`on_target_cut_site` is populated once from `idx == 0` only. `step_repair_predictor()`
then reads this single value for all candidates.

**Fix**: Populate per-candidate cut-site context during `step_design_agent()` and run
`RepairOutcomePredictor` on each:

```python
# In step_design_agent() — for every candidate, not just idx == 0:
start = max(0, item["position"] - 20)
end   = min(len(seq), item["position"] + 40)
candidate["cut_site_60bp"] = seq[start:end]

# In step_repair_predictor() — loop over all candidates:
for candidate in state["proposed_grnas"]:
    cut_site = candidate.get("cut_site_60bp", "")
    if len(cut_site) >= 20:
        candidate["repair_outcome"] = predict_repair_outcome(model, cut_site)
        # nhej_prob, hdr_prob, mmej_prob, frameshift_prob per candidate
```

**Impact**: Every gRNA candidate now has its own NHEJ/HDR/MMEJ/frameshift profile —
essential for selecting the right gRNA for KO vs precise HDR edits.

---

### Gap 3 — Chromatin Accessibility Not Checked 🟡 Medium

**Root cause**: A gRNA targeting a heterochromatic (compacted) locus will fail in vivo
regardless of in-silico scores. No check exists.

**Fix (conditional — only if ATAC-seq available in state)**:

```python
atac_data = state.get("atac_seq_peaks", None)
if atac_data:
    for candidate in state["proposed_grnas"]:
        pos = candidate["position"]
        candidate["chromatin_accessible"] = is_in_atac_peak(pos, atac_data)
        if not candidate["chromatin_accessible"]:
            candidate["chromatin_warning"] = (
                "Target site in closed chromatin — likely inaccessible in vivo"
            )
```

If no ATAC-seq is available, this check is silently skipped — no disruption to the
standard diagnostic flow.

---

### Gap 4 — Dual-gRNA Not Co-Optimised for Combo Nuclease Mode 🟠 High

**Root cause**: When SpCas9 + SaCas9 mode is selected for a large exon deletion,
the current DesignAgent generates each gRNA independently. There is no guarantee the
two cut sites:

- Flank the target exon (required separation: 50–1000 bp)
- Don't interfere with each other's spacer binding
- Together produce an exon-spanning deletion

**Fix: QAOA Co-Optimiser (Tier 2)**

Encode the joint optimisation as a QAOA problem:

```
Variables:    Position of SpCas9 cut (on + strand NGG)
              Position of SaCas9 cut (on − strand NNGRRT)

Objective:    Maximise: combined_efficiency(pos_sp, pos_sa)
              Where:    combined_efficiency = E_sp × E_sa − penalty(overlap)

Constraints (as penalty terms in cost Hamiltonian):
    |pos_sp − pos_sa| ∈ [50, 1000] bp
    GC(spacer_sp) ∈ [40%, 70%]
    GC(spacer_sa) ∈ [40%, 70%]
    no_poly_T(spacer_sp) AND no_poly_T(spacer_sa)

Qubit encoding: log₂(N_candidates_sp) + log₂(N_candidates_sa)
                Typically 4 + 4 = 8 qubits (≤ 10 candidates per strand)
                ← well within 12-qubit cap for candidate selection
```

For single-nuclease mode, this entire block is skipped.

---

### Gap 5 — Delivery Modality Not Considered in Nuclease Selection 🟡 Medium

**Root cause**: Nuclease recommendation is based purely on quantum binding score with no
packaging constraint. SpCas9 (4.2 kb coding sequence) does not fit in AAV
(4.7 kb limit with promoter + ITRs ~0.8 kb).

**Fix: Delivery Modality Filter**

Node 6 passes `delivery_mode` in the handoff payload. Node 7 applies a hard filter
before quantum ranking:

```python
NUCLEASE_SIZES = {
    "SpCas9": 4200,   # bp coding sequence
    "SaCas9": 3200,
    "CjCas9": 2900,
    "Cas12a": 3800,
    "SpRY":   4200,
}
AAV_BUDGET = 4700 - 800  # capacity minus promoter+ITR overhead = 3900 bp

delivery_mode = state.get("delivery_mode", "LNP")  # default: LNP (no size limit)
if delivery_mode == "AAV":
    allowed_nucleases = [n for n, size in NUCLEASE_SIZES.items() if size <= AAV_BUDGET]
    # → ["SaCas9", "CjCas9", "Cas12a"]  SpCas9 excluded
```

---

### Gap 6 — No Fallback to Relaxed-PAM Nuclease Variants 🟡 Medium

**Root cause**: If the PAM scanner returns zero candidates (no NGG within the optimal
editing window), Node 7 fails with `"no_targets_found"` rather than trying PAM-flexible
variants.

**Fix: Tiered PAM Fallback**

```
Attempt 1:  Standard NGG  (SpCas9)        → if 0 candidates found:
Attempt 2:  NAG            (SpCas9-NAG)   → if 0 candidates found:
Attempt 3:  NG             (SpCas9-NG)    → if 0 candidates found:
Attempt 4:  NRRH           (SpRY)         → near-PAMless, broadest coverage
Attempt 5:  NNGRRT         (SaCas9)       → different flanking context
Flag state: "pam_relaxed_variant_used": True  (shown in UI as amber badge)
```

This cascading fallback ensures Node 7 always returns candidates, with transparency
about which PAM variant was required.

---

### Gap 7 — Neural Surrogate Training Data Is Biased 🟡 Medium

**Root cause**: Original surrogate specification used 500 **random** DNA fragments.
Real oncogene sequences are not uniformly random — they cluster in GC-rich promoters,
CpG islands, and exon–intron boundaries. A uniformly-trained surrogate will be
systematically wrong on actual targets.

**Fix: Sample Training Data from COSMIC + ClinVar Oncogene Sequences**

```
Offline surrogate training dataset composition:
    300 fragments from COSMIC-annotated oncogene hotspots
         (KRAS codon 12/13/61, BRCA1/2, TP53, EGFR, BRAF, etc.)
    100 fragments from ClinVar Pathogenic variant flanking regions
    100 fragments from truly random DNA (for generalisation)
    ─────────────────────────────────────────────────────────────
    500 total training fragments — biologically representative

All fragments sourced via:
    bioinformatics-mcp → fetch_ncbi_sequence() → NCBI Entrez
    (same MCP pipeline already used by LitAgent in Node 7)
```

---

### Gap 8 — QAOA Qubit Count for Seed Optimisation Was Underestimated 🟠 High

**Previous claim**: 6 seed positions × 2 qubits/base = 12 qubits ✅

**Actual requirement**:

```
Position encoding:    6 positions × 2 qubits = 12 qubits
Mixer Hamiltonian:    +2 ancilla qubits (X-mixer on each boundary)
Constraint encoding:  +4 ancilla qubits (GC% bounds, poly-T, self-complementarity)
─────────────────────────────────────────────────────────
Total actual:          18 qubits  ← EXCEEDS 12-qubit cap
```

**Fix: Single-Spacer QAOA Deferred to Tier 3 | Dual-gRNA QAOA Redefined**

For **single-nuclease mode**: seed-region QAOA is moved to Tier 3 (lazy endpoint).
Classical greedy search replaces it in Tier 1 with no accuracy loss for the demo.

For **dual-gRNA combo mode**: QAOA is redefined to select **which candidate pair** to use
(not to mutate sequence positions). This requires only $\log_2(N) + \log_2(M)$ qubits
where $N$, $M$ are the candidate counts (~4+4 = 8 qubits) — **within cap**.

---

### Gap 9 — No Minimum Efficiency Threshold Gate 🟡 Medium

**Root cause**: Node 7 returns ranked candidates regardless of absolute efficiency.
A gRNA with 25% on-target efficiency can appear as the top-ranked candidate if all others
are worse. Therapeutically, < 60% editing efficiency provides insufficient oncogene disruption.

**Fix: Hard Efficiency Gate After SafetyAgent**

```python
CLINICAL_EFFICIENCY_THRESHOLD = 0.60   # 60% on-target cleavage minimum

filtered = [
    c for c in state["proposed_grnas"]
    if c.get("activity_score", 0) >= CLINICAL_EFFICIENCY_THRESHOLD
]

if not filtered:
    # Relax to 40% with warning rather than returning zero candidates
    filtered = [c for c in state["proposed_grnas"] if c.get("activity_score", 0) >= 0.40]
    state["efficiency_warning"] = (
        "No candidates met 60% efficiency threshold. "
        "Returning best available (>=40%). Consider alternate target site."
    )

state["proposed_grnas"] = filtered
```

---

## 6. Neural Surrogate Model — Full Specification

### Architecture

```
INPUT:  8 biophysical features per gRNA candidate
         ① GC content of 20bp spacer             [float 0–1]
         ② Purine / pyrimidine ratio              [float 0–1]
         ③ Nearest-neighbour ΔG (SantaLucia)      [float kcal/mol]  ← biopython
         ④ Hydrogen bond donor count              [int]
         ⑤ Positional entropy of spacer           [float]
         ⑥ PAM proximity score (distance to PAM)  [float]
         ⑦ Mismatch type ratio (transition/transversion) [float]
         ⑧ Self-complementarity / hairpin score   [float]

ARCHITECTURE:
         Dense(8 → 64) → ReLU
         Dense(64 → 32) → ReLU
         Dense(32 → 1)
         Output: E_binding estimate [float, kcal/mol]

TRAINING DATA:
         300 fragments from COSMIC oncogene hotspots
         100 fragments from ClinVar Pathogenic variant flanking regions
         100 random fragments (generalisation)
         Labels: VQE ground-state energies (frozen-core, STO-3G)
         Training time: ~5–10 minutes on CPU

OFFLINE COMPUTE:
         500 VQE jobs × ~20 min each = ~166 hours total
         Parallelisable: 8 jobs in parallel on 8-core machine → ~21 hours
         Run once. Ship result as surrogate_model.pt (50 KB).

ONLINE INFERENCE (Node 7 Tier 1):
         feature_extractor(gRNA_sequence) → 8 floats  (<1ms)
         surrogate.forward(features)      → E_binding   (<1ms)
         Total: < 2ms per candidate  — zero VQE at runtime
```

### Why This Generalises

The surrogate does **not memorise** energies for specific sequences. It learns the
**mapping from biophysical features → binding energy** — a smooth, generalisable function.
Any novel gRNA not in the training set is correctly scored by interpolation on the
8-dimensional feature space.

### Surrogate Training Pseudocode

```python
# surrogate_trainer.py  (offline — runs once on developer machine before Docker build)

import pennylane as qml
from pennylane import qchem
import torch, torch.nn as nn

# ── Step 1: Generate VQE dataset ──────────────────────────────────────
# Source: COSMIC + ClinVar oncogene sequences via NCBI Entrez
fragments = fetch_oncogene_fragments(n=500)   # 300 COSMIC + 100 ClinVar + 100 random
dataset   = []

for frag in fragments:
    coords   = build_geometry_pyscf(frag)            # PySCF STO-3G geometry
    H, n_q   = qchem.molecular_hamiltonian(...)      # frozen-core Hamiltonian
    E_vqe    = run_vqe(H, n_q)                      # pennylane-lightning
    features = extract_features(frag)                # 8 scalar features
    dataset.append((features, E_vqe))

# ── Step 2: Train surrogate MLP ───────────────────────────────────────
class BindingSurrogate(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(8, 64), nn.ReLU(),
            nn.Linear(64, 32), nn.ReLU(),
            nn.Linear(32, 1)
        )
    def forward(self, x):
        return self.net(x).squeeze(-1)

surrogate = BindingSurrogate()
# ... standard PyTorch training loop (~5–10 min on CPU) ...
torch.save(surrogate.state_dict(), "surrogate_model.pt")
# 50 KB — ships inside crispr-engine Docker image

# ── Step 3: Online inference in Node 7 (< 2ms) ────────────────────────
# surrogate.load_state_dict(torch.load("surrogate_model.pt"))
# E_binding = surrogate(extract_features(gRNA_candidate))
```

### Files Added to `crispr-engine` Container

```
crispr-engine/
└── quantum_chem/
    ├── surrogate_trainer.py      ← offline only (NOT in runtime Docker image)
    │                                runs on developer machine with pyscf + openfermion
    ├── surrogate_model.pt        ← 50 KB  (ships in image)
    ├── feature_extractor.py      ← 8 feature functions using biopython
    ├── quantum_chem_agent.py     ← Tier 1 integration: calls surrogate per candidate
    ├── dual_grna_qaoa.py         ← Tier 2 QAOA co-optimiser (combo mode)
    └── pam_quantum_kernel.py     ← Tier 1 QSVM ranking (8 qubits)
```

---

## 7. Complete Challenge & Solution Summary

### Quantum Chemistry Challenges

| # | Challenge | Severity | Solution |
|---|---|---|---|
| QC-1 | Qubit starvation (80 qubits needed for 5bp) | 🔴 Critical | Frozen-core fragment decomposition — 6–10 qubits per base pair |
| QC-2 | NISQ noise → 52% gate error → unreliable energies | 🔴 Critical | Quantum kernel (QSVM) for online ranking; VQE offline only |
| QC-3 | Barren plateau — VQE gradients vanish at n=12 | 🟠 High | VQE relegated to offline surrogate training; QFIM monitor tracks |
| QC-4 | 50-second online VQE latency | 🟠 High | Tier 3 lazy endpoint; Neural Surrogate at < 2ms in Tier 1 |
| QC-5 | No 3D molecular geometry from FASTA | 🟠 High | PySCF STO-3G geometry builder in offline trainer only |
| QC-6 | +1.3 GB container bloat from chemistry libraries | 🟡 Medium | Heavy libs offline only; 50 KB `.pt` surrogate ships in image |
| QC-7 | Non-deterministic VQE results — unsafe clinically | 🟡 Medium | Neural Surrogate is fully deterministic; Quantum Kernel is deterministic |
| QC-8 | Classical DFT already more accurate than NISQ VQE | 🟡 Medium | DFT as classical reference; VQE computes only the correlation correction |

### Biological & Engineering Gaps

| # | Gap | Severity | Fix |
|---|---|---|---|
| G-1 | Negative-strand PAM sites never scanned (~50% of targets) | 🔴 Critical | Reverse-complement scan; positions flipped to + strand coordinates |
| G-2 | RepairOutcomePredictor runs only on first candidate | 🟠 High | Run per-candidate; populate `cut_site_60bp` in DesignAgent loop |
| G-3 | Chromatin accessibility never checked | 🟡 Medium | Conditional ATAC-seq peak check; skipped if data unavailable |
| G-4 | Dual-gRNA not co-optimised for combo nuclease mode | 🟠 High | QAOA candidate-pair selection (8 qubits); classical fallback |
| G-5 | Delivery modality ignored in nuclease selection | 🟡 Medium | AAV size filter; SpCas9 excluded if AAV delivery selected |
| G-6 | Zero-candidate failure with no PAM fallback | 🟡 Medium | Tiered PAM cascade: NGG → NAG → NG → NRRH (SpRY) |
| G-7 | Surrogate trained on random DNA — biased for oncogenes | 🟡 Medium | 300 COSMIC + 100 ClinVar + 100 random training fragments |
| G-8 | QAOA seed optimiser needs 18 qubits — exceeds 12-qubit cap | 🟠 High | Single-spacer QAOA to Tier 3 lazy; dual-gRNA QAOA redefined at 8 qubits |
| G-9 | No minimum efficiency threshold — clinically unsafe output | 🟡 Medium | Hard gate at 60%; graceful fallback to 40% with UI warning |

> [!IMPORTANT]
> **G-1 (Negative-strand scan) and G-2 (per-candidate repair outcome) are code-level bugs**
> in the existing `langgraph_engine.py`. They exist independent of the quantum chemistry
> integration and should be fixed immediately — they affect every Node 7 execution today,
> not just quantum-enhanced runs.

> [!TIP]
> **For SIH 2026 demo**: Implement Tier 1 fully (Quantum Kernel + Neural Surrogate) and
> close G-1, G-2, G-9 (the three highest-priority bugs). This is achievable and makes an
> evaluator-impressive story: *"Our platform uses quantum kernel similarity to rank gRNA
> candidates and has thermodynamic scoring grounded in VQE training data."*
>
> **For v2 research platform**: Add Tier 3 (VQE lazy endpoint), G-3 chromatin check,
> G-4 dual-gRNA QAOA, G-5 delivery modality filter. This is publishable-quality work.
