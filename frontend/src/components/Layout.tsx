import { useEffect, useState } from "react";
import { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { apiGet } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Layout.module.css";

interface LayoutProps {
  children: ReactNode;
}

function navItems(projectId: string) {
  const base = `/p/${projectId}`;
  return [
    { to: base + "/", label: "Dashboard", end: true },
    { to: base + "/periods", label: "Periods", end: false },
    { to: base + "/chart-of-accounts", label: "Chart of Accounts", end: false },
    { to: base + "/vendors", label: "Vendors", end: false },
    { to: base + "/banks", label: "Banks", end: false },
    { to: base + "/employees", label: "Employees", end: false },
    { to: base + "/invoices", label: "Invoices", end: false },
    { to: base + "/petty-cash", label: "Petty Cash", end: false },
    { to: base + "/pcards", label: "P-Cards", end: false },
    { to: base + "/purchase-orders", label: "Purchase Orders", end: false },
    { to: base + "/journal", label: "Journal", end: false },
    { to: base + "/ledger", label: "Ledger", end: false },
    { to: base + "/reconciliations", label: "Bank Reconciliation", end: false },
    { to: base + "/cost-report", label: "Cost Report", end: false },
    { to: base + "/trial-balance", label: "Trial Balance", end: false },
    { to: base + "/reports/general-ledger", label: "General Ledger", end: false },
    { to: base + "/approvals", label: "Approvals", end: false },
    { to: base + "/budget", label: "Budget / EFC", end: false },
  ];
}

export function Layout({ children }: LayoutProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { projects, projectId, setProjectId, loading: projectsLoading, error: projectsError } = useProject();
  const [currentPeriodName, setCurrentPeriodName] = useState<string | null>(null);

  useEffect(() => {
    if (!projectId) {
      setCurrentPeriodName(null);
      return;
    }
    apiGet<{ id: number; name: string } | null>("/periods/current")
      .then((p) => setCurrentPeriodName(p?.name ?? null))
      .catch(() => setCurrentPeriodName(null));
  }, [projectId]);

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className={styles.layout}>
      <aside className={styles.sidebar}>
        <div className={styles.projectBlock}>
          <label htmlFor="project-select" className={styles.projectLabel}>
            Project (show / database)
          </label>
          {projectsLoading ? (
            <span className={styles.projectSelectorLabel}>Loading…</span>
          ) : projectsError ? (
            <span className={styles.projectSelectorError}>{projectsError}</span>
          ) : (
            <select
              id="project-select"
              className={styles.projectSelect}
              value={projectId ?? ""}
              onChange={(e) => setProjectId(e.target.value || null)}
              aria-label="Select project (show/database)"
            >
              <option value="">Select project</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          )}
        </div>
        {projectId && (
          <div className={styles.periodBlock}>
            <span className={styles.periodLabel}>Current period</span>
            <span className={styles.periodValue}>
              {currentPeriodName ?? "—"}
            </span>
          </div>
        )}
        <div className={styles.headerRow}>
          <h1 className={styles.appTitle}>Accounting</h1>
        </div>
        <nav className={styles.nav}>
          {projectId && navItems(projectId).map(({ to, label, end }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                isActive ? `${styles.navLink} ${styles.navLinkActive}` : styles.navLink
              }
              end={end}
            >
              {label}
            </NavLink>
          ))}
          {user?.role === "administrator" && (
            <NavLink
              to="/admin"
              className={({ isActive }) =>
                isActive ? `${styles.navLink} ${styles.navLinkActive}` : styles.navLink
              }
            >
              Admin
            </NavLink>
          )}
        </nav>
        <div className={styles.userBlock}>
          <span className={styles.userName} title={user?.email}>
            {user?.full_name || user?.email || "User"}
          </span>
          <button type="button" className={styles.logoutBtn} onClick={handleLogout}>
            Log out
          </button>
        </div>
      </aside>
      <main className={styles.main}>{children}</main>
    </div>
  );
}
