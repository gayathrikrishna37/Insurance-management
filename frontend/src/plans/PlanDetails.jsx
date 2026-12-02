import { useCallback, useState } from "react";
import { Link, useParams } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import usePlanNavigation from "./usePlanNavigation";
import QuoteCalculator from "./QuoteCalculator";
import { getPublicPolicy } from "../services/policyService";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { durationLabel, formatCurrency } from "../utils/format";

// One plan in detail: what's covered / not covered, eligibility and a live price quote.
export default function PlanDetails() {
  const { id } = useParams();
  const { base, buy } = usePlanNavigation();
  const { data: policy, loading, error } = useFetch(useCallback(() => getPublicPolicy(id), [id]));
  const [inputs, setInputs] = useState(null);
  const [quote, setQuote] = useState(null);

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const values = inputs || { age: Math.max(30, policy.min_age), members: 1, coverageAmount: policy.coverage_amount };
  const buyWithQuote = () =>
    buy(policy.id, `?age=${values.age}&members=${values.members}&cover=${values.coverageAmount}`);

  return (
    <div className={base === "/plans" ? "public-section" : ""}>
      <Link className="text-link back-link" to={base}><Icon name="back" size={15} /> All plans</Link>

      <section className="plan-hero">
        <div>
          <span className="eyebrow"><Icon name={CATEGORY_ICONS[policy.category]} size={14} /> {policy.category} insurance</span>
          <h1>{policy.name}</h1>
          <p>{policy.description}</p>
          <div className="plan-facts">
            <div><small>Standard cover</small><strong>{formatCurrency(policy.coverage_amount)}</strong></div>
            <div><small>Starting premium</small><strong>{formatCurrency(policy.premium)}</strong></div>
            <div><small>Policy term</small><strong>{durationLabel(policy.duration_months)}</strong></div>
            <div><small>Entry age</small><strong>{policy.min_age}–{policy.max_age} yrs</strong></div>
          </div>
        </div>
      </section>

      <div className="details-grid">
        <div>
          <section className="card">
            <h2><Icon name="check" size={20} /> What's covered</h2>
            <ul className="feature-list good">
              {policy.covered.map((item) => (
                <li key={item}><Icon name="tick" size={16} strokeWidth={2.5} /> {item}</li>
              ))}
            </ul>
          </section>
          <section className="card">
            <h2><Icon name="alert" size={20} /> What's not covered</h2>
            <ul className="feature-list bad">
              {policy.exclusions.map((item) => (
                <li key={item}><Icon name="x" size={16} strokeWidth={2.5} /> {item}</li>
              ))}
            </ul>
          </section>
          <section className="card">
            <h2><Icon name="file" size={20} /> How to claim</h2>
            <ol className="how-steps">
              <li>Log in and open <strong>Claims</strong> → <strong>New claim</strong>.</li>
              <li>Describe what happened and upload bills or photos.</li>
              <li>Track every step — review, decision and settlement — online.</li>
            </ol>
          </section>
        </div>

        <aside className="card quote-card">
          <h2><Icon name="calculator" size={20} /> Get your price</h2>
          <p className="muted small">Prices update instantly as you change the details.</p>
          <QuoteCalculator policy={policy} value={values} onChange={setInputs} onQuote={setQuote} />
          <button type="button" className="btn btn-primary btn-block" disabled={!quote} onClick={buyWithQuote}>
            Buy this plan <Icon name="arrow" size={16} />
          </button>
        </aside>
      </div>
    </div>
  );
}
