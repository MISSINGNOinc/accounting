import { useEffect, useState } from "react";
import { apiGet } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface ByAccountRow {
  account_id: number;
  code: string;
  name: string;
  account_type: string;
  total_debit: string;
  total_credit: string;
  balance: string;
}

export function CostReportPage() {
  const { projectId } = useProject();
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [periodId, setPeriodId] = useState<number | "">("");
  const [byAccount, setByAccount] = useState<ByAccountRow[]>([]);
  const [byIncentive, setByIncentive] = useState<{ tax_incentive_code: string; total_debit: string; total_credit: string }[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (projectId) {
      apiGet<{ id: number; name: string }[]>("/periods").then(setPeriods).catch((e) => setError(e.message));
    } else {
      setPeriods([]);
      setPeriodId("");
      setByAccount([]);
      setByIncentive([]);
    }
  }, [projectId]);

  useEffect(() => {
    if (!projectId || !periodId) {
      setByAccount([]);
      setByIncentive([]);
      return;
    }
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<ByAccountRow[]>(`/cost-report/by-account?period_id=${periodId}`),
      apiGet<{ tax_incentive_code: string; total_debit: string; total_credit: string }[]>(`/cost-report/by-tax-incentive?period_id=${periodId}`),
    ])
      .then(([acc, inc]) => {
        setByAccount(acc);
        setByIncentive(inc);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [projectId, periodId]);

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Cost report</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.formGroup} style={{ maxWidth: "200px", marginBottom: "1rem" }}>
          <label>Period</label>
          <select value={periodId} onChange={(e) => setPeriodId(e.target.value ? Number(e.target.value) : "")}>
            <option value="">Select period</option>
            {periods.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>
        {loading && <div className={styles.empty}>Loading…</div>}
        {!loading && periodId && (
          <>
            <h2 className={styles.cardSectionTitle}>By account</h2>
            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Name</th>
                    <th>Type</th>
                    <th>Debits</th>
                    <th>Credits</th>
                    <th>Balance</th>
                  </tr>
                </thead>
                <tbody>
                  {byAccount.map((r) => (
                    <tr key={r.account_id}>
                      <td><code>{r.code}</code></td>
                      <td>{r.name}</td>
                      <td>{r.account_type}</td>
                      <td>{r.total_debit}</td>
                      <td>{r.total_credit}</td>
                      <td>{r.balance}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h2 className={styles.cardSectionTitleSpaced}>By tax incentive</h2>
            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Tax incentive code</th>
                    <th>Total debit</th>
                    <th>Total credit</th>
                  </tr>
                </thead>
                <tbody>
                  {byIncentive.map((r) => (
                    <tr key={r.tax_incentive_code}>
                      <td>{r.tax_incentive_code}</td>
                      <td>{r.total_debit}</td>
                      <td>{r.total_credit}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {byAccount.length === 0 && byIncentive.length === 0 && <div className={styles.empty}>No data for this period.</div>}
          </>
        )}
        {!periodId && !loading && <div className={styles.empty}>Select a period to view cost report.</div>}
      </div>
    </div>
  );
}
