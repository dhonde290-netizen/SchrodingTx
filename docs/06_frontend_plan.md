# 06 — Frontend Plan: Quantum Diagnostic Desktop & PWA
## Next.js 14 + Tailwind CSS + Tauri v2 Implementation Blueprint

> **Purpose**: The complete blueprint for building the user interface of the Hybrid Quantum Machine Learning Diagnostic Platform. Contains full specifications for every page, component, state store, circuit visualizer, and Tauri desktop integration.

---

## Table of Contents

1. [Frontend Vision & Design Principles](#1-frontend-vision--design-principles)
2. [Design System & Clinical Color Palette](#2-design-system--clinical-color-palette)
3. [Application Routes & Navigation Structure](#3-application-routes--navigation-structure)
4. [Component Library & Quantum Visualizers](#4-component-library--quantum-visualizers)
5. [Interactive Quantum Circuit Visualizer Specification](#5-interactive-quantum-circuit-visualizer-specification)
6. [API Client Layer (`src/lib/quantum_api.ts`)](#6-api-client-layer-srclibquantum_apits)
7. [Global State Management (Zustand / React Context)](#7-global-state-management-zustand--react-context)
8. [Tauri v2 Native Desktop Integration (Offline First)](#8-tauri-v2-native-desktop-integration-offline-first)
9. [Component File Structure](#9-component-file-structure)
10. [Build & Development Commands](#10-build--development-commands)
11. [Frontend Developer Sprint Checklist](#11-frontend-developer-sprint-checklist)

---

## 1. Frontend Vision & Design Principles

The frontend must satisfy three core clinical requirements:
1. **Zero Physics Jargon for Doctors**: A busy oncologist should not need to understand density matrices or complex vector spaces to interpret a cancer diagnosis.
2. **Interactive Transparency ("Show the Quantum Mechanics")**: For researchers and SIH evaluators, clicking on the circuit reveals exact gate angles, CNOT entanglement ladders, and biomarker mapping.
3. **Ultra-Lightweight & Offline-Capable**: Built as a native desktop application using **Tauri v2 + Rust** that runs with **$< 25\text{MB}$ of RAM**, functioning completely offline in rural healthcare clinics.

---

## 2. Design System & Clinical Color Palette

The interface supports both a **Cyber-Quantum Dark Mode** (default) and a **Clean Clinical Light Mode**:

```css
/* Cyber-Quantum Dark Theme (Default) */
:root, [data-theme="dark"] {
  --bg-main: #070b14;          /* Deep space quantum black */
  --bg-card: #0d1527;          /* Frosted glass panel background */
  --accent-cyan: #00F0FF;      /* Quantum coherence cyan */
  --accent-purple: #7928CA;    /* Entanglement purple */
  --risk-high: #FF0055;        /* Malignant / High Risk Crimson */
  --risk-low: #00E599;         /* Benign / Healthy Green */
  --risk-amber: #FFB800;       /* Ambiguous / Classical Fallback Amber */
  --border-glass: rgba(255, 255, 255, 0.08);
}

/* Clean Clinical Light Theme */
[data-theme="light"] {
  --bg-main: #f8fafc;          /* Clinical clean white */
  --bg-card: #ffffff;
  --accent-cyan: #0284c7;
  --accent-purple: #6d28d9;
  --risk-high: #dc2626;
  --risk-low: #16a34a;
  --risk-amber: #d97706;
  --border-glass: rgba(0, 0, 0, 0.08);
}
```

---

## 3. Application Routes & Navigation Structure

The application is organized into 4 primary views accessible via a sleek sidebar:

```
┌─────────────────┬──────────────────────────────────────────────────────────────────────┐
│ Route           │ Primary Purpose & Visual Features                                    │
├─────────────────┼──────────────────────────────────────────────────────────────────────┤
│ `/`             │ **Diagnostic Portal**: Disease selector, file drag-and-drop, patient │
│ (Dashboard)     │ risk card, and clinical recommendation.                              │
├─────────────────┼──────────────────────────────────────────────────────────────────────┤
│ `/circuit`      │ **Interactive Circuit Visualizer**: Live SVG rendering of qubits,     │
│                 │ parameterized rotation gates ($Ry, Rz$), and CNOT entanglement.      │
├─────────────────┼──────────────────────────────────────────────────────────────────────┤
│ `/benchmarks`   │ **Benchmark Battleground**: Side-by-side radar charts and live ROC   │
│                 │ curves comparing QML vs. XGBoost, Random Forest, and Classical SVM.  │
├─────────────────┼──────────────────────────────────────────────────────────────────────┤
│ `/history`      │ **Audit Log & Records**: Past patient scans, Q-XAI biomarker exports,│
│                 │ and PDF report downloads.                                            │
└─────────────────┴──────────────────────────────────────────────────────────────────────┘
```

---

## 4. Component Library & Quantum Visualizers

### 1. `DiseaseRiskCard.tsx` — Patient Stratification Badge
- Displays the primary diagnostic call: **MALIGNANT**, **BENIGN**, or **AMBIGUOUS**.
- Shows the **Quantum Confidence ($C_q$) Gauge**: An animated circular meter displaying certainty ($0\text{–}100\%$).
- Shows the **Decision Arbiter Badge**: `VERIFIED QUANTUM CONSENSUS` (Green) or `CLASSICAL FALLBACK ACTIVE` (Amber).
- **[NEW]** Shows the **Meta-Routing Case Badge** showing which path was taken:
  - `⚡ Case A: Standard → Classical Only`
  - `⚛️ Case B: High-Epistasis → Quantum VQC`
  - `🔀 Case C: Borderline → Dual-Track`

### 2. `QXaiHeatmap.tsx` — Biomarker Attribution Bar Chart (Lazy Loaded)
- **[UPDATED]** This component is **NOT** loaded automatically. It renders only after the doctor clicks **"Generate Biomarker Explanation"** button, triggering `POST /api/quantum/explain`.
- While loading, shows a skeleton animation with text: *"Computing 48 Parameter-Shift circuits..."*
- Renders horizontal animated bars showing the top clinical biomarkers driving the diagnosis.
- Tooltips display biological normal ranges (e.g. *Normal Cell Radius: 6.9 – 14.2 μm*).

### 3. `BenchmarkRadarChart.tsx` — Performance Comparison
- Uses Recharts or custom SVG to plot a 5-axis radar chart:
  - **Sensitivity (Recall)**
  - **Specificity**
  - **Precision**
  - **ROC-AUC**
  - **Sample Efficiency (Small N)**
- Overlays **Hybrid VQC (Cyan)** vs. **XGBoost (Orange)** vs. **Random Forest (Purple)**.

### 4. `PatientDataPortal.tsx` — Multi-Modal Ingestion Zone
- Drag-and-drop zone accepting `.csv`, `.xlsx`, or `.json` files.
- Automated validation badge showing: *"142 patient records validated · 0 corrupted rows"*.
- Quick-fill button: *"Load Sample Malignant WDBC Patient"*.

### 5. `CrisprTherapyPanel.tsx` — Treatment Panel (Updated for Doc 12 Output Shape)

Visible only when `therapeutic_status` is `"success"` or `"pam_relaxed"` in the diagnosis result.

**Status banners (top of panel):**
- 🟢 `pipeline_status: "success"` → Green banner: *"✅ gRNA candidates designed using standard NGG PAM"*
- 🟡 `pipeline_status: "pam_relaxed"` + `pam_variant_used: "NAG"` → Amber banner: *"⚠️ No NGG sites found — fallback to NAG PAM. Review with specialist."*
- 🔴 `therapeutic_status: "service_unavailable"` → Red banner: *"🛑 Therapeutic Engine offline — gRNA design unavailable. Diagnosis still valid."*
- 🟡 `efficiency_warning` present → Amber alert: *"⚠️ No candidates met 60% efficiency threshold. Showing best available (≥40%). Clinical review recommended."*

**gRNA Candidate Table** (per `therapeutic_guides[]` entry):

| UI Field | Data Source | Display |
|---|---|---|
| Sequence | `sequence` | Monospace 20bp code + copy button |
| Strand | `strand` | `+` (green badge) or `−` (purple badge) — both strands shown (G-1 fix) |
| Quantum Score | `quantum_similarity` | Progress bar `0→1`, labeled "Quantum Kernel Similarity" |
| Binding Energy | `surrogate_e_binding` | ΔG in kcal/mol, lower is better (thermodynamic ranking) |
| Off-Target Risk | `off_target_risk` | `LOW` (green) / `MEDIUM` (amber) / `HIGH` (red) badge |
| Delivery Compatible | `delivery_compatible` | ✅ or ❌ icon based on mode |
| Repair Outcome | `repair_outcome` | Mini pie chart per candidate: NHEJ / HDR / MMEJ probabilities |
| Frameshift Prob | `repair_outcome.frameshift_prob` | Percentage badge — clinical KO indicator |

**Interactive controls:**
- **"🔬 Deep Quantum Analysis"** button → fires `POST /api/therapeutic/quantum-refine` with `{task_id}`. Shows spinner: *"Running VQE thermodynamic analysis (30–60s)..."*. On completion, re-sorts candidates by `surrogate_e_binding` (ΔG).
- **Nuclease Mode toggle** — `Single` / `Combo`. Combo mode triggers QAOA dual-gRNA co-optimisation (+400ms). Shows two linked candidate cards when active.
- **Export CSV** — downloads the full `therapeutic_guides[]` array as a `.csv` file.


---

## 5. Interactive Quantum Circuit Visualizer Specification

> [!IMPORTANT]
> **Performance & Clinical UX Isolation (Researcher Mode)**:
> To prevent bloating the primary clinician view or causing frontend render lag, `CircuitViewer.tsx` is **never rendered on the main diagnostic screen**. It is isolated to an on-demand, lazy-loaded **"Quantum Inspector / Researcher Mode"** tab (`/circuit`). It fetches QASM and gate layouts via `POST /api/quantum/circuit/inspect` **only** when an evaluator or researcher explicitly clicks the tab. This keeps the primary oncologist flow ultra-lightweight (<25MB) while retaining full live proof-of-work for SIH evaluators.

### Location: `src/components/quantum/CircuitViewer.tsx`

```
q0: ──[ Ry(2.14) ]──●──────────────────────[ Rz(0.84) ]───────────[ M: ⟨Z0⟩ = +0.91 ]
q1: ──[ Ry(0.78) ]──X────●─────────────────[ Rz(1.12) ]───────────[ M: ⟨Z1⟩ = +0.86 ]
q2: ──[ Ry(1.42) ]───────X────●────────────[ Rz(0.45) ]───────────[ M: ⟨Z2⟩ = +0.64 ]
q3: ──[ Ry(2.89) ]────────────X────●───────[ Rz(1.92) ]───────────[ M: ⟨Z3⟩ = +0.94 ]
```

### Visual Specifications:
- **SVG Canvas**: Renders horizontal qubit wire lines with glowing neon paths.
- **Rotation Gates ($R_y, R_z$)**: Color-coded square boxes displaying the rotation angle in radians.
- **Hover Card Tooltip**: Hovering over a gate displays:
  - Gate Name: `Ry Rotation`
  - Tuned Angle: `2.14 rad`
  - Input Feature: `Radius Worst (Cell Size)`
  - Parameter-Shift Gradient: `∂L/∂θ = -0.342`
- **CNOT Entanglement**: Vertical lines with solid dots (control qubit) and circled plus signs (target qubit).
- **Measurement Boxes**: Right-hand registers displaying real-time Pauli-Z expectation values $\langle Z_i \rangle$.

---

## 6. API Client Layer (`src/lib/quantum_api.ts`)

Centralizes all communication with the FastAPI backend:

```typescript
const API_BASE = "http://127.0.0.1:8000";

// Check system health & local C++ engine
export async function checkSystemHealth() {
  const res = await fetch(`${API_BASE}/`);
  return res.json();
}

// Ingest and validate patient file
export async function uploadPatientData(formData: FormData) {
  const res = await fetch(`${API_BASE}/api/quantum/ingest`, {
    method: "POST",
    body: formData,
  });
  return res.json();
}

// Run real-time patient diagnosis
export async function runQuantumDiagnosis(patientData: any) {
  const res = await fetch(`${API_BASE}/api/quantum/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patientData),
  });
  return res.json();
}

// Fetch dynamic circuit diagram data
export async function inspectCircuit(qubits: number, depth: number) {
  const res = await fetch(`${API_BASE}/api/quantum/circuit/inspect`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ num_qubits: qubits, layers: depth }),
  });
  return res.json();
}
```

---

## 7. Global State Management (Zustand / React Context)

Manages patient diagnosis results and benchmark state across tabs:

```typescript
interface DiagnosticStore {
  activeDisease: "oncology" | "cardiovascular" | "neurology";
  currentPatient: any | null;
  diagnosticResult: {
    prediction: string;
    probability: number;
    quantumConfidence: number;
    biomarkers: Array<{ name: string; importance: number }>;
    circuitQasm: string;
    decisionStatus: string;
    // Therapeutic fields (present when Node 7 fires)
    therapeuticStatus: "success" | "pam_relaxed" | "not_triggered" | "service_unavailable";
    pamVariantUsed?: "NGG" | "NAG" | "NG" | "SpRY";
    efficiencyWarning?: string;
    therapeuticGuides?: Array<{
      sequence: string;
      strand: "+" | "-";
      quantumSimilarity: number;
      surrogateEBinding: number;
      offTargetRisk: "LOW" | "MEDIUM" | "HIGH";
      deliveryCompatible: boolean;
      repairOutcome: { nhej: number; hdr: number; mmej: number; frameshiftProb: number };
    }>;
  } | null;
  isAnalyzing: boolean;
  nucleaseMode: "single" | "combo";
  runAnalysis: (data: any) => Promise<void>;
  requestQuantumRefine: (taskId: string) => Promise<void>;  // Tier 3 VQE lazy
}
```


---

## 8. Tauri v2 Native Desktop Integration (Offline First)

The Next.js app is compiled to static HTML/CSS/JS (`output: 'export'`) and packaged via **Tauri v2**:

### `src-tauri/tauri.conf.json` Key Settings:
```json
{
  "productName": "QuantumHealth-Desktop",
  "version": "1.0.0",
  "identifier": "com.egreenquanta.quantumhealth",
  "build": {
    "frontendDist": "../out"
  },
  "app": {
    "windows": [
      {
        "title": "QuantumHealth — Early Disease Detection (SIH 2026)",
        "width": 1440,
        "height": 900,
        "resizable": true
      }
    ]
  }
}
```
- **Memory Footprint**: $< 25\text{MB}$ active RAM (compared to Electron's $> 300\text{MB}$).
- **Offline Capability**: Fully functional without internet connection using the bundled Python backend and local C++ simulator.

---

## 9. Component File Structure

```
src/
├── app/
│   ├── layout.tsx                     ← Root layout, theme provider, sidebar navigation
│   ├── page.tsx                       ← Main diagnostic portal (Dashboard)
│   ├── circuit/
│   │   └── page.tsx                   ← Interactive quantum circuit inspector view
│   ├── benchmarks/
│   │   └── page.tsx                   ← Classical vs. Quantum battleground view
│   └── globals.css                    ← Tailwind CSS variables & glassmorphism styling
│
├── components/
│   ├── quantum/
│   │   ├── CircuitViewer.tsx          ← Live SVG quantum circuit diagram
│   │   ├── DiseaseRiskCard.tsx        ← Patient risk badge & confidence gauge
│   │   ├── QXaiHeatmap.tsx            ← Saliency bar chart for clinical biomarkers
│   │   ├── BenchmarkRadarChart.tsx    ← Multi-axis QML vs Classical radar comparison
│   │   ├── PatientDataPortal.tsx      ← File upload & quick-fill sample loader
│   │   └── CrisprTherapyPanel.tsx     ← [NEW] gRNA candidates table with Quantum Kernel
│   │                                      scores, ΔG binding energy, repair outcome charts,
│   │                                      Deep Quantum Analysis button (Tier 3 VQE)
│   │
│   └── ui/                            ← Styled buttons, modals, badges, tabs
│
└── lib/
    ├── quantum_api.ts                 ← Backend API fetch client
    └── utils.ts                       ← Formatting, class merging, and unit conversions
```

---

## 10. Build & Development Commands

```bash
# Run web frontend in development mode
npm run dev

# Build static production bundle
npm run build

# Run native desktop app via Tauri
npm run tauri dev

# Build standalone desktop executable (.exe / .app)
npm run tauri build
```

---

## 11. Frontend Developer Sprint Checklist

- [ ] Configure `tailwind.config.js` with quantum color variables.
- [ ] Build `PatientDataPortal.tsx` with drag-and-drop CSV validation.
- [ ] Build `DiseaseRiskCard.tsx` with circular Quantum Confidence ($C_q$) gauge.
- [ ] Build `CircuitViewer.tsx` with interactive SVG gate hover cards.
- [ ] Build `QXaiHeatmap.tsx` with animated biomarker attribution bars.
- [ ] Build `BenchmarkRadarChart.tsx` using Recharts for QML vs. Classical comparison.
- [ ] **[NEW]** Build `CrisprTherapyPanel.tsx`:
  - Strand `+` / `−` badge per gRNA candidate (G-1 fix)
  - Quantum Kernel Similarity progress bar (`quantum_similarity`)
  - ΔG binding energy label (`surrogate_e_binding` in kcal/mol)
  - Per-candidate repair outcome mini pie chart (NHEJ / HDR / MMEJ)
  - PAM variant amber badge when `pam_variant_used ≠ "NGG"`
  - `efficiency_warning` amber alert when present
  - `delivery_compatible` checkmark / ❌ per candidate
  - "🔬 Deep Quantum Analysis" button → `POST /api/therapeutic/quantum-refine`
  - Nuclease Mode toggle (`single` / `combo`)
  - Export CSV button
- [ ] Connect `quantum_api.ts` to live FastAPI endpoints.
- [ ] Add `requestQuantumRefine(taskId)` function to `quantum_api.ts`.
- [ ] Verify Tauri v2 desktop build packaging on Windows and Linux.

