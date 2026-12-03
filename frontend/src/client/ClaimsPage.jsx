import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import useElapsedSeconds from "../hooks/useElapsedSeconds";
import { assessClaim, getClaimTypes, getMyClaims, openClaimDocument, uploadClaimDocuments } from "../services/claimService";
import { getMyPurchases } from "../services/purchaseService";
import { getMyProfile } from "../services/userService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import ClaimTimeline from "../components/ClaimTimeline";
import ClaimAssessment from "../components/ClaimAssessment";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import ClaimForm from "./ClaimForm";
import { formatCurrency, formatDate, formatFileSize } from "../utils/format";

const MAX_FILES = 8; // same limit as the server
const MAX_MB = 5;
const ACCEPT = ".pdf,.jpg,.jpeg,.png";
const STATUS_OPTIONS = ["PENDING", "UNDER_REVIEW", "APPROVED", "REJECTED", "SETTLED"].map((s) => ({
  value: s, label: s.replace("_", " ").toLowerCase(),
}));

const loadClaimsPage = async () => {
  const [claims, purchases, types, profile] = await Promise.all([
    getMyClaims(), getMyPurchases(), getClaimTypes(), getMyProfile(),
  ]);
  return { claims, types, profile, activePolicies: purchases.filter((p) => p.status === "ACTIVE") };
};

function checkFiles(files) {
  if (files.length > MAX_FILES) return `A claim can have up to ${MAX_FILES} files.`;
  const big = files.find((f) => f.size > MAX_MB * 1024 * 1024);
  return big ? `${big.name} is larger than ${MAX_MB} MB.` : "";
}

// Picks files and lists them with a remove (×) button
function FilePicker({ files, onChange }) {
  const input = useRef(null);
  return (
    <div className="file-picker">
      <button type="button" className="dropzone" onClick={() => input.current.click()}>
        <Icon name="upload" size={22} />
        <span>Click to attach more documents</span>
        <small className="muted">PDF, JPG or PNG · {MAX_MB} MB each</small>
      </button>
      <input ref={input} type="file" multiple accept={ACCEPT} hidden
        onChange={(e) => {
          onChange([...files, ...Array.from(e.target.files)]);
          e.target.value = "";
        }} />
      {files.length > 0 && (
        <ul className="file-list">
          {files.map((f, i) => (
            <li key={`${f.name}-${i}`}>
              <Icon name="paperclip" size={14} /> {f.name} <small className="muted">{formatFileSize(f.size)}</small>
              <button type="button" className="btn-icon" aria-label={`Remove ${f.name}`}
                onClick={() => onChange(files.filter((_, j) => j !== i))}>&times;</button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

// The "Track" pop-up: progress, details, the AI result, and (while open) more documents / running the check
function ClaimDetails({ claim, types, onChanged }) {
  const toast = useToast();
  const [moreFiles, setMoreFiles] = useState([]);
  const [kind, setKind] = useState("other");
  const [busy, setBusy] = useState(""); // "", "uploading", "checking"
  const seconds = useElapsedSeconds(busy === "checking");
  const openDoc = (doc) => openClaimDocument(doc).catch((err) => toast.error(getErrorMessage(err)));
  const typeLabel = Object.values(types.by_category).flat().find((t) => t.key === claim.claim_type)?.label;

  const act = async (name, action, message) => {
    setBusy(name);
    try {
      const updated = await action();
      onChanged(updated);
      if (message) toast.success(message);
      return true;
    } catch (err) {
      toast.error(getErrorMessage(err));
      return false;
    } finally {
      setBusy("");
    }
  };

  const upload = () => {
    const problem = checkFiles([...claim.documents, ...moreFiles]);
    if (problem) return toast.error(problem);
    act("uploading", () => uploadClaimDocuments(claim.id, moreFiles, kind), "Documents uploaded")
      .then((ok) => ok && setMoreFiles([]));
  };

  const canAddFiles = ["PENDING", "UNDER_REVIEW"].includes(claim.status) && claim.documents.length < MAX_FILES;
  return (
    <>
      <ClaimTimeline claim={claim} />
      <dl className="details">
        <dt>Policy</dt><dd>{claim.policy_name}</dd>
        {typeLabel && (<><dt>Claim for</dt><dd>{typeLabel}</dd></>)}
        {claim.affected_relation && claim.affected_relation !== "Self" && (
          <><dt>Person</dt><dd>{claim.affected_name} ({claim.affected_relation})</dd></>
        )}
        <dt>Claimed</dt><dd>{formatCurrency(claim.amount)}</dd>
        {claim.approved_amount && (<><dt>Approved</dt><dd>{formatCurrency(claim.approved_amount)}</dd></>)}
        <dt>Incident date</dt><dd>{formatDate(claim.incident_date)}</dd>
        {claim.place && (<><dt>Place</dt><dd>{claim.place}</dd></>)}
        {claim.admin_remarks && !claim.assessment && (<><dt>Remarks</dt><dd>{claim.admin_remarks}</dd></>)}
      </dl>
      <p className="description">{claim.description}</p>

      {claim.assessment ? (
        <ClaimAssessment claim={claim} onOpenDocument={openDoc} />
      ) : (
        <>
          <h3 className="small-heading">Documents ({claim.documents.length})</h3>
          {claim.documents.length === 0 ? <p className="muted small">No documents attached.</p> : (
            <ul className="doc-list">
              {claim.documents.map((doc) => (
                <li key={doc.id}>
                  <Icon name="paperclip" size={14} /> {doc.filename} <small className="muted">{formatFileSize(doc.size_bytes)}</small>
                  <button type="button" className="text-link" onClick={() => openDoc(doc)}>Open</button>
                </li>
              ))}
            </ul>
          )}
        </>
      )}

      {canAddFiles && (
        <>
          <FormField label="Add documents to the box" id="kind" as="select" value={kind} onChange={(e) => setKind(e.target.value)}>
            {types.document_kinds.map((k) => <option key={k.key} value={k.key}>{k.label}</option>)}
          </FormField>
          <FilePicker files={moreFiles} onChange={setMoreFiles} />
          {moreFiles.length > 0 && (
            <button type="button" className="btn btn-ghost btn-block" disabled={Boolean(busy)} onClick={upload}>
              {busy === "uploading" ? "Uploading..." : `Upload ${moreFiles.length} file(s)`}
            </button>
          )}
        </>
      )}
      {claim.status === "PENDING" && !claim.assessment && (
        <button type="button" className="btn btn-primary btn-block" disabled={Boolean(busy)}
          onClick={() => act("checking", () => assessClaim(claim.id))}>
          {busy === "checking" ? `Checking your claim… ${seconds}s (usually 10–20 s)` :
            <><Icon name="shield" size={16} /> Submit for the automatic check</>}
        </button>
      )}
    </>
  );
}

export default function ClientClaims() {
  const { data, loading, error, reload } = useFetch(useCallback(loadClaimsPage, []));
  const [formFor, setFormFor] = useState(null); // null = closed, {} = blank form, or {purchase_id, description}
  const [viewing, setViewing] = useState(null);
  const [params, setParams] = useSearchParams();

  // Opened from Policy Help's "File claim" button: /client/claims?purchase_id=12&description=...
  // Pre-fill the new-claim form once, then clear the link so a page refresh does not reopen it.
  useEffect(() => {
    if (!data || !params.has("purchase_id")) return;
    const purchaseId = params.get("purchase_id");
    const isActive = data.activePolicies.some((p) => String(p.id) === purchaseId);
    if (data.activePolicies.length > 0) {
      setFormFor({ purchase_id: isActive ? purchaseId : "", description: params.get("description") || "" });
    }
    setParams({}, { replace: true });
  }, [data, params, setParams]);

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const closeForm = (changed) => {
    setFormFor(null);
    if (changed) reload();
  };

  const columns = [
    { key: "id", label: "Claim #", render: (r) => <strong>#{r.id}</strong> },
    { key: "policy_name", label: "Policy" },
    { key: "amount", label: "Claimed", render: (r) => formatCurrency(r.amount) },
    { key: "approved_amount", label: "Approved", render: (r) => (r.approved_amount ? formatCurrency(r.approved_amount) : "—") },
    { key: "created_at", label: "Submitted", render: (r) => formatDate(r.created_at) },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      label: "",
      render: (r) => (
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => setViewing(r)}>
          <Icon name="eye" size={14} /> Track
        </button>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="My Claims"
        subtitle="Submit a claim with your documents — simple claims are decided automatically in seconds"
        action={
          <button type="button" className="btn btn-primary" onClick={() => setFormFor({})} disabled={data.activePolicies.length === 0}>
            <Icon name="plus" size={16} /> New claim
          </button>
        }
      />
      {data.activePolicies.length === 0 && <Alert type="info">You need an active policy before filing a claim.</Alert>}
      <div className="card">
        <DataTable
          columns={columns}
          rows={data.claims}
          emptyText="No claims submitted yet."
          searchKeys={[(r) => r.policy_name, (r) => `#${r.id}`]}
          filters={[{ key: "status", label: "Status", options: STATUS_OPTIONS }]}
        />
      </div>

      {formFor && (
        <Modal title="Submit a claim" onClose={() => closeForm(true)}>
          <ClaimForm policies={data.activePolicies} claims={data.claims} types={data.types} profile={data.profile}
            initial={formFor} onClose={closeForm} />
        </Modal>
      )}

      {viewing && (
        <Modal title={`Claim #${viewing.id}`} onClose={() => setViewing(null)}>
          <ClaimDetails claim={viewing} types={data.types}
            onChanged={(updated) => { setViewing(updated); reload(); }} />
        </Modal>
      )}
    </>
  );
}
