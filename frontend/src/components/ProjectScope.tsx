import { useEffect } from "react";
import { Outlet, useParams } from "react-router-dom";
import { Layout } from "./Layout";
import { useProject } from "../context/ProjectContext";

/**
 * Renders under /p/:projectId. Syncs the URL project into context and validates
 * it's in the allowed list; renders layout + outlet or redirects if invalid.
 */
export function ProjectScope() {
  const { projectId: projectIdParam } = useParams<{ projectId: string }>();
  const { projects, setProjectIdFromUrl, loading, error } = useProject();

  useEffect(() => {
    setProjectIdFromUrl(projectIdParam ?? null);
  }, [projectIdParam, setProjectIdFromUrl]);

  if (loading) {
    return (
      <div style={{ padding: "2rem", color: "var(--text-muted)" }}>
        Loading…
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: "2rem", color: "var(--error, #e57373)" }}>
        {error}
      </div>
    );
  }

  const ids = new Set(projects.map((p) => p.id));
  if (projectIdParam && !ids.has(projectIdParam)) {
    return (
      <div style={{ padding: "2rem" }}>
        <p style={{ color: "var(--text-muted)" }}>Project not found or you don’t have access.</p>
        <p>Choose a project from the dropdown or go to the dashboard.</p>
      </div>
    );
  }

  return (
    <Layout>
      <Outlet />
    </Layout>
  );
}
