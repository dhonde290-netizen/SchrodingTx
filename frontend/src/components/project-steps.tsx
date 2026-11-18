import { Check, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

const steps = ["Target input", "System setup", "Guide analysis", "Validate & export"];
export function ProjectSteps({ current }: { current: number }) {
  return <ol className="mb-7 grid grid-cols-2 overflow-hidden rounded-lg border border-border bg-card lg:grid-cols-4">{steps.map((step, index) => <li key={step} className={cn("flex items-center gap-3 border-border px-4 py-3 text-sm", index > 0 && "lg:border-l", index >= 2 && "border-t lg:border-t-0")}><span className={cn("grid size-6 place-items-center rounded-full text-xs font-semibold", index < current ? "bg-success text-success-foreground" : index === current ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground")}>{index < current ? <Check className="size-3.5" /> : index + 1}</span><span className={cn("font-medium", index === current ? "text-foreground" : "text-muted-foreground")}>{step}</span>{index < steps.length - 1 && <ChevronRight className="ml-auto hidden size-4 text-muted-foreground lg:block" />}</li>)}</ol>;
}