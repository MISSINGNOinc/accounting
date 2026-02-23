import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { apiGet } from "../api/client";
import { setProjectIdGetter } from "../api/projectHeader";

const PROJECT_STORAGE_KEY = "accounting_project_id";

/** From API: { id, name, slug, project_role } */
interface ProjectOption {
  id: number;
  name: string;
  slug: string | null;
  project_role?: string | null;
}

export interface ProjectItem {
  id: string;
  name: string;
  project_role?: string | null;
}

interface ProjectContextValue {
  projects: ProjectItem[];
  projectId: string | null;
  setProjectId: (id: string | null) => void;
  /** Sync current project from URL (used by route layer); does not navigate. */
  setProjectIdFromUrl: (id: string | null) => void;
  /** Current project's role: viewer, ap_manage, accountant; null = admin (full). */
  projectRole: string | null;
  /** True if user can create/manage invoices, payments, POs (ap_manage or accountant or admin). */
  canManageAp: boolean;
  /** True if user can use journal, COA, periods (accountant or admin). */
  canAccountant: boolean;
  loading: boolean;
  error: string | null;
}

const ProjectContext = createContext<ProjectContextValue | null>(null);

/** Return the subpath after /p/:projectId/ so we can preserve it when changing project. */
function getSubpath(pathname: string, projectId: string): string {
  const base = "/accounting";
  const prefix = `${base}/p/${projectId}`;
  if (pathname === prefix || pathname === `${prefix}/`) return "";
  if (pathname.startsWith(prefix + "/")) return pathname.slice(prefix.length + 1);
  return "";
}

export function ProjectProvider({ children }: { children: ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [projectId, setProjectIdState] = useState<string | null>(() =>
    typeof window === "undefined" ? null : localStorage.getItem(PROJECT_STORAGE_KEY)
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timeoutMs = 15000;
    const timeoutPromise = new Promise<never>((_, reject) =>
      setTimeout(() => reject(new Error("Request timed out")), timeoutMs)
    );
    Promise.race([apiGet<ProjectOption[]>("/projects"), timeoutPromise])
      .then((list) => {
        const items: ProjectItem[] = list.map((p) => ({
          id: String(p.id),
          name: p.name,
          project_role: p.project_role ?? undefined,
        }));
        setProjects(items);
        setError(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load projects"))
      .finally(() => setLoading(false));
  }, []);

  const setProjectIdFromUrl = useCallback((id: string | null) => {
    setProjectIdState(id);
    if (typeof window !== "undefined" && id) {
      localStorage.setItem(PROJECT_STORAGE_KEY, id);
    }
  }, []);

  const setProjectId = useCallback(
    (id: string | null) => {
      if (!id) return;
      setProjectIdState(id);
      if (typeof window !== "undefined") {
        localStorage.setItem(PROJECT_STORAGE_KEY, id);
      }
      const subpath = getSubpath(location.pathname, projectId ?? "");
      const newPath = `/p/${id}${subpath ? `/${subpath}` : ""}`;
      navigate(newPath, { replace: true });
    },
    [location.pathname, navigate, projectId]
  );

  useEffect(() => {
    setProjectIdGetter(() => projectId);
  }, [projectId]);

  const currentProject = useMemo(
    () => projects.find((p) => p.id === projectId),
    [projects, projectId]
  );
  const projectRole = currentProject?.project_role ?? null;
  const canManageAp =
    projectRole === null || projectRole === "ap_manage" || projectRole === "accountant";
  const canAccountant = projectRole === null || projectRole === "accountant";

  const value = useMemo<ProjectContextValue>(
    () => ({
      projects,
      projectId,
      setProjectId,
      setProjectIdFromUrl,
      projectRole,
      canManageAp,
      canAccountant,
      loading,
      error,
    }),
    [projects, projectId, setProjectId, setProjectIdFromUrl, projectRole, canManageAp, canAccountant, loading, error]
  );

  return (
    <ProjectContext.Provider value={value}>{children}</ProjectContext.Provider>
  );
}

export function useProject(): ProjectContextValue {
  const ctx = useContext(ProjectContext);
  if (!ctx) {
    throw new Error("useProject must be used within ProjectProvider");
  }
  return ctx;
}
