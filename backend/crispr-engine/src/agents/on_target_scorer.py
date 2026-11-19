"""
on_target_scorer.py — Node 7C: OnTargetScoringAgent
=====================================================
Loads CRISPRActivityModel and batch-scores all gRNA candidates.
Applies the ≥60% efficiency gate (Fix G-9).

Model: CNN → Transformer → Sigmoid regression
Input: 23 nt sequence (20 nt guide + 3 nt PAM), encoded as integer indices
Output: cleavage probability [0, 1]

Graceful degradation: if model checkpoint is absent, scores all candidates
with a heuristic GC-based estimate so the pipeline never stalls.
"""
from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from config import cfg
from src.agents.grna_designer import GRNACandidate

logger = logging.getLogger("tx.node7c.on_target_scorer")

# ── Vocabulary (matches CRISPRActivityModel + DNADataset) ────────────────────
VOCAB: Dict[str, int] = {"N": 0, "A": 1, "C": 2, "G": 3, "T": 4}
SEQ_LEN = 23   # 20 nt guide + 3 nt PAM


def _encode_sequence(seq: str) -> List[int]:
    """Encode a nucleotide string to integer indices (vocab size 5)."""
    seq = seq.upper().ljust(SEQ_LEN, "N")[:SEQ_LEN]
    return [VOCAB.get(b, 0) for b in seq]


def _heuristic_score(candidate: GRNACandidate) -> float:
    """
    Fallback scoring when the model checkpoint is unavailable.
    Based on GC content + seed score (rough approximation of efficiency).
    """
    gc = candidate.gc_pct
    gc_sc = 1.0 - abs(gc - 0.55) * 1.5
    gc_sc = max(0.0, min(1.0, gc_sc))
    return round(0.6 * candidate.seed_score + 0.4 * gc_sc, 4)


# ── Model loader (lazy, cached) ───────────────────────────────────────────────
_model_cache: Optional[Any] = None
_model_loaded: bool = False


def _load_model() -> Optional[Any]:
    """
    Lazy-load CRISPRActivityModel from checkpoint.
    Returns None if unavailable (triggers heuristic fallback).
    """
    global _model_cache, _model_loaded
    if _model_loaded:
        return _model_cache

    _model_loaded = True
    ckpt = cfg.activity_ckpt

    # Try the volume path first, then fall back to local checkpoints/
    fallbacks = [
        ckpt,
        os.path.join(os.path.dirname(__file__), "..", "..", "checkpoints", "best_model.ckpt"),
        os.path.join(os.path.dirname(__file__), "..", "..", "checkpoints", "crispr_activity.ckpt"),
    ]

    for path in fallbacks:
        if os.path.exists(path):
            try:
                from src.models.crispr_activity_model import CRISPRActivityModel
                model = CRISPRActivityModel.load_from_checkpoint(path)
                model.eval()
                _model_cache = model
                logger.info("[Node7C] CRISPRActivityModel loaded from %s", path)
                return model
            except Exception as e:
                logger.warning("[Node7C] Failed to load checkpoint %s: %s", path, e)

    logger.warning("[Node7C] No checkpoint found — using heuristic fallback scoring")
    return None


# ── OnTargetScoringAgent ──────────────────────────────────────────────────────

@dataclass
class OnTargetScoringResult:
    scored:           List[Dict[str, Any]]   # candidate dicts + on_target_eff field
    passed_gate:      List[Dict[str, Any]]   # filtered to >= efficiency_gate
    failed_gate:      int
    used_heuristic:   bool
    efficiency_warning: Optional[str]
    wall_ms:          float
    error:            Optional[str] = None


class OnTargetScoringAgent:
    """
    Node 7C — OnTargetScoringAgent

    1. Encodes each 23 nt sequence (guide + PAM)
    2. Batch-infers cleavage probability via CRISPRActivityModel
    3. Applies ≥60% efficiency gate (Fix G-9)
    4. Returns survivors with on_target_eff attached
    """

    def run(
        self,
        candidates: List[GRNACandidate],
    ) -> OnTargetScoringResult:
        t0 = time.perf_counter()
        logger.info("[Node7C] START scoring %d candidates", len(candidates))

        if not candidates:
            return OnTargetScoringResult(
                scored=[], passed_gate=[], failed_gate=0,
                used_heuristic=False, efficiency_warning=None,
                wall_ms=0.0,
            )

        model = _load_model()
        used_heuristic = model is None

        scored: List[Tuple[GRNACandidate, float]] = []

        if model is not None:
            # ── Batch model inference ─────────────────────────────────────────
            try:
                import torch
                encoded = [_encode_sequence(c.sequence + c.pam) for c in candidates]
                batch   = torch.tensor(encoded, dtype=torch.long)
                with torch.no_grad():
                    probs = model(batch).tolist()
                if isinstance(probs, float):
                    probs = [probs]
                scored = [(c, round(p, 4)) for c, p in zip(candidates, probs)]
            except Exception as e:
                logger.warning("[Node7C] Model inference failed: %s — using heuristic", e)
                used_heuristic = True
                scored = [(c, _heuristic_score(c)) for c in candidates]
        else:
            scored = [(c, _heuristic_score(c)) for c in candidates]

        # ── Build output dicts + apply efficiency gate ────────────────────────
        all_scored:    List[Dict[str, Any]] = []
        passed_gate:   List[Dict[str, Any]] = []
        failed_gate    = 0

        for cand, eff in scored:
            d = cand.to_dict()
            d["on_target_eff"] = eff
            all_scored.append(d)
            if eff >= cfg.efficiency_gate:
                passed_gate.append(d)
            else:
                failed_gate += 1

        # ── Efficiency warning if fewer than 3 survive gate ───────────────────
        warning: Optional[str] = None
        if len(passed_gate) < 3:
            warning = (
                f"Only {len(passed_gate)} guide(s) passed the "
                f"≥{cfg.efficiency_gate*100:.0f}% efficiency gate "
                f"(Fix G-9). Consider relaxing gate or using a different PAM type."
            )
            logger.warning("[Node7C] %s", warning)

        wall_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "[Node7C] DONE scored=%d gate_pass=%d gate_fail=%d heuristic=%s wall=%.1fms",
            len(all_scored), len(passed_gate), failed_gate, used_heuristic, wall_ms,
        )

        return OnTargetScoringResult(
            scored            = all_scored,
            passed_gate       = passed_gate,
            failed_gate       = failed_gate,
            used_heuristic    = used_heuristic,
            efficiency_warning = warning,
            wall_ms           = round(wall_ms, 1),
        )

    def to_pipeline_dict(self, result: OnTargetScoringResult) -> Dict[str, Any]:
        return {
            "node":               "7C_OnTargetScoring",
            "candidates_scored":  len(result.scored),
            "candidates_passed":  len(result.passed_gate),
            "failed_gate":        result.failed_gate,
            "used_heuristic":     result.used_heuristic,
            "efficiency_warning": result.efficiency_warning,
            "wall_ms":            result.wall_ms,
        }
