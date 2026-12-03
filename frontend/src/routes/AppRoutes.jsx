import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import ProtectedRoute, { landingFor } from "./ProtectedRoute";
import PublicLayout from "../layouts/PublicLayout";
import ClientLayout from "../layouts/ClientLayout";
import AdminLayout from "../layouts/AdminLayout";
import HomePage from "../public/HomePage";
import LoginPage from "../auth/LoginPage";
import RegisterPage from "../auth/RegisterPage";
// Plans — shared by the public website and the client portal
import PlanCatalog from "../plans/PlanCatalog";
import PlanDetails from "../plans/PlanDetails";
import ComparePlans from "../plans/ComparePlans";
// Client module
import ClientDashboard from "../client/DashboardPage";
import BuyWizardPage from "../client/BuyWizardPage";
import MyPolicies from "../client/MyPoliciesPage";
import ClientPayments from "../client/PaymentsPage";
import ClientClaims from "../client/ClaimsPage";
import SupportPage from "../client/SupportPage";
import CoverageCheckerPage from "../client/CoverageCheckerPage";
import ProfilePage from "../client/ProfilePage";
// Admin module
import AdminDashboard from "../admin/DashboardPage";
import ClientsPage from "../admin/ClientsPage";
import ClientDetailsPage from "../admin/ClientDetailsPage";
import ManagePolicies from "../admin/PoliciesPage";
import PurchasesPage from "../admin/PurchasesPage";
import VerificationsPage from "../admin/VerificationsPage";
import AdminPayments from "../admin/PaymentsPage";
import AdminClaims from "../admin/ClaimsPage";
import AdminSupport from "../admin/SupportPage";
import ReportsPage from "../admin/ReportsPage";
import ActivityLogPage from "../admin/ActivityLogPage";
import KnowledgeBasePage from "../admin/KnowledgeBasePage";

export default function AppRoutes() {
  const { user } = useAuth();
  const location = useLocation();
  // Logged-in users should not see login/register again: send them on (to ?next= or their home)
  const publicOnly = (page) => (user ? <Navigate to={landingFor(user, location.search)} replace /> : page);

  return (
    <Routes>
      {/* Public website — anyone can visit */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/plans" element={<PlanCatalog />} />
        <Route path="/plans/compare" element={<ComparePlans />} />
        <Route path="/plans/:id" element={<PlanDetails />} />
      </Route>
      <Route path="/login" element={publicOnly(<LoginPage />)} />
      <Route path="/register" element={publicOnly(<RegisterPage />)} />

      {/* Client module — only role "client" */}
      <Route element={<ProtectedRoute role="client" />}>
        <Route path="/client" element={<ClientLayout />}>
          <Route index element={<ClientDashboard />} />
          <Route path="policies" element={<PlanCatalog />} />
          <Route path="policies/compare" element={<ComparePlans />} />
          <Route path="policies/:id" element={<PlanDetails />} />
          <Route path="buy/:policyId" element={<BuyWizardPage />} />
          <Route path="my-policies" element={<MyPolicies />} />
          <Route path="payments" element={<ClientPayments />} />
          <Route path="claims" element={<ClientClaims />} />
          <Route path="policy-help" element={<CoverageCheckerPage />} />
          <Route path="support" element={<SupportPage />} />
          <Route path="profile" element={<ProfilePage />} />
        </Route>
      </Route>

      {/* Admin module — only role "admin" */}
      <Route element={<ProtectedRoute role="admin" />}>
        <Route path="/admin" element={<AdminLayout />}>
          <Route index element={<AdminDashboard />} />
          <Route path="clients" element={<ClientsPage />} />
          <Route path="clients/:id" element={<ClientDetailsPage />} />
          <Route path="policies" element={<ManagePolicies />} />
          <Route path="purchases" element={<PurchasesPage />} />
          <Route path="verifications" element={<VerificationsPage />} />
          <Route path="payments" element={<AdminPayments />} />
          <Route path="claims" element={<AdminClaims />} />
          <Route path="support" element={<AdminSupport />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="activity" element={<ActivityLogPage />} />
          <Route path="knowledge" element={<KnowledgeBasePage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
