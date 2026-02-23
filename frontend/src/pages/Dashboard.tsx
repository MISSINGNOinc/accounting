import { Link } from "react-router-dom";
import { useProject } from "../context/ProjectContext";
import styles from "../styles/Page.module.css";
import stylesLayout from "../styles/Layout.module.css";

export function Dashboard() {
  const { projectId } = useProject();
  const base = projectId ? `/p/${projectId}` : "";

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>Film Production Accounting</h1>
      <p className={styles.pageSubtitle}>
        GAAP-oriented ledger, accounts payable, payroll, and cost reporting. Use the sidebar to open
        Periods, Chart of Accounts, Vendors, Invoices, Ledger, and more.
      </p>
      <div className={styles.card}>
        <h2 className={styles.cardSectionTitle}>Quick links</h2>
        <ul className={styles.quickLinks}>
          <li><Link to={`${base}/periods`} className={stylesLayout.navLink}>Periods</Link></li>
          <li><Link to={`${base}/chart-of-accounts`} className={stylesLayout.navLink}>Chart of Accounts</Link></li>
          <li><Link to={`${base}/vendors`} className={stylesLayout.navLink}>Vendors</Link></li>
          <li><Link to={`${base}/invoices`} className={stylesLayout.navLink}>Invoices</Link></li>
          <li><Link to={`${base}/ledger`} className={stylesLayout.navLink}>Ledger</Link></li>
          <li><Link to={`${base}/cost-report`} className={stylesLayout.navLink}>Cost Report</Link></li>
        </ul>
      </div>
    </div>
  );
}
