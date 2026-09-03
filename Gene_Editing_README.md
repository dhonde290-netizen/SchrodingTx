# SchrödingTx

SchrödingTx is a Multi-Agent CRISPR Workflow Orchestration Platform. It leverages a LangGraph agentic backend, local PyTorch prediction models, and a self-contained Bioinformatics Model Context Protocol (MCP) server for end-to-end gene editing workflows.

---

## 🚀 Setup & Installation (For Teammates)

### 1. Python Environment Setup
Navigate to the `backend` directory and run the helper dependency installation script:

```bash
cd backend
python install_deps.py
```
This script will:
- Detect your OS/architecture (including Snapdragon X Elite Windows ARM64 compatibility).
- Install the correct PyTorch package version.
- Install all remaining dependencies from `requirements.txt` (including `mcp`, `biopython`, `fastapi`, and `langgraph`).

### 2. Auto-Loading the Bioinformatics MCP Server
We have configured a workspace-level configuration. When you open this repository folder in **Antigravity IDE** or **Antigravity 2.0**:
- It will automatically read `.agents/mcp_config.json`.
- It will load the local bioinformatics MCP server from `.agents/mcp/bioinformatics_mcp_server.py`.
- You will see the `bioinformatics` tools directly in the chat panel (`@bioinformatics`).

This server runs sequence fetching, PAM site scanning, and GC metrics locally, preventing LLM safety filters from blocking standard biological queries.

---

## 🛠️ Running the Application

### 1. Train the On-Target Model (Synthetic Data Run)
To train the CRISPR Activity model and generate the model checkpoints:
```bash
cd backend
.venv/Scripts/python src/train.py
```
This generates the model weights at `backend/checkpoints/best_model.ckpt`.

### 2. Run the PyTorch Model Gateway
Start the FastAPI server serving the on-target activity model:
```bash
cd backend
.venv/Scripts/uvicorn src.serve.gateway:app --host 127.0.0.1 --port 8001
```
Verify it works by running:
```bash
.venv/Scripts/python test_gateway.py
```

### 3. Run the Frontend UI
Open a new terminal at the repository root:
```bash
npm install
npm run dev
```
Open `http://localhost:3000` to view the visual drag-and-drop workspace dashboard.
