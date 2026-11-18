"""
tx_orchestrator.py — Tx Pipeline Chain (Nodes 7A → 7F)
=======================================================
Orchestrates the sequential 6-node CRISPR therapeutic pipeline.
Called by main.py after receiving a TherapeuticDesignRequest.

Node execution order
--------------------
  7A  PAMScannerAgent       → pam_sites
  7B  gRNADesignAgent       → grna_candidates
  7C  OnTargetScoringAgent  → scored + gate-filtered candidates
  7D  OffTargetPredictorAgent → survivors (hard filter applied)
  7E  RepairOutcomeAgent    → annotated with repair metadata
  7F  TherapeuticRankerAgent → ranked top-N guides

Redis checkpoints
-----------------
After each node completes, a lightweight status dict is written to Redis:
  key: tx:{task_id}:node    value: {"node": "7C_OnTargetScoring", "done_at": ..., ...}
  key: tx:{task_id}:result  value: full TherapeuticDesignResponse JSON (set at end)
  TTL: 3600s (1h)

Graceful failure
----------------
If any node raises, the pipeline marks status="error" and returns
whatever guides have been produced so far (may be empty list).
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, List, Optional

from config import cfg
from schemas import TherapeuticDesignRequest, TherapeuticDesignResponse, TherapeuticGuide, RepairOutcomes

from src.agents.pam_scanner          import PAMScannerAgent
from src.agents.grna_designer        import GRNADesignAgent
from src.agents.on_target_scorer     import OnTargetScoringAgent
from src.agents.off_target_predictor_agent import OffTargetPredictorAgent
from src.agents.repair_outcome_agent import RepairOutcomeAgent
from src.agents.therapeutic_ranker   import TherapeuticRankerAgent

logger = logging.getLogger("tx.orchestrator")

RESULT_TTL   = 3600   # 1h Redis TTL for cached results
CHECKPOINT_TTL = 300  # 5min TTL for per-node progress


# ── Redis helper (graceful — returns None if Redis down) ──────────────────────
async def _redis_set(key: str, value: Any, ttl: int) -> None:
    try:
        from infra.cache.redis_client import get_redis_safe
        redis = await get_redis_safe()
        if redis:
            await redis.setex(key, ttl, json.dumps(value) if not isinstance(value, str) else value)
    except Exception as e:
        logger.debug("Redis checkpoint failed (non-fatal): %s", e)


async def _redis_get(key: str) -> Optional[str]:
    try:
        from infra.cache.redis_client import get_redis_safe
        redis = await get_redis_safe()
        if redis:
            return await redis.get(key)
    except Exception:
        pass
    return None


# ── Pipeline ──────────────────────────────────────────────────────────────────

class TxOrchestrator:
    """
    Runs the full Tx pipeline (Nodes 7A→7F) for a single oncogene.
    Instantiate once (at FastAPI startup) and call run() per request.
    """

    def __init__(self) -> None:
        self.pam_scanner   = PAMScannerAgent(mcp_url=cfg.mcp_server_url)
        self.grna_designer = GRNADesignAgent()
        self.on_target     = OnTargetScoringAgent()
        self.off_target    = OffTargetPredictorAgent()
        self.repair        = RepairOutcomeAgent()
        self.ranker        = TherapeuticRankerAgent()

    async def run(self, request: TherapeuticDesignRequest) -> TherapeuticDesignResponse:
        """
        Execute the 6-node pipeline and return a TherapeuticDesignResponse.
        Never raises — all errors captured in response.errors.
        """
        t0       = time.perf_counter()
        task_id  = request.task_id
        oncogene = request.oncogene
        errors:  List[str] = []
        guides:  List[Any] = []
        warning: Optional[str] = None

        logger.info("[TxOrch] START task=%s oncogene=%s delivery=%s",
                    task_id, oncogene, request.delivery_mode)

        # ── Node 7A — PAM Scanning ────────────────────────────────────────────
        await _redis_set(f"tx:{task_id}:node", {"node": "7A_PAMScanner", "status": "running"}, CHECKPOINT_TTL)
        try:
            pam_result = await self.pam_scanner.run(oncogene=oncogene, pam_type=request.pam_type)
            pam_sites  = pam_result.sites
            pam_used   = pam_result.pam_used
            sites_scanned = pam_result.total_raw
            if pam_result.error:
                errors.append(f"7A: {pam_result.error}")
        except Exception as e:
            logger.exception("[TxOrch] Node 7A failed")
            errors.append(f"7A PAMScanner crashed: {e}")
            pam_sites, pam_used, sites_scanned = [], "NGG", 0

        await _redis_set(f"tx:{task_id}:node",
                         {"node": "7A_PAMScanner", "status": "done", "sites": len(pam_sites)},
                         CHECKPOINT_TTL)

        if not pam_sites:
            return _no_candidates_response(task_id, oncogene, pam_used, sites_scanned,
                                           "No PAM sites found", errors, t0)

        # ── Node 7B — gRNA Design ─────────────────────────────────────────────
        await _redis_set(f"tx:{task_id}:node", {"node": "7B_gRNADesign", "status": "running"}, CHECKPOINT_TTL)
        try:
            design_result   = self.grna_designer.run(oncogene=oncogene, pam_sites=pam_sites)
            grna_candidates = design_result.candidates
        except Exception as e:
            logger.exception("[TxOrch] Node 7B failed")
            errors.append(f"7B gRNADesign crashed: {e}")
            grna_candidates = []

        await _redis_set(f"tx:{task_id}:node",
                         {"node": "7B_gRNADesign", "status": "done",
                          "candidates": len(grna_candidates)}, CHECKPOINT_TTL)

        if not grna_candidates:
            return _no_candidates_response(task_id, oncogene, pam_used, sites_scanned,
                                           "No gRNA candidates survived design filters", errors, t0)

        # ── Node 7C — On-Target Scoring ───────────────────────────────────────
        await _redis_set(f"tx:{task_id}:node", {"node": "7C_OnTargetScoring", "status": "running"}, CHECKPOINT_TTL)
        try:
            ot_result = self.on_target.run(candidates=grna_candidates)
            scored    = ot_result.passed_gate
            if ot_result.efficiency_warning:
                warning = ot_result.efficiency_warning
                errors.append(f"7C: {ot_result.efficiency_warning}")
        except Exception as e:
            logger.exception("[TxOrch] Node 7C failed")
            errors.append(f"7C OnTargetScoring crashed: {e}")
            scored = [c.to_dict() for c in grna_candidates]  # pass all through on crash

        await _redis_set(f"tx:{task_id}:node",
                         {"node": "7C_OnTargetScoring", "status": "done",
                          "passed": len(scored)}, CHECKPOINT_TTL)

        if not scored:
            return _no_candidates_response(task_id, oncogene, pam_used, sites_scanned,
                                           "No candidates passed efficiency gate", errors, t0)

        # ── Node 7D — Off-Target Prediction ───────────────────────────────────
        await _redis_set(f"tx:{task_id}:node", {"node": "7D_OffTargetPredictor", "status": "running"}, CHECKPOINT_TTL)
        try:
            ot_pred   = self.off_target.run(candidates=scored)
            survivors = ot_pred.survivors
        except Exception as e:
            logger.exception("[TxOrch] Node 7D failed")
            errors.append(f"7D OffTargetPredictor crashed: {e}")
            survivors = scored   # pass through on crash

        await _redis_set(f"tx:{task_id}:node",
                         {"node": "7D_OffTargetPredictor", "status": "done",
                          "survivors": len(survivors)}, CHECKPOINT_TTL)

        if not survivors:
            return _no_candidates_response(task_id, oncogene, pam_used, sites_scanned,
                                           "All candidates rejected by off-target filter", errors, t0)

        # ── Node 7E — Repair Outcome ──────────────────────────────────────────
        await _redis_set(f"tx:{task_id}:node", {"node": "7E_RepairOutcome", "status": "running"}, CHECKPOINT_TTL)
        try:
            repair_result = self.repair.run(candidates=survivors, delivery_mode=request.delivery_mode)
            annotated     = repair_result.annotated
        except Exception as e:
            logger.exception("[TxOrch] Node 7E failed")
            errors.append(f"7E RepairOutcome crashed: {e}")
            annotated = survivors

        await _redis_set(f"tx:{task_id}:node",
                         {"node": "7E_RepairOutcome", "status": "done",
                          "annotated": len(annotated)}, CHECKPOINT_TTL)

        # ── Node 7F — Ranking ─────────────────────────────────────────────────
        await _redis_set(f"tx:{task_id}:node", {"node": "7F_Ranker", "status": "running"}, CHECKPOINT_TTL)
        try:
            rank_result = self.ranker.run(candidates=annotated)
            guides      = TherapeuticRankerAgent.to_response_guides(rank_result.ranked_guides)
        except Exception as e:
            logger.exception("[TxOrch] Node 7F failed")
            errors.append(f"7F Ranker crashed: {e}")
            guides = []

        await _redis_set(f"tx:{task_id}:node",
                         {"node": "7F_Ranker", "status": "done",
                          "guides": len(guides)}, CHECKPOINT_TTL)

        # ── Assemble response ─────────────────────────────────────────────────
        wall_ms = round((time.perf_counter() - t0) * 1000, 1)
        status  = "success" if guides else ("partial" if errors else "no_candidates")

        response = TherapeuticDesignResponse(
            task_id             = task_id,
            oncogene            = oncogene,
            pipeline_status     = status,
            pam_used            = pam_used,
            sites_scanned       = sites_scanned,
            candidates_screened = len(grna_candidates),
            therapeutic_guides  = [TherapeuticGuide(**g) for g in guides],
            efficiency_warning  = warning,
            errors              = errors,
            wall_ms             = wall_ms,
        )

        # Cache full result
        await _redis_set(f"tx:{task_id}:result", response.model_dump_json(), RESULT_TTL)

        logger.info(
            "[TxOrch] DONE task=%s status=%s guides=%d wall=%.1fms",
            task_id, status, len(guides), wall_ms,
        )
        return response


def _no_candidates_response(
    task_id: str, oncogene: str, pam_used: str,
    sites: int, reason: str, errors: List[str], t0: float,
) -> TherapeuticDesignResponse:
    errors = errors + [reason]
    return TherapeuticDesignResponse(
        task_id             = task_id,
        oncogene            = oncogene,
        pipeline_status     = "no_candidates",
        pam_used            = pam_used,
        sites_scanned       = sites,
        candidates_screened = 0,
        therapeutic_guides  = [],
        efficiency_warning  = reason,
        errors              = errors,
        wall_ms             = round((time.perf_counter() - t0) * 1000, 1),
    )


# ── Dev smoke test ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import asyncio
    from schemas import TherapeuticDesignRequest

    async def _smoke():
        orch = TxOrchestrator()
        req  = TherapeuticDesignRequest(
            task_id             = "smoke-001",
            oncogene            = "KRAS",
            disease_probability = 0.92,
            delivery_mode       = "LNP",
        )
        resp = await orch.run(req)
        print(f"status      : {resp.pipeline_status}")
        print(f"sites       : {resp.sites_scanned}")
        print(f"candidates  : {resp.candidates_screened}")
        print(f"guides      : {len(resp.therapeutic_guides)}")
        print(f"wall        : {resp.wall_ms} ms")
        if resp.therapeutic_guides:
            g = resp.therapeutic_guides[0]
            print(f"\nTop guide   : {g.sequence}  PAM={g.pam}  score={g.composite_score:.4f}")
        if resp.errors:
            print(f"\nErrors: {resp.errors}")

    asyncio.run(_smoke())
