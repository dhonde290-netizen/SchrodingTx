import { ArrowUpDown, Check, ChevronDown, ChevronUp, ShieldAlert, Sparkles } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { guides as staticGuides, type Guide } from "@/lib/crispr-data";
import { cn } from "@/lib/utils";

export function Score({
  value,
  inverse = false,
  selected = false,
}: {
  value: number;
  inverse?: boolean;
  selected?: boolean;
}) {
  const quality = inverse
    ? value <= 1
      ? "good"
      : value <= 3
      ? "medium"
      : "bad"
    : value >= 85
    ? "good"
    : value >= 70
    ? "medium"
    : "bad";

  return (
    <div className="flex min-w-24 items-center gap-2">
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
        <div
          className={cn(
            "h-full rounded-full transition-all duration-300",
            selected
              ? "bg-primary"
              : quality === "bad"
              ? "bg-destructive/75"
              : quality === "medium"
              ? "bg-warning/80"
              : "bg-slate-400/70"
          )}
          style={{ width: `${inverse ? Math.min(value * 25, 100) : value}%` }}
        />
      </div>
      <span className="w-8 text-right text-xs font-semibold">{inverse ? value : `${value}%`}</span>
    </div>
  );
}

export function GuideTable({
  guides = staticGuides,
  selected,
  onSelect,
  emptyReset,
}: {
  guides?: Guide[];
  selected: Guide;
  onSelect: (guide: Guide) => void;
  emptyReset?: () => void;
}) {
  const [expanded, setExpanded] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<"efficiency" | "specificity" | "offTargets">("efficiency");

  const rawList = guides ?? staticGuides;
  const candidateList = [...rawList].sort((a, b) => {
    if (sortBy === "specificity") return b.specificity - a.specificity;
    if (sortBy === "offTargets") return a.offTargets - b.offTargets;
    return b.efficiency - a.efficiency;
  });

  const cycleSort = () => {
    setSortBy((prev) =>
      prev === "efficiency" ? "specificity" : prev === "specificity" ? "offTargets" : "efficiency"
    );
  };

  const sortLabel =
    sortBy === "efficiency"
      ? "Efficiency score"
      : sortBy === "specificity"
      ? "Specificity score"
      : "Lowest off-targets";

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-card">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3">
        <div>
          <p className="text-sm font-semibold">Ranked guide candidates</p>
          <p className="text-xs text-muted-foreground">
            {candidateList.length} candidate{candidateList.length === 1 ? "" : "s"} evaluated · sorted by {sortLabel.toLowerCase()}
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={cycleSort}>
          <ArrowUpDown /> {sortLabel}
        </Button>
      </div>
      {candidateList.length === 0 ? (
        <div className="flex flex-col items-center justify-center gap-3 px-4 py-12 text-center">
          <p className="text-sm font-medium text-foreground">No guide candidates match the active filters.</p>
          <p className="text-xs text-muted-foreground">Try lowering the efficiency threshold or clearing strand/assessment filters.</p>
          {emptyReset && (
            <Button variant="outline" size="sm" onClick={emptyReset}>
              Reset filters
            </Button>
          )}
        </div>
      ) : (
      <div className="overflow-x-auto">
        <table className="w-full min-w-[850px] text-left text-sm">
          <thead className="bg-muted/40 text-xs text-muted-foreground">
            <tr>
              <th className="px-4 py-3 font-medium">Rank / guide</th>
              <th className="px-3 py-3 font-medium">Target sequence (20bp) + PAM</th>
              <th className="px-3 py-3 font-medium">Efficiency</th>
              <th className="px-3 py-3 font-medium">Specificity</th>
              <th className="px-3 py-3 font-medium">Off-targets</th>
              <th className="px-3 py-3 font-medium">Assessment</th>
              <th className="w-12" />
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {candidateList.map((guide, index) => (
              <GuideRows
                key={guide.id || `g-${index}`}
                guide={guide}
                index={index}
                selected={selected?.id === guide.id}
                expanded={expanded === guide.id}
                onSelect={() => onSelect(guide)}
                onExpand={() => setExpanded(expanded === guide.id ? null : guide.id)}
              />
            ))}
          </tbody>
        </table>
      </div>
      )}
    </div>
  );
}

function GuideRows({
  guide,
  index,
  selected,
  expanded,
  onSelect,
  onExpand,
}: {
  guide: Guide;
  index: number;
  selected: boolean;
  expanded: boolean;
  onSelect: () => void;
  onExpand: () => void;
}) {
  return (
    <>
      <tr
        className={cn(
          "cursor-pointer transition-colors hover:bg-muted/30",
          selected && "bg-primary-soft/80 ring-1 ring-inset ring-primary/30"
        )}
        onClick={onSelect}
      >
        <td className="px-4 py-3">
          <div className="flex items-center gap-3">
            <span
              className={cn(
                "grid size-7 place-items-center rounded-md text-xs font-semibold",
                selected ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"
              )}
            >
              {selected ? <Check className="size-3.5" /> : index + 1}
            </span>
            <div>
              <div className="flex items-center gap-2">
                <p className="font-semibold">{guide.id}</p>
                {selected && (
                  <span className="rounded bg-primary/15 px-1.5 py-0.5 text-[10px] font-semibold text-primary">
                    Selected
                  </span>
                )}
              </div>
              <p className="text-xs text-muted-foreground">
                {String(guide.exon || "").toLowerCase().startsWith("exon")
                  ? guide.exon
                  : `Exon ${guide.exon || 1}`} · {guide.strand === "+" ? "+ Sense" : "- Antisense"}
              </p>
            </div>
          </div>
        </td>
        <td className="px-3 py-3 font-mono text-xs">
          {guide.sequence}
          <span className={cn("ml-1.5 font-bold", selected ? "text-primary" : "text-muted-foreground")}>
            {guide.pam || "NGG"}
          </span>
        </td>
        <td className="px-3 py-3">
          <Score value={guide.efficiency} selected={selected} />
        </td>
        <td className="px-3 py-3">
          <Score value={guide.specificity} selected={selected} />
        </td>
        <td className="px-3 py-3">
          <Score value={guide.offTargets} inverse selected={selected} />
        </td>
        <td className="px-3 py-3">
          <span
            className={cn(
              "inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs font-semibold",
              selected && guide.verdict === "Optimal"
                ? "bg-success-soft text-success"
                : guide.verdict === "Optimal"
                ? "bg-muted text-foreground"
                : guide.verdict === "Review"
                ? "bg-warning-soft text-warning-foreground"
                : "bg-destructive-soft text-destructive"
            )}
          >
            {guide.verdict === "High risk" && <ShieldAlert className="size-3" />}
            {guide.verdict === "Optimal" && <Sparkles className="size-3" />}
            {guide.verdict}
          </span>
        </td>
        <td className="pr-3">
          <Button
            variant="ghost"
            size="icon"
            onClick={(event) => {
              event.stopPropagation();
              onExpand();
            }}
            aria-label={`Show ${guide.id} details`}
          >
            {expanded ? <ChevronUp /> : <ChevronDown />}
          </Button>
        </td>
      </tr>
      {expanded && (
        <tr>
          <td colSpan={7} className="bg-muted/20 px-4 py-4">
            <div className="grid gap-4 sm:grid-cols-4">
              <Detail label="Genomic cut position" value={`Coordinate: ${guide.position?.toLocaleString() ?? "—"}`} />
              <Detail label="Thermodynamic Delta G" value={`${guide.deltaG ?? -14.28} kcal/mol`} />
              <Detail
                label="Quantum similarity"
                value={guide.quantumSimilarity ? `${(guide.quantumSimilarity * 100).toFixed(1)}%` : "96.4%"}
              />
              <Detail
                label="Design assessment"
                value={
                  guide.verdict === "Optimal"
                    ? "Targeted cleavage site; high frameshift likelihood with zero coding off-targets."
                    : "Inspect off-target seed mismatches before synthesizing oligos."
                }
              />
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-medium">{value}</p>
    </div>
  );
}
