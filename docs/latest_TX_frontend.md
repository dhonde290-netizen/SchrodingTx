# SchrodingTx - TX (CRISPR Design) Frontend Plan

## 1. Vision & Aesthetic
**Goal:** To optimize the CRISPR design process, reduce time-to-design, improve accuracy, and increase accessibility for everyday labs.
**Aesthetic:** Neat, clean, minimalistic, and highly user-friendly. We want to avoid the "bloated enterprise software" feel (like complex CAD tools) and aim for an intuitive, modern, web-app experience.
**Core Principles:**
- **Clarity over Density:** Unlike Benchling, which attempts to be a generalized ELN (Electronic Lab Notebook) and molecular biology suite, our TX interface is *laser-focused* strictly on CRISPR.
- **Actionable Data:** Use clear visual cues (e.g., traffic-light colors for safety/efficiency) rather than overwhelming users with raw metrics unless requested.
- **Guided Workflows:** Step-by-step progressive disclosure so researchers aren't presented with every possible option at once.

## 2. Integration with National Library of Medicine (NLM)
**Yes, we can absolutely use NLM for data.** 
The NLM (specifically through the National Center for Biotechnology Information - NCBI) is the gold standard for bioinformatics.
- **NCBI Entrez API / E-utilities:** We can use this to allow users to search for genes directly by name, locus, or NCBI ID without needing to manually paste sequences.
- **GenBank:** Fetch reference genomes and sequences.
- **BLAST / dbSNP:** Check sequences against known genetic variants and genomes to ensure sgRNA specificity and minimize off-target effects.

## 3. Core Workflows & Screens

### A. Dashboard / Home
- **Minimalist greeting.**
- **Quick Actions:** "Start New CRISPR Project", "Import Sequence".
- **Recent Projects:** A clean grid/list of recently worked-on designs.

### B. Step 1: Sequence & Target Input
- **Search Bar:** Direct integration with NLM/NCBI to type a gene name (e.g., "EGFR human") and auto-fetch the sequence.
- **Manual Input:** A clean text area to paste FASTA format or raw nucleotide sequences.
- **File Upload:** Drag-and-drop zone for `.fasta` or `.gb` files.

### C. Step 2: CRISPR System Configuration (Sidebar/Modal)
- **Nuclease Selection:** Dropdown for Cas9, Cas12a, Cas13, etc. (with predefined PAM sequences).
- **Application Type:** Knock-out, Knock-in, Base Editing, Prime Editing.
- *UI Note:* Keep this as a clean, simple configuration panel before running the heavy computation.

### D. Step 3: Analysis & sgRNA Selection (The Main Interface)
This is the heart of the app. It needs to be much cleaner than Sigma Merck's legacy tools and more focused than Benchling.
- **Split View Layout:**
  - **Top/Left (Visualization):** A minimalist linear sequence viewer. Highlight PAM sites and target regions.
  - **Bottom/Right (Data Table):** A ranked list of candidate sgRNAs.
- **sgRNA Ranking:** 
  - Rank by On-target efficiency and Off-target risk.
  - Use visual badges: 🟢 High Efficiency / Low Risk, 🟡 Medium, 🔴 High Off-target Risk.
- **Interactive Hover:** Hovering over an sgRNA in the list instantly highlights its binding site on the sequence viewer.

## 4. Advanced Features & AI Integration

### A. Digital Gene Editing Simulation (Testing Window)
We will include a dedicated sandbox to simulate the actual edit before ever stepping into the lab:
- **Predictive Outcomes:** Visualize the expected repair outcomes (e.g., NHEJ insertion/deletion profiles vs. HDR efficiency).
- **Solution Comparison:** A split-screen or toggle view to vary the parameters and instantly see the predicted results. For example: "What happens if I use Cas12a instead of Cas9?" or "How does changing the HDR template homology arm length affect efficiency?"
- **Visual Feedback:** Shows a graphical representation of the final edited sequence alongside confidence scores.

### B. Contextual AI Assistant
An integrated AI co-pilot designed to act as an expert bioinformatician looking over the user's shoulder:
- **Real-Time Alerts:** If the user selects a guide with high off-target potential, the AI flags it instantly with a clear explanation of *why* it's risky (e.g., "Warning: This sgRNA has a 1bp mismatch in the seed region matching an essential off-target gene").
- **Smart Suggestions:** "It looks like you are trying to achieve a frameshift knockout. The guide you selected is in Exon 8; we recommend this guide in Exon 2 for a higher likelihood of complete loss-of-function."
- **Conversational Troubleshooting:** A chat interface where users can ask questions like "Why did this guide get a low score?" or "What's the optimal promoter for my selected vector?"
- **Protocol Generation:** Once the digital design is finalized, the AI automatically drafts a customized lab protocol based on the selected nuclease and cell type.

### C. Construct / Primer Design & Export
- **1-Click Primers:** Auto-generate flanking primers for PCR validation and sequencing.
- **Seamless Export:** Export options to PDF, CSV (for ordering from synthesis companies like Twist or IDT), or standard GenBank format.

## 5. UI/UX Design System (CSS/Styling)
- **Typography:** Modern, legible sans-serif (e.g., Inter, Roboto, or system fonts).
- **Color Palette:**
  - **Backgrounds:** Off-white (`#F8FAFC` or `#F9FAFB`) for a clean lab feel.
  - **Primary Accents:** Clinical, trustworthy colors like deep Teal (`#0D9488`) or Blue (`#2563EB`).
  - **Semantic Colors:** Green for optimal scores, Red for warnings (off-targets).
- **Components:** Soft rounded corners, subtle shadows for elevation, and distinct boundaries between interactive elements and passive data.
- **Animations:** Subtle micro-interactions (e.g., smooth expanding rows for off-target details) to make the app feel responsive and "alive".

## 6. Summary of Competitive Advantage
By ignoring the complex, multi-purpose nature of Benchling and the dated, clunky interfaces of legacy providers (like Sigma Merck), we provide a **specialized, lightning-fast CRISPR workflow**. With the addition of **AI Assistance** and **Digital Editing Simulations**, the researcher brings an idea, gets real-time predictive feedback and NLM integration, and leaves with ranked, optimized sgRNAs and protocols in minutes, not hours.

---

## 7. Implementation & Component Architecture

### Live Code Mapping
- **Component Path:** [`temp_dx/src/pages/TherapeuticDashboard.tsx`](file:///d:/Engineering/SY/EDI/TX/SchrodingTx/temp_dx/src/pages/TherapeuticDashboard.tsx)
- **Navigation Integration:** [`temp_dx/src/components/layout/TopBar.tsx`](file:///d:/Engineering/SY/EDI/TX/SchrodingTx/temp_dx/src/components/layout/TopBar.tsx) (Route `/therapeutics` with `Dna` icon)
- **Diagnostic-to-Therapeutic Bridge:** [`temp_dx/src/pages/DiagnosticDashboard.tsx`](file:///d:/Engineering/SY/EDI/TX/SchrodingTx/temp_dx/src/pages/DiagnosticDashboard.tsx#L729-L737)

### Key Features Implemented:
1. **Interactive Linear Genomic & Double-Strand Cleavage Visualizer**:
   - Dual-track 5'→3' Sense and 3'→5' Antisense tracks with nucleotide color tags.
   - Dynamic coordinate ruler and Exon/Intron annotation bar.
   - Directional PAM site highlights (`NGG` on sense, `CCN` on antisense) and -3bp blunt cut cleavage axis marker.
   - Real-time hover synchronization across candidates.
2. **NCBI/NLM Auto-Ingestion**:
   - Presets for oncogenic targets: `KRAS (p.G12D)`, `EGFR (p.L858R)`, `TP53 (p.R175H)`.
   - RefSeq accession mapping and chromosome coordinates.
3. **Multi-Dimensional sgRNA Decision Matrix**:
   - 20bp sequence with Seed Region (1-10bp) emphasized.
   - Strand badge (`+ Sense` / `- Antisense`).
   - Thermodynamic Binding Energy ($\Delta G$ in kcal/mol) via Neural Surrogate / VQE.
   - Quantum Kernel Similarity progress bar ($0 \to 1.0$).
   - Off-target safety tier with seed mismatch counts.
   - Interactive **"🔬 Deep VQE Refine"** button with simulated Hamiltonian re-sorting.
4. **Digital Gene Editing Sandbox**:
   - In silico Wild-Type vs. Edited Sequence cleavage diff.
   - Predicted repair distribution breakdown (NHEJ %, HDR %, MMEJ %).
   - Delivery vehicle compatibility check (AAV &lt;4.7kb limit, LNP, RNP).
5. **Contextual Bioinformatician Co-Pilot**:
   - Proactive Poly-T transcription termination warnings (`TTTT` U6 check).
   - GC content and secondary structure alerts.
   - Knockout exon targeting advisory.
   - 1-Click flanking PCR validation primer generator ($T_m \approx 60^\circ\text{C}$).
6. **Synthesis-Ready Lab Exports**:
   - 1-Click CSV export formatted for **IDT / Synthego / Twist** including 5' BsmBI/BbsI sticky end cloning adapters.
   - 1-Click FASTA sequence copying.

