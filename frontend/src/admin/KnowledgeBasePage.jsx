// Knowledge Base: the admin uploads the documents (PDF/DOCX) that the "Policy Help" assistant reads.
// Each upload is split into chunks and indexed; a new version with the same title + plan replaces the old one.
import { useCallback, useRef, useState } from "react";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import {
  deleteKnowledgeDocument, getKnowledgeDocuments, isAssistantOffline, reindexKnowledge, uploadKnowledgeDocument,
} from "../services/assistantService";
import { getPolicies } from "../services/policyService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import Icon from "../components/Icon";
import { formatDateTime } from "../utils/format";

const MAX_MB = 15;
const DOC_TYPE_LABELS = {
  policy_wording: "Policy wording", terms: "Terms & conditions", claim_guidelines: "Claim guidelines",
  faq: "FAQ", underwriting: "Underwriting",
};
const DOC_TYPES = Object.keys(DOC_TYPE_LABELS);
const STATUS_TONES = { READY: "green", PROCESSING: "amber", FAILED: "red" };
const EMPTY_FORM = { title: "", planId: "", docType: "policy_wording", version: "1.0" };
const OFFLINE_MESSAGE = "The assistant is offline (Ollama, Azure or pgvector not available). Documents cannot be managed right now.";

// "Notes" column: the error of a failed document, or how many pages were skipped (hover to read them)
function notesCell(doc) {
  if (doc.error) return <span className="text-red small">{doc.error}</span>;
  if (doc.warnings.length === 0) return "—";
  return <span className="small" title={doc.warnings.join("\n")}>{doc.warnings.length} warning(s)</span>;
}

const loadPage = async () => {
  const [documents, plans] = await Promise.all([getKnowledgeDocuments(), getPolicies()]);
  return { documents, plans };
};

function UploadForm({ plans, onUploaded }) {
  const toast = useToast();
  const fileInput = useRef(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [file, setFile] = useState(null);
  const [formError, setFormError] = useState("");
  const [uploading, setUploading] = useState(false);
  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const pickFile = (picked) => {
    setFile(picked);
    if (picked && !form.title) setForm((f) => ({ ...f, title: picked.name.replace(/\.(pdf|docx)$/i, "").replaceAll("_", " ") }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    let problem = "";
    if (!file) problem = "Choose a PDF or DOCX file.";
    else if (!/\.(pdf|docx)$/i.test(file.name)) problem = "Only PDF and DOCX files are allowed.";
    else if (file.size > MAX_MB * 1024 * 1024) problem = `The file is larger than ${MAX_MB} MB.`;
    else if (form.title.trim().length < 3) problem = "Give the document a title (at least 3 characters).";
    if (problem) return setFormError(problem);
    setFormError("");
    setUploading(true);
    try {
      const doc = await uploadKnowledgeDocument({ file, ...form, title: form.title.trim() });
      if (doc.status === "READY") toast.success(`"${doc.title}" indexed: ${doc.chunk_count} chunks`);
      else toast.error(`"${doc.title}" failed: ${doc.error}`);
      setForm(EMPTY_FORM);
      setFile(null);
      fileInput.current.value = "";
      onUploaded();
    } catch (err) {
      setFormError(isAssistantOffline(err) ? OFFLINE_MESSAGE : getErrorMessage(err));
      onUploaded(); // a FAILED document may have been saved
    } finally {
      setUploading(false);
    }
  };

  return (
    <form className="card" onSubmit={handleSubmit}>
      <div className="card-head"><h2>Upload a document</h2></div>
      <Alert>{formError}</Alert>
      <div className="field">
        <label htmlFor="kb-file">File (PDF or DOCX with text, up to {MAX_MB} MB)</label>
        <input id="kb-file" ref={fileInput} type="file" accept=".pdf,.docx" disabled={uploading}
          onChange={(e) => pickFile(e.target.files[0] || null)} />
      </div>
      <div className="grid-2">
        <FormField label="Title" id="title" name="title" required value={form.title} onChange={handleChange} disabled={uploading} />
        <FormField label="Applies to" id="planId" name="planId" as="select" value={form.planId} onChange={handleChange} disabled={uploading}>
          <option value="">All plans</option>
          {plans.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </FormField>
        <FormField label="Document type" id="docType" name="docType" as="select" value={form.docType} onChange={handleChange} disabled={uploading}>
          {DOC_TYPES.map((t) => <option key={t} value={t}>{DOC_TYPE_LABELS[t]}</option>)}
        </FormField>
        <FormField label="Version" id="version" name="version" required maxLength={20} value={form.version} onChange={handleChange} disabled={uploading} />
      </div>
      <p className="muted small">Uploading a new version with the same title and plan automatically retires the older version.</p>
      <button type="submit" className="btn btn-primary" disabled={uploading}>
        {uploading ? <><span className="spinner" /> Processing (extract, chunk, embed)...</> : <><Icon name="upload" size={16} /> Upload and index</>}
      </button>
    </form>
  );
}

export default function KnowledgeBasePage() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(useCallback(loadPage, []));
  const [deleting, setDeleting] = useState(null);
  const [busy, setBusy] = useState(false);

  const runReindex = async () => {
    setBusy(true);
    try {
      const result = await reindexKnowledge();
      toast.success(`Reindexed ${result.documents} documents (${result.chunks} chunks, ${result.failed} failed)`);
      reload();
    } catch (err) {
      toast.error(isAssistantOffline(err) ? OFFLINE_MESSAGE : getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirmDelete = async () => {
    setBusy(true);
    try {
      await deleteKnowledgeDocument(deleting.id);
      toast.success(`"${deleting.title}" deleted`);
      setDeleting(null);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Loader />;
  if (error) return (
    <>
      <PageHeader title="Knowledge Base" subtitle="Documents the Policy Help assistant reads" />
      <Alert>{error}</Alert> {/* the backend's 503 message already says what is offline */}
    </>
  );

  const columns = [
    {
      key: "title", label: "Document",
      render: (r) => (
        <><strong>{r.title}</strong><br />
          <span className="muted small" title={`Uploaded ${formatDateTime(r.created_at)}`}>{r.original_filename}</span></>
      ),
      csv: (r) => `${r.title} (${r.original_filename}, uploaded ${r.created_at})`,
    },
    { key: "plan_name", label: "Applies to", render: (r) => r.plan_name || "All plans", sortValue: (r) => r.plan_name || "", csv: (r) => r.plan_name || "All plans" },
    { key: "doc_type", label: "Type", render: (r) => DOC_TYPE_LABELS[r.doc_type] || r.doc_type },
    { key: "version", label: "Ver." },
    {
      key: "status", label: "Status",
      render: (r) => (
        <div className="badge-stack">
          <StatusBadge status={r.status} tone={STATUS_TONES[r.status]} />
          {!r.is_active && <StatusBadge status="OLD" label="old version" tone="gray" />}
        </div>
      ),
      csv: (r) => `${r.status}${r.is_active ? "" : " (old version)"}`,
    },
    {
      key: "chunk_count", label: "Size", render: (r) => <span className="small">{r.pages} p · {r.chunk_count} chunks</span>,
      csv: (r) => `${r.pages} pages, ${r.chunk_count} chunks`,
    },
    {
      key: "warnings", label: "Notes",
      render: notesCell,
      csv: (r) => r.error || r.warnings.join(" | "),
      sortable: false,
    },
    {
      key: "action", label: "",
      render: (r) => (
        <button type="button" className="btn btn-danger btn-sm" onClick={() => setDeleting(r)}
          aria-label={`Delete ${r.title}`} title="Delete">
          <Icon name="x" size={14} />
        </button>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Knowledge Base"
        subtitle="Policy wordings, terms, claim guidelines and FAQs that the Policy Help assistant reads"
        action={
          <button type="button" className="btn btn-ghost" disabled={busy} onClick={runReindex}>
            <Icon name="refresh" size={16} /> {busy && !deleting ? "Reindexing..." : "Reindex all"}
          </button>
        }
      />
      <UploadForm plans={data.plans} onUploaded={reload} />
      <div className="card">
        <DataTable
          columns={columns}
          rows={data.documents}
          emptyText="No documents yet. Upload one above, or run scripts/load_sample_docs.py."
          searchKeys={[(r) => r.title, (r) => r.original_filename, (r) => r.plan_name]}
          filters={[
            { key: "status", label: "Status", options: Object.keys(STATUS_TONES).map((s) => ({ value: s, label: s.toLowerCase() })) },
            { key: "doc_type", label: "Type", options: DOC_TYPES.map((t) => ({ value: t, label: DOC_TYPE_LABELS[t] })) },
          ]}
          exportName="knowledge-documents"
        />
      </div>

      {deleting && (
        <Modal title="Delete document?" onClose={() => !busy && setDeleting(null)}>
          <p>
            <strong>{deleting.title}</strong> (v{deleting.version}) and its {deleting.chunk_count} chunks will be removed.
            The assistant will no longer use it.
          </p>
          <div className="card-actions">
            <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => setDeleting(null)}>Cancel</button>
            <button type="button" className="btn btn-danger" disabled={busy} onClick={confirmDelete}>{busy ? "Deleting..." : "Delete"}</button>
          </div>
        </Modal>
      )}
    </>
  );
}
