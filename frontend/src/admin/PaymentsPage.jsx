import { useState } from "react";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { getAllPayments, refundPayment } from "../services/paymentService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Modal from "../components/Modal";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { downloadReceipt } from "../utils/pdf";
import { formatCurrency, formatDateTime } from "../utils/format";

const STATUS = ["SUCCESS", "FAILED", "REFUNDED"].map((s) => ({ value: s, label: s.toLowerCase() }));
const METHOD = [{ value: "CARD", label: "Card" }, { value: "UPI", label: "UPI" }, { value: "NETBANKING", label: "Net banking" }];

export default function AdminPayments() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getAllPayments);
  const [refunding, setRefunding] = useState(null);
  const [busy, setBusy] = useState(false);

  const confirmRefund = async () => {
    setBusy(true);
    try {
      await refundPayment(refunding.id);
      toast.success(`Refunded ${formatCurrency(refunding.amount)} to ${refunding.client_name}`);
      setRefunding(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const columns = [
    { key: "created_at", label: "Date", render: (r) => formatDateTime(r.created_at), csv: (r) => r.created_at },
    { key: "transaction_id", label: "Transaction", render: (r) => <code>{r.transaction_id}</code> },
    { key: "client_name", label: "Client" },
    { key: "policy_name", label: "Policy" },
    { key: "amount", label: "Amount", render: (r) => formatCurrency(r.amount) },
    { key: "method_detail", label: "Method" },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      label: "",
      render: (r) => (
        <div className="row-actions">
          {r.status !== "FAILED" && (
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => downloadReceipt(r)} title="Receipt">
              <Icon name="download" size={14} />
            </button>
          )}
          {r.status === "SUCCESS" && (
            <button type="button" className="btn btn-danger btn-sm" onClick={() => setRefunding(r)}>Refund</button>
          )}
        </div>
      ),
    },
  ];

  return (
    <>
      <PageHeader title="Payments" subtitle="Simulated premium payments, failures and refunds" />
      <div className="card">
        <DataTable
          columns={columns}
          rows={data}
          emptyText="No payments yet."
          searchKeys={[(r) => r.transaction_id, (r) => r.client_name, (r) => r.policy_name]}
          filters={[{ key: "status", label: "Status", options: STATUS }, { key: "method", label: "Method", options: METHOD }]}
          exportName="payments"
        />
      </div>

      {refunding && (
        <Modal title="Confirm refund" onClose={() => !busy && setRefunding(null)}>
          <p>
            Refund <strong>{formatCurrency(refunding.amount)}</strong> to <strong>{refunding.client_name}</strong>?
            Their policy <strong>{refunding.policy_number}</strong> will be cancelled and they will be notified.
          </p>
          <div className="grid-2">
            <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => setRefunding(null)}>Cancel</button>
            <button type="button" className="btn btn-danger" disabled={busy} onClick={confirmRefund}>{busy ? "Refunding..." : "Refund & cancel policy"}</button>
          </div>
        </Modal>
      )}
    </>
  );
}
