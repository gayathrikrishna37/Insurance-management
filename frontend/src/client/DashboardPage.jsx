import { Link } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import useFetch from "../hooks/useFetch";
import { getMyPurchases } from "../services/purchaseService";
import { getMyClaims } from "../services/claimService";
import { getMyNotifications } from "../services/notificationService";
import HeroBanner from "../components/HeroBanner";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { daysUntil, formatCompactCurrency, formatCurrency, formatDate, formatDateTime } from "../utils/format";

const loadDashboard = async () => {
  const [purchases, claims, notifications] = await Promise.all([getMyPurchases(), getMyClaims(), getMyNotifications()]);
  return { purchases, claims, notifications };
};

const greeting = () => {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
};

const termProgress = (p) => {
  if (!p.start_date || !p.end_date) return 0;
  const total = new Date(p.end_date) - new Date(p.start_date);
  return Math.min(100, Math.max(0, Math.round(((Date.now() - new Date(p.start_date)) / total) * 100)));
};

export default function ClientDashboard() {
  const { user } = useAuth();
  const { data, loading, error } = useFetch(loadDashboard);

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const active = data.purchases.filter((p) => p.status === "ACTIVE");
  const pending = data.purchases.filter((p) => p.status === "PENDING_PAYMENT");
  const renewed = new Set(data.purchases.filter((p) => p.renewed_from_id).map((p) => p.renewed_from_id));
  const dueSoon = active.filter((p) => daysUntil(p.end_date) <= 30 && !renewed.has(p.id));
  const openClaims = data.claims.filter((c) => ["PENDING", "UNDER_REVIEW"].includes(c.status));
  const totalCover = active.reduce((sum, p) => sum + p.coverage_amount, 0);
  const received = data.claims.filter((c) => c.status === "SETTLED").reduce((s, c) => s + c.approved_amount, 0);

  return (
    <>
      <HeroBanner
        eyebrow={new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" })}
        title={`${greeting()}, ${user.full_name.split(" ")[0]}`}
        subtitle="Your protection, policies and claims — all on record in one place."
      >
        <Link className="btn btn-accent" to="/client/policies"><Icon name="shield" size={16} /> Explore plans</Link>
        <Link className="btn btn-outline-light" to="/client/claims"><Icon name="gavel" size={16} /> File a claim</Link>
      </HeroBanner>

      {dueSoon.map((p) => (
        <div key={p.id} className="alert-banner">
          <Icon name="refresh" size={20} />
          <div>
            <strong>{p.policy_name} expires in {daysUntil(p.end_date)} days</strong>
            <span>Renew now to keep your cover without a break.</span>
          </div>
          <Link className="btn btn-accent btn-sm" to="/client/my-policies">Renew</Link>
        </div>
      ))}
      {pending.length > 0 && (
        <div className="alert-banner neutral">
          <Icon name="wallet" size={20} />
          <div>
            <strong>{pending.length} polic{pending.length === 1 ? "y is" : "ies are"} waiting for payment</strong>
            <span>Complete payment to activate your cover.</span>
          </div>
          <Link className="btn btn-primary btn-sm" to="/client/my-policies">Pay now</Link>
        </div>
      )}

      <div className="stats">
        <StatCard label="Active policies" value={active.length} icon="shield" hint="Currently protecting you" />
        <StatCard label="Total cover" value={formatCompactCurrency(totalCover)} icon="landmark" hint="Sum of active cover" />
        <StatCard label="Open claims" value={openClaims.length} icon="clock" hint={`Total filed: ${data.claims.length}`} />
        <StatCard label="Claims received" value={formatCompactCurrency(received)} icon="check" hint="Settled to your bank" />
      </div>

      <div className="dash-grid">
        <section className="card">
          <div className="card-head">
            <h2>Your active cover</h2>
            <Link className="text-link" to="/client/my-policies">View all <Icon name="arrow" size={14} /></Link>
          </div>
          {active.length === 0 ? (
            <div className="empty">
              <Icon name="shield" size={36} strokeWidth={1.2} />
              <p>You have no active policies yet.</p>
              <Link className="btn btn-primary btn-sm" to="/client/policies">Browse plans</Link>
            </div>
          ) : (
            <ul className="cover-list">
              {active.slice(0, 4).map((p) => (
                <li key={p.id}>
                  <div className="cover-row">
                    <span className="cover-icon"><Icon name={CATEGORY_ICONS[p.category]} size={18} /></span>
                    <div className="cover-info">
                      <strong>{p.policy_name}</strong>
                      <small className="muted">{p.policy_number} · until {formatDate(p.end_date)}</small>
                    </div>
                    <span className="cover-amount">{formatCurrency(p.coverage_amount)}</span>
                  </div>
                  <div className="progress" title="Policy term elapsed"><div style={{ width: `${termProgress(p)}%` }} /></div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <div className="card-head">
            <h2>Recent activity</h2>
            <Link className="text-link" to="/client/claims">Claims <Icon name="arrow" size={14} /></Link>
          </div>
          {openClaims.length > 0 && (
            <ul className="docket">
              {openClaims.slice(0, 3).map((c) => (
                <li key={c.id}>
                  <span className="docket-no">#{c.id}</span>
                  <div className="cover-info">
                    <strong>{c.policy_name}</strong>
                    <small className="muted">{formatCurrency(c.amount)} · filed {formatDate(c.created_at)}</small>
                  </div>
                  <StatusBadge status={c.status} />
                </li>
              ))}
            </ul>
          )}
          {data.notifications.length === 0 ? (
            <div className="empty"><Icon name="bell" size={36} strokeWidth={1.2} /><p>No notifications yet.</p></div>
          ) : (
            <ul className="timeline">
              {data.notifications.slice(0, 5).map((n) => (
                <li key={n.id} className={n.is_read ? "" : "unread"}>
                  <strong>{n.title}</strong>
                  <span>{n.message}</span>
                  <small className="muted">{formatDateTime(n.created_at)}</small>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
