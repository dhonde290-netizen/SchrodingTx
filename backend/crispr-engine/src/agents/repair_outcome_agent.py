"""
repair_outcome_agent.py — Node 7E: RepairOutcomeAgent
=====================================================
Loads RepairOutcomePredictor and predicts the DNA repair pathway
probabilities for each surviving gRNA candidate.

Outputs per candidate
---------------------
  nhej_prob         : Non-Homologous End Joining (fast, error-prone → INDELs)
  hdr_prob          : Homology-Directed Repair (precise, needs donor template)
  mmej_prob         : Micro-Homology-Mediated End Joining (predictable deletions)
  other_prob        : Other repair outcomes
  frameshift_prob   : P(INDEL causes frameshift) — key for KO experiments
  deletion_size_est : Expected deletion size in bp
  preferred_pathway : HDR | NHEJ | MMEJ (based on delivery_mode context)

Delivery-mode annotation
------------------------
  LNP              → HDR preferred (lipid nanoparticles co-deliver donor template)
  AAV              → HDR preferred (AAV carries homology template)
  RNP              → NHEJ preferred (ribonucleoprotein, no template)
  electroporation  → NHEJ/KO preferred (fast, high-efficiency KO)

Graceful degradation: if checkpoint absent, heuristic estimation from
sequence features (GC, micro-homology length).
"""
from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from config import cfg

logger = logging.getLogger("tx.node7e.repair_outcome")

SEQ_LEN = 60   # 20bp upstream + 3bp PAM + 37bp downstream
BASES = {"A": 0, "C": 1, "G": 2, "T": 3}

DELIVERY_PATHWAY_MAP = {
    "LNP":           "HDR",
    "AAV":           "HDR",
    "RNP":           "NHEJ",
    "electroporation": "NHEJ",
}


# ── Heuristic repair outcome ──────────────────────────────────────────────────

def _micro_homology_length(spacer: str) -> int:
    """
    Estimate micro-homology at cut site (position -3 from PAM).
    Checks for repeated k-mers flanking the cut.
    """
    if len(spacer) < 10:
        return 0
    cut_site = spacer[-3:]
    upstream  = spacer[:-3]
    for k in range(4, 1, -1):
        if len(upstream) >= k and upstream[-k:] == cut_site[-k:]:
            return k
    return 0


def _heuristic_repair(spacer: str) -> Dict[str, float]:
    """
    Heuristic repair outcome when model is unavailable.
    Based on: GC content, poly-T context, micro-homology.
    """
    gc   = (spacer.count("G") + spacer.count("C")) / max(len(spacer), 1)
    mh   = _micro_homology_length(spacer)
    poly_t = "TTTT" in spacer.upper()

    hdr_prob  = round(min(0.70, gc * 0.60), 3)
    mmej_prob = round(min(0.35, mh * 0.08), 3)
    nhej_prob = round(max(0.10, 1.0 - hdr_prob - mmej_prob), 3)
    other_prob = round(max(0.0, 1.0 - nhej_prob - hdr_prob - mmej_prob), 3)

    frameshift = round(0.5 + (0.1 if poly_t else 0.0), 3)
    del_size   = round(1.5 + mh * 2.0, 1)

    return {
        "nhej_prob":        nhej_prob,
        "hdr_prob":         hdr_prob,
        "mmej_prob":        mmej_prob,
        "other_prob":       other_prob,
        "frameshift_prob":  frameshift,
        "deletion_size_est": del_size,
    }


# ── Model loader (lazy, cached) ───────────────────────────────────────────────
_repair_model_cache: Optional[Any] = None
_repair_model_loaded: bool = False


def _load_repair_model() -> Optional[Any]:
    global _repair_model_cache, _repair_model_loaded
    if _repair_model_loaded:
        return _repair_model_cache

    _repair_model_loaded = True
    fallback_paths = [
        cfg.repair_ckpt,
        os.path.join(os.path.dirname(__file__), "..", "..", "checkpoints", "repair_outcome_best.ckpt"),
        os.path.join(os.path.dirname(__file__), "..", "..", "checkpoints", "repair_outcome.ckpt"),
    ]

    for path in fallback_paths:
        if os.path.exists(path):
            try:
                from src.models.repair_outcome_predictor import RepairOutcomePredictor
                model = RepairOutcomePredictor.load_from_checkpoint(path)
                model.eval()
                _repair_model_cache = model
                logger.info("[Node7E] RepairOutcomePredictor loaded from %s", path)
                return model
            except Exception as e:
                logger.warning("[Node7E] Failed to load repair checkpoint %s: %s", path, e)

    logger.warning("[Node7E] No repair checkpoint found — using heuristic fallback")
    return None


def _preferred_pathway(outcomes: Dict[str, float], delivery_mode: str) -> str:
    """
    Determine preferred repair pathway given delivery context.
    Uses delivery_mode preference first; falls back to max-probability pathway.
    """
    preferred = DELIVERY_PATHWAY_MAP.get(delivery_mode, "")
    if preferred:
        return preferred
    # Fallback: highest probability pathway
    pathway_probs = {
        "HDR":  outcomes["hdr_prob"],
        "NHEJ": outcomes["nhej_prob"],
        "MMEJ": outcomes["mmej_prob"],
    }
    return max(pathway_probs, key=pathway_probs.get)


# ── RepairOutcomeAgent ────────────────────────────────────────────────────────

@dataclass
class RepairOutcomeResult:
    annotated:       List[Dict[str, Any]]
    used_heuristic:  bool
    wall_ms:         float
    error:           Optional[str] = None


class RepairOutcomeAgent:
    """
    Node 7E — RepairOutcomeAgent

    For each surviving candidate (post Node 7D filter):
    1. Constructs a 60bp cut-site context window from the protospacer
    2. Runs RepairOutcomePredictor (or heuristic fallback)
    3. Annotates preferred_pathway based on delivery_mode
    4. Returns candidates with full repair metadata attached
    """

    def run(
        self,
        candidates: List[Dict[str, Any]],
        delivery_mode: str = "LNP",
    ) -> RepairOutcomeResult:
        t0 = time.perf_counter()
        logger.info("[Node7E] START %d candidates delivery_mode=%s",
                    len(candidates), delivery_mode)

        if not candidates:
            return RepairOutcomeResult(annotated=[], used_heuristic=False, wall_ms=0.0)

        model = _load_repair_model()
        used_heuristic = model is None

        annotated: List[Dict[str, Any]] = []

        for cand in candidates:
            spacer = cand["sequence"]

            if model is not None:
                try:
                    import torch
                    from src.models.repair_outcome_predictor import (
                        encode_cut_site,
                        compute_cut_site_scalars,
                    )
                    # Build 60bp context: pad spacer to 60bp
                    ctx = spacer.ljust(SEQ_LEN, "N")[:SEQ_LEN]
                    seq_tensor    = encode_cut_site(ctx).unsqueeze(0)      # [1, 60, 4]
                    scalar_tensor = compute_cut_site_scalars(ctx).unsqueeze(0)  # [1, 6]
                    with torch.no_grad():
                        out = model(seq_tensor, scalar_tensor)

                    # Model returns (pathway_probs [B,4], frameshift_prob [B], deletion_size [B])
                    if isinstance(out, tuple) and len(out) == 3:
                        pathway_probs, frameshift, del_size = out
                        pp = pathway_probs[0].tolist()
                        outcomes = {
                            "nhej_prob":         round(pp[0], 3),
                            "hdr_prob":          round(pp[1], 3),
                            "mmej_prob":         round(pp[2], 3),
                            "other_prob":        round(pp[3], 3),
                            "frameshift_prob":   round(frameshift[0].item(), 3),
                            "deletion_size_est": round(del_size[0].item(), 1),
                        }
                    else:
                        raise ValueError(f"Unexpected output shape: {type(out)}")

                except Exception as e:
                    logger.warning("[Node7E] Model inference failed: %s — heuristic", e)
                    used_heuristic = True
                    outcomes = _heuristic_repair(spacer)
            else:
                outcomes = _heuristic_repair(spacer)

            outcomes["preferred_pathway"] = _preferred_pathway(outcomes, delivery_mode)

            cand = dict(cand)
            cand["repair_outcomes"] = outcomes
            annotated.append(cand)

        wall_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "[Node7E] DONE annotated=%d heuristic=%s wall=%.1fms",
            len(annotated), used_heuristic, wall_ms,
        )

        return RepairOutcomeResult(
            annotated      = annotated,
            used_heuristic = used_heuristic,
            wall_ms        = round(wall_ms, 1),
        )

    def to_pipeline_dict(self, result: RepairOutcomeResult) -> Dict[str, Any]:
        return {
            "node":           "7E_RepairOutcome",
            "annotated":      len(result.annotated),
            "used_heuristic": result.used_heuristic,
            "wall_ms":        result.wall_ms,
        }
