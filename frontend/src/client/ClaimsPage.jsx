import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { getMyClaims, openClaimDocument, submitClaim, uploadClaimDocuments } from "../services/claimService";
import { getMyPurchases } from "../services/purchaseService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import ClaimTimeline from "../components/ClaimTimeline";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatCurrency, formatDate, formatFileSize, today } from "../utils/format";

const MAX_FILES = 5;
const MAX_MB = 5;
const ACCEPT = ".pdf,.jpg,.jpeg,.png";
const EMPTY_FORM = { purchase_id: "", amount: "", incident_date: "", description: "" };
const STATUS_OPTIONS = ["PENDING", "UNDER_REVIEW", "APPROVED", "REJECTED", "SETTLED"].map((s) => ({
  value: s, label: s.replace("_", " ").toLowerCase(),
}));

const loadClaimsPage = async () => {
  const [claims, purchases] = await Promise.all([getMyClaims(), getMyPurchases()]);
  return { claims, activePolicies: purchases.filter((p) => p.status === "ACTIVE") };
};

function checkFiles(files) {
  if (files.length > MAX_FILES) return `You can attach up to ${MAX_FILES} files.`;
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
        <span>Click to attach bills, reports or photos</span>
        <small className="muted">PDF, JPG or PNG · up to {MAX_FILES} files · {MAX_MB} MB each</small>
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

export default function ClientClaims() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(useCallback(loadClaimsPage, []));
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [files, setFiles] = useState([]);
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [viewing, setViewing] = useState(null);
  const [moreFiles, setMoreFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [params, setParams] = useSearchParams();

  // Opened from Policy Help's "File claim" button: /client/claims?purchase_id=12&description=...
  // Pre-fill the new-claim form once, then clear the link so a page refresh does not reopen it.
  useEffect(() => {
    if (!data || !params.has("purchase_id")) return;
    const purchaseId = params.get("purchase_id");
    const isActive = data.activePolicies.some((p) => String(p.id) === purchaseId);
    setForm({ ...EMPTY_FORM, purchase_id: isActive ? purchaseId : "", description: params.get("description") || "" });
    setShowForm(data.activePolicies.length > 0);
    setParams({}, { replace: true });
  }, [data, params, setParams]);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    const problem = form.description.trim().length < 10 ? "Please describe the incident (at least 10 characters)." : checkFiles(files);
    if (problem) return setFormError(problem);
    setFormError("");
    setSubmitting(true);
    try {
      const claim = await submitClaim({ ...form, purchase_id: Number(form.purchase_id), amount: Number(form.amount) });
      if (files.length) await uploadClaimDocuments(claim.id, files);
      toast.success(`Claim #${claim.id} submitted${files.length ? ` with ${files.length} document(s)` : ""}`);
      setShowForm(false);
      setForm(EMPTY_FORM);
      setFiles([]);
      reload();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const uploadMore = async () => {
    const problem = checkFiles([...viewing.documents, ...moreFiles]);
    if (problem) return toast.error(problem);
    setUploading(true);
    try {
      const updated = await uploadClaimDocuments(viewing.id, moreFiles);
      setViewing(updated);
      setMoreFiles([]);
      toast.success("Documents uploaded");
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const openDoc = (doc) => openClaimDocument(doc).catch((err) => toast.error(getErrorMessage(err)));

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const selected = data.activePolicies.find((p) => p.id === Number(form.purchase_id));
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
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setViewing(r); setMoreFiles([]); }}>
          <Icon name="eye" size={14} /> Track
        </button>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="My Claims"
        subtitle="Submit a claim, attach documents and track its progress"
        action={
          <button type="button" className="btn btn-primary" onClick={() => setShowForm(true)} disabled={data.activePolicies.length === 0}>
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

      {showForm && (
        <Modal title="Submit a claim" onClose={() => !submitting && setShowForm(false)}>
          <form onSubmit={handleSubmit}>
            <Alert>{formError}</Alert>
            <FormField label="Policy" id="purchase_id" name="purchase_id" as="select" required value={form.purchase_id} onChange={handleChange}>
              <option value="">Select a policy</option>
              {data.activePolicies.map((p) => (
                <option key={p.id} value={p.id}>{p.policy_name} · {p.policy_number}</option>
              ))}
            </FormField>
            {selected && <p className="muted small">Maximum claim: {formatCurrency(selected.coverage_amount)} · covered since {formatDate(selected.start_date)}</p>}
            <div className="grid-2">
              <FormField label="Claim amount (₹)" id="amount" name="amount" type="number" min="1" required value={form.amount} onChange={handleChange} />
              <FormField label="Incident date" id="incident_date" name="incident_date" type="date" min={selected?.start_date}
                max={today()} required value={form.incident_date} onChange={handleChange} />
            </div>
            <FormField label="What happened?" id="description" name="description" as="textarea" rows="4" required
              value={form.description} onChange={handleChange} />
            <FilePicker files={files} onChange={setFiles} />
            <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit claim"}
            </button>
          </form>
        </Modal>
      )}

      {viewing && (
        <Modal title={`Claim #${viewing.id}`} onClose={() => setViewing(null)}>
          <ClaimTimeline claim={viewing} />
          <dl className="details">
            <dt>Policy</dt><dd>{viewing.policy_name}</dd>
            <dt>Claimed</dt><dd>{formatCurrency(viewing.amount)}</dd>
            {viewing.approved_amount && (<><dt>Approved</dt><dd>{formatCurrency(viewing.approved_amount)}</dd></>)}
            <dt>Incident date</dt><dd>{formatDate(viewing.incident_date)}</dd>
            {viewing.admin_remarks && (<><dt>Remarks</dt><dd>{viewing.admin_remarks}</dd></>)}
          </dl>
          <p className="description">{viewing.description}</p>
          <h3 className="small-heading">Documents ({viewing.documents.length})</h3>
          {viewing.documents.length === 0 ? (
            <p className="muted small">No documents attached.</p>
          ) : (
            <ul className="doc-list">
              {viewing.documents.map((doc) => (
                <li key={doc.id}>
                  <Icon name="paperclip" size={14} /> {doc.filename} <small className="muted">{formatFileSize(doc.size_bytes)}</small>
                  <button type="button" className="text-link" onClick={() => openDoc(doc)}>Open</button>
                </li>
              ))}
            </ul>
          )}
          {["PENDING", "UNDER_REVIEW"].includes(viewing.status) && viewing.documents.length < MAX_FILES && (
            <>
              <FilePicker files={moreFiles} onChange={setMoreFiles} />
              {moreFiles.length > 0 && (
                <button type="button" className="btn btn-primary btn-block" disabled={uploading} onClick={uploadMore}>
                  {uploading ? "Uploading..." : `Upload ${moreFiles.length} file(s)`}
                </button>
              )}
            </>
          )}
        </Modal>
      )}
    </>
  );
}
