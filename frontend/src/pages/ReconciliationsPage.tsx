import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Reconciliation {
  id: number;
  bank_account_id: number;
  period_id: number;
  statement_date: string;
  statement_balance: string;
  reconciled_at: string | null;
  status: string;
}

export function ReconciliationsPage() {
  const { projectId } = useProject();
  const [rows, setRows] = useState<Reconciliation[]>([]);
  const [banks, setBanks] = useState<{ id: number; name: string }[]>([]);
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ bank_account_id: 0, period_id: 0, statement_date: "", statement_balance: "" });

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<Reconciliation[]>("/reconciliations"),
      apiGet<{ id: number; name: string }[]>("/banks"),
      apiGet<{ id: number; name: string }[]>("/periods"),
    ])
      .then(([rec, b, p]) => {
        setRows(rec);
        setBanks(b);
        setPeriods(p);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setRows([]);
      setBanks([]);
      setPeriods([]);
      setLoading(false);
    }
  }, [projectId]);

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    apiPost<Reconciliation>("/reconciliations", {
      bank_account_id: form.bank_account_id,
      period_id: form.period_id,
      statement_date: form.statement_date,
      statement_balance: Number(form.statement_balance),
    })
      .then(() => {
        setForm({ bank_account_id: 0, period_id: 0, statement_date: "", statement_balance: "" });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const complete = (id: number) => {
    apiPost(`/reconciliations/${id}/complete`, {}).then(load).catch((e) => setError(e.message));
  };

  const bankName = (id: number) => banks.find((b) => b.id === id)?.name ?? id;
  const periodName = (id: number) => periods.find((p) => p.id === id)?.name ?? id;

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Bank reconciliation</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "New reconciliation"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Bank account</label>
                <select value={form.bank_account_id} onChange={(e) => setForm((f) => ({ ...f, bank_account_id: Number(e.target.value) }))} required>
                  <option value={0}>Select</option>
                  {banks.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </select>
              </div>
              <div className={styles.formGroup}>
                <label>Period</label>
                <select value={form.period_id} onChange={(e) => setForm((f) => ({ ...f, period_id: Number(e.target.value) }))} required>
                  <option value={0}>Select</option>
                  {periods.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
              <div className={styles.formGroup}>
                <label>Statement date</label>
                <input type="date" value={form.statement_date} onChange={(e) => setForm((f) => ({ ...f, statement_date: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Statement balance</label>
                <input type="number" step="0.01" value={form.statement_balance} onChange={(e) => setForm((f) => ({ ...f, statement_balance: e.target.value }))} required />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Create</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Bank</th>
                <th>Period</th>
                <th>Statement date</th>
                <th>Statement balance</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{bankName(r.bank_account_id)}</td>
                  <td>{periodName(r.period_id)}</td>
                  <td>{r.statement_date}</td>
                  <td>{r.statement_balance}</td>
                  <td><span className={r.status === "completed" ? `${styles.badge} ${styles.badgeSuccess}` : styles.badgeMuted}>{r.status}</span></td>
                  <td>
                    {r.status === "draft" && (
                      <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => complete(r.id)}>Complete</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.length === 0 && !showForm && <div className={styles.empty}>No reconciliations.</div>}
      </div>
    </div>
  );
}
