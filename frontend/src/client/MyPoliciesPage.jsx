import { useState } from "react";
import { Link } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { getMyPurchases, renewPurchase } from "../services/purchaseService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import Tabs from "../components/Tabs";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import PayModal from "./PayModal";
import KycUpload from "./KycUpload";
import Modal from "../components/Modal";
import { downloadPolicyCertificate } from "../utils/pdf";
import { daysUntil, formatCurrency, formatDate } from "../utils/format";

const RENEWAL_WINDOW = 30;
// Purchases still in the document (KYC) check, before payment
const VERIFICATION_STATUSES = ["PENDING_VERIFICATION", "MANUAL_REVIEW", "KYC_REJECTED"];
const VERIFICATION_NOTES = {
  PENDING_VERIFICATION: "Upload your ID documents so we can issue this policy.",
  MANUAL_REVIEW: "Our team is checking your documents. You will be notified when you can pay.",
  KYC_REJECTED: "Your documents were not accepted. See why and upload new ones.",
};

// How much of the policy term has passed, as a percentage
const termProgress = (p) => {
  if (!p.start_date || !p.end_date) return 0;
  const total = new Date(p.end_date) - new Date(p.start_date);
  return Math.min(100, Math.max(0, Math.round(((Date.now() - new Date(p.start_date)) / total) * 100)));
};

export default function MyPolicies() {
  const { user } = useAuth();
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getMyPurchases);
  const [filter, setFilter] = useState("ALL");
  const [paying, setPaying] = useState(null);
  const [renewingId, setRenewingId] = useState(null);
  const [verifying, setVerifying] = useState(null); // purchase whose documents pop-up is open

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const renewedIds = new Set(data.filter((p) => p.renewed_from_id && p.status !== "CANCELLED").map((p) => p.renewed_from_id));
  const canRenew = (p) =>
    !renewedIds.has(p.id) && (p.status === "EXPIRED" || (p.status === "ACTIVE" && daysUntil(p.end_date) <= RENEWAL_WINDOW));

  const handleRenew = async (p) => {
    setRenewingId(p.id);
    try {
      setPaying(await renewPurchase(p.id));
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setRenewingId(null);
    }
  };

  const count = (status) => data.filter((p) => p.status === status).length;
  const tabs = [
    { id: "ALL", label: "All", count: data.length },
    { id: "ACTIVE", label: "Active", count: count("ACTIVE") },
    { id: "VERIFICATION", label: "Verification", count: data.filter((p) => VERIFICATION_STATUSES.includes(p.status)).length },
    { id: "PENDING_PAYMENT", label: "Awaiting payment", count: count("PENDING_PAYMENT") },
    { id: "EXPIRED", label: "Expired", count: count("EXPIRED") },
    { id: "CANCELLED", label: "Cancelled", count: count("CANCELLED") },
  ];
  const visible = data.filter((p) =>
    filter === "ALL" || p.status === filter || (filter === "VERIFICATION" && VERIFICATION_STATUSES.includes(p.status)));

  return (
    <>
      <PageHeader
        title="My Policies"
        subtitle="Your policies, certificates and renewals"
        action={<Link className="btn btn-primary" to="/client/policies"><Icon name="plus" size={16} /> Buy new policy</Link>}
      />
      <Tabs tabs={tabs} active={filter} onChange={setFilter} />

      {visible.length === 0 ? (
        <div className="card empty">
          <Icon name="shield" size={36} strokeWidth={1.2} />
          <p>No policies here yet.</p>
        </div>
      ) : (
        <div className="policy-list">
          {visible.map((p) => {
            const days = daysUntil(p.end_date);
            return (
              <article key={p.id} className={`card my-policy status-${p.status.toLowerCase()}`}>
                <header>
                  <span className="cat-icon"><Icon name={CATEGORY_ICONS[p.category]} size={20} /></span>
                  <div className="my-policy-title">
                    <h3>{p.policy_name}</h3>
                    <small className="muted">{p.policy_number}{p.renewed_from_id ? " · Renewal" : ""}</small>
                  </div>
                  <StatusBadge status={p.status} />
                </header>

                <dl className="my-policy-facts">
                  <div><dt>Sum insured</dt><dd>{formatCurrency(p.coverage_amount)}</dd></div>
                  <div><dt>Premium</dt><dd>{formatCurrency(p.premium)}</dd></div>
                  <div><dt>Valid from</dt><dd>{formatDate(p.start_date)}</dd></div>
                  <div><dt>Valid until</dt><dd>{formatDate(p.end_date)}</dd></div>
                  <div><dt>Nominee</dt><dd>{p.nominee_name} ({p.nominee_relation})</dd></div>
                  <div><dt>Members</dt><dd>{p.members}</dd></div>
                </dl>

                {p.status === "ACTIVE" && (
                  <div className="term">
                    <div className="progress"><div style={{ width: `${termProgress(p)}%` }} /></div>
                    <small className={days <= RENEWAL_WINDOW ? "warn" : "muted"}>
                      {days <= RENEWAL_WINDOW ? `Expires in ${days} day${days === 1 ? "" : "s"}` : `${days} days remaining`}
                    </small>
                  </div>
                )}
                {renewedIds.has(p.id) && <p className="muted small"><Icon name="refresh" size={13} /> Renewal created</p>}
                {VERIFICATION_NOTES[p.status] && <p className="hint"><Icon name="shield" size={14} /> {VERIFICATION_NOTES[p.status]}</p>}

                <footer className="card-actions">
                  {VERIFICATION_STATUSES.includes(p.status) && (
                    <button type="button" className={`btn btn-sm ${p.status === "MANUAL_REVIEW" ? "btn-ghost" : "btn-primary"}`}
                      onClick={() => setVerifying(p)}>
                      <Icon name={p.status === "MANUAL_REVIEW" ? "eye" : "upload"} size={15} />
                      {p.status === "MANUAL_REVIEW" ? " View check" : " Upload documents"}
                    </button>
                  )}
                  {p.status === "PENDING_PAYMENT" && (
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => setPaying(p)}>
                      <Icon name="wallet" size={15} /> Pay now
                    </button>
                  )}
                  {canRenew(p) && (
                    <button type="button" className="btn btn-accent btn-sm" disabled={renewingId === p.id} onClick={() => handleRenew(p)}>
                      <Icon name="refresh" size={15} /> {renewingId === p.id ? "Preparing..." : "Renew"}
                    </button>
                  )}
                  {["ACTIVE", "EXPIRED"].includes(p.status) && (
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => downloadPolicyCertificate(p, user)}>
                      <Icon name="download" size={15} /> Certificate
                    </button>
                  )}
                  {p.status === "ACTIVE" && (
                    <Link className="btn btn-ghost btn-sm" to="/client/claims"><Icon name="gavel" size={15} /> File claim</Link>
                  )}
                </footer>
              </article>
            );
          })}
        </div>
      )}

      {verifying && (
        <Modal title={`Documents · ${verifying.policy_number}`} onClose={() => { setVerifying(null); reload(); }}>
          <KycUpload
            purchaseId={verifying.id}
            onDecision={(v) => {
              if (v.decision === "APPROVED") toast.success("Documents verified — you can now pay for this policy.");
            }}
          />
        </Modal>
      )}

      {paying && (
        <PayModal
          purchase={paying}
          onClose={() => {
            setPaying(null);
            reload();
          }}
          onPaid={() => {
            setPaying(null);
            reload();
          }}
        />
      )}
    </>
  );
}
