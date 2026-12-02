import useFetch from "../hooks/useFetch";
import loadStats from "./loadStats";
import { DonutChart, HorizontalBars, MonthlyBarChart, RevenueChart } from "./charts";
import PageHeader from "../components/PageHeader";
import StatCard from "../components/StatCard";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { downloadCsv } from "../utils/csv";
import { formatCompactCurrency, formatMonth } from "../utils/format";

const METHOD_NAMES = { CARD: "Card", UPI: "UPI", NETBANKING: "Net banking" };

export default function ReportsPage() {
  const { data, loading, error } = useFetch(loadStats);
  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const { purchases, payments, claims } = data;
  const decided = claims.approved + claims.settled + claims.rejected;
  const approvalRate = decided ? Math.round(((claims.approved + claims.settled) / decided) * 100) : 0;
  const lossRatio = payments.total_revenue ? Math.round((claims.approved_amount / payments.total_revenue) * 100) : 0;

  const exportMonthly = () => {
    const rows = payments.monthly.map((m, i) => ({ month: m.month, revenue: m.amount, claims: claims.monthly[i]?.count ?? 0 }));
    downloadCsv("monthly-report", [
      { label: "Month", csv: (r) => r.month },
      { label: "Premium revenue (INR)", csv: (r) => r.revenue },
      { label: "Claims filed", csv: (r) => r.claims },
    ], rows);
  };

  return (
    <>
      <PageHeader
        title="Reports & Analytics"
        subtitle="Business performance over the last six months"
        action={<button type="button" className="btn btn-ghost" onClick={exportMonthly}><Icon name="download" size={16} /> Export CSV</button>}
      />
      <div className="stats">
        <StatCard label="Net revenue" value={formatCompactCurrency(payments.total_revenue)} icon="wallet"
          hint={`${formatCompactCurrency(payments.total_refunded)} refunded`} />
        <StatCard label="Claims paid out" value={formatCompactCurrency(claims.approved_amount)} icon="check" hint={`${claims.settled} settled`} />
        <StatCard label="Claim approval rate" value={`${approvalRate}%`} icon="scales" hint={`${decided} decisions`} />
        <StatCard label="Loss ratio" value={`${lossRatio}%`} icon="chart" hint="Claims paid ÷ premium earned" />
      </div>

      <div className="report-grid">
        <section className="card span-2">
          <h2>Premium revenue by month</h2>
          <RevenueChart monthly={payments.monthly} height={280} />
        </section>
        <section className="card">
          <h2>Claims filed by month</h2>
          <MonthlyBarChart monthly={claims.monthly} />
        </section>
        <section className="card">
          <h2>Claim outcomes</h2>
          <DonutChart items={[
            { name: "Pending", value: claims.pending },
            { name: "Under review", value: claims.under_review },
            { name: "Approved", value: claims.approved },
            { name: "Settled", value: claims.settled },
            { name: "Rejected", value: claims.rejected },
          ]} />
        </section>
        <section className="card">
          <h2>Policies sold by category</h2>
          <DonutChart items={purchases.by_category.map((c) => ({ name: c.category, value: c.count }))} />
        </section>
        <section className="card">
          <h2>Revenue by payment method</h2>
          <HorizontalBars items={Object.entries(payments.by_method).map(([m, v]) => ({ name: METHOD_NAMES[m] || m, value: v }))} />
          <p className="muted small">{payments.failed_payments} failed payment attempt(s) · Latest month: {formatMonth(payments.monthly.at(-1).month)}</p>
        </section>
        <section className="card">
          <h2>Policy status</h2>
          <DonutChart items={[
            { name: "Active", value: purchases.active },
            { name: "Awaiting payment", value: purchases.pending_payment },
            { name: "Expired", value: purchases.expired },
            { name: "Cancelled", value: purchases.cancelled },
          ]} />
        </section>
      </div>
    </>
  );
}
