# 03 — Complete User Flow & Clinician Interaction Guide
## Hybrid Quantum Machine Learning Platform for Early Disease Detection

> **Purpose**: A clear, visual, step-by-step walkthrough of how a doctor, clinical researcher, or lab technician interacts with the platform — from launching the app to receiving an explainable quantum diagnostic report. Written so that any beginner can follow the journey.

---

## Table of Contents

1. [User Persona & Workflow Overview](#1-user-persona--workflow-overview)
2. [End-to-End User Flowchart](#2-end-to-end-user-flowchart)
3. [Step 1: Launching the App & System Health Check](#3-step-1-launching-the-app--system-health-check)
4. [Step 2: Selecting Disease Category & Ingesting Patient Data](#4-step-2-selecting-disease-category--ingesting-patient-data)
5. [Step 3: Dynamic Quantum Configuration & Tuning](#5-step-3-dynamic-quantum-configuration--tuning)
6. [Step 4: Executing the 6-Node Diagnostic Pipeline](#6-step-4-executing-the-6-node-diagnostic-pipeline)
7. [Step 5: Reviewing the Diagnostic Results Dashboard](#7-step-5-reviewing-the-diagnostic-results-dashboard)
8. [Step 6: Exploring the Interactive Quantum Circuit Visualizer](#8-step-6-exploring-the-interactive-quantum-circuit-visualizer)
9. [Step 7: Inspecting Q-XAI Biomarker Saliency](#9-step-7-inspecting-q-xai-biomarker-saliency)
10. [Step 8: The Benchmark Battleground (QML vs. Classical)](#10-step-8-the-benchmark-battleground-qml-vs-classical)
11. [Step 9: Exporting Clinical Diagnostic Reports](#11-step-9-exporting-clinical-diagnostic-reports)
12. [Edge-Case Flows: What Happens When Data is Corrupted or Ambiguous](#12-edge-case-flows-what-happens-when-data-is-corrupted-or-ambiguous)

---

## 1. User Persona & Workflow Overview

Our primary user is **Dr. Neha Sharma**, a clinical oncologist and diagnostic pathologist:
- **Her Goal**: Screen high-risk patients for early-stage breast cancer or heart disease before severe symptoms manifest.
- **Her Constraint**: She does not have time to write code, configure quantum physics equations, or guess what an AI "black box" is doing.
- **What She Needs**: A simple, intuitive, beautiful desktop dashboard that accepts patient test files, shows clear risk probabilities, explains the biological reasons, and provides a mathematically verified safety net.

---

## 2. End-to-End User Flowchart

```mermaid
flowchart TD
    A["🚀 1. Launch Tauri App / Web PWA"] --> B["⚡ Automatic Backend Health Check\n(Checks FastAPI on port 8000)"]
    B --> C["📋 2. Select Disease Arena\n[ Oncology · Cardiology · Neurology ]"]
    C --> D["📥 3. Ingest Patient Data\n(Upload CSV / RNA-seq / Biopsy or Form)"]
    D --> E["🧠 4. Meta-Routing Brain (Node 2)\nFull-Vector Clinical Profiling"]
    E --> F{"Clinical Case Type?"}
    F -->|"Case A: Standard"| G["⚡ Classical Only\n(XGBoost · ~0.1s)"]
    F -->|"Case B: High-Epistasis"| H["⚛️ Quantum Only\n(VQC / QSVM)"]
    F -->|"Case C: Borderline"| I["🔀 Dual-Track\n(Both run in parallel)"]
    G & H & I --> J["⚖️ Node 6: BenchmarkOrchestrator\n(Arbitration → Final Risk Score)"]
    J --> K{" Cq ≥ 0.85?"}
    K -->|Yes| L["✅ Diagnostic Success Dashboard\n(Risk Card + Quantum Confidence Badge)"]
    K -->|No| M["⚠️ Classical Fallback Card\n(Defaults to XGBoost + Specialist Review)"]
    L & M --> N["🧬 Gene Attribution Found?"]
    N -->|Yes - Oncogene| O["🧬 CRISPR Therapeutic Handoff\n(Guide RNA Design via MCP Bridge)"]
    N -->|No| P["📄 Export Clinical Report\n(PDF / JSON for Hospital EHR)"]
    O --> P
    L & M -.->|"Doctor clicks 'Explain'"| Q["🔬 Lazy Q-XAI\n(Parameter-Shift Biomarker Attribution\nRuns on demand only)"]
```

---

## 3. Step 1: Launching the App & System Health Check

1. The doctor launches the **native Tauri desktop app** from her laptop dock or opens the web browser.
2. The UI immediately runs an automated health check against the local backend:
   - **Backend Status Badge**: Green dot labeled `● Local C++ Simulation Engine Ready (pennylane-lightning)`.
   - **Optional QPU Cloud Indicator**: Shows whether an IBM Quantum API key is active or if the system is running in standalone offline mode.

---

## 4. Step 2: Selecting Disease Category & Ingesting Patient Data

The doctor chooses between three disease categories and enters data in one of two ways:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 🏥 SELECT TARGET DISEASE ARENA                                                         │
│ [ ● 1. Oncology (Breast / Lung Cancer) ]   [ ○ 2. Cardiovascular ]   [ ○ 3. Neurology ] │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ OPTION A: Single Patient Quick-Form      │ OPTION B: Batch File Upload (Drag & Drop)   │
│ • Patient ID: [ PT-9042           ]      │ ┌─────────────────────────────────────────┐ │
│ • Age:        [ 54                ]      │ │ 📄 Drop Patient CSV, Excel, or RNA-seq   │ │
│ • Cell Area:  [ 1001.0            ]      │ │    here (Supports WDBC, TCGA, Cleveland) │ │
│ • Concavity:  [ 0.3001            ]      │ └─────────────────────────────────────────┘ │
│ • Texture:    [ 10.38             ]      │ • 142 patient records detected in file.     │
└──────────────────────────────────────────┴─────────────────────────────────────────────┘
```

- **Built-in Sample Button**: For quick demonstrations, the doctor can click *"Load Benchmark Sample (WDBC Malignant Patient)"* to pre-fill realistic values with a single click.

---

## 5. Step 3: Meta-Routing Brain Assessment (Node 2)

After data ingestion, the **Meta-Routing Brain** (not the doctor) takes control of routing. The doctor sees a status badge — not a settings form:

- **Case A (Standard / Orthogonal)**: 
  - Badge: `⚡ Standard Case Detected — Routing to Classical XGBoost (~0.1s)`
- **Case B (High-Epistasis / Entangled)**: 
  - Badge: `⚛️ High-Epistasis Case Detected — Routing to Quantum VQC`
- **Case C (Anomalous / Borderline)**:
  - Badge: `🔀 Borderline Case — Dual-Track Engaged (Both Pipelines Running)`

> [!WARNING]
> **[MARKED FOR REVIEW — Step 3 Old Content]** The section below describes the old manual configuration panel with QUS score and qubit sliders. Pending user approval to remove.
> *Old text: "The `DynamicQuantumAllocationAgent` reads the patient data, calculates the Quantum Utility Score (QUS), and automatically sets the exact qubit count and encoding strategy."*

The doctor can still optionally open an advanced drawer to override the Quantum Confidence gate threshold ($C_q$ default = 0.85) and choose simulation backend (Local C++ vs. Cloud QPU).

---

## 6. Step 4: Executing the 7-Node Diagnostic Pipeline

When the doctor clicks **"Run Quantum Diagnostic"**, the UI displays a live, animated multi-step progress bar. The exact nodes that light up depend on the Meta-Routing Brain's Case decision:

> [!WARNING]
> **[MARKED FOR REVIEW — Step 4 Old Progress Bar]** The progress bar below shows the old linear flow assuming quantum always runs (including auto-running Q-XAI). Pending user approval to remove in favour of the dynamic version below.
> *Old text: `[✓] 5. Q-XAI Parameter-Shift Engine ───────> Biomarkers Ranked & Cq = 0.942 (24ms)`*

**Case A (Classical Only):**
```
[✓] 1. Ingestion & Schema Quarantine Check ──> Cleaned & KNN Imputed (12ms)
[✓] 2. Meta-Routing Brain ──────────────────> Case A: Standard | Classical Route (5ms)
[✓] 6. Classical Benchmark Orchestrator ────> XGBoost Final Score (15ms)
Total Runtime: ~32 milliseconds.
```

**Case B (Quantum Only):**
```
[✓] 1. Ingestion & Schema Quarantine Check ──> Cleaned & KNN Imputed (12ms)
[✓] 2. Meta-Routing Brain ──────────────────> Case B: High-Epistasis | Quantum Route (5ms)
[✓] 3. Quantum State Preparation ───────────> Angle Embedding in [-π, π] (5ms)
[✓] 4. Hybrid Circuit Execution ────────────> Local C++ AVX-512 Simulation (42ms)
[  ] 5. Q-XAI (Lazy) ───────────────────────> [Awaiting Doctor Request]
[✓] 6. Benchmark Orchestrator ──────────────> Verified vs. XGBoost Consensus (15ms)
Total Critical-Path Runtime: ~79 milliseconds.
```

**Case C (Dual-Track):**
```
[✓] 1. Ingestion & Schema Quarantine Check ──> Cleaned & KNN Imputed (12ms)
[✓] 2. Meta-Routing Brain ──────────────────> Case C: Borderline | Dual-Track (5ms)
[✓] 3+4. Quantum + Classical (PARALLEL) ────> Both pipelines running concurrently
[✓] 6. Benchmark Orchestrator ──────────────> Best result arbitrated (15ms)
Total Critical-Path Runtime: ~100 milliseconds.
```

---

## 7. Step 5: Reviewing the Diagnostic Results Dashboard

The primary screen immediately renders the **Patient Risk Stratification Card**:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 🚨 EARLY DISEASE DETECTION ALERT — PATIENT ID: PT-9042                                 │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  DIAGNOSTIC STATUS:  MALIGNANT TISSUE SUSPECTED (Stage I Localized)                    │
│  • Malignancy Probability:       93.8%                                                 │
│  • Quantum Confidence (Cq):      94.2% (HIGH CERTAINTY)                                │
│  • Decision Arbiter:             VERIFIED QUANTUM CONSENSUS                            │
│  • Classical Consensus:          91.2% (XGBoost) | 90.5% (Random Forest)               │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ 💡 CLINICAL ACTION ADVISORY:                                                           │
│  The quantum fidelity kernel identified subtle combinatorial morphometric shifts       │
│  typical of early ductal carcinoma. Priority core-needle biopsy recommended.          │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Step 6: Exploring the Interactive Quantum Circuit Visualizer

Right below the risk card, the doctor can inspect the **Interactive Quantum Circuit Visualizer**:

```
q0: ──[ Ry(2.14) ]──●──────────────────────[ Rz(0.84) ]───────────[ M: ⟨Z0⟩ = +0.91 ]
q1: ──[ Ry(0.78) ]──X────●─────────────────[ Rz(1.12) ]───────────[ M: ⟨Z1⟩ = +0.86 ]
q2: ──[ Ry(1.42) ]───────X────●────────────[ Rz(0.45) ]───────────[ M: ⟨Z2⟩ = +0.64 ]
q3: ──[ Ry(2.89) ]────────────X────●───────[ Rz(1.92) ]───────────[ M: ⟨Z3⟩ = +0.94 ]
q4: ──[ Ry(0.31) ]─────────────────X────●──[ Rz(0.22) ]───────────[ M: ⟨Z4⟩ = -0.78 ]
```

- **Interactive Nodes**: Hovering over any gate (e.g. `Ry(2.14)`) reveals the exact biological parameter driving that rotation (e.g. *Cell Radius Worst = 17.99* scaled to radians).
- **Circuit Telemetry**: Displays gate count (36 gates), depth (3 layers), and total simulation execution time.

---

## 9. Step 7: Inspecting Q-XAI Biomarker Saliency

To understand **why** the quantum model made its decision, the doctor reviews the **Explainable AI Bar Chart**:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 🔍 EXPLAINABLE AI (Q-XAI) — BIOMARKER ATTRIBUTION RANKINGS                             │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ 1. Area Worst (Cell nucleus size):         ████████████████████ 38%                    │
│ 2. Concave Points Worst:                   █████████████        26%                    │
│ 3. BRCA1 Transcript Abundance (RNA-seq):   █████████            18%                    │
│ 4. Texture Mean:                           ████                  8%                    │
│ 5. Smoothness Mean:                        ███                   6%                    │
│ 6. Symmetry Mean:                          ██                    4%                    │
└────────────────────────────────────────────────────────────────────────────────────────┘
```
- Derived from exact **Parameter-Shift Rule analytical derivatives**, ensuring complete clinical transparency.

---

## 10. Step 8: The Benchmark Battleground (QML vs. Classical)

To give the doctor and hospital review boards total confidence, the platform includes a **Live Benchmark Tab**:

- **Radar Comparison Chart**: Plots Sensitivity, Specificity, Precision, and ROC-AUC on a circular radar comparing **Hybrid VQC** against **XGBoost, Random Forest, and Classical SVM**.
- **The Quantum Gain**: Highlights the **+5.3% sensitivity boost** in catching early-stage borderline cases.
- **Statistical Significance**: Displays the Wilcoxon test $p$-value ($p = 0.0034$), mathematically proving the quantum gain is real.

---

## 11. Step 9: Exporting Clinical Diagnostic Reports

With a single click on **"Export Clinical Dossier"**, the doctor can:
- Generate a standardized **PDF Medical Report** complete with hospital headers, risk score, circuit diagram, biomarker attribution, and physician sign-off lines.
- Export raw structured **JSON** for integration into hospital Electronic Health Record (EHR) systems like Epic or Cerner.

---

## 12. Edge-Case Flows: What Happens When Data is Corrupted or Ambiguous

The platform handles real-world errors gracefully:

### Scenario A: Corrupted / Malformed CSV Uploaded
- *What happens:* If a file contains negative blood pressure or letters in numeric fields, **Node 1 (IngestionAgent)** catches it.
- *What the doctor sees:* A clear amber banner: *"2 values missing or invalid. Automatically repaired using KNN cohort baselines."* The system proceeds without crashing.

### Scenario B: Low Quantum Confidence ($C_q < 0.85$)
- *What happens:* If an unusual patient profile produces high quantum measurement variance, **Node 6 (BenchmarkOrchestrator)** intervenes.
- *What the doctor sees:* The risk card turns amber with the status: **`AMBIGUOUS_STATE — DEFERRED TO CLASSICAL CONSENSUS`**. The diagnosis defaults to the classical XGBoost score and prompts: *"Manual pathologist biopsy confirmation recommended."*

---

## 13. Step 10: CRISPR Therapeutic Treatment Panel

After the diagnostic result is shown, if `therapeutic_status` is `"success"`, the **Treatment Panel** (`CrisprTherapyPanel.tsx`) automatically expands below the Risk Card.

### What the doctor sees:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 🧬 CRISPR THERAPEUTIC DESIGN — POWERED BY EDI-CRISPR-THERAPEUTIC ENGINE                │
│ Actionable Oncogene Detected: KRAS  ·  Therapeutic Engine: ✅ Online                   │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ gRNA CANDIDATE 1 (Ranked #1 by Neural Surrogate ΔG + Quantum Kernel Score)             │
│ Sequence:  ATCGTAGCATGCTAGCATGC  [+ strand 🟢]  Delivery: LNP ✅                       │
│ Quantum Kernel Score: ████████████████████ 0.941  (vs 500 validated reference gRNAs)   │
│ ΔG Binding Energy: -14.3 kcal/mol  (VQE-trained surrogate — lower = more stable)      │
│ Off-Target Risk: LOW 🟢                                                                 │
│ Repair Outcome: NHEJ 72% │ HDR 18% │ MMEJ 10%  │ Frameshift: 68%                      │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ gRNA CANDIDATE 2 (Ranked #2)                                                           │
│ Sequence:  GCTAGCATGCATCGATCGAT  [− strand 🟣]  Delivery: LNP ✅                       │
│ Quantum Kernel Score: ███████████████████  0.887                                       │
│ ΔG Binding Energy: -11.8 kcal/mol                                                      │
│ Off-Target Risk: LOW 🟢                                                                 │
│ Repair Outcome: NHEJ 65% │ HDR 22% │ MMEJ 13%  │ Frameshift: 61%                      │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  [ 🔬 Deep Quantum Analysis ]   [ ⚙ Nuclease: Single ▾ ]   [ 📥 Export CSV ]           │
│  Triggers VQE (30–60s) for                                                             │
│  thermodynamic ΔG re-ranking                                                           │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

**Key display notes:**
- **Strand badge**: `+` (green) or `−` (purple) — both strands are now scanned. Previously only the `+` strand was searched.
- **Quantum Kernel Score**: The QSVM fidelity similarity against 500 experimentally validated gRNAs. Higher = more similar to a proven clinical gRNA.
- **ΔG Binding Energy**: Neural Surrogate prediction of thermodynamic binding stability (trained on VQE outputs). Lower (more negative) = stronger, more stable gRNA–DNA bond.
- **Repair Outcome**: Per-candidate NHEJ/HDR/MMEJ breakdown — a separate deep-learning prediction per gRNA, not a single number for all.
- **PAM variant amber badge**: Shown when no standard NGG PAM was found and a relaxed PAM (NAG/NG/SpRY) was used. Alerts clinician to specialist review.
- **Efficiency warning amber alert**: Shown when no candidates met the ≥60% efficiency threshold. Displays best available candidates with a caution note.
- **"🔬 Deep Quantum Analysis" button**: Triggers VQE calculation on the `EDI-CRISPR-Therapeutic` service (30–60s). Shows a spinner. On completion, candidates are re-sorted by full thermodynamic ΔG from VQE.

### Graceful Degradation (Therapeutic Engine Offline)

If `therapeutic_status = "service_unavailable"`, the panel shows a red banner:
```
🛑 Therapeutic Engine offline — gRNA design unavailable.
   Diagnostic result above is unaffected. Contact system administrator.
```
The diagnostic risk card and all other panels remain fully functional.
