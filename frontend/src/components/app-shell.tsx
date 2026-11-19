import { Link, useRouterState } from "@tanstack/react-router";
import { Activity, Beaker, Bot, ChevronRight, Dna, FlaskConical, Home, Menu, PanelLeftClose, Settings2, TestTube2, X } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const navigation = [
  { to: "/", label: "Workspace", icon: Home },
  { to: "/setup", label: "Target setup", icon: Dna },
  { to: "/analysis", label: "Guide analysis", icon: Activity },
  { to: "/simulation", label: "Edit simulator", icon: FlaskConical },
  { to: "/assistant", label: "TX Assistant", icon: Bot },
  { to: "/export", label: "Primers & export", icon: TestTube2 },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const [open, setOpen] = useState(false);
  const current = navigation.find((item) => item.to === pathname) ?? navigation[0];
  return (
    <div className="min-h-screen bg-background text-foreground">
      {open && <button aria-label="Close navigation" className="fixed inset-0 z-30 bg-overlay lg:hidden" onClick={() => setOpen(false)} />}
      <aside className={cn("fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-sidebar transition-transform lg:translate-x-0", open ? "translate-x-0" : "-translate-x-full")}>
        <div className="flex h-18 items-center justify-between border-b border-border px-5">
          <Link to="/" className="flex items-center gap-3" onClick={() => setOpen(false)}>
            <span className="grid size-9 place-items-center rounded-md bg-primary text-primary-foreground"><Dna className="size-5" /></span>
            <span><strong className="block text-sm">SchrodingTx</strong><span className="block text-xs text-muted-foreground">CRISPR design workspace</span></span>
          </Link>
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation"><X /></Button>
        </div>
        <div className="px-4 py-5"><Button asChild className="w-full justify-start"><Link to="/setup"><Beaker /> New CRISPR project</Link></Button></div>
        <nav className="flex-1 space-y-1 px-3" aria-label="Main navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.to;
            return <Link key={item.to} to={item.to} onClick={() => setOpen(false)} className={cn("flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium transition-colors", active ? "bg-sidebar-accent text-sidebar-accent-foreground" : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground")}><Icon className="size-4" />{item.label}{active && <ChevronRight className="ml-auto size-4" />}</Link>;
          })}
        </nav>
        <div className="m-3 border-t border-border pt-3">
          <div className="flex items-center gap-3 rounded-md px-3 py-2"><span className="grid size-8 place-items-center rounded-full bg-secondary text-xs font-semibold text-secondary-foreground">ST</span><span className="min-w-0 flex-1"><span className="block truncate text-sm font-medium">Research workspace</span><span className="block truncate text-xs text-muted-foreground">Demo environment</span></span><Settings2 className="size-4 text-muted-foreground" /></div>
        </div>
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-border bg-background/95 px-4 backdrop-blur md:px-7">
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu /></Button>
          <div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold">{current.label}</p><p className="hidden text-xs text-muted-foreground sm:block">EGFR knockout study · Human reference GRCh38</p></div>
          <div className="hidden items-center gap-2 rounded-full border border-success/25 bg-success-soft px-3 py-1.5 text-xs font-medium text-success md:flex"><span className="size-1.5 rounded-full bg-success" />Analysis engine ready</div>
          <Button variant="outline" size="icon" aria-label="Collapse panel" className="hidden md:inline-flex"><PanelLeftClose /></Button>
        </header>
        <main className="mx-auto w-full max-w-[1500px] p-4 md:p-7 lg:p-8">{children}</main>
      </div>
    </div>
  );
}

export function PageHeader({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description: string; action?: ReactNode }) {
  return <div className="mb-7 flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between"><div>{eyebrow && <p className="mb-2 text-xs font-semibold uppercase tracking-widest text-primary">{eyebrow}</p>}<h1 className="text-2xl font-semibold tracking-normal md:text-3xl">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p></div>{action}</div>;
}