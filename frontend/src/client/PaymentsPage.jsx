import useAuth from "../hooks/useAuth";
import useFetch from "../hooks/useFetch";
import { getMyPayments } from "../services/paymentService";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import StatCard from "../components/StatCard";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { downloadReceipt } from "../utils/pdf";
import { formatCurrency, formatDateTime } from "../utils/format";

const STATUS_OPTIONS = ["SUCCESS", "FAILED", "REFUNDED"].map((s) => ({ value: s, label: s.toLowerCase() }));

export default function ClientPayments() {
  const { user } = useAuth();
  const { data, loading, error } = useFetch(getMyPayments);
  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const paid = data.filter((p) => p.status === "SUCCESS").reduce((sum, p) => sum + p.amount, 0);
  const columns = [
    { key: "created_at", label: "Date", render: (r) => formatDateTime(r.created_at), csv: (r) => r.created_at },
    { key: "policy_name", label: "Policy", render: (r) => <><strong>{r.policy_name}</strong><br /><small className="muted">{r.policy_number}</small></> },
    { key: "amount", label: "Amount", render: (r) => formatCurrency(r.amount) },
    { key: "method_detail", label: "Method" },
    { key: "transaction_id", label: "Transaction ID", render: (r) => <code>{r.transaction_id}</code> },
    {
      key: "status",
      label: "Status",
      render: (r) => (
        <>
          <StatusBadge status={r.status} />
          {r.failure_reason && <small className="cell-note">{r.failure_reason}</small>}
        </>
      ),
    },
    {
      key: "action",
      label: "",
      render: (r) =>
        r.status !== "FAILED" && (
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => downloadReceipt(r, user)}>
            <Icon name="download" size={14} /> Receipt
          </button>
        ),
    },
  ];

  return (
    <>
      <PageHeader title="Payments" subtitle="Your premium payments and receipts" />
      <div className="stats">
        <StatCard label="Total paid" value={formatCurrency(paid)} icon="wallet" />
        <StatCard label="Successful payments" value={data.filter((p) => p.status === "SUCCESS").length} icon="check" />
        <StatCard label="Failed attempts" value={data.filter((p) => p.status === "FAILED").length} icon="alert" />
      </div>
      <div className="card">
        <DataTable
          columns={columns}
          rows={data}
          emptyText="No payments yet."
          searchKeys={[(r) => r.policy_name, (r) => r.transaction_id, (r) => r.policy_number]}
          filters={[{ key: "status", label: "Status", options: STATUS_OPTIONS }]}
          exportName="my-payments"
        />
      </div>
    </>
  );
}
