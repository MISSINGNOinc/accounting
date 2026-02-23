import { useEffect, useState } from "react";
import { apiGet, apiPost, apiDelete } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Account {
  id: number;
  code: string;
  name: string;
  account_type: string;
  description: string | null;
  active: boolean;
}

export function ChartOfAccountsPage() {
  const { projectId } = useProject();
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ code: "", name: "", account_type: "expense", description: "", active: true });

  const load = () => {
    setLoading(true);
    setError(null);
    apiGet<Account[]>("/chart-of-accounts")
      .then(setAccounts)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setAccounts([]);
      setLoading(false);
    }
  }, [projectId]);

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    apiPost<Account>("/chart-of-accounts", {
      ...form,
      description: form.description || null,
    })
      .then(() => {
        setForm({ code: "", name: "", account_type: "expense", description: "", active: true });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const handleDelete = (id: number) => {
    if (!window.confirm("Delete this account?")) return;
    apiDelete(`/chart-of-accounts/${id}`).then(load).catch((e) => setError(e.message));
  };

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Chart of Accounts</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "Add account"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Code</label>
                <input value={form.code} onChange={(e) => setForm((f) => ({ ...f, code: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Name</label>
                <input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Type</label>
                <select value={form.account_type} onChange={(e) => setForm((f) => ({ ...f, account_type: e.target.value }))}>
                  <option value="asset">Asset</option>
                  <option value="liability">Liability</option>
                  <option value="equity">Equity</option>
                  <option value="revenue">Revenue</option>
                  <option value="expense">Expense</option>
                </select>
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: "2" }}>
                <label>Description</label>
                <input value={form.description} onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))} />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Create</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Code</th>
                <th>Name</th>
                <th>Type</th>
                <th>Active</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((a) => (
                <tr key={a.id}>
                  <td><code>{a.code}</code></td>
                  <td>{a.name}</td>
                  <td>{a.account_type}</td>
                  <td>{a.active ? "Yes" : "No"}</td>
                  <td>
                    <button type="button" className={`${styles.btn} ${styles.btnDanger}`} onClick={() => handleDelete(a.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {accounts.length === 0 && !showForm && <div className={styles.empty}>No accounts. Add one to build your chart of accounts.</div>}
      </div>
    </div>
  );
}
