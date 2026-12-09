import type { Guide, TherapeuticDesignResponse } from "@/lib/api";

export type ProjectStatus = "Draft" | "Analysis ready" | "Simulated" | "Exported";

export interface CrisprProject {
  id: string;
  name: string;
  gene: string;
  geneSymbol: string;
  organism: string;
  guidesCount: number;
  status: ProjectStatus;
  updatedAt: number;
  designResult?: TherapeuticDesignResponse;
  selectedGuide?: Guide;
  simulation?: Record<string, unknown>;
}

const PROJECTS_KEY = "schrodingtx_projects_v1";
const ACTIVE_PROJECT_KEY = "schrodingtx_active_project_id_v1";
export const PROJECT_EVENT = "tx-project-changed";

const SEED_PROJECTS: CrisprProject[] = [
  {
    id: "seed-egfr",
    name: "EGFR knockout study",
    gene: "EGFR · Homo sapiens",
    geneSymbol: "EGFR",
    organism: "Homo sapiens",
    guidesCount: 5,
    status: "Analysis ready",
    updatedAt: Date.now() - 18 * 60 * 1000,
  },
  {
    id: "seed-pcsk9",
    name: "PCSK9 base editing",
    gene: "PCSK9 · Homo sapiens",
    geneSymbol: "PCSK9",
    organism: "Homo sapiens",
    guidesCount: 8,
    status: "Draft",
    updatedAt: Date.now() - 24 * 60 * 60 * 1000,
  },
  {
    id: "seed-ossweet11",
    name: "OsSWEET11 resistance",
    gene: "OsSWEET11 · Oryza sativa",
    geneSymbol: "OsSWEET11",
    organism: "Oryza sativa",
    guidesCount: 15,
    status: "Exported",
    updatedAt: Date.now() - 4 * 24 * 60 * 60 * 1000,
  },
];

function isBrowser(): boolean {
  return typeof window !== "undefined" && typeof localStorage !== "undefined";
}

function notifyProjectChange() {
  if (isBrowser()) {
    window.dispatchEvent(new CustomEvent(PROJECT_EVENT));
  }
}

export function getProjects(): CrisprProject[] {
  if (!isBrowser()) return SEED_PROJECTS;
  try {
    const raw = localStorage.getItem(PROJECTS_KEY);
    if (!raw) {
      localStorage.setItem(PROJECTS_KEY, JSON.stringify(SEED_PROJECTS));
      localStorage.setItem(ACTIVE_PROJECT_KEY, SEED_PROJECTS[0]!.id);
      return SEED_PROJECTS;
    }
    const parsed = JSON.parse(raw) as CrisprProject[];
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : SEED_PROJECTS;
  } catch {
    return SEED_PROJECTS;
  }
}

function saveProjects(projects: CrisprProject[]) {
  if (!isBrowser()) return;
  try {
    localStorage.setItem(PROJECTS_KEY, JSON.stringify(projects));
  } catch {
    /* ignore storage quota errors */
  }
}

export function getActiveProjectId(): string {
  if (!isBrowser()) return SEED_PROJECTS[0]!.id;
  return localStorage.getItem(ACTIVE_PROJECT_KEY) ?? getProjects()[0]?.id ?? SEED_PROJECTS[0]!.id;
}

export function getActiveProject(): CrisprProject {
  const projects = getProjects();
  const activeId = getActiveProjectId();
  return projects.find((p) => p.id === activeId) ?? projects[0] ?? SEED_PROJECTS[0]!;
}

export function clearSessionWorkflow() {
  if (!isBrowser()) return;
  try {
    sessionStorage.removeItem("tx_design_result");
    sessionStorage.removeItem("tx_design_gene");
    sessionStorage.removeItem("tx_selected_guide");
    sessionStorage.removeItem("tx_simulation_result");
  } catch {
    /* ignore */
  }
}

export function createNewProject(): CrisprProject {
  const projects = getProjects();
  const count = projects.filter((p) => p.name.startsWith("Untitled CRISPR project")).length + 1;
  const project: CrisprProject = {
    id: `proj-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
    name: count === 1 ? "Untitled CRISPR project" : `Untitled CRISPR project ${count}`,
    gene: "Target not selected",
    geneSymbol: "",
    organism: "Homo sapiens",
    guidesCount: 0,
    status: "Draft",
    updatedAt: Date.now(),
  };
  saveProjects([project, ...projects]);
  if (isBrowser()) {
    localStorage.setItem(ACTIVE_PROJECT_KEY, project.id);
  }
  clearSessionWorkflow();
  notifyProjectChange();
  return project;
}

export function openProject(projectId: string): CrisprProject | null {
  const projects = getProjects();
  const project = projects.find((p) => p.id === projectId);
  if (!project) return null;

  if (isBrowser()) {
    localStorage.setItem(ACTIVE_PROJECT_KEY, project.id);
    clearSessionWorkflow();
    try {
      if (project.geneSymbol) {
        sessionStorage.setItem("tx_design_gene", project.geneSymbol);
      }
      if (project.designResult) {
        sessionStorage.setItem("tx_design_result", JSON.stringify(project.designResult));
      }
      if (project.selectedGuide) {
        sessionStorage.setItem("tx_selected_guide", JSON.stringify(project.selectedGuide));
      }
      if (project.simulation) {
        sessionStorage.setItem("tx_simulation_result", JSON.stringify(project.simulation));
      }
    } catch {
      /* ignore */
    }
  }
  notifyProjectChange();
  return project;
}

export function updateActiveProject(patch: Partial<CrisprProject>) {
  if (!isBrowser()) return;
  const projects = getProjects();
  const activeId = getActiveProjectId();
  const idx = projects.findIndex((p) => p.id === activeId);
  if (idx === -1) {
    const created: CrisprProject = {
      id: activeId,
      name: patch.name ?? "CRISPR study",
      gene: patch.gene ?? "Target not selected",
      geneSymbol: patch.geneSymbol ?? "",
      organism: patch.organism ?? "Homo sapiens",
      guidesCount: patch.guidesCount ?? 0,
      status: patch.status ?? "Draft",
      updatedAt: Date.now(),
      ...patch,
    };
    saveProjects([created, ...projects]);
  } else {
    const updated = { ...projects[idx]!, ...patch, updatedAt: Date.now() };
    const rest = projects.filter((_, i) => i !== idx);
    saveProjects([updated, ...rest]);
  }
  notifyProjectChange();
}

export function deleteProject(projectId: string) {
  const projects = getProjects().filter((p) => p.id !== projectId);
  const next = projects.length > 0 ? projects : SEED_PROJECTS;
  saveProjects(next);
  if (isBrowser() && getActiveProjectId() === projectId) {
    localStorage.setItem(ACTIVE_PROJECT_KEY, next[0]!.id);
    clearSessionWorkflow();
  }
  notifyProjectChange();
}

export function formatRelativeTime(ts: number): string {
  const diffSec = Math.max(0, Math.floor((Date.now() - ts) / 1000));
  if (diffSec < 60) return "Just now";
  const mins = Math.floor(diffSec / 60);
  if (mins < 60) return `${mins} min ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return hrs === 1 ? "1 hour ago" : `${hrs} hours ago`;
  if (hrs < 48) return "Yesterday";
  const days = Math.floor(hrs / 24);
  return `${days} days ago`;
}
