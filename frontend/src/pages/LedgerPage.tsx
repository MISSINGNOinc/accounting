import { useEffect, useState } from "react";
import { apiGet } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface LedgerEntry {
  id: number;
  account_id: number;
  debit: string;
  credit: string;
  line_description: string | null;
  tax_incentive_code: string | null;
  box_1099: number | null;
}
interface LedgerTxn {
  id: number;
  transaction_number: number;
  period_id: number;
  source_type: string;
  source_id: number | null;
  description: string;
  transaction_date: string;
  created_at: string;
  entries: LedgerEntry[];
}

export function LedgerPage() {
  const { projectId } = useProject();
  const [txns, setTxns] = useState<LedgerTxn[]>([]);
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [periodId, setPeriodId] = useState<number | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPeriods = () => {
    apiGet<{ id: number; name: string }[]>("/periods").then(setPeriods).catch((e) => setError(e.message));
  };

  const loadTxns = () => {
    setLoading(true);
    setError(null);
    const path = periodId ? `/ledger/transactions?period_id=${periodId}` : "/ledger/transactions";
    apiGet<LedgerTxn[]>(path)
      .then(setTxns)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) {
      loadPeriods();
    } else {
      setPeriods([]);
      setTxns([]);
      setLoading(false);
    }
  }, [projectId]);
  useEffect(() => {
    if (projectId) loadTxns();
  }, [projectId, periodId]);

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Ledger</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.formRow} style={{ marginBottom: "1rem" }}>
          <div className={styles.formGroup} style={{ maxWidth: "200px" }}>
            <label>Period</label>
            <select value={periodId} onChange={(e) => setPeriodId(e.target.value ? Number(e.target.value) : "")}>
              <option value="">All periods</option>
              {periods.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>
        </div>
        {loading ? (
          <div className={styles.empty}>Loading…</div>
        ) : (
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Txn #</th>
                  <th>Date</th>
                  <th>Source</th>
                  <th>Description</th>
                  <th>Account</th>
                  <th>Debit</th>
                  <th>Credit</th>
                  <th>Line description</th>
                  <th>Tax incentive</th>
                  <th>1099 code</th>
                </tr>
              </thead>
              <tbody>
                {txns.flatMap((t) =>
                  t.entries.map((e) => (
                    <tr key={`${t.id}-${e.id}`}>
                      <td><code>{t.transaction_number}</code></td>
                      <td>{t.transaction_date}</td>
                      <td>{t.source_type}</td>
                      <td>{t.description}</td>
                      <td>{e.account_id}</td>
                      <td>{e.debit}</td>
                      <td>{e.credit}</td>
                      <td>{e.line_description ?? "—"}</td>
                      <td>{e.tax_incentive_code ?? "—"}</td>
                      <td>{e.box_1099 != null ? String(e.box_1099).padStart(2, "0") : "—"}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
        {!loading && txns.length === 0 && <div className={styles.empty}>No transactions.</div>}
      </div>
    </div>
  );
}
