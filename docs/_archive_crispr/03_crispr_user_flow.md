# 03 — User Flow

> This document walks through the complete experience of using the platform — step by step — from the moment you open the app to the moment you export your results. It covers both the user interface actions AND what happens behind the scenes (API calls, pipeline stages) at each step.

---

## Table of Contents

1. [Overview — The Two Modes](#1-overview--the-two-modes)
2. [Standalone Mode (No Backend)](#2-standalone-mode-no-backend)
3. [Full Mode (With FastAPI Backend)](#3-full-mode-with-fastapi-backend)
4. [Step-by-Step User Journey](#4-step-by-step-user-journey)
5. [Async Pipeline Flow (Long Sequences)](#5-async-pipeline-flow-long-sequences)
6. [Human Review Flow (Escalation Path)](#6-human-review-flow-escalation-path)
7. [File Upload Flow](#7-file-upload-flow)
8. [3D Visualization Flow](#8-3d-visualization-flow)
9. [UI States Reference](#9-ui-states-reference)
10. [API Call Sequence Diagram](#10-api-call-sequence-diagram)

---

## 1. Overview — The Two Modes

The platform is designed to work in **two modes** (think of them like "Demo Mode" vs "Live AI Mode"):

| Mode | When it happens | What it feels like |
|------|------|-----------|
| **Demo Mode (Standalone)** | When the backend is offline | Like a sandbox. You can explore the UI, load preset DNA sequences, and see mock CRISPR guides, but the real AI engine is turned off. |
| **Live AI Mode (Full)** | When the FastAPI backend is running | The real deal. The platform parses clinical reports, fetches live data from NCBI, runs the deep learning models, and predicts actual biological repair outcomes. |

The **backend status badge** in the top-right of the header shows which mode is active:
- 🟢 `FastAPI + LangGraph: Online` — Live AI Mode active
- ⚪ `Standalone Client Mode` — Demo Mode active

---

## 2. Standalone Mode (No Backend)

Even without the backend running, the platform is still usable for demonstration and visualization:

1. Load one of three preset sequences (BRCA1, EGFR, TP53)
2. Browse the mock guide RNA table with pre-loaded scores
3. See the 2D sequence track visualization
4. Switch to 3D helix viewer
5. Open the Primer Designer modal
6. Interact with the AI Chat Assistant (FAQ responses)
7. Toggle dark/light mode

The mock guides (`MOCK_GUIDES` in `page.tsx`) represent a realistic dataset of scored gRNAs with:
- 4 candidate guides at different positions
- Full score set: MIT (32–97), CFD, Doench, Moreno, OOF, Lindel
- Off-target counts at 0, 1, 2, 3, 4 mismatches
- Known variants (rsid, allele frequency)
- Pol III warning flags
- Compatible restriction enzymes

---

## 3. Full Mode (With FastAPI Backend)

### How to Start the Backend

```bash
# Navigate to backend directory
cd backend

# Install dependencies (first time only)
pip install -r requirements.txt

# Start the FastAPI server
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

The server starts in seconds. The frontend auto-detects it via the health check call.

### Frontend Health Check

On page load, the frontend calls:
```
GET http://127.0.0.1:8000/
```

If the response is `{ status: "online" }`, the badge turns green and real API calls are enabled.

---

## 4. Step-by-Step User Journey

### Step 1: Open the App

**What you see:**
- Animated Hero section with CRISPR platform branding
- 6 Feature Gradient Cards (explaining platform capabilities)
- Header with: app title, backend status badge, mode toggle, export button

**Behind the scenes:**
```
Frontend loads → useEffect fires → checkBackendHealth() → GET / → badge updates
```

---

### Step 2: Choose Your Input Method

You have 3 ways to provide a DNA sequence, ordered by convenience:

#### Option A: Upload Patient DNA Report (Primary)
1. Drag and drop a patient's clinical DNA report (e.g., standard VCF, GenBank, or clinical TXT file) into the upload zone.
2. The system automatically parses the file, strips out headers or irrelevant data, and extracts the raw DNA sequence.
3. This is the fastest and most reliable way to analyze real patient data without manual copy-pasting.

#### Option B: Search by Gene Name (Secondary)
1. Type a gene name (e.g. `BRCA1`, `TP53`, `EGFR`) in the search bar.
2. Click `Fetch Sequence`.
3. If the backend is online → the real DNA sequence is fetched live from the NCBI database.
4. If the backend is offline → falls back to a preset demo sequence.

#### Option C: Paste Your Own Sequence (Backup)
- If you don't have a report and NCBI is unavailable, you can manually paste a DNA string into the text box.
- The input automatically filters non-ATCG characters (uppercase only) so you can't accidentally break it.
- Live analytics update as you type.

---

### Step 3: Configure Parameters

**Genome & Assembly** (dropdown):
- `Homo sapiens (hg38 / GRCh38)` — default for human
- `Homo sapiens (hg19 / GRCh37)` — older human assembly
- `Mus musculus (mm10)` — mouse

> **Note:** `danRer11` (zebrafish) is not implemented in the backend and has been removed from supported options.

**AI Nuclease Recommender** (Automated):
- You do *not* need to manually select a PAM type or Cas enzyme from a dropdown. 
- The AI automatically analyzes the sequence (e.g., checking if it's AT-rich or GC-rich) and recommends the best Cas enzyme (`SpCas9`, `SaCas9`, or `Cas12a`).
- You can manually override the AI's recommendation if your specific experiment requires a different enzyme.

**Variant Database Overlay** (dropdown):
- `1000 Genomes (Phase 3)` — population genetics
- `ExAC 0.3.1` — exome aggregation
- `ClinVar Pathogenic Variants` — clinical significance

These settings are sent with every API call and affect how the backend interprets the sequence.

---

### Step 4: Analyze

Click `Fetch Sequence` (or the sequence is already loaded) → the analysis starts automatically via the API call inside `handleGeneSearch()`.

**What happens during analysis (full pipeline, ~1–3 seconds):**

```
┌──────────────────────────────────────────────────────────────────┐
│                    PIPELINE EXECUTION                            │
│                                                                  │
│  [Node 1] Literature & Sequence  ──── ~0.2s                     │
│  [Node 2] Nuclease Recommender   ──── ~0.1s                     │
│  [Node 3] PAM Design             ──── ~0.1s                     │
│  [Node 4] Safety + v3 DL Model   ──── ~0.5–2s (GPU/CPU)         │
│  [Node 5] Repair Prediction      ──── ~0.1s                     │
│  [Node 6] Orchestrator           ──── ~0.01s                    │
│                                                                  │
│  Total: typically 1–3 seconds on CPU, <1s on GPU                │
└──────────────────────────────────────────────────────────────────┘
```

The UI shows `isAnalyzing = true` (loading state) during this time.

---

### Step 5: Review Results

#### 2D Sequence Track (SequenceMap component)
- Shows the raw DNA sequence with colored position markers
- Each gRNA candidate shown as a colored bar at its position on the track
- Click a bar to select that candidate
- Selected candidate is highlighted in the Guide Table below

#### Guide RNA Candidate Table (GuideTable component)
Each row represents one gRNA candidate with all its scores:

| Column | What It Means | Good Value |
|--------|---------------|------------|
| ID | Unique identifier (e.g. gRNA-1) | — |
| Position | Where it lands in your sequence (bp) | — |
| Strand | + (forward) or rev (reverse complement) | — |
| Sequence | The 20bp guide RNA sequence | — |
| PAM | The 3bp PAM sequence | — |
| GC% | GC content of the guide | 40–70% |
| MIT Score | On-target efficiency (higher = better) | > 60 |
| CFD Score | Cutting frequency (higher = more specific) | > 60 |
| Doench | Activity prediction | > 50 |
| Lindel | Frameshift probability (for KO experiments) | > 60 |
| Off-target Risk | HIGH / MEDIUM / LOW from v3 model | LOW |
| Pol III Warning | Red flag if TTTT detected | No warning |

**Selecting a candidate:**
Click any row → that gRNA is highlighted, the 2D track updates, and you can open the Primer Designer.

---

### Step 6: Open Primer Designer (Optional)

Click the `Primers` button on any guide row → opens a modal with:
- Forward and reverse PCR primers for that gRNA position
- Sequencing primers for validation
- Annealing temperature recommendations
- Compatible restriction enzymes (for RFLP-based detection)

---

### Step 7: Switch to 3D View (Optional)

Click `Switch to 3D Structure View` in the header.

**What happens:**
```
handleLaunch3D() → setActiveTab('3d') → scroll to #visualizer-section
  → GeneViewer component renders with selectedGuide.sequence
  → WebGPU/WebGL double helix animation starts
```

The 3D viewer shows the selected guide RNA sequence as a DNA double helix. You can rotate and inspect it visually.

Click `Switch to 2D Sequence Map` to go back.

---

### Step 8: Export Results

Click `Export CSV` in the results summary bar.

This calls `GET /api/export/{task_id}` and downloads a 15-column CSV file with all scored guide RNA candidates. The export endpoint is **implemented and live** in the backend.

*(Note: the old UI had an "Export XLS / FASTA" button as a placeholder — this has been replaced in the new PWA frontend with a proper CSV export button linked to the backend endpoint.)*

---

### Step 9: Use the AI Assistant

The floating bubble in the bottom-right corner opens the AI FAQ assistant:
- Tab 1: General FAQ about CRISPR and the platform
- Tab 2: Technical documentation (scoring systems)
- Tab 3: Troubleshooting

Currently uses pre-written FAQ responses. Future: connected to the backend LLM.

---

## 5. Async Pipeline Flow (Long Sequences)

For very long sequences or when you don't want to block the UI, use the async pipeline:

```
1. POST /api/pipeline/start
   Response: { task_id: "task-a3f2b1c9" }

2. UI shows loading state, stores task_id

3. PRIMARY: Open SSE stream (real-time, no delay):
   GET /api/pipeline/stream/task-a3f2b1c9
   ← data: { status: "literature_search", retry_count: 0 }
   ← data: { status: "designing", retry_count: 0 }
   ← data: { status: "validating", n_candidates: 3 }
   ← data: { status: "success", n_candidates: 6 }
   Stream closes automatically on terminal status.

   FALLBACK (if SSE not supported): Poll every 1.5 seconds:
   GET /api/pipeline/status/task-a3f2b1c9
   ← Response: { status: "success", candidates: [...] }

4. When status == "success": display results, close stream/stop polling
```

**State progression:**
```
initializing → literature_search → designing → validating → success
                                       ↑              |
                                       └──────────────┘ (retry loop, up to 5 times)
                                                       ↓
                                               needs_human (if >5 retries)
```

---

## 6. Human Review Flow (Escalation Path)

This flow activates when the Orchestrator has retried 5+ times and the highest MIT score is still below 40:

```
1. Pipeline sets status = "needs_human"
2. Frontend displays: "Human Review Required" alert
3. Scientist inspects the candidate table manually
4. Scientist selects their preferred gRNA (even if score is low — they know the biology)
5. Scientist clicks "Approve" → POST /api/pipeline/human-review
   Body: { task_id, approved_grna_id: "gRNA-2", notes: "Validated by NCBI BLAST separately" }
6. Orchestrator receives human_override in state → sets status = "success"
7. Pipeline completes with the human-selected candidate
```

This is the **human-in-the-loop (HITL)** safety net. It ensures the system never silently outputs dangerous low-quality candidates.

---

## 7. File Upload Flow

If you have a GenBank file from NCBI or a VCF file from a sequencing run:

```
1. User drags or selects a file in the Upload section
2. Frontend: POST /api/parse-file (multipart form)
3. Backend file_parser.py:
   - Detects file type from content
   - Strips GenBank headers (LOCUS, ORIGIN, //)
   - Strips VCF headers (lines starting with #)
   - Strips FASTA headers (lines starting with >)
   - Removes all non-ATCG characters
   - Returns cleaned sequence
4. Frontend receives: { extracted_fasta, length, gc_content_percent }
5. Frontend populates the sequence textarea with the clean sequence
6. User proceeds with analysis as normal
```

Supported file formats: `.fa`, `.fasta`, `.gb`, `.genbank`, `.vcf`, `.txt`

---

## 8. 3D Visualization Flow

```
User clicks "Switch to 3D Structure View"
        ↓
handleLaunch3D() called in page.tsx
        ↓
setActiveTab('3d') → React re-renders, shows GeneViewer instead of SequenceMap
        ↓
setTimeout 100ms → smooth scroll to #visualizer-section
        ↓
GeneViewer component receives: sequence="ATCG...20bp", theme="dark"
        ↓
WebGPU/WebGL canvas initializes
        ↓
Renders rotating DNA double helix
        ↓
Guide RNA region highlighted in different color
```

The 3D viewer is the `GeneViewer.tsx` component. It accepts the 20bp guide sequence and renders a simplified double helix model using WebGPU acceleration (falls back to WebGL if WebGPU is unavailable).

---

## 9. UI States Reference

| State | What Triggers It | What User Sees |
|-------|-----------------|----------------|
| `isAnalyzing = true` | Gene search submitted | Loading spinner / disabled input |
| `backendStatus.online = false` | Health check failed | Grey "Standalone Client Mode" badge |
| `backendStatus.online = true` | Health check succeeded | Green "FastAPI + LangGraph: Online" badge |
| `activeTab = '2d'` | Default / "Switch to 2D" clicked | SequenceMap component visible |
| `activeTab = '3d'` | "Switch to 3D" clicked | GeneViewer component visible |
| `selectedGuideId` set | Row clicked in table | Guide highlighted in track + table |
| `selectedPrimerGuide` set | Primers button clicked | PrimerModal opens |
| `theme = 'dark'` | Default / toggle clicked | Dark glassmorphism UI |
| `theme = 'light'` | Toggle clicked | Warm light mode UI |

---

## 10. API Call Sequence Diagram

```
Frontend (page.tsx)              FastAPI (main.py)          LangGraph Engine
       |                               |                           |
       |── checkBackendHealth() ──────>|                           |
       |      GET /                    |                           |
       |<── { status: "online" } ──────|                           |
       |                               |                           |
       |── analyzeGeneSequence() ─────>|                           |
       |   POST /api/analyze           |── run_full_pipeline() ───>|
       |   { sequence, gene, ... }     |                           |── Node 1: LitAgent
       |                               |                           |   NCBI fetch
       |                               |                           |── Node 2: NucleaseRecommender
       |                               |                           |   AI enzyme prediction
       |                               |                           |── Node 3: DesignAgent
       |                               |                           |   PAM scan
       |                               |                           |── Node 4: SafetyAgent
       |                               |                           |   v3 DL model
       |                               |                           |── Node 5: RepairPredictor
       |                               |                           |── Node 6: Orchestrator
       |                               |<── GeneEditState dict ───|
       |<── { candidates, scores } ───|                           |
       |                               |                           |
       |   [display results in UI]     |                           |
       |                               |                           |
       |── openPrimerModal() ─────────>|                           |
       |   (local, no API call)        |                           |
       |                               |                           |
       |── humanReview() ─────────────>|                           |
       |   POST /api/pipeline/         |── step_orchestrator() ───>|
       |        human-review           |   (human_override set)    |
       |<── { status: "success" } ────|                           |
```
