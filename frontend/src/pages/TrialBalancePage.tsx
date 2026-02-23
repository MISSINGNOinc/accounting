import { useEffect, useState } from "react";
import { apiGet, downloadCsv } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface TrialBalanceRow {
  account_id: number;
  code: string;
  name: string;
  account_type: string;
  balance_forward: string;
  total_debit: string;
  total_credit: string;
  ending_balance: string;
}

export function TrialBalancePage() {
  const { projectId } = useProject();
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [periodId, setPeriodId] = useState<number | "">("");
  const [rows, setRows] = useState<TrialBalanceRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (projectId) {
      apiGet<{ id: number; name: string }[]>("/periods")
        .then(setPeriods)
        .catch((e) => setError(e.message));
    } else {
      setPeriods([]);
      setPeriodId("");
      setRows([]);
    }
  }, [projectId]);

  useEffect(() => {
    if (!projectId || !periodId) {
      setRows([]);
      return;
    }
    setLoading(true);
    setError(null);
    apiGet<TrialBalanceRow[]>(`/cost-report/trial-balance?period_id=${periodId}`)
      .then(setRows)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [projectId, periodId]);

  const handleDownloadCsv = () => {
    if (!periodId) return;
    downloadCsv(
      `/cost-report/trial-balance?period_id=${periodId}&format=csv`,
      "trial-balance.csv"
    ).catch((e) => setError(e.message));
  };

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Trial balance</h1>
      {error && (
        <div className={`${styles.card} ${styles.errorBox}`}>{error}</div>
      )}
      <div className={styles.card}>
        <div className={styles.filtersRow}>
          <div className={styles.formGroup} style={{ maxWidth: "200px" }}>
            <label>Period</label>
            <select
              value={periodId}
              onChange={(e) => setPeriodId(e.target.value ? Number(e.target.value) : "")}
            >
              <option value="">Select period</option>
              {periods.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <div className={styles.buttonGroup}>
            <button
              type="button"
              className={`${styles.btn} ${styles.btnPrimary}`}
              onClick={handleDownloadCsv}
              disabled={!periodId || loading}
            >
              Download CSV
            </button>
          </div>
        </div>
        {loading && <div className={styles.empty}>Loading…</div>}
        {!loading && periodId && (
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Name</th>
                  <th>Type</th>
                  <th>Balance forward</th>
                  <th>Debits</th>
                  <th>Credits</th>
                  <th>Ending balance</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.account_id}>
                    <td><code>{r.code}</code></td>
                    <td>{r.name}</td>
                    <td>{r.account_type}</td>
                    <td>{r.balance_forward}</td>
                    <td>{r.total_debit}</td>
                    <td>{r.total_credit}</td>
                    <td>{r.ending_balance}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!periodId && !loading && (
          <div className={styles.empty}>Select a period to view trial balance.</div>
        )}
        {periodId && !loading && rows.length === 0 && (
          <div className={styles.empty}>No data for this period.</div>
        )}
      </div>
    </div>
  );
}
