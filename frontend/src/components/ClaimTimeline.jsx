import Icon from "./Icon";
import { formatCurrency, formatDateTime } from "../utils/format";

// Visual progress of a claim: Submitted → Under review → Approved/Rejected → Settled
export default function ClaimTimeline({ claim }) {
  const rejected = claim.status === "REJECTED";
  const steps = [
    { label: "Submitted", date: claim.created_at, done: true },
    { label: "Under review", date: claim.reviewed_at, done: Boolean(claim.reviewed_at) },
    rejected
      ? { label: "Rejected", date: claim.decided_at, done: true, bad: true, note: claim.admin_remarks }
      : {
          label: "Approved",
          date: claim.decided_at,
          done: Boolean(claim.decided_at),
          note: claim.approved_amount ? `${formatCurrency(claim.approved_amount)} approved` : null,
        },
  ];
  if (!rejected) {
    steps.push({ label: "Settled", date: claim.settled_at, done: Boolean(claim.settled_at), note: claim.settled_at ? "Paid to bank account" : null });
  }
  const currentIndex = steps.findIndex((s) => !s.done);

  return (
    <ol className="claim-timeline">
      {steps.map((step, i) => {
        const state = step.bad ? "bad" : step.done ? "done" : i === currentIndex ? "current" : "todo";
        return (
          <li key={step.label} className={`ct-step ${state}`}>
            <span className="ct-dot">
              {state === "done" && <Icon name="tick" size={14} strokeWidth={3} />}
              {state === "bad" && <Icon name="x" size={14} strokeWidth={3} />}
            </span>
            <div className="ct-body">
              <strong>{step.label}</strong>
              <small className="muted">{step.done ? formatDateTime(step.date) : state === "current" ? "In progress" : "Pending"}</small>
              {step.note && <small className="ct-note">{step.note}</small>}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
