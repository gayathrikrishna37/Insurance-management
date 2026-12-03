import { useCallback, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import usePayment from "./usePayment";
import { getPublicPolicy } from "../services/policyService";
import { getMyPurchases, purchasePolicy } from "../services/purchaseService";
import { getErrorMessage } from "../services/api";
import QuoteCalculator from "../plans/QuoteCalculator";
import PaymentForm from "./PaymentForm";
import KycUpload from "./KycUpload";
import StepIndicator from "../components/StepIndicator";
import FormField from "../components/FormField";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { downloadPolicyCertificate } from "../utils/pdf";
import { durationLabel, formatCurrency, formatDate } from "../utils/format";

const STEPS = ["Plan & price", "Nominee", "Review", "Documents", "Payment", "Done"];
const RELATIONS = ["Spouse", "Father", "Mother", "Son", "Daughter", "Brother", "Sister", "Other"];

// Buying a policy, one step at a time: price → nominee → review → documents (AI KYC check) → pay → certificate
export default function BuyWizardPage() {
  const { policyId } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const toast = useToast();
  const { data: policy, loading, error } = useFetch(useCallback(() => getPublicPolicy(policyId), [policyId]));

  const [step, setStep] = useState(0);
  const [inputs, setInputs] = useState(null);
  const [quote, setQuote] = useState(null);
  const [nominee, setNominee] = useState({ name: "", relation: "Spouse" });
  const [agreed, setAgreed] = useState(false);
  const [purchase, setPurchase] = useState(null);
  const [creating, setCreating] = useState(false);
  const [stepError, setStepError] = useState("");
  const [kycDecision, setKycDecision] = useState(null); // APPROVED / REJECTED / MANUAL_REVIEW after the check

  const { pay, busy, error: payError } = usePayment(async (payment) => {
    const updated = (await getMyPurchases()).find((p) => p.id === purchase.id);
    setPurchase({ ...updated, transaction_id: payment.transaction_id });
    toast.success("Payment successful — your policy is active!");
    setStep(5);
  });

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const values = inputs || {
    age: params.get("age") || Math.max(30, policy.min_age),
    members: Number(params.get("members")) || 1,
    coverageAmount: Number(params.get("cover")) || policy.coverage_amount,
  };

  const goNominee = () => {
    if (nominee.name.trim().length < 2) return setStepError("Please enter the nominee's full name.");
    setStepError("");
    setStep(2);
  };

  const confirmPurchase = async () => {
    setCreating(true);
    setStepError("");
    try {
      const created = await purchasePolicy({
        policy_id: policy.id,
        age: Number(values.age),
        members: Number(values.members),
        coverage_amount: values.coverageAmount,
        nominee_name: nominee.name.trim(),
        nominee_relation: nominee.relation,
      });
      setPurchase(created);
      setStep(3);
    } catch (err) {
      setStepError(getErrorMessage(err));
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="wizard">
      <Link className="text-link back-link" to={`/client/policies/${policy.id}`}><Icon name="back" size={15} /> Back to plan</Link>
      <div className="wizard-head">
        <span className="cat-icon"><Icon name={CATEGORY_ICONS[policy.category]} size={22} /></span>
        <div>
          <h1>{policy.name}</h1>
          <p className="muted">{policy.category} insurance · {durationLabel(policy.duration_months)}</p>
        </div>
      </div>
      <StepIndicator steps={STEPS} current={step} />

      <div className="wizard-body">
        <section className="card wizard-main">
          {step === 0 && (
            <>
              <h2>Customise your plan</h2>
              <QuoteCalculator policy={policy} value={values} onChange={setInputs} onQuote={setQuote} />
              <div className="wizard-actions">
                <span />
                <button type="button" className="btn btn-primary" disabled={!quote} onClick={() => setStep(1)}>
                  Continue <Icon name="arrow" size={16} />
                </button>
              </div>
            </>
          )}

          {step === 1 && (
            <>
              <h2>Policy holder & nominee</h2>
              <div className="info-box">
                <Icon name="user" size={18} />
                <div>
                  <strong>{user.full_name}</strong>
                  <small className="muted">{user.email} · Policy holder</small>
                </div>
              </div>
              <p className="muted small">The nominee receives the benefit if something happens to the policy holder.</p>
              <FormField label="Nominee full name" id="nominee-name" value={nominee.name}
                onChange={(e) => setNominee({ ...nominee, name: e.target.value })} />
              <FormField label="Relationship" id="nominee-relation" as="select" value={nominee.relation}
                onChange={(e) => setNominee({ ...nominee, relation: e.target.value })}>
                {RELATIONS.map((r) => <option key={r} value={r}>{r}</option>)}
              </FormField>
              <Alert>{stepError}</Alert>
              <div className="wizard-actions">
                <button type="button" className="btn btn-ghost" onClick={() => setStep(0)}>Back</button>
                <button type="button" className="btn btn-primary" onClick={goNominee}>Continue <Icon name="arrow" size={16} /></button>
              </div>
            </>
          )}

          {step === 2 && (
            <>
              <h2>Review your details</h2>
              <dl className="details review-list">
                <dt>Plan</dt><dd>{policy.name}</dd>
                <dt>Sum insured</dt><dd>{formatCurrency(quote.coverage_amount)}</dd>
                <dt>Age of eldest insured</dt><dd>{quote.age}</dd>
                {policy.category === "Health" && (<><dt>Members covered</dt><dd>{quote.members}</dd></>)}
                <dt>Policy term</dt><dd>{durationLabel(policy.duration_months)}</dd>
                <dt>Policy holder</dt><dd>{user.full_name}</dd>
                <dt>Nominee</dt><dd>{nominee.name} ({nominee.relation})</dd>
              </dl>
              <label className="checkbox">
                <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
                I confirm the details are correct and accept the policy terms and exclusions.
              </label>
              <Alert>{stepError}</Alert>
              <div className="wizard-actions">
                <button type="button" className="btn btn-ghost" onClick={() => setStep(1)}>Back</button>
                <button type="button" className="btn btn-primary" disabled={!agreed || creating} onClick={confirmPurchase}>
                  {creating ? "Please wait..." : <>Continue to documents <Icon name="arrow" size={16} /></>}
                </button>
              </div>
            </>
          )}

          {step === 3 && purchase && (
            <>
              <h2>Verify your identity</h2>
              <p className="muted small">
                Policy <strong>{purchase.policy_number}</strong> is reserved. Our automatic check reads your document
                and compares it with your profile — you only pay after it is verified.
              </p>
              <KycUpload purchaseId={purchase.id} onDecision={(v) => setKycDecision(v.decision)} />
              {kycDecision === "APPROVED" && (
                <div className="wizard-actions">
                  <span />
                  <button type="button" className="btn btn-primary" onClick={() => setStep(4)}>
                    Continue to payment <Icon name="arrow" size={16} />
                  </button>
                </div>
              )}
              {kycDecision === "MANUAL_REVIEW" && (
                <div className="wizard-actions">
                  <span className="muted small">We will notify you when the check is done — then pay from My Policies.</span>
                  <button type="button" className="btn btn-primary" onClick={() => navigate("/client/my-policies")}>
                    Go to My Policies
                  </button>
                </div>
              )}
            </>
          )}

          {step === 4 && purchase && (
            <>
              <h2>Payment</h2>
              <p className="muted small">
                Policy <strong>{purchase.policy_number}</strong> is reserved. If you leave now, you can pay later from
                <Link to="/client/my-policies"> My Policies</Link>.
              </p>
              <PaymentForm amount={purchase.premium} busy={busy} error={payError} onPay={(d) => pay(purchase.id, d)} />
            </>
          )}

          {step === 5 && purchase && (
            <div className="success-panel">
              <span className="success-icon"><Icon name="tick" size={40} strokeWidth={2.5} /></span>
              <h2>You're covered!</h2>
              <p className="muted">Your policy is active. A confirmation has been added to your notifications.</p>
              <dl className="details review-list">
                <dt>Policy number</dt><dd>{purchase.policy_number}</dd>
                <dt>Valid</dt><dd>{formatDate(purchase.start_date)} – {formatDate(purchase.end_date)}</dd>
                <dt>Premium paid</dt><dd>{formatCurrency(purchase.premium)}</dd>
                <dt>Transaction</dt><dd>{purchase.transaction_id}</dd>
              </dl>
              <div className="wizard-actions center">
                <button type="button" className="btn btn-ghost" onClick={() => downloadPolicyCertificate(purchase, user)}>
                  <Icon name="download" size={16} /> Download certificate
                </button>
                <button type="button" className="btn btn-primary" onClick={() => navigate("/client/my-policies")}>
                  Go to My Policies
                </button>
              </div>
            </div>
          )}
        </section>

        {step < 5 && (
          <aside className="card wizard-summary">
            <h3>Order summary</h3>
            <p className="muted small">{policy.name}</p>
            {quote ? (
              <dl>
                <dt>Sum insured</dt><dd>{formatCurrency(quote.coverage_amount)}</dd>
                <dt>Base premium</dt><dd>{formatCurrency(quote.base_premium)}</dd>
                {quote.age_loading > 0 && (<><dt>Age loading</dt><dd>{formatCurrency(quote.age_loading)}</dd></>)}
                {quote.member_loading > 0 && (<><dt>Family members</dt><dd>{formatCurrency(quote.member_loading)}</dd></>)}
                <dt>GST (18%)</dt><dd>{formatCurrency(quote.gst)}</dd>
              </dl>
            ) : (
              <p className="muted small">Your price will appear here.</p>
            )}
            <div className="quote-total">
              <span>Total</span>
              <strong>{formatCurrency(purchase?.premium ?? quote?.total_premium ?? 0)}</strong>
            </div>
            <ul className="trust-list small">
              <li><Icon name="lock" size={14} /> Secure checkout</li>
              <li><Icon name="file" size={14} /> Instant policy certificate</li>
              <li><Icon name="refresh" size={14} /> Easy online renewal</li>
            </ul>
          </aside>
        )}
      </div>
    </div>
  );
}
