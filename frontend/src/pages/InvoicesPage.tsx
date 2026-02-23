import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPatch, apiPost } from "../api/client";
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
interface Period {
  id: number;
  name: string;
}
interface POLine {
  id: number;
  account_id: number;
  amount: string;
  amount_relieved?: string;
  sort_order: number;
}
interface PO {
  id: number;
  po_number: string;
  vendor_id: number;
  order_date: string;
  amount: string;
  status: string;
  lines: POLine[];
}
interface DistributionLine {
  id: number;
  account_id: number;
  amount: string;
  line_description: string | null;
  tax_incentive_code: string | null;
  box_1099: number | null;
  sort_order: number;
  purchase_order_line_id?: number | null;
}
interface Invoice {
  id: number;
  vendor_id: number;
  ledger_transaction_id: number | null;
  transaction_number: number | null;
  purchase_order_id: number | null;
  invoice_number: string;
  invoice_date: string;
  due_date: string | null;
  effective_date: string | null;
  amount: string;
  tax_incentive_code: string | null;
  flag_1099: boolean;
  description: string | null;
  status: string;
  posted_at: string | null;
  is_urgent: boolean;
  payment_id: number | null;
  payment_date: string | null;
  lines: DistributionLine[];
}

type TabFilter = "all" | "draft" | "posted" | "reversed" | "posted_unpaid" | "paid";

const emptyFormLine = (): {
  account_id: number;
  amount: string;
  purchase_order_line_id: number | null;
  line_description: string;
  tax_incentive_code: string;
  box_1099: string;
} => ({
  account_id: 0,
  amount: "",
  purchase_order_line_id: null,
  line_description: "",
  tax_incentive_code: "",
  box_1099: "",
});

function buildInvoicesQuery(tab: TabFilter, search: string, dateFilters: Record<string, string>): string {
  const params = new URLSearchParams();
  if (tab === "posted_unpaid") {
    params.set("status", "posted");
    params.set("unpaid_only", "true");
  } else if (tab === "paid") {
    params.set("paid_only", "true");
  } else if (tab !== "all") {
    params.set("status", tab);
  }
  if (search.trim()) params.set("search", search.trim());
  if (dateFilters.due_date_from) params.set("due_date_from", dateFilters.due_date_from);
  if (dateFilters.due_date_to) params.set("due_date_to", dateFilters.due_date_to);
  if (dateFilters.effective_date_from) params.set("effective_date_from", dateFilters.effective_date_from);
  if (dateFilters.effective_date_to) params.set("effective_date_to", dateFilters.effective_date_to);
  if (dateFilters.posted_date_from) params.set("posted_date_from", dateFilters.posted_date_from);
  if (dateFilters.posted_date_to) params.set("posted_date_to", dateFilters.posted_date_to);
  const q = params.toString();
  return q ? `/invoices?${q}` : "/invoices";
}

export function InvoicesPage() {
  const { projectId, canManageAp } = useProject();
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [periods, setPeriods] = useState<Period[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<PO[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<TabFilter>("all");
  const [search, setSearch] = useState("");
  const [dateFilters, setDateFilters] = useState<Record<string, string>>({});
  const [showForm, setShowForm] = useState(false);
  const [reverseInvoiceId, setReverseInvoiceId] = useState<number | null>(null);
  const [reversePeriodId, setReversePeriodId] = useState<number>(0);
  const [currentPeriodId, setCurrentPeriodId] = useState<number | null>(null);
  const [reverseConfirming, setReverseConfirming] = useState(false);
  const [paymentSelectedIds, setPaymentSelectedIds] = useState<Set<number>>(new Set());
  const [showPaymentForm, setShowPaymentForm] = useState(false);
  const [paymentForm, setPaymentForm] = useState({ payment_date: "", method: "check" });
  const [paymentSubmitting, setPaymentSubmitting] = useState(false);
  const [form, setForm] = useState({
    vendor_id: 0,
    invoice_number: "",
    invoice_date: "",
    due_date: "",
    effective_date: "",
    amount: "",
    description: "",
    purchase_order_id: 0 as number | null,
    lines: [emptyFormLine()] as ReturnType<typeof emptyFormLine>[],
  });

  const loadInvoices = useCallback(() => {
    if (!projectId) return;
    const path = buildInvoicesQuery(tab, search, dateFilters);
    setLoading(true);
    setError(null);
    apiGet<Invoice[]>(path)
      .then(setInvoices)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [projectId, tab, search, dateFilters]);

  const loadRefData = useCallback(() => {
    if (!projectId) return;
    Promise.all([
      apiGet<Vendor[]>("/vendors"),
      apiGet<Account[]>("/chart-of-accounts"),
      apiGet<Period[]>("/periods"),
      apiGet<PO[]>("/purchase-orders"),
      apiGet<Period | null>("/periods/current"),
    ])
      .then(([v, a, p, pos, current]) => {
        setVendors(v);
        setAccounts(a);
        setPeriods(p);
        setPurchaseOrders(pos);
        setCurrentPeriodId(current?.id ?? null);
        if (current?.id) setReversePeriodId(current.id);
        else if (p.length && p[0]) setReversePeriodId(p[0].id);
      })
      .catch((e) => setError(e.message));
  }, [projectId]);

  useEffect(() => {
    if (projectId) {
      loadRefData();
    } else {
      setInvoices([]);
      setVendors([]);
      setAccounts([]);
      setPeriods([]);
      setPurchaseOrders([]);
      setLoading(false);
    }
  }, [projectId, loadRefData]);

  useEffect(() => {
    if (projectId) loadInvoices();
  }, [projectId, loadInvoices]);

  const addDistributionLine = () => {
    setForm((f) => ({ ...f, lines: [...f.lines, emptyFormLine()] }));
  };
  const updateDistributionLine = (
    idx: number,
    field: keyof ReturnType<typeof emptyFormLine>,
    value: number | string | null
  ) => {
    setForm((f) => ({
      ...f,
      lines: f.lines.map((l, i) => (i === idx ? { ...l, [field]: value } : l)),
    }));
  };
  const removeDistributionLine = (idx: number) => {
    setForm((f) => ({ ...f, lines: f.lines.filter((_, i) => i !== idx) }));
  };
  const totalFromLines = () => {
    const sum = form.lines.reduce((s, l) => s + (parseFloat(l.amount) || 0), 0);
    return sum.toFixed(2);
  };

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
        purchase_order_line_id: l.purchase_order_line_id || null,
      }));
    const total = lines.length
      ? lines.reduce((s, l) => s + parseFloat(l.amount), 0)
      : parseFloat(form.amount) || 0;
    apiPost<Invoice>("/invoices", {
      vendor_id: form.vendor_id,
      invoice_number: form.invoice_number,
      invoice_date: form.invoice_date,
      due_date: form.due_date || null,
      effective_date: form.effective_date || null,
      amount: String(total),
      tax_incentive_code: null,
      flag_1099: false,
      description: form.description || null,
      purchase_order_id: form.purchase_order_id || null,
      lines: lines.length ? lines : [],
    })
      .then(() => {
        setForm({
          vendor_id: 0,
          invoice_number: "",
          invoice_date: "",
          due_date: "",
          effective_date: "",
          amount: "",
          description: "",
          purchase_order_id: null,
          lines: [emptyFormLine()],
        });
        setShowForm(false);
        loadInvoices();
      })
      .catch((e) => setError(e.message));
  };

  const handleReverse = () => {
    if (!reverseInvoiceId || !reversePeriodId) return;
    setReverseConfirming(true);
    apiPost<{ invoice: Invoice }>(`/invoices/${reverseInvoiceId}/reverse`, { period_id: reversePeriodId })
      .then(() => {
        setReverseInvoiceId(null);
        setReversePeriodId(currentPeriodId ?? periods[0]?.id ?? 0);
        setReverseConfirming(false);
        loadInvoices();
      })
      .catch((e) => {
        setError(e.message);
        setReverseConfirming(false);
      });
  };

  const toggleUrgent = (inv: Invoice) => {
    apiPatch<Invoice>(`/invoices/${inv.id}`, { is_urgent: !inv.is_urgent })
      .then(() => loadInvoices())
      .catch((e) => setError(e.message));
  };

  const postedUnpaidInvoices = invoices.filter((inv) => inv.status === "posted" && !inv.payment_id);
  const togglePaymentSelect = (id: number) => {
    setPaymentSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };
  const selectAllPostedUnpaid = () => {
    if (paymentSelectedIds.size === postedUnpaidInvoices.length) {
      setPaymentSelectedIds(new Set());
    } else {
      setPaymentSelectedIds(new Set(postedUnpaidInvoices.map((inv) => inv.id)));
    }
  };
  const handleCreatePayment = (e: React.FormEvent) => {
    e.preventDefault();
    const ids = Array.from(paymentSelectedIds);
    if (!ids.length || !paymentForm.payment_date) return;
    setPaymentSubmitting(true);
    apiPost<{ id: number }>("/payments", {
      payment_date: paymentForm.payment_date,
      method: paymentForm.method,
      invoice_ids: ids,
    })
      .then(() => {
        setPaymentSelectedIds(new Set());
        setShowPaymentForm(false);
        setPaymentForm({ payment_date: "", method: "check" });
        loadInvoices();
      })
      .catch((e) => setError(e.message))
      .finally(() => setPaymentSubmitting(false));
  };

  const vendorName = (id: number) => vendors.find((v) => v.id === id)?.name ?? id;
  const poNumberForInvoice = (inv: Invoice) =>
    inv.purchase_order_id ? purchaseOrders.find((po) => po.id === inv.purchase_order_id)?.po_number ?? "—" : "—";
  const selectedPOLines = form.purchase_order_id
    ? purchaseOrders.find((po) => po.id === form.purchase_order_id)?.lines ?? []
    : [];
  const accountCode = (accountId: number) => accounts.find((a) => a.id === accountId)?.code ?? String(accountId);
  const effectiveDisplay = (inv: Invoice) => inv.effective_date ?? inv.invoice_date ?? "—";
  const postedDisplay = (inv: Invoice) =>
    inv.posted_at ? new Date(inv.posted_at).toLocaleDateString() : "—";

  const statusBadgeClass = (status: string) => {
    if (status === "posted") return `${styles.badge} ${styles.badgeSuccess}`;
    if (status === "reversed") return `${styles.badge} ${styles.badgeMuted}`;
    return styles.badgeMuted;
  };

  if (loading && invoices.length === 0) return <div className={styles.page}>Loading…</div>;

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Accounts payable</h1>
      {error && (
        <div className={styles.card} style={{ color: "var(--error)" }}>
          {error}
        </div>
      )}
      <div className={styles.card}>
        <div className={styles.tabs}>
          {(["all", "draft", "posted", "reversed", "posted_unpaid", "paid"] as const).map((t) => (
            <button
              key={t}
              type="button"
              className={tab === t ? `${styles.tab} ${styles.tabActive}` : styles.tab}
              onClick={() => setTab(t)}
            >
              {t === "all"
                ? "All"
                : t === "posted_unpaid"
                  ? "Posted & unpaid"
                  : t === "paid"
                    ? "Paid"
                    : t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
        <div className={styles.filtersRow}>
          <div className={styles.formGroup} style={{ minWidth: "200px" }}>
            <label>Search</label>
            <input
              type="search"
              placeholder="Invoice #, vendor, description"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Due from</label>
            <input
              type="date"
              value={dateFilters.due_date_from ?? ""}
              onChange={(e) => setDateFilters((f) => ({ ...f, due_date_from: e.target.value }))}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Due to</label>
            <input
              type="date"
              value={dateFilters.due_date_to ?? ""}
              onChange={(e) => setDateFilters((f) => ({ ...f, due_date_to: e.target.value }))}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Effective from</label>
            <input
              type="date"
              value={dateFilters.effective_date_from ?? ""}
              onChange={(e) => setDateFilters((f) => ({ ...f, effective_date_from: e.target.value }))}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Effective to</label>
            <input
              type="date"
              value={dateFilters.effective_date_to ?? ""}
              onChange={(e) => setDateFilters((f) => ({ ...f, effective_date_to: e.target.value }))}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Posted from</label>
            <input
              type="date"
              value={dateFilters.posted_date_from ?? ""}
              onChange={(e) => setDateFilters((f) => ({ ...f, posted_date_from: e.target.value }))}
            />
          </div>
          <div className={styles.formGroup}>
            <label>Posted to</label>
            <input
              type="date"
              value={dateFilters.posted_date_to ?? ""}
              onChange={(e) => setDateFilters((f) => ({ ...f, posted_date_to: e.target.value }))}
            />
          </div>
        </div>
        {canManageAp && (
          <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
            <button
              type="button"
              className={`${styles.btn} ${styles.btnPrimary}`}
              onClick={() => setShowForm(!showForm)}
            >
              {showForm ? "Cancel" : "New invoice"}
            </button>
            {postedUnpaidInvoices.length > 0 && (
              <button
                type="button"
                className={styles.btn}
                onClick={() => setShowPaymentForm(!showPaymentForm)}
              >
                {showPaymentForm ? "Cancel payment" : "Create payment"}
              </button>
            )}
          </div>
        )}
        {showPaymentForm && postedUnpaidInvoices.length > 0 && (
          <form onSubmit={handleCreatePayment} className={styles.card} style={{ marginBottom: "1rem", padding: "1rem" }}>
            <h3 className={styles.cardSectionTitle}>Create payment</h3>
            <p>Select posted, unpaid invoices to include in this payment.</p>
            <div className={styles.formRow} style={{ marginBottom: "0.5rem" }}>
              <button type="button" className={styles.btn} onClick={selectAllPostedUnpaid}>
                {paymentSelectedIds.size === postedUnpaidInvoices.length ? "Clear selection" : "Select all unpaid"}
              </button>
            </div>
            <div className={styles.tableWrap} style={{ marginBottom: "1rem", maxHeight: "120px", overflow: "auto" }}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th></th>
                    <th>Invoice #</th>
                    <th>Vendor</th>
                    <th>Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {postedUnpaidInvoices.map((inv) => (
                    <tr key={inv.id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={paymentSelectedIds.has(inv.id)}
                          onChange={() => togglePaymentSelect(inv.id)}
                        />
                      </td>
                      <td>{inv.invoice_number}</td>
                      <td>{vendorName(inv.vendor_id)}</td>
                      <td>{inv.amount}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Payment date</label>
                <input
                  type="date"
                  value={paymentForm.payment_date}
                  onChange={(e) => setPaymentForm((f) => ({ ...f, payment_date: e.target.value }))}
                  required
                />
              </div>
              <div className={styles.formGroup}>
                <label>Method</label>
                <select
                  value={paymentForm.method}
                  onChange={(e) => setPaymentForm((f) => ({ ...f, method: e.target.value }))}
                >
                  <option value="check">Check</option>
                  <option value="ach">ACH</option>
                  <option value="wire">Wire</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div className={styles.buttonGroup}>
                <button
                  type="submit"
                  className={`${styles.btn} ${styles.btnPrimary}`}
                  disabled={paymentSelectedIds.size === 0 || !paymentForm.payment_date || paymentSubmitting}
                >
                  {paymentSubmitting ? "Creating…" : "Create payment"}
                </button>
              </div>
            </div>
          </form>
        )}
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Vendor</label>
                <select
                  value={form.vendor_id}
                  onChange={(e) => setForm((f) => ({ ...f, vendor_id: Number(e.target.value) }))}
                  required
                >
                  <option value={0}>Select</option>
                  {vendors.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className={styles.formGroup}>
                <label>Invoice #</label>
                <input
                  value={form.invoice_number}
                  onChange={(e) => setForm((f) => ({ ...f, invoice_number: e.target.value }))}
                  required
                />
              </div>
              <div className={styles.formGroup}>
                <label>Date</label>
                <input
                  type="date"
                  value={form.invoice_date}
                  onChange={(e) => setForm((f) => ({ ...f, invoice_date: e.target.value }))}
                  required
                />
              </div>
              <div className={styles.formGroup}>
                <label>Due date</label>
                <input
                  type="date"
                  value={form.due_date}
                  onChange={(e) => setForm((f) => ({ ...f, due_date: e.target.value }))}
                />
              </div>
              <div className={styles.formGroup}>
                <label>Effective date</label>
                <input
                  type="date"
                  value={form.effective_date}
                  onChange={(e) => setForm((f) => ({ ...f, effective_date: e.target.value }))}
                />
              </div>
              <div className={styles.formGroup}>
                <label>Purchase order</label>
                <select
                  value={form.purchase_order_id ?? ""}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      purchase_order_id: e.target.value ? Number(e.target.value) : null,
                    }))
                  }
                >
                  <option value="">None</option>
                  {purchaseOrders
                    .filter((po) => po.status === "draft" || po.status === "posted")
                    .map((po) => (
                      <option key={po.id} value={po.id}>
                        {po.po_number} ({po.amount})
                      </option>
                    ))}
                </select>
              </div>
            </div>
            <div className={styles.formRow}>
              <strong>Distribution lines</strong>
              <button type="button" className={styles.btn} onClick={addDistributionLine}>
                Add line
              </button>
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
                    <th>Relieve PO line</th>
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
                        {selectedPOLines.length > 0 ? (
                          <select
                            value={line.purchase_order_line_id ?? ""}
                            onChange={(e) =>
                              updateDistributionLine(
                                idx,
                                "purchase_order_line_id",
                                e.target.value ? Number(e.target.value) : null
                              )
                            }
                          >
                            <option value="">—</option>
                            {selectedPOLines.map((pol) => (
                              <option key={pol.id} value={pol.id}>
                                {accountCode(pol.account_id)} – {pol.amount}
                                {pol.amount_relieved ? ` (${pol.amount_relieved} relieved)` : ""}
                              </option>
                            ))}
                          </select>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>
                        {form.lines.length > 1 && (
                          <button
                            type="button"
                            className={styles.btn}
                            onClick={() => removeDistributionLine(idx)}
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
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Total (from lines)</label>
                <input
                  type="text"
                  className={styles.inputReadOnly}
                  value={totalFromLines()}
                  readOnly
                />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>Description</label>
                <input
                  value={form.description}
                  onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>
              Create
            </button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Trans #</th>
                <th>Invoice #</th>
                <th>PO</th>
                <th>Vendor</th>
                <th>Description</th>
                <th>Effective date</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Payment</th>
                <th>Posted date</th>
                <th>Urgent</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.transaction_number ?? "—"}</td>
                  <td>{inv.invoice_number}</td>
                  <td>{poNumberForInvoice(inv)}</td>
                  <td>{vendorName(inv.vendor_id)}</td>
                  <td>{inv.description ?? "—"}</td>
                  <td>{effectiveDisplay(inv)}</td>
                  <td>{inv.amount}</td>
                  <td>
                    <span className={statusBadgeClass(inv.status)}>{inv.status}</span>
                  </td>
                  <td>
                    {inv.payment_id
                      ? (inv.payment_date ? new Date(inv.payment_date).toLocaleDateString() : "Paid")
                      : "—"}
                  </td>
                  <td>{postedDisplay(inv)}</td>
                  <td>
                    {inv.status === "posted" && canManageAp ? (
                      <button
                        type="button"
                        className={styles.btn}
                        onClick={() => toggleUrgent(inv)}
                        title={inv.is_urgent ? "Unmark urgent" : "Mark urgent"}
                      >
                        {inv.is_urgent ? "Urgent" : "—"}
                      </button>
                    ) : (
                      inv.is_urgent ? "Urgent" : "—"
                    )}
                  </td>
                  <td>
                    {inv.status === "posted" && canManageAp && (
                      <button
                        type="button"
                        className={`${styles.btn} ${styles.btnDanger}`}
                        onClick={() => setReverseInvoiceId(inv.id)}
                      >
                        Reverse
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {invoices.length === 0 && !showForm && (
          <div className={styles.empty}>No invoices.</div>
        )}
      </div>

      {reverseInvoiceId !== null && (
        <div className={styles.card} style={{ marginTop: "1rem" }}>
          <h2 className={styles.cardSectionTitle}>Reverse invoice</h2>
          <p>Choose the period for the reversal transaction.</p>
          <div className={styles.formRow}>
            <div className={styles.formGroup}>
              <label>Period</label>
              <select
                value={reversePeriodId}
                onChange={(e) => setReversePeriodId(Number(e.target.value))}
              >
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
                onClick={handleReverse}
                disabled={reverseConfirming || !reversePeriodId}
              >
                {reverseConfirming ? "Reversing…" : "Confirm reverse"}
              </button>
              <button
                type="button"
                className={styles.btn}
                onClick={() => setReverseInvoiceId(null)}
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
