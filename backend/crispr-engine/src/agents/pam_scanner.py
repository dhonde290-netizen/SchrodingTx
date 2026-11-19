"""
pam_scanner.py — Node 7A: PAMScannerAgent
==========================================
First node of the Tx CRISPR pipeline, called by the crispr-engine
after Node 7 (CRISPRTherapeuticHandoff) in the Dx LangGraph fires.

Responsibilities
----------------
1. Redis PAM Gene Cache lookup (O(1) on HIT — 24h TTL)
2. NCBI FASTA fetch on MISS (via bioinformatics-mcp HTTP or direct Entrez)
3. Dual-strand PAM scan — both + and − strands (Fix G-1)
4. PAM fallback cascade: NGG → NAG → NG → SpRY (Fix G-6)
5. GC content filter (40–70%) on protospacers
6. Returns ranked list of PAMSite objects, capped at MAX_SITES

Performance budget: ≤ 500 ms on MISS (NCBI ~300 ms + scan ~150 ms)
                    ≤   5 ms on HIT  (Redis GET + JSON deserialise)

The PAMSite dataclass and all scanning logic live in
  backend/infra/cache/pam_cache.py  (already built, reused here).

Usage (from crispr-engine tx_orchestrator)
------------------------------------------
    scanner = PAMScannerAgent(config)
    result  = await scanner.run(oncogene="KRAS", pam_type="CASCADE")
    # result.sites → List[PAMSite], result.cache_hit → bool
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, List, Optional

import httpx

# ── Reuse the already-complete PAM cache / scanning infra ────────────────────
# These are in backend/infra/cache/pam_cache.py — imported directly.
# When running inside Docker the PYTHONPATH includes the backend root.
from infra.cache.pam_cache import (
    PAMSite,
    get_pam_sites_cached,
    PAM_CASCADE,
    SPACER_LEN,
)

logger = logging.getLogger("tx.node7a.pam_scanner")

# ── Config ────────────────────────────────────────────────────────────────────
MCP_SERVER_URL: str = os.getenv("MCP_SERVER_URL", "http://bioinformatics-mcp:8004")
MAX_SITES:      int = int(os.getenv("PAM_MAX_SITES", "200"))   # cap before passing to Node 7B
GC_MIN:       float = float(os.getenv("PAM_GC_MIN", "0.40"))
GC_MAX:       float = float(os.getenv("PAM_GC_MAX", "0.70"))
MCP_TIMEOUT:  float = float(os.getenv("MCP_FETCH_TIMEOUT_S", "15.0"))


# ── Result dataclass ──────────────────────────────────────────────────────────
@dataclass
class PAMScanResult:
    """
    Output of PAMScannerAgent.run().

    Attributes
    ----------
    oncogene   : Gene symbol scanned (e.g. "KRAS")
    pam_type   : PAM family used (or "CASCADE" if fallback logic ran)
    pam_used   : Actual PAM type that produced results (resolved from cascade)
    sites      : GC-filtered, capped list of PAMSite objects, sorted by GC desc
    total_raw  : Total sites before GC filter (informational)
    cache_hit  : True if result came from Redis (no NCBI call was made)
    wall_ms    : Total elapsed time for this node in milliseconds
    error      : Non-None if scanning failed gracefully
    """
    oncogene:   str
    pam_type:   str
    pam_used:   str
    sites:      List[PAMSite]   = field(default_factory=list)
    total_raw:  int             = 0
    cache_hit:  bool            = False
    wall_ms:    float           = 0.0
    error:      Optional[str]   = None


# ── NCBI fetcher (delegates to bioinformatics-mcp) ────────────────────────────
async def _fetch_fasta_via_mcp(gene_symbol: str) -> str:
    """
    Fetch raw CDS/genomic sequence for `gene_symbol` from the
    bioinformatics-mcp HTTP server.

    Falls back to Biopython Entrez directly if MCP is unreachable.

    Returns
    -------
    Raw nucleotide sequence string (ACGTN only — no FASTA header).
    """
    tool_payload = {
        "name": "fetch_ncbi_sequence",
        "arguments": {
            "gene_symbol": gene_symbol,
            "organism": "Homo sapiens",
            "sequence_type": "cds",
        },
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(MCP_TIMEOUT)) as client:
            resp = await client.post(
                f"{MCP_SERVER_URL}/tools/call",
                json=tool_payload,
            )
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
            # MCP returns {"content": [{"type": "text", "text": "ATCG..."}]}
            content = data.get("content", [])
            for item in content:
                if item.get("type") == "text":
                    raw = item["text"]
                    # Strip FASTA header lines if present
                    lines = [l for l in raw.splitlines() if not l.startswith(">")]
                    return "".join(lines).strip()
    except httpx.TimeoutException:
        logger.warning("MCP fetch timed out for gene=%s — trying Entrez fallback", gene_symbol)
    except httpx.HTTPStatusError as e:
        logger.warning("MCP returned %d for gene=%s — trying Entrez fallback", e.response.status_code, gene_symbol)
    except Exception as e:
        logger.warning("MCP unreachable for gene=%s (%s) — trying Entrez fallback", gene_symbol, e)

    # ── Direct Entrez fallback ────────────────────────────────────────────────
    return await _fetch_fasta_entrez_fallback(gene_symbol)


async def _fetch_fasta_entrez_fallback(gene_symbol: str) -> str:
    """
    Biopython Entrez direct fallback when MCP is down.
    Runs in a thread pool to avoid blocking the event loop.
    """
    def _sync_fetch(symbol: str) -> str:
        try:
            from Bio import Entrez, SeqIO  # type: ignore
            Entrez.email = os.getenv("NCBI_EMAIL", "crispr@schrodingdx.ai")
            Entrez.api_key = os.getenv("NCBI_API_KEY", "")

            # Search RefSeq for the gene's CDS
            handle = Entrez.esearch(
                db="nucleotide",
                term=f"{symbol}[Gene Name] AND Homo sapiens[Organism] AND mRNA[Filter]",
                retmax=1,
            )
            record = Entrez.read(handle)
            handle.close()

            if not record["IdList"]:
                logger.warning("Entrez: no CDS found for gene=%s", symbol)
                return ""

            uid = record["IdList"][0]
            handle = Entrez.efetch(db="nucleotide", id=uid, rettype="fasta", retmode="text")
            fasta = handle.read()
            handle.close()

            lines = [l for l in fasta.splitlines() if not l.startswith(">")]
            return "".join(lines).strip()
        except Exception as exc:
            logger.error("Entrez fallback failed for gene=%s: %s", symbol, exc)
            return ""

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _sync_fetch, gene_symbol)


# ── GC filter + sort ──────────────────────────────────────────────────────────
def _apply_gc_filter(sites: List[PAMSite]) -> tuple[List[PAMSite], int]:
    """
    Filter to spacers with GC content in [GC_MIN, GC_MAX].
    Returns (filtered_sites, total_raw_count).
    Sites are sorted descending by GC content as a proxy for guide quality.
    """
    total_raw = len(sites)
    filtered = [s for s in sites if GC_MIN <= s.gc_content <= GC_MAX]
    filtered.sort(key=lambda s: s.gc_content, reverse=True)
    return filtered[:MAX_SITES], total_raw


# ── PAMScannerAgent ───────────────────────────────────────────────────────────
class PAMScannerAgent:
    """
    Node 7A — PAMScannerAgent

    Thin async agent that:
    1. Calls get_pam_sites_cached() (Redis HIT → O(1))
    2. On MISS: delegates FASTA fetch to _fetch_fasta_via_mcp()
    3. Applies GC filter and site count cap
    4. Returns a PAMScanResult

    The actual dual-strand scanning and cascade logic are implemented in
    infra/cache/pam_cache.py (Fix G-1 + G-6 both already done there).

    Instantiation
    -------------
        agent = PAMScannerAgent()           # uses env vars
        agent = PAMScannerAgent(            # explicit override
            mcp_url="http://...",
            gc_min=0.45,
            gc_max=0.65,
            max_sites=150,
        )
    """

    def __init__(
        self,
        mcp_url:   str   = MCP_SERVER_URL,
        gc_min:    float = GC_MIN,
        gc_max:    float = GC_MAX,
        max_sites: int   = MAX_SITES,
    ) -> None:
        self.mcp_url   = mcp_url
        self.gc_min    = gc_min
        self.gc_max    = gc_max
        self.max_sites = max_sites

    async def run(
        self,
        oncogene: str,
        pam_type: str = "CASCADE",
    ) -> PAMScanResult:
        """
        Execute Node 7A for a given oncogene.

        Parameters
        ----------
        oncogene  : HGNC gene symbol, e.g. "KRAS", "BRCA1"
        pam_type  : "NGG" | "NAG" | "NG" | "SpRY" | "CASCADE"
                    Default is "CASCADE" which runs the full G-6 fallback logic.

        Returns
        -------
        PAMScanResult with populated .sites list.
        On any error, .sites = [] and .error is set — never raises.
        """
        t0 = time.perf_counter()
        oncogene = oncogene.upper().strip()

        logger.info("[Node7A] START gene=%s pam_type=%s", oncogene, pam_type)

        # ── Determine cache_hit before calling the cache layer ────────────────
        # We detect HIT by checking if the MCP fetcher was actually invoked.
        # The flag is set via the closure below.
        ncbi_called = False

        async def _tracked_fetcher(gene_symbol: str) -> str:
            nonlocal ncbi_called
            ncbi_called = True
            logger.info("[Node7A] Cache MISS — fetching FASTA for gene=%s via MCP", gene_symbol)
            seq = await _fetch_fasta_via_mcp(gene_symbol)
            if not seq:
                logger.warning("[Node7A] Empty sequence returned for gene=%s", gene_symbol)
            return seq

        try:
            raw_sites: List[PAMSite] = await get_pam_sites_cached(
                gene_symbol=oncogene,
                pam_type=pam_type,
                ncbi_fetcher=_tracked_fetcher,
            )
        except Exception as exc:
            wall_ms = (time.perf_counter() - t0) * 1000
            logger.exception("[Node7A] PAM scan failed for gene=%s", oncogene)
            return PAMScanResult(
                oncogene=oncogene,
                pam_type=pam_type,
                pam_used=pam_type,
                sites=[],
                total_raw=0,
                cache_hit=False,
                wall_ms=round(wall_ms, 1),
                error=f"PAM scan exception: {exc}",
            )

        # ── Resolve which PAM type was actually used in CASCADE mode ──────────
        pam_used = pam_type
        if pam_type == "CASCADE" and raw_sites:
            pam_used = raw_sites[0].pam_type   # first site's type = cascade winner

        # ── GC filter + sort + cap ────────────────────────────────────────────
        filtered_sites, total_raw = _apply_gc_filter(raw_sites)

        wall_ms = (time.perf_counter() - t0) * 1000

        logger.info(
            "[Node7A] DONE gene=%s pam_used=%s raw=%d gc_filtered=%d cache_hit=%s wall=%.1fms",
            oncogene,
            pam_used,
            total_raw,
            len(filtered_sites),
            not ncbi_called,
            wall_ms,
        )

        return PAMScanResult(
            oncogene=oncogene,
            pam_type=pam_type,
            pam_used=pam_used,
            sites=filtered_sites,
            total_raw=total_raw,
            cache_hit=not ncbi_called,
            wall_ms=round(wall_ms, 1),
            error=None,
        )

    def to_pipeline_dict(self, result: PAMScanResult) -> dict[str, Any]:
        """
        Serialise a PAMScanResult into the tx_orchestrator state dict format.
        Called by tx_orchestrator.py after node 7A completes.
        """
        return {
            "node":       "7A_PAMScanner",
            "oncogene":   result.oncogene,
            "pam_type":   result.pam_type,
            "pam_used":   result.pam_used,
            "pam_sites":  [s.to_dict() for s in result.sites],
            "site_count": len(result.sites),
            "cache_hit":  result.cache_hit,
            "wall_ms":    result.wall_ms,
            "error":      result.error,
        }


# ── Standalone smoke-test ─────────────────────────────────────────────────────
if __name__ == "__main__":
    import asyncio

    async def _smoke():
        agent = PAMScannerAgent(
            mcp_url=os.getenv("MCP_SERVER_URL", "http://localhost:8004"),
        )
        for gene in ["KRAS", "BRCA1", "TP53"]:
            result = await agent.run(oncogene=gene, pam_type="CASCADE")
            print(
                f"  {gene:8s}  sites={len(result.sites):4d}  "
                f"raw={result.total_raw:4d}  "
                f"pam_used={result.pam_used:5s}  "
                f"cache_hit={result.cache_hit}  "
                f"wall={result.wall_ms:.1f}ms"
            )
            if result.error:
                print(f"    ERROR: {result.error}")
            elif result.sites:
                s0 = result.sites[0]
                print(f"    top site: pos={s0.position} strand={s0.strand} "
                      f"spacer={s0.spacer[:12]}... gc={s0.gc_content:.2%}")

    asyncio.run(_smoke())
