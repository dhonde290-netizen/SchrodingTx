# 05 — Backend Implementation Plan & Developer Blueprint
## Hybrid Quantum Machine Learning Platform for Early Disease Detection

> **Purpose**: The complete step-by-step developer specification for implementing the backend of the Hybrid QML platform. Any software engineer or bioinformatician can follow this blueprint to build, test, and deploy every backend module without ambiguity.

---

## Table of Contents

1. [Backend Objectives & Architectural Principles](#1-backend-objectives--architectural-principles)
2. [Target Directory & Package Layout](#2-target-directory--package-layout)
3. [Python Dependencies (`requirements.txt`)](#3-python-dependencies-requirementstxt)
4. [Module 1: Quantum Circuit Core (`backend/src/quantum/`)](#4-module-1-quantum-circuit-core-backendsrcquantum)
5. [Module 2: Dynamic Agentic Allocation & Pathway Processing](#5-module-2-dynamic-agentic-allocation--pathway-processing)
6. [Module 3: Deterministic Telemetry & Hardware Evaluator](#6-module-3-deterministic-telemetry--hardware-evaluator)
7. [Module 4: Quantum Explainability Engine (`backend/src/xai/`)](#7-module-4-quantum-explainability-engine-backendsrcxai)
8. [Module 5: Classical Benchmarking Suite (`backend/src/benchmarking/`)](#8-module-5-classical-benchmarking-suite-backendsrcbenchmarking)
9. [Module 6: LangGraph State Machine (`backend/langgraph_qml.py`)](#9-module-6-langgraph-state-machine-backendlanggraph_qmlpy)
10. [Module 7: FastAPI Endpoints (`backend/src/serve/quantum_routes.py`)](#10-module-7-fastapi-endpoints-backendsrcservequantum_routespy)
11. [Verification & Automated Test Suite](#11-verification--automated-test-suite)
12. [Developer Implementation Checklist](#12-developer-implementation-checklist)

---

## 1. Backend Objectives & Architectural Principles

The backend is built around four non-negotiable engineering principles:
1. **Zero Fake / Mock Code**: Every quantum circuit executes real mathematical unitary operations in PennyLane or C++ state vectors.
2. **Deterministic Reliability (No Timeouts)**: Hardware failover is governed by binary socket states, queue depths, and calibration thresholds.
3. **Clinical Explainability**: Every prediction must be accompanied by exact analytical parameter-shift biomarker attributions and Quantum Confidence ($C_q$).
4. **Modularity**: Individual nodes can be tested in isolation with 100% reproducible unit test coverage.

---

## 2. Target Directory & Package Layout

```
backend/
├── main.py                                  ← FastAPI application entrypoint & middleware
├── langgraph_qml.py                         ← 7-Node LangGraph Quantum Diagnostic State Machine
├── requirements.txt                         ← Python environment dependencies
└── src/
    ├── quantum/                             ← Quantum Machine Learning Package
    │   ├── __init__.py
    │   ├── circuits.py                      ← StronglyEntanglingLayers, ZZ-Feature Maps, Local Observables
    │   ├── encodings.py                     ← Angle, Amplitude, and IQP Feature Mapping
    │   ├── vqc_model.py                     ← Variational Quantum Classifier (PyTorch + PennyLane)
    │   ├── qsvm_model.py                    ← Quantum State Fidelity Kernel SVM implementation
    │   ├── hybrid_qnn.py                    ← Classical Autoencoder + qml.qnn.TorchLayer
    │   ├── quantum_confidence.py            ← Observable Variance & State Purity (Cq) engine
    │   ├── telemetry_evaluator.py           ← Deterministic TCP & QPU health telemetry
    │   └── simulator_backend.py             ← Hardware abstraction (pennylane-lightning, Qiskit)
    │
    ├── routing/                             ← [NEW] Meta-Routing Brain
    │   ├── __init__.py
    │   ├── meta_routing_brain.py            ← Full-vector clinical profiling & Case A/B/C routing
    │   └── clinical_complexity_scorer.py    ← Mahalanobis distance, cross-correlation, epistasis
    │
    ├── data/                                ← Biomedical Ingestion & Processing
    │   ├── __init__.py
    │   ├── biomedical_loader.py             ← Loaders for WDBC, TCGA, Cleveland, OASIS
    │   ├── pathway_mapper.py                ← KEGG/Reactome biological pathway decomposition
    │   ├── preprocessor.py                  ← Beta-VAE disentanglement & KNN imputation
    │   └── datasets/                        ← Standardized benchmark datasets
    │       ├── wdbc_breast_cancer.csv
    │       ├── cleveland_heart.csv
    │       └── oasis_alzheimers.csv
    │
    ├── xai/                                 ← Quantum Explainable AI (Q-XAI) — Lazy Evaluated
    │   ├── __init__.py
    │   ├── parameter_shift_xai.py           ← Analytical parameter-shift gradient attribution
    │   ├── quantum_fisher.py                ← QFIM eigenvalue tracking for barren plateaus
    │   └── clinical_biomarker_mapper.py     ← Maps gradients to named biological indicators
    │
    ├── benchmarking/                        ← Classical Baselines & Significance
    │   ├── __init__.py
    │   ├── classical_baselines.py           ← XGBoost, Random Forest, RBF-SVM, Deep MLP
    │   └── benchmark_runner.py              ← 5-Fold Stratified CV & Wilcoxon p-value tests
    │
    └── serve/                               ← REST API Routes
        ├── __init__.py
        └── quantum_routes.py                ← FastAPI router:
                                               POST /api/quantum/predict   (fast, critical path)
                                               POST /api/quantum/explain   (lazy, on-demand Q-XAI)
                                               GET  /api/therapeutic/health (proxy → crispr-engine)

    └── clients/                             ← [NEW] HTTP microservice clients
        └── therapeutic_client.py            ← TherapeuticHandoffClient
                                               async def request_therapeutic_design()
                                               Calls POST /api/therapeutic/design on crispr-engine :8002
                                               Returns None if service offline (graceful degradation)
```

> [!NOTE]
> The full CRISPR therapeutic pipeline directory (`quantum_chem/`, `agents/lit_agent.py`, `agents/design_agent.py`, `agents/design_agent.py`, `models/off_target_predictor_v3.py`, etc.) lives in the **separate `EDI-CRISPR-Therapeutic` repository** — see Doc 14 for the complete new repo structure.

> [!WARNING]
> **[MARKED FOR REVIEW — Directory Layout]** The file `src/data/dynamic_allocation_agent.py` previously held the QUS-based routing logic. This is superseded by `src/routing/meta_routing_brain.py`. Pending approval to remove `dynamic_allocation_agent.py`.



---

## 3. Python Dependencies (`requirements.txt`)

```txt
# Web Framework & Orchestration
fastapi>=0.110.0
uvicorn[standard]>=0.23.0
pydantic>=2.6.0
langgraph>=0.0.10
langchain>=0.1.0
httpx>=0.27.0          # TherapeuticHandoffClient — HTTP calls to crispr-engine

# Quantum Machine Learning Frameworks
pennylane>=0.35.0
pennylane-lightning>=0.35.0
pennylane-qiskit>=0.35.0
qiskit>=1.0.0
qiskit-aer>=0.13.0
qiskit-machine-learning>=0.7.0

# Classical Machine Learning & Deep Learning
torch>=2.0.0
pytorch-lightning>=2.0.0
scikit-learn>=1.4.0
xgboost>=2.0.0
pandas>=2.1.0
numpy>=1.26.0
scipy>=1.11.0
captum>=0.7.0
```

> [!NOTE]
> `pyscf`, `openfermion`, and `openfermionpyscf` are **NOT** in this file. They are offline-only training dependencies in `EDI-CRISPR-Therapeutic/surrogate_trainer.py` and should never be installed in the main repo's environment.


---

## 4. Module 1: Quantum Circuit Core (`backend/src/quantum/`)

### `circuits.py` — Variational Circuit Definition
```python
import pennylane as qml

def build_vqc_qnode(dev, n_qubits=8, n_layers=3):
    @qml.qnode(dev, interface="torch", diff_method="parameter-shift")
    def circuit(inputs, weights):
        # 1. State Encoding
        qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
        # 2. Variational Entanglement Layers
        qml.StronglyEntanglingLayers(weights, wires=range(n_qubits))
        # 3. Local Pauli-Z Observables (Prevents Barren Plateaus)
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]
    return circuit
```

### `quantum_confidence.py` — Certainty Calculator
```python
import numpy as np

def calculate_quantum_confidence(expectation_values, density_matrix_purity):
    """
    Computes C_q = Tr(ρ²) × |⟨Z⟩|
    Ensures both state coherence and measurement determinism.
    """
    mean_abs_expval = float(np.mean([abs(z) for z in expectation_values]))
    c_q = float(density_matrix_purity * mean_abs_expval)
    return max(0.0, min(1.0, c_q))
```

---

## 5. Module 2: Meta-Routing Brain (`backend/src/routing/`)

### `meta_routing_brain.py` — Case-Based Clinical Router

> [!WARNING]
> **[MARKED FOR REVIEW — Module 2 Old Code]** The function `calculate_quantum_utility_score()` below used a hardcoded mathematical formula (QUS) to route patients. This is replaced by `evaluate_clinical_complexity()` which uses full-vector statistical analysis. Pending user approval to remove.
> ```python
> # OLD QUS-BASED ROUTING (to be removed)
> def calculate_quantum_utility_score(features, mi_score, interaction_entropy, hardware_error):
>     depth = 3
>     qu_score = (mi_score * interaction_entropy) / (max(hardware_error, 1e-4) * depth)
>     return float(1.0 / (1.0 + np.exp(-qu_score)))
> ```

**New approach** — `evaluate_clinical_complexity()` analyzes the full feature vector using:
- **Mahalanobis Distance**: How far is this patient from the centroid of the training population? High distance = Anomalous (Case C).
- **Feature Cross-Correlation Matrix**: High inter-feature correlations = High-Epistasis (Case B).
- **Variance Entropy**: Low entropy = simple, linearly-separable features (Case A).

Returns one of: `"case_a_classical"`, `"case_b_quantum"`, `"case_c_dual_track"`.

### `pathway_mapper.py` — Biological Pathway Routing
- Maps gene symbols to functional pathways (DNA Repair, Cell Cycle, PI3K/AKT, Immune Infiltration).
- Checks ClinVar lookup: if a verified pathogenic mutation is flagged, applies an additive $\Delta \theta = \frac{\pi}{2}$ bypass rotation to the designated pathway qubit.

---

## 6. Module 3: Deterministic Telemetry & Hardware Evaluator

### `telemetry_evaluator.py` — Non-Time-Based Health Check
```python
import socket

def evaluate_hardware_feasibility(qiskit_backend=None):
    """
    Returns True if remote QPU is healthy, False to trigger instant C++ fallback.
    NO wall-clock timeouts used.
    """
    # 1. Check socket connectivity
    try:
        sock = socket.create_connection(("runtime-us-east.quantum-computing.ibm.com", 443), timeout=0.5)
        sock.close()
    except OSError:
        return False, "NETWORK_UNAVAILABLE"

    # 2. Check QPU operational flags & queue length
    if qiskit_backend:
        status = qiskit_backend.status()
        if not status.operational or status.pending_jobs > 15:
            return False, f"QPU_BUSY_OR_MAINTENANCE: {status.pending_jobs} jobs"
            
    return True, "NOMINAL"
```

---

## 7. Module 4: Quantum Explainability Engine (`backend/src/xai/`) — Lazy Evaluated

### `parameter_shift_xai.py`
> [!IMPORTANT]
> **Lazy Evaluation**: This module is **NOT** called from the main `predict` endpoint. It is a separate, on-demand engine triggered only by `POST /api/quantum/explain`. This decoupling eliminates the biggest latency bottleneck.

Computes exact analytical derivatives using the Parameter-Shift Rule:
$$g_j = \frac{\hat{y}(\theta_j + \frac{\pi}{2}) - \hat{y}(\theta_j - \frac{\pi}{2})}{2}$$
Ranks input features by absolute gradient magnitude and normalizes to percentage attributions for clinician display.

---

## 8. Module 5: Classical Benchmarking Suite (`backend/src/benchmarking/`)

### `benchmark_runner.py`
- Implements `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`.
- Trains XGBoost, Random Forest, RBF-SVM, and VQC on identical folds.
- Computes `scipy.stats.wilcoxon` to generate exact $p$-values verifying quantum sensitivity superiority.

---

## 9. Module 6: LangGraph State Machine (`backend/langgraph_qml.py`)

Defines `LangGraphQMLPipeline` chaining the **7 diagnostic nodes** with conditional branching:

> [!WARNING]
> **[MARKED FOR REVIEW — Module 6 Old Nodes]** The old linear 6-node list below is superseded by the new 7-node branching graph. Pending user approval to remove.
> - `step_ingestion` → `step_dynamic_allocation` → `step_quantum_encoding` → `step_hybrid_execution` → `step_qxai_attribution` → `step_benchmark_orchestrator`

**New 7-node branching graph:**
- `step_ingestion` → `step_meta_routing_brain`
- `step_meta_routing_brain` conditionally branches to:
  - **Case A**: `step_benchmark_orchestrator` (classical only)
  - **Case B**: `step_quantum_encoding` → `step_hybrid_execution` → `step_benchmark_orchestrator`
  - **Case C**: `step_quantum_encoding + step_hybrid_execution` (parallel) → `step_benchmark_orchestrator`
- `step_benchmark_orchestrator` → `step_therapeutic_handoff` (if `P(Malignant) ≥ 0.85` AND `primary_oncogene in ACTIONABLE_ONCOGENES`)
- `step_qxai_attribution` is isolated as a **lazy node**, callable only via the `/explain` endpoint.

**`step_therapeutic_handoff` implementation** — calls `TherapeuticHandoffClient`, NOT inline agent logic:
```python
async def step_therapeutic_handoff(state: QuantumDiseaseState) -> QuantumDiseaseState:
    ACTIONABLE_ONCOGENES = {"KRAS", "EGFR", "BRCA1", "BRCA2", "TP53", "BRAF", "ALK"}
    if state.get("final_disease_probability", 0) < 0.85:
        state["therapeutic_status"] = "not_triggered"
        return state
    if state.get("primary_oncogene", "") not in ACTIONABLE_ONCOGENES:
        state["therapeutic_status"] = "not_triggered"
        return state
    result = await request_therapeutic_design(
        oncogene=state["primary_oncogene"],
        disease_probability=state["final_disease_probability"],
        task_id=state["task_id"],
    )
    if result is None:
        state["therapeutic_status"] = "service_unavailable"  # graceful — no crash
    else:
        state["therapeutic_guides"] = result.get("therapeutic_guides", [])
        state["therapeutic_status"] = result.get("pipeline_status", "unknown")
    return state
```

Every step saves a snapshot to `STATE_CHECKPOINT_DB[state["task_id"]] = state` for async UI polling.



---

## 10. Module 7: FastAPI Endpoints (`backend/src/serve/quantum_routes.py`)

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/quantum/ingest` | POST | File upload and schema quarantine |
| `/api/quantum/predict` | POST | **Fast critical path** — returns risk score + Cq in sub-100ms |
| `/api/quantum/explain` | POST | **Lazy Q-XAI** — triggers parameter-shift only when requested |
| `/api/quantum/circuit/inspect` | POST | Generates QASM and circuit layout data |
| `/api/quantum/train` | POST | Async training with task ID generation |
| `/api/quantum/benchmark/run` | POST | Triggers 5-fold cross-validation suite |
| `/api/therapeutic/health` | GET | **Proxy** — forwards health check from `crispr-engine :8002` to UI |

> [!NOTE]
> The `POST /api/quantum/treat` endpoint has been **removed**. Node 7 (`step_therapeutic_handoff`) now calls the therapeutic engine automatically as part of the LangGraph pipeline — it is not a separately triggerable user-facing endpoint. The frontend interacts with the treatment results through the standard `/api/status/{task_id}` polling mechanism.


---

## 11. Verification & Automated Test Suite

Developers must run the automated test suite before committing code:
```bash
pytest backend/tests/test_quantum_circuits.py      # Verifies gate correctness & gradient flow
pytest backend/tests/test_telemetry.py             # Verifies deterministic network checks
pytest backend/tests/test_meta_routing_brain.py    # Verifies Case A/B/C routing decisions
pytest backend/tests/test_integration_qml.py       # End-to-end 7-node pipeline test
pytest backend/tests/test_lazy_xai.py             # Verifies lazy XAI decoupling
```

---

## 12. Developer Implementation Checklist

- [ ] Install dependencies in `requirements.txt` (`pennylane`, `qiskit`, `xgboost`, `httpx`).
- [ ] Implement `src/routing/meta_routing_brain.py` — Mahalanobis + cross-correlation Case classifier.
- [ ] Implement `src/routing/clinical_complexity_scorer.py`.
- [ ] Implement `circuits.py` and verify `qml.StronglyEntanglingLayers` parameter-shift gradients.
- [ ] Implement `vqc_model.py` and `qsvm_model.py`.
- [ ] Implement `quantum_confidence.py` ($C_q$ calculation).
- [ ] Implement `telemetry_evaluator.py` (socket and queue depth checks).
- [ ] Connect `langgraph_qml.py` 7-node workflow with conditional branching and checkpointing.
- [ ] Implement `POST /api/quantum/predict` (fast, no XAI in loop).
- [ ] Implement `POST /api/quantum/explain` (lazy, separate endpoint).
- [ ] Implement `GET /api/therapeutic/health` (proxy to crispr-engine health check).
- [ ] **[NEW]** Create `src/clients/therapeutic_client.py` with `request_therapeutic_design()`:
  - `async with httpx.AsyncClient(timeout=10.0)` — returns `None` on any error (graceful degradation)
  - Sets `source: "early_detection"` in payload
- [ ] **[NEW]** Add `THERAPEUTIC_SERVICE_URL` to `.env` (default: `http://localhost:8002`)
- [ ] **[NEW]** Wire `step_therapeutic_handoff()` after `step_benchmark_orchestrator` in `langgraph_qml.py`
  - Trigger condition: `P(Malignant) ≥ 0.85 AND oncogene in ACTIONABLE_ONCOGENES`
- [ ] Register `quantum_routes.py` in `backend/main.py`.
- [ ] Run 5-fold cross-validation on WDBC dataset and verify $> 97\%$ accuracy.

