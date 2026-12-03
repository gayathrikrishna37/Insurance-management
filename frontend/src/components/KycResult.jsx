import Icon from "./Icon";
import StatusBadge from "./StatusBadge";

// Shows the result of a KYC document check: the decision, the reasons, and every check per document.
// Used by the client (after uploading) and the admin (verification queue). Data only comes in through props.
//   verification     the object returned by /api/purchases/{id}/verification
//   onOpenDocument   optional (doc) => void: shows an "Open" link next to each file
//   showReadFields   true for admins: also show what the AI read from each document

const DECISIONS = {
  APPROVED: { tone: "green", icon: "check", title: "Documents verified" },
  REJECTED: { tone: "red", icon: "x", title: "Documents not accepted" },
  MANUAL_REVIEW: { tone: "blue", icon: "eye", title: "Being checked by our team" },
};
const CHECK_ICONS = { pass: "tick", fail: "x", unsure: "alert" };
const SLOT_NAMES = { id_proof: "ID proof", vehicle_rc: "Vehicle RC" };
const TYPE_NAMES = {
  aadhaar: "Aadhaar", pan: "PAN card", passport: "Passport", driving_licence: "Driving licence",
  voter_id: "Voter ID", vehicle_rc: "Vehicle RC", other: "Other",
};
const READ_FIELDS = [
  ["document_type", "Type"], ["full_name", "Name"], ["date_of_birth", "Date of birth"],
  ["id_number", "Number"], ["expiry_date", "Valid until"], ["confidence", "AI confidence"], ["notes", "AI notes"],
];

export default function KycResult({ verification, onOpenDocument, showReadFields = false }) {
  const look = DECISIONS[verification.decision];
  if (!look) return null; // no documents uploaded yet

  return (
    <div className="kyc-result">
      <div className={`kyc-decision kyc-${look.tone}`}>
        <Icon name={look.icon} size={20} />
        <div>
          <strong>{look.title}</strong>
          <small>
            {verification.decided_by !== "AI" && "Decided by our verification team"}
            {verification.decided_by === "AI" && verification.decision === "MANUAL_REVIEW" && "Sent for review by the automatic AI check"}
            {verification.decided_by === "AI" && verification.decision !== "MANUAL_REVIEW" && "Decided by the automatic AI check"}
            {verification.attempts > 1 ? ` · attempt ${verification.attempts}` : ""}
          </small>
        </div>
      </div>
      <ul className="kyc-reasons">
        {verification.reasons.map((reason) => <li key={reason}>{reason}</li>)}
      </ul>

      {verification.documents.map((doc) => (
        <div key={doc.id} className="kyc-doc">
          <div className="kyc-doc-head">
            <Icon name="paperclip" size={14} />
            <strong>{SLOT_NAMES[doc.slot] || doc.slot}</strong>
            <small className="muted">{doc.filename}</small>
            {onOpenDocument && (
              <button type="button" className="text-link" onClick={() => onOpenDocument(doc)}>Open</button>
            )}
          </div>
          <ul className="kyc-checks">
            {doc.checks.map((check) => (
              <li key={check.name} className={`kyc-check-${check.result}`}>
                <Icon name={CHECK_ICONS[check.result]} size={14} strokeWidth={2.5} />
                <span><strong>{check.name}:</strong> {check.detail}</span>
              </li>
            ))}
          </ul>
          {showReadFields && Object.keys(doc.extracted).length > 0 && (
            <dl className="details kyc-read">
              {READ_FIELDS.filter(([key]) => doc.extracted[key]).map(([key, label]) => (
                <div key={key} className="kyc-read-row"><dt>{label}</dt><dd>{key === "document_type" ? TYPE_NAMES[doc.extracted[key]] : String(doc.extracted[key])}</dd></div>
              ))}
              {doc.extracted.looks_edited && (
                <div className="kyc-read-row"><dt>Warning</dt><dd><StatusBadge status="REJECTED" label="may be edited" /></dd></div>
              )}
            </dl>
          )}
        </div>
      ))}
    </div>
  );
}
