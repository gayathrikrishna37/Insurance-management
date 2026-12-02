import { useCallback, useState } from "react";
import { Link, useParams } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import { getClient } from "../services/userService";
import { getAllPurchases } from "../services/purchaseService";
import { getAllPayments } from "../services/paymentService";
import { getAllClaims } from "../services/claimService";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import StatCard from "../components/StatCard";
import Tabs from "../components/Tabs";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { initialsOf } from "../layouts/UserMenu";
import { formatCurrency, formatDate, formatDateTime } from "../utils/format";

const POLICY_COLUMNS = [
  { key: "policy_number", label: "Policy no." },
  { key: "policy_name", label: "Plan" },
  { key: "coverage_amount", label: "Cover", render: (r) => formatCurrency(r.coverage_amount) },
  { key: "premium", label: "Premium", render: (r) => formatCurrency(r.premium) },
  { key: "end_date", label: "Valid until", render: (r) => formatDate(r.end_date) },
  { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
];
const PAYMENT_COLUMNS = [
  { key: "created_at", label: "Date", render: (r) => formatDateTime(r.created_at) },
  { key: "policy_name", label: "Policy" },
  { key: "amount", label: "Amount", render: (r) => formatCurrency(r.amount) },
  { key: "method_detail", label: "Method" },
  { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
];
const CLAIM_COLUMNS = [
  { key: "id", label: "#", render: (r) => `#${r.id}` },
  { key: "policy_name", label: "Policy" },
  { key: "amount", label: "Claimed", render: (r) => formatCurrency(r.amount) },
  { key: "approved_amount", label: "Approved", render: (r) => (r.approved_amount ? formatCurrency(r.approved_amount) : "—") },
  { key: "created_at", label: "Filed", render: (r) => formatDate(r.created_at) },
  { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
];

// One client's full picture: profile, policies, payments and claims
export default function ClientDetailsPage() {
  const { id } = useParams();
  const [tab, setTab] = useState("policies");
  const load = useCallback(async () => {
    const [client, purchases, payments, claims] = await Promise.all([
      getClient(id), getAllPurchases(id), getAllPayments(id), getAllClaims(id),
    ]);
    return { client, purchases, payments, claims };
  }, [id]);
  const { data, loading, error } = useFetch(load);

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const { client, purchases, payments, claims } = data;
  const paid = payments.filter((p) => p.status === "SUCCESS").reduce((s, p) => s + p.amount, 0);
  const received = claims.filter((c) => ["APPROVED", "SETTLED"].includes(c.status)).reduce((s, c) => s + c.approved_amount, 0);

  return (
    <>
      <Link className="text-link back-link" to="/admin/clients"><Icon name="back" size={15} /> All clients</Link>
      <PageHeader title={client.full_name} subtitle={`Client #${client.id} · joined ${formatDate(client.created_at)}`} />

      <div className="profile-strip card">
        <span className="avatar large">{initialsOf(client.full_name)}</span>
        <dl className="details">
          <dt>Email</dt><dd>{client.email}</dd>
          <dt>Phone</dt><dd>{client.phone || "—"}</dd>
          <dt>Address</dt><dd>{client.address || "—"}</dd>
          <dt>Status</dt><dd><StatusBadge tone={client.is_active ? "green" : "red"} label={client.is_active ? "active" : "disabled"} /></dd>
        </dl>
      </div>

      <div className="stats">
        <StatCard label="Active policies" value={purchases.filter((p) => p.status === "ACTIVE").length} icon="shield" />
        <StatCard label="Premium paid" value={formatCurrency(paid)} icon="wallet" />
        <StatCard label="Claims filed" value={claims.length} icon="gavel" />
        <StatCard label="Claims approved" value={formatCurrency(received)} icon="check" />
      </div>

      <Tabs
        tabs={[
          { id: "policies", label: "Policies", count: purchases.length },
          { id: "payments", label: "Payments", count: payments.length },
          { id: "claims", label: "Claims", count: claims.length },
        ]}
        active={tab}
        onChange={setTab}
      />
      <div className="card">
        {tab === "policies" && <DataTable columns={POLICY_COLUMNS} rows={purchases} emptyText="No policies." exportName={`client-${id}-policies`} />}
        {tab === "payments" && <DataTable columns={PAYMENT_COLUMNS} rows={payments} emptyText="No payments." exportName={`client-${id}-payments`} />}
        {tab === "claims" && <DataTable columns={CLAIM_COLUMNS} rows={claims} emptyText="No claims." exportName={`client-${id}-claims`} />}
      </div>
    </>
  );
}
