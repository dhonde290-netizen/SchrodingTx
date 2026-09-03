# 05 — Backend Implementation Plan

> This document is the complete technical roadmap for the backend of the platform. It covers what is already built and working, what is partially built, what is missing, and the exact steps to get to a production-ready v1.0 release.

---

## ✅ Applied Optimisations — v2 (2026-08-26)

The following performance and security improvements have been **implemented and pushed** to `main`. All were achieved with **zero new dependencies**.

| # | Improvement | File | Impact |
|---|------------|------|--------|
| ① | CORS locked to localhost only | `main.py` | 🔒 Security |
| ② | Structured logging (timestamps, log levels, per-node timing) | `main.py`, `langgraph_engine.py` | 🔍 Observability |
| ③ | In-memory rate limiter (10 req/60s per IP) | `main.py` | 🛡️ Reliability |
| ④ | **Fixed async pipeline bug** — `step_repair_predictor` now runs in background job | `main.py` | 🐛 Bug Fix |
| ⑤ | SSE streaming endpoint `/api/pipeline/stream/{task_id}` — replaces polling | `main.py` | ⚡ Performance |
| ⑥ | CSV export endpoint `/api/export/{task_id}` | `main.py` | ✨ Feature |
| ⑦ | Enriched health check — uptime, model count, quantization status | `main.py` | 🔍 Observability |
| ⑧ | **INT8 dynamic quantization** on v3 ensemble load (2–4× faster CPU inference, ~40% less RAM) | `langgraph_engine.py` | ⚡ Performance |
| ⑨ | **Parallel algorithmic scoring** with `ThreadPoolExecutor(max_workers=3)` | `langgraph_engine.py` | ⚡ Performance |
| ⑩ | **Batched v3 inference**: all 6×24=144 variants in 3 model calls instead of 18 | `langgraph_engine.py` | ⚡ Performance |
| ⑪ | Early exit when no PAM sites found (skips Nodes 3–5 entirely) | `langgraph_engine.py` | ⚡ Performance |
| ⑫ | Input validation at `run_full_pipeline` entry (min 23bp, ≥80% valid DNA) | `langgraph_engine.py` | 🛡️ Reliability |
| ⑬ | Graceful per-member model load error handling | `langgraph_engine.py` | 🛡️ Reliability |
| ⑭ | Lazy-load `GeneViewer` (dynamic import, saves ~200KB+ from initial bundle) | `src/app/page.tsx` | ⚡ Frontend |
| ⑮ | `useDeferredValue` for sequence analytics (no jank on long sequences) | `src/app/page.tsx` | ⚡ Frontend |

---

## Table of Contents

1. [Current State — What Is Built](#1-current-state--what-is-built)
2. [What Is Working Right Now](#2-what-is-working-right-now)
3. [What Is Partially Built](#3-what-is-partially-built)
4. [What Is Missing (Roadmap)](#4-what-is-missing-roadmap)
5. [Phase 1 — Foundation (Immediate Priorities)](#5-phase-1--foundation-immediate-priorities)
6. [Phase 2 — Model Upgrades](#6-phase-2--model-upgrades)
7. [Phase 3 — Production Features](#7-phase-3--production-features)
8. [Phase 4 — Scale and Deploy](#8-phase-4--scale-and-deploy)
9. [How to Run the Backend Locally](#9-how-to-run-the-backend-locally)
10. [How to Train the Models](#10-how-to-train-the-models)
11. [Testing Guide](#11-testing-guide)
12. [Environment Variables & Configuration](#12-environment-variables--configuration)
13. [Dependency Reference](#13-dependency-reference)

---


## 1. Current State — What Is Built

### Backend Architecture at a Glance

```
backend/
├── main.py                         ✅ Complete — FastAPI with 9 endpoints (v2 rewrite)
├── langgraph_engine.py             ✅ Complete — 6-node LangGraph pipeline
├── requirements.txt                ✅ Complete
│
├── src/models/
│   ├── off_target_predictor_v3.py  ✅ Complete — CNN-BiLSTM-Transformer
│   ├── repair_outcome_predictor.py ✅ Complete — CNN-BiGRU
│   ├── crispr_activity_model.py    ✅ Complete — CNN activity model
│   ├── v3_ensemble/                ✅ Trained weights present (3 checkpoints)
│   └── off_target_predictor_v2.ckpt ✅ Trained weights present
│
├── src/data/
│   ├── off_target_dataset.py       ✅ Complete — PyTorch Dataset
│   ├── dna_dataset.py              ✅ Complete
│   ├── build_published_dataset.py  ✅ Complete
│   ├── published_benchmark.csv     ✅ Present
│   ├── elevation_raw.pkl           ✅ Present
│   └── siteseq_raw.xlsx            ✅ Present
│
├── src/middleware/
│   └── file_parser.py              ✅ Complete — GenBank/VCF/FASTA parsing
│
├── src/serve/
│   └── gateway.py                  ✅ Complete — CRISPRActivityModel gateway
│
├── train_off_target_v3.py          ✅ Complete — v3 training script
├── eval_logo_cv_v3.py              ✅ Complete — cross-validation evaluator
├── test_integration_v3.py          ✅ Complete — integration test suite
└── test_off_target_predictor.py    ✅ Complete — unit tests
│
└── .agents/mcp/
    └── bioinformatics_mcp_server.py ✅ Complete — 6 MCP tools
```

---

## 2. What Is Working Right Now

### ✅ FastAPI Server (`main.py`)
- All 9 endpoints are coded and functional (v2 rewrite — added SSE stream, CSV export, enriched health check)
- CORS locked to localhost origins only (security hardened in v2)
- Rate limiting: 10 req/60s per IP (added in v2)
- Pydantic request/response models defined
- Background task support for async pipeline
- Structured logging with per-endpoint timing

### ✅ LangGraph State Machine (`langgraph_engine.py`)
- All 6 nodes implemented and connected
- State schema (`GeneEditState`) fully defined
- Deterministic PAM validation (no hallucination possible)
- v3 ensemble lazy-loading with caching
- Retry logic with human override
- In-memory checkpoint store (`STATE_CHECKPOINT_DB`)

### ✅ OffTargetPredictorV3 (`off_target_predictor_v3.py`)
- Full CNN-BiLSTM-Transformer architecture implemented
- 3 trained ensemble checkpoints available
- Temperature calibration and focal loss implemented
- Attention-weighted XAI heatmaps
- Backward-compatible `predict_batch()` API

### ✅ RepairOutcomePredictor (`repair_outcome_predictor.py`)
- CNN-BiGRU architecture implemented
- Three output heads (pathway, frameshift, deletion)
- `predict_repair_outcome()` inference API
- Synthetic training data generator

### ✅ Bioinformatics MCP Server
- All 6 tools working
- Uses Biopython for NCBI access
- Pure Python fallbacks if Biopython not installed

### ✅ File Parser Middleware
- Handles GenBank, VCF, FASTA formats
- Strips headers and non-ATCG characters
- Returns clean sequence with GC% stats

---

## 3. What Is Partially Built

### ⚠️ Algorithmic Scores (Simplified Versions)
**Status:** Working but not fully accurate.

The MIT, CFD, Doench, Lindel scores in `langgraph_engine.py` are simplified mathematical approximations. The real published algorithms use:
- Full 20×4 position weight matrices
- Trained on thousands of cell line experiments
- More complex feature interactions

**Impact:** Scores work for ranking and guidance, but may differ from CRISPOR or Benchling by ±10 points.

**Fix needed:** Implement full weight matrices from published papers (see Phase 1).

---

### ⚠️ RepairOutcomePredictor Training Data
**Status:** Model architecture is complete; trained only on synthetic data.

The `generate_repair_training_data()` function creates 4,000 synthetic examples using rules inspired by the Lindel paper. This is sufficient for the model to learn the general pattern but not for high-accuracy quantitative predictions.

**Fix needed:** Train on real data from Shen et al. (InDelphi, Nature 2018) — see Phase 2.

---

### ⚠️ Async Pipeline Background Tasks
**Status:** The `/api/pipeline/start` endpoint works, but uses FastAPI's simple `BackgroundTasks`. This is not suitable for production because:
- Background tasks die if the server restarts
- No queue, no retry, no persistent storage

**Fix needed:** Replace with Redis + Celery (or RQ) task queue — see Phase 3.

---

### ⚠️ `main.py` Async Background Bug
There is a minor bug in the async pipeline: `step_repair_predictor` is not called in the background job:

```python
# Current (missing step_repair_predictor):
def run_bg_job():
    s = step_lit_agent(s)
    s = step_design_agent(s)
    s = step_safety_agent(s)
    # ← step_repair_predictor missing here!
    s = step_orchestrator(s)
```

**Fix:** Add `s = LangGraphCRISPRPipeline.step_repair_predictor(s)` before `step_orchestrator`.

---

## 4. What Is Missing (Roadmap)

| Feature | Priority | Complexity | Phase | Status |
|---------|----------|-----------|-------|--------|
| NucleaseRecommender AI Model | HIGH | Medium | 1 | Open |
| Enhanced file_parser.py (Clinical Reports) | HIGH | Low | 1 | Open |
| Full MIT/CFD/Doench weight matrices | HIGH | Medium | 1 | Open |
| Fix async pipeline missing repair step | HIGH | Trivial | 1 | **Done in v2** |
| RepairPredictor trained on InDelphi data | HIGH | High | 2 | Open |
| VCF file integration in pipeline | MEDIUM | Medium | 2 | Open |
| Redis + Celery task queue | MEDIUM | Medium | 3 | Open |
| CSV export endpoint | MEDIUM | Low | 3 | **Done in v2** — `GET /api/export/{task_id}` |
| SSE real-time streaming (replaces WebSocket) | MEDIUM | Medium | 3 | **Done in v2** — `GET /api/pipeline/stream/{task_id}` |
| Chromatin accessibility (ATAC-seq) overlay | LOW | High | 4 | Open |
| Compliance Agent (jurisdiction laws) | LOW | High | 4 | Open |
| Protein folding (AlphaFold integration) | LOW | Very High | 4 | Open |
| Local LLM (BioMistral) for DesignAgent | LOW | High | 4 | Open |
| HIPAA-compliant deployment | HIGH (commercial) | High | 4 | Open |
| JWT authentication | HIGH | Medium | 3 | Open |
| Redis for persistent pipeline state | MEDIUM | Medium | 3 | Open |

---

## 5. Phase 1 — Foundation (Immediate Priorities)

### 5.1 Fix Async Pipeline Bug & Insert NucleaseRecommender

**File:** `backend/main.py`, lines 110–116

**Change:**
```python
def run_bg_job():
    s = STATE_CHECKPOINT_DB[task_id]
    s = LangGraphCRISPRPipeline.step_lit_agent(s)
    s = LangGraphCRISPRPipeline.step_nuclease_recommender(s) # ← ADD THIS
    s = LangGraphCRISPRPipeline.step_design_agent(s)
    s = LangGraphCRISPRPipeline.step_safety_agent(s)
    s = LangGraphCRISPRPipeline.step_repair_predictor(s)  # ← ADD THIS
    s = LangGraphCRISPRPipeline.step_orchestrator(s)
```

---

### 5.1b Implement NucleaseRecommender Model

**Goal:** Provide AI-driven Nuclease Recommendations (SpCas9, SaCas9, Cas12a) instead of relying on a manual UI dropdown.

**Steps:**
1. Create `backend/src/models/nuclease_recommender.py`.
2. Implement a simple model that checks GC% and AT-rich regions to recommend the optimal enzyme.
3. Integrate into `step_nuclease_recommender(state)` in `langgraph_engine.py`.

---

### 5.2 Implement Full Doench Score (Rule Set 2)

**Why:** The simplified Doench score misses position-specific nucleotide effects.

**Implementation plan:**
1. Download the Rule Set 2 weight dictionary from Doench et al. (2016)
2. Store as a JSON file in `backend/src/data/doench_rs2_weights.json`
3. Implement `compute_doench_rs2(sequence)` using the weight matrix
4. Replace the simplified version in `langgraph_engine.py`

**Code structure:**
```python
# In langgraph_engine.py
def compute_doench_score(sequence: str) -> float:
    """
    Rule Set 2 (Doench et al. 2016).
    Uses position-weight matrix for each nucleotide at each of 20 positions.
    """
    weights = load_doench_weights()  # load from JSON
    score = weights["intercept"]
    for pos in range(20):
        nuc = sequence[pos]
        score += weights[f"pos{pos}_{nuc}"]
    # Apply GC penalty
    gc = compute_gc_content(sequence)
    score += weights["gc_penalty"] * abs(gc - 0.55)
    return clamp(sigmoid(score) * 100, 0, 100)
```

---

### 5.3 Implement Full MIT Specificity Score

**Why:** The MIT score should use all pairwise mismatch penalties across 20 positions.

**Implementation plan:**
1. Implement the MIT Specificity Score formula from Hsu et al. (2013, Nature Biotechnology)
2. Requires: a 20×20 position-weight mismatch penalty matrix
3. The real score averages penalties across all possible single-nucleotide off-target sites

**Code structure:**
```python
MIT_MISMATCH_WEIGHTS = [
    0.0, 0.0, 0.014, 0.0, 0.0, 0.395, 0.317, 0.0, 0.389, 0.079,
    0.445, 0.508, 0.613, 0.851, 0.732, 0.828, 0.615, 0.804, 0.685, 0.583
]  # Hsu et al. 2013 weights for positions 1-20

def compute_mit_score_full(guide, off_target):
    mismatches = [(i, g, o) for i,(g,o) in enumerate(zip(guide, off_target)) if g != o]
    if not mismatches:
        return 100.0
    d = len(mismatches)
    penalty = (1 / (19/d + 1)) * (1 / d**2)
    for pos, _, _ in mismatches:
        penalty *= (1 - MIT_MISMATCH_WEIGHTS[pos])
    return round(100 * penalty, 1)
```

---

### 5.4 Add Unit Tests for LangGraph Nodes

**Why:** Every node should be independently testable with known inputs/outputs.

**File to create:** `backend/test_langgraph_nodes.py`

```python
def test_design_agent_finds_ngg_pam():
    state = LangGraphCRISPRPipeline.initialize_state(
        gene_symbol="TEST",
        sequence_fasta="ATCGATCGATCGATCGATCGAGG",  # ends in NGG
    )
    state = LangGraphCRISPRPipeline.step_design_agent(state)
    assert len(state["proposed_grnas"]) >= 1
    assert state["proposed_grnas"][0]["pam_validated"] == True

def test_orchestrator_routes_success():
    state = {..., "safety_evaluations": {"highest_mit_score": 75}}
    state = LangGraphCRISPRPipeline.step_orchestrator(state)
    assert state["current_status"] == "success"

def test_orchestrator_routes_human_review_after_5_retries():
    state = {..., "retry_count": 6, "safety_evaluations": {"highest_mit_score": 25}}
    state = LangGraphCRISPRPipeline.step_orchestrator(state)
    assert state["current_status"] == "needs_human"
```

---

## 6. Phase 2 — Model Upgrades

### 6.1 Train RepairOutcomePredictor on Real Data

**Goal:** Replace synthetic training data with real InDelphi-compatible data.

**Data source:** Shen et al. (Nature 2018) published dataset — contains 4,000+ real Cas9 editing outcomes with full indel distributions.

**Steps:**
1. Download data from `https://www.crisprdb.org` or the InDelphi GitHub
2. Format to `(sequence, pathway_label, frameshift, deletion_size)` tuples
3. Run `python train_repair_predictor.py` (to be created)
4. Save trained checkpoint as `backend/src/models/repair_outcome_predictor.pt`

**Expected accuracy improvement:** From ~78% (synthetic) to ~88–92% (real data)

---

### 6.2 VCF File Integration in Pipeline

**Goal:** When a user uploads a VCF file, automatically flag gRNAs that overlap known pathogenic variants.

**Steps:**
1. Update `file_parser.py` to also parse VCF variant records
2. Add `vcf_variants: List[Dict]` to `GeneEditState`
3. In `step_design_agent`: check if each candidate position overlaps a VCF variant
4. Mark candidates with overlapping variants as warnings

**Example state update:**
```python
# In step_design_agent, after PAM validation
for variant in state.get("vcf_variants", []):
    if abs(candidate["position"] - variant["pos"]) < 5:
        candidate["overlaps_known_variant"] = True
        candidate["variant_rsid"] = variant["rsid"]
```

---

### 6.3 Genome-Wide Off-Target Screening (BLAST/Bowtie2 Integration)

**Current approach:** 24 synthetic mismatch variants are tested (fast, but limited).

**Real approach:** Align the gRNA against the entire genome using Bowtie2 or BWA, find all near-matches (up to 4 mismatches), then score each with the v3 model.

**Steps:**
1. Add Bowtie2 or BWA to backend dependencies
2. Create `genome_aligner.py` utility
3. In `step_safety_agent`: use real genome alignment instead of synthetic variants when genome index is available
4. Fall back to synthetic variants if no genome index is present

**Performance:** ~30–60 seconds per gRNA on CPU (requires genome index files = ~10GB)

---

## 7. Phase 3 — Production Features

### 7.1 Redis + Celery Task Queue

**Why:** FastAPI `BackgroundTasks` loses all jobs if the server restarts. Real production needs:
- Persistent job queue (survives restarts)
- Job retry on failure
- Multiple workers (parallel processing)
- Real-time status updates

**Steps:**
1. Add `redis`, `celery`, `flower` to `requirements.txt`
2. Create `backend/celery_app.py`
3. Create a Celery task `@celery_app.task def run_pipeline_task(state_dict: dict)`
4. Update `/api/pipeline/start` to call `run_pipeline_task.delay(state)`
5. Update `/api/pipeline/status` to read from Celery result backend (Redis)

**Architecture:**
```
Client → POST /api/pipeline/start
       ← { task_id }

Celery Worker (separate process):
  ← Pull job from Redis queue
  → Run LangGraph pipeline
  → Store result in Redis

Client → GET /api/pipeline/status/{task_id}
       ← Read result from Redis
```

---

### 7.2 Export Endpoint (CSV) — ✅ DONE in v2

> **Status: Implemented.** The export endpoint exists at `GET /api/export/{task_id}` and returns a 15-column CSV file. The implementation uses Python stdlib `csv` + `io.StringIO` — no extra dependencies required.

**Implemented endpoint:**
```python
@app.get("/api/export/{task_id}")
async def export_results(task_id: str):
    # Returns StreamingResponse with CSV content-type
    # 15 columns: ID, Position, Strand, Sequence, PAM, GC%, MIT, CFD, Doench,
    #             Lindel, v3 Risk, v3 Max Prob, Frameshift Prob, Dominant Repair, Recommendation
```

---

### 7.3 SSE Real-Time Streaming — ✅ DONE in v2 (supersedes WebSocket plan)

> **Status: Implemented.** Rather than WebSockets (which require bidirectional connection), SSE was chosen because it is simpler, works through HTTP/1.1 proxies, and is natively supported in all modern browsers without a library.

**Implemented endpoint:**
```python
@app.get("/api/pipeline/stream/{task_id}")
async def stream_pipeline(task_id: str):
    # Returns StreamingResponse(event_generator(), media_type="text/event-stream")
    # Sends JSON data every 0.5s until terminal status (success/error/needs_human)
```

**Frontend usage (already specced in 06_frontend_plan.md):**
```typescript
const es = new EventSource(`/api/pipeline/stream/${taskId}`);
es.onmessage = (e) => { const data = JSON.parse(e.data); onEvent(data); };
```

---


## 8. Phase 4 — Scale and Deploy

### 8.1 GPU Deployment

**For production on a GPU machine:**
```bash
# Install CUDA-compatible PyTorch
pip install torch --index-url https://download.pytorch.org/whl/cu121

# Load models on GPU in langgraph_engine.py
m.load_state_dict(torch.load(ckpt, map_location="cuda"))
m = m.to("cuda")
```

Performance improvement: ~10–50× faster inference for v3 ensemble.

---

### 8.2 Docker Containerization

**Create `Dockerfile`:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY backend/ /app/backend/
COPY .agents/ /app/.agents/

RUN pip install --no-cache-dir -r backend/requirements.txt

EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Create `docker-compose.yml`:**
```yaml
version: '3.8'
services:
  api:
    build: .
    ports: ["8000:8000"]
    depends_on: [redis]
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
  worker:
    build: .
    command: celery -A backend.celery_app worker --loglevel=info
    depends_on: [redis]
```

---

### 8.3 HIPAA-Compliant Deployment

For real patient data:
1. **No cloud services** for DNA sequences — all processing on-premises
2. **Replace NCBI API calls** with local genome databases (downloaded once)
3. **Add user authentication** (JWT tokens)
4. **Encrypt data at rest** (SQLite → encrypted PostgreSQL)
5. **Audit logging** for all API calls
6. **Replace `allow_origins=["*"]`** with specific allowed origins

---

## 9. How to Run the Backend Locally

```bash
# 1. Navigate to backend directory
cd "d:\ASEP\EDI - Gene Editing\backend"

# 2. Create virtual environment (first time only)
python -m venv .venv

# 3. Activate virtual environment
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Check environment (optional but recommended)
python environment_check.py

# 6. Start the server
uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# 7. Verify it is running
# Open browser: http://127.0.0.1:8000/
# Should show: { "status": "online", "engine": "LangGraph + PyTorch..." }
```

The `--reload` flag automatically restarts the server when you edit any Python file.

---

## 10. How to Train the Models

### Train OffTargetPredictorV3 (Full Ensemble)

```bash
cd backend

# Train all 3 ensemble members (uses published_benchmark.csv + elevation + siteseq)
python train_off_target_v3.py

# This creates:
# src/models/v3_ensemble/member_1_seed42.ckpt
# src/models/v3_ensemble/member_2_seed123.ckpt
# src/models/v3_ensemble/member_3_seed777.ckpt
# src/models/v3_ensemble/ensemble_config.json

# Evaluate on cross-validation
python eval_logo_cv_v3.py
```

**Expected training time:**
- CPU only: 30–60 minutes per member (3–4 hours total)
- GPU (CUDA): 3–8 minutes per member (~15 minutes total)

### Train RepairOutcomePredictor (Synthetic Data — Current)

```bash
# This script needs to be created (Phase 2 task):
python train_repair_predictor.py

# Creates: src/models/repair_outcome_predictor.pt
```

*Note: The model architecture is fully coded in `repair_outcome_predictor.py` — only the training script is missing.*

---

## 11. Testing Guide

### Run Unit Tests

```bash
cd backend

# Test off-target predictor
python test_off_target_predictor.py

# Run v3 integration tests
python test_integration_v3.py

# Test the gateway API (requires server running)
python test_gateway.py
```

### Test the Full Pipeline Manually

```bash
# With server running, use curl or Postman:
curl -X POST http://127.0.0.1:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "sequence": "CTTCCTTTGTCCCCAATCTGGGCGCGCGCCGGCGCCCCCTGGCGGCCTAAGGACTCGGCGCGCCGG",
    "gene_symbol": "BRCA1",
    "genome_assembly": "hg38",
    "pam_type": "20bp-NGG"
  }'
```

**Expected response structure:**
```json
{
  "task_id": "task-a3f2b1c9",
  "gene_symbol": "BRCA1",
  "status": "success",
  "candidates": [
    {
      "id": "gRNA-1",
      "mitScore": 84.5,
      "v3_aggregate_risk": "LOW",
      ...
    }
  ],
  "safety_evaluations": {
    "total_candidates_scored": 4,
    "highest_mit_score": 84.5,
    "v3_model_active": true
  }
}
```

---

## 12. Environment Variables & Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `127.0.0.1` | Server listen address |
| `PORT` | `8000` | Server port |
| `NCBI_EMAIL` | `crispr_platform@research.org` | Required by NCBI E-utilities API |
| `V3_ENSEMBLE_DIR` | `backend/src/models/v3_ensemble` | Path to ensemble checkpoints |
| `REPAIR_CKPT` | `backend/src/models/repair_outcome_predictor.pt` | Repair model checkpoint |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

---

## 13. Dependency Reference

### `backend/requirements.txt`

```
# Orchestration
langgraph>=0.0.10          # LangGraph state machine
langchain>=0.1.0           # LangChain base tools

# API Framework
fastapi>=0.110.0           # REST API
uvicorn[standard]>=0.23.0  # ASGI server (production-ready)

# Data & ML
numpy>=1.26.0              # Numerical computing
torch>=2.0.0               # PyTorch deep learning
pytorch-lightning>=2.0.0   # Training framework
scikit-learn               # Metrics, cross-validation
pandas                     # Data manipulation
safetensors>=0.4.0         # Safe model serialization

# HTTP & API
httpx>=0.24.0              # Async HTTP client
requests                   # Sync HTTP client
pydantic>=2.6.0            # Data validation

# Bioinformatics
biopython>=1.81            # NCBI API, FASTA/GenBank parsing
mcp>=1.0.0                 # Model Context Protocol
```

### Future Dependencies (Phase 3+)

```
redis>=5.0.0               # Task queue backend
celery>=5.3.0              # Task worker
flower                     # Celery monitoring UI
websockets                 # WebSocket support
openpyxl                   # Excel export
python-jose                # JWT authentication (HIPAA)
cryptography               # Data encryption (HIPAA)
```
