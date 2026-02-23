import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost, downloadCsv } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface BudgetLineRow {
  id: number;
  project_id: number;
  account_id: number;
  amount: string;
}

interface Account {
  id: number;
  code: string;
  name: string;
  account_type: string;
}

interface EfcRow {
  account_id: number;
  code: string;
  name: string;
  account_type: string;
  budget: string;
  actual: string;
  commitment: string;
  efc: string;
  variance: string;
}

export function BudgetPage() {
  const { projectId, canAccountant } = useProject();
  const [budgetLines, setBudgetLines] = useState<BudgetLineRow[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [efcPeriodId, setEfcPeriodId] = useState<number | "">("");
  const [efcRows, setEfcRows] = useState<EfcRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [efcLoading, setEfcLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [importLines, setImportLines] = useState<{ account_id: number; amount: string }[]>([
    { account_id: 0, amount: "" },
  ]);
  const [importing, setImporting] = useState(false);

  const loadBudgetAndRef = useCallback(() => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<BudgetLineRow[]>("/budget"),
      apiGet<Account[]>("/chart-of-accounts"),
      apiGet<{ id: number; name: string }[]>("/periods"),
    ])
      .then(([budget, accts, per]) => {
        setBudgetLines(budget);
        setAccounts(accts);
        setPeriods(per);
        setEfcPeriodId(per.length && per[0] ? per[0].id : "");
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [projectId]);

  useEffect(() => {
    if (projectId) loadBudgetAndRef();
    else {
      setBudgetLines([]);
      setAccounts([]);
      setPeriods([]);
      setEfcRows([]);
      setLoading(false);
    }
  }, [projectId, loadBudgetAndRef]);

  useEffect(() => {
    if (!projectId || !efcPeriodId) {
      setEfcRows([]);
      return;
    }
    setEfcLoading(true);
    setError(null);
    apiGet<EfcRow[]>(`/budget/efc-report?period_id=${efcPeriodId}`)
      .then(setEfcRows)
      .catch((e) => setError(e.message))
      .finally(() => setEfcLoading(false));
  }, [projectId, efcPeriodId]);

  const addImportLine = () => {
    setImportLines((prev) => [...prev, { account_id: 0, amount: "" }]);
  };
  const updateImportLine = (idx: number, field: "account_id" | "amount", value: number | string) => {
    setImportLines((prev) =>
      prev.map((l, i) => (i === idx ? { ...l, [field]: value } : l))
    );
  };
  const removeImportLine = (idx: number) => {
    setImportLines((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleImport = (e: React.FormEvent) => {
    e.preventDefault();
    const lines = importLines
      .filter((l) => l.account_id && (parseFloat(l.amount) || 0) >= 0)
      .map((l) => ({ account_id: l.account_id, amount: String(parseFloat(l.amount) || 0) }));
    if (!lines.length) {
      setError("Add at least one line with account and amount.");
      return;
    }
    setImporting(true);
    setError(null);
    apiPost<BudgetLineRow[]>("/budget/import", { lines })
      .then(() => {
        setImportLines([{ account_id: 0, amount: "" }]);
        loadBudgetAndRef();
      })
      .catch((e) => setError(e.message))
      .finally(() => setImporting(false));
  };

  const handleDownloadEfcCsv = () => {
    if (!efcPeriodId) return;
    downloadCsv(
      `/budget/efc-report?period_id=${efcPeriodId}&format=csv`,
      "efc-report.csv"
    ).catch((e) => setError(e.message));
  };

  const accountLabel = (accountId: number) => {
    const a = accounts.find((x) => x.id === accountId);
    return a ? `${a.code} – ${a.name}` : String(accountId);
  };

  if (loading && budgetLines.length === 0)
    return <div className={styles.page}>Loading…</div>;

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Budget & EFC report</h1>
      {error && (
        <div className={`${styles.card} ${styles.errorBox}`}>{error}</div>
      )}

      <div className={styles.card}>
        <h2 className={styles.cardSectionTitle}>Budget by account</h2>
        <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
          Budget amounts per account. Use Import below to set or update. EFC = Actual (ledger through period) + Commitment (open POs).
        </p>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Account</th>
                <th>Amount</th>
              </tr>
            </thead>
            <tbody>
              {budgetLines.map((row) => (
                <tr key={row.id}>
                  <td>{accountLabel(row.account_id)}</td>
                  <td>{row.amount}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {budgetLines.length === 0 && (
          <div className={styles.empty}>No budget lines. Import below.</div>
        )}
      </div>

      {canAccountant && (
        <div className={styles.card}>
          <h2 className={styles.cardSectionTitle}>Import budget</h2>
          <form onSubmit={handleImport}>
            <div className={styles.tableWrap} style={{ marginBottom: "1rem" }}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Account</th>
                    <th>Amount</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {importLines.map((line, idx) => (
                    <tr key={idx}>
                      <td>
                        <select
                          value={line.account_id}
                          onChange={(e) =>
                            updateImportLine(idx, "account_id", Number(e.target.value))
                          }
                        >
                          <option value={0}>Select account</option>
                          {accounts.map((a) => (
                            <option key={a.id} value={a.id}>
                              {a.code} – {a.name}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td>
                        <input
                          type="number"
                          step="0.01"
                          min={0}
                          value={line.amount}
                          onChange={(e) =>
                            updateImportLine(idx, "amount", e.target.value)
                          }
                        />
                      </td>
                      <td>
                        {importLines.length > 1 && (
                          <button
                            type="button"
                            className={styles.btn}
                            onClick={() => removeImportLine(idx)}
                          >
                            Remove
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className={styles.buttonGroup}>
              <button
                type="button"
                className={styles.btn}
                onClick={addImportLine}
              >
                Add line
              </button>
              <button
                type="submit"
                className={`${styles.btn} ${styles.btnPrimary}`}
                disabled={importing}
              >
                {importing ? "Importing…" : "Import / update"}
              </button>
            </div>
          </form>
        </div>
      )}

      <div className={styles.card}>
        <h2 className={styles.cardSectionTitle}>EFC report (Estimated Final Cost)</h2>
        <div className={styles.filtersRow} style={{ marginBottom: "1rem" }}>
          <div className={styles.formGroup} style={{ maxWidth: "200px" }}>
            <label>Period (actuals through)</label>
            <select
              value={efcPeriodId}
              onChange={(e) =>
                setEfcPeriodId(e.target.value ? Number(e.target.value) : "")
              }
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
              className={styles.btn}
              onClick={handleDownloadEfcCsv}
              disabled={!efcPeriodId || efcLoading}
            >
              Download CSV
            </button>
          </div>
        </div>
        {efcLoading && <div className={styles.empty}>Loading…</div>}
        {!efcLoading && efcPeriodId && (
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Name</th>
                  <th>Type</th>
                  <th>Budget</th>
                  <th>Actual</th>
                  <th>Commitment</th>
                  <th>EFC</th>
                  <th>Variance</th>
                </tr>
              </thead>
              <tbody>
                {efcRows.map((r) => (
                  <tr key={r.account_id}>
                    <td><code>{r.code}</code></td>
                    <td>{r.name}</td>
                    <td>{r.account_type}</td>
                    <td>{r.budget}</td>
                    <td>{r.actual}</td>
                    <td>{r.commitment}</td>
                    <td>{r.efc}</td>
                    <td>{r.variance}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!efcLoading && efcPeriodId && efcRows.length === 0 && (
          <div className={styles.empty}>
            No data (add budget lines and/or ledger/PO activity).
          </div>
        )}
      </div>
    </div>
  );
}
