// Coloured label for statuses like ACTIVE, PENDING, APPROVED, REJECTED
const TONES = {
  ACTIVE: "green",
  SUCCESS: "green",
  APPROVED: "green",
  SETTLED: "green",
  ANSWERED: "green",
  PENDING: "amber",
  PENDING_PAYMENT: "amber",
  UNDER_REVIEW: "blue",
  OPEN: "amber",
  REJECTED: "red",
  CANCELLED: "red",
  REFUNDED: "red",
  FAILED: "red",
  EXPIRED: "gray",
  CLOSED: "gray",
};

export default function StatusBadge({ status, label, tone }) {
  const color = tone || TONES[status] || "gray";
  return <span className={`badge badge-${color}`}>{label || String(status).replaceAll("_", " ").toLowerCase()}</span>;
}
