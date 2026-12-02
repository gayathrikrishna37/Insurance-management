import { useState } from "react";
import { Link } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { decideClaim, getAllClaims, openClaimDocument, settleClaim, startReview } from "../services/claimService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import ClaimTimeline from "../components/ClaimTimeline";
import Tabs from "../components/Tabs";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatCurrency, formatDate, formatFileSize } from "../utils/format";

const VIEWS = [
  { id: "OPEN", label: "Needs action", match: (c) => ["PENDING", "UNDER_REVIEW", "APPROVED"].includes(c.status) },
  { id: "SETTLED", label: "Settled", match: (c) => c.status === "SETTLED" },
  { id: "REJECTED", label: "Rejected", match: (c) => c.status === "REJECTED" },
  { id: "ALL", label: "All", match: () => true },
];

export default function AdminClaims() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getAllClaims);
  const [view, setView] = useState("OPEN");
  const [claim, setClaim] = useState(null);
  const [approvedAmount, setApprovedAmount] = useState("");
  const [remarks, setRemarks] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  const open = (c) => {
    setClaim(c);
    setApprovedAmount(String(c.amount));
    setRemarks("");
    setActionError("");
  };

  // Runs one workflow action, then refreshes the list and the open pop-up
  const run = async (action, successMessage) => {
    setBusy(true);
    setActionError("");
    try {
      const updated = await action();
      setClaim({ ...updated, client_name: claim.client_name });
      toast.success(successMessage);
      reload();
    } catch (err) {
      setActionError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const approve = () => {
    const amount = Number(approvedAmount);
    if (!amount || amount <= 0) return setActionError("Enter the amount to approve.");
    if (amount > claim.amount) return setActionError("Approved amount cannot exceed the claimed amount.");
    if (amount < claim.amount && !remarks.trim()) return setActionError("Please explain why the claim is partially approved.");
    run(() => decideClaim(claim.id, { status: "APPROVED", approvedAmount: amount, remarks }), `Claim #${claim.id} approved`);
  };

  const reject = () => {
    if (!remarks.trim()) return setActionError("Please give a reason for rejecting the claim.");
    run(() => decideClaim(claim.id, { status: "REJECTED", remarks }), `Claim #${claim.id} rejected`);
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const tabs = VIEWS.map((v) => ({ id: v.id, label: v.label, count: data.filter(v.match).length }));
  const rows = data.filter(VIEWS.find((v) => v.id === view).match);
  const columns = [
    { key: "id", label: "#", render: (r) => <strong>#{r.id}</strong>, sortValue: (r) => r.id },
    { key: "client_name", label: "Client" },
    { key: "policy_name", label: "Policy" },
    { key: "amount", label: "Claimed", render: (r) => formatCurrency(r.amount) },
    { key: "documents", label: "Docs", render: (r) => r.documents.length, sortValue: (r) => r.documents.length, csv: (r) => r.documents.length },
    { key: "created_at", label: "Filed", render: (r) => formatDate(r.created_at) },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      label: "",
      render: (r) => (
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => open(r)}>
          {["PENDING", "UNDER_REVIEW", "APPROVED"].includes(r.status) ? "Review" : "View"}
        </button>
      ),
    },
  ];

  return (
    <>
      <PageHeader title="Claims desk" subtitle="Review, approve (fully or partially), reject and settle claims" />
      <Tabs tabs={tabs} active={view} onChange={setView} />
      <div className="card">
        <DataTable
          columns={columns}
          rows={rows}
          emptyText="No claims in this list."
          searchKeys={[(r) => r.client_name, (r) => r.policy_name, (r) => `#${r.id}`]}
          exportName="claims"
        />
      </div>

      {claim && (
        <Modal title={`Claim #${claim.id}`} onClose={() => !busy && setClaim(null)}>
          <ClaimTimeline claim={claim} />
          <dl className="details">
            <dt>Client</dt><dd><Link to={`/admin/clients/${claim.user_id}`}>{claim.client_name}</Link></dd>
            <dt>Policy</dt><dd>{claim.policy_name} · {claim.policy_number}</dd>
            <dt>Claimed</dt><dd>{formatCurrency(claim.amount)}</dd>
            {claim.approved_amount && (<><dt>Approved</dt><dd>{formatCurrency(claim.approved_amount)}</dd></>)}
            <dt>Incident date</dt><dd>{formatDate(claim.incident_date)}</dd>
            <dt>Status</dt><dd><StatusBadge status={claim.status} /></dd>
          </dl>
          <p className="description">{claim.description}</p>

          <h3 className="small-heading">Documents ({claim.documents.length})</h3>
          {claim.documents.length === 0 ? (
            <p className="muted small">No documents uploaded.</p>
          ) : (
            <ul className="doc-list">
              {claim.documents.map((doc) => (
                <li key={doc.id}>
                  <Icon name="paperclip" size={14} /> {doc.filename} <small className="muted">{formatFileSize(doc.size_bytes)}</small>
                  <button type="button" className="text-link" onClick={() => openClaimDocument(doc).catch((e) => toast.error(getErrorMessage(e)))}>Open</button>
                </li>
              ))}
            </ul>
          )}

          <Alert>{actionError}</Alert>
          {claim.status === "PENDING" && (
            <button type="button" className="btn btn-ghost btn-block" disabled={busy}
              onClick={() => run(() => startReview(claim.id), "Claim moved to review")}>
              <Icon name="eye" size={16} /> Start review
            </button>
          )}
          {["PENDING", "UNDER_REVIEW"].includes(claim.status) && (
            <div className="decision-box">
              <FormField label="Amount to approve (₹)" id="approved" type="number" min="1" max={claim.amount}
                value={approvedAmount} onChange={(e) => setApprovedAmount(e.target.value)} />
              {Number(approvedAmount) > 0 && Number(approvedAmount) < claim.amount && (
                <p className="hint">Partial approval: {formatCurrency(claim.amount - Number(approvedAmount))} will be deducted.</p>
              )}
              <FormField label="Remarks (required for rejection or partial approval)" id="remarks" as="textarea" rows="2"
                value={remarks} onChange={(e) => setRemarks(e.target.value)} />
              <div className="grid-2">
                <button type="button" className="btn btn-danger" disabled={busy} onClick={reject}>Reject</button>
                <button type="button" className="btn btn-primary" disabled={busy} onClick={approve}>Approve</button>
              </div>
            </div>
          )}
          {claim.status === "APPROVED" && (
            <button type="button" className="btn btn-accent btn-block" disabled={busy}
              onClick={() => run(() => settleClaim(claim.id), `Claim #${claim.id} marked as settled`)}>
              <Icon name="wallet" size={16} /> Mark as settled (pay {formatCurrency(claim.approved_amount)})
            </button>
          )}
          {claim.admin_remarks && !["PENDING", "UNDER_REVIEW"].includes(claim.status) && (
            <p className="muted small">Remarks: {claim.admin_remarks}</p>
          )}
        </Modal>
      )}
    </>
  );
}
