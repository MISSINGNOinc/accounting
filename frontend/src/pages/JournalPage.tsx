import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Account {
  id: number;
  code: string;
  name: string;
}
interface JournalEntry {
  id: number;
  reference: string | null;
  transaction_date: string;
  description: string;
  tax_incentive_code: string | null;
  flag_1099: boolean;
  status: string;
}

export function JournalPage() {
  const { projectId } = useProject();
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [periods, setPeriods] = useState<{ id: number; name: string }[]>([]);
  const [currentPeriodId, setCurrentPeriodId] = useState<number | null>(null);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    period_id: 0, reference: "", transaction_date: "", description: "",
    lines: [
      { account_id: 0, debit: "", credit: "", line_description: "", tax_incentive_code: "", box_1099: "" },
      { account_id: 0, debit: "", credit: "", line_description: "", tax_incentive_code: "", box_1099: "" },
    ],
  });

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<JournalEntry[]>("/journal"),
      apiGet<{ id: number; name: string }[]>("/periods"),
      apiGet<Account[]>("/chart-of-accounts"),
      apiGet<{ id: number; name: string } | null>("/periods/current"),
    ])
      .then(([e, p, a, current]) => {
        setEntries(e);
        setPeriods(p);
        setAccounts(a);
        setCurrentPeriodId(current?.id ?? null);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setEntries([]);
      setPeriods([]);
      setCurrentPeriodId(null);
      setAccounts([]);
      setLoading(false);
    }
  }, [projectId]);

  // Default new journal entry to current (open) period when it loads.
  useEffect(() => {
    if (currentPeriodId != null) {
      setForm((f) => (f.period_id === 0 ? { ...f, period_id: currentPeriodId } : f));
    }
  }, [currentPeriodId]);

  const addLine = () => {
    setForm((f) => ({
      ...f,
      lines: [...f.lines, { account_id: 0, debit: "", credit: "", line_description: "", tax_incentive_code: "", box_1099: "" }],
    }));
  };

  const updateLine = (idx: number, field: string, value: string | number) => {
    setForm((f) => ({
      ...f,
      lines: f.lines.map((l, i) => (i === idx ? { ...l, [field]: value } : l)),
    }));
  };

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    const entriesPayload = form.lines
      .filter((l) => l.account_id && (l.debit || l.credit))
      .map((l) => ({
        account_id: l.account_id,
        debit: l.debit ? Number(l.debit) : 0,
        credit: l.credit ? Number(l.credit) : 0,
        line_description: l.line_description || null,
        tax_incentive_code: (l.tax_incentive_code as string)?.trim() || null,
        box_1099: l.box_1099 !== "" && /^\d{1,2}$/.test(String(l.box_1099)) ? Number(l.box_1099) : null,
      }));
    if (entriesPayload.length < 2) {
      setError("At least two balanced lines required.");
      return;
    }
    apiPost<JournalEntry>("/journal", {
      period_id: form.period_id,
      reference: form.reference || null,
      transaction_date: form.transaction_date,
      description: form.description,
      tax_incentive_code: null,
      flag_1099: false,
      entries: entriesPayload,
    })
      .then(() => {
        setForm({
          period_id: 0, reference: "", transaction_date: "", description: "",
          lines: [
            { account_id: 0, debit: "", credit: "", line_description: "", tax_incentive_code: "", box_1099: "" },
            { account_id: 0, debit: "", credit: "", line_description: "", tax_incentive_code: "", box_1099: "" },
          ],
        });
        setShowForm(false);
        load();
      })
      .catch((err) => setError(err.message));
  };

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Journal entries</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "New journal entry"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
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
                <label>Date</label>
                <input type="date" value={form.transaction_date} onChange={(e) => setForm((f) => ({ ...f, transaction_date: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Reference</label>
                <input value={form.reference} onChange={(e) => setForm((f) => ({ ...f, reference: e.target.value }))} />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>Description</label>
                <input value={form.description} onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))} required />
              </div>
            </div>
            <div style={{ marginBottom: "1rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem" }}>
                <strong>Lines (debits must equal credits). Description, tax incentive, and 1099 code are per line.</strong>
                <button type="button" className={`${styles.btn} ${styles.btnSecondary}`} onClick={addLine}>Add line</button>
              </div>
              {form.lines.map((line, idx) => (
                <div key={idx} className={styles.formRow} style={{ alignItems: "flex-end" }}>
                  <div className={styles.formGroup} style={{ flex: 2 }}>
                    <label>Account</label>
                    <select value={line.account_id} onChange={(e) => updateLine(idx, "account_id", Number(e.target.value))}>
                      <option value={0}>—</option>
                      {accounts.map((a) => (
                        <option key={a.id} value={a.id}>{a.code} – {a.name}</option>
                      ))}
                    </select>
                  </div>
                  <div className={styles.formGroup}>
                    <label>Debit</label>
                    <input type="number" step="0.01" value={line.debit} onChange={(e) => updateLine(idx, "debit", e.target.value)} />
                  </div>
                  <div className={styles.formGroup}>
                    <label>Credit</label>
                    <input type="number" step="0.01" value={line.credit} onChange={(e) => updateLine(idx, "credit", e.target.value)} />
                  </div>
                  <div className={styles.formGroup} style={{ flex: 2 }}>
                    <label>Description</label>
                    <input value={line.line_description} onChange={(e) => updateLine(idx, "line_description", e.target.value)} placeholder="Line description" />
                  </div>
                  <div className={styles.formGroup} style={{ maxWidth: "80px" }}>
                    <label>Tax incentive</label>
                    <input placeholder="e.g. 2 char" maxLength={8} value={line.tax_incentive_code} onChange={(e) => updateLine(idx, "tax_incentive_code", e.target.value)} />
                  </div>
                  <div className={styles.formGroup} style={{ maxWidth: "70px" }}>
                    <label>1099 code</label>
                    <input
                      type="text"
                      inputMode="numeric"
                      maxLength={2}
                      placeholder="01–99"
                      value={line.box_1099}
                      onChange={(e) => updateLine(idx, "box_1099", e.target.value.replace(/\D/g, "").slice(0, 2))}
                    />
                  </div>
                </div>
              ))}
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Post journal entry</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Date</th>
                <th>Reference</th>
                <th>Description</th>
                <th>Tax incentive</th>
                <th>1099 code</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={entry.id}>
                  <td>{entry.transaction_date}</td>
                  <td>{entry.reference ?? "—"}</td>
                  <td>{entry.description}</td>
                  <td>{entry.tax_incentive_code ?? "—"}</td>
                  <td>{entry.flag_1099 ? "Yes" : "—"}</td>
                  <td><span className={entry.status === "posted" ? `${styles.badge} ${styles.badgeSuccess}` : styles.badgeMuted}>{entry.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {entries.length === 0 && !showForm && <div className={styles.empty}>No journal entries.</div>}
      </div>
    </div>
  );
}
