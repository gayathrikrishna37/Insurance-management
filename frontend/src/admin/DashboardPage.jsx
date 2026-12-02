import { Link } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import useFetch from "../hooks/useFetch";
import loadStats from "./loadStats";
import { getAllClaims } from "../services/claimService";
import { getAllTickets } from "../services/notificationService";
import { DonutChart, RevenueChart } from "./charts";
import HeroBanner from "../components/HeroBanner";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatCompactCurrency, formatCurrency, formatDate } from "../utils/format";

const loadDashboard = async () => {
  const [stats, claims, tickets] = await Promise.all([loadStats(), getAllClaims(), getAllTickets()]);
  return {
    ...stats,
    openClaims: claims.filter((c) => ["PENDING", "UNDER_REVIEW"].includes(c.status)),
    openTickets: tickets.filter((t) => t.status === "OPEN").length,
  };
};

export default function AdminDashboard() {
  const { user } = useAuth();
  const { data, loading, error } = useFetch(loadDashboard);
  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const { users, purchases, payments, claims, policies, openClaims, openTickets } = data;
  const thisMonth = payments.monthly[payments.monthly.length - 1]?.amount || 0;
  const lastMonth = payments.monthly[payments.monthly.length - 2]?.amount || 0;
  const growth = lastMonth ? Math.round(((thisMonth - lastMonth) / lastMonth) * 100) : null;

  let docketMessage = "All claims have been reviewed. The docket is clear.";
  if (openClaims.length === 1) docketMessage = "1 claim is awaiting your decision.";
  if (openClaims.length > 1) docketMessage = `${openClaims.length} claims are awaiting your decision.`;

  return (
    <>
      <HeroBanner eyebrow="Administration" title={`Welcome back, ${user.full_name.split(" ")[0]}`} subtitle={docketMessage}>
        <Link className="btn btn-accent" to="/admin/claims"><Icon name="gavel" size={16} /> Review claims</Link>
        <Link className="btn btn-outline-light" to="/admin/reports"><Icon name="chart" size={16} /> View reports</Link>
      </HeroBanner>

      <div className="stats stats-3">
        <StatCard label="Clients" value={users.total_clients} icon="users" hint={`${users.active_clients} active accounts`} />
        <StatCard label="Active policies" value={purchases.active} icon="shield"
          hint={`${policies.filter((p) => p.is_active).length} plans on sale`} />
        <StatCard label="Revenue (all time)" value={formatCompactCurrency(payments.total_revenue)} icon="wallet"
          hint={growth === null ? `${payments.successful_payments} payments` : `${growth >= 0 ? "▲" : "▼"} ${Math.abs(growth)}% vs last month`} />
        <StatCard label="Open claims" value={openClaims.length} icon="clock" hint={`${claims.under_review} under review`} />
        <StatCard label="Claims paid out" value={formatCompactCurrency(claims.approved_amount)} icon="check"
          hint={`${claims.settled} settled · ${claims.approved} awaiting payout`} />
        <StatCard label="Open support requests" value={openTickets} icon="message" hint="Waiting for a reply" />
      </div>

      <div className="dash-grid">
        <section className="card">
          <div className="card-head">
            <h2>Premium revenue · last 6 months</h2>
            <Link className="text-link" to="/admin/reports">Reports <Icon name="arrow" size={14} /></Link>
          </div>
          <RevenueChart monthly={payments.monthly} />
        </section>
        <section className="card">
          <h2>Policies sold by category</h2>
          <DonutChart items={purchases.by_category.map((c) => ({ name: c.category, value: c.count }))} />
        </section>
      </div>

      <div className="dash-grid">
        <section className="card">
          <div className="card-head">
            <h2>Claims awaiting action</h2>
            <Link className="text-link" to="/admin/claims">Open docket <Icon name="arrow" size={14} /></Link>
          </div>
          {openClaims.length === 0 ? (
            <div className="empty"><Icon name="check" size={36} strokeWidth={1.2} /><p>No open claims.</p></div>
          ) : (
            <ul className="docket">
              {openClaims.slice(0, 5).map((c) => (
                <li key={c.id}>
                  <span className="docket-no">#{c.id}</span>
                  <div className="cover-info">
                    <strong>{c.client_name}</strong>
                    <small className="muted">{c.policy_name} · filed {formatDate(c.created_at)}</small>
                  </div>
                  <span className="cover-amount">{formatCurrency(c.amount)}</span>
                  <StatusBadge status={c.status} />
                </li>
              ))}
            </ul>
          )}
        </section>
        <div className="quick-grid two">
          {[
            { to: "/admin/clients", icon: "users", title: "Manage clients", text: "Profiles, policies and history" },
            { to: "/admin/policies", icon: "shield", title: "Manage plans", text: "Create and edit coverage" },
            { to: "/admin/support", icon: "message", title: "Support desk", text: `${openTickets} open request(s)` },
            { to: "/admin/activity", icon: "list", title: "Activity log", text: "Full audit trail" },
          ].map((q) => (
            <Link key={q.to} to={q.to} className="card quick-card">
              <span className="stat-icon"><Icon name={q.icon} size={18} /></span>
              <strong>{q.title}</strong>
              <small className="muted">{q.text}</small>
            </Link>
          ))}
        </div>
      </div>
    </>
  );
}
