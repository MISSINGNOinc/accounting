import { useCallback, useEffect, useState, FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiDelete, apiGet, apiPost } from "../api/client";
import styles from "../styles/Admin.module.css";

interface UserListItem {
  id: number;
  email: string;
  full_name: string | null;
  role: "member" | "administrator";
  active: boolean;
}

interface ProjectListItem {
  id: number;
  name: string;
  slug: string | null;
}

interface UserProjectAssignment {
  user_id: number;
  project_id: number;
  project_role: "viewer" | "ap_manage" | "accountant";
}

export function AdminPage() {
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const [users, setUsers] = useState<UserListItem[]>([]);
  const [projects, setProjects] = useState<ProjectListItem[]>([]);
  const [assignments, setAssignments] = useState<UserProjectAssignment[]>([]);
  const [loading, setLoading] = useState(true);
  const [userError, setUserError] = useState<string | null>(null);
  const [userSuccess, setUserSuccess] = useState<string | null>(null);
  const [projectError, setProjectError] = useState<string | null>(null);
  const [projectSuccess, setProjectSuccess] = useState<string | null>(null);
  const [accessError, setAccessError] = useState<string | null>(null);
  const [accessSuccess, setAccessSuccess] = useState<string | null>(null);
  const [userSubmitting, setUserSubmitting] = useState(false);
  const [projectSubmitting, setProjectSubmitting] = useState(false);
  const [accessSubmitting, setAccessSubmitting] = useState(false);

  // Redirect non-admins
  useEffect(() => {
    if (token === null && !user) return;
    if (user && user.role !== "administrator") {
      navigate("/", { replace: true });
    }
  }, [user, token, navigate]);

  const loadAssignments = useCallback(() => {
    apiGet<UserProjectAssignment[]>("/admin/user-projects")
      .then(setAssignments)
      .catch(() => setAssignments([]));
  }, []);

  useEffect(() => {
    if (!token || (user && user.role !== "administrator")) return;
    Promise.all([
      apiGet<UserListItem[]>("/admin/users"),
      apiGet<ProjectListItem[]>("/admin/projects"),
    ])
      .then(([u, p]) => {
        setUsers(u);
        setProjects(p);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [token, user]);

  useEffect(() => {
    if (!token || (user && user.role !== "administrator")) return;
    loadAssignments();
  }, [token, user, loadAssignments]);

  async function handleAddUser(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const email = (form.elements.namedItem("email") as HTMLInputElement).value;
    const password = (form.elements.namedItem("password") as HTMLInputElement).value;
    const full_name = (form.elements.namedItem("full_name") as HTMLInputElement).value || undefined;
    const role = (form.elements.namedItem("role") as HTMLSelectElement).value as "member" | "administrator";
    setUserError(null);
    setUserSuccess(null);
    setUserSubmitting(true);
    try {
      await apiPost<UserListItem>("/admin/users", { email, password, full_name: full_name || null, role });
      const list = await apiGet<UserListItem[]>("/admin/users");
      setUsers(list);
      setUserSuccess(`User ${email} created.`);
      form.reset();
    } catch (err) {
      setUserError(err instanceof Error ? err.message : "Failed to create user");
    } finally {
      setUserSubmitting(false);
    }
  }

  async function handleAddProject(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const name = (form.elements.namedItem("name") as HTMLInputElement).value;
    const slug = (form.elements.namedItem("slug") as HTMLInputElement).value || undefined;
    setProjectError(null);
    setProjectSuccess(null);
    setProjectSubmitting(true);
    try {
      await apiPost<ProjectListItem>("/admin/projects", { name, slug: slug || null });
      const list = await apiGet<ProjectListItem[]>("/admin/projects");
      setProjects(list);
      setProjectSuccess(`Project "${name}" created.`);
      form.reset();
    } catch (err) {
      setProjectError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setProjectSubmitting(false);
    }
  }

  async function handleAddAccess(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const user_id = Number((form.elements.namedItem("access_user_id") as HTMLSelectElement).value);
    const project_id = Number((form.elements.namedItem("access_project_id") as HTMLSelectElement).value);
    const project_role = (form.elements.namedItem("access_role") as HTMLSelectElement).value as UserProjectAssignment["project_role"];
    if (!user_id || !project_id) return;
    setAccessError(null);
    setAccessSuccess(null);
    setAccessSubmitting(true);
    try {
      await apiPost<UserProjectAssignment>("/admin/user-projects", { user_id, project_id, project_role });
      loadAssignments();
      const uName = users.find((u) => u.id === user_id)?.email ?? user_id;
      const pName = projects.find((p) => p.id === project_id)?.name ?? project_id;
      setAccessSuccess(`Access added: ${uName} → ${pName} (${project_role}).`);
      form.reset();
    } catch (err) {
      setAccessError(err instanceof Error ? err.message : "Failed to add access");
    } finally {
      setAccessSubmitting(false);
    }
  }

  async function handleRemoveAccess(userId: number, projectId: number) {
    setAccessError(null);
    setAccessSuccess(null);
    try {
      await apiDelete(`/admin/user-projects?user_id=${userId}&project_id=${projectId}`);
      loadAssignments();
      setAccessSuccess("Access removed.");
    } catch (err) {
      setAccessError(err instanceof Error ? err.message : "Failed to remove access");
    }
  }

  if (!user) return null;
  if (user.role !== "administrator") return null;

  if (loading) {
    return (
      <div className={styles.page}>
        <h1 className={styles.pageTitle}>Administrator</h1>
        <p>Loading…</p>
      </div>
    );
  }

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Administrator</h1>
      <p style={{ color: "var(--text-muted)", marginBottom: "1.5rem" }}>
        Add users and projects (films). Only administrators can access this page.
      </p>

      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>Add user</h2>
        <form onSubmit={handleAddUser}>
          {userError && <p className={styles.error}>{userError}</p>}
          {userSuccess && <p className={styles.success}>{userSuccess}</p>}
          <div className={styles.formRow}>
            <div className={styles.formGroup}>
              <label htmlFor="admin-user-email">Email</label>
              <input id="admin-user-email" name="email" type="email" required />
            </div>
            <div className={styles.formGroup}>
              <label htmlFor="admin-user-password">Password</label>
              <input id="admin-user-password" name="password" type="password" required />
            </div>
          </div>
          <div className={styles.formRow}>
            <div className={styles.formGroup}>
              <label htmlFor="admin-user-fullname">Full name</label>
              <input id="admin-user-fullname" name="full_name" type="text" />
            </div>
            <div className={styles.formGroup}>
              <label htmlFor="admin-user-role">Role</label>
              <select id="admin-user-role" name="role">
                <option value="member">Member</option>
                <option value="administrator">Administrator</option>
              </select>
            </div>
          </div>
          <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`} disabled={userSubmitting}>
            {userSubmitting ? "Adding…" : "Add user"}
          </button>
        </form>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Email</th>
                <th>Full name</th>
                <th>Role</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.email}</td>
                  <td>{u.full_name ?? "—"}</td>
                  <td>
                    <span className={u.role === "administrator" ? styles.badgeAdmin : styles.badgeMember}>
                      {u.role}
                    </span>
                  </td>
                  <td>
                    <span className={u.active ? styles.badgeMember : styles.badgeInactive}>
                      {u.active ? "Active" : "Inactive"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>Add project / film</h2>
        <form onSubmit={handleAddProject}>
          {projectError && <p className={styles.error}>{projectError}</p>}
          {projectSuccess && <p className={styles.success}>{projectSuccess}</p>}
          <div className={styles.formRow}>
            <div className={styles.formGroup}>
              <label htmlFor="admin-project-name">Name</label>
              <input id="admin-project-name" name="name" type="text" required placeholder="e.g. My Film" />
            </div>
            <div className={styles.formGroup}>
              <label htmlFor="admin-project-slug">Slug (optional)</label>
              <input id="admin-project-slug" name="slug" type="text" placeholder="Auto-generated if blank" />
            </div>
          </div>
          <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`} disabled={projectSubmitting}>
            {projectSubmitting ? "Adding…" : "Add project"}
          </button>
        </form>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Name</th>
                <th>Slug</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.slug ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>Project access (roles)</h2>
        <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
          Assign users to projects with a role. Viewer = view only. AP Manage = create/post invoices, POs, payments. Accountant = full project access (journal, COA, periods). Members with no assignments can access all projects as viewer.
        </p>
        <form onSubmit={handleAddAccess}>
          {accessError && <p className={styles.error}>{accessError}</p>}
          {accessSuccess && <p className={styles.success}>{accessSuccess}</p>}
          <div className={styles.formRow}>
            <div className={styles.formGroup}>
              <label htmlFor="access-user">User</label>
              <select id="access-user" name="access_user_id" required>
                <option value="">Select user</option>
                {users.filter((u) => u.role === "member").map((u) => (
                  <option key={u.id} value={u.id}>{u.email}</option>
                ))}
              </select>
            </div>
            <div className={styles.formGroup}>
              <label htmlFor="access-project">Project</label>
              <select id="access-project" name="access_project_id" required>
                <option value="">Select project</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </div>
            <div className={styles.formGroup}>
              <label htmlFor="access-role">Role</label>
              <select id="access-role" name="access_role">
                <option value="viewer">Viewer (AP view only)</option>
                <option value="ap_manage">AP Manage</option>
                <option value="accountant">Accountant</option>
              </select>
            </div>
          </div>
          <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`} disabled={accessSubmitting}>
            {accessSubmitting ? "Adding…" : "Add access"}
          </button>
        </form>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>User</th>
                <th>Project</th>
                <th>Role</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {assignments.map((a) => (
                <tr key={`${a.user_id}-${a.project_id}`}>
                  <td>{users.find((u) => u.id === a.user_id)?.email ?? a.user_id}</td>
                  <td>{projects.find((p) => p.id === a.project_id)?.name ?? a.project_id}</td>
                  <td>
                    <span className={a.project_role === "accountant" ? styles.badgeAdmin : a.project_role === "ap_manage" ? styles.badgeMember : styles.badgeMuted}>
                      {a.project_role}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className={styles.btn}
                      onClick={() => handleRemoveAccess(a.user_id, a.project_id)}
                    >
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {assignments.length === 0 && <p style={{ color: "var(--text-muted)" }}>No project assignments. Add one above.</p>}
      </section>
    </div>
  );
}
