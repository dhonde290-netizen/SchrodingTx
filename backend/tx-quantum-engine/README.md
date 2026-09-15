# tx-quantum-engine (Container B — Python 3.11 + PennyLane + FastAPI)
**Port:** `:8009` (internal) | **Status:** 🔨 To build

## What goes here
| File | Description |
|------|-------------|
| `Dockerfile` | `python:3.11-slim`, PennyLane-Lightning, non-root |
| `requirements.txt` | pennylane, pennylane-lightning, torch, fastapi, uvicorn, pydantic[v2] |
| `main.py` | FastAPI entry — `/api/tx-quantum/score-grna`, `/api/tx-quantum/repair-predict`, `/health` |
| `config.py` | Env-var config via pydantic-settings |
| `schemas.py` | Pydantic v2 request/response models |
| `src/quantum/grna_encoder.py` | Node QA: 4-qubit angle encoding of 20nt gRNA |
| `src/quantum/quantum_ot_classifier.py` | Node QB: VQC binary off-target classifier |
| `src/quantum/quantum_repair_predictor.py` | Node QC: 6-qubit Hybrid QNN repair predictor |
| `src/quantum/tx_confidence.py` | Node QD: Cq_tx = Πj(1+<Zj>²)/2 confidence scorer |
