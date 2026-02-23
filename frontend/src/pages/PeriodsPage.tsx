import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../api/client";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";

interface Period {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  is_soft_locked: boolean;
  is_closed: boolean;
  closed_at: string | null;
}

export function PeriodsPage() {
  const { projectId } = useProject();
  const [periods, setPeriods] = useState<Period[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentPeriodId, setCurrentPeriodId] = useState<number | null>(null);
  const [closingId, setClosingId] = useState<number | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      apiGet<Period[]>("/periods"),
      apiGet<Period | null>("/periods/current"),
    ])
      .then(([list, current]) => {
        setPeriods(list);
        setCurrentPeriodId(current?.id ?? null);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (projectId) {
      load();
    } else {
      setPeriods([]);
      setCurrentPeriodId(null);
      setLoading(false);
    }
  }, [projectId]);

  const closePeriod = (id: number) => {
    setClosingId(id);
    setError(null);
    apiPost<Period>(`/periods/${id}/close`)
      .then(load)
      .catch((e) => setError(e.message))
      .finally(() => setClosingId(null));
  };

  if (loading) return <div className={styles.page}>Loading…</div>;
  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Periods</h1>
      <p className={styles.pageSubtitle}>
        Production starts in Period 1. Close the current period to start the next—no naming or dates to enter.
      </p>
      {error && <div className={styles.card} style={{ color: "var(--error)" }}>{error}</div>}
      <div className={styles.card}>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Period</th>
                <th>Start</th>
                <th>End</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {periods.map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.start_date}</td>
                  <td>{p.is_closed ? p.end_date : "—"}</td>
                  <td>
                    {p.id === currentPeriodId && (
                      <span className={`${styles.badge} ${styles.badgePrimary}`} style={{ marginRight: "0.5rem" }}>Current</span>
                    )}
                    {p.is_closed ? (
                      <span className={`${styles.badge} ${styles.badgeSuccess}`}>Closed</span>
                    ) : (
                      <span className={`${styles.badge} ${styles.badgeMuted}`}>Open</span>
                    )}
                  </td>
                  <td>
                    {p.id === currentPeriodId && !p.is_closed && (
                      <button
                        type="button"
                        className={`${styles.btn} ${styles.btnPrimary}`}
                        onClick={() => closePeriod(p.id)}
                        disabled={closingId !== null}
                      >
                        {closingId === p.id ? "Closing…" : "Close period"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
