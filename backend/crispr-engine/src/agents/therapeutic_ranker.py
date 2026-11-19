"""
therapeutic_ranker.py — Node 7F: TherapeuticRankerAgent
========================================================
Final ranking node. Takes the fully-annotated candidate list (post 7E)
and produces the top-N therapeutic guides sorted by composite_score.

Composite score formula
-----------------------
  composite = 0.40 × on_target_eff
            + 0.35 × (1 − max_off_target_prob)
            + 0.25 × repair_suitability

  repair_suitability:
    = hdr_prob    if preferred_pathway == "HDR"
    = nhej_prob   if preferred_pathway == "NHEJ"  (KO experiment)
    = mmej_prob   if preferred_pathway == "MMEJ"
    (uses the preferred pathway's own probability, so the score rewards
     candidates that are GOOD at the target repair mode)

Output: top cfg.max_guides (default 5) TherapeuticGuide-compatible dicts,
        ranked 1…N by composite_score descending.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from config import cfg

logger = logging.getLogger("tx.node7f.ranker")


def _repair_suitability(repair_outcomes: Dict[str, Any]) -> float:
    """
    Extract the suitability score for the preferred repair pathway.
    """
    preferred = repair_outcomes.get("preferred_pathway", "NHEJ")
    if preferred == "HDR":
        return repair_outcomes.get("hdr_prob", 0.3)
    elif preferred == "MMEJ":
        return repair_outcomes.get("mmej_prob", 0.2)
    else:  # NHEJ / KO
        return repair_outcomes.get("nhej_prob", 0.5)


def _composite_score(cand: Dict[str, Any]) -> float:
    on_target  = cand.get("on_target_eff", 0.0)
    max_ot     = cand.get("max_off_target_prob", 0.5)
    repair_sc  = _repair_suitability(cand.get("repair_outcomes", {}))

    score = (
        0.40 * on_target
        + 0.35 * (1.0 - max_ot)
        + 0.25 * repair_sc
    )
    return round(max(0.0, min(1.0, score)), 4)


@dataclass
class RankerResult:
    ranked_guides: List[Dict[str, Any]]
    total_input:   int
    wall_ms:       float
    error:         Optional[str] = None


class TherapeuticRankerAgent:
    """
    Node 7F — TherapeuticRankerAgent

    1. Computes composite_score for every annotated candidate
    2. Sorts descending
    3. Returns top cfg.max_guides with full metadata + rank field
    """

    def run(
        self,
        candidates: List[Dict[str, Any]],
    ) -> RankerResult:
        t0 = time.perf_counter()
        logger.info("[Node7F] START ranking %d candidates", len(candidates))

        if not candidates:
            return RankerResult(ranked_guides=[], total_input=0, wall_ms=0.0)

        # Score all
        for cand in candidates:
            cand["composite_score"] = _composite_score(cand)

        # Sort descending
        sorted_cands = sorted(candidates, key=lambda c: c["composite_score"], reverse=True)

        # Top-N with rank attached
        top = []
        for rank, cand in enumerate(sorted_cands[: cfg.max_guides], start=1):
            cand = dict(cand)
            cand["rank"] = rank
            top.append(cand)

        wall_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "[Node7F] DONE top=%d/%d best_score=%.4f wall=%.1fms",
            len(top), len(candidates),
            top[0]["composite_score"] if top else 0.0,
            wall_ms,
        )

        return RankerResult(
            ranked_guides = top,
            total_input   = len(candidates),
            wall_ms       = round(wall_ms, 1),
        )

    def to_pipeline_dict(self, result: RankerResult) -> Dict[str, Any]:
        return {
            "node":          "7F_TherapeuticRanker",
            "guides_ranked": len(result.ranked_guides),
            "total_input":   result.total_input,
            "wall_ms":       result.wall_ms,
        }

    @staticmethod
    def to_response_guides(ranked: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Convert internal candidate dicts to TherapeuticGuide-compatible format
        ready to be serialised by schemas.TherapeuticDesignResponse.
        """
        out = []
        for g in ranked:
            repair = g.get("repair_outcomes", {})
            out.append({
                "rank":             g.get("rank", 0),
                "sequence":         g.get("sequence", ""),
                "pam":              g.get("pam", ""),
                "strand":           g.get("strand", "+"),
                "position":         g.get("position", 0),
                "gc_pct":           g.get("gc_pct", 0.0),
                "on_target_eff":    g.get("on_target_eff", 0.0),
                "off_target_risk":  g.get("max_off_target_prob", 0.0),
                "off_target_sites": g.get("off_target_sites_above_10", 0),
                "repair_outcomes": {
                    "nhej_prob":         repair.get("nhej_prob", 0.0),
                    "hdr_prob":          repair.get("hdr_prob", 0.0),
                    "mmej_prob":         repair.get("mmej_prob", 0.0),
                    "other_prob":        repair.get("other_prob", 0.0),
                    "frameshift_prob":   repair.get("frameshift_prob", 0.0),
                    "deletion_size_est": repair.get("deletion_size_est", 0.0),
                    "preferred_pathway": repair.get("preferred_pathway", "NHEJ"),
                },
                "composite_score": g.get("composite_score", 0.0),
            })
        return out
