"""
therapeutic_client.py — Node 7 HTTP Handoff Client
====================================================
Thin async wrapper around httpx that calls the SchrodingTx crispr-engine.
Returns None on any error so the diagnostic pipeline never crashes.

Per Doc 14 §7 — TherapeuticHandoffClient spec.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger("crispr.clients.therapeutic")

THERAPEUTIC_SERVICE_URL = os.getenv(
    "THERAPEUTIC_SERVICE_URL", "http://localhost:8002"
)

try:
    import httpx
    _HTTPX_AVAILABLE = True
except ImportError:
    _HTTPX_AVAILABLE = False


async def request_therapeutic_design(
    oncogene:            str,
    disease_probability: float,
    task_id:             str,
    disease_category:    str = "oncology",
    delivery_mode:       str = "LNP",
    nuclease_mode:       str = "single",
) -> Optional[Dict[str, Any]]:
    """
    Node 7 HTTP handoff — Caller B (Early Detection → Therapeutic).

    POST /api/therapeutic/design  on SchrodingTx crispr-engine.
    Returns None if:
      • httpx not installed
      • Service unreachable (connection refused / timeout)
      • Service returns 5xx
    The caller MUST handle None gracefully — never raise from here.
    """
    if not _HTTPX_AVAILABLE:
        logger.warning("httpx not installed — therapeutic handoff disabled.")
        return None

    payload: Dict[str, Any] = {
        "source":               "early_detection",
        "task_id":              task_id,
        "oncogene":             oncogene,
        "disease_probability":  disease_probability,
        "disease_category":     disease_category,
        "delivery_mode":        delivery_mode,
        "nuclease_mode":        nuclease_mode,
    }

    url = f"{THERAPEUTIC_SERVICE_URL}/api/therapeutic/design"
    logger.info(f"[{task_id}] Calling therapeutic service: {url}")

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(connect=3.0, read=10.0, write=5.0, pool=3.0)
        ) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            logger.info(
                f"[{task_id}] Therapeutic response received — "
                f"status={data.get('pipeline_status')} "
                f"guides={len(data.get('therapeutic_guides', []))}"
            )
            return data

    except httpx.ConnectError:
        logger.warning(f"[{task_id}] therapeutic-engine unreachable at {url}")
        return None
    except httpx.TimeoutException:
        logger.warning(f"[{task_id}] therapeutic-engine timed out after 10s")
        return None
    except httpx.HTTPStatusError as e:
        logger.warning(
            f"[{task_id}] therapeutic-engine HTTP error {e.response.status_code}"
        )
        return None
    except Exception as e:
        logger.error(f"[{task_id}] Unexpected error in therapeutic handoff: {e}")
        return None


async def check_therapeutic_health() -> Dict[str, Any]:
    """
    Ping the crispr-engine health endpoint.
    Returns a dict with 'status' key — always safe to call.
    """
    if not _HTTPX_AVAILABLE:
        return {"status": "httpx_not_installed", "available": False}

    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(
                f"{THERAPEUTIC_SERVICE_URL}/api/therapeutic/health"
            )
            return {**resp.json(), "available": resp.status_code == 200}
    except Exception as e:
        return {"status": "unreachable", "available": False, "error": str(e)}
