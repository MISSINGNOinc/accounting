import { useCallback, useEffect, useState } from "react";
import { apiGet, downloadCsv } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface GLRow {
  transaction_number: number;
  transaction_date: string;
  source_type: string;
  description: string;
  vendor_name: string | null;
  account_id: number;
  account_code: string;
  account_name: string;
  debit: string;
  credit: string;
  line_description: string | null;
  tax_incentive_code: string | null;
  box_1099: number | null;
}

const SOURCE_TYPES = [
  { value: "", label: "All" },
  { value: "invoice", label: "Invoice" },
  { value: "invoice_reversal", label: "Invoice reversal" },
  { value: "journal", label: "Journal" },
  { value: "purchase_order", label: "Purchase order" },
  { value: "petty_cash", label: "Petty cash" },
  { value: "pcard", label: "P-Card" },
  { value: "bank_reconciliation", label: "Bank reconciliation" },
  { value: "adjustment", label: "Adjustment" },
];

export function GeneralLedgerPage() {
  const { projectId } = useProject();
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [vendors, setVendors] = useState<{ id: number; name: string }[]>([]);
  const [accounts, setAccounts] = useState<{ id: number; code: string; name: string }[]>([]);
  const [periodId, setPeriodId] = useState<number | "">("");
  const [transactionDateFrom, setTransactionDateFrom] = useState("");
  const [transactionDateTo, setTransactionDateTo] = useState("");
  const [sourceType, setSourceType] = useState("");
  const [vendorId, setVendorId] = useState<number | "">("");
  const [accountId, setAccountId] = useState<number | "">("");
  const [rows, setRows] = useState<GLRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (projectId) {
      Promise.all([
        apiGet<{ id: number; name: string }[]>("/periods"),
        apiGet<{ id: number; name: string }[]>("/vendors"),
        apiGet<{ id: number; code: string; name: string }[]>("/chart-of-accounts"),
      ])
        .then(([p, v, a]) => {
          setPeriods(p);
          setVendors(v);
          setAccounts(a);
        })
        .catch((e) => setError(e.message));
    } else {
      setPeriods([]);
      setVendors([]);
      setAccounts([]);
      setPeriodId("");
      setRows([]);
    }
  }, [projectId]);

  const loadReport = useCallback(() => {
    if (!projectId || !periodId) {
      setRows([]);
      return;
    }
    const params = new URLSearchParams({ period_id: String(periodId) });
    if (transactionDateFrom) params.set("transaction_date_from", transactionDateFrom);
    if (transactionDateTo) params.set("transaction_date_to", transactionDateTo);
    if (sourceType) params.set("source_type", sourceType);
    if (vendorId) params.set("vendor_id", String(vendorId));
    if (accountId) params.set("account_id", String(accountId));
    setLoading(true);
    setError(null);
    apiGet<GLRow[]>(`/reports/general-ledger?${params.toString()}`)
      .then(setRows)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [projectId, periodId, transactionDateFrom, transactionDateTo, sourceType, vendorId, accountId]);

  useEffect(() => {
    if (projectId && periodId) loadReport();
  }, [projectId, periodId]);

  const handleApplyFilters = () => loadReport();

  const handleDownloadCsv = () => {
    if (!periodId) return;
    const params = new URLSearchParams({ period_id: String(periodId), format: "csv" });
    if (transactionDateFrom) params.set("transaction_date_from", transactionDateFrom);
    if (transactionDateTo) params.set("transaction_date_to", transactionDateTo);
    if (sourceType) params.set("source_type", sourceType);
    if (vendorId) params.set("vendor_id", String(vendorId));
    if (accountId) params.set("account_id", String(accountId));
    downloadCsv(`/reports/general-ledger?${params.toString()}`, "general-ledger.csv").catch(
      (e) => setError(e.message)
    );
  };

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>General ledger</h1>
      {error && (
        <div className={`${styles.card} ${styles.errorBox}`}>{error}</div>
      )}
      <div className={styles.card}>
        <div className={styles.filtersRow}>
          <div className={styles.formGroup}>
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
          <div className={styles.formGroup}>
            <label>Transaction date from</label>
            <input
              type="date"
              value={transactionDateFrom}
              onChange={(e) => setTransactionDateFrom(e.target.value)}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Transaction date to</label>
            <input
              type="date"
              value={transactionDateTo}
              onChange={(e) => setTransactionDateTo(e.target.value)}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Transaction type</label>
            <select
              value={sourceType}
              onChange={(e) => setSourceType(e.target.value)}
            >
              {SOURCE_TYPES.map((opt) => (
                <option key={opt.value || "all"} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div className={styles.formGroup}>
            <label>Vendor</label>
            <select
              value={vendorId}
              onChange={(e) => setVendorId(e.target.value ? Number(e.target.value) : "")}
            >
              <option value="">All</option>
              {vendors.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
          </div>
          <div className={styles.formGroup}>
            <label>Account</label>
            <select
              value={accountId}
              onChange={(e) => setAccountId(e.target.value ? Number(e.target.value) : "")}
            >
              <option value="">All</option>
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.code} – {a.name}
                </option>
              ))}
            </select>
          </div>
          <div className={styles.buttonGroup}>
            <button
              type="button"
              className={styles.btn}
              onClick={handleApplyFilters}
              disabled={!periodId}
            >
              Apply filters
            </button>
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
                  <th>Trans #</th>
                  <th>Date</th>
                  <th>Type</th>
                  <th>Description</th>
                  <th>Vendor</th>
                  <th>Account</th>
                  <th>Debit</th>
                  <th>Credit</th>
                  <th>Line description</th>
                  <th>Tax incentive</th>
                  <th>1099 code</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, idx) => (
                  <tr key={`${r.transaction_number}-${r.account_id}-${idx}`}>
                    <td>{r.transaction_number}</td>
                    <td>{r.transaction_date}</td>
                    <td>{r.source_type}</td>
                    <td>{r.description}</td>
                    <td>{r.vendor_name ?? "—"}</td>
                    <td><code>{r.account_code}</code> {r.account_name}</td>
                    <td>{r.debit}</td>
                    <td>{r.credit}</td>
                    <td>{r.line_description ?? "—"}</td>
                    <td>{r.tax_incentive_code ?? "—"}</td>
                    <td>{r.box_1099 != null ? String(r.box_1099).padStart(2, "0") : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!periodId && !loading && (
          <div className={styles.empty}>Select a period to view general ledger.</div>
        )}
        {periodId && !loading && rows.length === 0 && (
          <div className={styles.empty}>No transactions match the filters.</div>
        )}
      </div>
    </div>
  );
}
