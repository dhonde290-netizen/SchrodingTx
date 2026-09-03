# New Architecture: Component Breakdown & Deep Dive

This document serves as the updated version of the technical breakdown, reflecting the newly integrated **Compliance Agent** and **Cleavage Predictor Model**. It expands on the technical implementation, biological roles, and backend data flow of the entire system.

## 1. Expanded Technical Architecture Diagram

```mermaid
graph TD
    %% Entry Point
    API[FastAPI / Node.js Gateway] -->|Push Task| Queue[(Redis Message Queue)]
    
    %% LangGraph Core
    subgraph LangGraph Orchestration Cluster (Docker / K8s)
        Queue --> Worker[LangGraph Worker Node]
        
        subgraph Agents
            Orchestrator[Orchestrator]
            LitAgent[Literature RAG Agent]
            ComplianceAgent[Regulatory Compliance Agent] 
            DesignAgent[Design Agent]
            SafetyAgent[Safety Agent]
            HumanReview[Human-in-the-Loop Node]
        end
        
        Worker --> Orchestrator
        Orchestrator --> LitAgent
        
        %% Orchestrator routes to Compliance first
        Orchestrator --> ComplianceAgent
        ComplianceAgent -->|Approved by Region Law| DesignAgent
        ComplianceAgent -->|Disallowed| HumanReview
        
        Orchestrator --> SafetyAgent
        
        SafetyAgent -->|Fail < 5 retries| DesignAgent
        SafetyAgent -->|Fail > 5 retries| HumanReview
    end
    
    %% State & Storage
    subgraph Storage Layer
        StateDB[(Redis - Checkpoint State)]
        RelationalDB[(PostgreSQL - Experiments & Laws)]
        VectorDB[(Chroma/Milvus - Vector Search)]
    end
    
    Worker <-->|Read/Write State| StateDB
    API <-->|CRUD Operations| RelationalDB
    LitAgent <-->|Embeddings/Search| VectorDB
    ComplianceAgent <-->|Query Local Laws| RelationalDB 
    
    %% PyTorch GPU Cluster
    subgraph PyTorch Inference Cluster (GPU Nodes)
        ModelGateway[Triton / Ray Serve Gateway]
        LocalLLM[Local Open-Source LLM - BioMistral]
        
        ModelGateway -->|Batching/Routing| Activity_Model[Activity Predictor Model]
        ModelGateway -->|Batching/Routing| Outcome_Model[Outcome/Cleavage Predictor]
        ModelGateway -->|Batching/Routing| OffTarget_Model[Off-Target Predictor Model]
        ModelGateway -->|Batching/Routing| Protein_Folder[Protein Structure Predictor]
    end
    
    %% External Comm
    DesignAgent <-->|Secure Prompt Routing| LocalLLM
    DesignAgent <-->|gRPC via Protobuf| ModelGateway
    SafetyAgent <-->|gRPC via Protobuf| ModelGateway
    LitAgent -->|REST HTTP| NCBI[NCBI E-Utilities API]
```

## 2. Component Breakdown: Technical & Biological Roles

### A. The LangGraph Core (The "Brain")

**Orchestrator**
* **Technically:** An LLM with routing logic that evaluates the `current_status` of the state graph and delegates tasks to specialized nodes.
* **In the Pipeline:** The "Lead Scientist." Directs traffic, ensuring literature is reviewed and legal compliance is verified before design begins.

**LitAgent (Literature RAG Agent)**
* **Technically:** Queries a Vector DB and NCBI APIs to inject biological ground-truth context into the state.
* **In the Pipeline:** The "Research Assistant." Investigates the disease mechanism to guide the edit strategy.

**[NEW] ComplianceAgent (Regulatory Agent)**
* **Technically:** An LLM equipped with tools to query relational databases or external regulatory APIs for country-specific biosafety laws.
* **In the Pipeline:** The "Bioethics & Legal Officer." Before any sequence is generated, it verifies if the target edit is legal. For example, it ensures that a human germline edit requested in a jurisdiction where it is banned is immediately blocked, whereas an agricultural edit might be permitted.

**DesignAgent**
* **Technically:** A reasoning engine routed specifically to the `LocalLLM` to maintain data privacy. It identifies PAM sites and generates candidate gRNA sequences.
* **In the Pipeline:** The "Genetic Engineer." Writes the actual RNA sequences targeting the broken gene.

**SafetyAgent**
* **Technically:** An API-calling node that packages proposed sequences into gRPC payloads and fires them at the PyTorch cluster for validation.
* **In the Pipeline:** The "Quality Control Lead." Rigorously tests the sequences for off-target effects and optimal repair profiles.

**HumanReview Node**
* **Technically:** A breakpoint activated when safety loops fail too many times (`retry_count > 5`) or when the `ComplianceAgent` flags a legal violation.
* **In the Pipeline:** "Senior Oversight." Prevents infinite compute loops and handles bioethical escalations.

### B. PyTorch Inference Cluster (The "Muscle")

**ModelGateway (Triton / Ray Serve)**
* **Technically:** GPU server software that catches incoming model requests via gRPC, batches them dynamically for GPU utilization, and distributes them to `.pt` models.

**Local Open-Source LLM (BioMistral)**
* **Technically:** A secure, local LLM running in the VPC to handle raw patient DNA sequences without violating HIPAA/GDPR.

**CRISPR Activity Model**
* **In the Pipeline:** Predicts On-Target Efficiency. "Will this guide RNA actually cut the DNA where we want it to?"

**[NEW] Cleavage Predictor Model (Outcome Predictor)**
* **Technically:** A deep learning sequence model (e.g., similar to InDelphi) that predicts the probability distribution of double-strand break repair mutations (insertions/deletions).
* **In the Pipeline:** The "Mutation Forecaster." Predicts exactly how the cell will repair the cut. This drastically increases system accuracy by ensuring the edit results in a functionally useful mutation (like a required frameshift) rather than a silent or harmful one.

**Off-Target Deep Learning Model**
* **In the Pipeline:** Predicts Toxicity. "Will this cut a completely different gene that looks similar?"

**Protein Folder (AlphaFold / ESM)**
* **In the Pipeline:** The "Phenotype Predictor." Verifies the 3D shape of the newly edited protein.

## 3. LangGraph Engine Updates (State Schema)

To accommodate the new components, the shared `TypedDict` state schema has been expanded:

```python
from typing import TypedDict, Annotated, List
import operator

class GeneEditState(TypedDict):
    task_id: str
    target_gene_symbol: str
    target_sequence_fasta: str
    target_jurisdiction: str            # NEW: Country/Region
    compliance_status: str              # NEW: "approved" or "rejected"
    compliance_reasoning: str           # NEW: Explanation from Legal Agent
    retry_count: int
    proposed_grnas: Annotated[List[str], operator.add]
    predicted_cleavage_outcomes: dict   # NEW: Stores repair distribution
    safety_evaluations: dict
    literature_context: str
    current_status: str 
    errors: Annotated[List[str], operator.add]
```

## 4. Security, Compliance & Production Safeguards

The addition of the Compliance Agent and Cleavage Predictor strengthens the production readiness of the system:

1. **Bioethical Hard-Stops:** By placing the `ComplianceAgent` immediately after the `LitAgent`, the system refuses to spend expensive GPU compute (in the PyTorch cluster) on edits that are legally non-viable in the user's jurisdiction.
2. **Predictive Certainty:** LLMs can hallucinate DNA outcomes. By utilizing the hard deterministic math of the new `Cleavage Predictor Model` running in Triton, the `SafetyAgent` can reject LLM-proposed designs that result in biologically useless repairs.
3. **Data Privacy (HIPAA/GDPR):** All sensitive tasks, including target sequence design and outcome prediction, remain strictly within the local VPC (`LocalLLM` and PyTorch cluster), ensuring zero genetic data leakage.
