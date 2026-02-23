import { useEffect, useState } from "react";
import { apiGet, apiPost, apiDelete } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Vendor {
  id: number;
  name: string;
  ein: string | null;
  w9_name: string | null;
  w9_address: string | null;
  w9_city: string | null;
  w9_state: string | null;
  w9_zip: string | null;
  default_1099: boolean;
  notes: string | null;
  active: boolean;
}

export function VendorsPage() {
  const { projectId } = useProject();
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "", ein: "", w9_name: "", w9_address: "", w9_city: "", w9_state: "", w9_zip: "",
    default_1099: false, notes: "", active: true,
  });

  const load = () => {
    setLoading(true);
    setError(null);
    apiGet<Vendor[]>("/vendors")
      .then(setVendors)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) load();
    else {
      setVendors([]);
      setLoading(false);
    }
  }, [projectId]);

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    apiPost<Vendor>("/vendors", {
      ...form,
      ein: form.ein || null,
      w9_name: form.w9_name || null,
      w9_address: form.w9_address || null,
      w9_city: form.w9_city || null,
      w9_state: form.w9_state || null,
      w9_zip: form.w9_zip || null,
      notes: form.notes || null,
    })
      .then(() => {
        setForm({ name: "", ein: "", w9_name: "", w9_address: "", w9_city: "", w9_state: "", w9_zip: "", default_1099: false, notes: "", active: true });
        setShowForm(false);
        load();
      })
      .catch((e) => setError(e.message));
  };

  const handleDelete = (id: number) => {
    if (!window.confirm("Delete this vendor?")) return;
    apiDelete(`/vendors/${id}`).then(load).catch((e) => setError(e.message));
  };

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Vendors (W-9)</h1>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.buttonGroup} style={{ marginBottom: "1rem" }}>
          <button type="button" className={`${styles.btn} ${styles.btnPrimary}`} onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "Add vendor"}
          </button>
        </div>
        {showForm && (
          <form onSubmit={handleCreate} style={{ marginBottom: "1rem" }}>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>Name</label>
                <input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
              </div>
              <div className={styles.formGroup}>
                <label>EIN</label>
                <input value={form.ein} onChange={(e) => setForm((f) => ({ ...f, ein: e.target.value }))} placeholder="XX-XXXXXXX" />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>W-9 Name</label>
                <input value={form.w9_name} onChange={(e) => setForm((f) => ({ ...f, w9_name: e.target.value }))} />
              </div>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>W-9 Address</label>
                <input value={form.w9_address} onChange={(e) => setForm((f) => ({ ...f, w9_address: e.target.value }))} />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>W-9 City</label>
                <input value={form.w9_city} onChange={(e) => setForm((f) => ({ ...f, w9_city: e.target.value }))} />
              </div>
              <div className={styles.formGroup}>
                <label>State</label>
                <input value={form.w9_state} onChange={(e) => setForm((f) => ({ ...f, w9_state: e.target.value }))} />
              </div>
              <div className={styles.formGroup}>
                <label>ZIP</label>
                <input value={form.w9_zip} onChange={(e) => setForm((f) => ({ ...f, w9_zip: e.target.value }))} />
              </div>
            </div>
            <div className={styles.formRow}>
              <label style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <input type="checkbox" checked={form.default_1099} onChange={(e) => setForm((f) => ({ ...f, default_1099: e.target.checked }))} />
                Default 1099
              </label>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup} style={{ flex: 2 }}>
                <label>Notes</label>
                <textarea value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} rows={2} />
              </div>
            </div>
            <button type="submit" className={`${styles.btn} ${styles.btnPrimary}`}>Create</button>
          </form>
        )}
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Name</th>
                <th>EIN</th>
                <th>W-9</th>
                <th>1099</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {vendors.map((v) => (
                <tr key={v.id}>
                  <td>{v.name}</td>
                  <td>{v.ein ?? "—"}</td>
                  <td>{v.w9_name ? `${v.w9_name}${v.w9_city ? `, ${v.w9_city}` : ""}` : "—"}</td>
                  <td>{v.default_1099 ? "Yes" : "No"}</td>
                  <td>
                    <button type="button" className={`${styles.btn} ${styles.btnDanger}`} onClick={() => handleDelete(v.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {vendors.length === 0 && !showForm && <div className={styles.empty}>No vendors.</div>}
      </div>
    </div>
  );
}
