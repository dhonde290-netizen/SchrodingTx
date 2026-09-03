# 02 — Complete System Architecture

> This document explains every single component of the platform — what it does, how it connects to everything else, and why we built it that way. Written for someone who has never seen the codebase before.

---

## Table of Contents

1. [Big Picture — How Everything Connects](#1-big-picture--how-everything-connects)
2. [Layer 1: Frontend (What the User Sees)](#2-layer-1-frontend-what-the-user-sees)
3. [Layer 2: Backend API (FastAPI)](#3-layer-2-backend-api-fastapi)
4. [Layer 3: LangGraph State Machine (The Brain)](#4-layer-3-langgraph-state-machine-the-brain)
5. [Layer 4: PyTorch ML Models (The Muscle)](#5-layer-4-pytorch-ml-models-the-muscle)
6. [Layer 5: Bioinformatics MCP Server (The Toolbox)](#6-layer-5-bioinformatics-mcp-server-the-toolbox)
7. [Layer 6: Tauri Desktop Shell](#7-layer-6-tauri-desktop-shell)
8. [Data Flow — Full Request Lifecycle](#8-data-flow--full-request-lifecycle)
9. [State Schema — What Travels Between Nodes](#9-state-schema--what-travels-between-nodes)
10. [File and Folder Structure](#10-file-and-folder-structure)
11. [Configuration Files Explained](#11-configuration-files-explained)

---

## 1. Big Picture — How Everything Connects

> Four diagrams are provided below. Read them in order — each one zooms into a specific layer of the system.

---

### Diagram A — Full System Overview

```mermaid
graph TB
    subgraph UI["🖥️ USER INTERFACE — Next.js 14 + Tauri v2 Desktop"]
        Hero["Animated Hero Section"]
        SeqInput["Sequence Input Panel<br/>(upload report / gene search / paste)"]
        ParamPanel["Parameter Panel<br/>(Genome · AI Nuclease Recommender · Variant DB)"]
        GuideTable["Guide RNA Candidate Table<br/>(MIT · CFD · Doench · Lindel · v3 Risk)"]
        SeqMap["2D Sequence Track Map"]
        Viewer3D["3D WebGPU Helix Viewer"]
        PrimerModal["Primer Designer Modal"]
        AiChat["Floating AI Chat Assistant"]
        ThemeToggle["Dark / Light Mode Toggle"]
        StatusBadge["Backend Status Badge"]
    end

    subgraph API["⚡ BACKEND API — FastAPI  ·  main.py  ·  port 8000"]
        EP1["POST /api/analyze<br/>Synchronous full pipeline"]
        EP2["POST /api/pipeline/start<br/>Async pipeline — returns task_id"]
        EP3["GET /api/pipeline/status/:id<br/>Polling for async results"]
        EP4["POST /api/pipeline/human-review<br/>Human override endpoint"]
        EP5["POST /api/parse-file<br/>GenBank · VCF · FASTA parser"]
        EP6["POST /predict/activity<br/>CRISPRActivityModel gateway"]
    end

    subgraph LG["🧠 LANGGRAPH STATE MACHINE — langgraph_engine.py"]
        N1["Node 1 · LitAgent<br/>NCBI sequence fetch + literature citations"]
        N2["Node 2 · NucleaseRecommender<br/>AI recommends optimal Cas enzyme"]
        N3["Node 3 · DesignAgent<br/>PAM site scan · gRNA design · PAM validation"]
        N4["Node 4 · SafetyAgent<br/>6 algorithmic scores + v3 ensemble DL scoring"]
        N5["Node 5 · RepairPredictor<br/>NHEJ / HDR / MMEJ pathway probabilities"]
        N6["Node 6 · Orchestrator<br/>Route: success ↔ retry ↔ needs_human"]
        State[("GeneEditState<br/>Shared dictionary<br/>passed through all nodes")]
    end

    subgraph MCP["🧰 BIOINFORMATICS MCP SERVER — .agents/mcp/"]
        T1["find_pam_sites()"]
        T2["fetch_gene_sequence()"]
        T3["encode_dna_sequence()"]
        T4["calculate_gc_content()"]
        T5["check_poly_t()"]
        T6["generate_grna_candidates()"]
        NCBI["🌐 NCBI E-utilities API<br/>(external)"]
    end

    subgraph ML["⚙️ PYTORCH MODEL CLUSTER — backend/src/models/"]
        V3["OffTargetPredictorV3<br/>CNN → BiLSTM → Transformer<br/>3-model ensemble · ROC-AUC 0.94"]
        Repair["RepairOutcomePredictor<br/>CNN → BiGRU → 3 heads<br/>NHEJ · HDR · MMEJ · Frameshift"]
        Activity["CRISPRActivityModel<br/>CNN · On-target efficiency<br/>gateway.py"]
        Ckpts[("📦 Trained Checkpoints<br/>member_1_seed42.ckpt<br/>member_2_seed123.ckpt<br/>member_3_seed777.ckpt<br/>repair_outcome_predictor.pt")]
    end

    subgraph Storage["💾 IN-MEMORY STATE STORE"]
        DB[("STATE_CHECKPOINT_DB<br/>dict keyed by task_id<br/>holds GeneEditState snapshots")]
    end

    %% Frontend → API
    SeqInput -->|"HTTP POST /api/analyze"| EP1
    SeqInput -->|"HTTP POST /api/pipeline/start"| EP2
    StatusBadge -->|"HTTP GET /"| API

    %% API → LangGraph
    EP1 -->|"run_full_pipeline()"| N1
    EP2 -->|"initialize_state()"| N1
    EP3 -->|"reads"| DB
    EP4 -->|"step_orchestrator(override)"| N6

    %% LangGraph node chain
    N1 --> N2 --> N3 --> N4 --> N5 --> N6
    N6 -->|"score < 40 AND retries ≤ 5"| N3
    N6 -->|"retries > 5"| HumanReview["👤 Human Review Required"]

    %% State flows through all nodes
    N1 & N2 & N3 & N4 & N5 & N6 <-->|"read/write"| State
    State -->|"checkpoint after each node"| DB

    %% LangGraph → MCP
    N1 -->|"fetch_gene_sequence()"| T2
    N3 -->|"find_pam_sites()"| T1
    N3 -->|"calculate_gc_content()"| T4
    N3 -->|"check_poly_t()"| T5
    N3 -->|"encode_dna_sequence()"| T3
    T2 -->|"Biopython Entrez"| NCBI

    %% LangGraph → PyTorch
    N4 -->|"predict_batch()"| V3
    N5 -->|"predict_repair_outcome()"| Repair
    EP6 -->|"forward()"| Activity

    %% Models → Checkpoints
    V3 & Repair & Activity <-->|"load/save"| Ckpts

    %% File parser
    EP5 -->|"strips headers"| SeqInput

    %% Results back to UI
    EP1 -->|"JSON response"| GuideTable
    EP1 -->|"JSON response"| SeqMap
    DB -->|"via /api/pipeline/status"| GuideTable
```

---

### Diagram B — LangGraph Pipeline Node Flow (Detailed)

```mermaid
flowchart TD
    Start(["🟢 Pipeline Start\nLangGraphCRISPRPipeline.run_full_pipeline()"])

    subgraph Init["Initialize State"]
        IS["Create GeneEditState\ntask_id · gene_symbol · sequence\npam_type · genome_assembly\nretry_count = 0\ncurrent_status = initializing"]
    end

    subgraph Node1["Node 1 — LitAgent  📚"]
        L1{"Is sequence\nprovided?"}
        L2["Call _fetch_gene_sequence_ncbi()\nBiopython → NCBI E-utilities\nReturns FASTA sequence"]
        L3["Append literature citations\nto state['literature_context']"]
        L4["Update status:\nliterature_search"]
    end

    subgraph Node2["Node 2 — NucleaseRecommender  🤖"]
        NR1["Analyze sequence characteristics\n(GC content, AT-rich regions)"]
        NR2["AI Model predicts optimal Cas enzyme\n(e.g., SpCas9, SaCas9)"]
        NR3["Update state['pam_type']\nUpdate status: recommending"]
    end

    subgraph Node3["Node 3 — DesignAgent  🔬"]
        D1["Determine PAM type\nNGG · NNGRRT · TTTV · NAG"]
        D2["Call _find_pam_sites(sequence, pam_pattern)\nScan + strand AND - strand with regex"]
        D3{"For each candidate:\n_validate_pam(full_23bp, pam)?"}
        D4["❌ Rejected — hard reject\nLog to state['errors']"]
        D5["✅ Accepted\nCompute: GC%, poly-T check\nencode_dna_sequence()"]
        D6["Auto-populate on_target_cut_site\n60bp context around first candidate"]
        D7["Store up to 6 candidates\nstate['proposed_grnas']"]
        D8["Update status: designing"]
    end

    subgraph Node4["Node 4 — SafetyAgent  🛡️"]
        S1["For each gRNA candidate:"]
        S2["Algorithmic Scores\ncompute_mit_score()\ncompute_cfd_score()\ncompute_doench_score()\ncompute_lindel_score()"]
        S3["Generate 24 mismatch variants\n_generate_mismatch_variants()\n1-mm · 2-mm · 3-mm · PAM variants"]
        S4{"v3 ensemble\ncheckpoints found?"}
        S5["Load 3 PyTorch models\n(lazy, cached after first load)"]
        S6["predict_batch() × 3 models\nAverage predictions\nTemperature calibrate"]
        S7["Assign risk level\nHIGH ≥ 0.7 · MEDIUM ≥ 0.4 · LOW"]
        S8["Fallback: risk = UNKNOWN"]
        S9["Update state with all scores\nUpdate status: validating"]
    end

    subgraph Node5["Node 5 — RepairPredictor  🔧"]
        R1{"on_target_cut_site\nset and ≥ 20bp?"}
        R2["Encode 60bp sequence\ncompute 6 global scalars"]
        R3["Run RepairOutcomePredictor\nCNN → BiGRU → 3 heads"]
        R4["Output:\npathway_probabilities (NHEJ/HDR/MMEJ/Other)\nframeshift_probability\nestimated_deletion_bp\nko_efficiency_estimate"]
        R5["Generate recommendation\nbased on desired_repair_outcome"]
        R6["Update state['repair_outcome_prediction']"]
        R7["Log: cut_site too short\nSkip prediction"]
    end

    subgraph Node6["Node 6 — Orchestrator  🎛️"]
        O1{"human_override\nset?"}
        O2["✅ status = success\nPipeline complete"]
        O3{"highest MIT score\n≥ 40?"}
        O4["✅ status = success"]
        O5["retry_count += 1\nAppend error to state"]
        O6{"retry_count > 5?"}
        O7["⚠️ status = needs_human\nEscalate to human review"]
        O8["🔄 status = designing\nLoop back to Node 3"]
    end

    End(["🏁 Return GeneEditState\nto FastAPI → JSON response"])

    Start --> Init --> Node1
    L1 -->|No sequence| L2 --> L3 --> L4
    L1 -->|Has sequence| L3 --> L4
    L4 --> Node2
    NR1 --> NR2 --> NR3 --> Node3
    D1 --> D2 --> D3
    D3 -->|"PAM invalid"| D4 --> D3
    D3 -->|"PAM valid"| D5 --> D6 --> D7 --> D8 --> Node4
    S1 --> S2 --> S3 --> S4
    S4 -->|"Yes"| S5 --> S6 --> S7 --> S9
    S4 -->|"No"| S8 --> S9
    S9 --> Node5
    R1 -->|"Yes"| R2 --> R3 --> R4 --> R5 --> R6 --> Node6
    R1 -->|"No"| R7 --> Node6
    O1 -->|"Yes"| O2 --> End
    O1 -->|"No"| O3
    O3 -->|"Yes"| O4 --> End
    O3 -->|"No"| O5 --> O6
    O6 -->|"Yes"| O7 --> End
    O6 -->|"No"| O8 --> Node3
```

---

### Diagram C — PyTorch Model Architectures

```mermaid
graph LR
    subgraph V3["OffTargetPredictorV3  —  off_target_predictor_v3.py"]
        direction TB
        IN3["Input: gRNA 23bp + DNA 23bp\n+ mismatch_flags + bulge_flags"]
        FE["Feature Engineering\n14 biological channels per position\n4x gRNA one-hot · 4x DNA one-hot\nmatch · transition · transversion\nbulge · PAM zone · seed zone"]
        GS["9 Global Scalars\nGC gRNA · GC DNA · n_mismatches\nn_seed_mm · n_bulge · PAM strength\ntransition ratio · seed GC · has_GG"]
        CNN3["Multi-scale CNN\n3 parallel Conv1d\nkernels: 3, 5, 7\n→ 96 channels"]
        LSTM["BiLSTM\n2 layers · hidden=64\nbidirectional\n→ 128 channels"]
        TRANS["Transformer Encoder\n2 layers · 4 heads\nd_model=128\npre-norm"]
        ATTN["Attention-Weighted Pooling\n→ 128-dim vector\n(attention weights = XAI heatmap)"]
        CONCAT["Concat with 9 scalars\n→ 137-dim vector"]
        MLP3["MLP Head\n137 → 128 → 64 → 1\nGELU · LayerNorm · Dropout 0.2"]
        TEMP["Temperature Scaling\nlogit / T  (T is learnable)"]
        OUT3["Output:\ncleavage_prob [0,1]\nattn_heatmap [23 values]"]
        IN3 --> FE & GS
        FE --> CNN3 --> LSTM --> TRANS --> ATTN
        ATTN --> CONCAT
        GS --> CONCAT
        CONCAT --> MLP3 --> TEMP --> OUT3
    end

    subgraph ROP["RepairOutcomePredictor  —  repair_outcome_predictor.py"]
        direction TB
        INR["Input: 60bp cut-site sequence\n20bp upstream + PAM + 37bp downstream"]
        OH["One-hot encoding\n[60 × 4] FloatTensor"]
        SC6["6 Global Scalars\nGC at cut site · GC overall\nmicrohomology score · poly-A flag\nGC seed · purine ratio"]
        CNNR["Multi-scale CNN\nkernels: 2, 3, 4\nAdaptiveMaxPool → 60\n→ 96 channels"]
        GRU["BiGRU\n2 layers · hidden=64\nbidirectional\n→ 128 channels"]
        ATTNR["Attention Pooling\n→ 128-dim vector"]
        CONCATR["Concat with 6 scalars\n→ 134-dim vector"]
        H1["pathway_head\n134→64→32→4\nSoftmax\nNHEJ·HDR·MMEJ·Other"]
        H2["frameshift_head\n134→32→1\nSigmoid\nP(frameshift)"]
        H3["deletion_head\n134→32→1\nReLU\nEstimated bp deleted"]
        INR --> OH & SC6
        OH --> CNNR --> GRU --> ATTNR --> CONCATR
        SC6 --> CONCATR
        CONCATR --> H1 & H2 & H3
    end

    subgraph ACT["CRISPRActivityModel  —  crispr_activity_model.py"]
        direction TB
        INA["Input: 23bp guide sequence\ninteger-encoded [0-4]"]
        EMB["Embedding layer\nvocab_size=5, dim=8"]
        CNNA["CNN layers\nextract sequence motifs"]
        OUTA["Output: activity score [0, 1]\non-target cleavage efficiency"]
        INA --> EMB --> CNNA --> OUTA
    end
```

---

### Diagram D — Full Data Lifecycle (One Analysis Request)

```mermaid
sequenceDiagram
    actor User
    participant FE as Next.js Frontend
    participant API as FastAPI (main.py)
    participant LG as LangGraph Engine
    participant MCP as MCP Server
    participant NCBI as NCBI E-utilities
    participant V3 as OffTargetPredictorV3
    participant RP as RepairOutcomePredictor
    participant DB as StateCheckpointDB

    User->>FE: Type "BRCA1", click Fetch Sequence
    FE->>API: POST /api/analyze<br/>{sequence, gene_symbol, genome_assembly, pam_type}
    API->>LG: run_full_pipeline("BRCA1", seq, "hg38", "20bp-NGG")

    Note over LG: Node 1 — LitAgent
    LG->>MCP: _fetch_gene_sequence_ncbi("BRCA1")
    MCP->>NCBI: Entrez.esearch("BRCA1 mRNA")
    NCBI-->>MCP: NM_007294 record
    MCP->>NCBI: Entrez.efetch(id, rettype=fasta)
    NCBI-->>MCP: FASTA sequence (3.8kb)
    MCP-->>LG: {sequence: "ATCG...", length_bp: 3800}
    LG->>DB: checkpoint state (status=literature_search)

    Note over LG: Node 2 — NucleaseRecommender
    LG->>LG: Analyze sequence characteristics (GC%, AT-rich)
    LG->>LG: Recommend optimal Cas enzyme
    LG->>DB: checkpoint (status=recommending)

    Note over LG: Node 3 — DesignAgent
    LG->>MCP: _find_pam_sites(sequence, "NGG")
    MCP-->>LG: [{position:14, strand:"+", grna:"ATCG...", pam:"AGG"}, ...]
    loop For each PAM candidate
        LG->>LG: _validate_pam(full_23bp, "NGG") → regex check
        LG->>MCP: _calculate_gc_content(protospacer)
        LG->>MCP: _check_poly_t(protospacer)
        LG->>MCP: _encode_dna_sequence(full_23bp)
    end
    LG->>DB: checkpoint (6 candidates, status=designing)

    Note over LG: Node 4 — SafetyAgent
    loop For each of 6 gRNA candidates
        LG->>LG: compute_mit_score(), compute_doench_score(), etc.
        LG->>LG: _generate_mismatch_variants(gRNA, n=24)
        LG->>V3: predict_batch(gRNA, 24 variants) × 3 ensemble members
        V3-->>LG: [{cleavage_prob, risk_level, attention_heatmap}, ...]
        LG->>LG: Average ensemble predictions, apply temperature calibration
    end
    LG->>DB: checkpoint (all scores attached, status=validating)

    Note over LG: Node 5 — RepairPredictor
    LG->>RP: predict_repair_outcome(on_target_cut_site_60bp)
    RP-->>LG: {NHEJ:0.65, HDR:0.20, MMEJ:0.12, frameshift_prob:0.72, ...}
    LG->>DB: checkpoint (repair prediction added)

    Note over LG: Node 6 — Orchestrator
    LG->>LG: Check highest MIT score
    alt MIT ≥ 40
        LG->>DB: checkpoint (status=success)
    else MIT < 40 AND retries ≤ 5
        LG->>DB: checkpoint (retry_count++)
        LG->>LG: Loop back to Node 3
    else retries > 5
        LG->>DB: checkpoint (status=needs_human)
    end

    LG-->>API: Return final GeneEditState
    API-->>FE: JSON {task_id, candidates, safety_evaluations, repair_prediction}
    FE->>User: Render GuideTable + SequenceMap + scores
```

---

## Why Each Node Matters — Plain English

The 6 LangGraph nodes together form the "brain" of the platform. Here is why each one exists and what would go wrong if it were removed.

---

### 🟦 Node 1 — LitAgent (The Librarian)

**What it does in one sentence:** Finds and loads the raw DNA sequence if you only gave a gene name, and gathers published research context about the gene.

**Why it matters:**
Most researchers don't have a raw DNA sequence ready — they just know the gene they want to edit (e.g. *BRCA1* or *TP53*). Without this node, the user would have to manually visit NCBI's website, search for the gene, download the FASTA file, strip the header, and paste it into the app. That's a 5-step manual process replaced by typing one word.

The literature context it adds (citation summaries) also reminds the scientist which published studies are relevant to their experiment — especially useful when choosing between multiple candidate gRNAs that score similarly.

**What breaks without it:** You'd have to supply the full DNA sequence manually every time. Gene-name-only searches would fail entirely.

**Analogy:** It's like a research assistant who goes to the library, finds the right textbook chapter, photocopies it, and brings it to your desk — so you can start working immediately instead of spending hours hunting for source material.

---

### 🤖 Node 2 — NucleaseRecommender (The Consultant)

**What it does in one sentence:** Analyzes the target DNA and automatically recommends the optimal Cas enzyme for the experiment (e.g., SpCas9 vs SaCas9 vs Cas12a).

**Why it matters:**
Different Cas enzymes have different requirements. SpCas9 is the standard, but it requires a very specific PAM sequence (NGG) and struggles in AT-rich regions. Cas12a is better for AT-rich genomes and produces staggered cuts which are favorable for certain repairs. Without this node, a scientist would manually select an enzyme, potentially choosing one that is suboptimal or mathematically guaranteed to fail for that specific region.
By using an AI recommendation, the system ensures the foundation of the CRISPR edit is matched to the biological reality of the patient's DNA.

**What breaks without it:** The user has to manually select a PAM type and Cas engine from a dropdown, guessing which is best.
**Analogy:** It's like asking a master builder which type of saw to use before you start cutting a specific type of wood, instead of just grabbing the default saw and hoping it doesn't splinter.

---

### 🟩 Node 3 — DesignAgent (The Engineer)

**What it does in one sentence:** Scans the entire DNA sequence to find every valid cut site, then selects the best candidate guide RNA sequences.

**Why it matters:**
CRISPR doesn't cut at random — Cas9 can only cut at specific positions where a PAM sequence exists (e.g., `NGG` for SpCas9). In a 3,000-letter gene, there might be 200+ possible PAM sites, spread across both the forward and reverse strands. Checking each one manually would take hours.

This node also performs **deterministic PAM validation** — it uses a regex pattern match to guarantee 100% that every candidate actually has a valid PAM. This is a critical safety measure: it prevents the AI from "hallucinating" PAM sites, which is a real risk when LLMs generate gRNA candidates without hard validation rules.

**What breaks without it:** You'd have no guide RNA candidates at all. The rest of the pipeline has nothing to score or evaluate.

**Analogy:** It's like a locksmith who first inspects an entire wall of locks to find all the ones that fit a specific key shape, rather than randomly trying keys and hoping one works.

---

### 🟥 Node 4 — SafetyAgent (The Safety Inspector)

**What it does in one sentence:** Scores every candidate guide RNA for how likely it is to accidentally cut the wrong part of the genome — using both mathematical formulas and a trained AI model.

**Why it matters:**
This is arguably the most important node in the pipeline. Off-target cutting is the single biggest safety concern in CRISPR experiments. If your guide RNA cuts an unintended gene — especially a tumour suppressor gene — it could cause cancer or cell death in the cells being treated.

The node runs **two layers of safety checks in sequence:**

1. **Six algorithmic scores** (MIT, CFD, Doench, Lindel, Moreno, OOF) — fast, rule-based, catch obvious problems
2. **v3 deep learning ensemble** — the 3-model CNN-BiLSTM-Transformer, trained and tested against published experimental data (ROC-AUC 0.94) — catches subtle off-target risks the algorithms alone would miss

It generates 24 synthetic mismatch variant sequences per gRNA (simulating real genomic off-target sites) and scores each one. This is equivalent to checking 144 potential off-target sites (24 variants × 6 gRNAs) in milliseconds.

**What breaks without it:** You'd be designing gRNAs blind to their safety profile. You might recommend a guide that looks good on paper (high MIT score) but is secretly dangerous because it matches and cuts 3 other places in the genome.

**Analogy:** It's like a flight safety engineer who doesn't just check if the engine turns on, but runs 24 simulated failure scenarios to make sure the plane won't crash under realistic conditions.

---

### 🟨 Node 5 — RepairPredictor (The Fortune Teller)

**What it does in one sentence:** Predicts what the cell will actually do after Cas9 makes the cut — which repair pathway it will use, and whether the final result will be a useful edit.

**Why it matters:**
Here is a misconception many people have about CRISPR: *Cas9 does not edit DNA — it only cuts it. The cell does the actual editing through its own repair machinery.*

And the cell has 3 different repair choices (NHEJ, HDR, MMEJ), each producing a completely different biological outcome:

| Repair Pathway | What It Does | When You Want It |
|---------------|-------------|-----------------|
| NHEJ | Fast, sloppy — creates random insertions/deletions | Knocking OUT (disabling) a gene |
| HDR | Precise — uses a template to fix the sequence | Correcting a broken gene |
| MMEJ | Predictable deletion based on nearby repeats | Specific engineering applications |

Without this node, a scientist might design a perfect cut site but end up with the wrong repair outcome. For example: you want to knock out a cancer gene, so you need NHEJ with a frameshift mutation — but if this particular DNA sequence strongly promotes HDR, the cell will repair it cleanly and the cancer gene keeps working. Your experiment fails silently.

**What breaks without it:** Researchers would have no prediction of repair outcome. They'd discover the mistake in the wet lab weeks later, after sequencing hundreds of cells. This node saves weeks of failed experiments.

**Analogy:** It's like predicting whether a broken vase will be glued back together (HDR — precise repair), swept into the bin (NHEJ → disruptive mutation), or partially patched leaving a visible gap (MMEJ). You want to know *before* you break it, not after.

---

### 🟪 Node 6 — Orchestrator (The Quality Controller)

**What it does in one sentence:** Decides whether the results are good enough to return to the user, or whether the pipeline should retry — and escalates to a human scientist if repeated retries all fail.

**Why it matters:**
Not every DNA sequence has good CRISPR target sites. Some genes sit in regions with poor GC content, no suitable PAM sites, or unavoidable off-target risk. Without a quality check, the system would silently return bad results — guides with an MIT score of 15, or guides flagged HIGH risk — and the researcher might not notice.

The Orchestrator enforces a **minimum quality threshold** (MIT score ≥ 40). If the threshold is not met, it sends the pipeline back to Node 2 to try again with different parameters (up to 5 times). If all 5 retries fail, instead of giving up silently, it sets `status = "needs_human"` — alerting the researcher that manual intervention is required, perhaps by choosing a different target region or switching to a different Cas9 variant.

The **human-in-the-loop (HITL) design** is a deliberate safety principle: the system should never autonomously recommend dangerous or low-quality guides without a human having the final say.

**What breaks without it:** The pipeline would return the very first result it finds, no matter how poor the quality. There would be no retry logic, no minimum quality bar, and no escalation path. You could silently receive junk results and not know it.

**Analogy:** It's like a quality control manager at the end of a factory assembly line — inspecting every product before it ships. If a product fails inspection, they send it back for rework. If it keeps failing, they call the senior engineer instead of shipping defective units.

---

### 🔁 Why the Retry Loop Exists

The retry loop (`Node 5 → back to Node 2`) is subtle but important. On each retry, the system can try variations of the approach:
- Target a different region of the sequence (if a longer sequence was provided)
- Try a different PAM type (e.g. switch from strict NGG to relaxed NAG)
- Loosen the GC content filter slightly to find more candidates

This mimics what an experienced scientist would actually do: if the first set of guide designs fails quality control, you don't give up — you try a different approach. The system does this automatically, up to 5 times, before calling for human help.

---

## 2. Layer 1: Frontend (What the User Sees)

### Location: `src/` directory

The frontend is a **Next.js 14 app** using the App Router. All components are in TypeScript (`.tsx` files). The app is also packaged as a **Tauri desktop application** via `src-tauri/`.

### Key Files

```
src/
├── app/
│   ├── layout.tsx          ← Root HTML layout, imports global CSS, sets up fonts
│   ├── page.tsx            ← Main page — the entire UI lives here
│   └── globals.css         ← All CSS variables (colors, themes, glassmorphism styles)
│
├── components/
│   ├── SequenceMap.tsx     ← 2D track visualization of gRNA positions on DNA
│   ├── GuideTable.tsx      ← Sortable scored gRNA candidate table
│   ├── PrimerModal.tsx     ← PCR primer designer modal popup
│   ├── GeneViewer.tsx      ← WebGPU/WebGL 3D double helix renderer
│   └── ui/
│       ├── animated-hero.tsx        ← Landing hero section with typing animations
│       ├── button.tsx               ← Reusable styled button component
│       ├── demo.tsx                 ← Hero demo wrapper
│       ├── faq-chat-accordion.tsx   ← FAQ accordion in the AI assistant
│       ├── glowing-ai-chat-assistant.tsx ← Floating AI assistant bubble
│       ├── gradient-card.tsx        ← Glassmorphism feature cards
│       ├── gradient-card-demo.tsx   ← 6-card grid demo
│       ├── footer-section.tsx       ← Animated footer
│       └── footer-demo.tsx          ← Footer wrapper
│
└── lib/
    ├── api.ts              ← All backend API call functions (fetch wrappers)
    └── utils.ts            ← Helper utilities (class merging, etc.)
```

### How the Frontend Talks to the Backend

All API calls are centralized in [`src/lib/api.ts`](file:///d:/ASEP/EDI%20-%20Gene%20Editing/src/lib/api.ts):

```typescript
// Check if FastAPI backend is running
checkBackendHealth()    → GET  http://127.0.0.1:8000/

// Analyze a DNA sequence
analyzeGeneSequence()   → POST http://127.0.0.1:8000/api/analyze
                          Body: { sequence, gene_symbol, genome_assembly, pam_type }

// Upload a biological file
uploadAndParseBioFile() → POST http://127.0.0.1:8000/api/parse-file
                          Body: FormData with file
```

### Theme System

The app supports dark and light modes using CSS custom properties defined in `globals.css`:

```css
/* Dark mode (default) */
:root, [data-theme="dark"] {
  --bg-color: #0a0f1e;        /* Deep dark background */
  --accent-cyan: #00E5FF;      /* CRISPR neon cyan */
  --bio-green: #39FF14;        /* Biological green */
  --panel-border: rgba(255,255,255,0.08);
}

/* Light mode */
[data-theme="light"] {
  --bg-color: #f5f0e8;        /* Warm linen paper */
  --accent-cyan: #0284c7;
  --bio-green: #16a34a;
}
```

---

## 3. Layer 2: Backend API (FastAPI)

### Location: `backend/main.py`

FastAPI is a modern Python web framework that creates a REST API. It runs on port **8000** and the frontend connects to it from port **3000**.

### API Endpoints in Detail

#### `POST /api/analyze` — Main Synchronous Pipeline
```
Request:  { sequence: "ATCG...", gene_symbol: "BRCA1", genome_assembly: "hg38", pam_type: "20bp-NGG" }
Process:  Runs all 5 LangGraph nodes in sequence
Response: { task_id, candidates: [...], safety_evaluations, literature_context, errors }
```
This is the most important endpoint. It runs the entire AI pipeline synchronously and returns fully scored gRNA candidates.

#### `POST /api/pipeline/start` — Async Version (202 Accepted)
```
Request:  Same as above
Process:  Initializes state, returns immediately, runs pipeline in background
Response: { task_id, poll_url: "/api/pipeline/status/{task_id}" }
```
Use this when you don't want to wait — start the job, get a task_id, and poll for results.

#### `GET /api/pipeline/status/{task_id}` — Polling Endpoint
```
Response: Current state of the pipeline — status, candidates so far, retry count, errors
```
Keep calling this every 1–2 seconds until status becomes `"success"` or `"needs_human"`.

#### `POST /api/pipeline/human-review` — Human Override
```
Request:  { task_id, approved_grna_id, notes }
Process:  Sets human_override in state → Orchestrator bypasses safety check → success
Response: { task_id, status: "success" }
```
Used when the automated system retries more than 5 times. A human scientist manually approves one of the candidates.

#### `POST /api/parse-file` — File Parser
```
Request:  Multipart form upload (GenBank .gb, VCF .vcf, or FASTA .fa)
Process:  Strips headers, removes non-ATCG characters, returns clean sequence
Response: { filename, extracted_fasta, length, gc_content_percent }
```

### CORS Configuration
The backend allows requests from any origin (`allow_origins=["*"]`) for development. In production, this should be locked to the Tauri app origin.

---

## 4. Layer 3: LangGraph State Machine (The Brain)

### Location: `backend/langgraph_engine.py`

This is the core of the system. LangGraph is a framework for building stateful AI workflows where each **node** is a processing step, and a **state dictionary** is passed from node to node, being updated at each step.

Think of it like an assembly line in a factory:
- Each station (node) does one specific job
- The product (state) moves from station to station
- If quality control (orchestrator) fails, it sends the product back for rework

### The 5 Nodes

#### Node 1: `step_lit_agent` — Literature & Sequence Fetch
**What it does:**
1. If only a gene name was provided (no sequence), calls `_fetch_gene_sequence_ncbi()` from the MCP server
2. Appends literature citations to provide biological context for the design
3. Updates `state["literature_context"]`

**Key code:**
```python
ncbi_res = _fetch_gene_sequence_ncbi(gene)
if "sequence" in ncbi_res:
    state["target_sequence_fasta"] = ncbi_res["sequence"]
```

**Why this matters:** Without this node, the user would have to manually look up and paste sequences. The system can work from just a gene name.

---

#### Node 2: `step_design_agent` — PAM Site Scanning & gRNA Design
**What it does:**
1. Calls `_find_pam_sites()` from the MCP server to find all valid PAM sites on both DNA strands
2. **Deterministically validates** every PAM site using regex (prevents hallucination)
3. For each valid site, computes: GC content, poly-T check, encoded tensor for PyTorch
4. Auto-populates `on_target_cut_site` (60bp context) from the first candidate
5. Returns up to 6 validated gRNA candidates

**Critical design decision — Deterministic PAM Validation:**
```python
# PAM patterns are regex — not LLM-generated
_PAM_PATTERNS = {
    "NGG":    r"[ACGTN]GG$",     # SpCas9
    "NNGRRT": r"[ACGTN][ACGTN]G[AG][AG]T$",  # SaCas9
    "TTTV":   r"TTT[ACG]$",      # Cas12a
}
# Every candidate is rejected if regex fails — no exceptions
if not _validate_pam(full_23bp, pam_pattern):
    rejected_pam_count += 1
    continue
```
This ensures no hallucinated PAM sites can enter the pipeline.

---

#### Node 3: `step_safety_agent` — Deep Learning Off-Target Scoring
**What it does:**
1. For each gRNA candidate, computes 4 algorithmic scores: MIT, CFD, Doench, Lindel
2. Generates 24 synthetic mismatch variant sequences for off-target screening
3. Runs all variants through the **v3 ensemble** (3 PyTorch models) to get calibrated cleavage probabilities
4. Aggregates results: off-target count, max cleavage probability, risk level (HIGH/MEDIUM/LOW)
5. Falls back to "UNKNOWN" risk if v3 models are not loaded

**How synthetic variants are generated:**
```python
def _generate_mismatch_variants(grna, n_variants=24):
    # 1-mismatch variants (critical seed region positions 12-20)
    # 2-mismatch variants (random positions)
    # 3-mismatch variants
    # Non-canonical PAM variants (these should NOT cleave)
```
This deterministically creates test sequences that represent plausible genomic off-target sites.

**v3 Ensemble scoring:**
```python
# Run all 3 ensemble members, average their predictions
all_probs = []
for model in models:
    results = predict_batch(model, grna_sequence, candidate_dnas)
    all_probs.append([r["cleavage_probability"] for r in results])
ensemble_probs = np.mean(all_probs, axis=0)
# Apply temperature calibration for reliable probabilities
calibrated = 1 / (1 + exp(-log(p/(1-p)) / temperature))
```

---

#### Node 4: `step_repair_predictor` — Repair Outcome Prediction
**What it does:**
1. Takes the `on_target_cut_site` (60bp sequence around the cut)
2. Runs it through the `RepairOutcomePredictor` PyTorch model
3. Returns probabilities for NHEJ, HDR, MMEJ, Other + frameshift probability + deletion size estimate
4. Generates a recommendation based on the desired outcome (KO vs HDR)

**Example output:**
```json
{
  "pathway_probabilities": { "NHEJ": 0.65, "HDR": 0.20, "MMEJ": 0.12, "Other": 0.03 },
  "dominant_pathway": "NHEJ",
  "frameshift_probability": 0.72,
  "estimated_deletion_bp": 4.5,
  "ko_efficiency_estimate": 0.56,
  "recommendation": "High frameshift probability — good KO candidate"
}
```

---

#### Node 5: `step_orchestrator` — Routing & Quality Control
**What it does:**
1. Checks the highest MIT score among all candidates
2. If score ≥ 40: `current_status = "success"` → pipeline ends
3. If score < 40 AND retry_count ≤ 5: `current_status = "designing"` → send back to Node 2
4. If score < 40 AND retry_count > 5: `current_status = "needs_human"` → human review required
5. If `human_override` is set: always succeeds

**Why this is important:** This prevents the system from returning low-quality gRNAs. If the entire input sequence has no good targets, the system escalates to a human instead of silently failing.

### State Checkpointing

Every node writes the updated state to `STATE_CHECKPOINT_DB` (an in-memory dict):
```python
STATE_CHECKPOINT_DB[state["task_id"]] = state
```
This is what the `/api/pipeline/status` endpoint reads when polling for async jobs.

---

## 5. Layer 4: PyTorch ML Models (The Muscle)

### Location: `backend/src/models/`

#### OffTargetPredictorV3 (`off_target_predictor_v3.py`)

This is the flagship model. It predicts whether a given DNA sequence will be cleaved by Cas9 when a specific gRNA is active — even if there are mismatches between the gRNA and the DNA.

**Architecture (CNN → BiLSTM → Transformer → MLP):**

```
Input: (gRNA sequence, candidate DNA sequence, mismatch flags, bulge flags)
         Each is a 23-position sequence
                    ↓
Step 1: Build 14-channel biological feature matrix [batch, 23, 14]
        - 4 channels: gRNA one-hot (A/C/G/T)
        - 4 channels: DNA one-hot
        - 1 channel: match flag (1 if gRNA == DNA at this position)
        - 1 channel: transition mismatch (A↔G or C↔T — more tolerated)
        - 1 channel: transversion mismatch (A↔C etc. — less tolerated)
        - 1 channel: bulge flag
        - 1 channel: PAM zone (positions 20-22)
        - 1 channel: seed zone (positions 12-19, most critical for Cas9)
                    ↓
Step 2: Compute 9 global biological scalars [batch, 9]
        GC content (gRNA), GC content (DNA), total mismatches,
        seed region mismatches, bulge count, PAM strength,
        transition/mismatch ratio, seed GC, canonical PAM flag
                    ↓
Step 3: Multi-scale CNN (kernel sizes 3, 5, 7 in parallel) → 96 channels
        Captures local sequence motifs at different length scales
                    ↓
Step 4: BiLSTM (2 layers, bidirectional, hidden=64) → 128 channels
        Adds position-aware sequential context (left-to-right AND right-to-left)
                    ↓
Step 5: Transformer Encoder (2 layers, 4 heads) → 128 channels
        Captures global long-range dependencies across all 23 positions
                    ↓
Step 6: Attention-weighted pooling → single 128-dim vector
        The attention weights ARE the XAI heatmap (which positions mattered most)
                    ↓
Step 7: Concatenate with 9 global scalars → 137-dim vector
                    ↓
Step 8: MLP head (137 → 128 → 64 → 1) + Temperature Scaling + Sigmoid
                    ↓
Output: cleavage_probability [0.0, 1.0]  +  attention_heatmap [23 values]
```

**Ensemble:** 3 separate models trained with different random seeds (42, 123, 777). Predictions are averaged, then temperature-calibrated. This reduces variance and gives more reliable probability estimates.

**Loss function:** Focal Loss with Label Smoothing
- Focal Loss focuses training on hard examples (rare positive cases)
- Label smoothing (0.05) prevents overconfident predictions

---

#### RepairOutcomePredictor (`repair_outcome_predictor.py`)

Predicts how the cell will repair the DNA cut at the on-target site.

**Architecture (CNN → BiGRU → Multi-head MLP):**

```
Input: 60bp on-target sequence (20bp upstream + PAM region + 37bp downstream)
         Encoded as: [60, 4] one-hot  +  [6] global scalars
                    ↓
Multi-scale CNN (kernels 2, 3, 4) → 96 channels per position
                    ↓
BiGRU (2 layers, bidirectional, hidden=64) → 128 channels
                    ↓
Attention pooling → 128-dim vector
                    ↓
Concatenate 6 scalars → 134-dim vector
                    ↓
Three parallel heads:
  pathway_head     → softmax([NHEJ, HDR, MMEJ, Other])
  frameshift_head  → sigmoid(frameshift_probability)
  deletion_head    → ReLU(estimated_deletion_bp)
```

**The 6 global scalars computed from the cut-site sequence:**
1. GC content at cut site (±5bp window)
2. Overall GC content of the 60bp sequence
3. Microhomology score (short repeating DNA flanking the cut → predicts MMEJ)
4. Has poly-A in cut window (promotes NHEJ)
5. GC content in the seed region (positions 14-17)
6. Purine ratio (affects blunt vs. staggered ends)

---

#### CRISPRActivityModel (`crispr_activity_model.py`)
Simple CNN + embedding model that predicts on-target cleavage efficiency (0.0 to 1.0) from a 23bp guide sequence. Served via `gateway.py` on a separate endpoint.

---

## 6. Layer 5: Bioinformatics MCP Server (The Toolbox)

### Location: `.agents/mcp/bioinformatics_mcp_server.py`

The MCP (Model Context Protocol) server exposes 6 bioinformatics functions as callable tools. These are used by the LangGraph nodes internally, and can also be called by AI coding assistants.

### Tools

| Tool | Input | Output | Used By |
|------|-------|--------|---------|
| `find_pam_sites` | DNA string, PAM pattern | List of {position, strand, gRNA, PAM, full_23bp} | DesignAgent |
| `fetch_gene_sequence` | Gene symbol (e.g. BRCA1) | FASTA sequence from NCBI | LitAgent |
| `encode_dna_sequence` | DNA string | Integer array [A=1,C=2,G=3,T=4] | DesignAgent |
| `calculate_gc_content` | DNA string | Float [0.0–1.0] + optimal flag | Multiple nodes |
| `check_poly_t` | DNA string | Has TTTT flag + positions | DesignAgent |
| `generate_grna_candidates` | DNA + PAM + max_count | Ranked list of validated candidates | Direct use |

### How PAM Site Finding Works

```python
def _find_pam_sites(sequence, pam_pattern="NGG"):
    # Convert PAM pattern to regex
    # NGG → [ACGT]GG
    # NNGRRT → [ACGT][ACGT]G[AG][AG]T
    pam_regex = pam_pattern.replace('N', '[ACGT]').replace('R', '[AG]')

    # Scan forward strand (+)
    for match in re.finditer(pam_regex, sequence):
        # Guide RNA is the 20bp immediately BEFORE the PAM
        guide_start = match.start() - 20
        candidates.append({position, strand, pam_found, grna_20bp, full_23bp})

    # Also scan reverse complement strand (-)
    rev_comp = reverse_complement(sequence)
    for match in re.finditer(pam_regex, rev_comp):
        candidates.append({...})
```

---

## 7. Layer 6: Tauri Desktop Shell

### Location: `src-tauri/`

Tauri wraps the Next.js web app into a native desktop application without the overhead of Electron. Key files:

- `tauri.conf.json` — App name, window size, permissions
- `src/main.rs` — Rust entry point (minimal, just launches the window)
- `build.rs` — Build script for Tauri

The frontend (Next.js) is built to static HTML/CSS/JS via `next build && next export`, then served locally by Tauri's built-in server.

---

## 8. Data Flow — Full Request Lifecycle

Here is the complete journey of a single analysis request:

```
1. USER types gene name "BRCA1" and clicks "Fetch Sequence"
   └── Frontend: handleGeneSearch() in page.tsx

2. If backend is online:
   └── Frontend: analyzeGeneSequence("BRCA1") → POST /api/analyze

3. FastAPI receives request (main.py):
   └── Validates sequence (non-empty, only ATCG)
   └── Calls LangGraphCRISPRPipeline.run_full_pipeline()

4. LangGraph Node 1 — LitAgent:
   └── Calls _fetch_gene_sequence_ncbi("BRCA1")
   └── MCP Server → Biopython → NCBI E-utilities API → FASTA sequence
   └── Updates state["target_sequence_fasta"] and state["literature_context"]

5. LangGraph Node 2 — DesignAgent:
   └── Calls _find_pam_sites(sequence, "NGG")
   └── MCP Server scans both strands with regex
   └── For each PAM site: validate with _validate_pam(), compute GC%, check poly-T
   └── Selects up to 6 candidates → state["proposed_grnas"]

6. LangGraph Node 3 — SafetyAgent:
   └── For each gRNA: compute MIT, CFD, Doench, Lindel scores
   └── Generate 24 mismatch variant sequences
   └── Load v3 ensemble (3 PyTorch models from .ckpt files)
   └── Run predict_batch() on all variants per gRNA
   └── Average predictions, apply temperature calibration
   └── Assign HIGH/MEDIUM/LOW risk levels
   └── Updates state["proposed_grnas"] with v3 scores

7. LangGraph Node 4 — RepairPredictor:
   └── Take on_target_cut_site (60bp) from state
   └── Load RepairOutcomePredictor
   └── Run model: pathway_probs, frameshift_prob, deletion_size
   └── Generate recommendation for KO or HDR intent
   └── Updates state["repair_outcome_prediction"]

8. LangGraph Node 5 — Orchestrator:
   └── Check highest MIT score
   └── If ≥ 40: status = "success"
   └── If < 40 and retries ≤ 5: status = "designing" (go back to Node 2)
   └── If < 40 and retries > 5: status = "needs_human"

9. FastAPI returns response to frontend:
   └── { task_id, candidates, safety_evaluations, literature_context, errors }

10. Frontend renders results:
    └── GuideTable shows all scored candidates
    └── SequenceMap shows gRNA positions on the DNA track
    └── User can click a candidate → PrimerModal for PCR primers
    └── User can switch to 3D view → GeneViewer renders the helix
```

---

## 9. State Schema — What Travels Between Nodes

The `GeneEditState` TypedDict is the single shared data structure that all 5 nodes read from and write to:

```python
class GeneEditState(TypedDict):
    # ── Identity ─────────────────────────────────────────────
    task_id:               str          # Unique job ID (e.g. "task-a3f2b1c9")
    target_gene_symbol:    str          # e.g. "BRCA1"
    target_sequence_fasta: str          # The raw DNA sequence (uppercase ATCG only)
    genome_assembly:       str          # e.g. "hg38"
    pam_type:              str          # e.g. "20bp-NGG"

    # ── Pipeline Progress ────────────────────────────────────
    retry_count:           int          # How many times the orchestrator retried
    current_status:        str          # "initializing" | "literature_search" |
                                        # "designing" | "validating" |
                                        # "success" | "needs_human"
    errors:                List[str]    # Accumulated error messages (append-only)

    # ── Results (built up as pipeline runs) ──────────────────
    proposed_grnas:        List[Dict]   # Candidate gRNAs with all scores
    safety_evaluations:    Dict         # Summary: total scored, highest MIT, model status
    literature_context:    str          # Citations and NCBI context
    off_target_v3_results: Dict         # Per-gRNA v3 ensemble results

    # ── Repair Prediction ────────────────────────────────────
    on_target_cut_site:    str          # 60bp sequence around the cut (set by DesignAgent)
    desired_repair_outcome: str         # "KO" | "HDR" | "base_edit"
    repair_outcome_prediction: Dict     # NHEJ/HDR/MMEJ probs, frameshift, deletion size

    # ── Human Override ───────────────────────────────────────
    human_override:        Dict | None  # Set by /api/pipeline/human-review
    file_parse_warnings:   List[str]    # Warnings from file parser middleware
```

**Each gRNA candidate in `proposed_grnas` contains:**
```python
{
    "id":                 "gRNA-1",     # Identifier
    "position":           14,           # Position in input sequence
    "strand":             "+",          # "+" or "-" (reverse complement)
    "sequence":           "ATCG...20bp",# The 20bp protospacer
    "pam":                "AGG",        # The 3bp PAM
    "full_23bp":          "ATCG...AGG", # 20bp guide + 3bp PAM
    "gcContent":          52.5,         # GC percentage
    "pol3Warning":        False,        # True if TTTT detected
    "pam_validated":      True,         # Always true — failed validation are rejected
    "enzymes":            [...],        # Compatible restriction enzymes
    "encoded_tensor":     [...],        # Integer encoding for PyTorch

    # Algorithmic scores (added by SafetyAgent)
    "mitScore":           84.5,
    "cfdScore":           82.1,
    "doenchScore":        68.3,
    "morenoScore":        62.8,
    "oofScore":           56.4,
    "lindelScore":        71.2,

    # v3 Deep Learning scores (added by SafetyAgent)
    "v3_off_target_count":   2,         # Number of predicted off-target sites
    "v3_max_cleavage_prob":  0.34,      # Highest probability among all candidates
    "v3_aggregate_risk":     "MEDIUM",  # HIGH / MEDIUM / LOW
    "v3_top_off_targets":    [...],     # Top 5 risky sites with attention heatmaps
    "v3_ensemble_available": True,      # Was the v3 model loaded?

    # Variant overlay (from VCF in production)
    "variants": [{ "pos": ..., "ref": "C", "alt": "T", "rsid": "rs142091", "freq": 0.042 }]
}
```

---

## 10. File and Folder Structure

```
gene-editing/                          ← Project root
│
├── backend/                           ← Python backend
│   ├── main.py                        ← FastAPI app + all endpoints
│   ├── langgraph_engine.py            ← 5-node LangGraph pipeline (CORE)
│   ├── requirements.txt               ← Python dependencies
│   ├── train_off_target.py            ← Training script for v1 model
│   ├── train_off_target_v2.py         ← Training script for v2
│   ├── train_off_target_v3.py         ← Training script for v3 ensemble
│   ├── test_off_target_predictor.py   ← Unit tests
│   ├── test_integration_v3.py         ← Integration tests for v3 pipeline
│   ├── eval_logo_cv_v3.py             ← Cross-validation evaluation
│   ├── environment_check.py           ← Verify all deps installed
│   └── install_deps.py                ← Auto-install dependencies
│
│   └── src/                           ← Python source packages
│       ├── models/
│       │   ├── off_target_predictor.py        ← v1 model
│       │   ├── off_target_predictor_v3.py     ← v3 CNN-BiLSTM-Transformer (MAIN)
│       │   ├── repair_outcome_predictor.py    ← Repair pathway predictor
│       │   ├── crispr_activity_model.py       ← On-target efficiency model
│       │   ├── off_target_predictor.ckpt      ← v1 trained weights
│       │   ├── off_target_predictor_v2.ckpt   ← v2 trained weights
│       │   └── v3_ensemble/                   ← v3 ensemble checkpoints
│       │       ├── member_1_seed42.ckpt
│       │       ├── member_2_seed123.ckpt
│       │       ├── member_3_seed777.ckpt
│       │       └── ensemble_config.json       ← threshold, temperature settings
│       │
│       ├── data/
│       │   ├── off_target_dataset.py          ← PyTorch Dataset class for off-target data
│       │   ├── dna_dataset.py                 ← DNA sequence encoding Dataset
│       │   ├── build_published_dataset.py     ← Download and process published benchmarks
│       │   ├── published_benchmark.csv        ← Real experimental data
│       │   ├── elevation_raw.pkl              ← Elevation dataset (Microsoft)
│       │   └── siteseq_raw.xlsx               ← SITE-Seq dataset
│       │
│       ├── middleware/
│       │   └── file_parser.py                 ← GenBank/VCF/FASTA parsing middleware
│       │
│       └── serve/
│           └── gateway.py                     ← CRISPRActivityModel HTTP gateway
│
├── .agents/                           ← AI agent configuration
│   ├── mcp_config.json                ← MCP server connection config
│   └── mcp/
│       ├── bioinformatics_mcp_server.py ← 6 bioinformatics tools (MCP protocol)
│       └── requirements.txt
│
├── src/                               ← Next.js frontend
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                   ← Main UI (entire frontend page)
│   │   └── globals.css
│   ├── components/
│   │   ├── SequenceMap.tsx
│   │   ├── GuideTable.tsx
│   │   ├── PrimerModal.tsx
│   │   ├── GeneViewer.tsx
│   │   └── ui/                        ← Reusable UI components
│   └── lib/
│       ├── api.ts                     ← Backend API call functions
│       └── utils.ts
│
├── src-tauri/                         ← Tauri desktop shell
│   ├── tauri.conf.json
│   ├── Cargo.toml
│   ├── build.rs
│   └── src/main.rs
│
├── docs/                              ← Documentation (YOU ARE HERE)
│   ├── 01_project_concept_and_details.md
│   ├── 02_system_architecture.md      ← This file
│   ├── 03_user_flow.md
│   ├── 04_accuracy_and_metrics_report.md
│   ├── 05_backend_implementation_plan.md
│   └── _archive_*/                    ← Old docs preserved here
│
├── package.json                       ← Node.js dependencies
├── next.config.mjs                    ← Next.js configuration (static export)
├── tailwind.config.js                 ← Tailwind CSS configuration
├── tsconfig.json                      ← TypeScript configuration
└── .gitignore                         ← Ignored files (node_modules, .env, __pycache__)
```

---

## 11. Configuration Files Explained

### `next.config.mjs`
```js
output: 'export'    // Builds Next.js as static HTML/CSS/JS for Tauri
```

### `ensemble_config.json`
```json
{
  "optimal_threshold": 0.590,       // Cleavage probability above this = predicted off-target
  "calibration_temperature": 0.40   // Temperature scaling factor for probability calibration
}
```

### `.agents/mcp_config.json`
```json
{
  "mcpServers": {
    "bioinformatics": {
      "command": "python",
      "args": [".agents/mcp/bioinformatics_mcp_server.py"]
    }
  }
}
```
This tells AI coding assistants how to launch the MCP server to access the bioinformatics tools.

### `backend/requirements.txt`
```
langgraph>=0.0.10          # AI workflow orchestration
fastapi>=0.110.0           # REST API framework
torch>=2.0.0               # Deep learning
pytorch-lightning>=2.0.0   # Training framework
biopython>=1.81            # NCBI API, sequence parsing
mcp>=1.0.0                 # Model Context Protocol
```
