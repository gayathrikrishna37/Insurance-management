import { useCallback, useState } from "react";
import useFetch from "../hooks/useFetch";
import useElapsedSeconds from "../hooks/useElapsedSeconds";
import useToast from "../hooks/useToast";
import { getVerification, openKycDocument, uploadKycDocuments } from "../services/purchaseService";
import { getErrorMessage } from "../services/api";
import KycResult from "../components/KycResult";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatFileSize } from "../utils/format";

const MAX_MB = 5;
const ACCEPT = ".pdf,.jpg,.jpeg,.png";
const CAN_UPLOAD = ["PENDING_VERIFICATION", "KYC_REJECTED"];

/*
  KYC step for one purchase: pick the required documents, upload them, show the AI check result.
  Used by the buy wizard and by My Policies (upload later / try again after a rejection).
    purchaseId   the purchase to verify
    onDecision   (verification) => void, called after every check (APPROVED, REJECTED or MANUAL_REVIEW)
*/
export default function KycUpload({ purchaseId, onDecision }) {
  const { data: verification, loading, error, reload } = useFetch(
    useCallback(() => getVerification(purchaseId), [purchaseId]),
  );
  const [result, setResult] = useState(null); // latest answer from an upload (newer than `verification`)
  const [files, setFiles] = useState({});
  const [busy, setBusy] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const seconds = useElapsedSeconds(busy);
  const toast = useToast();

  if (loading) return <Loader />;
  if (error) return <Alert>{error}<button type="button" className="text-link" onClick={reload}> Try again</button></Alert>;

  const current = result || verification;
  const canUpload = CAN_UPLOAD.includes(current.purchase_status);

  const pick = (slot, file) => {
    if (file && file.size > MAX_MB * 1024 * 1024) return setUploadError(`${file.name} is larger than ${MAX_MB} MB.`);
    setUploadError("");
    setFiles({ ...files, [slot]: file });
  };

  const submit = async () => {
    const missing = current.required_documents.filter((d) => !files[d.slot]);
    if (missing.length) return setUploadError(`Please choose: ${missing.map((d) => d.label).join("; ")}.`);
    setBusy(true);
    setUploadError("");
    try {
      const checked = await uploadKycDocuments(purchaseId, files);
      setResult(checked);
      setFiles({});
      onDecision?.(checked);
    } catch (err) {
      setUploadError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="kyc-upload">
      <KycResult verification={current} onOpenDocument={(doc) => openKycDocument(doc).catch((e) => toast.error(getErrorMessage(e)))} />

      {canUpload && (
        <>
          <p className="muted small">
            {current.decision === "REJECTED" ? "Please upload new documents that fix the problem above." :
              "To issue your policy we need to confirm your identity. Upload a clear photo or PDF of:"}
          </p>
          {current.required_documents.map((doc) => (
            <label key={doc.slot} className="kyc-slot">
              <Icon name={files[doc.slot] ? "check" : "upload"} size={20} />
              <span>
                <strong>{doc.label}</strong>
                <small className="muted">
                  {files[doc.slot] ? `${files[doc.slot].name} · ${formatFileSize(files[doc.slot].size)}` :
                    `PDF, JPG or PNG · up to ${MAX_MB} MB`}
                </small>
              </span>
              <span className="btn btn-ghost btn-sm">{files[doc.slot] ? "Change" : "Choose file"}</span>
              <input type="file" accept={ACCEPT} hidden disabled={busy}
                onChange={(e) => { pick(doc.slot, e.target.files[0]); e.target.value = ""; }} />
            </label>
          ))}
          <p className="hint">
            <Icon name="lock" size={14} /> Your documents are stored privately. Only the last 4 digits of an Aadhaar
            number are saved.
          </p>
          <Alert>{uploadError}</Alert>
          <button type="button" className="btn btn-primary btn-block" disabled={busy} onClick={submit}>
            {busy ? `Checking your documents… ${seconds}s (usually 5–15 s)` :
              <><Icon name="shield" size={16} /> Verify documents</>}
          </button>
        </>
      )}
    </div>
  );
}
