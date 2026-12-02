import { useEffect, useState } from "react";
import { getQuote } from "../services/policyService";
import { getErrorMessage } from "../services/api";
import FormField from "../components/FormField";
import { formatCurrency } from "../utils/format";

const COVER_STEPS = [0.5, 0.75, 1, 1.25, 1.5, 1.75, 2];

/*
  Live premium calculator. As the user changes age, family size or cover, it asks the
  backend for a fresh price (after a short pause, so we don't call the server on every keystroke).
  value = { age, members, coverageAmount }   onChange(newValue)   onQuote(quote or null)
*/
export default function QuoteCalculator({ policy, value, onChange, onQuote }) {
  const [quote, setQuote] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const isHealth = policy.category === "Health";
  const coverIndex = Math.max(0, COVER_STEPS.findIndex((s) => Math.round(policy.coverage_amount * s) === value.coverageAmount));

  useEffect(() => {
    const age = Number(value.age);
    if (!value.age || age < 0 || age > 100) {
      setQuote(null);
      onQuote?.(null);
      return undefined;
    }
    setLoading(true);
    const timer = setTimeout(async () => {
      try {
        const result = await getQuote(policy.id, { age, members: Number(value.members), coverageAmount: value.coverageAmount });
        setQuote(result);
        setError("");
        onQuote?.(result);
      } catch (err) {
        setQuote(null);
        setError(getErrorMessage(err));
        onQuote?.(null);
      } finally {
        setLoading(false);
      }
    }, 350);
    return () => clearTimeout(timer);
    // onQuote is intentionally left out so a new parent function doesn't re-trigger the request
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [policy.id, value.age, value.members, value.coverageAmount]);

  return (
    <div className="quote-calc">
      <div className={isHealth ? "grid-2" : ""}>
        <FormField
          label={`Age of eldest insured (${policy.min_age}–${policy.max_age})`}
          id="quote-age"
          type="number"
          min={policy.min_age}
          max={policy.max_age}
          value={value.age}
          onChange={(e) => onChange({ ...value, age: e.target.value })}
        />
        {isHealth && (
          <FormField label="Members covered" id="quote-members" as="select" value={value.members}
            onChange={(e) => onChange({ ...value, members: Number(e.target.value) })}>
            {[1, 2, 3, 4, 5, 6].map((n) => (
              <option key={n} value={n}>{n === 1 ? "Just me" : `${n} members`}</option>
            ))}
          </FormField>
        )}
      </div>
      <div className="field">
        <label htmlFor="quote-cover">
          Sum insured: <strong>{formatCurrency(value.coverageAmount)}</strong>
        </label>
        <input
          id="quote-cover"
          type="range"
          min="0"
          max={COVER_STEPS.length - 1}
          step="1"
          value={coverIndex}
          onChange={(e) => onChange({ ...value, coverageAmount: Math.round(policy.coverage_amount * COVER_STEPS[e.target.value]) })}
        />
        <div className="range-labels muted small">
          <span>{formatCurrency(policy.coverage_amount * 0.5)}</span>
          <span>{formatCurrency(policy.coverage_amount * 2)}</span>
        </div>
      </div>

      <div className={`quote-result ${loading ? "is-loading" : ""}`}>
        {error && <p className="quote-error">{error}</p>}
        {!error && !quote && <p className="muted">Enter an age to see your price.</p>}
        {quote && (
          <>
            <dl>
              <dt>Base premium</dt><dd>{formatCurrency(quote.base_premium)}</dd>
              {quote.age_loading > 0 && (<><dt>Age loading</dt><dd>+ {formatCurrency(quote.age_loading)}</dd></>)}
              {quote.member_loading > 0 && (<><dt>Family members</dt><dd>+ {formatCurrency(quote.member_loading)}</dd></>)}
              <dt>GST (18%)</dt><dd>+ {formatCurrency(quote.gst)}</dd>
            </dl>
            <div className="quote-total">
              <span>Total premium</span>
              <strong>{formatCurrency(quote.total_premium)}</strong>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
