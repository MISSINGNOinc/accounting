import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Vendor {
  id: number;
  name: string;
}
interface Account {
  id: number;
  code: string;
  name: string;
}
interface PCardRecord {
  id: number;
  vendor_id: number | null;
  transaction_date: string;
  amount: string;
  description: string;
  card_last4: string | null;
  tax_incentive_code: string | null;
  flag_1099: boolean;
  status: string;
  lines?: { id: number; account_id: number; amount: string }[];
}

const emptyFormLine = () => ({
  account_id: 0,
  amount: "",
  line_description: "",
  tax_incentive_code: "",
  box_1099: "",
});

export function PCardsPage() {
  const { projectId } = useProject();
  const [rows, setRows] = useState<PCardRecord[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    vendor_id: 0,
    transaction_date: "",
    amount: "",
    description: "",
    card_last4: "",
    lines: [emptyFormLine()] as ReturnType<typeof emptyFormLine>[],
  });

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<PCardRecord[]>("/pcards"),
      apiGet<Vendor[]>("/vendors"),
      apiGet<Account[]>("/chart-of-accounts"),
    ])
      .then(([data, vend, accts]) => {
        setRows(data);
        setVendors(vend);
        setAccounts(accts);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setRows([]);
      setVendors([]);
      setAccounts([]);
      setLoading(false);
    }
  }, [projectId]);

  const addDistributionLine = () => {
    setForm((f) => ({ ...f, lines: [...f.lines, emptyFormLine()] }));
  };
  const updateDistributionLine = (idx: number, field: keyof ReturnType<typeof emptyFormLine>, value: number | string) => {
    setForm((f) => ({ ...f, lines: f.lines.map((l, i) => (i === idx ? { ...l, [field]: value } : l)) }));
  };
  const removeDistributionLine = (idx: number) => {
    setForm((f) => ({ ...f, lines: f.lines.filter((_, i) => i !== idx) }));
  };
  const totalFromLines = () => form.lines.reduce((s, l) => s + (parseFloat(l.amount) || 0), 0).toFixed(2);

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    const lines = form.lines
      .filter((l) => l.account_id && (parseFloat(l.amount) || 0) > 0)
      .map((l) => ({
        account_id: l.account_id,
        amount: String(parseFloat(l.amount) || 0),
        line_description: (l.line_description || "").trim() || null,
        tax_incentive_code: (l.tax_incentive_code || "").trim() || null,
        box_1099: l.box_1099 !== "" && /^\d{1,2}$/.test(l.box_1099) ? Number(l.box_1099) : null,
      }));
    const total = lines.length ? lines.reduce((s, l) => s + parseFloat(l.amount), 0) : parseFloat(form.amount) || 0;
    apiPost<PCardRecord>("/pcards", {
      vendor_id: form.vendor_id || null,
      transaction_date: form.transaction_date,
      amount: String(total),
      description: form.description,
      card_last4: form.card_last4 || null,
      tax_incentive_code: null,
      flag_1099: false,
      lines: lines.length ? lines : [],
    })
      .then(() => {
        setForm({
          vendor_id: 0,
          transaction_date: "",
          amount: "",
          description: "",
          card_last4: "",
          lines: [emptyFormLine()],
        });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const vendorName = (id: number | null) => (id ? vendors.find((v) => v.id === id)?.name ?? id : "—");

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Purchasing cards</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "New P-card transaction"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Vendor</label>
                <select value={form.vendor_id} onChange={(e) => setForm((f) => ({ ...f, vendor_id: Number(e.target.value) }))}>
                  <option value={0}>—</option>
                  {vendors.map((v) => (
                    <option key={v.id} value={v.id}>{v.name}</option>
                  ))}
                </select>
              </div>
              <div className={styles.formGroup}>
                <label>Date</label>
                <input type="date" value={form.transaction_date} onChange={(e) => setForm((f) => ({ ...f, transaction_date: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Card last 4</label>
                <input value={form.card_last4} onChange={(e) => setForm((f) => ({ ...f, card_last4: e.target.value }))} maxLength={4} />
              </div>
            </div>
            <div className={styles.formRow}>
              <strong>Distribution lines</strong>
              <button type="button" className={styles.btn} onClick={addDistributionLine}>Add line</button>
            </div>
            <div className={styles.tableWrap} style={{ marginBottom: "1rem" }}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Account</th>
                    <th>Amount</th>
                    <th>Description</th>
                    <th>Tax incentive</th>
                    <th>1099 code</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {form.lines.map((line, idx) => (
                    <tr key={idx}>
                      <td>
                        <select
                          value={line.account_id}
                          onChange={(e) => updateDistributionLine(idx, "account_id", Number(e.target.value))}
                          required={idx === 0 && form.lines.length === 1}
                        >
                          <option value={0}>Select account</option>
                          {accounts.map((a) => (
                            <option key={a.id} value={a.id}>{a.code} – {a.name}</option>
                          ))}
                        </select>
                      </td>
                      <td>
                        <input
                          type="number"
                          step="0.01"
                          min="0"
                          value={line.amount}
                          onChange={(e) => updateDistributionLine(idx, "amount", e.target.value)}
                          required={idx === 0 && form.lines.length === 1}
                        />
                      </td>
                      <td>
                        <input
                          value={line.line_description}
                          onChange={(e) => updateDistributionLine(idx, "line_description", e.target.value)}
                          placeholder="Line description"
                        />
                      </td>
                      <td>
                        <input
                          value={line.tax_incentive_code}
                          onChange={(e) => updateDistributionLine(idx, "tax_incentive_code", e.target.value)}
                          placeholder="e.g. 2 char"
                          maxLength={8}
                        />
                      </td>
                      <td>
                        <input
                          type="text"
                          inputMode="numeric"
                          maxLength={2}
                          value={line.box_1099}
                          onChange={(e) => {
                            const v = e.target.value.replace(/\D/g, "").slice(0, 2);
                            updateDistributionLine(idx, "box_1099", v);
                          }}
                          placeholder="01–99"
                        />
                      </td>
                      <td>
                        {form.lines.length > 1 && (
                          <button type="button" className={styles.btn} onClick={() => removeDistributionLine(idx)}>Remove</button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Total (from lines)</label>
                <input type="text" value={totalFromLines()} readOnly style={{ background: "var(--bg-muted)", fontWeight: 600 }} />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>Description</label>
                <input value={form.description} onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))} required />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Create</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Date</th>
                <th>Vendor</th>
                <th>Amount</th>
                <th>Distribution</th>
                <th>Description</th>
                <th>Tax incentive</th>
                <th>1099 code</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{r.transaction_date}</td>
                  <td>{vendorName(r.vendor_id)}</td>
                  <td>{r.amount}</td>
                  <td>{(r.lines?.length ?? 0) ? `${r.lines?.length ?? 0} line(s)` : "—"}</td>
                  <td>{r.description}</td>
                  <td>{r.tax_incentive_code ?? "—"}</td>
                  <td>{r.flag_1099 ? "Yes" : "—"}</td>
                  <td><span className={r.status === "posted" ? `${styles.badge} ${styles.badgeSuccess}` : styles.badgeMuted}>{r.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.length === 0 && !showForm && <div className={styles.empty}>No P-card transactions.</div>}
      </div>
    </div>
  );
}
