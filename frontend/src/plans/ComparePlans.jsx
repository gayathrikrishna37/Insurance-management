import { Link, useSearchParams } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import usePlanNavigation from "./usePlanNavigation";
import { getPublicPolicies } from "../services/policyService";
import PageHeader from "../components/PageHeader";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { durationLabel, formatCurrency } from "../utils/format";

// Side-by-side comparison of 2–3 plans chosen on the catalogue page (?ids=1,4,7)
export default function ComparePlans() {
  const [params] = useSearchParams();
  const { base, buy } = usePlanNavigation();
  const { data: policies, loading, error } = useFetch(getPublicPolicies);

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const ids = (params.get("ids") || "").split(",").map(Number);
  const plans = policies.filter((p) => ids.includes(p.id));
  const cheapest = Math.min(...plans.map((p) => p.premium));
  const biggest = Math.max(...plans.map((p) => p.coverage_amount));

  const rows = [
    ["Category", (p) => <><Icon name={CATEGORY_ICONS[p.category]} size={15} /> {p.category}</>],
    ["Standard cover", (p) => <strong className={p.coverage_amount === biggest ? "best" : ""}>{formatCurrency(p.coverage_amount)}</strong>],
    ["Starting premium", (p) => <strong className={p.premium === cheapest ? "best" : ""}>{formatCurrency(p.premium)}</strong>],
    ["Policy term", (p) => durationLabel(p.duration_months)],
    ["Entry age", (p) => `${p.min_age}–${p.max_age} years`],
    ["What's covered", (p) => <ul className="cell-list good">{p.covered.map((c) => <li key={c}>{c}</li>)}</ul>],
    ["Not covered", (p) => <ul className="cell-list bad">{p.exclusions.map((c) => <li key={c}>{c}</li>)}</ul>],
  ];

  return (
    <div className={base === "/plans" ? "public-section" : ""}>
      <Link className="text-link back-link" to={base}><Icon name="back" size={15} /> Back to plans</Link>
      <PageHeader title="Compare plans" subtitle="Highlighted values are the best among the selected plans." />
      {plans.length < 2 ? (
        <div className="card empty">Select at least two plans to compare. <Link to={base}>Browse plans</Link></div>
      ) : (
        <div className="card table-wrap compare-table">
          <table>
            <thead>
              <tr>
                <th />
                {plans.map((p) => <th key={p.id}><span className="compare-name">{p.name}</span></th>)}
              </tr>
            </thead>
            <tbody>
              {rows.map(([label, render]) => (
                <tr key={label}>
                  <th scope="row">{label}</th>
                  {plans.map((p) => <td key={p.id}>{render(p)}</td>)}
                </tr>
              ))}
              <tr>
                <th scope="row" />
                {plans.map((p) => (
                  <td key={p.id}>
                    <div className="card-actions">
                      <Link className="btn btn-ghost btn-sm" to={`${base}/${p.id}`}>Details</Link>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => buy(p.id)}>Buy</button>
                    </div>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
