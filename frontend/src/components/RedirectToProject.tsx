import { Link, Navigate } from "react-router-dom";
import { useProject } from "../context/ProjectContext";

/**
 * Renders when path is exactly /. Redirects to /p/:projectId using stored or first project.
 */
export function RedirectToProject() {
  const { projects, projectId, loading, error } = useProject();

  if (loading) {
    return (
      <div style={{ padding: "2rem", color: "var(--text-muted)" }}>
        Loading…
      </div>
    );
  }

  if (error) {
    const is404 = /not found|404/i.test(error);
    return (
      <div style={{ padding: "2rem", maxWidth: "480px" }}>
        <p style={{ color: "var(--error, #e57373)", marginBottom: "1rem" }}>{error}</p>
        <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
          {is404
            ? "The API could not be reached. Open this app from the same address that serves the backend (e.g. http://your-server:8000/accounting/)."
            : "Your session may have expired or the server is unavailable."}
        </p>
        <Link to="/login" style={{ color: "var(--accent)" }}>Sign in again</Link>
      </div>
    );
  }

  if (projects.length === 0) {
    return (
      <div style={{ padding: "2rem", color: "var(--text-muted)" }}>
        <p>No projects available. Ask an administrator for access.</p>
        <Link to="/login" style={{ color: "var(--accent)", marginTop: "1rem", display: "inline-block" }}>Sign in</Link>
      </div>
    );
  }

  const ids = new Set(projects.map((p) => p.id));
  const first = projects[0];
  const defaultId = (projectId && ids.has(projectId) ? projectId : first?.id) ?? "1";
  return <Navigate to={`/p/${defaultId}`} replace />;
}
