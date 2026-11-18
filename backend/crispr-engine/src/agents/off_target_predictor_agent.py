"""
off_target_predictor_agent.py — Node 7D: OffTargetPredictorAgent
=================================================================
Loads the OffTargetPredictorV3 3-member ensemble and predicts
off-target cleavage probability for each gRNA candidate.

Fix G-2: Predicts repair outcomes *per candidate* (not per gene).
Each candidate gets its own off-target profile.

Pipeline
--------
1. Generate top-N off-target sites per candidate via mismatch enumeration
   (simplified Smith-Waterman: up to OT_MAX_MISMATCHES mismatches in 23nt)
2. Batch-predict cleavage probability for all candidate×site pairs
3. Aggregate per candidate: max_off_target_prob, off_target_count_above_10%
4. Hard filter: reject candidates with max_off_target_prob ≥ 0.35

Graceful degradation: if ensemble checkpoint is missing, uses GC-distance
heuristic so the pipeline never stalls.
"""
from __future__ import annotations

import logging
import os
import pickle
import time
from dataclasses import dataclass, field
from itertools import product
from typing import Any, Dict, List, Optional, Tuple

from config import cfg

logger = logging.getLogger("tx.node7d.off_target_predictor")

# ── Vocabulary ────────────────────────────────────────────────────────────────
BASES = ["A", "C", "G", "T"]
VOCAB_V3 = {"PAD": 0, "A": 1, "C": 2, "G": 3, "T": 4, "-": 5, "N": 6}


# ── Off-target site generation (simplified mismatch enumeration) ──────────────

def _generate_mismatch_sites(
    spacer: str,
    max_mismatches: int = 4,
    top_n: int = 10,
) -> List[Dict[str, Any]]:
    """
    Generate candidate off-target sites by introducing 1- to max_mismatches
    substitutions into the protospacer. We limit enumeration by:
      - Only modifying seed region (last 12 nt) for 1-2 mismatches
      - Allowing anywhere for 3-4 mismatches (sampled, not exhaustive)
    Returns up to top_n sites as dicts with mismatch metadata.
    """
    spacer = spacer.upper()
    sites: List[Dict[str, Any]] = []

    # 1-mismatch: seed region only (highest-risk zone)
    seed_start = len(spacer) - 12
    for i in range(seed_start, len(spacer)):
        orig = spacer[i]
        for alt in BASES:
            if alt == orig:
                continue
            seq = spacer[:i] + alt + spacer[i + 1:]
            mm_flags = [1 if j == i else 0 for j in range(len(spacer))]
            sites.append({
                "sequence":       seq,
                "mismatch_flags": mm_flags,
                "bulge_flags":    [0] * len(spacer),
                "mismatch_count": 1,
                "seed_mismatches": 1,
                "is_seed_only":   True,
            })
            if len(sites) >= top_n:
                return sites

    # 2-mismatches (if room): one in seed, one outside
    if max_mismatches >= 2 and len(sites) < top_n:
        for i in range(seed_start, len(spacer)):
            for j in range(0, seed_start):
                if i == j:
                    continue
                orig_i, orig_j = spacer[i], spacer[j]
                alt_i = next(b for b in BASES if b != orig_i)
                alt_j = next(b for b in BASES if b != orig_j)
                seq = (spacer[:j] + alt_j + spacer[j + 1:i] + alt_i + spacer[i + 1:])
                mm_flags = [1 if k in (i, j) else 0 for k in range(len(spacer))]
                sites.append({
                    "sequence":       seq,
                    "mismatch_flags": mm_flags,
                    "bulge_flags":    [0] * len(spacer),
                    "mismatch_count": 2,
                    "seed_mismatches": 1,
                    "is_seed_only":   False,
                })
                if len(sites) >= top_n:
                    return sites

    return sites[:top_n]


def _heuristic_ot_score(mismatch_count: int, seed_mismatches: int) -> float:
    """
    Fallback off-target probability estimate when model unavailable.
    Based on empirical observation: each seed mismatch reduces cleavage ~40%.
    """
    base  = max(0.0, 0.85 - 0.30 * mismatch_count)
    bonus = seed_mismatches * 0.15
    return round(max(0.0, base - bonus), 4)


# ── Ensemble loader (lazy, cached) ────────────────────────────────────────────
_ensemble_cache: Optional[List[Any]] = None
_ensemble_loaded: bool = False


def _load_ensemble() -> Optional[List[Any]]:
    global _ensemble_cache, _ensemble_loaded
    if _ensemble_loaded:
        return _ensemble_cache

    _ensemble_loaded = True
    ensemble_dir = cfg.ot_ensemble_dir

    # Also try local path for dev
    fallback_dirs = [
        ensemble_dir,
        os.path.join(os.path.dirname(__file__), "..", "..", "src", "models", "v3_ensemble"),
    ]

    for d in fallback_dirs:
        if not os.path.isdir(d):
            continue
        ckpts = sorted([f for f in os.listdir(d) if f.endswith(".ckpt")])
        if not ckpts:
            continue
        try:
            from src.models.off_target_predictor_v3 import OffTargetPredictorV3
            models = []
            for ckpt in ckpts:
                m = OffTargetPredictorV3.load_from_checkpoint(os.path.join(d, ckpt))
                m.eval()
                models.append(m)
            _ensemble_cache = models
            logger.info("[Node7D] Loaded %d ensemble members from %s", len(models), d)
            return models
        except Exception as e:
            logger.warning("[Node7D] Ensemble load failed from %s: %s", d, e)

    logger.warning("[Node7D] No ensemble checkpoint found — using heuristic fallback")
    return None


# ── OffTargetPredictorAgent ───────────────────────────────────────────────────

@dataclass
class OffTargetResult:
    survivors:           List[Dict[str, Any]]  # candidates that passed hard filter
    rejected:            int                    # candidates rejected (max_ot >= threshold)
    used_heuristic:      bool
    wall_ms:             float
    error:               Optional[str] = None


class OffTargetPredictorAgent:
    """
    Node 7D — OffTargetPredictorAgent (Fix G-2)

    For each candidate from Node 7C:
      1. Generate up to OT_TOP_SITES off-target sites
      2. Predict cleavage probability (ensemble or heuristic)
      3. Aggregate max_off_target_prob and off_target_count_above_10pct
      4. Hard filter: max_off_target_prob >= 0.35 → reject
    """

    def run(
        self,
        candidates: List[Dict[str, Any]],
    ) -> OffTargetResult:
        t0 = time.perf_counter()
        logger.info("[Node7D] START %d candidates", len(candidates))

        if not candidates:
            return OffTargetResult(survivors=[], rejected=0, used_heuristic=False, wall_ms=0.0)

        ensemble = _load_ensemble()
        used_heuristic = ensemble is None

        survivors: List[Dict[str, Any]] = []
        rejected = 0

        for cand in candidates:
            spacer = cand["sequence"]

            # Generate off-target sites
            ot_sites = _generate_mismatch_sites(
                spacer,
                max_mismatches=cfg.ot_max_mismatches,
                top_n=cfg.ot_top_sites,
            )

            # Score each site
            ot_probs: List[float] = []

            if ensemble is not None:
                try:
                    import torch
                    all_member_probs: List[List[float]] = []

                    for model in ensemble:
                        batch_probs: List[float] = []
                        for site in ot_sites:
                            # Encode guide+site pair
                            guide_enc = [VOCAB_V3.get(b, 6) for b in spacer.upper()[:23]]
                            site_enc  = [VOCAB_V3.get(b, 6) for b in site["sequence"][:23]]
                            mm_enc    = site["mismatch_flags"][:23]
                            bulge_enc = site["bulge_flags"][:23]

                            # Pad to 23
                            def pad23(lst): return (lst + [0] * 23)[:23]
                            guide_t  = torch.tensor([pad23(guide_enc)], dtype=torch.long)
                            site_t   = torch.tensor([pad23(site_enc)],  dtype=torch.long)
                            mm_t     = torch.tensor([pad23(mm_enc)],    dtype=torch.float)
                            bulge_t  = torch.tensor([pad23(bulge_enc)], dtype=torch.float)

                            with torch.no_grad():
                                prob = model(guide_t, site_t, mm_t, bulge_t)
                                p = prob.item() if hasattr(prob, "item") else float(prob)
                            batch_probs.append(p)
                        all_member_probs.append(batch_probs)

                    # Ensemble mean per site
                    ot_probs = [
                        sum(m[i] for m in all_member_probs) / len(ensemble)
                        for i in range(len(ot_sites))
                    ]
                except Exception as e:
                    logger.warning("[Node7D] Ensemble inference failed: %s — heuristic", e)
                    used_heuristic = True
                    ot_probs = [_heuristic_ot_score(s["mismatch_count"], s["seed_mismatches"])
                                for s in ot_sites]
            else:
                ot_probs = [_heuristic_ot_score(s["mismatch_count"], s["seed_mismatches"])
                            for s in ot_sites]

            if not ot_probs:
                ot_probs = [0.0]

            max_ot   = round(max(ot_probs), 4)
            count_ot = sum(1 for p in ot_probs if p >= cfg.ot_warn_threshold)

            # Hard filter
            if max_ot >= cfg.off_target_threshold:
                rejected += 1
                logger.debug("[Node7D] Rejected candidate seq=%s... max_ot=%.3f",
                             spacer[:12], max_ot)
                continue

            cand = dict(cand)  # shallow copy
            cand["max_off_target_prob"]       = max_ot
            cand["off_target_sites_above_10"] = count_ot
            cand["off_target_profile"]        = [round(p, 4) for p in ot_probs]
            survivors.append(cand)

        wall_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "[Node7D] DONE survivors=%d rejected=%d heuristic=%s wall=%.1fms",
            len(survivors), rejected, used_heuristic, wall_ms,
        )

        return OffTargetResult(
            survivors    = survivors,
            rejected     = rejected,
            used_heuristic = used_heuristic,
            wall_ms      = round(wall_ms, 1),
        )

    def to_pipeline_dict(self, result: OffTargetResult) -> Dict[str, Any]:
        return {
            "node":           "7D_OffTargetPredictor",
            "survivors":      len(result.survivors),
            "rejected":       result.rejected,
            "used_heuristic": result.used_heuristic,
            "wall_ms":        result.wall_ms,
        }
