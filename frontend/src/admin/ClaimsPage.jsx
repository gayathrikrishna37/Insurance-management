import { useCallback, useState } from "react";
import { Link } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { decideClaim, getAllClaims, getClaimTypes, openClaimDocument, settleClaim, startReview } from "../services/claimService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import ClaimTimeline from "../components/ClaimTimeline";
import ClaimAssessment from "../components/ClaimAssessment";
import Tabs from "../components/Tabs";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatCurrency, formatDate, formatFileSize } from "../utils/format";

// "Needs action" = sent to the team by the AI (or filed before the AI check) + approved claims waiting for payment
const VIEWS = [
  { id: "OPEN", label: "Needs action", match: (c) => ["PENDING", "UNDER_REVIEW", "APPROVED"].includes(c.status) },
  { id: "AI", label: "Decided by AI", match: (c) => c.decided_by === "AI" },
  { id: "SETTLED", label: "Settled", match: (c) => c.status === "SETTLED" },
  { id: "REJECTED", label: "Rejected", match: (c) => c.status === "REJECTED" },
  { id: "ALL", label: "All", match: () => true },
];
const OVERRIDABLE = ["APPROVED", "REJECTED"]; // a decision already made (by the AI or an admin), not yet paid

const loadDesk = async () => {
  const [claims, types] = await Promise.all([getAllClaims(), getClaimTypes()]);
  const labels = Object.fromEntries(Object.values(types.by_category).flat().map((t) => [t.key, t.label]));
  return { claims, labels };
};

function DecidedBy({ claim }) {
  if (claim.decided_by === "AI") return <StatusBadge status="AI" label="AI" tone="blue" />;
  if (claim.decided_by === "ADMIN") return <StatusBadge status="ADMIN" label="admin" tone="gray" />;
  return claim.status === "UNDER_REVIEW" && claim.assessment ? <StatusBadge status="AI" label="sent by AI" tone="amber" /> : "—";
}

// The same client's other claims (history), so the admin can spot patterns
function ClientHistory({ claims, labels }) {
  if (claims.length === 0) return <p className="muted small">No other claims from this client.</p>;
  return (
    <ul className="claim-history">
      {claims.map((c) => (
        <li key={c.id}>
          <strong>#{c.id}</strong>
          <span>{c.policy_name} · {labels[c.claim_type] || c.claim_type} · {formatDate(c.incident_date)}</span>
          <span>{formatCurrency(c.amount)}</span>
          <StatusBadge status={c.status} />
        </li>
      ))}
    </ul>
  );
}

export default function AdminClaims() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(useCallback(loadDesk, []));
  const [view, setView] = useState("OPEN");
  const [claim, setClaim] = useState(null);
  const [approvedAmount, setApprovedAmount] = useState("");
  const [remarks, setRemarks] = useState("");
  const [overriding, setOverriding] = useState(false);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  const open = (c) => {
    setClaim(c);
    setApprovedAmount(String(c.approved_amount || c.assessment?.payout || c.amount));
    setRemarks("");
    setOverriding(false);
    setActionError("");
  };

  // Runs one workflow action, then refreshes the list and the open pop-up
  const run = async (action, successMessage) => {
    setBusy(true);
    setActionError("");
    try {
      const updated = await action();
      setClaim({ ...updated, client_name: claim.client_name });
      setOverriding(false);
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

  const { claims, labels } = data;
  const tabs = VIEWS.map((v) => ({ id: v.id, label: v.label, count: claims.filter(v.match).length }));
  const rows = claims.filter(VIEWS.find((v) => v.id === view).match);
  const columns = [
    { key: "id", label: "#", render: (r) => <strong>#{r.id}</strong>, sortValue: (r) => r.id },
    { key: "client_name", label: "Client" },
    { key: "policy_name", label: "Policy" },
    { key: "claim_type", label: "Type", render: (r) => labels[r.claim_type] || r.claim_type, csv: (r) => labels[r.claim_type] || r.claim_type },
    { key: "amount", label: "Claimed", render: (r) => formatCurrency(r.amount) },
    { key: "created_at", label: "Filed", render: (r) => formatDate(r.created_at) },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    { key: "decided_by", label: "Decided by", render: (r) => <DecidedBy claim={r} />, csv: (r) => r.decided_by || "" },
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

  const showDecisionBox = claim && (["PENDING", "UNDER_REVIEW"].includes(claim.status) || overriding);
  const history = claim ? claims.filter((c) => c.user_id === claim.user_id && c.id !== claim.id) : [];

  return (
    <>
      <PageHeader title="Claims desk"
        subtitle="The AI decides simple claims; unclear ones come here. You can change any decision until the claim is settled." />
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
            {claim.claimant_name && (
              <><dt>Filed by</dt><dd>{claim.claimant_name}{claim.claimant_phone ? ` · ${claim.claimant_phone}` : ""}</dd></>
            )}
            {claim.claimant_address && (<><dt>Address</dt><dd>{claim.claimant_address}</dd></>)}
            <dt>Policy</dt><dd>{claim.policy_name} · {claim.policy_number}</dd>
            <dt>Claim for</dt><dd>{labels[claim.claim_type] || claim.claim_type}</dd>
            {claim.affected_name && (<><dt>Person</dt><dd>{claim.affected_name} ({claim.affected_relation})</dd></>)}
            <dt>Claimed</dt><dd>{formatCurrency(claim.amount)}</dd>
            {claim.approved_amount && (<><dt>Approved</dt><dd>{formatCurrency(claim.approved_amount)}</dd></>)}
            <dt>Incident</dt><dd>{formatDate(claim.incident_date)}{claim.place ? ` · ${claim.place}` : ""}</dd>
            <dt>Status</dt><dd><StatusBadge status={claim.status} /> <DecidedBy claim={claim} /></dd>
          </dl>
          <p className="description">{claim.description}</p>

          {claim.assessment ? (
            <>
              <h3 className="small-heading">Automatic assessment</h3>
              <ClaimAssessment claim={claim} showReadFields
                onOpenDocument={(doc) => openClaimDocument(doc).catch((e) => toast.error(getErrorMessage(e)))} />
            </>
          ) : (
            <>
              <h3 className="small-heading">Documents ({claim.documents.length})</h3>
              {claim.status === "PENDING" && <p className="muted small">The client has not submitted this claim for the automatic check yet.</p>}
              {claim.documents.length === 0 ? <p className="muted small">No documents uploaded.</p> : (
                <ul className="doc-list">
                  {claim.documents.map((doc) => (
                    <li key={doc.id}>
                      <Icon name="paperclip" size={14} /> {doc.filename} <small className="muted">{formatFileSize(doc.size_bytes)}</small>
                      <button type="button" className="text-link" onClick={() => openClaimDocument(doc).catch((e) => toast.error(getErrorMessage(e)))}>Open</button>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}

          <h3 className="small-heading">Client's other claims ({history.length})</h3>
          <ClientHistory claims={history} labels={labels} />

          <Alert>{actionError}</Alert>
          {claim.status === "PENDING" && (
            <button type="button" className="btn btn-ghost btn-block" disabled={busy}
              onClick={() => run(() => startReview(claim.id), "Claim moved to review")}>
              <Icon name="eye" size={16} /> Start review
            </button>
          )}
          {OVERRIDABLE.includes(claim.status) && !overriding && (
            <button type="button" className="btn btn-ghost btn-block" disabled={busy} onClick={() => setOverriding(true)}>
              <Icon name="gavel" size={16} /> Change this decision
            </button>
          )}
          {showDecisionBox && (
            <div className="decision-box">
              {overriding && (
                <p className="hint">
                  <Icon name="alert" size={14} /> This replaces the {claim.decided_by === "AI" ? "AI's" : "earlier"} decision. The client is notified.
                </p>
              )}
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
              {overriding && (
                <button type="button" className="btn btn-ghost btn-block" disabled={busy} onClick={() => setOverriding(false)}>Cancel</button>
              )}
            </div>
          )}
          {claim.status === "APPROVED" && !overriding && (
            <button type="button" className="btn btn-accent btn-block" disabled={busy}
              onClick={() => run(() => settleClaim(claim.id), `Claim #${claim.id} marked as settled`)}>
              <Icon name="wallet" size={16} /> Mark as settled (pay {formatCurrency(claim.approved_amount)})
            </button>
          )}
          {claim.admin_remarks && !claim.assessment && !["PENDING", "UNDER_REVIEW"].includes(claim.status) && (
            <p className="muted small">Remarks: {claim.admin_remarks}</p>
          )}
        </Modal>
      )}
    </>
  );
}
