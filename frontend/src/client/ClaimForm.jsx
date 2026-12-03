import { useState } from "react";
import { assessClaim, submitClaim, uploadClaimDocuments } from "../services/claimService";
import { getErrorMessage } from "../services/api";
import useElapsedSeconds from "../hooks/useElapsedSeconds";
import ClaimAssessment from "../components/ClaimAssessment";
import FormField from "../components/FormField";
import StatusBadge from "../components/StatusBadge";
import Icon from "../components/Icon";
import Alert from "../components/Alert";
import { formatCurrency, formatDate, formatFileSize, today } from "../utils/format";

/*
  The "Submit a claim" form, shown inside a pop-up on My Claims. Five parts, then the automatic AI check:
    1. policy details   2. your personal info (pre-filled from the profile)   3. who was affected + what happened
    4. documents (one box per kind the claim type needs: bills, medical documents, accident/police report)
    5. previous claims on this policy
  Props:
    policies   the client's ACTIVE purchases      claims    the client's claims (for the history list)
    types      answer of GET /api/claims/types    profile   the client's profile (GET /api/users/me)
    initial    optional { purchase_id, description } (from Policy Help's "File claim" button)
    onClose    (changed: boolean) => void
*/

const MAX_FILES = 8; // same limit as the server
const MAX_MB = 5;
const ACCEPT = ".pdf,.jpg,.jpeg,.png";
const RELATIONS = ["Self", "Spouse", "Father", "Mother", "Son", "Daughter", "Brother", "Sister", "Other"];
const BOX_HINTS = {
  bill: "Final hospital bill, invoice or garage repair estimate showing the total amount",
  medical: "Discharge summary, doctor's report or prescription",
  report: "Police FIR or accident report",
  other: "Optional: photos or anything else that helps",
};

function emptyForm(profile, initial) {
  return {
    purchase_id: initial?.purchase_id || "", claim_type: "", amount: "", incident_date: "",
    description: initial?.description || "", place: "", affected_relation: "Self", affected_name: "",
    claimant_name: profile?.full_name || "", claimant_phone: profile?.phone || "", claimant_address: profile?.address || "",
  };
}

// One upload box for a document kind; several files may be added to it
function DocumentBox({ kind, label, required, files, onChange, disabled }) {
  return (
    <div className="claim-box">
      <label className="kyc-slot">
        <Icon name={files.length ? "check" : "upload"} size={20} />
        <span>
          <strong>{label}{required ? " *" : ""}</strong>
          <small className="muted">{BOX_HINTS[kind]} · PDF, JPG or PNG · up to {MAX_MB} MB</small>
        </span>
        <span className="btn btn-ghost btn-sm">{files.length ? "Add more" : "Choose files"}</span>
        <input type="file" multiple accept={ACCEPT} hidden disabled={disabled}
          onChange={(e) => { onChange([...files, ...Array.from(e.target.files)]); e.target.value = ""; }} />
      </label>
      {files.length > 0 && (
        <ul className="file-list">
          {files.map((f, i) => (
            <li key={`${f.name}-${i}`}>
              <Icon name="paperclip" size={14} /> {f.name} <small className="muted">{formatFileSize(f.size)}</small>
              <button type="button" className="btn-icon" aria-label={`Remove ${f.name}`} disabled={disabled}
                onClick={() => onChange(files.filter((_, j) => j !== i))}>&times;</button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function PolicyFacts({ policy, claims }) {
  const approved = claims
    .filter((c) => c.purchase_id === policy.id && ["APPROVED", "SETTLED"].includes(c.status))
    .reduce((sum, c) => sum + (c.approved_amount || 0), 0);
  return (
    <dl className="details claim-policy">
      <dt>Policy number</dt><dd>{policy.policy_number}</dd>
      <dt>Sum insured</dt><dd>{formatCurrency(policy.coverage_amount)}</dd>
      <dt>Already approved</dt><dd>{formatCurrency(approved)}</dd>
      <dt>Covered</dt><dd>{formatDate(policy.start_date)} – {formatDate(policy.end_date)}</dd>
      <dt>People covered</dt><dd>{policy.members}</dd>
    </dl>
  );
}

function ClaimHistory({ claims, typeLabel }) {
  if (claims.length === 0) return <p className="muted small">No earlier claims on this policy.</p>;
  return (
    <ul className="claim-history">
      {claims.map((c) => (
        <li key={c.id}>
          <strong>#{c.id}</strong>
          <span>{typeLabel(c.claim_type)} · {formatDate(c.incident_date)}</span>
          <span>{formatCurrency(c.amount)}</span>
          <StatusBadge status={c.status} />
        </li>
      ))}
    </ul>
  );
}

function validate(form, ctype, files) {
  if (!ctype) return "Please choose what the claim is for.";
  if (form.description.trim().length < 10) return "Please describe what happened (at least 10 characters).";
  if (ctype.about_person && form.affected_relation !== "Self" && form.affected_name.trim().length < 2) {
    return "Please enter the name of the person this happened to.";
  }
  const missing = ctype.needs.filter((kind) => files[kind].length === 0);
  if (missing.length) return "Please attach: " + missing.map((k) => BOX_HINTS[k].split(",")[0].toLowerCase()).join("; ") + ".";
  const all = Object.values(files).flat();
  if (all.length > MAX_FILES) return `You can attach up to ${MAX_FILES} files.`;
  const big = all.find((f) => f.size > MAX_MB * 1024 * 1024);
  return big ? `${big.name} is larger than ${MAX_MB} MB.` : "";
}

export default function ClaimForm({ policies, claims, types, profile, initial, onClose }) {
  const [form, setForm] = useState(() => emptyForm(profile, initial));
  const [files, setFiles] = useState({ bill: [], medical: [], report: [], other: [] });
  const [phase, setPhase] = useState(""); // "", "saving", "uploading", "checking"
  const [error, setError] = useState("");
  const [result, setResult] = useState(null); // the assessed claim
  const [savedId, setSavedId] = useState(null); // claim saved but the AI check failed
  const seconds = useElapsedSeconds(phase === "checking");
  const busy = Boolean(phase);

  const policy = policies.find((p) => p.id === Number(form.purchase_id));
  const claimTypes = policy ? types.by_category[policy.category] || [] : [];
  const ctype = claimTypes.find((t) => t.key === form.claim_type);
  const kindLabel = (key) => types.document_kinds.find((k) => k.key === key)?.label.split(" (")[0] || key;
  const allTypes = Object.values(types.by_category).flat();
  const typeLabel = (key) => allTypes.find((t) => t.key === key)?.label || key.replaceAll("_", " ");

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));
  const handleChange = (e) => set(e.target.name, e.target.value);
  const choosePolicy = (e) => setForm((f) => ({ ...f, purchase_id: e.target.value, claim_type: "" }));

  const runCheck = async (claimId) => {
    setPhase("checking");
    const assessed = await assessClaim(claimId);
    setResult(assessed);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const problem = validate(form, ctype, files);
    if (problem) return setError(problem);
    setError("");
    try {
      setPhase("saving");
      const isSelf = !ctype.about_person || form.affected_relation === "Self";
      const claim = await submitClaim({
        ...form, purchase_id: Number(form.purchase_id), amount: Number(form.amount),
        affected_relation: isSelf ? "Self" : form.affected_relation,
        affected_name: isSelf ? null : form.affected_name.trim(), place: form.place.trim() || null,
      });
      setSavedId(claim.id);
      setPhase("uploading");
      for (const [kind, list] of Object.entries(files)) {
        if (list.length) await uploadClaimDocuments(claim.id, list, kind);
      }
      await runCheck(claim.id);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setPhase("");
    }
  };

  const retryCheck = async () => {
    setError("");
    try {
      await runCheck(savedId);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setPhase("");
    }
  };

  if (result) {
    return (
      <div>
        <p className="muted small">Claim #{result.id} · {result.policy_name}</p>
        <ClaimAssessment claim={result} />
        <button type="button" className="btn btn-primary btn-block" onClick={() => onClose(true)}>Done</button>
      </div>
    );
  }

  if (savedId && !busy && error) {
    return (
      <div>
        <Alert>{error}</Alert>
        <p className="muted small">Your claim #{savedId} is saved. You can run the check again now or later from "Track".</p>
        <div className="grid-2">
          <button type="button" className="btn btn-ghost" onClick={() => onClose(true)}>Close</button>
          <button type="button" className="btn btn-primary" onClick={retryCheck}>Try the check again</button>
        </div>
      </div>
    );
  }

  const history = policy ? claims.filter((c) => c.purchase_id === policy.id) : [];
  const otherBoxes = ctype ? [...ctype.needs, "other"] : [];

  return (
    <form onSubmit={handleSubmit} className="claim-form">
      <h3 className="small-heading">1. Policy</h3>
      <FormField label="Policy" id="purchase_id" name="purchase_id" as="select" required value={form.purchase_id}
        onChange={choosePolicy} disabled={busy}>
        <option value="">Select a policy</option>
        {policies.map((p) => <option key={p.id} value={p.id}>{p.policy_name} · {p.policy_number}</option>)}
      </FormField>
      {policy && <PolicyFacts policy={policy} claims={claims} />}
      {policy && (
        <FormField label="What is the claim for?" id="claim_type" name="claim_type" as="select" required
          value={form.claim_type} onChange={handleChange} disabled={busy}>
          <option value="">Select</option>
          {claimTypes.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}
        </FormField>
      )}
      {ctype?.always_review && <p className="hint"><Icon name="eye" size={14} /> {ctype.always_review}</p>}

      {ctype && (
        <>
          <h3 className="small-heading">2. Your details</h3>
          <div className="grid-2">
            <FormField label="Full name" id="claimant_name" name="claimant_name" required minLength={2}
              value={form.claimant_name} onChange={handleChange} disabled={busy} />
            <FormField label="Phone" id="claimant_phone" name="claimant_phone" value={form.claimant_phone}
              onChange={handleChange} disabled={busy} />
          </div>
          <FormField label="Address" id="claimant_address" name="claimant_address" value={form.claimant_address}
            onChange={handleChange} disabled={busy} />

          <h3 className="small-heading">3. What happened</h3>
          {ctype.about_person && (
            <div className="grid-2">
              <FormField label="Who did it happen to?" id="affected_relation" name="affected_relation" as="select"
                value={form.affected_relation} onChange={handleChange} disabled={busy}>
                {RELATIONS.map((r) => <option key={r} value={r}>{r === "Self" ? "Me (policy holder)" : r}</option>)}
              </FormField>
              {form.affected_relation !== "Self" && (
                <FormField label="Their full name (as on the bills)" id="affected_name" name="affected_name" required
                  value={form.affected_name} onChange={handleChange} disabled={busy} />
              )}
            </div>
          )}
          <div className="grid-3">
            <FormField label="Incident date" id="incident_date" name="incident_date" type="date" required
              min={policy.start_date} max={today()} value={form.incident_date} onChange={handleChange} disabled={busy} />
            <FormField label="Claim amount (₹)" id="amount" name="amount" type="number" min="1" required
              value={form.amount} onChange={handleChange} disabled={busy} />
            <FormField label="Place (hospital, city…)" id="place" name="place" value={form.place}
              onChange={handleChange} disabled={busy} />
          </div>
          <FormField label="Describe what happened" id="description" name="description" as="textarea" rows="3" required
            value={form.description} onChange={handleChange} disabled={busy} />

          <h3 className="small-heading">4. Documents</h3>
          {otherBoxes.map((kind) => (
            <DocumentBox key={kind} kind={kind} label={kindLabel(kind)} required={ctype.needs.includes(kind)}
              files={files[kind]} disabled={busy} onChange={(list) => setFiles({ ...files, [kind]: list })} />
          ))}

          <h3 className="small-heading">5. Your previous claims on this policy</h3>
          <ClaimHistory claims={history} typeLabel={typeLabel} />

          <p className="hint">
            <Icon name="shield" size={14} /> Our AI reads your documents and checks them against your policy. Simple claims up
            to {formatCurrency(types.auto_approve_limit)} are decided straight away; anything unclear goes to our claims team.
          </p>
        </>
      )}

      <Alert>{error}</Alert>
      <button type="submit" className="btn btn-primary btn-block" disabled={busy || !ctype}>
        {phase === "saving" && "Saving your claim…"}
        {phase === "uploading" && "Uploading documents…"}
        {phase === "checking" && `Checking your claim… ${seconds}s (usually 10–20 s)`}
        {!phase && "Submit claim"}
      </button>
    </form>
  );
}
