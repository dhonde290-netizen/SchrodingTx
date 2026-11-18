import { Crosshair, ZoomIn, ZoomOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { sequenceBlocks, type Guide } from "@/lib/crispr-data";
import { cn } from "@/lib/utils";

export function SequenceViewer({
  selected,
  geneLabel = "Target",
}: {
  selected: Guide;
  geneLabel?: string;
}) {
  return (
    <div className="overflow-hidden rounded-lg border border-border bg-card">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3">
        <div>
          <p className="text-sm font-semibold">{geneLabel} genomic context</p>
          <p className="text-xs text-muted-foreground">
            Chromosome coordinates · {String(selected.exon || "").toLowerCase().startsWith("exon") ? selected.exon : `Exon ${selected.exon || 1}`} · {selected.strand === "+" ? "+ Sense strand" : "- Antisense strand"}
          </p>
        </div>
        <div className="flex items-center gap-1">
          <Button variant="ghost" size="icon" aria-label="Zoom out">
            <ZoomOut />
          </Button>
          <span className="w-12 text-center text-xs text-muted-foreground">220 bp</span>
          <Button variant="ghost" size="icon" aria-label="Zoom in">
            <ZoomIn />
          </Button>
          <Button variant="outline" size="sm">
            <Crosshair /> Center
          </Button>
        </div>
      </div>
      <div className="relative overflow-x-auto p-5">
        <div className="mb-3 flex min-w-[850px] items-center">
          <span className="w-20 shrink-0 text-xs text-muted-foreground">
            {Math.max(1, (selected.position || 50000) - 100).toLocaleString()}
          </span>
          <div className="relative h-8 flex-1 border-y border-border bg-muted/35">
            <div className="absolute left-[28%] top-0 h-full w-[33%] bg-primary/10" />
            <div className="absolute left-[44%] top-0 h-full w-px bg-primary" />
            <span className="absolute left-[29%] top-1.5 text-[10px] font-semibold text-primary">
              TARGET ZONE ({String(selected.exon || "").toLowerCase().startsWith("exon") ? selected.exon.toUpperCase() : `EXON ${selected.exon || 1}`})
            </span>
          </div>
          <span className="ml-3 text-xs text-muted-foreground">
            {((selected.position || 50000) + 120).toLocaleString()}
          </span>
        </div>
        <div className="grid min-w-[850px] grid-cols-[4.5rem_1fr] gap-y-3 font-mono text-xs">
          <span className="pt-1 text-muted-foreground">5′ DNA</span>
          <div className="flex flex-wrap gap-x-3 gap-y-2">
            {sequenceBlocks.map((block, index) => (
              <span
                key={`${block}-${index}`}
                className={cn(
                  "rounded-sm px-1 py-0.5",
                  index >= 5 && index <= 7
                    ? "bg-primary-soft text-primary font-semibold"
                    : index === 8
                    ? "bg-warning-soft text-warning-foreground font-bold"
                    : "text-foreground"
                )}
              >
                {block}
              </span>
            ))}
          </div>

          <span className="pt-1 font-sans text-muted-foreground">Guide</span>
          <div className="flex items-center gap-3">
            <span className="rounded-sm border border-primary bg-primary-soft px-2.5 py-1 font-semibold text-primary">
              {selected.sequence}
            </span>
            <span className="rounded-sm bg-foreground px-2 py-1 font-bold text-background">
              {selected.pam || "NGG"}
            </span>
            <span className="font-sans text-xs text-muted-foreground">
              {selected.id} · {selected.strand === "+" ? "+ Sense" : "- Antisense"} strand · Cleavage: –3 bp blunt cut
            </span>
          </div>

          <span className="pt-1 text-muted-foreground">3′ DNA</span>
          <div className="flex flex-wrap gap-x-3 gap-y-2 text-muted-foreground">
            {sequenceBlocks
              .slice()
              .reverse()
              .map((block, index) => (
                <span key={`${block}-rev-${index}`} className="px-1 py-0.5">
                  {block
                    .replaceAll("A", "t")
                    .replaceAll("T", "a")
                    .replaceAll("C", "g")
                    .replaceAll("G", "c")
                    .toUpperCase()}
                </span>
              ))}
          </div>
        </div>
      </div>
      <div className="flex flex-wrap gap-4 border-t border-border bg-muted/25 px-4 py-2 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <i className="size-2.5 rounded-sm bg-primary/20" />
          Target Protospacer (20bp)
        </span>
        <span className="flex items-center gap-1.5">
          <i className="size-2.5 rounded-sm bg-warning-soft" />
          PAM Site ({selected.pam || "NGG"})
        </span>
        <span className="ml-auto font-medium text-foreground">
          Selected Cut: pos {selected.position?.toLocaleString() ?? "—"} (Exon {selected.exon})
        </span>
      </div>
    </div>
  );
}
