import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import { getPublicPolicies } from "../services/policyService";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import { formatCompactCurrency, formatCurrency } from "../utils/format";

const CATEGORY_TEXT = {
  Health: "Hospital bills, surgeries and check-ups for your family.",
  Life: "Secure your family's future if the unexpected happens.",
  Motor: "Cars and two-wheelers against accidents and theft.",
  Home: "Your home and belongings against fire, theft and floods.",
  Travel: "Medical emergencies and lost baggage abroad.",
};

const WHY = [
  { icon: "scales", title: "Fair & transparent", text: "Clear terms, no hidden clauses. Every claim decision comes with a reason." },
  { icon: "clock", title: "Fast claim decisions", text: "Track your claim online at every step — from review to settlement." },
  { icon: "lock", title: "Secure by design", text: "Encrypted passwords, secure sessions and strict access controls." },
  { icon: "calculator", title: "Instant quotes", text: "See your exact premium, with GST, before you buy. No phone calls." },
];

const CLAIM_STEPS = [
  { icon: "file", title: "File online", text: "Describe what happened in a two-minute form." },
  { icon: "upload", title: "Upload proof", text: "Attach bills, reports or photos (PDF, JPG, PNG)." },
  { icon: "gavel", title: "Fair review", text: "An officer reviews it and decides, with remarks." },
  { icon: "wallet", title: "Get paid", text: "Approved amounts are settled to your bank account." },
];

const FAQ = [
  ["How is my premium calculated?", "Your premium depends on the plan, the sum insured you choose, the age of the eldest insured person and, for health plans, how many family members are covered. 18% GST is added. The quote calculator shows the full breakdown."],
  ["Can I buy a policy completely online?", "Yes. Choose a plan, enter your details and nominee, review, and pay. Your policy certificate is available to download immediately."],
  ["How do I renew my policy?", "Renewal opens 30 days before expiry. You'll see a reminder on your dashboard; one click creates the renewal, which starts the day after your current policy ends."],
  ["Can a claim be partially approved?", "Yes. If some expenses aren't covered (for example, room rent above the limit), the claim officer approves the eligible amount and explains the deduction."],
  ["Is this a real insurance company?", "No — SecureLife is a demonstration application. Payments are simulated and no real policies are issued."],
];

export default function HomePage() {
  const navigate = useNavigate();
  const { data: policies } = useFetch(getPublicPolicies);
  const [finder, setFinder] = useState("Health");
  const [openFaq, setOpenFaq] = useState(0);

  const list = policies || [];
  const fromPrice = (category) => {
    const prices = list.filter((p) => p.category === category).map((p) => p.premium);
    return prices.length ? Math.min(...prices) : null;
  };
  const featured = [...list].sort((a, b) => a.premium - b.premium).slice(0, 3);

  return (
    <>
      {/* ---------- Hero ---------- */}
      <section className="home-hero">
        <div className="home-hero-inner">
          <div className="home-hero-text">
            <span className="eyebrow">Trusted protection for every stage of life</span>
            <h1>Insurance that's fair,<br />clear and on your side.</h1>
            <p>Compare plans, see your exact price instantly, buy in minutes and track every claim online.</p>
            <div className="hero-actions">
              <Link className="btn btn-accent" to="/plans">Explore plans <Icon name="arrow" size={16} /></Link>
              <a className="btn btn-outline-light" href="#claims">How claims work</a>
            </div>
            <ul className="hero-points">
              <li><Icon name="tick" size={16} strokeWidth={2.5} /> Instant online quotes</li>
              <li><Icon name="tick" size={16} strokeWidth={2.5} /> Paperless claims</li>
              <li><Icon name="tick" size={16} strokeWidth={2.5} /> Download your policy instantly</li>
            </ul>
          </div>

          <div className="finder card">
            <h2>Find the right cover</h2>
            <p className="muted small">What would you like to protect?</p>
            <div className="finder-options">
              {Object.keys(CATEGORY_ICONS).map((c) => (
                <button type="button" key={c} className={`finder-option ${finder === c ? "active" : ""}`} onClick={() => setFinder(c)}>
                  <Icon name={CATEGORY_ICONS[c]} size={22} />
                  {c}
                </button>
              ))}
            </div>
            <p className="finder-price">
              {fromPrice(finder) ? <>Plans from <strong>{formatCurrency(fromPrice(finder))}</strong></> : "Loading prices..."}
            </p>
            <button type="button" className="btn btn-primary btn-block" onClick={() => navigate(`/plans?category=${finder}`)}>
              View {finder.toLowerCase()} plans
            </button>
          </div>
        </div>
      </section>

      {/* ---------- Categories ---------- */}
      <section className="home-section">
        <div className="section-head">
          <span className="eyebrow">Our insurance</span>
          <h2>Cover for everything that matters</h2>
        </div>
        <div className="category-grid">
          {Object.keys(CATEGORY_ICONS).map((c) => (
            <Link key={c} to={`/plans?category=${c}`} className="card category-card">
              <span className="cat-icon large"><Icon name={CATEGORY_ICONS[c]} size={26} /></span>
              <h3>{c} insurance</h3>
              <p className="muted">{CATEGORY_TEXT[c]}</p>
              <span className="text-link">
                {fromPrice(c) ? `From ${formatCurrency(fromPrice(c))}` : "View plans"} <Icon name="arrow" size={14} />
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* ---------- Featured plans ---------- */}
      {featured.length > 0 && (
        <section className="home-section alt">
          <div className="section-head">
            <span className="eyebrow">Popular choices</span>
            <h2>Plans our customers love</h2>
          </div>
          <div className="policy-grid">
            {featured.map((p) => (
              <article key={p.id} className="card policy-card">
                <div className="policy-card-top">
                  <span className="cat-icon"><Icon name={CATEGORY_ICONS[p.category]} size={20} /></span>
                  <span className="tag">{p.category}</span>
                </div>
                <h3>{p.name}</h3>
                <p className="muted">{p.description}</p>
                <div className="price-row">
                  <div><small className="muted">Cover</small><strong>{formatCompactCurrency(p.coverage_amount)}</strong></div>
                  <div><small className="muted">From</small><strong>{formatCurrency(p.premium)}</strong></div>
                </div>
                <Link className="btn btn-primary btn-block" to={`/plans/${p.id}`}>View plan</Link>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* ---------- Why us ---------- */}
      <section className="home-section" id="why">
        <div className="section-head">
          <span className="eyebrow">Why SecureLife</span>
          <h2>Built on fairness and trust</h2>
        </div>
        <div className="why-grid">
          {WHY.map((w) => (
            <div key={w.title} className="why-item">
              <span className="stat-icon"><Icon name={w.icon} size={20} /></span>
              <h3>{w.title}</h3>
              <p className="muted">{w.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- Claims process ---------- */}
      <section className="home-section dark" id="claims">
        <div className="section-head">
          <span className="eyebrow">Claims made simple</span>
          <h2>Four steps from incident to settlement</h2>
        </div>
        <ol className="process">
          {CLAIM_STEPS.map((s, i) => (
            <li key={s.title}>
              <span className="process-num">{i + 1}</span>
              <Icon name={s.icon} size={26} />
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- FAQ ---------- */}
      <section className="home-section" id="faq">
        <div className="section-head">
          <span className="eyebrow">Questions?</span>
          <h2>Frequently asked questions</h2>
        </div>
        <div className="faq">
          {FAQ.map(([question, answer], i) => (
            <div key={question} className={`faq-item ${openFaq === i ? "open" : ""}`}>
              <button type="button" onClick={() => setOpenFaq(openFaq === i ? -1 : i)} aria-expanded={openFaq === i}>
                {question}
                <Icon name="chevron" size={18} />
              </button>
              {openFaq === i && <p>{answer}</p>}
            </div>
          ))}
        </div>
      </section>

      {/* ---------- Call to action ---------- */}
      <section className="cta-band">
        <h2>Ready to get protected?</h2>
        <p>Create your free account and buy your first policy in under five minutes.</p>
        <div className="hero-actions">
          <Link className="btn btn-accent" to="/register">Create account</Link>
          <Link className="btn btn-outline-light" to="/plans">Browse plans</Link>
        </div>
      </section>
    </>
  );
}
