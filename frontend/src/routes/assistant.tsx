import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, Bot, CornerDownLeft, FileText, Lightbulb, Loader2, Send, ShieldCheck, Sparkles, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { PageHeader } from "@/components/app-shell";
import { askTxAssistant, type Guide } from "@/lib/api";
import { guides as staticGuides } from "@/lib/crispr-data";
import { getActiveProject, PROJECT_EVENT } from "@/lib/projects";

export const Route = createFileRoute("/assistant")({
  head: () => ({
    meta: [
      { title: "TX Assistant — SchrodingTx" },
      { name: "description", content: "Get contextual CRISPR design explanations, risk alerts, and protocol guidance." },
      { property: "og:title", content: "TX Assistant — SchrodingTx" },
      { property: "og:description", content: "Context-aware CRISPR design guidance and explanations." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: AssistantPage,
});

type Message = { from: "user" | "assistant"; text: string };

function loadAssistantContext() {
  const fallbackGuides = staticGuides as unknown as Guide[];
  let gene = "EGFR";
  let guides: Guide[] = fallbackGuides;
  let selectedGuide: Guide = fallbackGuides[0]!;
  let simulation: Record<string, unknown> | null = null;

  if (typeof window !== "undefined") {
    try {
      const proj = getActiveProject();
      const storedGene = sessionStorage.getItem("tx_design_gene") || proj.geneSymbol;
      if (storedGene) gene = storedGene;

      const storedResult = sessionStorage.getItem("tx_design_result");
      if (storedResult) {
        const parsed = JSON.parse(storedResult) as { therapeutic_guides?: Guide[] };
        if (parsed.therapeutic_guides?.length) {
          guides = parsed.therapeutic_guides;
        }
      } else if (proj.designResult?.therapeutic_guides?.length) {
        guides = proj.designResult.therapeutic_guides;
      }

      const storedSelected = sessionStorage.getItem("tx_selected_guide");
      if (storedSelected) {
        selectedGuide = JSON.parse(storedSelected) as Guide;
      } else if (proj.selectedGuide) {
        selectedGuide = proj.selectedGuide;
      } else {
        selectedGuide = guides[0] ?? fallbackGuides[0]!;
      }

      const storedSim = sessionStorage.getItem("tx_simulation_result");
      if (storedSim) {
        simulation = JSON.parse(storedSim) as Record<string, unknown>;
      } else if (proj.simulation) {
        simulation = proj.simulation;
      }
    } catch {
      /* fall back to defaults */
    }
  }

  return { gene, guides, selectedGuide, simulation };
}

function localFallbackAnswer(question: string, ctx: ReturnType<typeof loadAssistantContext>): string {
  const g = ctx.selectedGuide;
  const ql = question.toLowerCase();
  if (ql.includes("cas12")) {
    return `Cas12a uses a T-rich TTTV PAM with a 5′ staggered overhang that often improves HDR knock-in, whereas your selected ${g.id} (${g.sequence} + ${g.pam || "NGG"}) uses SpCas9's –3 bp blunt cut at ${g.efficiency}% efficiency and ${g.specificity}% specificity.`;
  }
  if (ql.includes("protocol") || ql.includes("primer")) {
    return `Validation workflow for ${ctx.gene} (${g.id}): deliver RNP (1.2:1 sgRNA:Cas9) with a non-targeting control, harvest gDNA after 48–72 h, and amplify the locus around pos ${g.position} for NGS amplicon sequencing.`;
  }
  return `For ${ctx.gene}, ${g.id} (${g.sequence} + ${g.pam || "NGG"}) has ${g.efficiency}% efficiency, ${g.specificity}% specificity, and ${g.offTargets} predicted off-target(s) (${g.verdict}).`;
}

function AssistantPage() {
  const [ctx, setCtx] = useState(() => loadAssistantContext());
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [messages, setMessages] = useState<Message[]>(() => {
    const initial = loadAssistantContext();
    const g = initial.selectedGuide;
    return [
      {
        from: "assistant",
        text: `Ready to help with your ${initial.gene} design. Currently viewing ${g.id} (${g.sequence} + ${g.pam || "NGG"}, Exon ${g.exon}, ${g.efficiency}% efficiency, ${g.specificity}% specificity, ${g.offTargets} off-targets). Ask anything about guide ranking, cut-site biology, nucleases, or lab protocols.`,
      },
    ];
  });

  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const refresh = () => setCtx(loadAssistantContext());
    refresh();
    window.addEventListener(PROJECT_EVENT, refresh);
    return () => window.removeEventListener(PROJECT_EVENT, refresh);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isSending]);

  async function send(rawText = input) {
    const text = rawText.trim();
    if (!text || isSending) return;

    setInput("");
    const userMsg: Message = { from: "user", text };
    setMessages((old) => [...old, userMsg]);
    setIsSending(true);

    try {
      const res = await askTxAssistant({
        question: text,
        gene: ctx.gene,
        selected_guide: ctx.selectedGuide,
        guides: ctx.guides,
        simulation: ctx.simulation,
        history: messages.slice(-6),
      });
      const reply = res.ok ? res.data.answer : localFallbackAnswer(text, ctx);
      setMessages((old) => [...old, { from: "assistant", text: reply }]);
    } catch {
      setMessages((old) => [...old, { from: "assistant", text: localFallbackAnswer(text, ctx) }]);
    } finally {
      setIsSending(false);
    }
  }

  const g = ctx.selectedGuide;
  const exonLabel = String(g.exon || "").toLowerCase().startsWith("exon") ? g.exon : `Exon ${g.exon || 1}`;

  return (
    <div>
      <PageHeader
        eyebrow="Contextual design support"
        title="TX Assistant"
        description={`Ask about your active ${ctx.gene} design. Answers use the selected guide, ranked candidates, nuclease config, and predicted off-targets.`}
      />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
        <section className="flex min-h-[650px] flex-col overflow-hidden rounded-lg border border-border bg-card">
          <div className="flex items-center gap-3 border-b border-border p-4">
            <span className="grid size-9 place-items-center rounded-md bg-primary text-primary-foreground">
              <Bot />
            </span>
            <div>
              <h2 className="text-sm font-semibold">CRISPR design copilot</h2>
              <p className="text-xs text-success">
                Active · viewing {ctx.gene} ({g.id})
              </p>
            </div>
          </div>

          <div className="flex-1 space-y-5 overflow-y-auto p-4 md:p-6">
            {messages.map((message, index) => (
              <div
                key={index}
                className={`flex gap-3 ${message.from === "user" ? "justify-end" : "justify-start"}`}
              >
                {message.from === "assistant" && (
                  <span className="grid size-8 shrink-0 place-items-center rounded-full bg-primary-soft text-primary">
                    <Sparkles className="size-4" />
                  </span>
                )}
                <div
                  className={`max-w-[80%] whitespace-pre-line rounded-lg px-4 py-3 text-sm leading-6 ${
                    message.from === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-muted text-foreground"
                  }`}
                >
                  {message.text}
                </div>
                {message.from === "user" && (
                  <span className="grid size-8 shrink-0 place-items-center rounded-full bg-secondary text-secondary-foreground">
                    <User className="size-4" />
                  </span>
                )}
              </div>
            ))}
            {isSending && (
              <div className="flex gap-3 justify-start">
                <span className="grid size-8 shrink-0 place-items-center rounded-full bg-primary-soft text-primary">
                  <Loader2 className="size-4 animate-spin" />
                </span>
                <div className="rounded-lg bg-muted px-4 py-3 text-sm text-muted-foreground">
                  Analyzing {ctx.gene} design…
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="border-t border-border p-4">
            <div className="mb-3 flex flex-wrap gap-2">
              {[
                `Why is ${g.id} ranked well?`,
                "Explain the off-target scan",
                "Would Cas12a be safer?",
                "Draft a validation protocol",
              ].map((prompt) => (
                <Button
                  key={prompt}
                  variant="outline"
                  size="sm"
                  disabled={isSending}
                  onClick={() => send(prompt)}
                >
                  {prompt}
                </Button>
              ))}
            </div>
            <div className="relative">
              <Textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    send();
                  }
                }}
                placeholder={`Ask anything about ${ctx.gene}, ${g.id}, PAM, off-targets, or protocols…`}
                className="min-h-24 resize-none pr-14"
              />
              <Button
                size="icon"
                className="absolute bottom-3 right-3"
                disabled={isSending || !input.trim()}
                onClick={() => send()}
                aria-label="Send message"
              >
                <Send />
              </Button>
            </div>
            <p className="mt-2 flex items-center gap-1 text-xs text-muted-foreground">
              <CornerDownLeft className="size-3" />
              Enter to send · verify recommendations before laboratory use
            </p>
          </div>
        </section>

        <aside className="space-y-4">
          <ContextCard
            icon={ShieldCheck}
            title="Selected guide"
            items={[
              `${g.id} · ${exonLabel}`,
              `${g.efficiency}% efficiency`,
              `${g.specificity}% specificity`,
            ]}
            tone="success"
          />
          <div className="rounded-lg border border-warning/30 bg-warning-soft p-4">
            <div className="flex gap-3">
              <AlertTriangle className="mt-0.5 size-5 shrink-0 text-warning-foreground" />
              <div>
                <h3 className="text-sm font-semibold">Safety check</h3>
                <p className="mt-1 text-xs leading-5 text-muted-foreground">
                  {g.offTargets === 0
                    ? `No high-confidence off-target matches were found for ${g.id} (${g.verdict}).`
                    : `${g.offTargets} potential off-target match(es) detected for ${g.id}. Review seed mismatches before oligo synthesis.`}
                </p>
              </div>
            </div>
          </div>
          <ContextCard
            icon={Lightbulb}
            title="Smart suggestion"
            items={[
              "Prefer early coding exons",
              "Validate with amplicon sequencing",
              "Use non-targeting control",
            ]}
          />
          <Button asChild className="w-full">
            <Link to="/export">
              <FileText /> Generate protocol
            </Link>
          </Button>
        </aside>
      </div>
    </div>
  );
}

function ContextCard({
  icon: Icon,
  title,
  items,
  tone = "primary",
}: {
  icon: typeof Bot;
  title: string;
  items: string[];
  tone?: "primary" | "success";
}) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-center gap-2">
        <Icon className={`size-4 ${tone === "success" ? "text-success" : "text-primary"}`} />
        <h3 className="text-sm font-semibold">{title}</h3>
      </div>
      <ul className="mt-4 space-y-2">
        {items.map((item) => (
          <li key={item} className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className="size-1 rounded-full bg-primary" />
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}
