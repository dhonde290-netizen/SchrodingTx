import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { Bot, Download, Filter, Loader2, SlidersHorizontal, Sparkles, WifiOff } from "lucide-react";
import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/app-shell";
import { GuideTable } from "@/components/guide-table";
import { ProjectSteps } from "@/components/project-steps";
import { SequenceViewer } from "@/components/sequence-viewer";
import { guides as staticGuides } from "@/lib/crispr-data";
import type { Guide } from "@/lib/api";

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
  const navigate = useNavigate();
  const [liveGuides, setLiveGuides] = useState<Guide[] | null>(null);
  const [geneLabel, setGeneLabel] = useState<string>("EGFR");
  const [isFromSession, setIsFromSession] = useState(false);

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
  const guides: Guide[] = liveGuides ?? (staticGuides as unknown as Guide[]);
  const [selected, setSelected] = useState<Guide>(guides[0]);

  // Update selection when guides change
  useEffect(() => { setSelected(guides[0]); }, [guides]);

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
            <Button variant="outline"><Filter /> Filter</Button>
            <Button asChild><Link to="/simulation"><Sparkles /> Simulate edit</Link></Button>
          </div>
        }
      />
      <ProjectSteps current={2} />

      {/* Data source banner */}
      {!isFromSession && (
        <div className="mb-4 flex items-center gap-2 rounded-md border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-700 dark:text-amber-400">
          <WifiOff className="size-3.5 shrink-0" />
          Showing demo data — run a design from the{" "}
          <button className="underline" onClick={() => navigate({ to: "/setup" })}>Setup page</button>{" "}
          to see live backend results.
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
        <GuideTable guides={guides} selected={selected} onSelect={setSelected} />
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
        <Button asChild><Link to="/export"><Download /> Select guide</Link></Button>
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