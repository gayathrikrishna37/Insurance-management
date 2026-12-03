import Icon from "./Icon";
import StatusBadge from "./StatusBadge";
import { formatCurrency, formatDateTime } from "../utils/format";

/*
  Shows the automatic (AI) assessment of a claim: who decided, the reasons, every check, the payout
  and the policy wording it relied on. Used by the client (My Claims) and the admin (Claims desk).
    claim            a claim from /api/claims (with .assessment, .documents, .decided_by)
    onOpenDocument   optional (doc) => void: shows an "Open" link next to each file
    showReadFields   true for admins: also show what the AI read from each document
*/

const OUTCOMES = {
  APPROVED: { tone: "green", icon: "check", title: "Claim approved" },
  REJECTED: { tone: "red", icon: "x", title: "Claim not approved" },
  UNDER_REVIEW: { tone: "blue", icon: "eye", title: "Being checked by our claims team" },
  SETTLED: { tone: "green", icon: "wallet", title: "Claim settled" },
};
const RECOMMENDATIONS = { APPROVED: "approve", REJECTED: "reject", MANUAL_REVIEW: "send to the claims team" };
const CHECK_ICONS = { pass: "tick", fail: "x", unsure: "alert" };
const KIND_NAMES = { bill: "Bill / invoice", medical: "Medical document", report: "Accident / police report", other: "Other" };
const READ_FIELDS = [
  ["document_kind", "Read as"], ["person_name", "Person"], ["document_date", "Date"], ["total_amount", "Total"],
  ["diagnosis_or_cause", "Diagnosis / cause"], ["place", "Place"], ["confidence", "AI confidence"], ["notes", "AI notes"],
];

function whoDecided(claim) {
  if (claim.decided_by === "ADMIN") return "Decided by our claims team";
  if (claim.decided_by === "AI") return "Decided by the automatic AI check";
  return "Sent to our team by the automatic AI check";
}

function readValue(key, value) {
  if (key === "total_amount") return formatCurrency(value);
  return String(value).replaceAll("_", " ");
}

export default function ClaimAssessment({ claim, onOpenDocument, showReadFields = false }) {
  const assessment = claim.assessment;
  if (!assessment) return null; // not assessed yet (or filed before the AI check existed)
  const look = OUTCOMES[claim.status] || OUTCOMES.UNDER_REVIEW;
  const overridden = claim.decided_by === "ADMIN";

  return (
    <div className="kyc-result">
      <div className={`kyc-decision kyc-${look.tone}`}>
        <Icon name={look.icon} size={20} />
        <div>
          <strong>{look.title}</strong>
          <small>{whoDecided(claim)} · checked {formatDateTime(assessment.assessed_at)}</small>
        </div>
      </div>

      {overridden && (
        <p className="muted small">
          The automatic check recommended to <strong>{RECOMMENDATIONS[assessment.recommendation]}</strong>;
          the claims team made the final decision{claim.admin_remarks ? `: ${claim.admin_remarks}` : "."}
        </p>
      )}
      {!overridden && assessment.reasons.length > 0 && (
        <ul className="kyc-reasons">
          {assessment.reasons.map((reason) => <li key={reason}>{reason}</li>)}
        </ul>
      )}

      <dl className="details claim-money">
        <dt>Bills add up to</dt><dd>{assessment.bill_total ? formatCurrency(assessment.bill_total) : "—"}</dd>
        <dt>Cover left on policy</dt><dd>{formatCurrency(assessment.remaining_cover)}</dd>
        <dt>Payable (calculated)</dt><dd>{assessment.payout ? formatCurrency(assessment.payout) : "—"}</dd>
      </dl>

      <div className="kyc-doc">
        <div className="kyc-doc-head"><Icon name="shield" size={14} /><strong>Checks</strong></div>
        <ul className="kyc-checks">
          {assessment.checks.map((check) => (
            <li key={check.name} className={`kyc-check-${check.result}`}>
              <Icon name={CHECK_ICONS[check.result]} size={14} strokeWidth={2.5} />
              <span><strong>{check.name}:</strong> {check.detail}</span>
            </li>
          ))}
        </ul>
        {assessment.coverage_sources.length > 0 && (
          <p className="claim-sources muted">
            Policy wording used: {assessment.coverage_sources.join(" | ")}
          </p>
        )}
      </div>

      {claim.documents.map((doc) => (
        <div key={doc.id} className="kyc-doc">
          <div className="kyc-doc-head">
            <Icon name="paperclip" size={14} />
            <strong>{KIND_NAMES[doc.kind] || doc.kind}</strong>
            <small className="muted">{doc.filename}</small>
            {onOpenDocument && (
              <button type="button" className="text-link" onClick={() => onOpenDocument(doc)}>Open</button>
            )}
          </div>
          {showReadFields && Object.keys(doc.extracted).length > 0 && (
            <dl className="details kyc-read">
              {READ_FIELDS.filter(([key]) => doc.extracted[key]).map(([key, label]) => (
                <div key={key} className="kyc-read-row"><dt>{label}</dt><dd>{readValue(key, doc.extracted[key])}</dd></div>
              ))}
              {doc.extracted.looks_edited && (
                <div className="kyc-read-row"><dt>Warning</dt><dd><StatusBadge status="REJECTED" label="may be edited" /></dd></div>
              )}
            </dl>
          )}
          {showReadFields && Object.keys(doc.extracted).length === 0 && (
            <p className="muted small">Not read by the AI (uploaded after the check, or the AI was unavailable).</p>
          )}
        </div>
      ))}
      <p className="muted small">Automatic decisions are checked by our claims team, who can change them until the claim is paid.</p>
    </div>
  );
}
