import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { Activity, ArrowUpRight, Beaker, Bot, ChevronRight, Cpu, Dna, FlaskConical, Home, Menu, Moon, PanelLeftClose, PanelLeftOpen, RotateCcw, Settings2, Sun, TestTube2, X } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import {
  clearSessionWorkflow,
  createNewProject,
  getActiveProject,
  PROJECT_EVENT,
  updateActiveProject,
  type CrisprProject,
} from "@/lib/projects";

const DX_URL = import.meta.env["VITE_DX_URL"] ?? "http://localhost:5173";
const WORKSPACE_PREFS_KEY = "schrodingtx_workspace_prefs_v1";

interface WorkspacePrefs {
  workspaceName: string;
  environment: string;
  initials: string;
  darkMode: boolean;
}

const DEFAULT_PREFS: WorkspacePrefs = {
  workspaceName: "Research workspace",
  environment: "Local workspace",
  initials: "ST",
  darkMode: false,
};

function loadWorkspacePrefs(): WorkspacePrefs {
  if (typeof window === "undefined") return DEFAULT_PREFS;
  try {
    const raw = localStorage.getItem(WORKSPACE_PREFS_KEY);
    if (!raw) return DEFAULT_PREFS;
    return { ...DEFAULT_PREFS, ...(JSON.parse(raw) as Partial<WorkspacePrefs>) };
  } catch {
    return DEFAULT_PREFS;
  }
}

const navigation = [
  { to: "/", label: "Workspace", icon: Home },
  { to: "/setup", label: "Target setup", icon: Dna },
  { to: "/analysis", label: "Guide analysis", icon: Activity },
  { to: "/simulation", label: "Edit simulator", icon: FlaskConical },
  { to: "/assistant", label: "TX Assistant", icon: Bot },
  { to: "/export", label: "Primers & export", icon: TestTube2 },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [activeProject, setActiveProject] = useState<CrisprProject>(() => getActiveProject());

  const [prefs, setPrefs] = useState<WorkspacePrefs>(() => loadWorkspacePrefs());
  const [showSettings, setShowSettings] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);
  const [draftName, setDraftName] = useState(prefs.workspaceName);
  const [draftEnv, setDraftEnv] = useState(prefs.environment);
  const [draftInitials, setDraftInitials] = useState(prefs.initials);
  const [draftProjectName, setDraftProjectName] = useState(activeProject.name);

  useEffect(() => {
    const refresh = () => setActiveProject(getActiveProject());
    refresh();
    window.addEventListener(PROJECT_EVENT, refresh);
    return () => window.removeEventListener(PROJECT_EVENT, refresh);
  }, [pathname]);

  useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.classList.toggle("dark", prefs.darkMode);
    }
  }, [prefs.darkMode]);

  const openSettingsModal = () => {
    setDraftName(prefs.workspaceName);
    setDraftEnv(prefs.environment);
    setDraftInitials(prefs.initials);
    setDraftProjectName(activeProject.name);
    setConfirmReset(false);
    setShowSettings(true);
  };

  const saveSettings = () => {
    const nextPrefs: WorkspacePrefs = {
      workspaceName: draftName.trim() || DEFAULT_PREFS.workspaceName,
      environment: draftEnv.trim() || DEFAULT_PREFS.environment,
      initials: (draftInitials.trim() || "ST").slice(0, 3).toUpperCase(),
      darkMode: prefs.darkMode,
    };
    setPrefs(nextPrefs);
    try {
      localStorage.setItem(WORKSPACE_PREFS_KEY, JSON.stringify(nextPrefs));
    } catch {
      /* ignore */
    }
    if (draftProjectName.trim() && draftProjectName.trim() !== activeProject.name) {
      updateActiveProject({ name: draftProjectName.trim() });
    }
    setShowSettings(false);
  };

  const toggleDarkMode = () => {
    const nextPrefs = { ...prefs, darkMode: !prefs.darkMode };
    setPrefs(nextPrefs);
    try {
      localStorage.setItem(WORKSPACE_PREFS_KEY, JSON.stringify(nextPrefs));
    } catch {
      /* ignore */
    }
  };

  const handleResetWorkspace = () => {
    try {
      localStorage.removeItem("schrodingtx_projects_v1");
      localStorage.removeItem("schrodingtx_active_project_id_v1");
      localStorage.removeItem(WORKSPACE_PREFS_KEY);
    } catch {
      /* ignore */
    }
    clearSessionWorkflow();
    setPrefs(DEFAULT_PREFS);
    window.dispatchEvent(new CustomEvent(PROJECT_EVENT));
    setShowSettings(false);
    navigate({ to: "/" });
  };

  const handleNewProject = () => {
    createNewProject();
    setOpen(false);
    navigate({ to: "/setup" });
  };

  const current = navigation.find((item) => item.to === pathname) ?? navigation[0];
  return (
    <div className="min-h-screen bg-background text-foreground">
      {open && <button aria-label="Close navigation" className="fixed inset-0 z-30 bg-overlay lg:hidden" onClick={() => setOpen(false)} />}
      <aside className={cn("fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-sidebar transition-transform duration-200", open ? "translate-x-0" : "-translate-x-full", collapsed ? "lg:-translate-x-full" : "lg:translate-x-0")}>
        <div className="flex h-18 items-center justify-between border-b border-border px-5">
          <Link to="/" className="flex items-center gap-3" onClick={() => setOpen(false)}>
            <span className="grid size-9 place-items-center rounded-md bg-primary text-primary-foreground"><Dna className="size-5" /></span>
            <span><strong className="block text-sm">SchrodingTx</strong><span className="block text-xs text-muted-foreground">CRISPR design workspace</span></span>
          </Link>
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation"><X /></Button>
        </div>
        <div className="px-4 py-5">
          <Button className="w-full justify-start cursor-pointer" onClick={handleNewProject}>
            <Beaker /> New CRISPR project
          </Button>
        </div>
        <nav className="flex-1 space-y-1 px-3" aria-label="Main navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.to;
            return <Link key={item.to} to={item.to} onClick={() => setOpen(false)} className={cn("flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium transition-colors", active ? "bg-sidebar-accent text-sidebar-accent-foreground" : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground")}><Icon className="size-4" />{item.label}{active && <ChevronRight className="ml-auto size-4" />}</Link>;
          })}
          <div className="my-2 border-t border-border pt-2">
            <a
              href={DX_URL}
              className="flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium text-muted-foreground transition-colors hover:bg-sidebar-accent/60 hover:text-foreground"
            >
              <Cpu className="size-4" />
              SchrodingDx
              <ArrowUpRight className="ml-auto size-3.5 text-muted-foreground" />
            </a>
          </div>
        </nav>
        <div className="m-3 border-t border-border pt-3">
          <button
            type="button"
            onClick={openSettingsModal}
            aria-label="Open workspace settings"
            className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left transition-colors hover:bg-sidebar-accent/60 cursor-pointer"
          >
            <span className="grid size-8 shrink-0 place-items-center rounded-full bg-secondary text-xs font-semibold text-secondary-foreground">
              {prefs.initials}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-medium">{prefs.workspaceName}</span>
              <span className="block truncate text-xs text-muted-foreground">{prefs.environment}</span>
            </span>
            <Settings2 className="size-4 shrink-0 text-muted-foreground" />
          </button>
        </div>
      </aside>

      <div className={cn("transition-[padding] duration-200", collapsed ? "lg:pl-0" : "lg:pl-64")}>
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-border bg-background/95 px-4 backdrop-blur md:px-7">
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu /></Button>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold">{current.label}</p>
            <p className="hidden text-xs text-muted-foreground sm:block">
              {activeProject.name} · {activeProject.gene}
            </p>
          </div>
          <Button
            variant="outline"
            size="icon"
            aria-label={collapsed ? "Expand panel" : "Collapse panel"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
            className="hidden lg:inline-flex"
            onClick={() => setCollapsed((prev) => !prev)}
          >
            {collapsed ? <PanelLeftOpen /> : <PanelLeftClose />}
          </Button>
        </header>
        <main className="mx-auto w-full max-w-[1500px] p-4 md:p-7 lg:p-8">{children}</main>
      </div>

      {/* Workspace Settings Modal */}
      {showSettings && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
          onClick={() => setShowSettings(false)}
        >
          <div
            className="w-full max-w-md rounded-xl border border-border bg-card p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-border pb-4">
              <div className="flex items-center gap-2">
                <Settings2 className="size-5 text-primary" />
                <h2 className="text-base font-semibold">Workspace settings</h2>
              </div>
              <Button variant="ghost" size="icon" aria-label="Close settings" onClick={() => setShowSettings(false)}>
                <X className="size-4" />
              </Button>
            </div>

            <div className="mt-5 space-y-4">
              <div>
                <Label htmlFor="ws-project-name">Active project name</Label>
                <Input
                  id="ws-project-name"
                  className="mt-1.5"
                  value={draftProjectName}
                  onChange={(e) => setDraftProjectName(e.target.value)}
                />
              </div>

              <div className="grid grid-cols-[1fr_90px] gap-3">
                <div>
                  <Label htmlFor="ws-name">Workspace name</Label>
                  <Input
                    id="ws-name"
                    className="mt-1.5"
                    value={draftName}
                    onChange={(e) => setDraftName(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="ws-initials">Initials</Label>
                  <Input
                    id="ws-initials"
                    className="mt-1.5 uppercase"
                    maxLength={3}
                    value={draftInitials}
                    onChange={(e) => setDraftInitials(e.target.value)}
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="ws-env">Environment label</Label>
                <Input
                  id="ws-env"
                  className="mt-1.5"
                  value={draftEnv}
                  onChange={(e) => setDraftEnv(e.target.value)}
                />
              </div>

              <div className="flex items-center justify-between rounded-lg border border-border p-3">
                <div>
                  <p className="text-sm font-medium">Appearance</p>
                  <p className="text-xs text-muted-foreground">Switch between light and dark theme</p>
                </div>
                <Button variant="outline" size="sm" onClick={toggleDarkMode}>
                  {prefs.darkMode ? <Sun className="size-4" /> : <Moon className="size-4" />}
                  {prefs.darkMode ? "Light" : "Dark"}
                </Button>
              </div>
            </div>

            <div className="mt-6 flex items-center justify-between gap-3 border-t border-border pt-4">
              {confirmReset ? (
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium text-destructive">Reset all projects?</span>
                  <Button variant="destructive" size="sm" onClick={handleResetWorkspace}>
                    Yes, reset
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setConfirmReset(false)}>
                    No
                  </Button>
                </div>
              ) : (
                <Button variant="ghost" size="sm" className="text-destructive hover:text-destructive" onClick={() => setConfirmReset(true)}>
                  <RotateCcw className="size-3.5" /> Reset saved projects
                </Button>
              )}
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={() => setShowSettings(false)}>
                  Cancel
                </Button>
                <Button size="sm" onClick={saveSettings}>
                  Save changes
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function PageHeader({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description: string; action?: ReactNode }) {
  return <div className="mb-7 flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-end sm:justify-between"><div>{eyebrow && <p className="mb-2 text-xs font-semibold uppercase tracking-widest text-primary">{eyebrow}</p>}<h1 className="text-2xl font-semibold tracking-normal md:text-3xl">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p></div>{action}</div>;
}
