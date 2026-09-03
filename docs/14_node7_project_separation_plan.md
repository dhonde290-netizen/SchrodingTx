# 14 — Node 7 Project Separation Plan
## CRISPR Therapeutic Engine · Extraction into a Standalone Repository

> **Document scope**: Complete implementation plan for separating Node 7 (CRISPR Therapeutic
> Handoff) from the main `EDI-Gene-Editing` repository into its own standalone microservice
> repository (`EDI-CRISPR-Therapeutic`). The new repo also acts as a shared service for the
> original CRISPR Gene Editor (archive). Grounded in Doc 12 (quantum chemistry gRNA design
> spec) and Doc 13 (enterprise deployment patterns).
>
> **Cross-references**: Doc 02 (Node 7 handoff spec), Doc 11 (container architecture),
> Doc 12 (3-tier quantum chem gRNA design), Doc 13 (enterprise deployment),
> `langgraph_engine.py`, `off_target_predictor_v3.py`, `repair_outcome_predictor.py`
>
> **Status**: Awaiting approval before execution

---

## Table of Contents

1. [Background & Why Separate](#1-background--why-separate)
2. [The Three Callers of the Therapeutic Engine](#2-the-three-callers-of-the-therapeutic-engine)
3. [Open Questions Before Execution](#3-open-questions-before-execution)
4. [Component 1 — New Repo: EDI-CRISPR-Therapeutic](#4-component-1--new-repo-edi-crispr-therapeutic)
5. [Component 2 — Critical Bug Fixes (G-1, G-2, G-6, G-9)](#5-component-2--critical-bug-fixes)
6. [Component 3 — Quantum Chemistry Layer (Doc 12 Tier 1)](#6-component-3--quantum-chemistry-layer)
7. [Component 4 — Changes to Main Repo (Early Detection)](#7-component-4--changes-to-main-repo-early-detection)
8. [Component 5 — Changes to Archive Repo (Gene Editor)](#8-component-5--changes-to-archive-repo-gene-editor)
9. [Component 6 — Enterprise Patterns (Doc 13 Phase 0 → Phase 1)](#9-component-6--enterprise-patterns)
10. [Component 7 — Root-Level Dev Orchestration](#10-component-7--root-level-dev-orchestration)
11. [Files That Migrate to the New Repo](#11-files-that-migrate-to-the-new-repo)
12. [Verification Plan](#12-verification-plan)

---

## 1. Background & Why Separate

The current `EDI-Gene-Editing` repository is a dual-purpose codebase:

- **Nodes 1–6**: The "Early Detection" half — quantum ML diagnostic pipeline
- **Node 7**: The "Curable" half — CRISPR therapeutic gRNA design (DETECT → TREAT bridge)

**Why Node 7 must be a separate repository:**

1. **Shared consumer**: Node 7's logic is needed by *two* separate projects — the Early Detection platform (automated trigger on malignancy) AND the original CRISPR Gene Editor (user-initiated handoff after reviewing edit results).
2. **Independent scaling**: The therapeutic pipeline has very different compute requirements from the quantum ML diagnostic pipeline.
3. **Independent deployment**: The `crispr-engine` container is already defined as a separate unit in Doc 11's Docker architecture — extracting it into its own repo aligns the codebase with the intended container boundary.
4. **Doc 12 spec is self-contained**: The full 3-tier quantum chemistry gRNA design pipeline is a complete, documented system — it deserves its own repo, versioning, and test suite.

**What "separation" means concretely:**

> Create `EDI-CRISPR-Therapeutic` repo → implement the Doc 12 spec inside it → replace Node 7
> in the main repo's LangGraph graph with a lightweight HTTP client (`TherapeuticHandoffClient`)
> that calls the new service. The archive repo gets the same client with a user-initiated trigger.

---

## 2. The Three Callers of the Therapeutic Engine

```mermaid
graph TD
    subgraph CallerA["Caller A — Original CRISPR Gene Editor (Archive Repo)"]
        A6["Node 6: Orchestrator · success status"]
        ABtn["Send to Therapeutic Button
(user-initiated after reviewing gRNA table)"]
        A6 --> ABtn
    end

    subgraph CallerB["Caller B — Early Disease Detection (Main Repo)"]
        B6["Node 6: BenchmarkOrchestrator
P(Malignant) >= 0.85 + oncogene identified"]
        B7["Node 7: step_therapeutic_handoff()
(automated trigger in LangGraph)"]
        B6 --> B7
    end

    subgraph EngineC["crispr-engine Container — NEW REPO: EDI-CRISPR-Therapeutic"]
        direction TB
        API["FastAPI :8002
POST /api/therapeutic/design
GET  /api/therapeutic/health
POST /api/therapeutic/quantum-refine"]

        subgraph Tier1["TIER 1 — Instant Path · < 700ms (always runs)"]
            T1a["LitAgent: fetch oncogene FASTA (NCBI via MCP)"]
            T1b["PAM Scanner — BOTH strands (G-1 fix)
+ strand NGG + minus strand CCN
Tiered fallback: NGG->NAG->NG->SpRY (G-6 fix)"]
            T1c["DesignAgent
20bp spacer generation
Delivery modality filter (G-5)
Min efficiency gate >= 60% (G-9 fix)"]
            T1d["Quantum Kernel Ranker (pam_quantum_kernel.py)
QSVM fidelity vs validated gRNA reference DB
Reference kernel O(NxK) — Doc 13 Solution 3"]
            T1e["SafetyAgent: off_target_predictor_v3.py
CNN-BiLSTM-Transformer ensemble · ROC-AUC 0.94"]
            T1f["RepairOutcomePredictor — PER CANDIDATE (G-2 fix)
NHEJ / HDR / MMEJ / frameshift per gRNA
Not just gRNA-1"]
            T1g["Neural Surrogate Ranker (surrogate_model.pt)
< 2ms · 8-feature biophysical MLP
VQE-trained offline on COSMIC + ClinVar (G-7 fix)"]
        end

        subgraph Tier2["TIER 2 — Dual-gRNA QAOA · Combo mode only · +400ms"]
            T2["dual_grna_qaoa.py
Jointly optimises SpCas9 + SaCas9 pair
8 qubits (within 12-qubit cap) — G-8 fix
Classical greedy fallback"]
        end

        subgraph Tier3["TIER 3 — Deep VQE · Lazy endpoint · 30-60s"]
            T3["VQE per base-pair fragment
pennylane-lightning C++ AVX-512
Frozen-core: 6-10 qubits per fragment (QC-1 solution)
Neural Surrogate re-ranks with delta-G binding"]
        end

        API --> Tier1
        T1a --> T1b --> T1c --> T1d --> T1e --> T1f --> T1g
        Tier1 --> Tier2
        Tier1 -.->|"POST /quantum-refine (lazy)"| Tier3
    end

    ABtn -->|"HTTP POST /api/therapeutic/design
source: gene_editor"| API
    B7 -->|"HTTP POST /api/therapeutic/design
source: early_detection"| API
```

---

## 3. Open Questions Before Execution

> [!IMPORTANT]
> **Q1 — Build scope right now: Phase 0 (SIH 2026) or Phase 1 (Pilot)?**
>
> - **Phase 0**: Single Docker Compose node, synchronous LangGraph, fix G-1/G-2/G-9, add Quantum Kernel + Neural Surrogate placeholder. ~1 week of work.
> - **Phase 1**: Add `worker.py` async queue, PAM gene cache, reference kernel, 4 worker replicas. ~3 more days on top of Phase 0.
>
> *Recommendation*: Start with Phase 0. Phase 1 items are purely additive.

> [!IMPORTANT]
> **Q2 — Neural Surrogate placeholder strategy**
>
> The real `surrogate_model.pt` requires ~21h offline VQE training. For the demo:
> - **Option A (recommended)**: Train a placeholder using DFT energies from PySCF (~30 min). Identical inference path, less accurate energies until real VQE run completes.
> - **Option B**: Skip surrogate in Phase 0. Use Quantum Kernel Ranker only.

> [!IMPORTANT]
> **Q3 — New repo path and GitHub name**
>
> - Suggested local path: `d:\ASEP\EDI-CRISPR-Therapeutic\`
> - Suggested GitHub repo name: `EDI-CRISPR-Therapeutic`

---

## 4. Component 1 — New Repo: `EDI-CRISPR-Therapeutic`

> [!NOTE]
> This is the `crispr-engine` container from Doc 11, built as its own repository.
> Runs on port 8002, internal-only in the Docker bridge network (`crispr-net`).

### Repository Structure

```
EDI-CRISPR-Therapeutic/
├── README.md
├── .gitignore
├── Dockerfile                              # python:3.11 + torch (NO pyscf/openfermion)
├── docker-compose.yml                      # standalone dev (redis + mcp sidecar)
├── requirements.txt
├── .agents/
│   └── mcp_config.json                     # IDE auto-loads bioinformatics MCP
│
├── backend/
│   ├── main.py                             # FastAPI :8002
│   ├── worker.py                           # Phase 1: async Redis Streams worker
│   ├── install_deps.py
│   │
│   └── src/
│       ├── pipeline.py                     # LangGraph TherapeuticGraph (3 tiers)
│       ├── state.py                        # TherapeuticState TypedDict
│       ├── config.py                       # env var settings
│       │
│       ├── agents/
│       │   ├── lit_agent.py                # fetch oncogene FASTA via MCP
│       │   ├── design_agent.py             # PAM scan BOTH strands (G-1)
│       │   │                               # per-candidate cut_site_60bp (G-2)
│       │   │                               # delivery modality filter (G-5)
│       │   │                               # PAM fallback cascade (G-6)
│       │   │                               # min efficiency gate (G-9)
│       │   ├── safety_agent.py             # off_target_predictor_v3 wrapper
│       │   └── repair_predictor_agent.py   # RepairOutcomePredictor PER candidate (G-2 fix)
│       │
│       ├── quantum_chem/                   # Doc 12 Section 3 & 6 implementation
│       │   ├── feature_extractor.py        # 8 biophysical features
│       │   ├── quantum_chem_agent.py       # Tier 1: surrogate inference < 2ms
│       │   ├── pam_quantum_kernel.py       # Tier 1: QSVM reference kernel ranker
│       │   ├── dual_grna_qaoa.py           # Tier 2: combo nuclease QAOA (8 qubits)
│       │   ├── surrogate_model.pt          # 50 KB trained weights (ships in image)
│       │   ├── validated_grna_db.pkl       # 50 KB reference kernel DB (K=500)
│       │   └── surrogate_trainer.py        # OFFLINE ONLY — NOT in Docker image
│       │
│       ├── models/
│       │   ├── off_target_predictor_v3.py  # copied from main repo
│       │   ├── repair_outcome_predictor.py # copied from main repo
│       │   └── v3_ensemble/               # 3 x .ckpt checkpoint files
│       │
│       ├── mcp/
│       │   └── bioinformatics_mcp_server.py # copied from main repo .agents/mcp/
│       │
│       ├── schemas/
│       │   ├── request.py                  # TherapeuticDesignRequest (both caller shapes)
│       │   └── response.py                 # TherapeuticGuide, RepairOutcome, DesignResponse
│       │
│       ├── cache/
│       │   └── pam_cache.py                # Phase 1: Redis 24h TTL PAM cache
│       │
│       └── auth/
│           └── api_key.py                  # Phase 1: org_id resolution + rate limiting
│
├── scripts/
│   └── build_grna_reference_db.py          # offline: builds validated_grna_db.pkl
│
├── tests/
│   ├── test_lit_agent.py
│   ├── test_design_agent.py                # both-strand scan, per-candidate repair
│   ├── test_quantum_kernel.py
│   ├── test_api.py
│   └── test_gaps.py                        # regression tests for G-1, G-2, G-9
│
└── docs/
    └── 01_therapeutic_api.md               # full API contract + integration guide
```

### API Contract

```
POST /api/therapeutic/design

  — Caller B (automated — Early Detection Node 7 slot) —
  {
    source:               "early_detection",
    task_id:              "uuid",
    oncogene:             "KRAS",
    disease_probability:  0.932,
    disease_category:     "oncology",
    delivery_mode:        "LNP",
    nuclease_mode:        "single"
  }

  — Caller A (user-initiated — Gene Editor UI) —
  {
    source:                 "gene_editor",
    task_id:                "uuid",
    target_gene:            "BRCA1",
    sequence_context:       "ATCG...",
    cas_type:               "SpCas9",
    desired_repair_outcome: "HDR",
    delivery_mode:          "AAV",
    nuclease_mode:          "single"
  }

  Response (identical for both callers):
  {
    task_id:            "uuid",
    source:             "early_detection" | "gene_editor",
    pipeline_status:    "success" | "pam_relaxed" | "needs_human",
    pam_variant_used:   "NGG" | "NAG" | "NG" | "SpRY",
    efficiency_warning: null | "No candidates met 60%...",
    therapeutic_guides: [
      {
        sequence:             "ATCGTAGC...",
        strand:               "+" | "-",        # G-1: both strands
        position:             1234,
        on_target_activity:   0.87,
        off_target_risk:      "LOW",
        quantum_similarity:   0.923,            # Quantum Kernel score
        surrogate_e_binding:  -12.4,            # Neural Surrogate delta-G (kcal/mol)
        repair_outcome: {                       # G-2: per-candidate
          nhej_prob:         0.72,
          hdr_prob:          0.18,
          mmej_prob:         0.10,
          frameshift_prob:   0.68,
          deletion_size_est: 4
        },
        chromatin_accessible: true | null,
        delivery_compatible:  true
      }
    ]
  }

POST /api/therapeutic/quantum-refine
  { task_id: "uuid" }
  Tier 3 lazy VQE endpoint. Latency: 30-60s. Not on critical path.

GET /api/therapeutic/health
  { status: "healthy", version: "1.0.0", models_loaded: true, tier1_ready: true }
```

---

## 5. Component 2 — Critical Bug Fixes

> [!CAUTION]
> G-1 and G-2 are **existing code-level bugs** in the current `langgraph_engine.py`
> (confirmed Doc 12 Section 7). They affect every Node 7 execution today.
> They must be the **first code written** in the new repo.

### G-1 — Negative-strand PAM scan missing (🔴 Critical)

**Impact**: ~50% of valid gRNA targets on antisense (−) strand are never found.

```python
# BROKEN — current (+ strand only):
candidates = _find_pam_sites(seq, pam_pattern)

# FIXED — both strands:
plus_hits = _find_pam_sites(seq, pam_pattern)
for h in plus_hits:
    h["strand"] = "+"

rc_seq = reverse_complement(seq)
minus_hits = _find_pam_sites(rc_seq, pam_pattern)
for h in minus_hits:
    h["strand"]   = "-"
    h["position"] = len(seq) - h["position"] - 23   # flip coordinates

candidates = plus_hits + minus_hits
```

### G-2 — RepairOutcomePredictor runs only on first candidate (🟠 High)

**Impact**: Every gRNA except the first has no repair prediction. Unsafe for KO vs HDR selection.

```python
# In design_agent — populate cut_site per candidate (not just idx == 0):
for idx, item in enumerate(pam_hits):
    start = max(0, item["position"] - 20)
    end   = min(len(seq), item["position"] + 40)
    candidate["cut_site_60bp"] = seq[start:end]

# In repair_predictor_agent — loop over ALL candidates:
for candidate in state["proposed_grnas"]:
    cut_site = candidate.get("cut_site_60bp", "")
    if len(cut_site) >= 20:
        candidate["repair_outcome"] = predict_repair_outcome(model, cut_site)
```

### G-9 — No minimum efficiency threshold gate (🟡 Medium)

**Impact**: A 25% efficiency gRNA can be ranked #1. Therapeutically unsafe.

```python
CLINICAL_EFFICIENCY_THRESHOLD = 0.60

filtered = [c for c in candidates if c.get("activity_score", 0) >= CLINICAL_EFFICIENCY_THRESHOLD]
if not filtered:
    filtered = [c for c in candidates if c.get("activity_score", 0) >= 0.40]
    state["efficiency_warning"] = (
        "No candidates met 60% efficiency threshold. Returning best (>=40%)."
    )
state["proposed_grnas"] = filtered
```

### G-6 — No PAM fallback cascade (🟡 Medium)

**Impact**: Zero NGG sites → immediate `"no_targets_found"` failure with no alternative attempted.

```python
PAM_CASCADE = ["NGG", "NAG", "NG", "NRRH", "NNGRRT"]
for pam in PAM_CASCADE:
    candidates = _find_pam_sites_both_strands(seq, pam)
    if candidates:
        state["pam_variant_used"] = pam
        if pam != "NGG":
            state["pipeline_status"] = "pam_relaxed"
        break
```

---

## 6. Component 3 — Quantum Chemistry Layer

### `pam_quantum_kernel.py` — Reference Kernel Ranker (Tier 1)

- `ReferenceKernelRanker` class — implements Doc 13 Solution 3
- Loads `validated_grna_db.pkl` (K=500 experimentally validated gRNAs, 8 features each) **once at worker startup**
- Per-request: O(N×K) — not O(N²). Scales to enterprise concurrent load
- `pennylane-lightning` `AngleEmbedding` fidelity kernel, 8 qubits (within 12-qubit cap)
- Fully deterministic — no variational optimisation at runtime

### `feature_extractor.py` — 8 Biophysical Features

| # | Feature | Notes |
|---|---|---|
| 1 | GC content of 20bp spacer | `biopython` |
| 2 | Purine / pyrimidine ratio | sequence scan |
| 3 | Nearest-neighbour ΔG (SantaLucia) | `biopython` |
| 4 | Hydrogen bond donor count | sequence scan |
| 5 | Positional entropy of spacer | information theory |
| 6 | PAM proximity score | position arithmetic |
| 7 | Mismatch type ratio (transition/transversion) | sequence comparison |
| 8 | Self-complementarity / hairpin score | secondary structure |

### `quantum_chem_agent.py` — Neural Surrogate Inference (Tier 1)

- Loads `surrogate_model.pt` (50 KB MLP: `Dense(8→64) → ReLU → Dense(64→32) → ReLU → Dense(32→1)`)
- Online inference: < 2ms per candidate. Returns ΔG binding energy (kcal/mol)
- Trained offline on VQE ground-state energies from COSMIC oncogene hotspots (Gap G-7 fix)
- Does NOT ship PySCF/openfermion — those are offline trainer dependencies only (+1.3 GB saved)

### `dual_grna_qaoa.py` — Combo Mode Co-Optimiser (Tier 2)

- Activates **only** when `nuclease_mode == "combo"` (SpCas9 + SaCas9 large exon deletion)
- QAOA candidate-pair selection: `log₂(N_sp) + log₂(N_sa)` ≈ 4+4 = 8 qubits (within cap)
- Constraints in cost Hamiltonian: spacing 50–1000bp, GC 40–70%, no poly-T
- Classical greedy fallback if QAOA does not converge in budget

### `surrogate_trainer.py` — Offline Only (NOT in Docker image)

- Runs **once on developer machine**. Not included in `crispr-engine` Docker image.
- 500 VQE training jobs × ~20 min = ~166h raw → ~21h parallelised on 8-core machine
- Output: `surrogate_model.pt` (50 KB) → ships inside Docker image
- Requires: `pyscf`, `openfermion`, `openfermionpyscf` — none in `requirements.txt`

---

## 7. Component 4 — Changes to Main Repo (Early Detection)

### [NEW] `backend/src/clients/therapeutic_client.py`

```python
import httpx, os
from typing import Optional

THERAPEUTIC_SERVICE_URL = os.getenv("THERAPEUTIC_SERVICE_URL", "http://localhost:8002")

async def request_therapeutic_design(
    oncogene: str,
    disease_probability: float,
    task_id: str,
    disease_category: str = "oncology",
    delivery_mode: str = "LNP",
) -> Optional[dict]:
    """
    Node 7 HTTP handoff to the crispr-engine microservice.
    Returns None if service unavailable — pipeline still completes without crash.
    """
    payload = {
        "source": "early_detection",
        "task_id": task_id,
        "oncogene": oncogene,
        "disease_probability": disease_probability,
        "disease_category": disease_category,
        "delivery_mode": delivery_mode,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{THERAPEUTIC_SERVICE_URL}/api/therapeutic/design", json=payload
            )
            resp.raise_for_status()
            return resp.json()
    except (httpx.RequestError, httpx.HTTPStatusError):
        return None
```

### [MODIFY] `backend/langgraph_engine.py` — Node 7 slot

```python
async def step_therapeutic_handoff(state: QuantumDiseaseState) -> QuantumDiseaseState:
    """
    Node 7 — CRISPR Therapeutic Handoff (Detect-to-Treat Bridge)
    Fires only when: final_disease_probability >= 0.85
                 AND primary_oncogene in ACTIONABLE_ONCOGENES
    """
    ACTIONABLE_ONCOGENES = {"KRAS", "EGFR", "BRCA1", "BRCA2", "TP53", "BRAF", "ALK"}

    prob     = state.get("final_disease_probability", 0.0)
    oncogene = state.get("primary_oncogene", "")

    if prob < 0.85 or oncogene not in ACTIONABLE_ONCOGENES:
        state["therapeutic_status"] = "not_triggered"
        return state

    result = await request_therapeutic_design(
        oncogene=oncogene,
        disease_probability=prob,
        task_id=state["task_id"],
    )

    if result is None:
        state["therapeutic_status"] = "service_unavailable"   # no crash
    else:
        state["therapeutic_guides"] = result.get("therapeutic_guides", [])
        state["therapeutic_status"] = result.get("pipeline_status", "unknown")

    return state
```

### [MODIFY] `backend/main.py`

- Add `THERAPEUTIC_SERVICE_URL` to env config
- Add `GET /api/therapeutic/health` proxy endpoint for combined system health in UI

---

## 8. Component 5 — Changes to Archive Repo (Gene Editor)

### [NEW] `backend/src/clients/therapeutic_client.py`

```python
async def request_therapeutic_from_editor(
    target_gene: str,
    sequence_context: str,
    cas_type: str,
    desired_repair_outcome: str,
    delivery_mode: str,
    task_id: str,
) -> Optional[dict]:
    payload = {
        "source":                 "gene_editor",
        "task_id":                task_id,
        "target_gene":            target_gene,
        "sequence_context":       sequence_context,
        "cas_type":               cas_type,
        "desired_repair_outcome": desired_repair_outcome,
        "delivery_mode":          delivery_mode,
        "nuclease_mode":          "single",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{THERAPEUTIC_SERVICE_URL}/api/therapeutic/design", json=payload
            )
            resp.raise_for_status()
            return resp.json()
    except (httpx.RequestError, httpx.HTTPStatusError):
        return None
```

### [MODIFY] Archive `backend/main.py`

Add `POST /api/therapeutic/handoff` — called from the **"Send to Therapeutic Engine"** UI button
after the scientist reviews gRNA results. Forwards selected sequence context + delivery mode.

---

## 9. Component 6 — Enterprise Patterns

Based on Doc 13 Section 9. Phases are sequential and additive — Phase 1 does not require
modifying any Phase 0 code.

### Phase 0 — SIH 2026 Demo (build now)

| Item | File | Status |
|---|---|---|
| G-1 negative-strand PAM scan | `design_agent.py` | 🔧 Build |
| G-2 per-candidate repair outcome | `repair_predictor_agent.py` | 🔧 Build |
| G-9 min efficiency gate | `design_agent.py` | 🔧 Build |
| G-6 PAM fallback cascade | `design_agent.py` | 🔧 Build |
| G-5 delivery modality filter | `design_agent.py` | 🔧 Build |
| Quantum Kernel Ranker | `pam_quantum_kernel.py` | 🔧 Build |
| Neural Surrogate (placeholder `.pt`) | `quantum_chem_agent.py` | 🔧 Build |
| FastAPI :8002 | `main.py` | 🔧 Build |
| Docker image (no pyscf) | `Dockerfile` | 🔧 Build |
| Node 7 wired in main repo | `langgraph_engine.py` | 🔧 Build |
| TherapeuticHandoffClient in main repo | `src/clients/therapeutic_client.py` | 🔧 Build |
| TherapeuticHandoffClient in archive repo | `src/clients/therapeutic_client.py` | 🔧 Build |
| "Send to Therapeutic" endpoint in archive | `main.py` (archive) | 🔧 Build |

### Phase 1 — Pilot (~50 concurrent users, additive to Phase 0)

| Item | File | Action |
|---|---|---|
| Async `worker.py` (Redis Streams consumer) | `backend/worker.py` | Add |
| PAM gene cache (Redis 24h TTL) | `cache/pam_cache.py` | Add |
| Reference kernel pre-loaded at startup | `pam_quantum_kernel.py` | Upgrade |
| 4 worker replicas | `docker-compose.yml` | `deploy.replicas: 4` |
| API key auth + per-org rate limiting | `auth/api_key.py` | Add |
| PgBouncer connection pooling | `docker-compose.yml` | Add service |

### Phase 2 — Multi-Hospital Rollout

Kubernetes migration, KEDA autoscaling (2–20 workers), PostgreSQL read replica,
Redis Cluster, org-namespaced Redis keys, row-level security, Prometheus + Grafana.
See Doc 13 Sections 5 & 6 for full K8s manifests.

---

## 10. Component 7 — Root-Level Dev Orchestration

### [NEW] Root `docker-compose.yml` at `d:\ASEP\`

```yaml
services:

  # Early Detection (main repo) — port 8000 (public)
  early-detection:
    build: ./EDI - Gene Editing/backend
    ports: ["8000:8000"]
    environment:
      THERAPEUTIC_SERVICE_URL: http://therapeutic-engine:8002
    depends_on:
      therapeutic-engine: { condition: service_healthy }
      redis-cache:        { condition: service_healthy }
      database:           { condition: service_healthy }
    networks: [crispr-net]
    volumes:  [crispr-data-vol:/data]

  # CRISPR Therapeutic Engine (new repo) — port 8002 (internal)
  therapeutic-engine:
    build: ./EDI-CRISPR-Therapeutic/backend
    ports: ["8002:8002"]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8002/api/therapeutic/health"]
      interval: 10s
      retries: 3
    depends_on:
      redis-cache: { condition: service_healthy }
    networks: [crispr-net]
    volumes:  [crispr-data-vol:/data]

  # Bioinformatics MCP — port 8003 (internal)
  bioinformatics-mcp:
    build: ./EDI - Gene Editing/.agents/mcp
    networks: [crispr-net]

  redis-cache:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
    networks: [crispr-net]

  database:
    image: postgres:16-alpine
    env_file: .env
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "postgres"]
      interval: 5s
      retries: 5
    networks: [crispr-net]
    volumes: [crispr-data-vol:/data]

  # Frontend — port 3000 (public)
  frontend:
    build: ./EDI - Gene Editing
    ports: ["3000:3000"]
    depends_on:
      early-detection: { condition: service_healthy }
    networks: [crispr-net]

networks:
  crispr-net:
    driver: bridge

volumes:
  crispr-data-vol:
```

---

## 11. Files That Migrate to the New Repo

These are **copies** (not moves). The main repo keeps its own copies during Phase 0.
A future `crispr-core` shared package can unify them in Phase 2.

| Source (main repo `EDI-Gene-Editing`) | Destination (new repo) | Action |
|---|---|---|
| `backend/src/models/off_target_predictor_v3.py` | `backend/src/models/` | Copy |
| `backend/src/models/repair_outcome_predictor.py` | `backend/src/models/` | Copy |
| `backend/src/models/v3_ensemble/*.ckpt` (3 files) | `backend/src/models/v3_ensemble/` | Copy |
| `.agents/mcp/bioinformatics_mcp_server.py` | `backend/src/mcp/` | Copy |
| `backend/src/middleware/file_parser.py` | `backend/src/middleware/` | Copy |

> [!TIP]
> Checkpoint files (`.ckpt`) are ~10 MB each. Use Git LFS in the new repo:
> `git lfs track "*.ckpt" "*.pt" "*.pkl"`

---

## 12. Verification Plan

### Phase 0 Acceptance Tests

```bash
# Step 1 — Standalone health check
cd d:\ASEP\EDI-CRISPR-Therapeutic\backend
.venv/Scripts/uvicorn main:app --port 8002
curl http://localhost:8002/api/therapeutic/health
# Expected: { "status": "healthy", "models_loaded": true }

# Step 2 — G-1 fix: minus-strand candidates appear
curl -X POST http://localhost:8002/api/therapeutic/design \
  -H "Content-Type: application/json" \
  -d '{"source":"gene_editor","task_id":"test-1","target_gene":"KRAS","sequence_context":"ATGACT..."}'
# Expected: at least one result with "strand": "-"

# Step 3 — G-2 fix: ALL guides have repair_outcome (not just index 0)
# Expected: therapeutic_guides[1].repair_outcome is populated, not null

# Step 4 — G-9 fix: efficiency gate fires
# Expected: efficiency_warning field present when all candidates < 60%

# Step 5 — Graceful degradation: kill crispr-engine, run main repo prediction
# Expected: therapeutic_status: "service_unavailable", no 500 error, diagnosis card shown

# Step 6 — Full integration
cd d:\ASEP
docker-compose up --build
# Upload patient CSV with P(Malignant) > 0.85
# Expected: Node 7 fires, gRNA candidates appear in Treatment Panel
```

### Automated Regression Suite

```bash
cd d:\ASEP\EDI-CRISPR-Therapeutic\backend
.venv/Scripts/pytest tests/test_gaps.py -v
# Tests: test_g1_minus_strand · test_g2_per_candidate_repair · test_g9_efficiency_gate · test_g6_pam_fallback

.venv/Scripts/pytest tests/test_api.py -v

.venv/Scripts/pytest tests/ -v --tb=short
```
