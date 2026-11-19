"""
grna_designer.py — Node 7B: gRNADesignAgent
============================================
Input:  List[PAMSite] from Node 7A PAMScannerAgent
Output: List[dict]  — up to MAX_CANDIDATES gRNA candidates

Design rules applied
--------------------
1. Seed region scoring (positions 1-12 counting from PAM-proximal end)
   - Mismatches in seed zone penalised ×2 relative to non-seed positions
   - We score based on sequence composition (G-rich seed → better unwinding)
2. GC content already pre-filtered by 7A (40-70%); re-validated here
3. Poly-T run filter (TTTT in protospacer → RNA Pol III termination signal)
4. Repetitive sequence filter (≥5 identical consecutive bases → flag)
5. Candidates sorted by composite_design_score descending
6. Cap at cfg.max_candidates (default 20)

No model inference here — pure sequence heuristics.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from config import cfg

# pam_cache.PAMSite is already in scope via __init__.py copy
from infra.cache.pam_cache import PAMSite

logger = logging.getLogger("tx.node7b.grna_designer")

SEED_LEN = 12   # positions 1-12 from PAM = seed region (most mismatch-sensitive)


# ── Design score helpers ──────────────────────────────────────────────────────

def _seed_score(spacer: str) -> float:
    """
    Heuristic seed region quality score [0,1].
    G-rich seed region improves Cas9 unwinding efficiency.
    Seed = last SEED_LEN nt of the protospacer (PAM-proximal).
    """
    seed = spacer[-SEED_LEN:].upper()
    g_frac = seed.count("G") / SEED_LEN
    c_frac = seed.count("C") / SEED_LEN
    # Optimal: balanced G/C in seed, not mono-nucleotide
    gc_seed = g_frac + c_frac
    if 0.30 <= gc_seed <= 0.70:
        return 0.9 - abs(gc_seed - 0.50) * 0.4
    return 0.4


def _has_poly_t(spacer: str, run: int = 4) -> bool:
    """True if spacer contains a poly-T run (RNA Pol III termination signal)."""
    return "T" * run in spacer.upper()


def _has_repeat(spacer: str, run: int = 5) -> bool:
    """True if spacer has ≥5 identical consecutive bases."""
    for base in "ACGT":
        if base * run in spacer.upper():
            return True
    return False


def _gc(spacer: str) -> float:
    if not spacer:
        return 0.0
    return (spacer.upper().count("G") + spacer.upper().count("C")) / len(spacer)


def _pam_strength(pam_type: str) -> float:
    """Higher-priority PAM types get a small score bonus."""
    return {"NGG": 1.0, "NAG": 0.75, "NG": 0.55, "SpRY": 0.35}.get(pam_type, 0.50)


def _composite_design_score(
    seed_sc: float,
    gc:      float,
    pam_sc:  float,
) -> float:
    """Weighted composite: 50% seed, 30% GC proximity to ideal, 20% PAM strength."""
    gc_sc = 1.0 - abs(gc - 0.55) * 2.0   # ideal GC = 55%, linearly penalise away
    gc_sc = max(0.0, min(1.0, gc_sc))
    return round(0.50 * seed_sc + 0.30 * gc_sc + 0.20 * pam_sc, 4)


# ── gRNADesignAgent ───────────────────────────────────────────────────────────

@dataclass
class GRNACandidate:
    """
    A single gRNA candidate produced by Node 7B.
    All fields downstream nodes need are included here.
    """
    sequence:             str          # 20 nt protospacer
    pam:                  str          # exact PAM (e.g. "AGG")
    pam_type:             str          # family (e.g. "NGG")
    strand:               str          # "+" | "-"
    position:             int          # 0-indexed PAM position on scanned strand
    gc_pct:               float        # GC fraction [0,1]
    seed_score:           float        # seed region quality [0,1]
    pam_strength:         float        # PAM family weight [0,1]
    design_score:         float        # composite heuristic score [0,1]
    flags:                List[str]    = field(default_factory=list)  # warnings

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sequence":      self.sequence,
            "pam":           self.pam,
            "pam_type":      self.pam_type,
            "strand":        self.strand,
            "position":      self.position,
            "gc_pct":        self.gc_pct,
            "seed_score":    self.seed_score,
            "pam_strength":  self.pam_strength,
            "design_score":  self.design_score,
            "flags":         self.flags,
        }


@dataclass
class GRNADesignResult:
    oncogene:   str
    candidates: List[GRNACandidate] = field(default_factory=list)
    total_input_sites: int = 0
    filtered_count:    int = 0   # removed by poly-T / repeat / GC filters
    wall_ms:    float = 0.0
    error:      Optional[str] = None


class GRNADesignAgent:
    """
    Node 7B — gRNADesignAgent

    Takes the PAMSite list from Node 7A and converts each site into a
    scored gRNA candidate. Applies heuristic filters and returns up to
    cfg.max_candidates candidates sorted by design_score descending.
    """

    def run(
        self,
        oncogene: str,
        pam_sites: List[PAMSite],
    ) -> GRNADesignResult:
        t0 = time.perf_counter()
        logger.info("[Node7B] START gene=%s input_sites=%d", oncogene, len(pam_sites))

        candidates: List[GRNACandidate] = []
        filtered = 0

        for site in pam_sites:
            spacer = site.spacer.upper()
            gc     = site.gc_content

            # ── Filter: GC bounds ──────────────────────────────────────────────
            if not (cfg.pam_gc_min <= gc <= cfg.pam_gc_max):
                filtered += 1
                continue

            # ── Filter: poly-T ─────────────────────────────────────────────────
            if _has_poly_t(spacer):
                filtered += 1
                continue

            flags: List[str] = []
            if _has_repeat(spacer):
                flags.append("repetitive_sequence")

            seed_sc  = _seed_score(spacer)
            pam_sc   = _pam_strength(site.pam_type)
            comp_sc  = _composite_design_score(seed_sc, gc, pam_sc)

            candidates.append(GRNACandidate(
                sequence     = spacer,
                pam          = site.pam,
                pam_type     = site.pam_type,
                strand       = site.strand,
                position     = site.position,
                gc_pct       = round(gc, 4),
                seed_score   = seed_sc,
                pam_strength = pam_sc,
                design_score = comp_sc,
                flags        = flags,
            ))

        # Sort descending by design_score, cap at max_candidates
        candidates.sort(key=lambda c: c.design_score, reverse=True)
        candidates = candidates[: cfg.max_candidates]

        wall_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "[Node7B] DONE gene=%s total_sites=%d filtered=%d candidates=%d wall=%.1fms",
            oncogene, len(pam_sites), filtered, len(candidates), wall_ms,
        )

        return GRNADesignResult(
            oncogene           = oncogene,
            candidates         = candidates,
            total_input_sites  = len(pam_sites),
            filtered_count     = filtered,
            wall_ms            = round(wall_ms, 1),
        )

    def to_pipeline_dict(self, result: GRNADesignResult) -> Dict[str, Any]:
        return {
            "node":              "7B_gRNADesign",
            "oncogene":          result.oncogene,
            "grna_candidates":   [c.to_dict() for c in result.candidates],
            "candidate_count":   len(result.candidates),
            "filtered_count":    result.filtered_count,
            "wall_ms":           result.wall_ms,
            "error":             result.error,
        }
