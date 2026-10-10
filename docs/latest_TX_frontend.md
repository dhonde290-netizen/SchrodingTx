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
