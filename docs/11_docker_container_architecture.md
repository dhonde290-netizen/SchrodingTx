# 11 — Docker Microservices Container Architecture
## Hybrid Quantum-Classical CRISPR Platform (SIH 2026 — PS 26139)

> **Document Purpose**: Complete Docker container architecture blueprint for the unified platform — the Hybrid Quantum-Classical disease detection engine, the 7-node LangGraph orchestrator, the CRISPR Therapeutic Design pipeline, and all supporting services. Every block is an isolated Docker container; all inter-service communication occurs over a private bridge network via REST / MCP APIs.
>
> **Version**: v3.0 — Updated to reflect Doc 12 (3-tier quantum chemistry gRNA design), Doc 13 (enterprise async worker + PAM cache + reference kernel patterns), and Doc 14 (Node 7 extracted into standalone `EDI-CRISPR-Therapeutic` repository). The `crispr-engine` container is now built from a **separate git repository** and connects via HTTP REST.
>
> **Cross-references**: Doc 12 (Node 7 quantum chem spec), Doc 13 (enterprise deployment), Doc 14 (project separation plan).

---

## Table of Contents

1. [Full System Container Diagram](#1-full-system-container-diagram)
2. [Container Responsibilities at a Glance](#2-container-responsibilities-at-a-glance)
3. [The Orchestrator: Docker Compose](#3-the-orchestrator-docker-compose)
4. [Internal 7-Node LangGraph Flow](#4-internal-7-node-langgraph-flow)
5. [Quantum Execution & QPU Abstraction Layer](#5-quantum-execution--qpu-abstraction-layer)
6. [Network Topology & Port Exposure Strategy](#6-network-topology--port-exposure-strategy)
7. [API Key & Secret Management Strategy](#7-api-key--secret-management-strategy)
8. [Data Flow: Large Genomic Files](#8-data-flow-large-genomic-files)
9. [Failure Isolation & Autonomous Fallbacks](#9-failure-isolation--autonomous-fallbacks)
10. [Scalability & Hardware Resource Limits](#10-scalability--hardware-resource-limits)
11. [Phase 1 Enterprise Architecture (Doc 13 Patterns)](#11-phase-1-enterprise-architecture-doc-13-patterns)
12. [Root-Level Docker Compose (Multi-Repo Orchestration)](#12-root-level-docker-compose-multi-repo-orchestration)


---

## 1. Full System Container Diagram

```mermaid
graph TB

    subgraph USER["👤 User / Clinician Layer"]
        BROWSER["🌐 Browser  /  Tauri v2 Desktop App"]
    end

    subgraph ORCHESTRATOR["🐳 Docker Compose Orchestrator  ──  docker-compose.yml  ──  Network: crispr-net  ──  Volume: crispr-data-vol"]
        direction TB

        subgraph FRONTEND_SVC["Container: frontend  ·  node:20-alpine  ·  :3000 (public)"]
            FE_UI["⚛️ Next.js 14 + Tailwind CSS + Tauri Shell\n────────────────────────────────\n• Patient Data Ingestion Portal\n• Interactive Quantum Circuit Visualizer\n• Disease Risk Stratification Card (Cq badge)\n• Q-XAI Biomarker Attribution Heatmap\n• QML vs Classical Benchmark Radar / ROC\n• CRISPR gRNA Results & Safety Score Panel"]
        end

        subgraph LANGGRAPH_SVC["Container: langgraph-engine  ·  python:3.11-slim  ·  :8000 (public)"]
            LG_CORE["🧠 LangGraph 7-Node Quantum State Machine\n────────────────────────────────\nlanggraph_qml.py  ·  main.py\n• FastAPI async task queue  • CORS middleware\n• Pydantic v2 validation  • STATE_CHECKPOINT_DB\n• Case-Based Meta-Routing Brain (Node 2)\n• Detect-to-Treat Bridge (Node 7)\n• SQLAlchemy ORM  · Redis-py client"]
        end

        subgraph QUANTUM_GW_SVC["Container: quantum-gateway  ·  Go 1.22 (Fiber)  ·  :8001 (internal)  ·  ~12 MB image"]
            QGW["🔀 QML Model Gateway  (Go / Fiber)\n────────────────────────────────\nmain.go · routes/quantum_routes.go\nMiddleware Stack (per-request):\n① Rate Limiter  — sliding-window, per-IP, 60 req/min\n② Schema Validator — edge JSON validation, 422 on malformed body\n③ Circuit Breaker — 3-state (Closed/Open/Half-Open) per upstream\n④ fasthttp Proxy — raw TCP byte forwarding to langgraph/qml-engine\nEndpoints:\n• GET  /health                    ← gateway self-health + CB status\n• POST /api/quantum/ingest        ← multi-modal data ingestion\n• POST /api/quantum/predict       ← 202 async start + task_id\n• GET  /api/quantum/predict/:id   ← poll pipeline status\n• GET  /api/quantum/stream/:id    ← SSE real-time progress\n• POST /api/quantum/train         ← async QML training job\n• POST /api/quantum/explain       ← lazy Q-XAI (on-demand)\n• POST /api/quantum/benchmark/run ← QML vs Classical comparison\n• POST /api/quantum/circuit/inspect ← QASM validation + SVG\n• POST /predict/activity          ← on-target cleavage efficiency"]
        end

        subgraph PREPROC_SVC["Container: preprocessor  ·  python:3.11-slim  ·  :8003 (internal)"]
            PP_KNN["🧹 Stage 1 — KNN Imputer\npipeline/imputer.py\n• Ring buffer (512 samples/modality) for cohort stats\n• WDBC reference medians for cold-start\n• Inverse-distance weighted k=5 neighbour fill\n• Flags all imputed fields in response"]
            PP_VAE["🧬 Stage 3 — β-VAE Disentangler  (β = 4.0)\npipeline/vae.py\n• FC Encoder → μ, log σ² → reparameterise\n• Separates multi-morbidity latent codes\n  z = [z_cardio, z_oncology, z_neuro, ...]\n• Reconstruction loss → anomaly score proxy\n• Lazy torch import — graceful fallback"]
            PP_PATH["🔬 Stage 4 — Biological Pathway Decomposer\npipeline/pathway_decomposer.py (KEGG/Reactome)\n• Groups genes into 4 pathways → 4 qubit pairs\n• DNA Repair → Qubits 0–1\n• Cell Cycle  → Qubits 2–3\n• Growth Sig. → Qubits 4–5\n• Apoptosis   → Qubits 6–7\n• ClinVar Bypass: Δθ = +π/2 on pathogenic variants"]
        end

        subgraph QML_ENGINE_SVC["Container: qml-engine  ·  python:3.11 + torch + pennylane  ·  Internal"]
            direction LR
            M_VQC["⚛️ Variational Quantum\nClassifier (VQC)  [v1]\nvqc_model.py\nStrongly Entangling Ansatz\n3 layers, 8 qubits default\nAcc: 97.8% on WDBC"]
            M_QSVM["🎯 Quantum Kernel SVM\n(QSVM)  [v1]\nqsvm_model.py\nZZ-Feature Map\nFidelity Kernel matrix\nBest for RNA-seq (small N)"]
            M_HQNN["🔗 Hybrid Quantum Neural\nNet (HQNN)  [v2 roadmap]\nhybrid_qnn.py\nClassical Autoencoder\n→ PQC Layer (TorchLayer)\n→ Classical Head"]
            M_CLASSIC["📊 Classical Baselines\nclassical_baselines.py\n• XGBoost\n• Random Forest\n• MLP\n(Always-on safety floor)"]
            M_CONF["🔬 Quantum Confidence\nquantum_confidence.py\nCq = Tr(ρ²) × |⟨Z⟩|\nSelective threshold: 0.85"]
        end

        subgraph QPU_SVC["Container: qpu-abstraction  ·  python:3.11 + pennylane-lightning  ·  Internal"]
            QPU_T["☁️ Deterministic Telemetry Evaluator\ntelemetry_evaluator.py\nCheck 1: TCP socket → ibm-quantum.com:443\nCheck 2: pending_jobs ≤ 15  (queue depth)\nCheck 3: ε_CX ≤ 0.018  (CNOT gate error)\nCheck 4: faulty_qubits ∩ active_wires = ∅\nAll 4 checks complete in ≤ 10ms"]
            QPU_L["⚡ Local C++ AVX-512 Simulator\npennylane-lightning\ndefault.qubit / lightning.qubit\nLatency: 35–50ms per circuit\nCapacity: 1,200+ evals/min"]
            QPU_R["🔮 Cloud QPU Gateway\n(IBM Quantum Runtime / AWS Braket)\nActivated ONLY on full telemetry PASS\nCircuit cap: n ≤ 12 qubits, depth L ≤ 3\n(prevents 2¹² = 4,096 state OOM)"]
        end

        subgraph CRISPR_SVC["Container: crispr-engine  ·  python:3.11 + torch  ·  :8002 (internal)  ·  Built from EDI-CRISPR-Therapeutic repo"]
            direction TB
            CR_API["🌐 FastAPI :8002\nPOST /api/therapeutic/design\nGET  /api/therapeutic/health\nPOST /api/therapeutic/quantum-refine  ← Tier 3 lazy"]
            subgraph TIER1["Tier 1 — Instant Path · < 700ms (always runs)"]
                CR_LIT["📚 LitAgent\nFetches oncogene FASTA via MCP → NCBI"]
                CR_PAM["🔬 PAM Scanner — BOTH strands (G-1 fix)\n+ strand NGG  +  − strand CCN\nPAM fallback cascade: NGG→NAG→NG→SpRY (G-6 fix)"]
                CR_DES["🧬 DesignAgent\n20bp spacer generation\nDelivery modality filter (G-5)\nMin efficiency gate ≥ 60% (G-9 fix)"]
                CR_QKR["⚛️ Quantum Kernel Ranker\npam_quantum_kernel.py\nQSVM fidelity vs 500-gRNA reference DB\n8 qubits · O(N×K) — Doc 13 Solution 3"]
                CR_SAF["🛡️ SafetyAgent\noff_target_predictor_v3.py\nCNN-BiLSTM-Transformer ensemble · ROC-AUC 0.94"]
                CR_REP["🔧 RepairOutcomePredictor — PER CANDIDATE (G-2 fix)\nNHEJ / HDR / MMEJ / frameshift per gRNA\nCNN-BiGRU · cut_site_60bp per candidate"]
                CR_SUR["🧠 Neural Surrogate Ranker\nsurrogate_model.pt · 50 KB MLP\n< 2ms · ΔG binding energy (kcal/mol)\nVQE-trained offline (COSMIC + ClinVar)"]
            end
            subgraph TIER2["Tier 2 — Dual-gRNA QAOA · Combo mode only · +400ms"]
                CR_QAOA["dual_grna_qaoa.py\nSpCas9 + SaCas9 co-optimisation\n8 qubits (log₂(N_sp)+log₂(N_sa))\nClassical greedy fallback"]
            end
            subgraph TIER3["Tier 3 — Deep VQE · Lazy endpoint · 30–60s"]
                CR_VQE["VQE per base-pair fragment\npennylane-lightning C++ AVX-512\nFrozen-core: 6–10 qubits per fragment\nNeural Surrogate re-ranks with ΔG"]
            end
            CR_API --> TIER1
            CR_LIT --> CR_PAM --> CR_DES --> CR_QKR --> CR_SAF --> CR_REP --> CR_SUR
            TIER1 --> TIER2
            CR_API -.->|"POST /quantum-refine (lazy)"| TIER3
        end

        subgraph MCP_SVC["Container: bioinformatics-mcp  ·  python:3.11-slim  ·  :8004 (internal)"]
            MCP["🧪 Bioinformatics MCP Server\n────────────────────────────────\nbioinformatics_mcp_server.py\nBio Tools:\n• find_pam_sites\n• calculate_gc_content\n• fetch_ncbi_sequence\nQuantum Tools:\n• encode_quantum_state\n• generate_circuit_diagram  (QASM + SVG)\n• compute_quantum_kernel\n• calc_qfi_metric           (QFIM barren plateau)\n\n⚠️ Bypasses LLM biological safety filters\n   via strict structural tool execution"]
        end

        subgraph DB_SVC["Container: database  ·  postgres:16-alpine  ·  :5432 (internal)"]
            DB["🗄️ PostgreSQL Database\n────────────────────────────────\n• Workflow run history (keyed by task_id)\n• QML model prediction logs + Cq scores\n• Benchmark results (5-fold CV reports)\n• gRNA candidate records + safety scores\n• STATE_CHECKPOINT_DB overflow (durable)"]
        end

        subgraph REDIS_SVC["Container: redis-cache  ·  redis:7-alpine  ·  :6379 (internal)"]
            CACHE["⚡ Redis Cache\n────────────────────────────────\n• QuantumDiseaseState  (per task_id)\n• Async job queue  (training runs)\n• Real-time SSE status stream  (UI polling)\n• Rate limiting counters\n• Fallback STATE_CHECKPOINT_DB  (if DB down)"]
        end

        subgraph VOLUME["📦 Named Docker Volume  ·  crispr-data-vol  ·  Mounted: /data"]
            VOL["Large File Bus  (zero-copy shared storage)\n────────────────────────────────\n/data/uploads/{task_id}/input.csv     ← patient files\n/data/sequences/{gene}.fasta          ← NCBI FASTA\n/data/checkpoints/best_model.ckpt     ← PyTorch weights\n/data/qasm/{task_id}/circuit.qasm     ← quantum circuits\n/data/reports/{task_id}/benchmark.json"]
        end

    end

    subgraph EXTERNAL["☁️ External APIs  (injected via .env secrets — never hardcoded)"]
        GEMINI["🤖 Google Gemini API\n(LLM backbone for all 7 agents)"]
        NCBI["🧬 NCBI Entrez API\n(Genomic sequences / FASTA)"]
        ENSEMBL["🔬 Ensembl REST API\n(Genome annotations)"]
        CLINVAR["📋 ClinVar / COSMIC API\n(Pathogenic variant lookup)"]
        IBM_QPU["⚛️ IBM Quantum Runtime\n(Cloud QPU hardware)"]
        AWS_BRAKET["☁️ AWS Braket\n(Cloud QPU hardware — backup)"]
    end

    %% ── User ──────────────────────────────────────────────────────────
    BROWSER -- "HTTPS :3000" --> FE_UI

    %% ── Frontend ──────────────────────────────────────────────────────
    FE_UI -- "REST  POST /api/quantum/*" --> LG_CORE
    FE_UI -- "SSE  GET /api/status/{task_id}" --> CACHE
    FE_UI -- "multipart/form-data  upload" --> VOL

    %% ── LangGraph → Preprocessing ─────────────────────────────────────
    LG_CORE -- "Node 1–2  clean + route" --> PP_KNN
    PP_KNN --> PP_VAE --> PP_PATH

    %% ── LangGraph → Quantum Gateway ───────────────────────────────────
    LG_CORE -- "REST  POST /api/quantum/predict\n(Node 4: HybridExecutionAgent)" --> QGW

    %% ── Quantum Gateway → QML Engine ──────────────────────────────────
    QGW --> M_VQC
    QGW --> M_QSVM
    QGW --> M_HQNN
    QGW --> M_CLASSIC
    QGW --> M_CONF

    %% ── QML Engine → QPU Abstraction ──────────────────────────────────
    M_VQC -- "QASM circuit + n* qubits" --> QPU_T
    M_QSVM -- "Kernel matrix request" --> QPU_T
    QPU_T -- "TELEMETRY PASS" --> QPU_R
    QPU_T -- "TELEMETRY FAIL  (instant, no wait)" --> QPU_L

    %% ── LangGraph → CRISPR (Node 7 Detect-to-Treat Bridge) ───────────
    LG_CORE -- "Detect-to-Treat Handoff\noncogene symbol  +  Cq ≥ 0.85\n(Node 7: CRISPRTherapeuticHandoff)" --> CR_LIT
    CR_LIT --> CR_DES --> CR_SAF

    %% ── LangGraph → MCP ───────────────────────────────────────────────
    LG_CORE -- "MCP Protocol  tool-call" --> MCP
    CR_LIT -- "MCP Bridge  (fetch_ncbi_sequence)" --> MCP

    %% ── State & Persistence ───────────────────────────────────────────
    LG_CORE -- "SQLAlchemy ORM" --> DB
    LG_CORE -- "Redis-py  read/write  QuantumDiseaseState" --> CACHE
    CR_SAF -- "ORM  persist gRNA records" --> DB

    %% ── Shared Volume ─────────────────────────────────────────────────
    LG_CORE -- "reads patient file path" --> VOL
    M_CONF -- "reads model checkpoint" --> VOL
    CR_DES -- "writes FASTA + gRNA files" --> VOL
    MCP -- "writes QASM + circuit SVG" --> VOL

    %% ── External API Calls ────────────────────────────────────────────
    LG_CORE -- "GEMINI_API_KEY  (secret)" --> GEMINI
    MCP -- "NCBI_API_KEY  (secret)" --> NCBI
    MCP -- "HTTP" --> ENSEMBL
    MCP -- "HTTP" --> CLINVAR
    QPU_R -- "IBM_QUANTUM_TOKEN  (secret)" --> IBM_QPU
    QPU_R -- "AWS_BRAKET_KEY  (secret)" --> AWS_BRAKET

    %% ── Styling ───────────────────────────────────────────────────────
    classDef container  fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#e2e8f0
    classDef external   fill:#1c1917,stroke:#f59e0b,stroke-width:2px,color:#fef3c7
    classDef volume     fill:#052e16,stroke:#4ade80,stroke-width:2px,color:#dcfce7
    classDef user       fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#e0e7ff
    classDef qpu        fill:#1a0a2e,stroke:#a78bfa,stroke-width:2px,color:#ede9fe

    class FE_UI,LG_CORE,QGW,PP_KNN,PP_VAE,PP_PATH,M_VQC,M_QSVM,M_HQNN,M_CLASSIC,M_CONF,CR_LIT,CR_DES,CR_SAF,MCP,DB,CACHE container
    class QPU_T,QPU_L,QPU_R qpu
    class GEMINI,NCBI,ENSEMBL,CLINVAR,IBM_QPU,AWS_BRAKET external
    class VOL volume
    class BROWSER user
```

---

### 2. Container Responsibilities & Language Specialties

To maximize performance, memory safety, and ecosystem leverage, the architecture employs a polyglot microservices strategy. Each container is built in the programming language best suited to its specific mathematical, networking, or I/O responsibilities.

| # | Container | Primary Language / Stack | Exposed Port | Reason for Language Choice |
|---|---|---|---|---|
| 1 | `frontend` | **TypeScript** (Next.js) + **Rust** (Tauri) | `:3000` ✅ public | TypeScript dominates React UI ecosystems. Rust (via Tauri) provides a memory-safe, ultra-lightweight OS-native desktop shell. |
| 2 | `langgraph-engine` | **Python 3.11** (LangGraph / FastAPI) | `:8000` ✅ public | Python is the industry standard for LLM orchestration (LangChain/LangGraph) and complex state machine logic. |
| 3 | `quantum-gateway` | **Go (Golang)** (Fiber or Gin) | `:8001` 🔒 internal | Go is the undisputed king of high-throughput, low-latency API gateways and reverse proxies. It handles massive concurrent HTTP requests with minimal memory overhead via Goroutines. |
| 4 | `preprocessor` | **Python 3.11** (Pandas / scikit-learn) | `:8003` 🔒 internal | Python's data science ecosystem (Pandas/NumPy) is required for efficient KNN imputation and VAE matrix math. |
| 5 | `qml-engine` | **Python 3.11** (PyTorch / PennyLane) | none 🔒 | Deep learning (PyTorch) and quantum machine learning (PennyLane) strictly require Python bindings. |
| 6 | `qpu-abstraction` | **C++** (via Python bindings) | none 🔒 | The PennyLane-Lightning simulator is written in C++ (AVX-512 vectorization) to achieve <50ms bare-metal circuit simulation latency. |
| 7 | `crispr-engine` | **Python 3.11** (PyTorch / FastAPI) | `:8002` 🔒 internal | Built from `SchrodingTx` repo. Python is required to run the Neural Surrogate (`.pt` PyTorch models) and deep learning Repair Outcome Predictors. |
| 8 | `bioinformatics-mcp` | **Python 3.11** (Biopython / MCP) | `:8004` 🔒 internal | Biopython provides the most mature parsers and tools for NCBI/Entrez sequence fetching. |
| 9 | `database` | **C** (PostgreSQL) | `:5432` 🔒 internal | Durable storage — runs, benchmarks, gRNA records |
| 10 | `redis-cache` | **C** (Redis) | `:6379` 🔒 internal | State store, async job queue (3 lanes), PAM gene cache |
| — | `crispr-data-vol` | Named Volume | — | Zero-copy shared file bus for genomic data & model weights |

**Phase 1 additions** (Doc 13 enterprise patterns — additive, do not break Phase 0):

| # | Container | Image Base | Purpose |
|---|---|---|---|
| 11 | `langgraph-worker` ×4 | `python:3.11-slim` | Async Redis Streams consumer — 4 replicas processing STANDARD/BACKGROUND lanes |
| 12 | `pgbouncer` | `pgbouncer:1.21-alpine` | PostgreSQL connection pooler — prevents connection exhaustion under concurrent load |

> [!NOTE]
> Only `frontend` (`:3000`) and `langgraph-engine` (`:8000`) are reachable from the host machine. All other containers exist exclusively on the private `crispr-net` bridge network. The `crispr-engine` is internal-only at `:8002` — it is called by `langgraph-engine`, never directly from the browser.


---

## 3. The Orchestrator: Docker Compose

**Docker Compose** manages startup order, health checks, network binding, volume mounts, and secret injection from a single `docker-compose.yml`. No container starts until its dependencies pass their health probe.

```
STARTUP ORDER (enforced by depends_on + healthcheck)
─────────────────────────────────────────────────────────
  1.  database            pg_isready probe every 5s
  2.  redis-cache         redis-cli PING probe
  3.  bioinformatics-mcp  GET /health probe
  4.  preprocessor        GET /health probe
  5.  qpu-abstraction     GET /health probe
  6.  qml-engine          GET /health probe (loads .ckpt from volume)
  7.  crispr-engine       GET /health probe (loads off_target weights)
  8.  quantum-gateway     GET /health probe (waits for qml-engine)
  9.  langgraph-engine    GET /health (waits for gateway + redis + db)
  10. frontend            ready when langgraph-engine is healthy
```

```yaml
# docker-compose.yml (key excerpt — Phase 0 single-node)
version: "3.9"

networks:
  crispr-net:
    driver: bridge

volumes:
  crispr-data-vol:

services:
  database:
    image: postgres:16-alpine
    env_file: .env
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "postgres"]
      interval: 5s
      retries: 5
    networks: [crispr-net]
    volumes: [crispr-data-vol:/data]

  crispr-engine:                          # Built from separate EDI-CRISPR-Therapeutic repo
    build: ../EDI-CRISPR-Therapeutic/backend
    ports: []                             # no host exposure — internal only
    expose: ["8002"]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8002/api/therapeutic/health"]
      interval: 10s
      retries: 3
    environment:
      - NCBI_API_KEY=${NCBI_API_KEY}
    depends_on:
      redis-cache: { condition: service_healthy }
    networks: [crispr-net]
    volumes: [crispr-data-vol:/data]

  langgraph-engine:
    build: ./backend
    env_file: .env
    ports: ["8000:8000"]
    environment:
      - THERAPEUTIC_SERVICE_URL=http://crispr-engine:8002   # Node 7 handoff target
    depends_on:
      database:         { condition: service_healthy }
      redis-cache:      { condition: service_healthy }
      quantum-gateway:  { condition: service_healthy }
      crispr-engine:    { condition: service_healthy }
    networks: [crispr-net]
    volumes: [crispr-data-vol:/data]

  qml-engine:
    build: ./backend/src/quantum
    networks: [crispr-net]          # no ports: — fully internal
    volumes: [crispr-data-vol:/data]

  frontend:
    build: .
    ports: ["3000:3000"]
    depends_on:
      langgraph-engine: { condition: service_healthy }
    networks: [crispr-net]
    volumes: [crispr-data-vol:/data]
```


**Key commands:**

| Command | Effect |
|---|---|
| `docker-compose up --build` | Full cold start — builds all images |
| `docker-compose up langgraph-engine` | Start a single service with its deps |
| `docker-compose logs -f qml-engine` | Stream logs from the QML container |
| `docker-compose down -v` | Stop all containers and delete volumes |

---

## 4. Internal 7-Node LangGraph Flow

> This diagram shows the **data pipeline inside the `langgraph-engine` container** — the 7 nodes that form the quantum diagnostic state machine. All nodes read/write to a shared `QuantumDiseaseState` dictionary (persisted to Redis and PostgreSQL).

```mermaid
flowchart TD
    Start(["🟢 Clinician Request\nPOST /api/quantum/predict\n(task_id generated)"])

    subgraph N1["Node 1 · IngestionAgent 📥  ~12ms"]
        I1["Pydantic v2 schema quarantine\n(corrupt rows flagged, not crashed)"]
        I2["KNN missing value imputation\n(5-nearest cohort neighbours)"]
        I3["Winsorization  (±4σ capping)\n+ Z-score normalization\n→ features scaled to [-π, π]"]
    end

    subgraph N2["Node 2 · Meta-Routing Brain 🧠  ~5ms"]
        R1["Full-vector Clinical Profiling\n(Mahalanobis distance  ·  Mutual Information\n·  epistasis markers)  — no sub-sampling"]
        R2{"Clinical Case Type?"}
        RA["Case A · Standard / Orthogonal\nClear signals, low cross-correlation\n→ Classical Only  (XGBoost, ~0.1s)"]
        RB["Case B · High-Epistasis\nDense multi-morbidity / RNA-seq\n→ Quantum Only  (VQC / QSVM)"]
        RC["Case C · Anomalous / Borderline\nConflicting signals, rare presentation\n→ Dual-Track  (run both in parallel)\nNode 6 arbitrates winner"]
        R3["Dynamic Qubit Provisioning\nn* = clip(⌈log₂(Eff. Dim)⌉, 4, 14)\n(data-driven, not hardcoded)"]
        R4["Biological Pathway Decomposition\nDNA Repair  → Qubits 0–1\nCell Cycle   → Qubits 2–3\nGrowth Sig.  → Qubits 4–5\nApoptosis    → Qubits 6–7"]
        R5["ClinVar Pathogenic Bypass\nknown variant detected?\n→ Δθ = +π/2 on matching qubit\n(causal signal preserved)"]
    end

    subgraph N3["Node 3 · QuantumEncodingAgent ⚛️  ~5ms"]
        E1{"Encoding Strategy\n(from Node 2 routing)"}
        E2["Angle Embedding\n|ψ₀⟩ = ⊗ Ry(arctan(xⱼ))|0⟩\n→ Tabular / Clinical EHR data"]
        E3["ZZ-Feature Map\nEntangled Pauli expansion\n→ Genomic RNA-seq / QSVM"]
        E4["Generate QASM string + SVG\n→ stored in QuantumDiseaseState\n→ written to /data/qasm/ volume\n→ pushed to UI Circuit Visualizer"]
    end

    subgraph N4["Node 4 · HybridExecutionAgent ⚡  ~35–50ms"]
        T1["Deterministic Telemetry\n4 binary checks in ≤ 10ms\n(TCP · queue · ε_CX · faulty qubits)"]
        T2{"All 4 checks\nPASS?"}
        T3["☁️ Remote QPU\nIBM Quantum / AWS Braket\nasync dispatch"]
        T4["⚡ Local C++ Simulation\nPennyLane-Lightning AVX-512\nInstant fallback — zero disruption"]
        T5["Measure Pauli-Z: ⟨Zⱼ⟩ ∈ [-1, +1]\nEstimate state purity: γ = Tr(ρ²)\n→ write to QuantumDiseaseState"]
    end

    subgraph N5["Node 5 · QXaiAgent 🔍  (Lazy — Off Critical Path)"]
        X1["Fast path  (always runs)\nCq = Tr(ρ²) × |⟨Z⟩|\n→ written to state immediately"]
        X2["⚠️ Lazy path  (deferred)\nOnly triggers on\nPOST /api/quantum/explain\n(separate endpoint, not /predict)"]
        X3["Parameter-Shift Gradient Attribution\nSⱼ = |ŷ(xⱼ+π/2) - ŷ(xⱼ-π/2)| / 2\n48 circuit runs — background job"]
        X4["Map gradients → named biomarkers\nArea Worst: 38%\nBRCA1 Abundance: 18%  …etc"]
    end

    subgraph N6["Node 6 · BenchmarkOrchestrator ⚖️  ~15ms"]
        B1["Classical Baselines run in parallel\nXGBoost  ·  Random Forest  (~4ms)"]
        B2{"Cq ≥ 0.85\nthreshold?"}
        B3["Gate 2: All 3 models agree?\n(QML · XGBoost · RF within 5%)"]
        B4["✅ VERIFIED QUANTUM CONSENSUS\nP_final = 0.70·P_qml\n         + 0.15·P_xgb\n         + 0.15·P_rf"]
        B5["⚠️ CLASSICAL FALLBACK ACTIVE\nstatus: needs_human_review\nUI shows amber card"]
        B6{"Q-XAI attributed\na known oncogene?\n(KRAS / EGFR / BRCA1…)"}
    end

    subgraph N7["Node 7 · CRISPR Therapeutic Handoff 🧬  (TherapeuticHandoffClient)"]
        C1["HTTP POST to crispr-engine :8002\n/api/therapeutic/design\n(source: early_detection, oncogene, P(Malignant), task_id)"]
        C2["⚡ Graceful Degradation\nIf crispr-engine offline → therapeutic_status: service_unavailable\nDiagnostic result still returned — no crash"]
        C3["On success → therapeutic_guides written to state\n• strand (+/−) per candidate  (G-1 fix)\n• quantum_similarity score\n• surrogate_e_binding (ΔG kcal/mol)\n• repair_outcome per candidate  (G-2 fix)\n• efficiency_warning if < 60% threshold (G-9)"]
    end

    End(["🏁 Diagnostic JSON Response\n~116ms total wall-clock"])
    Therapy(["💊 Ranked gRNA Candidates\nwith Safety Scores"])

    %% ── Main flow ──────────────────────────────────────────
    Start --> N1
    I1 --> I2 --> I3 --> N2

    R1 --> R2
    R2 -->|"Case A"| RA --> N6
    R2 -->|"Case B"| RB --> R3 --> R4 --> R5 --> N3
    R2 -->|"Case C (dual)"| RC --> N3
    RC -.->|"also runs classical"| N6

    %% ── Encoding ────────────────────────────────────────────
    E1 -->|"Angle"| E2 --> E4
    E1 -->|"ZZ-Map"| E3 --> E4
    E4 --> N4

    %% ── Execution ───────────────────────────────────────────
    T1 --> T2
    T2 -->|"Pass"| T3 --> T5
    T2 -->|"Fail"| T4 --> T5

    %% ── XAI & Benchmark ─────────────────────────────────────
    T5 --> X1
    X1 --> N6
    X2 -.->|"on-demand only"| X3 --> X4

    %% ── Arbitration ─────────────────────────────────────────
    B1 --> B2
    B2 -->|"Yes"| B3
    B3 -->|"Agree"| B4 --> B6
    B3 -->|"Disagree"| B5 --> B6
    B2 -->|"No"| B5

    %% ── Terminal routing ────────────────────────────────────
    B6 -->|"Yes  (actionable oncogene)"| N7
    B6 -->|"No"| End
    N7 --> C1 --> C2
    C2 -->|"service_unavailable"| End
    C1 -->|"success"| C3 --> Therapy
```

---

## 5. Quantum Execution & QPU Abstraction Layer

The `qpu-abstraction` container is a **hardware-agnostic execution layer**. No other container talks directly to IBM Quantum or AWS Braket — all quantum compute requests are routed through here, enabling seamless local ↔ cloud switching.

```
         qml-engine  sends QASM circuit string
                           │
                           ▼
         ┌────────────────────────────────────────────────┐
         │   telemetry_evaluator.py                       │
         │   4 DETERMINISTIC BINARY CHECKS  (≤ 10ms)     │
         │                                                │
         │  Check 1 · TCP Socket                          │
         │   socket.create_connection("ibm-quantum", 443) │
         │   PASS → continue  │  FAIL → instant fallback  │
         │                                                │
         │  Check 2 · QPU Queue Depth                     │
         │   backend.status().pending_jobs ≤ 15           │
         │   PASS → continue  │  FAIL → instant fallback  │
         │                                                │
         │  Check 3 · CNOT Gate Calibration               │
         │   median ε_CX ≤ 0.018  (1.8% gate error)      │
         │   PASS → continue  │  FAIL → instant fallback  │
         │                                                │
         │  Check 4 · Faulty Qubit Overlap                │
         │   faulty_qubits ∩ active_wires = ∅             │
         │   PASS → continue  │  FAIL → instant fallback  │
         └────────────────────────────────────────────────┘
                           │
              ┌────────────┴────────────┐
         ALL 4 PASS               ANY FAIL
              │                        │
              ▼                        ▼
    ☁️  Remote QPU            ⚡ pennylane-lightning
    IBM Quantum / AWS Braket   C++ AVX-512  <50ms
    Dispatched asynchronously  Instant · zero disruption
```

> [!IMPORTANT]
> **Memory Wall Protection**: The `qpu-abstraction` API gateway hard-caps all circuits to **n ≤ 12 qubits** and **depth L ≤ 3 layers** before dispatching execution. At n = 12, the state vector holds exactly $2^{12} = 4,096$ complex numbers (~65 KB). Allowing n = 20 would require $2^{20} = 1,048,576$ entries (~32 MB per circuit), causing OOM on parallel patient batches. This cap is **enforced at the container API boundary**, not in model code, ensuring no single model bug can bypass it.

---

## 6. Network Topology & Port Exposure Strategy

```
Internet / Hospital LAN / Clinic WiFi
        │
        ▼
[ Host Machine ]
    ├── :3000  →  frontend container        ← Clinician browser / Tauri shell
    └── :8000  →  langgraph-engine          ← Dev/testing direct API access

                  ╔══════════════════════════════════════════════╗
                  ║       crispr-net  (private bridge)           ║
                  ║                                              ║
                  ║  preprocessor         :8003  (internal)     ║
                  ║  quantum-gateway      :8001  (internal)     ║
                  ║  qml-engine           no port  🔒           ║
                  ║  qpu-abstraction      no port  🔒           ║
                  ║  crispr-engine        no port  🔒           ║
                  ║  bioinformatics-mcp   :8002  (internal)     ║
                  ║  database             :5432  (internal)     ║
                  ║  redis-cache          :6379  (internal)     ║
                  ╚══════════════════════════════════════════════╝

🔒 QML models, QPU layer, CRISPR engine, database, and Redis
   are COMPLETELY INVISIBLE to the outside network.
   A remote attacker cannot reach them even if the frontend is compromised.
```

---

## 6b. Container Deep-Dive: `quantum-gateway` (Go / Fiber)

> [!IMPORTANT]
> This container is the **sole public entry point for all QML traffic**. Neither the `qml-engine` nor the `langgraph-engine` is reachable without passing through this gateway. It is written in **Go 1.22 with the Fiber framework** — chosen because Go Goroutines make it trivially cheap to handle thousands of concurrent connections at sub-millisecond overhead, something that is impossible with Python's GIL.

### Why Go Instead of Python?

| Concern | Python (FastAPI) | Go (Fiber) |
|---|---|---|
| **Concurrency model** | Thread-per-request blocked by GIL | True Goroutines — 2 KB stack, millions concurrent |
| **Cold-start latency** | ~2–4 s (loading NumPy/torch imports) | ~10 ms (static binary) |
| **Final Docker image size** | ~800 MB (python-slim + deps) | ~12 MB (scratch + binary) |
| **CPU overhead per request** | ~0.5ms Python interpreter overhead | ~0.02ms — bare metal |
| **Memory per idle connection** | ~2 MB per thread | ~8 KB per Goroutine |

At 1,200 concurrent patient evals/min, Go handles the fan-in with virtually zero memory pressure.

### Middleware Stack (applied to every request in order)

```
Incoming HTTP request
        │
        ▼ ① recover.New()         — panic → 500, never crash the process
        │
        ▼ ② requestid.New()       — attach X-Request-ID for log correlation
        │
        ▼ ③ logger.New()          — structured access log (latency, IP, status)
        │
        ▼ ④ compress.New()        — Brotli/gzip response compression
        │
        ▼ ⑤ cors.New()            — restrict to frontend + langgraph-engine origins
        │
        ▼ ⑥ NewRateLimiter()      — sliding-window, per-IP, 60 req/min
        │                            X-RateLimit-* headers on every response
        │
        ▼ ⑦ ValidateXxxRequest()  — per-route JSON schema validation
        │                            returns 422 + FieldError list on failure
        │                            stores cleaned body in fiber.Ctx locals
        │
        ▼ ⑧ Guard(CircuitBreaker) — 3-state breaker per upstream
        │                            CLOSED → allow | OPEN → 503 fail-fast
        │                            HALF-OPEN → probe, then close/re-open
        │
        ▼ ⑨ proxy.Do()            — fasthttp raw TCP forward to upstream
                                     (validated body replaces original body)
```

### File Structure

```
backend/quantum-gateway/
├── main.go                      Boot sequence: config → logger → Fiber → routes → listen
├── go.mod                       Go module manifest (Fiber v2, zap, fasthttp)
├── Dockerfile                   Multi-stage: golang:1.22-alpine builder → scratch runtime
├── .env.example                 All configurable knobs with sane defaults
├── config/
│   └── config.go                Typed config struct — reads from env, never hardcodes
├── middleware/
│   ├── ratelimit.go             Per-IP sliding-window rate limiter (sync.Map, zero deps)
│   ├── circuitbreaker.go        3-state CB with RWMutex — one instance per upstream
│   └── validate.go              Schema structs + per-route validation middleware factories
├── proxy/
│   └── proxy.go                 fasthttp-backed reverse proxy — forwards cleaned bodies
└── routes/
    └── quantum_routes.go        Route table wiring validation + CB + proxy for every endpoint
```

### Circuit Breaker Behaviour

```
              consecutive_failures >= threshold (default: 5)
CLOSED ──────────────────────────────────────────────────────▶ OPEN
                                                                  │
              upstream is silent for timeout (default: 30s)       │
◀─────────────────────────────────────────────────────────────────┘
HALF-OPEN (let one probe request through)
      │
      ├── probe succeeds ──▶ CLOSED (reset failures to 0)
      └── probe fails    ──▶ OPEN   (restart timeout)
```

When OPEN, the gateway returns `503 Service Unavailable` with `{"error": "upstream_unavailable"}` instantly — no connection is attempted and no thread is blocked.

---

## 6c. Container Deep-Dive: `langgraph-engine` (Python 3.11)

> [!IMPORTANT]
> This is the **brain** of SchrodingDx. It receives all clinical feature maps from the quantum-gateway and runs them through the 7-node quantum state machine. It is the **only container with network access to the crispr-engine** (Node 7 therapeutic handoff).

### What This Container Does

The `langgraph-engine` runs a fully async 7-node LangGraph state machine (`langgraph_qml.py`) that transforms raw clinical feature data into a final malignancy probability, a quantum confidence score (Cq), and — when appropriate — a CRISPR therapeutic gRNA design request.

### Node-by-Node Breakdown

| Node | Name | Time | What It Does |
|---|---|---|---|
| 1 | **IngestionAgent** | ~12ms | Pydantic schema quarantine → KNN imputation → Winsorization ±4σ → Z-score → arctan angular encoding |
| 2 | **MetaRoutingBrain** | ~5ms | Mahalanobis distance proxy → Case A/B/C routing → `n_qubits = clip(⌈log₂(EffDim)⌉, 4, 12)` → 4 pathway scores → ClinVar +π/2 bypass |
| 3 | **QuantumEncodingAgent** | ~5ms | Angle Embedding (EHR data) or ZZ-Feature Map (RNA-seq) → QASM 3.0 string → shared volume `/data/qasm/` |
| 4 | **HybridExecutionAgent** | ~45ms | 4 telemetry checks (TCP, queue depth, gate error, faulty qubits) → cloud QPU or `pennylane-lightning` C++ fallback |
| 5 | **QXaiAgent** | ~1ms | Fast Cq = Tr(ρ²) × |⟨Z⟩| always; lazy parameter-shift gradients on `/api/quantum/explain` only |
| 6 | **BenchmarkOrchestrator** | ~15ms | XGBoost + RF in parallel → Cq ≥ 0.85 gate → 70/15/15 weighted ensemble → oncogene attribution |
| 7 | **CRISPRTherapeuticHandoff** | ~0–700ms | HTTP POST to SchrodingTx crispr-engine only when P(M) ≥ 0.85 AND oncogene ∈ ACTIONABLE_SET |

**Total pipeline wall time**: Case A classical ~45ms · Case B quantum ~85ms · Case C dual ~90ms

### Case Routing Logic

```
Angular features (Node 1)
        │
        ▼ Node 2: MetaRoutingBrain
        │
        ├── Case A: cross_correlation < 0.15 AND no ClinVar bypass
        │   → Skip Nodes 3,4,5 entirely
        │   → Jump directly: 1→2→6→7 (fastest path, ~45ms)
        │
        ├── Case B: entropy > 1.2 OR ClinVar bypass present
        │   → Full quantum: 1→2→3→4→5→6→7
        │   → ZZ-Feature Map for ≥6 qubits
        │
        └── Case C: ambiguous
            → Both tracks in parallel: 1→2→3→4→5→6→7
            → Node 6 arbitrates with Cq gate
```

### Node 7 — Detect-to-Treat Bridge

```
P(Malignant) ≥ 0.85
AND oncogene ∈ {KRAS, EGFR, BRCA1, BRCA2, TP53, BRAF, ALK, ...}
        │
        ▼ HTTP POST /api/therapeutic/design → SchrodingTx crispr-engine
        │   payload: { source: "early_detection", oncogene, disease_probability }
        │
        ├── Response received → state["therapeutic_guides"] populated
        │
        └── Timeout / 503 → state["therapeutic_status"] = "service_unavailable"
                          → diagnostic result still returned (NO CRASH)
```

### File Structure

```
backend/
├── langgraph_qml.py             7-node async state machine (QuantumDiagnosticPipeline)
├── langgraph_engine.py          Original CRISPR engine (preserved — not modified)
├── main.py                      FastAPI — serves both engines; QML routes at /api/quantum/*
├── requirements.txt             Added: pennylane, pennylane-lightning, redis[asyncio], xgboost
└── src/
    └── clients/
        └── therapeutic_client.py  Thin httpx wrapper for Node 7 HTTP handoff
```

### State Persistence Strategy

```
Every node calls _checkpoint(state):
  1. Writes to in-memory STATE_CHECKPOINT_DB dict (always — zero-latency)
  2. Writes to Redis key "task:{id}" with 1h TTL (if Redis available)
  3. Publishes to Redis pub/sub channel "stream:{id}" (powers SSE)

SSE stream endpoint reads from Redis pub/sub first;
falls back to 500ms polling of in-memory dict if Redis is down.
```

---

## 6d. Container Deep-Dive: `preprocessor` (Python 3.11)

> [!IMPORTANT]
> The preprocessor is the **data quality gateway** for the quantum pipeline. Raw clinical/genomic feature maps are messy — missing values, outliers, mixed types, non-numeric rsIDs. This container cleans, normalises, and transforms them into QASM-safe angular tensors before any qubit encoding happens. The `langgraph-engine` never handles raw data directly.

### What This Container Does

Exposes **POST /api/ingest** (`:8003`, internal-only) which accepts a raw patient feature map and returns a `PreprocessedResult` with everything the `qml-engine` needs to start encoding — imputed values, angular features, recommended qubit count, pathway scores, and ClinVar bypass flags.

### 4-Stage Pipeline (~11–15ms total)

```
Raw clinical/genomic features (Dict[str, Any])
        │
        ▼ Stage 1 · KNN Imputation  (~8–12ms)
        │   pipeline/imputer.py
        │   • Ring buffer of 512 recent complete rows per modality
        │   • Missing field → inverse-distance weighted mean of k=5 nearest rows
        │   • Cold start: WDBC reference medians (569-sample public cohort)
        │   • Thread-safe (Lock-protected ring buffer)
        │
        ▼ Stage 2 · Winsorization + Z-score + Angular Encoding  (~2ms)
        │   pipeline/normaliser.py
        │   • Winsorize: cap at μ ± 4σ (prevents extreme lab values deforming covariance)
        │   • Z-score: z = (x − μ) / σ  →  unit normal
        │   • Angular: θ = arctan(z)  →  bounded [-π/2, π/2] for Ry rotation gates
        │   • ClinVar bypass: known pathogenic rsID → Δθ = +π/2 on DNA repair qubit
        │
        ▼ Stage 3 · β-VAE Disentanglement  (~0.5ms)
        │   pipeline/vae.py
        │   β = 4.0 — strong ELBO penalty forces independence between latent codes
        │   Architecture:  FC(n → 128) → ReLU → FC(128 → 64) → ReLU → μ, log σ²
        │   Reparameterise: z = μ + ε·exp(0.5·log σ²),  ε ~ N(0,I)
        │   Output:  orthogonal z-codes  [z_cardio, z_oncology, z_neuro, z_metabolic...]
        │   Reconstruction loss returned as anomaly score proxy
        │   Graceful fallback: lazy torch import — service starts without PyTorch
        │
        ▼ Stage 4 · Biological Pathway Decomposition  (~0.5ms)
            pipeline/pathway_decomposer.py
            4 pathway scores (0.0 – 1.0) mapped to qubit pairs:
              DNA Repair (BRCA1/2, ATM, CHEK2…)  → Qubits 0–1
              Cell Cycle (TP53, RB1, CDKN2A…)    → Qubits 2–3
              Growth Sig. (KRAS, EGFR, BRAF…)    → Qubits 4–5
              Apoptosis   (BCL2, MCL1, BAX…)      → Qubits 6–7
```

### Dynamic Qubit Recommendation

```python
n_qubits = clip(⌈log₂(eff_dim)⌉, 4, 12)
eff_dim  = min(n_features, latent_dim)   # latent_dim = 8 from β-VAE

encoding_strategy = "zz_feature_map"  if n_qubits >= 6   # RNA-seq / genomic
                  = "angle"            if n_qubits < 6    # EHR / clinical
```

### File Structure

```
backend/preprocessor/
├── main.py                      FastAPI :8003 — ThreadPoolExecutor for CPU tasks
├── requirements.txt             fastapi, uvicorn, numpy, torch (CPU-only)
├── Dockerfile                   2-stage build → python:3.11-slim runtime
├── .env.example                 All configurable env vars
└── src/
    ├── config.py                Environment config, pathway gene lists, pathogenic variants
    ├── schemas.py               Pydantic v2 IngestRequest, PreprocessedResult
    └── pipeline/
        ├── imputer.py           KNN + ring buffer + WDBC cold-start medians
        ├── normaliser.py        Winsorise + Z-score + arctan + ClinVar bypass
        ├── vae.py               β-VAE (β=4.0) Encoder/Decoder, checkpoint management
        ├── pathway_decomposer.py  KEGG/Reactome 4-pathway scoring
        └── orchestrator.py      Chains all 4 stages, collects timing
```

### Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/ingest` | POST | Main preprocessing pipeline (~11–15ms) |
| `/health` | GET | Liveness probe — Docker HEALTHCHECK |
| `/readyz` | GET | Readiness probe — blocks downstream startup |
| `/api/vae/train` | POST | Offline β-VAE fine-tuning (background task) |
| `/api/vae/status` | GET | Training job status |

---

## 7. API Key & Secret Management Strategy

> [!CAUTION]
> API Keys must **NEVER** be hardcoded in any source file or committed to git. All secrets flow exclusively through the `.env` file, which is listed in `.gitignore`.










**`.env` file (gitignored — never committed):**

```bash
# LLM
GEMINI_API_KEY=AIza...

# Bioinformatics
NCBI_API_KEY=...

# Quantum Cloud Hardware
IBM_QUANTUM_TOKEN=...
AWS_BRAKET_KEY_ID=...
AWS_BRAKET_SECRET_KEY=...

# Database
POSTGRES_USER=crispr_user
POSTGRES_PASSWORD=...
POSTGRES_DB=crispr_platform

# Cache
REDIS_PASSWORD=...
```

**Secret-to-container mapping:**

| Secret | Container | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | `langgraph-engine` | LLM backbone for all 7 agent nodes |
| `NCBI_API_KEY` | `bioinformatics-mcp` | Rate-limited FASTA sequence fetching |
| `IBM_QUANTUM_TOKEN` | `qpu-abstraction` | Cloud QPU dispatch (telemetry PASS only) |
| `AWS_BRAKET_KEY_ID` / `SECRET_KEY` | `qpu-abstraction` | Cloud QPU backup provider |
| `POSTGRES_PASSWORD` | `database` + `langgraph-engine` | DB authentication |
| `REDIS_PASSWORD` | `redis-cache` + `langgraph-engine` | Cache authentication |

---

## 8. Data Flow: Large Genomic Files

> [!WARNING]
> Sending multi-MB FASTA / RNA-seq files as REST API request bodies causes TCP connection timeouts and memory pressure in the receiving container. The platform resolves this with a **shared named volume as a zero-copy file bus**.

```
Clinician uploads CSV / FASTA  (could be 50+ MB for RNA-seq)
          │
          ▼  multipart/form-data  →  frontend container
          │
          │  frontend saves to:  /data/uploads/{task_id}/input.csv
          │                                         ↑
          │                              crispr-data-vol (shared)
          │
          ▼  sends ONLY the file path + task_id via REST
    langgraph-engine reads /data/uploads/{task_id}/input.csv
          │
          ├── preprocessor reads + writes cleaned arrays
          ├── qml-engine writes model .ckpt  → /data/checkpoints/
          ├── crispr-engine writes FASTA     → /data/sequences/{gene}.fasta
          ├── bioinformatics-mcp writes QASM → /data/qasm/{task_id}/
          └── benchmark results              → /data/reports/{task_id}/benchmark.json
```

**Only lightweight metadata travels over REST APIs.**
**All bulk genomic and model data travels zero-copy via the shared volume.**

---

## 9. Failure Isolation & Autonomous Fallbacks

The microservices architecture provides **blast-radius containment** — a crash in any one container cannot cascade to others. The system is designed so the classical diagnostic path (XGBoost + Random Forest) is always available as a safety floor.

| Failure Scenario | Affected Container | Autonomous Fallback |
|---|---|---|
| **Cloud QPU unreachable** | `qpu-abstraction` | Telemetry Check 1 FAIL → instant `pennylane-lightning` C++ sim. Zero user disruption. |
| **QPU gate calibration drift** | `qpu-abstraction` | Check 3 FAIL (ε_CX > 0.018) → local sim. Prevents garbage results on noisy hardware. |
| **QML Engine OOM / crash** | `qml-engine` | `quantum-gateway` returns HTTP 503 → `langgraph-engine` activates classical-only mode. |
| **Preprocessor down** | `preprocessor` | `langgraph-engine` retries 3× with exponential backoff; surfaces error to UI after timeout. |
| **CRISPR Engine down** | `crispr-engine` | `TherapeuticHandoffClient` catches `httpx.RequestError` → returns `None` → `therapeutic_status: "service_unavailable"` → diagnostic result still returned. UI shows amber "gRNA unavailable" banner. **Pipeline never crashes.** |
| **MCP Server down** | `bioinformatics-mcp` | CRISPR pipeline queues FASTA fetch; retries on recovery. Bio-tool calls deferred. |
| **Redis down** | `redis-cache` | `langgraph-engine` falls back to in-memory `STATE_CHECKPOINT_DB` dict. SSE stream degrades but core inference unaffected. |
| **Database down** | `database` | Results buffered in Redis; flushed to DB on recovery via write-behind strategy. No data loss. |
| **Low quantum confidence** | *(logic gate, not container)* | Node 6: if Cq < 0.85, classical ensemble overrides. Status flags `needs_human_review`. |
| **Frontend crash** | `frontend` | All 9 backend containers continue running. State preserved in Redis. User can hard-refresh and resume. |

> [!NOTE]
> The system cannot mathematically perform *worse* than classical baselines. Node 6's dual-track arbitration guarantees XGBoost always runs in parallel, regardless of quantum container health.

---

## 10. Scalability & Hardware Resource Limits

### Compute Capacity

| Resource | Spec | Impact |
|---|---|---|
| **8-qubit state vector** | $2^8 = 256$ complex numbers ≈ **4 KB** | Negligible memory per circuit |
| **12-qubit state vector** (hard cap) | $2^{12} = 4,096$ complex numbers ≈ **65 KB** | Safe maximum per circuit |
| **Single inference latency** | **35–50 ms** (C++ AVX-512 lightning) | Sub-second diagnostic response |
| **Batch throughput** | **1,200+ patient evals/min** on 8-core workstation | Suitable for clinic-scale deployment |
| **Concurrent SSE streams** | Handled by Redis pub/sub — virtually unlimited | Supports multi-clinician sessions |

### Minimum Hardware Requirements (per doc 07)

| Tier | CPU | RAM | GPU | Notes |
|---|---|---|---|---|
| **Rural Clinic (minimum)** | Any 64-bit Quad-Core (i5 8th Gen+, M1+) | 8 GB | None | Zero physical QPU needed. Local C++ sim covers everything. |
| **Hospital Server (recommended)** | 8-Core i7 / Xeon / Ryzen 7 with AVX-512 | 16 GB | NVIDIA RTX (CUDA 12) | `cuQuantum` acceleration available for `qml-engine`. |
| **Research / SIH Demo** | Any modern laptop | 8 GB | None | `docker-compose up --build` — entire platform running in one command. |

### Docker Image Size Targets

| Container | Estimated Image Size | Strategy |
|---|---|---|
| `frontend` | ~200 MB | Multi-stage build: build node → copy `/out` to nginx-alpine |
| `langgraph-engine` | ~800 MB | `python:3.11-slim` + deps; no torch (handled by qml-engine) |
| `qml-engine` | ~3.5 GB | PyTorch + PennyLane; largest image; built separately |
| `qpu-abstraction` | ~600 MB | `pennylane-lightning` only; no full PyTorch stack |
| `preprocessor` | ~400 MB | scikit-learn + pandas + biopython only |
| `crispr-engine` | ~1.2 GB | torch (for off-target CNN + repair predictor models). **Does NOT include** `pyscf`/`openfermion` (+1.3 GB) — Neural Surrogate trained offline; only `surrogate_model.pt` (50 KB) and `validated_grna_db.pkl` (50 KB) ship in image. |
| `bioinformatics-mcp` | ~350 MB | biopython + requests only |
| `database` | ~80 MB | Official postgres:16-alpine |
| `redis-cache` | ~40 MB | Official redis:7-alpine |

---

## 11. Phase 1 Enterprise Architecture (Doc 13 Patterns)

> [!NOTE]
> Phase 1 is **purely additive** — all Phase 0 containers and code remain unchanged. These patterns are enabled by deploying additional services and updating the Redis/worker configuration.

### Three Performance Bottlenecks Solved (Doc 13 Section 2–4)

| Bottleneck | Problem | Phase 1 Solution |
|---|---|---|
| **Synchronous LangGraph** | Each Node 7 call blocks the FastAPI thread for 700ms | `worker.py` async Redis Streams consumer — `langgraph-engine` submits job and returns task_id immediately |
| **PAM site recomputation** | KRAS queried by 10 patients → PAM scan runs 10 times | PAM gene cache in Redis: `pam:{gene_symbol}:{pam_type}` → 24h TTL → O(1) repeated lookups |
| **O(N²) kernel** | Full pairwise QSVM kernel between N candidates × N candidates | Reference Kernel: `ReferenceKernelRanker` pre-loads K=500 validated gRNAs at startup → O(N×K) per request |

### Async Worker Architecture

```
POST /api/quantum/predict
       │
       ▼  (returns task_id immediately — < 5ms)
langgraph-engine  ──XADD──▶  redis:URGENT_QUEUE   (P(Malignant) ≥ 0.90)
                             redis:STANDARD_QUEUE  (normal diagnostic)
                             redis:BACKGROUND_QUEUE (batch / train)
                                      │
                                      ▼ XREADGROUP (competing consumers)
                            ┌─────────────────────────┐
                            │  langgraph-worker ×4    │
                            │  (4 Python replicas)    │
                            │  Processes state machine│
                            │  Writes result to Redis │
                            └─────────────────────────┘
                                      │
                                      ▼
GET /api/status/{task_id}  ──SSE──▶  Browser (real-time result polling)
```

### PAM Gene Cache (`cache/pam_cache.py`)

```python
# Redis key pattern: pam:{gene_symbol}:{pam_type}
# TTL: 24 hours (gene sequences change rarely)
# Cache HIT:  O(1) — returns pre-computed PAM site list
# Cache MISS: runs _find_pam_sites_both_strands() → stores result → returns

async def get_pam_sites_cached(gene: str, pam: str, redis: Redis) -> list:
    key = f"pam:{gene}:{pam}"
    cached = await redis.get(key)
    if cached:
        return json.loads(cached)
    sites = await _find_pam_sites_both_strands(gene, pam)   # NCBI fetch + scan
    await redis.setex(key, 86400, json.dumps(sites))        # 24h TTL
    return sites
```

---

## 12. Root-Level Docker Compose (Multi-Repo Orchestration)

> [!IMPORTANT]
> The root-level `docker-compose.yml` at `d:\ASEP\` is the **unified development entry point** that brings both the main repo (`EDI - Gene Editing`) and the new therapeutic repo (`EDI-CRISPR-Therapeutic`) together into one Docker network. This is the primary "one command" startup for the full platform during development.

```yaml
# d:\ASEP\docker-compose.yml  (root-level dev orchestration)
services:

  # ── Early Detection (main repo) — port 8000 (public) ─────────────────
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

  # ── CRISPR Therapeutic Engine (new repo) — port 8002 (internal) ──────
  therapeutic-engine:
    build: ./EDI-CRISPR-Therapeutic/backend
    expose: ["8002"]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8002/api/therapeutic/health"]
      interval: 10s
      retries: 3
    depends_on:
      redis-cache: { condition: service_healthy }
    networks: [crispr-net]
    volumes:  [crispr-data-vol:/data]

  # ── Bioinformatics MCP — port 8004 (internal) ─────────────────────────
  bioinformatics-mcp:
    build: ./EDI - Gene Editing/.agents/mcp
    expose: ["8004"]
    networks: [crispr-net]

  # ── Redis ──────────────────────────────────────────────────────────────
  redis-cache:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
    networks: [crispr-net]

  # ── PostgreSQL ─────────────────────────────────────────────────────────
  database:
    image: postgres:16-alpine
    env_file: .env
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "postgres"]
      interval: 5s
      retries: 5
    networks: [crispr-net]
    volumes: [crispr-data-vol:/data]

  # ── Frontend — port 3000 (public) ─────────────────────────────────────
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

**Key commands (from `d:\ASEP\`):**

| Command | Effect |
|---|---|
| `docker-compose up --build` | Full cold start — builds all images from both repos |
| `docker-compose up therapeutic-engine` | Start only the therapeutic service (with deps) |
| `docker-compose logs -f therapeutic-engine` | Stream logs from the crispr-engine service |
| `docker-compose down -v` | Stop all containers + delete volumes |

> [!TIP]
> Use `git lfs track "*.ckpt" "*.pt" "*.pkl"` in `EDI-CRISPR-Therapeutic` before the first push. The three ensemble checkpoints (~10 MB each), `surrogate_model.pt` (50 KB), and `validated_grna_db.pkl` (50 KB) should all be LFS-tracked.
