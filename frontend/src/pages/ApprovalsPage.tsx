import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface PendingItem {
  document_type: string;
  document_id: number;
  po_number?: string;
  amount?: string;
  workflow_name?: string;
  step_index?: number;
}

export function ApprovalsPage() {
  const { projectId, canManageAp } = useProject();
  const [pending, setPending] = useState<PendingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actingId, setActingId] = useState<number | null>(null);

  const load = () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    apiGet<{ pending: PendingItem[] }>("/approvals/pending")
      .then((r) => setPending(r.pending))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else setPending([]);
  }, [projectId]);

  const handleApprove = (poId: number) => {
    setActingId(poId);
    apiPost(`/approvals/purchase-orders/${poId}/approve`, { action: "approved" })
      .then(() => load())
      .catch((e) => setError(e.message))
      .finally(() => setActingId(null));
  };

  const handleDeny = (poId: number) => {
    setActingId(poId);
    apiPost(`/approvals/purchase-orders/${poId}/approve`, { action: "denied" })
      .then(() => load())
      .catch((e) => setError(e.message))
      .finally(() => setActingId(null));
  };

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Approvals</h1>
      {error && (
        <div className={`${styles.card} ${styles.errorBox}`}>{error}</div>
      )}
      <div className={styles.card}>
        <p className={styles.pageSubtitle}>
          Items waiting for your approval. Approve or deny to move them forward.
        </p>
        {loading && <div className={styles.empty}>Loading…</div>}
        {!loading && (
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Document</th>
                  <th>Amount</th>
                  <th>Workflow</th>
                  <th>Step</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {pending.map((item) => (
                  <tr key={`${item.document_type}-${item.document_id}`}>
                    <td>{item.document_type === "purchase_order" ? "Purchase order" : item.document_type}</td>
                    <td>{item.po_number ?? item.document_id}</td>
                    <td>{item.amount ?? "—"}</td>
                    <td>{item.workflow_name ?? "—"}</td>
                    <td>{(item.step_index ?? 0) + 1}</td>
                    <td>
                      {canManageAp && item.document_type === "purchase_order" && (
                        <div className={styles.buttonGroup}>
                          <button
                            type="button"
                            className={`${styles.btn} ${styles.btnPrimary}`}
                            onClick={() => handleApprove(item.document_id)}
                            disabled={actingId === item.document_id}
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            className={`${styles.btn} ${styles.btnDanger}`}
                            onClick={() => handleDeny(item.document_id)}
                            disabled={actingId === item.document_id}
                          >
                            Deny
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!loading && pending.length === 0 && (
          <div className={styles.empty}>No items pending your approval.</div>
        )}
      </div>
    </div>
  );
}
