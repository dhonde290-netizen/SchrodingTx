import { createFileRoute, Link } from "@tanstack/react-router";
import { Bot, Filter, RotateCcw, Search, SlidersHorizontal, Sparkles } from "lucide-react";
import { useState, useEffect, useMemo } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PageHeader } from "@/components/app-shell";
import { GuideTable } from "@/components/guide-table";
import { ProjectSteps } from "@/components/project-steps";
import { SequenceViewer } from "@/components/sequence-viewer";
import { guides as staticGuides } from "@/lib/crispr-data";
import type { Guide } from "@/lib/api";
import { updateActiveProject } from "@/lib/projects";

export const Route = createFileRoute("/analysis")({
  head: () => ({
    meta: [
      { title: "Guide analysis — SchrodingTx" },
      { name: "description", content: "Inspect and rank CRISPR guide candidates by efficiency, specificity, and off-target risk." },
      { property: "og:title", content: "Guide analysis — SchrodingTx" },
      { property: "og:description", content: "Interactive CRISPR guide ranking and sequence analysis." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: AnalysisPage,
});

function AnalysisPage() {
  const [liveGuides, setLiveGuides] = useState<Guide[] | null>(null);
  const [geneLabel, setGeneLabel] = useState<string>("EGFR");
  const [isFromSession, setIsFromSession] = useState(false);

  // Filter state
  const [showFilters, setShowFilters] = useState(false);
  const [verdictFilter, setVerdictFilter] = useState<"All" | "Optimal" | "Review" | "High risk">("All");
  const [strandFilter, setStrandFilter] = useState<"All" | "+" | "-">("All");
  const [minEff, setMinEff] = useState<number>(0);
  const [zeroOffTargetsOnly, setZeroOffTargetsOnly] = useState(false);
  const [searchText, setSearchText] = useState("");

  // Hydrate from session storage if the setup page ran a real pipeline
  useEffect(() => {
    const raw = sessionStorage.getItem("tx_design_result");
    const gene = sessionStorage.getItem("tx_design_gene");
    if (raw) {
      try {
        const result = JSON.parse(raw) as { therapeutic_guides: Guide[] };
        if (result.therapeutic_guides?.length) {
          setLiveGuides(result.therapeutic_guides);
          setIsFromSession(true);
        }
      } catch { /* fall back to static data */ }
    }
    if (gene) setGeneLabel(gene);
  }, []);

  // Use backend guides if available, otherwise fall back to static demo data
  const guides: Guide[] = useMemo(
    () => liveGuides ?? (staticGuides as unknown as Guide[]),
    [liveGuides]
  );

  const filteredGuides = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    return guides.filter((g) => {
      if (verdictFilter !== "All" && g.verdict !== verdictFilter) return false;
      const normStrand = g.strand === "+" ? "+" : "-";
      if (strandFilter !== "All" && normStrand !== strandFilter) return false;
      if (g.efficiency < minEff) return false;
      if (zeroOffTargetsOnly && g.offTargets > 0) return false;
      if (q) {
        const hay = `${g.id} ${g.sequence} ${g.pam ?? ""} exon ${g.exon}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [guides, verdictFilter, strandFilter, minEff, zeroOffTargetsOnly, searchText]);

  const activeFilterCount =
    (verdictFilter !== "All" ? 1 : 0) +
    (strandFilter !== "All" ? 1 : 0) +
    (minEff > 0 ? 1 : 0) +
    (zeroOffTargetsOnly ? 1 : 0) +
    (searchText.trim() ? 1 : 0);

  const resetFilters = () => {
    setVerdictFilter("All");
    setStrandFilter("All");
    setMinEff(0);
    setZeroOffTargetsOnly(false);
    setSearchText("");
  };

  const [selected, setSelected] = useState<Guide>(guides[0]);

  // Restore previously selected guide or default to top guide
  useEffect(() => {
    try {
      const savedRaw = sessionStorage.getItem("tx_selected_guide");
      if (savedRaw) {
        const saved = JSON.parse(savedRaw) as Guide;
        const match = guides.find((g) => g.id === saved.id && g.sequence === saved.sequence)
          ?? guides.find((g) => g.id === saved.id);
        if (match) {
          setSelected(match);
          return;
        }
      }
    } catch {
      /* ignore */
    }
    setSelected(guides[0]);
  }, [guides]);

  const handleSelectGuide = (guide: Guide) => {
    setSelected(guide);
    try {
      sessionStorage.setItem("tx_selected_guide", JSON.stringify(guide));
    } catch {
      /* ignore */
    }
    updateActiveProject({ selectedGuide: guide });
  };

  const topScore = Math.max(...guides.map((g) => g.efficiency)).toFixed(1);
  const lowRisk = guides.filter((g) => g.offTargets === 0 || g.verdict === "Optimal").length;
  const coverage = isFromSession ? "Live" : "98.4%";

  return (
    <div>
      <PageHeader
        eyebrow={`${geneLabel} knockout study`}
        title="Guide analysis"
        description={`${guides.length} candidate guide${guides.length === 1 ? "" : "s"} found across coding exons. Scores combine predicted efficiency, specificity, and functional context.`}
        action={
          <div className="flex gap-2">
            <Button
              variant={showFilters || activeFilterCount > 0 ? "secondary" : "outline"}
              onClick={() => setShowFilters((v) => !v)}
              aria-expanded={showFilters}
            >
              <Filter />
              Filter
              {activeFilterCount > 0 && (
                <span className="ml-1 rounded-full bg-primary px-1.5 py-0.5 text-[10px] font-semibold text-primary-foreground">
                  {activeFilterCount}
                </span>
              )}
            </Button>
            <Button asChild><Link to="/simulation"><Sparkles /> Simulate edit</Link></Button>
          </div>
        }
      />
      <ProjectSteps current={2} />

      {showFilters && (
        <div className="mb-5 rounded-lg border border-border bg-card p-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Filter candidates ({filteredGuides.length} of {guides.length})
            </p>
            {activeFilterCount > 0 && (
              <Button variant="ghost" size="sm" onClick={resetFilters}>
                <RotateCcw className="size-3.5" /> Reset filters
              </Button>
            )}
          </div>
          <div className="mt-3 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <div>
              <p className="mb-1.5 text-xs font-medium text-muted-foreground">Assessment</p>
              <div className="flex flex-wrap gap-1.5">
                {(["All", "Optimal", "Review", "High risk"] as const).map((v) => (
                  <Button
                    key={v}
                    size="sm"
                    variant={verdictFilter === v ? "default" : "outline"}
                    onClick={() => setVerdictFilter(v)}
                  >
                    {v}
                  </Button>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-1.5 text-xs font-medium text-muted-foreground">Strand</p>
              <div className="flex flex-wrap gap-1.5">
                {([
                  { id: "All", label: "All" },
                  { id: "+", label: "+ Sense" },
                  { id: "-", label: "- Antisense" },
                ] as const).map((s) => (
                  <Button
                    key={s.id}
                    size="sm"
                    variant={strandFilter === s.id ? "default" : "outline"}
                    onClick={() => setStrandFilter(s.id)}
                  >
                    {s.label}
                  </Button>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-1.5 text-xs font-medium text-muted-foreground">Min efficiency & safety</p>
              <div className="flex flex-wrap gap-1.5">
                {[0, 75, 85, 90].map((val) => (
                  <Button
                    key={val}
                    size="sm"
                    variant={minEff === val ? "default" : "outline"}
                    onClick={() => setMinEff(val)}
                  >
                    {val === 0 ? "Any" : `≥${val}%`}
                  </Button>
                ))}
                <Button
                  size="sm"
                  variant={zeroOffTargetsOnly ? "default" : "outline"}
                  onClick={() => setZeroOffTargetsOnly((v) => !v)}
                >
                  0 off-targets
                </Button>
              </div>
            </div>

            <div>
              <p className="mb-1.5 text-xs font-medium text-muted-foreground">Search sequence or exon</p>
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-2.5 size-3.5 text-muted-foreground" />
                <Input
                  value={searchText}
                  onChange={(e) => setSearchText(e.target.value)}
                  placeholder="e.g. gRNA-02, Exon 4, TGG…"
                  className="h-8 pl-8 text-xs"
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {isFromSession && (
        <div className="mb-4 flex items-center gap-2 rounded-md border border-success/30 bg-success-soft px-4 py-2 text-xs text-success">
          Live results from CRISPR engine · {guides.length} guides ranked
        </div>
      )}

      {/* KPI strip */}
      <div className="mb-5 grid gap-3 sm:grid-cols-3">
        <Metric label="Top balanced score" value={topScore} detail={`${guides[0]?.id ?? "—"} · Exon ${guides[0]?.exon ?? "—"}`} tone="success" />
        <Metric label="Low-risk candidates" value={String(lowRisk)} detail="No coding off-targets" tone="primary" />
        <Metric label="Search coverage" value={coverage} detail={isFromSession ? "GRCh38 live scan" : "GRCh38 specificity scan"} tone="neutral" />
      </div>

      <div className="space-y-5">
        <SequenceViewer selected={selected} geneLabel={geneLabel} />
        <GuideTable
          guides={filteredGuides}
          selected={selected}
          onSelect={handleSelectGuide}
          emptyReset={resetFilters}
        />
      </div>

      <aside className="mt-5 flex flex-col gap-4 rounded-lg border border-primary/25 bg-primary-soft p-5 lg:flex-row lg:items-center">
        <span className="grid size-10 shrink-0 place-items-center rounded-md bg-primary text-primary-foreground">
          <Bot />
        </span>
        <div className="flex-1">
          <h2 className="text-sm font-semibold">TX Assistant recommends {selected?.id}</h2>
          <p className="mt-1 text-sm leading-6 text-muted-foreground">
            {selected?.verdict === "Optimal"
              ? "Its early-exon position and low predicted off-target burden make it a strong knockout candidate. Confirm delivery context before finalizing."
              : "This candidate needs additional review. Compare its predicted repair profile and inspect the nearest genomic matches."}
          </p>
        </div>
        <Button variant="outline" asChild><Link to="/assistant">Ask why</Link></Button>
        <Button asChild><Link to="/simulation"><Sparkles /> Continue to Edit simulator</Link></Button>
      </aside>
    </div>
  );
}

function Metric({ label, value, detail, tone }: {
  label: string; value: string; detail: string; tone: "success" | "primary" | "neutral";
}) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-muted-foreground">{label}</p>
        <SlidersHorizontal className={
          tone === "success" ? "size-4 text-success" :
          tone === "primary" ? "size-4 text-primary" :
          "size-4 text-muted-foreground"
        } />
      </div>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{detail}</p>
    </div>
  );
}