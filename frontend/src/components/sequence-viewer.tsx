import { useState } from "react";
import { ChevronDown, Crosshair, Info, Scissors, ZoomIn, ZoomOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { sequenceBlocks, type Guide } from "@/lib/crispr-data";
import { cn } from "@/lib/utils";

const WINDOW_SIZES = [140, 220, 300] as const;

function complementDna(seq: string): string {
  return seq
    .toUpperCase()
    .replace(/[ATCG]/g, (b) => ({ A: "T", T: "A", C: "G", G: "C" }[b] ?? b));
}

export function SequenceViewer({
  selected,
  geneLabel = "Target",
}: {
  selected: Guide;
  geneLabel?: string;
}) {
  const [zoomIdx, setZoomIdx] = useState<number>(1);
  const [showKey, setShowKey] = useState<boolean>(false);

  const windowBp = WINDOW_SIZES[zoomIdx] ?? 220;
  const halfBefore = Math.round(windowBp * 0.45);
  const halfAfter = windowBp - halfBefore;

  const guideSeq = (selected.sequence || "GAGCTGCTGGAGGAGGAGAA").toUpperCase();
  const pamSeq = (selected.pam || "NGG").toUpperCase();
  const cutOffset = Math.max(0, guideSeq.length - 3);
  const zoneStart = Math.max(0, guideSeq.length - 6);

  const upstreamGuide = guideSeq.slice(0, zoneStart);
  const cutLeft = guideSeq.slice(zoneStart, cutOffset);
  const cutRight = guideSeq.slice(cutOffset);

  const exonLabel = String(selected.exon || "").toLowerCase().startsWith("exon")
    ? selected.exon
    : `Exon ${selected.exon || 1}`;

  const blockCount = zoomIdx === 0 ? 3 : zoomIdx === 1 ? 5 : 7;
  const flankLeft = sequenceBlocks.slice(0, blockCount);
  const flankRight = sequenceBlocks.slice(9, 9 + blockCount);

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-card">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3">
        <div>
          <p className="text-sm font-semibold">{geneLabel} genomic context</p>
          <p className="text-xs text-muted-foreground">
            Chromosome coordinates · {exonLabel} ·{" "}
            {selected.strand === "+" ? "+ Sense strand" : "- Antisense strand"}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <Button
            variant="ghost"
            size="icon"
            aria-label="Zoom out"
            disabled={zoomIdx >= WINDOW_SIZES.length - 1}
            onClick={() => setZoomIdx((i) => Math.min(WINDOW_SIZES.length - 1, i + 1))}
          >
            <ZoomOut />
          </Button>
          <span className="w-12 text-center text-xs text-muted-foreground">{windowBp} bp</span>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Zoom in"
            disabled={zoomIdx <= 0}
            onClick={() => setZoomIdx((i) => Math.max(0, i - 1))}
          >
            <ZoomIn />
          </Button>
          <Button variant="outline" size="sm" onClick={() => setZoomIdx(1)}>
            <Crosshair /> Center
          </Button>
          <Button
            variant={showKey ? "secondary" : "outline"}
            size="sm"
            aria-expanded={showKey}
            onClick={() => setShowKey((open) => !open)}
          >
            <Info />
            Key
            <ChevronDown
              className={cn("size-3.5 transition-transform duration-200", showKey && "rotate-180")}
            />
          </Button>
        </div>
      </div>

      {/* Collapsible Sequence Key */}
      {showKey && (
        <div className="grid gap-3 border-b border-border bg-muted/25 px-4 py-3 text-xs sm:grid-cols-3">
          <div className="flex items-start gap-2.5">
            <span className="mt-0.5 inline-flex shrink-0 items-center gap-1 rounded-sm border border-destructive/30 bg-destructive-soft px-1.5 py-0.5 font-mono text-[11px] font-semibold text-destructive">
              <Scissors className="size-2.5" />
              <span className="line-through">ATCG</span>
            </span>
            <div>
              <p className="font-medium text-foreground">Cut / Cleavage Zone (–3 bp)</p>
              <p className="text-[11px] leading-4 text-muted-foreground">
                Cas9 breaks both strands 3 bp upstream of PAM, disrupting or editing these bases.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <span className="mt-0.5 shrink-0 rounded-sm bg-primary-soft px-1.5 py-0.5 font-mono text-[11px] font-semibold text-primary">
              ATCG
            </span>
            <div>
              <p className="font-medium text-foreground">Target Protospacer (20 bp)</p>
              <p className="text-[11px] leading-4 text-muted-foreground">
                DNA sequence matched by the guide RNA to anchor Cas9.
              </p>
            </div>
          </div>

          <div className="flex items-start gap-2.5">
            <span className="mt-0.5 shrink-0 rounded-sm bg-warning-soft px-1.5 py-0.5 font-mono text-[11px] font-bold text-warning-foreground">
              {pamSeq}
            </span>
            <div>
              <p className="font-medium text-foreground">PAM Site ({pamSeq})</p>
              <p className="text-[11px] leading-4 text-muted-foreground">
                Required 3 bp recognition motif for Cas9 binding (not cut directly).
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Sequence & Cut-Site Track */}
      <div className="relative overflow-x-auto p-5">
        <div className="mb-4 flex min-w-[850px] items-center">
          <span className="w-20 shrink-0 text-xs text-muted-foreground">
            {Math.max(1, (selected.position || 50000) - halfBefore).toLocaleString()}
          </span>
          <div className="relative h-8 flex-1 border-y border-border bg-muted/35">
            <div className="absolute left-[28%] top-0 h-full w-[34%] bg-primary/10" />
            <div className="absolute left-[51%] top-0 h-full w-0.5 bg-destructive" />
            <span className="absolute left-[29%] top-1.5 text-[10px] font-semibold text-primary">
              TARGET ZONE ({exonLabel.toUpperCase()})
            </span>
            <span className="absolute left-[52%] top-1.5 inline-flex items-center gap-1 rounded bg-destructive-soft px-1.5 py-0.5 text-[10px] font-semibold text-destructive">
              <Scissors className="size-2.5" /> CUT SITE (–3 bp)
            </span>
          </div>
          <span className="ml-3 text-xs text-muted-foreground">
            {((selected.position || 50000) + halfAfter).toLocaleString()}
          </span>
        </div>

        <div className="grid min-w-[850px] grid-cols-[4.5rem_1fr] items-center gap-y-3 font-mono text-xs">
          {/* 5' Sense Strand */}
          <span className="text-muted-foreground">5′ DNA</span>
          <div className="flex flex-wrap items-center gap-1.5 leading-6">
            <span className="text-muted-foreground">… {flankLeft.join(" ")}</span>
            <span className="rounded-sm bg-primary-soft px-1.5 py-0.5 font-semibold text-primary">
              {upstreamGuide}
            </span>
            <span
              title="Cleavage / excision zone (–3 bp upstream of PAM)"
              className="inline-flex items-center rounded-sm border border-destructive/30 bg-destructive-soft px-1 py-0.5 font-semibold text-destructive"
            >
              <span className="line-through">{cutLeft}</span>
              <span
                aria-label="Double-strand cut position"
                className="mx-1 inline-flex items-center gap-0.5 rounded bg-destructive px-1 text-[10px] font-bold text-destructive-foreground no-underline"
              >
                <Scissors className="size-2.5" />
              </span>
              <span className="line-through">{cutRight}</span>
            </span>
            <span className="rounded-sm bg-warning-soft px-1.5 py-0.5 font-bold text-warning-foreground">
              {pamSeq}
            </span>
            <span className="text-muted-foreground">{flankRight.join(" ")} …</span>
          </div>

          {/* Guide RNA Alignment */}
          <span className="font-sans text-muted-foreground">Guide</span>
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex items-center overflow-hidden rounded-sm border border-primary/40 bg-primary-soft">
              <span className="px-2 py-1 font-semibold text-primary">{upstreamGuide}</span>
              <span className="inline-flex items-center border-l border-destructive/30 bg-destructive-soft px-1.5 py-1 font-semibold text-destructive">
                <span className="line-through">{cutLeft}</span>
                <span className="mx-1 inline-flex items-center gap-0.5 rounded bg-destructive px-1 text-[10px] font-bold text-destructive-foreground">
                  <Scissors className="size-2.5" /> CUT
                </span>
                <span className="line-through">{cutRight}</span>
              </span>
            </div>
            <span className="rounded-sm bg-foreground px-2 py-1 font-bold text-background">
              {pamSeq}
            </span>
            <span className="font-sans text-xs text-muted-foreground">
              {selected.id} · {selected.strand === "+" ? "+ Sense" : "- Antisense"} · Cleavage: –3 bp blunt cut
            </span>
          </div>

          {/* 3' Antisense Strand */}
          <span className="text-muted-foreground">3′ DNA</span>
          <div className="flex flex-wrap items-center gap-1.5 leading-6 text-muted-foreground">
            <span>… {flankLeft.map(complementDna).join(" ")}</span>
            <span className="rounded-sm bg-primary-soft/60 px-1.5 py-0.5 text-primary/80">
              {complementDna(upstreamGuide)}
            </span>
            <span className="inline-flex items-center rounded-sm border border-destructive/25 bg-destructive-soft/80 px-1 py-0.5 text-destructive">
              <span className="line-through">{complementDna(cutLeft)}</span>
              <span className="mx-1 inline-block h-3.5 w-0.5 bg-destructive" />
              <span className="line-through">{complementDna(cutRight)}</span>
            </span>
            <span className="rounded-sm bg-warning-soft/70 px-1.5 py-0.5 text-warning-foreground/80">
              {complementDna(pamSeq)}
            </span>
            <span>{flankRight.map(complementDna).join(" ")} …</span>
          </div>
        </div>
      </div>

      {/* Compact Footer */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border bg-muted/20 px-4 py-2 text-xs text-muted-foreground">
        <span>
          Click <strong className="font-medium text-foreground">Key</strong> above to toggle sequence color definitions.
        </span>
        <span className="font-medium text-foreground">
          Selected Cut: pos {selected.position?.toLocaleString() ?? "—"} ({exonLabel})
        </span>
      </div>
    </div>
  );
}
