/**
 * use-crispr.ts — React Query hooks for the SchrodingTx backend
 * =============================================================
 * Drop-in hooks for every route page.
 * All hooks return standard TanStack Query shapes (data, isLoading, error).
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, useEffect, useRef } from "react";
import {
  checkCrisprEngineHealth,
  searchNcbiGene,
  fetchNcbiFasta,
  predictGuideActivity,
  orchestrateTherapeuticDesign,
  getPipelineStatus,
  getPipelineResult,
  streamPipelineProgress,
  designViaGateway,
  getCandidatesViaGateway,
  predictRepairOutcome,
  scoreGuideQuantum,
  runFullCrisprDesign,
  type TherapeuticDesignRequest,
  type RepairPredictRequest,
} from "../lib/api";

// ─── Query keys ────────────────────────────────────────────────────────────────
export const KEYS = {
  health:        ["crispr-engine", "health"] as const,
  ncbiGene:      (q: string) => ["ncbi", "gene", q] as const,
  ncbiFasta:     (id: string) => ["ncbi", "fasta", id] as const,
  pipelineStatus:(taskId: string) => ["pipeline", "status", taskId] as const,
  pipelineResult:(taskId: string) => ["pipeline", "result", taskId] as const,
  candidates:    (taskId: string) => ["gateway", "candidates", taskId] as const,
};

// ─── 1. Backend health check ───────────────────────────────────────────────────
export function useCrisprEngineHealth() {
  return useQuery({
    queryKey: KEYS.health,
    queryFn: checkCrisprEngineHealth,
    refetchInterval: 30_000,   // poll every 30 s
    retry: 2,
  });
}

// ─── 2. NCBI gene search ───────────────────────────────────────────────────────
export function useNcbiGeneSearch(query: string) {
  return useQuery({
    queryKey: KEYS.ncbiGene(query),
    queryFn: () => searchNcbiGene(query),
    enabled: query.trim().length >= 2,
    staleTime: 5 * 60_000,   // NCBI results are stable — cache 5 min
    select: (res) => (res.ok ? res.data : []),
  });
}

// ─── 3. NCBI FASTA fetch ───────────────────────────────────────────────────────
export function useNcbiFasta(geneId: string | null) {
  return useQuery({
    queryKey: KEYS.ncbiFasta(geneId ?? ""),
    queryFn: () => fetchNcbiFasta(geneId!),
    enabled: !!geneId,
    staleTime: 10 * 60_000,
    select: (res) => (res.ok ? res.data : null),
  });
}

// ─── 4. On-target activity scoring mutation ────────────────────────────────────
/** Call with an array of 23 bp strings (20 bp guide + 3 bp PAM). */
export function usePredictActivity() {
  return useMutation({
    mutationFn: (sequences: string[]) => predictGuideActivity(sequences),
  });
}

// ─── 5. Repair outcome prediction mutation ─────────────────────────────────────
export function usePredictRepairOutcome() {
  return useMutation({
    mutationFn: (req: RepairPredictRequest) => predictRepairOutcome(req),
  });
}

// ─── 6. Quantum guide scoring mutation ────────────────────────────────────────
export function useScoreGuideQuantum() {
  return useMutation({
    mutationFn: (guideSequence: string) => scoreGuideQuantum(guideSequence),
  });
}

// ─── 7. Launch pipeline via LangGraph engine ──────────────────────────────────
export function useOrchestratePipeline() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: TherapeuticDesignRequest) => orchestrateTherapeuticDesign(req),
    onSuccess: (data) => {
      if (data.ok) {
        // Pre-warm status polling immediately
        qc.invalidateQueries({ queryKey: KEYS.pipelineStatus(data.data.task_id) });
      }
    },
  });
}

// ─── 8. Poll pipeline status ───────────────────────────────────────────────────
export function usePipelineStatus(taskId: string | null, enabled = true) {
  return useQuery({
    queryKey: KEYS.pipelineStatus(taskId ?? ""),
    queryFn: () => getPipelineStatus(taskId!),
    enabled: !!taskId && enabled,
    refetchInterval: (query) => {
      // Stop polling once done or errored
      const data = query.state.data;
      if (data?.ok && (data.data.status === "done" || data.data.status === "error")) return false;
      return 2_000;
    },
    select: (res) => (res.ok ? res.data : null),
  });
}

// ─── 9. Fetch final pipeline result ───────────────────────────────────────────
export function usePipelineResult(taskId: string | null) {
  return useQuery({
    queryKey: KEYS.pipelineResult(taskId ?? ""),
    queryFn: () => getPipelineResult(taskId!),
    enabled: !!taskId,
    staleTime: Infinity,   // Results are immutable once produced
    select: (res) => (res.ok ? res.data : null),
  });
}

// ─── 10. Fetch candidates via gateway ─────────────────────────────────────────
export function useCandidatesFromGateway(taskId: string | null) {
  return useQuery({
    queryKey: KEYS.candidates(taskId ?? ""),
    queryFn: () => getCandidatesViaGateway(taskId!),
    enabled: !!taskId,
    select: (res) => (res.ok ? res.data.candidates : []),
  });
}

// ─── 11. Design via gateway mutation ──────────────────────────────────────────
export function useDesignViaGateway() {
  return useMutation({
    mutationFn: (req: TherapeuticDesignRequest) => designViaGateway(req),
  });
}

// ─── 12. High-level: Full design flow mutation ────────────────────────────────
export function useRunFullCrisprDesign() {
  return useMutation({
    mutationFn: ({
      geneQuery,
      opts,
    }: {
      geneQuery: string;
      opts?: Partial<TherapeuticDesignRequest>;
    }) => runFullCrisprDesign(geneQuery, opts),
  });
}

// ─── 13. SSE streaming hook ───────────────────────────────────────────────────
/**
 * useStreamPipeline — opens an SSE connection to stream live node progress.
 * Returns { events, isStreaming, error }.
 * Pass taskId=null to skip.
 */
export interface StreamEvent {
  node?: string;
  progress_pct?: number;
  message?: string;
  status?: string;
}

export function useStreamPipeline(taskId: string | null) {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamError, setStreamError] = useState<string | null>(null);
  const stopRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (!taskId) return;

    setEvents([]);
    setIsStreaming(true);
    setStreamError(null);

    stopRef.current = streamPipelineProgress(
      taskId,
      (event) => {
        setEvents((prev) => [...prev, event]);
        if (event.status === "done" || event.status === "error") {
          setIsStreaming(false);
          stopRef.current?.();
        }
      },
      (err) => {
        console.error("[SSE] stream error", err);
        setStreamError("Pipeline stream disconnected.");
        setIsStreaming(false);
      },
    );

    return () => {
      stopRef.current?.();
      setIsStreaming(false);
    };
  }, [taskId]);

  return { events, isStreaming, streamError };
}
