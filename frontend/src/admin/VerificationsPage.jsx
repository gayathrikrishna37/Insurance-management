import { useState } from "react";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { getVerifications, openKycDocument, overrideVerification } from "../services/purchaseService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import KycResult from "../components/KycResult";
import Tabs from "../components/Tabs";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatDate } from "../utils/format";

// KYC verification queue: the AI checks every purchase's documents automatically. Unsure cases wait here
// (MANUAL_REVIEW); an admin can also reverse any AI decision until the policy is paid for.
const CAN_OVERRIDE = ["MANUAL_REVIEW", "KYC_REJECTED", "PENDING_PAYMENT"];
const VIEWS = [
  { id: "REVIEW", label: "Needs review", match: (v) => v.purchase_status === "MANUAL_REVIEW" },
  { id: "REJECTED", label: "Rejected", match: (v) => v.decision === "REJECTED" },
  { id: "APPROVED", label: "Approved", match: (v) => v.decision === "APPROVED" },
  { id: "ALL", label: "All", match: () => true },
];

export default function VerificationsPage() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getVerifications);
  const [view, setView] = useState("REVIEW");
  const [selected, setSelected] = useState(null);
  const [remarks, setRemarks] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  const open = (v) => {
    setSelected(v);
    setRemarks("");
    setActionError("");
  };

  const decide = async (decision) => {
    if (decision === "REJECTED" && !remarks.trim()) return setActionError("Please give a reason for rejecting.");
    setBusy(true);
    setActionError("");
    try {
      setSelected(await overrideVerification(selected.purchase_id, decision, remarks.trim()));
      toast.success(`${selected.policy_number}: documents ${decision === "APPROVED" ? "approved" : "rejected"}`);
      reload();
    } catch (err) {
      setActionError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const tabs = VIEWS.map((v) => ({ id: v.id, label: v.label, count: data.filter(v.match).length }));
  const rows = data.filter(VIEWS.find((v) => v.id === view).match).map((v) => ({ ...v, id: v.purchase_id }));
  const columns = [
    { key: "policy_number", label: "Policy no." },
    { key: "client_name", label: "Client" },
    { key: "policy_name", label: "Plan" },
    { key: "decision", label: "Decision", render: (r) => <StatusBadge status={r.decision} label={r.decision.replace("_", " ").toLowerCase()} /> },
    { key: "decided_by", label: "By", render: (r) => (r.decided_by === "AI" ? "AI" : "Admin") },
    { key: "attempts", label: "Tries" },
    { key: "decided_at", label: "Checked", render: (r) => formatDate(r.decided_at) },
    { key: "purchase_status", label: "Purchase", render: (r) => <StatusBadge status={r.purchase_status} /> },
    {
      key: "action",
      label: "",
      render: (r) => (
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => open(r)}>
          {r.purchase_status === "MANUAL_REVIEW" ? "Review" : "View"}
        </button>
      ),
    },
  ];

  return (
    <>
      <PageHeader title="KYC verification"
        subtitle="Documents are checked automatically by AI — review the unsure ones and override any decision before payment" />
      <Tabs tabs={tabs} active={view} onChange={setView} />
      <div className="card">
        <DataTable
          columns={columns}
          rows={rows}
          emptyText="Nothing in this list."
          searchKeys={[(r) => r.policy_number, (r) => r.client_name, (r) => r.policy_name]}
          exportName="kyc-verifications"
        />
      </div>

      {selected && (
        <Modal title={`KYC · ${selected.policy_number}`} onClose={() => !busy && setSelected(null)}>
          <dl className="details">
            <dt>Client</dt><dd>{selected.client_name}</dd>
            <dt>Plan</dt><dd>{selected.policy_name} ({selected.category})</dd>
            <dt>Quoted age</dt><dd>{selected.insured_age}{selected.members > 1 ? ` (eldest of ${selected.members} members)` : ""}</dd>
            <dt>Purchase</dt><dd><StatusBadge status={selected.purchase_status} /></dd>
          </dl>
          <KycResult verification={selected} showReadFields
            onOpenDocument={(doc) => openKycDocument(doc).catch((e) => toast.error(getErrorMessage(e)))} />
          {selected.admin_remarks && <p className="muted small">Admin remarks: {selected.admin_remarks}</p>}

          <Alert>{actionError}</Alert>
          {CAN_OVERRIDE.includes(selected.purchase_status) ? (
            <div className="decision-box">
              <FormField label="Remarks (required to reject; shown to the client)" id="kyc-remarks" as="textarea" rows="2"
                value={remarks} onChange={(e) => setRemarks(e.target.value)} />
              <div className="grid-2">
                <button type="button" className="btn btn-danger" disabled={busy} onClick={() => decide("REJECTED")}>Reject</button>
                <button type="button" className="btn btn-primary" disabled={busy} onClick={() => decide("APPROVED")}>Approve</button>
              </div>
            </div>
          ) : (
            <p className="muted small">This policy has been paid for, so the decision can no longer be changed.</p>
          )}
        </Modal>
      )}
    </>
  );
}
