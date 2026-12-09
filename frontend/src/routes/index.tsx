import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { AlertTriangle, ArrowRight, Dna, Sparkles, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/app-shell";
import {
  createNewProject,
  deleteProject,
  formatRelativeTime,
  getProjects,
  openProject,
  PROJECT_EVENT,
  type CrisprProject,
} from "@/lib/projects";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "SchrodingTx — CRISPR design workspace" },
      { name: "description", content: "Design, rank, simulate, and export precise CRISPR guides in one focused research workspace." },
      { property: "og:title", content: "SchrodingTx — CRISPR design workspace" },
      { property: "og:description", content: "A focused workspace for precise CRISPR guide design." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: WorkspaceHome,
});

function WorkspaceHome() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<CrisprProject[]>(() => getProjects());
  const [showAll, setShowAll] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<CrisprProject | null>(null);

  useEffect(() => {
    const refresh = () => setProjects(getProjects());
    refresh();
    window.addEventListener(PROJECT_EVENT, refresh);
    return () => window.removeEventListener(PROJECT_EVENT, refresh);
  }, []);

  const handleStartNew = () => {
    createNewProject();
    navigate({ to: "/setup" });
  };

  const handleOpenProject = (project: CrisprProject) => {
    openProject(project.id);
    if (project.designResult?.therapeutic_guides?.length || project.id === "seed-egfr") {
      navigate({ to: "/analysis" });
    } else {
      navigate({ to: "/setup" });
    }
  };

  const visibleProjects = showAll ? projects : projects.slice(0, 6);

  return (
    <div>
      <PageHeader
        title="Welcome, researcher"
        description="Continue a recent CRISPR project or start a brand-new design workspace."
      />

      <section className="grid gap-4 md:grid-cols-2">
        <button
          type="button"
          onClick={handleStartNew}
          className="group flex min-h-40 flex-col justify-between rounded-lg border border-primary/30 bg-primary-soft p-5 text-left transition-all hover:border-primary hover:shadow-sm cursor-pointer"
        >
          <span className="grid size-10 place-items-center rounded-md bg-primary text-primary-foreground">
            <Dna />
          </span>
          <div>
            <h2 className="font-semibold">New CRISPR project</h2>
            <p className="mt-1 text-sm leading-5 text-muted-foreground">
              Open a fresh workspace to search NCBI, paste a sequence, or import a FASTA/GenBank file.
            </p>
          </div>
          <span className="flex items-center gap-2 text-sm font-semibold text-primary">
            Begin guided setup <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
          </span>
        </button>

        <Link
          to="/assistant"
          className="group flex min-h-40 flex-col justify-between rounded-lg border border-border bg-card p-5 transition-all hover:border-primary/50 hover:shadow-sm"
        >
          <span className="grid size-10 place-items-center rounded-md bg-accent text-accent-foreground">
            <Sparkles />
          </span>
          <div>
            <h2 className="font-semibold">Ask TX Assistant</h2>
            <p className="mt-1 text-sm leading-5 text-muted-foreground">
              Get guidance on a design strategy, nuclease choice, or low-scoring guide.
            </p>
          </div>
          <span className="flex items-center gap-2 text-sm font-semibold text-foreground">
            Open assistant <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
          </span>
        </Link>
      </section>

      <section className="mt-9">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">Recent projects</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Reopen any saved workspace to continue analysis, simulation, or export
            </p>
          </div>
          {projects.length > 6 && (
            <Button variant="ghost" size="sm" onClick={() => setShowAll((v) => !v)}>
              {showAll ? "Show fewer" : `View all (${projects.length})`}
            </Button>
          )}
        </div>

        <div className="grid gap-3 xl:grid-cols-3">
          {visibleProjects.map((project) => (
            <div
              key={project.id}
              role="button"
              tabIndex={0}
              onClick={() => handleOpenProject(project)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  handleOpenProject(project);
                }
              }}
              className="group rounded-lg border border-border bg-card p-4 transition-all hover:border-primary/45 hover:shadow-sm cursor-pointer"
            >
              <div className="flex items-start justify-between">
                <span className="grid size-9 place-items-center rounded-md bg-muted text-primary">
                  <Dna className="size-4" />
                </span>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Remove ${project.name}`}
                  title="Remove project"
                  className="text-muted-foreground hover:text-destructive"
                  onClick={(e) => {
                    e.stopPropagation();
                    setPendingDelete(project);
                  }}
                >
                  <Trash2 className="size-4" />
                </Button>
              </div>
              <h3 className="mt-5 font-semibold group-hover:text-primary">{project.name}</h3>
              <p className="mt-1 text-sm text-muted-foreground">{project.gene}</p>
              <div className="mt-5 flex items-center justify-between border-t border-border pt-3 text-xs text-muted-foreground">
                <span>
                  {project.guidesCount > 0 ? `${project.guidesCount} candidate guides` : "Setup pending"} ·{" "}
                  {formatRelativeTime(project.updatedAt)}
                </span>
                <span className="font-semibold text-success">{project.status}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Delete Project Confirmation Modal */}
      {pendingDelete && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
          onClick={() => setPendingDelete(null)}
        >
          <div
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-project-title"
            className="w-full max-w-md rounded-xl border border-border bg-card p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start gap-3">
              <span className="grid size-10 shrink-0 place-items-center rounded-full bg-destructive-soft text-destructive">
                <AlertTriangle className="size-5" />
              </span>
              <div>
                <h3 id="delete-project-title" className="text-base font-semibold text-foreground">
                  Delete &ldquo;{pendingDelete.name}&rdquo;?
                </h3>
                <p className="mt-1.5 text-sm leading-5 text-muted-foreground">
                  Are you sure you want to remove this project ({pendingDelete.gene})? Saved guide analysis and simulation data for this project will be deleted.
                </p>
              </div>
            </div>
            <div className="mt-6 flex justify-end gap-2">
              <Button variant="outline" size="sm" onClick={() => setPendingDelete(null)}>
                Cancel
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={() => {
                  deleteProject(pendingDelete.id);
                  setPendingDelete(null);
                }}
              >
                Delete project
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
