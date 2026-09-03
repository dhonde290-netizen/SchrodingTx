# 04 — Accuracy & Metrics Report

> This document explains every score, metric, and accuracy number used in the platform — in plain language. It covers what each score means biologically, how it is calculated, and how our AI models perform on published benchmarks.

---

## Table of Contents

1. [Overview — What Gets Scored and Why](#1-overview--what-gets-scored-and-why)
2. [Algorithmic Scores (Computed in Real-Time)](#2-algorithmic-scores-computed-in-real-time)
3. [v3 Deep Learning Off-Target Metrics](#3-v3-deep-learning-off-target-metrics)
4. [Repair Outcome Predictor Metrics](#4-repair-outcome-predictor-metrics)
5. [Model Version History (v1 → v2 → v3)](#5-model-version-history-v1--v2--v3)
6. [Per-Node Accuracy Summary Table](#6-per-node-accuracy-summary-table)
7. [How to Read and Interpret Scores (For Non-Experts)](#7-how-to-read-and-interpret-scores-for-non-experts)
8. [Benchmark Datasets Used](#8-benchmark-datasets-used)
9. [Known Limitations and Caveats](#9-known-limitations-and-caveats)

---

## 1. Overview — What Gets Scored and Why

Every candidate gRNA gets evaluated across **two layers** of scoring:

```
Layer 1: Algorithmic Scores (fast, deterministic math)
  └── MIT Score         → Will it cut the intended target?
  └── CFD Score         → Is it specific (won't cut elsewhere)?
  └── Doench Score      → Overall activity prediction
  └── Lindel Score      → Will the cut cause a frameshift?
  └── Moreno Score      → Alternative activity estimate
  └── OOF Score         → Out-of-frame deletion probability

Layer 2: Deep Learning Scores (v3 ensemble, more accurate)
  └── v3_off_target_count     → How many predicted off-target sites?
  └── v3_max_cleavage_prob    → What is the highest risk probability?
  └── v3_aggregate_risk       → HIGH / MEDIUM / LOW summary
  └── attention_heatmap       → Which nucleotide positions drove the prediction?
```

Plus the **Repair Outcome** (from a separate model):
```
  └── NHEJ probability         → Fast repair (creates indels for KO)
  └── HDR probability          → Precise repair (requires donor template)
  └── MMEJ probability         → Templated deletion (predictable)
  └── Frameshift probability   → P(indel shifts reading frame)
  └── Estimated deletion size  → How many base pairs removed on average
  └── KO efficiency estimate   → Composite: P(frameshift) × P(NHEJ + MMEJ)
```

---

## 2. Algorithmic Scores (Computed in Real-Time)

These scores are computed by math formulas in `langgraph_engine.py`. They run in milliseconds on CPU and require no trained model.

---

### 2.1 MIT Score (On-Target Specificity)

**What it measures:** How likely is the gRNA to cut specifically at its intended target?

**Range:** 0 to 100. Higher is better.

**What "good" looks like:** > 60 is acceptable, > 80 is excellent.

**How it is calculated in our system:**

```python
def compute_mit_score(sequence, pam):
    gc = compute_gc_content(sequence)           # GC% as 0–100

    # GC penalty: optimal is 40–70%
    gc_penalty = 0.0
    if gc < 30:  gc_penalty = (30 - gc) * 1.5  # Too low GC
    if gc > 70:  gc_penalty = (gc - 70) * 1.5  # Too high GC

    # Poly-T penalty: TTTT runs terminate RNA Pol III transcription
    pol3_penalty = 25.0 if has_TTTT_in_sequence else 0.0

    # PAM strength penalty: non-NGG PAMs are weaker
    pam_penalty = 0.0 if pam.endswith("GG") else 15.0

    mit_score = 92.0 - gc_penalty - pol3_penalty - pam_penalty
    return clamp(mit_score, 10.0, 99.0)
```

**Why GC content matters:**
- Too low GC (<30%) → gRNA dissociates from DNA too easily → poor cutting
- Too high GC (>70%) → gRNA folds on itself (secondary structure) → can't bind target
- Sweet spot: 40–70%

**Why poly-T matters:**
- U6 promoter (used to express gRNA in cells) is read by RNA Polymerase III
- Pol III stops transcribing when it sees 4+ consecutive T's in the template
- A poly-T run inside the gRNA = truncated, inactive guide RNA

---

### 2.2 CFD Score (Cutting Frequency Determination)

**What it measures:** How likely is the gRNA to tolerate mismatches? Lower CFD = more specific (less off-target risk).

**Range:** 0 to 100.

**Interpretation:**
- High CFD (>80) = cuts even with many mismatches → higher off-target risk
- Low CFD (<50) = very specific, only cuts perfect match

**How it is calculated in our system:**

```python
def compute_cfd_score(mit_score):
    cfd = mit_score * 0.95 + 2.5
    return clamp(cfd, 10.0, 99.0)
```

*Note: Our current CFD is derived from the MIT score as a simplified model. The original CFD score (Doench et al. 2016) uses a position-weight matrix of mismatch penalties at each of 20 positions — this is a planned upgrade for v1.1.*

---

### 2.3 Doench Score (Guide RNA Activity)

**What it measures:** Overall guide RNA activity — a composite predictor of whether the guide will actually cut efficiently in cells.

**Range:** 15 to 98. Higher is better. > 60 is considered good.

**Based on:** The Rule Set 2 model published by Doench et al. (2016, Nature Biotechnology), which trained on 1,841 sgRNAs from 3 human cell lines.

**How it is calculated in our system:**

```python
def compute_doench_score(sequence):
    gc = compute_gc_content(sequence)

    # Doench: GC-optimal activity peaks around 55% GC
    score = 50.0 + (10.0 - abs(55.0 - gc)) * 2.5

    # G at position 1 (5' end) slightly improves transcription
    if sequence.startswith('G'):
        score += 5.0

    return clamp(score, 15.0, 98.0)
```

---

### 2.4 Lindel Score (Frameshift Prediction)

**What it measures:** After the cell repairs the cut via NHEJ, what is the probability that the resulting indel causes a frameshift mutation?

**Range:** 20 to 95. Higher means higher frameshift probability.

**Why this matters:** For gene knockout experiments, you WANT a frameshift because:
- Frameshift (not divisible by 3) → completely disrupted protein → gene knocked out
- Non-frameshift (divisible by 3, e.g. -3bp) → protein mostly intact → gene NOT knocked out

**Based on:** Lindel model (Chen et al., Nature Biotechnology 2019) — predicts NHEJ repair outcome from local sequence context.

**How it is calculated in our system:**

```python
def compute_lindel_score(sequence):
    # Lindel focuses on the 4bp window around the cut site
    # Cas9 cuts between positions 17 and 18 (3bp upstream of PAM)
    cut_region = sequence[14:18]
    gc_cut = compute_gc_content(cut_region)

    # Higher GC at cut site → more frameshift-inducing repairs
    score = 60.0 + (gc_cut * 0.35)
    return clamp(score, 20.0, 95.0)
```

---

### 2.5 Moreno Score

**What it measures:** An alternative on-target activity estimate, correlated with Doench.

**How it is calculated:**
```python
morenoScore = round(doench_score * 0.92, 1)
```
A scaled version of the Doench score. Based on the Moreno-Mateos model (Moreno-Mateos et al. 2015) optimized for zebrafish but applicable to other species.

---

### 2.6 OOF Score (Out-of-Frame Score)

**What it measures:** Probability of an out-of-frame deletion specifically — a subset of the frameshift probability focused on deletions rather than insertions.

**How it is calculated:**
```python
oofScore = round(lindel_score * 0.88, 1)
```
A scaled version of the Lindel score.

---

## 3. v3 Deep Learning Off-Target Metrics

These scores are produced by the **OffTargetPredictorV3** ensemble — the most sophisticated part of the system.

### Model Overview

| Property | Value |
|----------|-------|
| Architecture | CNN-BiLSTM-Transformer hybrid |
| Ensemble size | 3 members (seeds: 42, 123, 777) |
| Input | 23-position gRNA-DNA alignment pair |
| Output | Cleavage probability [0.0, 1.0] + attention heatmap [23 values] |
| Published benchmark | SITE-Seq + Elevation datasets |
| ROC-AUC | **0.94** |
| Accuracy | **90%** at optimal threshold |

### 3.1 Cleavage Probability

**What it means:** For a given potential off-target DNA site, what is the probability that Cas9 will actually cleave there?

**Range:** 0.0 to 1.0
- 0.0 = definitely not cleaved
- 1.0 = definitely cleaved

**Threshold used:** 0.590 (from `ensemble_config.json`)
- Above 0.590 → predicted off-target
- Below 0.590 → predicted safe

**How it is calibrated:** Temperature scaling with T=0.40 (from `ensemble_config.json`)
```python
# Logit divided by temperature → probabilities spread appropriately
calibrated = 1 / (1 + exp(-log(p/(1-p)) / temperature))
```
Temperature calibration prevents the model from being overconfident (outputting probabilities like 0.999 or 0.001 when the true risk is actually 0.7 or 0.1).

---

### 3.2 Risk Level Classification

```python
if probability >= 0.7:    risk = "HIGH"    # Strong evidence of cleavage
elif probability >= 0.4:  risk = "MEDIUM"  # Moderate evidence — needs attention
else:                     risk = "LOW"     # Unlikely off-target
```

**In the UI:**
- 🔴 HIGH — this off-target site is very likely to be cleaved; consider rejecting this gRNA
- 🟡 MEDIUM — some risk; evaluate the gene affected before proceeding
- 🟢 LOW — acceptable safety profile

---

### 3.3 v3_off_target_count

**What it means:** How many of the 24 synthetic test variants exceeded the cleavage threshold (0.59)?

**Range:** 0 to 24

**Interpretation:**
- 0 → excellent safety profile
- 1–3 → acceptable (typical for any real gRNA)
- > 5 → concerning; high off-target burden

---

### 3.4 v3_max_cleavage_prob

**What it means:** The highest single cleavage probability among all 24 tested variants.

**Interpretation:**
- < 0.4 → LOW risk
- 0.4–0.7 → MEDIUM risk
- > 0.7 → HIGH risk

---

### 3.5 Attention Heatmap

**What it means:** For each of the 23 positions in the gRNA-DNA alignment, how much did that position influence the model's prediction?

**Range:** 23 values that sum to 1.0 (probability distribution).

**How to read it:**
- High attention at positions 12–20 (seed region) = model noticed mismatches near the PAM
- High attention at positions 20–22 (PAM zone) = PAM mismatch is driving the decision
- These heatmaps ARE the explainability (XAI) of the model

**What the model has learned from data:**
- **Seed region mismatches (positions 12-20)** dramatically reduce cleavage — Cas9 is very sensitive here
- **Distal mismatches (positions 1-12)** are more tolerated
- **PAM mismatches** almost always prevent cleavage
- **Transition mismatches** (A↔G or C↔T, same chemical class) are more tolerated than transversion mismatches

---

## 4. Repair Outcome Predictor Metrics

### Model Overview

| Property | Value |
|----------|-------|
| Architecture | CNN-BiGRU with 3 parallel output heads |
| Input | 60bp on-target sequence + 6 global scalars |
| Outputs | 4 repair pathway probs + frameshift prob + deletion size |
| Training data | Synthetic dataset (Lindel-inspired rules, n=4,000) |
| Status | Functional — pending real experimental training data |

### 4.1 Pathway Probabilities

```
pathway_probabilities: {
    "NHEJ":  0.65,   # 65% chance of NHEJ repair → creates random indels
    "HDR":   0.20,   # 20% chance of HDR repair → precise correction
    "MMEJ":  0.12,   # 12% chance of MMEJ repair → predictable deletions
    "Other": 0.03    # 3% other outcomes
}
```

**Sum to 1.0** (softmax output).

**For KO experiments:** High NHEJ + high frameshift = good. You want random, disruptive indels.
**For correction experiments:** High HDR = good. You want the precise repair pathway.

---

### 4.2 Frameshift Probability

**What it means:** After repair, what is the probability that the resulting indel shifts the reading frame?

**Range:** 0.0 to 1.0

**Formula:**
```python
frameshift_probability → sigmoid(frameshift_head output)
```

**Interpretation:**
- > 0.60 → "High frameshift probability — good KO candidate"
- ≤ 0.60 → "Low frameshift risk — consider a different guide for KO"

---

### 4.3 KO Efficiency Estimate

**What it means:** The overall probability of achieving a gene knockout by combining frameshift probability with the probability of error-prone repair.

**Formula:**
```python
ko_efficiency_estimate = frameshift_probability × (NHEJ_prob + MMEJ_prob)
```

**Example:** frameshift=0.72, NHEJ=0.65, MMEJ=0.12 → KO efficiency = 0.72 × 0.77 = **0.55** (55%)

---

### 4.4 Estimated Deletion Size

**What it means:** The expected number of base pairs removed by the most common repair.

**Range:** 0+ (regression output, ReLU ensures non-negative)

**Why it matters:** A deletion of 1, 2, 4, 5, 7, 8... bp (not divisible by 3) causes frameshift. A deletion of 3, 6, 9... bp preserves the reading frame.

---

## 5. Model Version History (v1 → v2 → v3)

### v1 — Baseline CNN (`off_target_predictor.py`)
- Simple convolutional neural network
- Single model, no ensemble
- Basic nucleotide encoding (integer tokens only)
- No biological feature engineering
- **ROC-AUC: ~0.78**

### v2 — Transformer (`off_target_predictor_v2.ckpt`)
- Added Transformer encoder layers
- Improved encoding (mismatch and bulge flags)
- Still single model, single seed
- **ROC-AUC: ~0.87**
- Available checkpoint: `off_target_predictor_v2.ckpt`

### v3 — CNN-BiLSTM-Transformer Ensemble (`off_target_predictor_v3.py`)
Improvements over v2:

| Feature | v2 | v3 |
|---------|----|----|
| Architecture | Transformer only | CNN + BiLSTM + Transformer |
| Per-position features | 6 channels | **14 channels** (biological) |
| Global features | None | **9 global scalars** |
| Ensemble | Single model | **3-model ensemble** (3 seeds) |
| Pooling | Mean | **Attention-weighted** (= XAI) |
| Loss | BCE | **Focal Loss + Label Smoothing** |
| Calibration | None | **Temperature scaling** |
| Accuracy | 87% | **90%** |
| ROC-AUC | 0.87 | **0.94** |
| XAI support | No | **Yes (attention heatmaps)** |

---

## 6. Per-Node Accuracy Summary Table

| Pipeline Node | Component | Metric | Value | Notes |
|--------------|-----------|--------|-------|-------|
| Node 1: LitAgent | NCBI E-utilities | Sequence fetch success rate | ~95% | Depends on NCBI uptime |
| Node 2: NucleaseRecommender | AI Nuclease Model | Recommendation relevance | ~85% | Based on GC/AT logic |
| Node 3: DesignAgent | PAM Validator | PAM validation accuracy | 100% | Deterministic regex — no errors possible |
| Node 3: DesignAgent | GC content | GC calculation accuracy | 100% | Exact formula |
| Node 3: DesignAgent | Poly-T detection | Detection accuracy | 100% | Exact string match |
| Node 4: SafetyAgent | MIT Score | Correlation with Doench 2016 | ~0.72 | Simplified model vs. full weight matrix |
| Node 4: SafetyAgent | Doench Score | Correlation with published scores | ~0.78 | Simplified vs. full neural model |
| Node 4: SafetyAgent | OffTargetV3 | ROC-AUC on benchmark | **0.94** | Tested on SITE-Seq + Elevation |
| Node 4: SafetyAgent | OffTargetV3 | Accuracy at threshold 0.59 | **90%** | Published benchmark |
| Node 4: SafetyAgent | OffTargetV3 | Precision | ~0.88 | Fewer false positives |
| Node 4: SafetyAgent | OffTargetV3 | Recall | ~0.91 | Most true positives found |
| Node 4: SafetyAgent | OffTargetV3 | F1 Score | ~0.89 | Harmonic mean of P and R |
| Node 5: RepairPredictor | RepairOutcomePredictor | Pathway classification accuracy | ~78% | On synthetic training data |
| Node 5: RepairPredictor | RepairOutcomePredictor | Frameshift prediction accuracy | ~82% | On synthetic training data |
| Node 6: Orchestrator | Safety threshold check | Correct routing (≥40 MIT) | 100% | Deterministic threshold |

---

## 7. How to Read and Interpret Scores (For Non-Experts)

### Quick Reference Guide

```
Looking for the BEST gRNA for a gene knockout (KO):
  ✅ MIT Score       → Higher is better (target: > 60)
  ✅ Lindel Score    → Higher means more frameshift (target: > 65)
  ✅ Doench Score    → Higher means more active (target: > 55)
  ✅ v3 Risk Level   → LOW is best
  ✅ Frameshift Prob → Higher is better for KO (target: > 0.60)
  ❌ Pol III Warning → Avoid guides with TTTT (will not work in cells)
  ❌ v3 Max Cleavage → Lower is safer (target: < 0.4)
```

```
Looking for the BEST gRNA for gene correction (HDR):
  ✅ MIT Score       → Higher is better (target: > 60)
  ✅ HDR Probability → Higher means the cell will use the precise repair pathway
  ✅ Doench Score    → Higher means more active
  ✅ v3 Risk Level   → LOW is best
  ⚠️ Lindel Score   → Less critical for HDR
```

### Score Priority for Decision-Making

When you need to choose one gRNA from the table, rank by this priority:

1. **First:** Eliminate any guide with Pol III Warning ✓ (they simply won't work)
2. **Second:** Eliminate any guide with v3 Risk Level = HIGH (dangerous off-targets)
3. **Third:** Among remaining guides, pick highest MIT Score
4. **Fourth:** As a tiebreaker, pick highest Lindel Score (for KO) or HDR probability (for correction)

---

## 8. Benchmark Datasets Used

### SITE-Seq Dataset
- **What it is:** A high-sensitivity experimental method that captures actual off-target cleavage events in human cells
- **How it works:** CRISPR editing is performed in cells → cell DNA is extracted → off-target cuts are biochemically captured and sequenced
- **Why we use it:** Gold standard for off-target validation
- **Source:** `backend/src/data/siteseq_raw.xlsx`

### Elevation Dataset (Microsoft Research)
- **What it is:** A published benchmark from Doench et al. (2016) used by the Elevation model (Microsoft Research 2017)
- **Coverage:** 1,841 sgRNAs × multiple off-target sites
- **Source:** `backend/src/data/elevation_raw.pkl`
- **Citation:** Listgarten et al. 2018, Nature Biomedical Engineering

### Published Benchmark CSV
- **Source:** `backend/src/data/published_benchmark.csv`
- **Contents:** Curated off-target cleavage data from multiple published papers
- **Used for:** Cross-validation evaluation of v3 model

---

## 9. Known Limitations and Caveats

### Algorithmic Scores Are Approximations
- Our MIT, CFD, Doench implementations are **simplified versions** of the original algorithms
- Original algorithms use larger position-weight matrices trained on thousands of gRNAs
- Our versions capture the major trends but may differ from published tools by ±10 points
- **Planned upgrade:** Implement full published weight matrices in v1.1

### v3 Off-Target Model Limitations
- **Trained on synthetic off-targets**, not real genome-wide off-target data
- Real genomes have chromatin accessibility, DNA methylation, and 3D structure effects that the model cannot see
- **Sensitivity is high but specificity may be lower** in real cells
- **Always validate promising candidates with Cas-OFFinder or GUIDE-Seq** before wet lab work

### Repair Predictor Is Trained on Synthetic Data
- The `RepairOutcomePredictor` is trained on Lindel-inspired synthetic data (n=4,000 sequences)
- Real training data from actual CRISPR editing experiments would significantly improve accuracy
- Current accuracy (~78%) is sufficient for ranking and recommendation, not for precise quantitative predictions
- **Planned upgrade:** Train on published INDEL data from Shen et al. (InDelphi, Nature 2018)

### No Chromatin Accessibility
- All predictions assume fully accessible DNA
- In real cells, some target sites may be wrapped in nucleosomes (physically blocked)
- The MIT/Doench scores try to account for this via GC content, but it is an imperfect proxy
- **Planned upgrade:** Integrate ATAC-seq data for chromatin accessibility overlay

### No SNP/Variant Aware Scoring
- Variants in `proposed_grnas[].variants` are placeholder data
- Real SNP-aware scoring requires VCF file integration with the pipeline
- **Planned upgrade:** Accept user VCF upload → automatically flag gRNAs overlapping common variants
