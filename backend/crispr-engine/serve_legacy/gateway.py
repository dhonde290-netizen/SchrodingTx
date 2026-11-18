"""
gateway.py — CRISPR Model Inference Gateway (FastAPI)
------------------------------------------------------
Serves the trained CRISPRActivityModel via HTTP.
Loads from checkpoints/best_model.ckpt if it exists,
otherwise runs with random weights (useful for testing the API shape).

Usage:
    .venv/Scripts/uvicorn serve_legacy.gateway:app --host 0.0.0.0 --port 8002 --reload

Endpoints:
    POST /predict/activity   — On-target cleavage efficiency (0.0 to 1.0)
    GET  /health             — Health check
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import torch
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from src.models.crispr_activity_model import CRISPRActivityModel
from src.data.dna_dataset import DNADataset

app = FastAPI(
    title="CRISPR Activity Model Gateway",
    description="Predicts on-target cleavage efficiency for guide RNA sequences (0.0 to 1.0).",
    version="0.2.0"
)

# ──────────────────────────────────────────────
# CORS — allow the frontend dev server and any deployed origin
# ──────────────────────────────────────────────

_ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:5173,http://localhost:4173,http://localhost:8080"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _ALLOWED_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
# Model Loading (at startup)
# ──────────────────────────────────────────────

CHECKPOINT_PATH = os.path.join(
    os.path.dirname(__file__), '..', '..', 'checkpoints', 'best_model.ckpt'
)

print("=" * 50)
if os.path.exists(CHECKPOINT_PATH):
    print(f"  Loading trained weights from:\n  {CHECKPOINT_PATH}")
    model = CRISPRActivityModel.load_from_checkpoint(CHECKPOINT_PATH)
    print("  Model loaded from checkpoint.")
else:
    print("  WARNING: No checkpoint found. Using random weights.")
    print("  Run `python src/train.py` first to train the model.")
    model = CRISPRActivityModel()

model.eval()
print("=" * 50)

# Helper for encoding sequences
dataset_helper = DNADataset(sequences=[], max_len=23)


# ──────────────────────────────────────────────
# Request / Response Schemas
# ──────────────────────────────────────────────

class ActivityRequest(BaseModel):
    sequences: List[str]

class ActivityResponse(BaseModel):
    scores: List[float]
    model_status: str


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@app.get("/health")
def health_check():
    checkpoint_loaded = os.path.exists(CHECKPOINT_PATH)
    return {
        "status": "ok",
        "checkpoint_loaded": checkpoint_loaded,
        "model": "CRISPRActivityModel v0.2"
    }


@app.post("/predict/activity", response_model=ActivityResponse)
async def predict_activity(request: ActivityRequest):
    """
    Predict on-target cleavage efficiency for a batch of guide RNA sequences.

    Input: list of 23bp DNA strings (20bp guide + 3bp PAM), e.g. "ATCGATCGATCGATCGATCGNGG"
    Output: list of floats [0.0, 1.0] — higher = more likely to cleave
    """
    if not request.sequences:
        raise HTTPException(status_code=400, detail="No sequences provided.")

    for seq in request.sequences:
        if len(seq) < 20:
            raise HTTPException(
                status_code=422,
                detail=f"Sequence too short: '{seq}'. Minimum 20bp required."
            )

    print(f"[Gateway] Received batch of {len(request.sequences)} sequences")

    # Encode all sequences
    encoded = [dataset_helper._encode_sequence(seq) for seq in request.sequences]
    batch_tensor = torch.tensor(encoded, dtype=torch.long)

    # Inference
    with torch.no_grad():
        predictions = model(batch_tensor)

    scores = [round(float(s), 4) for s in predictions.tolist()]
    status = "trained_weights" if os.path.exists(CHECKPOINT_PATH) else "random_weights"

    print(f"[Gateway] Scores: {scores}")
    return ActivityResponse(scores=scores, model_status=status)


# ──────────────────────────────────────────────
# Run directly (dev mode)
# ──────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
