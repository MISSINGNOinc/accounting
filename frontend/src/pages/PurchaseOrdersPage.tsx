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
interface POLine {
  id: number;
  account_id: number;
  amount: string;
  amount_relieved?: string;
  sort_order: number;
}
interface Workflow {
  id: number;
  name: string;
  workflow_type: string;
  enabled: boolean;
}
interface PO {
  id: number;
  vendor_id: number;
  po_number: string;
  order_date: string;
  amount: string;
  tax_incentive_code: string | null;
  flag_1099: boolean;
  description: string | null;
  status: string;
  approval_status?: string;
  approval_workflow_id?: number | null;
  lines?: POLine[];
}

const emptyFormLine = () => ({
  account_id: 0,
  amount: "",
  line_description: "",
  tax_incentive_code: "",
  box_1099: "",
});

export function PurchaseOrdersPage() {
  const { projectId, canManageAp } = useProject();
  const [rows, setRows] = useState<PO[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [submitPoId, setSubmitPoId] = useState<number | null>(null);
  const [submitWorkflowId, setSubmitWorkflowId] = useState<number>(0);
  const [form, setForm] = useState({
    vendor_id: 0,
    po_number: "",
    order_date: "",
    amount: "",
    description: "",
    lines: [emptyFormLine()] as ReturnType<typeof emptyFormLine>[],
  });

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<PO[]>("/purchase-orders"),
      apiGet<Vendor[]>("/vendors"),
      apiGet<Account[]>("/chart-of-accounts"),
      apiGet<Workflow[]>("/approvals/workflows?workflow_type=purchase_order"),
    ])
      .then(([data, vend, accts, wfs]) => {
        setRows(data);
        setVendors(vend);
        setAccounts(accts);
        setWorkflows(wfs.filter((w) => w.enabled));
        if (wfs.length && !submitWorkflowId) setSubmitWorkflowId(wfs[0]?.id ?? 0);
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
    apiPost<PO>("/purchase-orders", {
      vendor_id: form.vendor_id,
      po_number: form.po_number,
      order_date: form.order_date,
      amount: String(total),
      tax_incentive_code: null,
      flag_1099: false,
      description: form.description || null,
      lines: lines.length ? lines : [],
    })
      .then(() => {
        setForm({
          vendor_id: 0,
          po_number: "",
          order_date: "",
          amount: "",
          description: "",
          lines: [emptyFormLine()],
        });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const handleSubmitForApproval = () => {
    if (!submitPoId || !submitWorkflowId) return;
    apiPost(`/approvals/purchase-orders/${submitPoId}/submit`, { workflow_id: submitWorkflowId })
      .then(() => {
        setSubmitPoId(null);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const vendorName = (id: number) => vendors.find((v) => v.id === id)?.name ?? id;
  const totalRelieved = (po: PO) =>
    po.lines?.reduce((s, l) => s + (parseFloat(l.amount_relieved ?? "0") || 0), 0) ?? 0;

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Purchase orders</h1>
      {error && <div className={`${styles.card} ${styles.errorBox}`}>{error}</div>}
      <div className={styles.card}>
        {canManageAp && (
          <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
            <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
              {showForm ? "Cancel" : "New PO"}
            </button>
          </div>
        )}
        {canManageAp && showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Vendor</label>
                <select value={form.vendor_id} onChange={(e) => setForm((f) => ({ ...f, vendor_id: Number(e.target.value) }))} required>
                  <option value={0}>Select</option>
                  {vendors.map((v) => (
                    <option key={v.id} value={v.id}>{v.name}</option>
                  ))}
                </select>
              </div>
              <div className={styles.formGroup}>
                <label>PO number</label>
                <input value={form.po_number} onChange={(e) => setForm((f) => ({ ...f, po_number: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>Order date</label>
                <input type="date" value={form.order_date} onChange={(e) => setForm((f) => ({ ...f, order_date: e.target.value }))} required />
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
                        <input value={line.line_description} onChange={(e) => updateDistributionLine(idx, "line_description", e.target.value)} placeholder="Line description" />
                      </td>
                      <td>
                        <input value={line.tax_incentive_code} onChange={(e) => updateDistributionLine(idx, "tax_incentive_code", e.target.value)} placeholder="e.g. 2 char" maxLength={8} />
                      </td>
                      <td>
                        <input
                          type="text"
                          inputMode="numeric"
                          maxLength={2}
                          value={line.box_1099}
                          onChange={(e) => { const v = e.target.value.replace(/\D/g, "").slice(0, 2); updateDistributionLine(idx, "box_1099", v); }}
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
                <input type="text" className={styles.inputReadOnly} value={totalFromLines()} readOnly />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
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
                <th>PO #</th>
                <th>Vendor</th>
                <th>Date</th>
                <th>Amount</th>
                <th>Relieved</th>
                <th>Distribution</th>
                <th>Tax incentive</th>
                <th>1099 code</th>
                <th>Status</th>
                <th>Approval</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{r.po_number}</td>
                  <td>{vendorName(r.vendor_id)}</td>
                  <td>{r.order_date}</td>
                  <td>{r.amount}</td>
                  <td>{totalRelieved(r).toFixed(2)}</td>
                  <td>{(r.lines?.length ?? 0) ? `${r.lines?.length ?? 0} line(s)` : "—"}</td>
                  <td>{r.tax_incentive_code ?? "—"}</td>
                  <td>{r.flag_1099 ? "Yes" : "—"}</td>
                  <td><span className={r.status === "posted" ? `${styles.badge} ${styles.badgeSuccess}` : styles.badgeMuted}>{r.status}</span></td>
                  <td><span className={styles.badgeMuted}>{r.approval_status ?? "draft"}</span></td>
                  <td>
                    {canManageAp && r.status === "draft" && (r.approval_status === "draft" || !r.approval_status) && workflows.length > 0 && (
                      <button
                        type="button"
                        className={styles.btn}
                        onClick={() => { setSubmitPoId(r.id); setSubmitWorkflowId(workflows[0]?.id ?? 0); }}
                      >
                        Submit for approval
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.length === 0 && !showForm && <div className={styles.empty}>No purchase orders.</div>}
        {canManageAp && submitPoId !== null && (
          <div className={styles.card}>
            <h2 className={styles.cardSectionTitle}>Submit for approval</h2>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Workflow</label>
                <select
                  value={submitWorkflowId}
                  onChange={(e) => setSubmitWorkflowId(Number(e.target.value))}
                >
                  {workflows.map((w) => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>
              <div className={styles.buttonGroup}>
                <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={handleSubmitForApproval}>
                  Submit
                </button>
                <button type="button" className={styles.btn} onClick={() => setSubmitPoId(null)}>Cancel</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
