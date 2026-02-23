import { useEffect, useState } from "react";
import { apiGet, apiPost, apiDelete } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Employee {
  id: number;
  employee_id: string;
  name: string;
  department: string | null;
  notes: string | null;
  active: boolean;
}

export function EmployeesPage() {
  const { projectId } = useProject();
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ employee_id: "", name: "", department: "", notes: "", active: true });

  const load = () => {
    setLoading(true);
    setError(null);
    apiGet<Employee[]>("/employees")
      .then(setEmployees)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setEmployees([]);
      setLoading(false);
    }
  }, [projectId]);

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    apiPost<Employee>("/employees", {
      ...form,
      department: form.department || null,
      notes: form.notes || null,
    })
      .then(() => {
        setForm({ employee_id: "", name: "", department: "", notes: "", active: true });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const handleDelete = (id: number) => {
    if (!window.confirm("Delete this employee?")) return;
    apiDelete(`/employees/${id}`).then(load).catch((e) => setError(e.message));
  };

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Employees</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "Add employee"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Employee ID</label>
                <input value={form.employee_id} onChange={(e) => setForm((f) => ({ ...f, employee_id: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Name</label>
                <input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Department</label>
                <input value={form.department} onChange={(e) => setForm((f) => ({ ...f, department: e.target.value }))} />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>Notes</label>
                <input value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Create</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Department</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {employees.map((e) => (
                <tr key={e.id}>
                  <td><code>{e.employee_id}</code></td>
                  <td>{e.name}</td>
                  <td>{e.department ?? "—"}</td>
                  <td>
                    <button type="button" className={`${styles.btn} ${styles.btnDanger}`} onClick={() => handleDelete(e.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {employees.length === 0 && !showForm && <div className={styles.empty}>No employees.</div>}
      </div>
    </div>
  );
}
