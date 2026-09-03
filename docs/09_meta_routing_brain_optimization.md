# 09 — Compute-Aware Architecture: Meta-Routing Brain & Lazy XAI

> **Overview**: This document details the architectural optimization for Node 2 (Dynamic Allocation) and Node 5 (Q-XAI). The goal is to maximize diagnostic accuracy while strictly conserving expensive Quantum Processing Unit (QPU) and simulator compute time.

---

## 1. The Problem: Compute Inefficiency & XAI Bottleneck

In standard hybrid quantum architectures, two massive bottlenecks occur:
1. **Blind Quantum Routing**: Sending trivially simple, linear datasets to a quantum circuit wastes expensive QPU time.
2. **The Parameter-Shift Bottleneck**: Calculating analytical gradients for Quantum Explainable AI (Q-XAI) requires $2 \times N_{params}$ circuit executions. For a standard 24-parameter circuit, that is **48 quantum executions per patient**—causing massive latency if run automatically in a live diagnostic setting.

---

## 2. The Solution: The Meta-Routing Brain (Node 2)

We replace hardcoded mathematical heuristics with an intelligent **Meta-Learning Decision Gate**. Node 2 now acts as a "scout" to predict pipeline efficiency *before* any heavy computation begins.

### 2.1 Full-Vector Clinical Profiling (No Sub-sampling)
Before allocating resources, Node 2 acts as a "scout" that analyzes the patient's **entire feature vector** against baseline distributions. 
* **Execution Time:** $< 5\text{ ms}$
* **Purpose:** We do *not* sub-sample or use micro-batches, as that risks hallucination and missing critical rare features. The Brain evaluates the full vector's "Clinical Complexity" (e.g., feature cross-correlation, Mahalanobis distance, and epistasis markers) to determine the nature of the case.

### 2.2 The Case-Based Decision Matrix
Instead of brittle accuracy thresholds, the Brain routes the diagnostic request based on the **Clinical Case Type**:

| Clinical Case Type | Data Characteristic | Routing Decision | Justification |
| :--- | :--- | :--- | :--- |
| **Case A: Standard / Orthogonal** | Clear clinical signals, low feature cross-correlation. | **Classical Only (XGBoost)** | Standard vitals or distinct tumor geometries can be solved perfectly by classical trees in $< 0.1\text{s}$. |
| **Case B: High-Epistasis / Entangled** | Dense multi-morbidity, highly correlated genomics (RNA-seq). | **Quantum Only (VQC/QSVM)** | Classical models fail on tangled, interacting biomarkers. The data requires Hilbert space projection. |
| **Case C: Anomalous / Borderline** | Conflicting signals, rare presentation, or unknown interactions. | **Dual-Track (Run Both)** | The Brain refuses to guess on anomalies. Both pipelines execute asynchronously. Node 6 arbitrates the winner based on Quantum Confidence ($C_q$) and AUC. |

*Crucial Constraint: The Brain is forbidden from executing "half" pipelines which would yield inaccurate results. It runs the 5ms scout, then commits to full, accurate pipelines.*

---

## 3. The Solution: Lazy Q-XAI Evaluation (Node 5)

To eliminate the Parameter-Shift bottleneck, the Q-XAI module is decoupled from the main critical-path diagnostic loop.

### 3.1 On-Demand Generation
1. **Critical Path (Sub-second):** The patient risk score and confidence metric ($C_q$) are computed and returned to the clinician instantly.
2. **Lazy Path (On-Demand):** The heavy parameter-shift calculations (48+ circuit runs) are deferred. They *only* execute if the clinician explicitly requests an explanation (e.g., clicking "Generate Biomarker Attribution" in the UI).
3. **API Level:** XAI is shifted from the primary `POST /api/predict` endpoint to a dedicated `POST /api/explain` endpoint.

---

## 4. SIH 2026 Evaluator Impact

This architectural shift demonstrates elite **Compute-Aware AI engineering**. It proves to evaluators that the team understands the physical and economic constraints of real-world quantum computing. By intercepting simple cases and deferring heavy XAI calculations, the platform achieves enterprise-grade scalability without sacrificing the quantum advantage where it is truly needed.

---

## 5. Enterprise Scalability — Backed by Doc 13 Concrete Architecture

The "enterprise-grade scalability" claim above is now grounded in a concrete implementation defined in **Doc 13 (Enterprise Deployment Architecture)**. Three bottlenecks were identified and resolved with specific code-level patterns:

| Bottleneck | Root Cause | Doc 13 Solution |
|---|---|---|
| **Synchronous LangGraph** | Each `step_therapeutic_handoff` blocks the FastAPI request thread for 700ms+ | `worker.py` async Redis Streams consumer pool (4 replicas). FastAPI returns `task_id` in < 5ms; UI polls `/api/status/{task_id}` via SSE. |
| **PAM recomputation per query** | KRAS PAM scan (O(seq_len)) runs once per patient, even if 10 patients query KRAS simultaneously | PAM gene cache in Redis: key `pam:{gene}:{pam_type}` with 24h TTL. Cache HIT = O(1). |
| **O(N²) kernel computation** | Full pairwise QSVM kernel between all N gRNA candidates scales quadratically | Reference Kernel pattern: O(N×K) where K=500 pre-loaded validated gRNAs. Loaded once at service startup. |

**Deployment phases** (Doc 13 Section 6):
- **Phase 0** (SIH demo): Single-node Docker Compose, synchronous, Phase 0 has no `langgraph-worker` replicas.
- **Phase 1** (pilot, 50 orgs): `langgraph-worker` ×4 replicas, PAM cache, reference kernel. No Kubernetes.
- **Phase 2** (scale, 10+ orgs): Kubernetes + KEDA autoscaling on `QueueLength ≥ 10`. pgbouncer connection pooler.
- **Phase 3** (national): Multi-region, dedicated per-tenant `crispr-engine` instances.

This makes the "enterprise-grade scalability" claim concrete, measurable, and directly traceable to implementation artifacts — not a marketing claim.
