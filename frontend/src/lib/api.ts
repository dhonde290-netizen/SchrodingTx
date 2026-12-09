/**
 * api.ts — SchrodingTx Frontend API Client
 * ==========================================
 * Centralises every call from the Lovable UI to backend services.
 *
 * Service map (matching docker-compose / README ports):
 *   crispr-engine         → http://localhost:8002   (Python · PyTorch · FastAPI)
 *   tx-langgraph-engine   → http://localhost:8008   (Python · LangGraph · FastAPI · SSE)
 *   tx-gateway            → http://localhost:8006   (Go · Fiber reverse proxy)
 *   tx-quantum-engine     → http://localhost:8009   (Python · PennyLane · FastAPI)
 *
 * NCBI E-utilities are called directly (no backend required – public API).
 *
 * All functions return typed results and NEVER throw — errors are returned
 * as { ok: false, error: string } so the UI can display them gracefully.
 */

// ─── ENV CONFIG ────────────────────────────────────────────────────────────────
const CRISPR_ENGINE   = import.meta.env.VITE_CRISPR_ENGINE_URL   ?? "http://localhost:8002";
const LANGGRAPH_ENGINE = import.meta.env.VITE_LANGGRAPH_ENGINE_URL ?? "http://localhost:8008";
const TX_GATEWAY      = import.meta.env.VITE_TX_GATEWAY_URL      ?? "http://localhost:8006";
const QUANTUM_ENGINE  = import.meta.env.VITE_QUANTUM_ENGINE_URL  ?? "http://localhost:8009";
const NCBI_BASE       = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils";
const NCBI_API_KEY    = import.meta.env.VITE_NCBI_API_KEY ?? "";        // optional – higher rate limit

// ─── SHARED HELPERS ────────────────────────────────────────────────────────────
type ApiOk<T>  = { ok: true;  data: T };
type ApiErr    = { ok: false; error: string };
type ApiResult<T> = ApiOk<T> | ApiErr;

async function safeFetch<T>(
  url: string,
  init?: RequestInit,
): Promise<ApiResult<T>> {
  try {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      ...init,
    });
    if (!res.ok) {
      const text = await res.text().catch(() => res.statusText);
      return { ok: false, error: `HTTP ${res.status}: ${text}` };
    }
    const data = (await res.json()) as T;
    return { ok: true, data };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : String(err) };
  }
}

// ─── SHARED TYPES ──────────────────────────────────────────────────────────────

export interface Guide {
  id: string;
  sequence: string;    // 20 bp protospacer
  pam: string;         // e.g. "TGG" (NGG)
  strand: "+" | "-";
  position: number;    // genomic coordinate (bp)
  exon: string;
  efficiency: number;  // on-target score 0–100 (from crispr-engine)
  specificity: number; // off-target score 0–100
  offTargets: number;
  verdict: "Optimal" | "Review" | "High risk";
  // Extended fields returned by tx-langgraph-engine:
  deltaG?: number;             // kcal/mol — Neural Surrogate binding energy
  quantumSimilarity?: number;  // 0–1 — QSVM kernel score
  repairOutcome?: {
    nhej: number; hdr: number; mmej: number;
    frameshiftProb: number; topIndel: string;
  };
  deliveryCompatible?: { aav: boolean; lnp: boolean; rnp: boolean };
  offTargetRisk?: "LOW" | "MEDIUM" | "HIGH";
  warnings?: string[];
}

export interface TherapeuticDesignRequest {
  oncogene: string;
  gene_sequence?: string;   // FASTA body (fetched from NCBI)
  disease_probability: number;
  task_id: string;
  disease_category?: string;
  delivery_mode?: "LNP" | "AAV" | "RNP";
  nuclease_mode?: "single" | "combo";
  nuclease?: "SpCas9" | "SaCas9" | "Cas12a" | "SpRY";
  modality?: "KO" | "HDR" | "BaseEdit";
}

export interface TherapeuticDesignResponse {
  task_id: string;
  pipeline_status: "success" | "pam_relaxed" | "not_triggered" | "service_unavailable";
  pam_variant_used?: "NGG" | "NAG" | "NG" | "SpRY";
  efficiency_warning?: string;
  therapeutic_guides: Guide[];
}

export interface RepairPredictRequest {
  guide_sequence: string;   // 20 bp
  cut_site_context: string; // 60 bp around the cut site
}

export interface RepairPredictResponse {
  nhej_prob: number;
  hdr_prob: number;
  mmej_prob: number;
  frameshift_prob: number;
  deletion_size_est: number;
  top_indel: string;
}

export interface NcbiGeneResult {
  gene_id: string;
  symbol: string;
  full_name: string;
  organism: string;
  chromosome: string;
  refseq_accession: string;
  description: string;
  sequence?: string;    // FASTA body (fetched lazily on demand)
}

// ─── 1. CRISPR ENGINE — /health ───────────────────────────────────────────────
export interface HealthStatus {
  status: "ok" | "error";
  checkpoint_loaded?: boolean;
  model?: string;
  available: boolean;
}

export async function checkCrisprEngineHealth(): Promise<HealthStatus> {
  const res = await safeFetch<{ status: string; checkpoint_loaded?: boolean; model?: string }>(
    `${CRISPR_ENGINE}/health`,
  );
  if (!res.ok) return { status: "error", available: false };
  return { ...res.data, status: "ok", available: true };
}

// ─── 2. CRISPR ENGINE — POST /predict/activity ────────────────────────────────
/**
 * Scores a batch of guide RNA sequences (23 bp = 20 bp guide + 3 bp PAM).
 * Returns efficiency scores [0.0, 1.0] from the trained CRISPRActivityModel.
 */
export async function predictGuideActivity(
  sequences: string[],
): Promise<ApiResult<{ scores: number[]; model_status: string }>> {
  return safeFetch(`${CRISPR_ENGINE}/predict/activity`, {
    method: "POST",
    body: JSON.stringify({ sequences }),
  });
}

// ─── 3. TX LANGGRAPH ENGINE — POST /api/tx/orchestrate ───────────────────────
/**
 * Launches the 9-node LangGraph therapeutic design pipeline (T1→T9).
 * Returns immediately with { task_id } — poll /api/tx/status/:task_id.
 */
export async function orchestrateTherapeuticDesign(
  req: TherapeuticDesignRequest,
): Promise<ApiResult<{ task_id: string; message: string }>> {
  return safeFetch(`${LANGGRAPH_ENGINE}/api/tx/orchestrate`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

// ─── 4. TX LANGGRAPH ENGINE — GET /api/tx/status/:task_id ────────────────────
export interface PipelineStatus {
  task_id: string;
  status: "pending" | "running" | "done" | "error";
  current_node?: string;
  progress_pct?: number;
  error?: string;
}

export async function getPipelineStatus(
  taskId: string,
): Promise<ApiResult<PipelineStatus>> {
  return safeFetch(`${LANGGRAPH_ENGINE}/api/tx/status/${taskId}`);
}

// ─── 5. TX LANGGRAPH ENGINE — GET /api/tx/result/:task_id ────────────────────
export async function getPipelineResult(
  taskId: string,
): Promise<ApiResult<TherapeuticDesignResponse>> {
  return safeFetch(`${LANGGRAPH_ENGINE}/api/tx/result/${taskId}`);
}

// ─── 6. TX LANGGRAPH ENGINE — SSE /api/tx/stream/:task_id ────────────────────
/**
 * Returns an EventSource for real-time pipeline progress streaming via SSE.
 * The pipeline fires `message` events with JSON { node, progress_pct, message }.
 * The final event has { status: "done" } — close the stream at that point.
 */
export function streamPipelineProgress(
  taskId: string,
  onMessage: (event: { node?: string; progress_pct?: number; message?: string; status?: string }) => void,
  onError?: (err: Event) => void,
): () => void {
  const url = `${LANGGRAPH_ENGINE}/api/tx/stream/${taskId}`;
  const es = new EventSource(url);
  es.onmessage = (e) => {
    try { onMessage(JSON.parse(e.data)); } catch { /* ignore parse errors */ }
  };
  if (onError) es.onerror = onError;
  return () => es.close();
}

// ─── 6b. TX LANGGRAPH ENGINE — POST /api/tx/fetch-remote ─────────────────────
export interface RemoteSequenceResult {
  ok: boolean;
  filename?: string;
  symbol?: string;
  accession?: string;
  header?: string;
  sequence?: string;
  length?: number;
  gc_content?: number;
  preview?: string;
  error?: string;
}

export async function fetchRemoteSequence(url: string): Promise<ApiResult<RemoteSequenceResult>> {
  return safeFetch<RemoteSequenceResult>(`${LANGGRAPH_ENGINE}/api/tx/fetch-remote`, {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

// ─── 7. TX GATEWAY — POST /api/tx/design (high-level convenience) ─────────────
/**
 * Sends the design request through the Go gateway (rate-limited, circuit-broken).
 * Prefer this over calling tx-langgraph-engine directly in production.
 */
export async function designViaGateway(
  req: TherapeuticDesignRequest,
): Promise<ApiResult<TherapeuticDesignResponse>> {
  // Try Go gateway first if running
  const res = await safeFetch<TherapeuticDesignResponse>(`${TX_GATEWAY}/api/tx/design`, {
    method: "POST",
    body: JSON.stringify(req),
  });
  if (res.ok) return res;

  // Seamless fallback to tx-langgraph-engine
  return safeFetch<TherapeuticDesignResponse>(`${LANGGRAPH_ENGINE}/api/therapeutic/design`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

// ─── 8. TX GATEWAY — GET /api/tx/candidates/:task_id ────────────────────────
export async function getCandidatesViaGateway(
  taskId: string,
): Promise<ApiResult<{ candidates: Guide[] }>> {
  return safeFetch(`${TX_GATEWAY}/api/tx/candidates/${taskId}`);
}

// ─── 9. TX QUANTUM ENGINE — POST /api/tx-quantum/repair-predict ───────────────
/**
 * Calls the PennyLane 6-qubit Hybrid QNN to predict repair outcome probabilities
 * for a specific guide at its cut-site context.
 */
export async function predictRepairOutcome(
  req: RepairPredictRequest,
): Promise<ApiResult<RepairPredictResponse>> {
  return safeFetch(`${QUANTUM_ENGINE}/api/tx-quantum/repair-predict`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

// ─── 10. TX QUANTUM ENGINE — POST /api/tx-quantum/score-grna ──────────────────
/**
 * QSVM quantum kernel similarity scoring for a guide against the validated
 * reference database. Returns quantum_similarity [0.0, 1.0].
 */
export async function scoreGuideQuantum(
  guideSequence: string,
): Promise<ApiResult<{ quantum_similarity: number; confidence: number }>> {
  return safeFetch(`${QUANTUM_ENGINE}/api/tx-quantum/score-grna`, {
    method: "POST",
    body: JSON.stringify({ guide_sequence: guideSequence }),
  });
}

// ─── 11. NCBI ENTREZ — Gene search (esearch + esummary) ──────────────────────
/**
 * Searches NCBI Gene by query string (e.g. "KRAS human", "EGFR Homo sapiens").
 * Returns the top 5 matching gene summaries.
 */
export async function searchNcbiGene(query: string): Promise<ApiResult<NcbiGeneResult[]>> {
  const apiKeyParam = NCBI_API_KEY ? `&api_key=${NCBI_API_KEY}` : "";
  
  // Step 1 — esearch: get list of gene IDs
  const searchRes = await safeFetch<{ esearchresult: { idlist: string[] } }>(
    `${NCBI_BASE}/esearch.fcgi?db=gene&term=${encodeURIComponent(query)}&retmax=5&retmode=json${apiKeyParam}`,
  );
  if (!searchRes.ok) return searchRes;
  const ids = searchRes.data.esearchresult.idlist;
  if (ids.length === 0) return { ok: true, data: [] };

  // Step 2 — esummary: fetch human-readable summaries for those IDs
  const summaryRes = await safeFetch<{ result: Record<string, Record<string, string>> }>(
    `${NCBI_BASE}/esummary.fcgi?db=gene&id=${ids.join(",")}&retmode=json${apiKeyParam}`,
  );
  if (!summaryRes.ok) return summaryRes;

  const result = summaryRes.data.result;
  const genes: NcbiGeneResult[] = ids
    .filter((id) => id in result)
    .map((id) => {
      const g = result[id];
      return {
        gene_id:          id,
        symbol:           (g["nomenclaturesymbol"] || g["name"] || "").toString(),
        full_name:        (g["description"] || "").toString(),
        organism:         (g["organism"]?.["scientificname"] || "").toString(),
        chromosome:       (g["chromosome"] || "").toString(),
        refseq_accession: (g["otheraliases"] || "").toString().split(",")[0]?.trim() || "",
        description:      (g["summary"] || "No summary available.").toString().slice(0, 300),
      };
    });

  return { ok: true, data: genes };
}

// ─── 12. NCBI ENTREZ — Fetch gene FASTA sequence via efetch ──────────────────
/**
 * Fetches the mRNA/CDS FASTA sequence for a given NCBI Gene ID.
 * Returns the raw FASTA string.
 */
export async function fetchNcbiFasta(geneId: string, geneSymbol?: string): Promise<ApiResult<string>> {
  const apiKeyParam = NCBI_API_KEY ? `&api_key=${NCBI_API_KEY}` : "";
  try {
    // Prefer RefSeq mRNA FASTA from nuccore when gene symbol is known
    if (geneSymbol) {
      const nuccoreSearch = await safeFetch<{ esearchresult: { idlist: string[] } }>(
        `${NCBI_BASE}/esearch.fcgi?db=nuccore&term=${encodeURIComponent(geneSymbol)}[Gene]+AND+refseq[filter]+AND+biomol_mrna[PROP]&retmax=1&retmode=json${apiKeyParam}`,
      );
      const nucId = nuccoreSearch.ok ? nuccoreSearch.data.esearchresult.idlist[0] : undefined;
      if (nucId) {
        const nucRes = await fetch(
          `${NCBI_BASE}/efetch.fcgi?db=nuccore&id=${nucId}&rettype=fasta&retmode=text${apiKeyParam}`,
        );
        if (nucRes.ok) {
          const nucText = await nucRes.text();
          if (nucText.trim().startsWith(">")) {
            return { ok: true, data: nucText };
          }
        }
      }
    }

    const res = await fetch(
      `${NCBI_BASE}/efetch.fcgi?db=gene&id=${geneId}&rettype=fasta&retmode=text${apiKeyParam}`,
    );
    if (!res.ok) return { ok: false, error: `NCBI efetch HTTP ${res.status}` };
    const text = await res.text();
    if (!text.trim().startsWith(">")) {
      return { ok: false, error: "NCBI response did not contain FASTA sequence" };
    }
    return { ok: true, data: text };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : String(err) };
  }
}

export interface AssistantQueryRequest {
  question: string;
  gene: string;
  selected_guide?: Guide | null;
  guides?: Guide[];
  simulation?: Record<string, unknown> | null;
  history?: Array<{ from: string; text: string }>;
}

export async function askTxAssistant(
  req: AssistantQueryRequest,
): Promise<ApiResult<{ answer: string; source: string }>> {
  return safeFetch(`${LANGGRAPH_ENGINE}/api/tx/assistant`, {
    method: "POST",
    body: JSON.stringify(req),
  });
}

// ─── 13. CONVENIENCE — Full NCBI + Pipeline flow ─────────────────────────────
/**
 * High-level helper used by /setup route:
 *  1. Searches NCBI for the gene
 *  2. Fetches the FASTA
 *  3. Fires the tx-gateway design request
 * Returns the TherapeuticDesignResponse or an error.
 */
export async function runFullCrisprDesign(
  geneQuery: string,
  opts: Partial<TherapeuticDesignRequest> = {},
): Promise<ApiResult<TherapeuticDesignResponse>> {
  let geneSymbol = geneQuery;
  let geneSequence = opts.gene_sequence;

  // Only query NCBI if sequence wasn't provided directly (e.g. via upload/paste)
  if (!geneSequence) {
    const geneRes = await searchNcbiGene(geneQuery);
    if (geneRes.ok && geneRes.data.length > 0) {
      const gene = geneRes.data[0];
      geneSymbol = gene.symbol;
      const fastaRes = await fetchNcbiFasta(gene.gene_id, gene.symbol);
      if (fastaRes.ok) {
        geneSequence = fastaRes.data;
      }
    }
  }

  const taskId = `tx-${Date.now()}-${Math.floor(Math.random() * 10000)}`;
  const payload: TherapeuticDesignRequest = {
    oncogene: geneSymbol || "Target",
    gene_sequence: geneSequence,
    disease_probability: opts.disease_probability ?? 0.9,
    task_id: taskId,
    disease_category: opts.disease_category ?? "oncology",
    delivery_mode: opts.delivery_mode ?? "LNP",
    nuclease_mode: opts.nuclease_mode ?? "single",
    nuclease: opts.nuclease ?? "SpCas9",
    modality: opts.modality ?? "KO",
  };

  return designViaGateway(payload);
}
