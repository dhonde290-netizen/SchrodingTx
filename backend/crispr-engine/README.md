# crispr-engine (Container A — Python 3.11 + PyTorch + FastAPI)
**Port:** `:8002` (internal) | **Status:** ✅ Built (source at `backend/crispr-engine/`)

The canonical compiled container lives at `backend/crispr-engine/` to preserve
docker-compose build context. This folder holds the **SchrodingTx source layer**:
shared models, training scripts, benchmark data, and middleware.

## Contents
| Folder | Description |
|--------|-------------|
| `models/` | `off_target_predictor_v3.py`, `repair_outcome_predictor.py`, v3_ensemble checkpoints |
| `middleware/` | `file_parser.py` — FASTA/GenBank/VCF/SBOL parsing |
| `mcp/` | `bioinformatics_mcp_server.py` (also served from `.agents/mcp/`) |
| `data/` | Training & benchmark datasets (elevation, siteseq, published benchmarks) |
| `training_scripts/` | `train_off_target_v3.py`, `train_repair_outcome.py`, etc. |
| `checkpoints_root/` | Trained weights from SchrodingTx original runs |
| `agents_legacy/` | Older `pam_scanner.py` (superseded by `backend/crispr-engine/src/agents/`) |
| `serve_legacy/` | Older `gateway.py` (superseded by `backend/langgraph_qml.py`) |
