# 01 — Project Concept & Complete Details

> **What is this project?**
> An AI-powered desktop and web platform that automates the full workflow of designing a CRISPR gene-editing experiment — from loading a raw DNA sequence all the way to predicting how the cell will repair itself after the cut. It runs as a Progressive Web App (PWA) installable on any device, and also as a native desktop application via Tauri.

> **Last Updated:** 2026-08-26
> **Version:** v2 (backend optimised, frontend being rebuilt as PWA)

---

## Table of Contents

1. [What Problem Are We Solving?](#1-what-problem-are-we-solving)
2. [Biology 101 What You Need to Know](#2-biology-101-what-you-need-to-know)
3. [What is CRISPR?](#3-what-is-crispr)
4. [Why is Designing CRISPR Edits Hard?](#4-why-is-designing-crispr-edits-hard)
5. [How AI Fixes These Problems](#5-how-ai-fixes-these-problems)
6. [The Full Project Vision](#6-the-full-project-vision)
7. [Feature List](#7-feature-list)
8. [Technology Stack](#8-technology-stack)
9. [Project File Structure](#9-project-file-structure)
10. [API Endpoints (Current State)](#10-api-endpoints-current-state)
11. [AI Models](#11-ai-models)
12. [MCP Server Tools](#12-mcp-server-tools)
13. [v2 Performance Optimisations (Applied)](#13-v2-performance-optimisations-applied)
14. [Frontend Current State](#14-frontend-current-state)
15. [How We Compare to Existing Tools](#15-how-we-compare-to-existing-tools)
16. [Academic Foundation (Key Papers)](#16-academic-foundation-key-papers)
17. [Intellectual Property and Compliance](#17-intellectual-property-and-compliance)
18. [Known Limitations](#18-known-limitations)
19. [Glossary of Terms](#19-glossary-of-terms)

---

## 1. What Problem Are We Solving?

Imagine you are a scientist who wants to fix a broken gene that causes cancer. You need to:

1. Find the right spot in the DNA to cut
2. Design a small guide molecule (gRNA) that tells the cutting tool exactly where to go
3. Check that the guide molecule will not accidentally cut the wrong place in the entire genome (3 billion letters!)
4. Predict how the cell will repair itself after the cut — because the type of repair determines whether you actually fixed the gene or made it worse
5. Do all of this computationally before touching a single test tube

**Today, scientists do this using 4-6 different separate software tools, manually copying data between them. It takes days.**

**Our platform does all of this in one place, automatically, in seconds.**

---

## 2. Biology 101 What You Need to Know

You do not need a biology degree to understand this project. You need to know 4 key concepts:

### DNA The Blueprint of Life
- DNA is a long string of 4 letters: A (Adenine), T (Thymine), C (Cytosine), G (Guanine)
- Humans have about 3 billion of these letters in every cell
- Genes are specific sections of this long string that act as instructions for making proteins
- Example: the BRCA1 gene has instructions for a protein that repairs DNA damage. When BRCA1 is broken, it can cause breast cancer.

### Proteins The Workers of the Cell
- Genes are read by the cell to produce proteins
- Proteins do almost everything in the body: build structures, carry oxygen, fight infection, repair damage
- A broken gene leads to a broken protein leads to disease

### RNA The Messenger
- RNA is a temporary copy of a gene, like a photocopy of a blueprint
- Guide RNA (gRNA) is a specially designed RNA molecule that tells the Cas9 enzyme exactly where to cut the DNA

### DNA Repair Pathways How Cells Fix Cuts

When DNA is cut, the cell tries to repair it. There are 3 main pathways:

| Pathway | Speed | Precision | Use Case |
|---------|-------|-----------|----------|
| NHEJ (Non-Homologous End Joining) | Fast | Sloppy | Creates small insertions/deletions. Used to knock out (destroy) a gene. |
| HDR (Homology-Directed Repair) | Slow | Precise | Uses a template to repair perfectly. Used to fix a gene with correct sequence. |
| MMEJ (Micro-Homology-Mediated End Joining) | Medium | Predictable | Creates specific deletions based on short matching sequences near the cut. |

---

## 3. What is CRISPR?

CRISPR-Cas9 stands for Clustered Regularly Interspaced Short Palindromic Repeats plus Cas9 protein.

In simple terms:
- CRISPR is a natural system bacteria evolved to defend against viruses
- Cas9 is a molecular scissors protein that cuts DNA
- gRNA is the GPS — a 20-letter RNA sequence that guides Cas9 to exactly the right spot

How it works:
```
DNA:  ...ATCG [TARGET: 20 letters] [PAM: NGG] GCTA...
                    ^
           gRNA matches here, Cas9 cuts here
```

The PAM sequence (Protospacer Adjacent Motif) is a 2-3 letter sequence right next to the target. Different Cas enzymes require different PAMs. For SpCas9, this is NGG. Our system supports 4 Cas variants (see Section 7).

Landmark Papers:
- Barrangou et al. (2007, Science) — First proof CRISPR is a bacterial immune system
- Jinek et al. (2012, Science) — Showed Cas9 can be guided by a single synthetic gRNA

---

## 4. Why is Designing CRISPR Edits Hard?

There are 3 major challenges:

### Challenge 1: Finding the Right Target (On-Target Efficiency)
- Not every matching site is equally efficient — some DNA regions are physically inaccessible (wrapped around histones)
- Simple algorithmic scores are imperfect; deep learning is 30-40% more accurate

### Challenge 2: Off-Target Cutting (Safety)
- Your 20-letter gRNA might accidentally match similar-looking sequences elsewhere in 3 billion letters
- If Cas9 cuts the wrong gene, it could cause cancer or cell death
- You need a model that screens all variants in milliseconds

### Challenge 3: Predicting Repair Outcome
- Cas9 only cuts — the cell does the actual editing through its own repair pathways
- For decades, scientists thought repairs were random
- InDelphi (Nature, 2018) proved they are deterministic and sequence-dependent
- Without predicting repair, a perfect cut might result in a biologically useless mutation

---

## 5. How AI Fixes These Problems

| Problem | Our AI Solution |
|---------|----------------|
| Finding efficient targets | 6 algorithmic scores: MIT, Doench, CFD, Lindel, Moreno, OOF — run in parallel |
| Off-target screening | OffTargetPredictorV3 — CNN-BiLSTM-Transformer ensemble, ROC-AUC 0.94, 144 variants per run |
| Repair outcome prediction | RepairOutcomePredictor — CNN-BiGRU (NHEJ/HDR/MMEJ probabilities) |
| Pipeline orchestration | LangGraph 6-node State Machine with retry loop and human-in-the-loop |
| Literature context | LitAgent queries NCBI Entrez databases at pipeline start |
| Developer tooling | Bioinformatics MCP Server with 6 reusable AI agent tools |

---

## 6. The Full Project Vision

```
User Input: 1. Upload Patient DNA Report (VCF, clinical TXT, GenBank) [Primary]
            2. Search by Gene Name [Secondary]
            3. Paste raw DNA sequence [Backup]
                    ↓
System automatically:
  Node 1 → LitAgent: Parses the patient report OR fetches sequence from NCBI + literature context
  Node 2 → NucleaseRecommender: AI analyzes the sequence and recommends the optimal Cas enzyme (e.g., SpCas9)
  Node 3 → DesignAgent: Scans for PAM sites, designs up to 6 candidate gRNAs
  Node 4 → SafetyAgent: Scores each gRNA with 6 algorithms (parallel) + v3 deep learning (batched)
  Node 5 → RepairPredictor: Predicts NHEJ/HDR/MMEJ probability + frameshift risk
  Node 6 → Orchestrator: Routes to success / retry (up to 5x) / needs_human
                    ↓
User Gets:
  - Ranked gRNA candidates with all 6 algorithmic scores + v3 off-target risk
  - Repair outcome predictions (frameshift probability, dominant pathway)
  - 3D visualization of the DNA double helix (Three.js, lazy loaded)
  - CSV export of all results
  - Real-time pipeline progress via SSE (Server-Sent Events)
```

Retry Logic:
- If highest MIT score is below 40, the Orchestrator sends pipeline back to Node 2
- After 5 retries, escalates to needs_human status
- Scientist can review all candidates and manually approve one via Human Review endpoint

---

## 7. Feature List

### 7.1 Backend Features (FastAPI + LangGraph + PyTorch)

*(Backend features are detailed in the backend plan)*

### 7.2 Frontend (Next.js / Tauri Desktop App)
| Feature | Description |
|---------|-------------|
| Animated Hero | Landing section with CRISPR branding and animated elements |
| Sequence Input | Upload a patient's DNA report (VCF, TXT, GenBank) directly. Fallbacks: search by gene name or manual paste. |
| Live Nucleotide Analytics | Real-time GC%, A/T/C/G counts as data is loaded |
| Gene Search | Type a gene name → backend fetches sequence from NCBI |
| Genome Selector | hg38, hg19, mm10 (mouse), danRer11 (zebrafish) |
| AI Nuclease Recommender | AI analyzes the DNA and automatically recommends the best Cas enzyme (SpCas9, SaCas9, Cas12a) with manual override |
| Variant Overlay | 1000 Genomes, ExAC, ClinVar variant database |
| 2D Sequence Map | Visual track showing gRNA positions on the DNA string |
| 3D Biomolecular Viewer | WebGPU/WebGL double helix, toggle between 2D and 3D |
| Guide RNA Table | Sortable, scored gRNA table with all 6 metrics |
| Primer Designer | Generates PCR primers for lab validation |
| AI Assistant | Floating FAQ chat assistant with tabbed knowledge base |
| Dark / Light Mode | Persistent theme toggle |
| Backend Status Badge | Live indicator if FastAPI is online |

| Feature | Status | Details |
|---------|--------|---------|
| Full AI pipeline (5 nodes) | Built | LitAgent, DesignAgent, SafetyAgent, RepairPredictor, Orchestrator |
| Synchronous analysis | Built | POST /api/analyze — full pipeline, blocks until done |
| Async pipeline start | Built | POST /api/pipeline/start — returns task_id immediately |
| SSE real-time streaming | Built | GET /api/pipeline/stream/{task_id} — replaces old polling |
| Pipeline status polling | Built | GET /api/pipeline/status/{task_id} — fallback to SSE |
| Human review override | Built | POST /api/pipeline/human-review — HITL safety net |
| CSV export | Built | GET /api/export/{task_id} — 15-column CSV download |
| File parsing endpoint | Built | POST /api/parse-file — FASTA/GenBank/VCF ingestion |
| Enriched health check | Built | GET / — uptime, v3 status, model count, quantization flag |
| On-target activity | Built | POST /predict/activity — CRISPRActivityModel |
| CORS security | Built | Locked to localhost:3000 origins only |
| Rate limiting | Built | 10 req/60s per IP, returns HTTP 429 |
| Structured logging | Built | Per-node timing, task IDs, warning levels |
| INT8 quantization | Built | v3 ensemble quantized at load time (2-4x faster CPU) |
| Parallel algo scoring | Built | ThreadPoolExecutor(max_workers=3) |
| Batched v3 inference | Built | 144 variants in 3 model calls instead of 18 |
| Input validation | Built | Min 23bp, >=80% valid ATCGN characters |
| Early exit no PAM | Built | Skips Nodes 3-5 if zero PAM sites found |

### 7.2 Frontend Features (PWA Being Rebuilt)

NOTE: The old Next.js frontend was deleted on 2026-08-26. A new PWA is being built per docs/06_frontend_plan.md. The table below reflects the planned PWA.

| Feature | Status | Details |
|---------|--------|---------|
| Landing page | Planned | Canvas DNA particle helix, feature cards, How It Works timeline |
| CRISPR workspace | Planned | Input panel + results panel, 2-column desktop layout |
| Sequence input | Planned | Monospace green, live GC%, base composition bar |
| Quick-load presets | Planned | BRCA1, EGFR, TP53 sample sequences |
| File drop zone | Planned | Drag-and-drop FASTA/GenBank/VCF to /api/parse-file |
| Parameter panel | Planned | Genome, PAM type, repair objective selectors |
| SSE progress stepper | Planned | 5-step visual stepper driven by SSE events |
| Guide RNA table | Planned | Sortable, filterable, expandable rows |
| 2D sequence map | Planned | SVG ruler with color-coded gRNA position blocks |
| 3D DNA viewer | Planned | Three.js double helix, lazy-loaded via dynamic import |
| Repair outcome card | Planned | NHEJ/HDR/MMEJ animated probability bars |
| Literature accordion | Planned | Collapsible NCBI citation list |
| Primer modal | Planned | Primer sequences + copy + download |
| Human review modal | Planned | Blocking modal for scientist approval |
| CSV export button | Planned | Calls GET /api/export/{task_id} |
| PWA install banner | Planned | beforeinstallprompt flow, dismissible 7 days |
| Backend status dot | Planned | Live online/offline indicator, polls every 30s |
| Docs viewer page | Planned | Renders all 6 MD files with sidebar |
| Mobile bottom nav | Planned | 4-tab fixed bottom bar on less than 768px |
| Offline shell | Planned | Service worker caches UI shell via next-pwa |

### 7.3 Input Options

| Method | How | What Happens |
|--------|-----|-------------|
| Quick preset | Click BRCA1 / EGFR / TP53 button | Loads hardcoded ~200-250bp exon sequence |
| Paste sequence | Type/paste in textarea | Filters non-ATCG characters automatically |
| Gene search | Type gene name, backend fetches | NCBI E-utilities lookup via LitAgent Node 1 |
| File upload | Drag or click to upload | Sent to /api/parse-file, clean FASTA returned |

### 7.4 Supported PAM Types

| Nuclease | PAM | Guide Length | Notes |
|----------|-----|-------------|-------|
| SpCas9 | 5-prime NGG | 20 bp | Most common, default |
| SaCas9 | 5-prime NNGRRT | 21 bp | Smaller, fits in AAV vectors |
| Cas12a (Cpf1) | 5-prime TTTV | 20 bp | Cuts downstream, good for AT-rich regions |
| eSpCas9 | 5-prime NAG | 20 bp | High-fidelity SpCas9 variant |

### 7.5 Supported Genome Assemblies

| Assembly | Organism | Notes |
|----------|---------|-------|
| hg38 (GRCh38) | Human | Default |
| hg19 (GRCh37) | Human | Older assembly, still widely used |
| mm10 | Mouse | Common model organism |

NOTE: danRer11 (zebrafish) was listed in earlier documentation but is not implemented in the backend. It has been removed from the supported list.

### 7.6 Repair Objective Options

| Objective | Goal | What the Model Prioritizes |
|-----------|------|---------------------------|
| KO (Knockout) | Destroy gene function | High frameshift probability (NHEJ dominant) |
| HDR (Precise Edit) | Insert correct sequence | High HDR probability |
| Base Edit | Single base change | Specific base editing window |

---

## 8. Technology Stack

| Layer | Technology | Version | Why |
|-------|-----------|---------|-----|
| Frontend Framework | Next.js | 14 App Router | Modern React, static export, code splitting |
| Frontend Language | TypeScript | 5.3 | Type safety across components and API calls |
| Desktop Shell | Tauri | v2 Rust | Native desktop app, much smaller than Electron |
| Styling | Tailwind CSS | v3 | Utility-first, easy theming, custom design tokens |
| Animations | Framer Motion | 12 | Production-quality UI transitions |
| 3D Viewer | Three.js | 0.162 | DNA double helix visualization (lazy loaded) |
| UI Primitives | Radix UI | Latest | Accessible headless components |
| Icons | Lucide React | 0.344 | Tree-shakeable icon set |
| Toast Notifications | react-hot-toast | Latest | Styled success/error feedback (new PWA) |
| PWA | next-pwa | Latest | Service worker, manifest, offline caching (planned) |
| Fonts | @fontsource/inter + fira-code | Latest | Self-hosted, no external requests (planned) |
| Backend API | FastAPI | Python 3.x | Async REST API, auto OpenAPI docs |
| AI Orchestration | LangGraph | Latest | 5-node stateful agent workflow |
| Deep Learning | PyTorch | Latest | Off-target predictor + repair predictor |
| Training Framework | PyTorch Lightning | Latest | Training boilerplate for model development |
| Bioinformatics | Biopython | Latest | NCBI queries, FASTA/GenBank parsing |
| MCP Protocol | mcp Python package | Latest | Exposes 6 bioinformatics tools to AI agents |
| Benchmark Data | SITE-Seq, Elevation | Published | Real experimental off-target datasets |

---
## 9. Project File Structure

```
gene-editing/                         Repository root
|
+-- backend/                          Python FastAPI backend
|   +-- main.py                       FastAPI app, 9 endpoints (v2 complete rewrite)
|   +-- langgraph_engine.py           5-node LangGraph pipeline (v2 optimised)
|   +-- requirements.txt              Python dependencies
|   |
|   +-- src/models/
|   |   +-- off_target_predictor_v3.py    CNN-BiLSTM-Transformer ensemble
|   |   +-- repair_outcome_predictor.py   CNN-BiGRU repair model
|   |   +-- crispr_activity_model.py      On-target efficiency model
|   |   +-- v3_ensemble/                  3x trained PyTorch checkpoints
|   |   +-- off_target_predictor_v2.ckpt  Legacy v2 checkpoint
|   |
|   +-- src/data/
|   |   +-- off_target_dataset.py         PyTorch Dataset class
|   |   +-- build_published_dataset.py    Data pipeline script
|   |   +-- published_benchmark.csv       SITE-Seq benchmark data
|   |   +-- elevation_raw.pkl             Elevation benchmark data
|   |   +-- siteseq_raw.xlsx             Raw SITE-Seq data
|   |
|   +-- src/middleware/
|   |   +-- file_parser.py               GenBank/VCF/FASTA parser
|   |
|   +-- src/serve/
|   |   +-- gateway.py                   CRISPRActivityModel gateway
|   |
|   +-- train_off_target_v3.py           v3 training script
|   +-- eval_logo_cv_v3.py               Cross-validation evaluator
|   +-- test_integration_v3.py           Integration test suite
|
+-- .agents/mcp/
|   +-- bioinformatics_mcp_server.py     MCP server with 6 bioinformatics tools
|
+-- src/                              Frontend (Next.js PWA — BEING REBUILT)
|   +-- app/                          EMPTY — will be built per 06_frontend_plan.md
|   +-- components/                   EMPTY — will be built per 06_frontend_plan.md
|   +-- lib/                          EMPTY — will be built per 06_frontend_plan.md
|
+-- src-tauri/                        Tauri v2 Rust shell (unchanged)
|
+-- docs/
|   +-- 01_project_concept_and_details.md    This file
|   +-- 02_system_architecture.md            Architecture + Mermaid diagrams
|   +-- 03_user_flow.md                      Step-by-step user journey
|   +-- 04_accuracy_and_metrics_report.md    All scoring metrics explained
|   +-- 05_backend_implementation_plan.md    Backend roadmap + v2 improvements
|   +-- 06_frontend_plan.md                  Complete PWA frontend blueprint
|
+-- package.json                      Node.js dependencies
+-- tailwind.config.js                Will be updated per 06_frontend_plan.md
+-- next.config.mjs                   Will be updated to enable next-pwa
+-- tsconfig.json                     TypeScript config
```

---

## 10. API Endpoints (Current State)

All endpoints served by backend/main.py on http://127.0.0.1:8000.

| Number | Method | Endpoint | Description |
|--------|--------|----------|-------------|
| 1 | GET | / | Enriched health check: uptime, v3 status, model count, quantization flag |
| 2 | POST | /api/analyze | Run full 5-node pipeline synchronously |
| 3 | POST | /api/pipeline/start | Start async pipeline, returns task_id (202 Accepted) |
| 4 | GET | /api/pipeline/stream/{task_id} | SSE stream: real-time pipeline status updates |
| 5 | GET | /api/pipeline/status/{task_id} | Polling fallback: full state object for a task |
| 6 | POST | /api/pipeline/human-review | Human-in-the-loop override when retries exceed limit |
| 7 | GET | /api/export/{task_id} | CSV export: 15-column guide RNA results |
| 8 | POST | /api/parse-file | Upload GenBank/VCF/FASTA, extract clean DNA sequence |
| 9 | POST | /predict/activity | On-target efficiency score via CRISPRActivityModel |

CORS: Only accepts requests from localhost:3000, 127.0.0.1:3000, tauri://localhost, https://tauri.localhost.

Rate limit: 10 requests per 60 seconds per IP. Returns HTTP 429 if exceeded.

Health Check Response Example:
```json
{
  "status": "online",
  "uptime_seconds": 142.3,
  "v3_ensemble_loaded": true,
  "v3_member_count": 3,
  "v3_quantized": true,
  "repair_model_loaded": true,
  "active_tasks": 0
}
```

---

## 11. AI Models

### 11.1 OffTargetPredictorV3 (Primary Safety Model)

| Property | Value |
|----------|-------|
| File | backend/src/models/off_target_predictor_v3.py |
| Architecture | Multi-scale CNN + BiLSTM + Transformer encoder |
| Ensemble | 3 independently trained members |
| Quantization | INT8 dynamic quantization applied at load time |
| Input | 24-mer candidate DNA + 20-mer gRNA |
| Output | Cleavage probability (0.0 to 1.0) per variant |
| ROC-AUC | 0.94 on SITE-Seq + Elevation benchmarks |
| Accuracy | 90% classification accuracy |
| Inference | 144 variants per run, batched into 3 model calls |
| Checkpoints | 3 .ckpt files in backend/src/models/v3_ensemble/ |

How it works: For each candidate gRNA, the system generates 24 synthetic mismatched DNA variants. These are batched across all gRNAs (up to 144 total) and run through all 3 ensemble members. Results are averaged and the worst-case prediction determines v3_aggregate_risk (HIGH/MEDIUM/LOW).

### 11.2 RepairOutcomePredictor

| Property | Value |
|----------|-------|
| File | backend/src/models/repair_outcome_predictor.py |
| Architecture | CNN + Bidirectional GRU, multi-head output |
| Input | 60-mer sequence window centered on cut site |
| Output | NHEJ %, HDR %, MMEJ %, frameshift %, deletion size estimate |
| Checkpoint | backend/src/models/off_target_predictor_v2.ckpt |

### 11.3 CRISPRActivityModel (On-Target Efficiency)

| Property | Value |
|----------|-------|
| File | backend/src/models/crispr_activity_model.py |
| Architecture | CNN + Embedding layers |
| Input | 23-mer protospacer + PAM |
| Output | Activity score (0.0 to 1.0) |
| Endpoint | POST /predict/activity via gateway.py |

### 11.4 Algorithmic Scores (No Neural Network Needed)

These 6 scores are deterministic math formulas in langgraph_engine.py. They run in milliseconds on CPU. All 6 are computed in parallel via ThreadPoolExecutor(max_workers=3).

| Score | Range | Good Value | What It Measures |
|-------|-------|-----------|-----------------|
| MIT Score | 0-100 | above 60 | On-target specificity (GC%, Pol III check, PAM strength) |
| CFD Score | 0-100 | above 60 | Cutting Frequency Determination (off-target risk) |
| Doench Score | 0-100 | above 50 | Position-weighted on-target activity |
| Lindel Score | 0-100 | above 60 | Frameshift probability after NHEJ repair |
| Moreno Score | 0-100 | above 50 | Alternative activity estimate |
| OOF Score | 0-100 | above 50 | Out-of-frame deletion probability |

---

## 12. MCP Server Tools

File: backend/.agents/mcp/bioinformatics_mcp_server.py

| Tool | Description | Cached? |
|------|-------------|---------|
| find_pam_sites | Scan both DNA strands for valid PAM sites using regex | No |
| fetch_gene_sequence | NCBI Entrez FASTA lookup by gene name | Yes: lru_cache maxsize 64 |
| encode_dna_sequence | Convert DNA string to integer array for PyTorch | No |
| calculate_gc_content | GC% with optimal range (40-70%) flag | No |
| check_poly_t | Detect Pol III termination signals (TTTT runs) | No |
| generate_grna_candidates | Full mini-pipeline: PAM scan + GC filter + ranking | No |

Note: fetch_gene_sequence is cached. Repeated queries for the same gene return instantly from memory without hitting NCBI servers.

---

## 13. v2 Performance Optimisations (Applied)

Applied 2026-08-26 with zero new dependencies. All committed to main branch.

| Number | Improvement | File Changed | Category |
|--------|-------------|-------------|---------|
| 1 | CORS locked to localhost origins only | main.py | Security |
| 2 | Structured logging with timestamps and per-node timing | main.py + langgraph_engine.py | Observability |
| 3 | In-memory rate limiter (10 req/60s per IP) | main.py | Reliability |
| 4 | Fixed async bug: step_repair_predictor now runs in background | main.py | Bug Fix |
| 5 | SSE streaming endpoint (replaces polling) | main.py | Performance |
| 6 | CSV export endpoint | main.py | Feature |
| 7 | Enriched health check (uptime, v3 count, quantization status) | main.py | Observability |
| 8 | INT8 dynamic quantization on v3 ensemble load | langgraph_engine.py | Performance |
| 9 | Parallel algorithmic scoring (ThreadPoolExecutor x3) | langgraph_engine.py | Performance |
| 10 | Batched v3 inference: 144 variants in 3 calls not 18 | langgraph_engine.py | Performance |
| 11 | Early exit when 0 PAM sites (Nodes 3-5 skipped) | langgraph_engine.py | Performance |
| 12 | Input validation at pipeline entry (min 23bp, >=80% valid) | langgraph_engine.py | Reliability |
| 13 | Per-model graceful error handling in ensemble load | langgraph_engine.py | Reliability |
| 14 | Lazy-load GeneViewer (dynamic import, saves ~200KB bundle)* | src/app/page.tsx | Frontend |
| 15 | useDeferredValue for sequence analytics (no keystroke jank)* | src/app/page.tsx | Frontend |

* Items 14 and 15 were applied to the old frontend before it was deleted. These patterns must be re-implemented in the new PWA build. See 06_frontend_plan.md Section 3.

---

## 14. Frontend Current State

### What Was Deleted (2026-08-26)

The original Next.js frontend was fully deleted as part of a planned PWA rebuild. Files removed:

```
src/app/globals.css
src/app/layout.tsx
src/app/page.tsx                           (23KB monolithic file, entire app in one page)
src/components/GeneViewer.tsx
src/components/GuideTable.tsx
src/components/PrimerModal.tsx
src/components/SequenceMap.tsx
src/components/ui/animated-hero.tsx
src/components/ui/button.tsx
src/components/ui/demo.tsx
src/components/ui/faq-chat-accordion.tsx   (AI chat assistant component, not being rebuilt)
src/components/ui/faq-demo.tsx
src/components/ui/footer-demo.tsx
src/components/ui/footer-section.tsx
src/components/ui/glowing-ai-chat-assistant.tsx
src/components/ui/glowing-ai-demo.tsx
src/components/ui/gradient-card-demo.tsx
src/components/ui/gradient-card.tsx
src/lib/api.ts
src/lib/utils.ts
```

Why deleted: The old frontend was a single-page monolith (23KB page.tsx), had no PWA support, no responsive design system, inconsistent component structure, and tight coupling between UI and data logic. A clean rebuild is more efficient than refactoring.

Note: The AI FAQ chat assistant (faq-chat-accordion.tsx, glowing-ai-chat-assistant.tsx) is NOT planned in the new PWA rebuild. It was demo content.

### What Is Being Built (New PWA)

Full blueprint is in docs/06_frontend_plan.md. Key decisions:

| Property | Decision |
|----------|---------|
| Type | Progressive Web App, installable on any device from browser |
| Theme | Biotech Dark: #060B18 navy + #00D4FF cyan + #00FF94 green |
| Routes | / landing, /app workspace, /docs viewer, /about |
| State | React built-in only: useState, useReducer — no Redux or Zustand |
| API layer | 8 typed functions in src/lib/api.ts |
| 3D viewer | Three.js, always lazy-loaded with next/dynamic |
| PWA | next-pwa, manifest.json, service worker, install banner |
| Mobile | Mobile-first, bottom nav on less than 768px, touch targets 44x44px min |
| Fonts | Inter (UI) + Fira Code (DNA sequences), self-hosted via @fontsource |
| Target | Lighthouse 90 or above on all 4 categories |
| Timeline | 7-week implementation plan — see Section 20 of 06_frontend_plan.md |

---

## 15. How We Compare to Existing Tools

| Feature | CRISPOR/CHOPCHOP | Benchling | Basic LLM | Our System |
|---------|-----------------|-----------|-----------|------------|
| End-to-end automation | Manual steps | Semi-manual | Chat-only | Fully autonomous pipeline |
| Off-target deep learning | MIT score only | MIT score only | Hallucinated | ROC-AUC 0.94 v3 ensemble |
| Repair outcome prediction | Needs InDelphi separately | Not integrated | None | Built-in CNN-BiGRU predictor |
| Literature integration | Manual PubMed | Manual | May hallucinate | NCBI API via LitAgent |
| Real-time streaming | None | None | None | SSE streaming pipeline |
| CSV export | Limited | Limited | None | 15-column structured CSV |
| Data privacy | Cloud upload | Cloud upload | Vendor servers | Local-first, localhost only |
| 3D visualization | None | Basic | None | Three.js double helix |
| Desktop app | Web only | Web only | Web only | Tauri v2 desktop app |
| PWA installable | No | No | No | PWA, any device, offline |
| Rate limiting and security | None | Auth required | None | CORS + rate limiter |
| Human-in-the-loop | None | None | None | Expert review escalation |
| Open source | Yes | No | No | Yes, MIT License |

---

## 16. Academic Foundation (Key Papers)

| Paper | Year | Journal | Relevance |
|-------|------|---------|-----------|
| Barrangou et al. CRISPR immunity | 2007 | Science | Biological foundation of CRISPR |
| Jinek et al. Cas9 + single gRNA | 2012 | Science | The original gene editing paper |
| Doench et al. Optimized sgRNA design | 2016 | Nature Biotechnology | Basis for Doench score algorithm |
| Chuai et al. DeepCRISPR | 2018 | Genome Biology | Blueprint for v3 off-target model |
| Shen et al. InDelphi | 2018 | Nature | Inspiration for RepairOutcomePredictor |
| Anzalone et al. Prime Editing | 2019 | Nature | Future expansion target |
| Jumper et al. AlphaFold | 2021 | Nature | Planned protein structure integration |
| CRISPR-GPT Preprint | 2024 | bioRxiv | Validates LangGraph + LLM agent approach |

---

## 17. Intellectual Property and Compliance

- Cas9 patents: Contested between Broad Institute and UC Berkeley. Commercial use requires licensing.
- Engineered nucleases: Covered by Editas Medicine and Intellia Therapeutics portfolios.
- Human germline editing: Illegal or restricted in most jurisdictions worldwide.
- Agricultural CRISPR: More permissive in many countries.
- This project: Academic and research use only. Not for clinical or diagnostic use.
- Planned Compliance Agent (roadmap): Will query jurisdiction-specific laws before generating gRNA designs for commercial or therapeutic applications.

---

## 18. Known Limitations

| Limitation | Details | Status |
|-----------|---------|--------|
| In-memory state | STATE_CHECKPOINT_DB is a Python dict, lost on server restart | Roadmap: Redis |
| Repair model checkpoint | repair_outcome_predictor may not find checkpoint on all machines | Known, gracefully handled |
| predict_batch signature | v3 batch call may use unsupported grna_list kwarg, needs verification | Needs check |
| No authentication | No user login, anyone on localhost can call all endpoints | Roadmap: JWT |
| No GPU auto-detection | Backend does not switch to CUDA if GPU available | Roadmap |
| Frontend not built yet | New PWA frontend being built (old one deleted 2026-08-26) | In progress |
| No test suite for main.py | Integration tests exist for models but not for new API endpoints | Roadmap |
| NCBI rate limits | Biopython NCBI calls may fail under high request volume | Handled gracefully |
| MCP server connection | If MCP server fails to start, LitAgent falls back gracefully | Handled |
| danRer11 zebrafish | Listed in old docs but never implemented in backend | Removed from spec |

---

## 19. Glossary of Terms

| Term | Simple Definition |
|------|------------------|
| CRISPR | Natural bacterial immune system repurposed as a gene editing tool |
| Cas9 | The molecular scissors protein that cuts DNA |
| gRNA guide RNA | A 20-letter molecule that guides Cas9 to the correct spot |
| PAM | A 2-3 letter DNA sequence (e.g. NGG) that Cas9 requires to bind |
| Protospacer | The 20-letter DNA target sequence that matches your gRNA |
| Off-target effect | When Cas9 accidentally cuts the wrong location in the genome |
| NHEJ | Fast, error-prone repair that creates indels, used for gene knockout |
| HDR | Precise repair using a template, used for gene correction |
| MMEJ | Predictable deletions based on microhomology near the cut site |
| Indel | Insertion or deletion of DNA letters, most common CRISPR outcome |
| Frameshift | An indel not divisible by 3, disrupts the protein-coding sequence |
| MIT Score | 0-100 on-target specificity score, higher is better |
| CFD Score | Cutting Frequency Determination, measures off-target risk |
| Doench Score | Position-weighted on-target activity prediction |
| Lindel Score | Predicts frameshift probability after NHEJ repair |
| Moreno Score | Alternative on-target activity estimate |
| OOF Score | Out-of-frame deletion probability |
| ROC-AUC | Model accuracy metric: 1.0 is perfect, 0.5 is random guessing |
| LangGraph | AI framework for building stateful multi-step agent workflows |
| PyTorch | Deep learning library used to build our prediction models |
| MCP | Model Context Protocol, standard for exposing tools to AI agents |
| FASTA | Simple text format for biological sequences |
| NCBI | National Center for Biotechnology Information, public gene database |
| SSE | Server-Sent Events, one-way real-time stream from server to browser |
| PWA | Progressive Web App, installable from browser on any device |
| INT8 | 8-bit integer quantization, reduces model memory and speeds up CPU inference |
| Tauri | Rust-based framework for wrapping web apps as native desktop apps |
| HITL | Human-in-the-Loop, safety net where a human reviews AI outputs |
| CORS | Cross-Origin Resource Sharing, browser security policy for API access |
