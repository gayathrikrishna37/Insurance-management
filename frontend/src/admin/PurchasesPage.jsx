import { Link } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import { getAllPurchases } from "../services/purchaseService";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatCurrency, formatDate } from "../utils/format";

const STATUS = ["ACTIVE", "PENDING_VERIFICATION", "MANUAL_REVIEW", "KYC_REJECTED", "PENDING_PAYMENT", "EXPIRED", "CANCELLED"]
  .map((s) => ({ value: s, label: s.replaceAll("_", " ").toLowerCase() }));
const CATEGORY = ["Health", "Life", "Motor", "Home", "Travel"].map((c) => ({ value: c, label: c }));

const columns = [
  { key: "policy_number", label: "Policy no." },
  { key: "client_name", label: "Client", render: (r) => <Link to={`/admin/clients/${r.user_id}`}>{r.client_name}</Link>, csv: (r) => r.client_name },
  { key: "policy_name", label: "Plan" },
  { key: "coverage_amount", label: "Cover", render: (r) => formatCurrency(r.coverage_amount) },
  { key: "premium", label: "Premium", render: (r) => formatCurrency(r.premium) },
  { key: "nominee_name", label: "Nominee", render: (r) => `${r.nominee_name} (${r.nominee_relation})` },
  { key: "created_at", label: "Purchased", render: (r) => formatDate(r.created_at) },
  { key: "end_date", label: "Valid until", render: (r) => formatDate(r.end_date) },
  { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
];

export default function PurchasesPage() {
  const { data, loading, error } = useFetch(getAllPurchases);
  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;
  return (
    <>
      <PageHeader title="Purchases" subtitle="Every policy sold to clients" />
      <div className="card">
        <DataTable
          columns={columns}
          rows={data}
          emptyText="No purchases yet."
          searchKeys={[(r) => r.policy_number, (r) => r.client_name, (r) => r.policy_name]}
          filters={[{ key: "status", label: "Status", options: STATUS }, { key: "category", label: "Category", options: CATEGORY }]}
          exportName="purchases"
        />
      </div>
    </>
  );
}
