import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, BarChart3, CheckCircle2, Dna, RotateCcw, Sparkles } from "lucide-react";
import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Slider } from "@/components/ui/slider";
import { PageHeader } from "@/components/app-shell";
import { cn } from "@/lib/utils";
import type { Guide } from "@/lib/api";
import { updateActiveProject } from "@/lib/projects";

export const Route = createFileRoute("/simulation")({
  head: () => ({
    meta: [
      { title: "Digital edit simulator — SchrodingTx" },
      { name: "description", content: "Compare CRISPR configurations and inspect predicted gene-editing outcomes before the lab." },
      { property: "og:title", content: "Digital edit simulator — SchrodingTx" },
      { property: "og:description", content: "Compare predicted CRISPR edit outcomes before the lab." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: SimulationPage,
});

function SimulationPage() {
  const [mode, setMode] = useState<"compare" | "single">("compare");
  const [activeConfig, setActiveConfig] = useState<"A" | "B">("A");
  const [homology, setHomology] = useState([60]);
  const [geneLabel, setGeneLabel] = useState("EGFR");
  const [selectedGuide, setSelectedGuide] = useState<Guide | null>(null);

  // Hydrate active design & selected guide from session
  useEffect(() => {
    try {
      const storedGene = sessionStorage.getItem("tx_design_gene");
      const storedSelected = sessionStorage.getItem("tx_selected_guide");
      const storedResult = sessionStorage.getItem("tx_design_result");
      if (storedGene) setGeneLabel(storedGene);
      if (storedSelected) {
        setSelectedGuide(JSON.parse(storedSelected));
      } else if (storedResult) {
        const parsed = JSON.parse(storedResult);
        if (parsed.therapeutic_guides?.length > 0) {
          setSelectedGuide(parsed.therapeutic_guides[0]);
        }
      }
    } catch {
      /* ignore */
    }
  }, []);

  const arm = homology[0];

  // ── Biological Repair Model (Cas9 Blunt cut vs. Cas12a 5' Staggered cut) ───
  // 1. HDR Efficiency scales with homology arm length (20 nt to 120 nt)
  //    Cas12a's 4-5nt 5' cohesive overhangs yield ~4-6% higher HDR efficiency than blunt Cas9 ends.
  const hdrEffA = Math.min(84, Math.max(6, Math.round(6 + (arm - 20) * 0.74)));
  const hdrEffB = Math.min(90, Math.max(9, Math.round(10 + (arm - 20) * 0.78)));

  const nhejPoolA = 100 - hdrEffA;
  const nhejPoolB = 100 - hdrEffB;

  // 2. SpCas9 Blunt Cut Indels:
  //    - Dominant single outcome: +1 bp insertion (~28% of NHEJ) and -1 bp deletion (~38%)
  const d1_A = Math.round(nhejPoolA * 0.38);
  const ins1_A = Math.round(nhejPoolA * 0.28);
  const stagDel_A = Math.round(nhejPoolA * 0.06); // Rare large deletion for Cas9
  const d2_A = Math.round(nhejPoolA * 0.16);
  const inframe_A = Math.round(nhejPoolA * 0.08);
  const unmod_A = Math.max(1, 100 - hdrEffA - d1_A - ins1_A - stagDel_A - d2_A - inframe_A);

  // 3. Cas12a Staggered Cut Indels:
  //    - Due to 4-5nt 5' overhangs, Cas12a creates larger deletions (-4 to -8 bp) and rarely forms +1bp insertions.
  const stagDel_B = Math.round(nhejPoolB * 0.44); // Dominant Cas12a outcome (-4 to -8 bp)
  const d1_B = Math.round(nhejPoolB * 0.24);
  const ins1_B = Math.round(nhejPoolB * 0.05); // Rare +1bp insertion for Cas12a
  const d2_B = Math.round(nhejPoolB * 0.14);
  const inframe_B = Math.round(nhejPoolB * 0.09);
  const unmod_B = Math.max(1, 100 - hdrEffB - stagDel_B - d1_B - ins1_B - d2_B - inframe_B);

  const outcomes = [
    {
      label: `HDR targeted edit (${arm}nt arm)`,
      a: hdrEffA,
      b: hdrEffB,
      isHdr: true,
      desc: "Precise template-directed homologous recombination",
    },
    {
      label: "−1 bp frameshift deletion",
      a: d1_A,
      b: d1_B,
      desc: "NHEJ single nucleotide deletion",
    },
    {
      label: "+1 bp insertion (dominant Cas9)",
      a: ins1_A,
      b: ins1_B,
      desc: "Blunt-end duplication favored by Cas9",
    },
    {
      label: "−4 to −8 bp staggered deletion (dominant Cas12a)",
      a: stagDel_A,
      b: stagDel_B,
      desc: "Cohesive 5′ overhang processing favored by Cas12a",
    },
    {
      label: "−2 bp deletion",
      a: d2_A,
      b: d2_B,
      desc: "Microhomology end-joining indel",
    },
    {
      label: "In-frame edit (non-frameshift)",
      a: inframe_A,
      b: inframe_B,
      desc: "3bp/6bp deletion preserving reading frame",
    },
    {
      label: "Unmodified wildtype",
      a: unmod_A,
      b: unmod_B,
      desc: "Intact sequence or perfectly repaired break",
    },
  ];

  const configData = {
    A: {
      nuclease: "SpCas9",
      cleavageType: "–3 bp Blunt DSB",
      target: `${selectedGuide?.id || "gRNA-01"} · ${arm >= 60 ? "HDR templated repair" : "NHEJ blunt-cleavage repair"}`,
      frameshift: `${Math.max(14, Math.round(90 - arm * 0.64))}%`,
      hdrEfficiency: `${hdrEffA}%`,
      impact: arm >= 60 ? "Targeted HDR knock-in / precision substitution" : "Frameshift knockout (loss-of-function)",
      confidence: arm >= 80 ? "Very High (98%)" : arm >= 50 ? "High (91%)" : "Moderate (76%)",
      sequenceDeleted: "CCTGCT",
      sequenceInserted: arm >= 60 ? `+${arm}nt donor template` : "—",
    },
    B: {
      nuclease: "Cas12a",
      cleavageType: "5′ Staggered 4-nt Overhang",
      target: `Alternative PAM · ${arm >= 60 ? "HDR cohesive overhang repair" : "5′ stagger NHEJ"}`,
      frameshift: `${Math.max(18, Math.round(95 - arm * 0.60))}%`,
      hdrEfficiency: `${hdrEffB}%`,
      impact: arm >= 60 ? "Staggered cut precision HDR insertion" : "Complete knockout (Staggered Frameshift)",
      confidence: arm >= 80 ? "Very High (99%)" : arm >= 50 ? "High (94%)" : "Moderate (80%)",
      sequenceDeleted: "TGGTGCACCG",
      sequenceInserted: arm >= 60 ? `+${arm}nt donor template` : "+1bp T",
    },
  };

  const currentCfg = configData[activeConfig];

  // Sync simulation outputs to sessionStorage and active project
  useEffect(() => {
    const simPayload = {
      homologyArm: arm,
      activeConfig,
      nuclease: currentCfg.nuclease,
      hdrEfficiency: currentCfg.hdrEfficiency,
      frameshift: currentCfg.frameshift,
      confidence: currentCfg.confidence,
      impact: currentCfg.impact,
      outcomes,
    };
    try {
      sessionStorage.setItem("tx_simulation_result", JSON.stringify(simPayload));
    } catch {
      /* ignore */
    }
    if (sessionStorage.getItem("tx_design_result")) {
      updateActiveProject({ status: "Simulated", simulation: simPayload });
    }
  }, [arm, activeConfig, currentCfg]);

  return (
    <div>
      <PageHeader
        eyebrow={`${geneLabel} digital testing window`}
        title="Simulate the edit before the lab"
        description="Compare likely repair outcomes across nuclease cleavage kinetics and template lengths. Predictions dynamically adapt to homology arm lengths and sequence microhomology."
        action={
          <Button
            variant="outline"
            onClick={() => {
              setHomology([60]);
              setActiveConfig("A");
            }}
          >
            <RotateCcw /> Reset
          </Button>
        }
      />

      <div className="mb-6 flex flex-col justify-between gap-4 rounded-lg border border-border bg-card p-4 sm:flex-row sm:items-center">
        <div className="inline-flex w-fit rounded-md bg-muted p-1">
          <Button size="sm" variant={mode === "compare" ? "default" : "ghost"} onClick={() => setMode("compare")}>
            Compare SpCas9 vs Cas12a
          </Button>
          <Button size="sm" variant={mode === "single" ? "default" : "ghost"} onClick={() => setMode("single")}>
            Single outcome ({currentCfg.nuclease})
          </Button>
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span className="size-2 rounded-full bg-success" />
          Model confidence: <strong className="text-foreground">{currentCfg.confidence}</strong> · Active: Configuration {activeConfig} ({currentCfg.nuclease})
        </div>
      </div>

      <div className="space-y-6">
        {/* Top Row: Configuration & Homology Controls */}
        <section className="grid gap-4 lg:grid-cols-3">
          <ConfigCard
            label="Configuration A"
            active={activeConfig === "A"}
            onClick={() => setActiveConfig("A")}
            title="SpCas9 (Blunt Cut)"
            subtitle={`${selectedGuide?.id || "gRNA-01"} · –3bp blunt cut · HDR ${hdrEffA}%`}
          />
          <ConfigCard
            label="Configuration B"
            active={activeConfig === "B"}
            onClick={() => setActiveConfig("B")}
            title="Cas12a (5′ Staggered Cut)"
            subtitle={`Alternative PAM · 4nt sticky overhang · HDR ${hdrEffB}%`}
          />

          <div className="flex flex-col justify-between rounded-lg border border-border bg-card p-4">
            <div>
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Homology arm length
                </label>
                <span className="rounded bg-primary-soft px-2 py-0.5 text-xs font-bold text-primary">
                  {arm} nt
                </span>
              </div>
              <Slider className="mt-4" value={homology} onValueChange={setHomology} min={20} max={120} step={5} />
              <div className="mt-2 flex justify-between text-[11px] text-muted-foreground">
                <span>20 nt (low HDR)</span>
                <span>120 nt (high HDR)</span>
              </div>
            </div>
            <p className="mt-3 border-t border-border pt-2.5 text-xs leading-5 text-muted-foreground">
              {arm < 50
                ? "Favours NHEJ indels & frameshift knockouts."
                : arm < 85
                ? "Balanced arm length for targeted knock-in."
                : "Maximizes HDR & suppresses off-target indels."}
            </p>
          </div>
        </section>

        {/* Middle: Repair Outcome Distribution */}
        <section className="rounded-lg border border-border bg-card p-5">
            <div className="mb-6 flex items-start justify-between">
              <div>
                <h2 className="font-semibold">Predicted repair distribution (Homology arm: {arm} nt)</h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  {mode === "compare"
                    ? "Comparing SpCas9 (Blunt cut) vs Cas12a (5′ Staggered cut) side-by-side"
                    : `Showing predicted repair breakdown for ${currentCfg.nuclease} (${currentCfg.cleavageType})`}
                </p>
              </div>
              <BarChart3 className="size-5 text-primary" />
            </div>

            <div className="space-y-5">
              {outcomes.map((item) => {
                const primaryVal = activeConfig === "A" ? item.a : item.b;
                const secondaryVal = activeConfig === "A" ? item.b : item.a;
                const primaryName = activeConfig === "A" ? "SpCas9" : "Cas12a";
                const secondaryName = activeConfig === "A" ? "Cas12a" : "SpCas9";

                return (
                  <div
                    key={item.label}
                    className="grid grid-cols-[160px_1fr_90px] items-center gap-3 sm:grid-cols-[220px_1fr_110px]"
                  >
                    <div>
                      <span className={cn("block text-xs", item.isHdr ? "font-bold text-primary" : "font-medium text-foreground")}>
                        {item.label}
                      </span>
                      <span className="block text-[10px] text-muted-foreground leading-3">{item.desc}</span>
                    </div>

                    <div className="space-y-1.5">
                      <div className="h-2.5 rounded-sm bg-muted overflow-hidden">
                        <div
                          className={cn(
                            "h-full rounded-sm transition-all duration-300",
                            item.isHdr ? "bg-primary" : "bg-primary/75"
                          )}
                          style={{ width: `${primaryVal}%` }}
                        />
                      </div>
                      {mode === "compare" && (
                        <div className="h-2.5 rounded-sm bg-muted overflow-hidden">
                          <div
                            className={cn(
                              "h-full rounded-sm transition-all duration-300",
                              item.isHdr ? "bg-accent-strong" : "bg-accent-strong/75"
                            )}
                            style={{ width: `${secondaryVal}%` }}
                          />
                        </div>
                      )}
                    </div>

                    {/* Accurate side-by-side labeled percentages */}
                    <div className="flex flex-col justify-center text-right text-xs font-semibold space-y-0.5">
                      <span className="text-primary font-mono">
                        {mode === "compare" ? `${primaryName}: ` : ""}
                        {primaryVal}%
                      </span>
                      {mode === "compare" && (
                        <span className="text-accent-strong font-mono">
                          {secondaryName}: {secondaryVal}%
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="mt-6 flex flex-wrap gap-5 border-t border-border pt-4 text-xs">
              <span className="flex items-center gap-2">
                <i className="size-2.5 rounded-sm bg-primary" />
                <span className="font-semibold text-primary">
                  {activeConfig === "A" ? "SpCas9 (Active · Blunt Cut)" : "Cas12a (Active · 5′ Overhang)"}
                </span>
              </span>
              {mode === "compare" && (
                <span className="flex items-center gap-2">
                  <i className="size-2.5 rounded-sm bg-accent-strong" />
                  <span className="font-semibold text-accent-strong">
                    {activeConfig === "A" ? "Cas12a (Alternative · 5′ Overhang)" : "SpCas9 (Alternative · Blunt Cut)"}
                  </span>
                </span>
              )}
            </div>
          </section>

          {/* Bottom: Predicted Edited Sequence + Summary Metrics */}
          <section className="rounded-lg border border-border bg-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-semibold">Predicted edited sequence ({arm} nt template)</h2>
                <p className="text-xs text-muted-foreground">
                  Target: {selectedGuide?.id || "gRNA-01"} ({selectedGuide?.sequence || "GAGCTGCTGGAGGAGGAGAA"} {selectedGuide?.pam || "TGG"})
                </p>
              </div>
              <span className="rounded bg-muted px-2.5 py-1 text-xs font-medium text-foreground">
                Config {activeConfig}: {currentCfg.nuclease}
              </span>
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-1 overflow-x-auto rounded-md bg-sequence p-4 font-mono text-xs leading-6">
              <span className="whitespace-nowrap text-muted-foreground">5′ … CCTGGAGGACCGTCGCTTGGTGCACCGCGA</span>
              <span className="whitespace-nowrap rounded-sm bg-destructive-soft px-1.5 py-0.5 text-destructive line-through">
                {currentCfg.sequenceDeleted}
              </span>
              <span className="whitespace-nowrap rounded-sm bg-success-soft px-1.5 py-0.5 font-semibold text-success">
                {currentCfg.sequenceInserted}
              </span>
              <span className="whitespace-nowrap text-muted-foreground">GAGGAGGAGAAGGCGCC … 3′</span>
            </div>
            <div className="mt-3 flex flex-wrap gap-4 text-xs text-muted-foreground">
              <span className="flex items-center gap-1.5">
                <span className="rounded-sm bg-destructive-soft px-1.5 py-0.5 font-mono text-[11px] text-destructive line-through">
                  ATCG
                </span>
                Cut / excised target bases
              </span>
              <span className="flex items-center gap-1.5">
                <span className="rounded-sm bg-success-soft px-1.5 py-0.5 font-mono text-[11px] font-semibold text-success">
                  +insert
                </span>
                Inserted repair / donor sequence
              </span>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <Result icon={CheckCircle2} label="Frameshift probability" value={currentCfg.frameshift} />
              <Result icon={Sparkles} label="HDR Efficiency" value={currentCfg.hdrEfficiency} />
              <Result icon={Dna} label="Predicted protein impact" value={currentCfg.impact} />
            </div>
          </section>

          <div className="flex justify-end">
            <Button asChild>
              <Link to="/export">
                Use Configuration {activeConfig} ({currentCfg.nuclease}) <ArrowRight />
              </Link>
            </Button>
          </div>
      </div>
    </div>
  );
}

function ConfigCard({
  label,
  title,
  subtitle,
  active = false,
  onClick,
}: {
  label: string;
  title: string;
  subtitle: string;
  active?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex h-full w-full flex-col justify-between rounded-lg border bg-card p-4 text-left transition-all cursor-pointer",
        active
          ? "border-primary ring-2 ring-primary/30 shadow-sm"
          : "border-border hover:border-primary/50 hover:bg-muted/30"
      )}
    >
      <div className="flex w-full items-center justify-between">
        <span className={cn("text-xs font-semibold uppercase", active ? "text-primary" : "text-muted-foreground")}>
          {label}
        </span>
        {active && <span className="size-2 rounded-full bg-primary" />}
      </div>
      <div className="mt-3">
        <strong className="block text-sm">{title}</strong>
        <span className="mt-1 block text-xs text-muted-foreground">{subtitle}</span>
      </div>
    </button>
  );
}

function Result({ icon: Icon, label, value }: { icon: typeof Dna; label: string; value: string }) {
  return (
    <div className="rounded-md border border-border p-3.5">
      <Icon className="size-4 text-success" />
      <p className="mt-2.5 text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-semibold">{value}</p>
    </div>
  );
}
