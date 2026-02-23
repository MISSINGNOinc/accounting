import { useEffect, useState } from "react";
import { apiGet, apiPost, apiDelete } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Bank {
  id: number;
  name: string;
  bank_name: string;
  account_number_last4: string;
  routing: string | null;
  ledger_account_id: number | null;
  active: boolean;
}

export function BanksPage() {
  const { projectId } = useProject();
  const [banks, setBanks] = useState<Bank[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: "", bank_name: "", account_number_last4: "", routing: "" });

  const load = () => {
    setLoading(true);
    setError(null);
    apiGet<Bank[]>("/banks")
      .then(setBanks)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setBanks([]);
      setLoading(false);
    }
  }, [projectId]);

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    apiPost<Bank>("/banks", {
      ...form,
      routing: form.routing || null,
    })
      .then(() => {
        setForm({ name: "", bank_name: "", account_number_last4: "", routing: "" });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const handleDelete = (id: number) => {
    if (!window.confirm("Delete this bank account?")) return;
    apiDelete(`/banks/${id}`).then(load).catch((e) => setError(e.message));
  };

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Bank accounts</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "Add bank"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Account name</label>
                <input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Bank name</label>
                <input value={form.bank_name} onChange={(e) => setForm((f) => ({ ...f, bank_name: e.target.value }))} required />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Last 4 of account</label>
                <input value={form.account_number_last4} onChange={(e) => setForm((f) => ({ ...f, account_number_last4: e.target.value }))} maxLength={4} required />
              </div>
              <div className={styles.formGroup}>
                <label>Routing</label>
                <input value={form.routing} onChange={(e) => setForm((f) => ({ ...f, routing: e.target.value }))} />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Create</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Name</th>
                <th>Bank</th>
                <th>Last 4</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {banks.map((b) => (
                <tr key={b.id}>
                  <td>{b.name}</td>
                  <td>{b.bank_name}</td>
                  <td>****{b.account_number_last4}</td>
                  <td>
                    <button type="button" className={`${styles.btn} ${styles.btnDanger}`} onClick={() => handleDelete(b.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {banks.length === 0 && !showForm && <div className={styles.empty}>No bank accounts.</div>}
      </div>
    </div>
  );
}
