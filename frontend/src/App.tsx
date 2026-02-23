import { Routes, Route, Navigate } from "react-router-dom";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { ProjectScope } from "./components/ProjectScope";
import { RedirectToProject } from "./components/RedirectToProject";
import { AuthProvider } from "./context/AuthContext";
import { ProjectProvider } from "./context/ProjectContext";
import { Dashboard } from "./pages/Dashboard";
import { PeriodsPage } from "./pages/PeriodsPage";
import { ChartOfAccountsPage } from "./pages/ChartOfAccountsPage";
import { VendorsPage } from "./pages/VendorsPage";
import { BanksPage } from "./pages/BanksPage";
import { EmployeesPage } from "./pages/EmployeesPage";
import { InvoicesPage } from "./pages/InvoicesPage";
import { PettyCashPage } from "./pages/PettyCashPage";
import { PCardsPage } from "./pages/PCardsPage";
import { PurchaseOrdersPage } from "./pages/PurchaseOrdersPage";
import { JournalPage } from "./pages/JournalPage";
import { LedgerPage } from "./pages/LedgerPage";
import { ReconciliationsPage } from "./pages/ReconciliationsPage";
import { CostReportPage } from "./pages/CostReportPage";
import { TrialBalancePage } from "./pages/TrialBalancePage";
import { GeneralLedgerPage } from "./pages/GeneralLedgerPage";
import { ApprovalsPage } from "./pages/ApprovalsPage";
import { BudgetPage } from "./pages/BudgetPage";
import { LoginPage } from "./pages/LoginPage";
import { AdminPage } from "./pages/AdminPage";

function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/*"
          element={
            <ProtectedRoute>
              <ProjectProvider>
                <Routes>
                  <Route path="/" element={<RedirectToProject />} />
                  <Route path="/p/:projectId" element={<ProjectScope />}>
                    <Route index element={<Dashboard />} />
                    <Route path="periods" element={<PeriodsPage />} />
                    <Route path="chart-of-accounts" element={<ChartOfAccountsPage />} />
                    <Route path="vendors" element={<VendorsPage />} />
                    <Route path="banks" element={<BanksPage />} />
                    <Route path="employees" element={<EmployeesPage />} />
                    <Route path="invoices" element={<InvoicesPage />} />
                    <Route path="petty-cash" element={<PettyCashPage />} />
                    <Route path="pcards" element={<PCardsPage />} />
                    <Route path="purchase-orders" element={<PurchaseOrdersPage />} />
                    <Route path="journal" element={<JournalPage />} />
                    <Route path="ledger" element={<LedgerPage />} />
                    <Route path="reconciliations" element={<ReconciliationsPage />} />
                    <Route path="cost-report" element={<CostReportPage />} />
                    <Route path="trial-balance" element={<TrialBalancePage />} />
                    <Route path="reports/general-ledger" element={<GeneralLedgerPage />} />
                    <Route path="approvals" element={<ApprovalsPage />} />
                    <Route path="budget" element={<BudgetPage />} />
                  </Route>
                  <Route path="/admin" element={<AdminPage />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </ProjectProvider>
            </ProtectedRoute>
          }
        />
      </Routes>
    </AuthProvider>
  );
}

export default App;
