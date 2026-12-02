import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import usePlanNavigation from "./usePlanNavigation";
import { getPublicPolicies } from "../services/policyService";
import PageHeader from "../components/PageHeader";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { durationLabel, formatCompactCurrency, formatCurrency } from "../utils/format";

const CATEGORIES = ["All", "Health", "Life", "Motor", "Home", "Travel"];
const MAX_COMPARE = 3;

// Browse all plans: filter by category, search, sort, tick up to 3 to compare.
export default function PlanCatalog() {
  const { data: policies, loading, error } = useFetch(getPublicPolicies);
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const { base, buy } = usePlanNavigation();
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("popular");
  const [compare, setCompare] = useState([]);
  const category = params.get("category") || "All";

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const term = search.trim().toLowerCase();
  let visible = policies.filter(
    (p) => (category === "All" || p.category === category) &&
      (!term || p.name.toLowerCase().includes(term) || p.description.toLowerCase().includes(term))
  );
  if (sortBy === "price") visible = [...visible].sort((a, b) => a.premium - b.premium);
  if (sortBy === "cover") visible = [...visible].sort((a, b) => b.coverage_amount - a.coverage_amount);

  const toggleCompare = (id) =>
    setCompare((list) => (list.includes(id) ? list.filter((x) => x !== id) : list.length < MAX_COMPARE ? [...list, id] : list));

  return (
    <div className={base === "/plans" ? "public-section" : ""}>
      <PageHeader title="Insurance plans" subtitle="Compare cover, check prices instantly and buy online in minutes." />

      <div className="catalog-bar">
        <div className="chips">
          {CATEGORIES.map((c) => (
            <button
              type="button"
              key={c}
              className={`chip ${c === category ? "chip-active" : ""}`}
              onClick={() => setParams(c === "All" ? {} : { category: c })}
            >
              {c !== "All" && <Icon name={CATEGORY_ICONS[c]} size={15} />} {c}
            </button>
          ))}
        </div>
        <div className="catalog-tools">
          <label className="search-box">
            <Icon name="search" size={16} />
            <input placeholder="Search plans" value={search} onChange={(e) => setSearch(e.target.value)} />
          </label>
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} aria-label="Sort plans">
            <option value="popular">Sort: Recommended</option>
            <option value="price">Sort: Lowest price</option>
            <option value="cover">Sort: Highest cover</option>
          </select>
        </div>
      </div>

      {visible.length === 0 ? (
        <div className="card empty">No plans match your search.</div>
      ) : (
        <div className="policy-grid">
          {visible.map((policy) => (
            <article className="card policy-card" key={policy.id}>
              <div className="policy-card-top">
                <span className="cat-icon"><Icon name={CATEGORY_ICONS[policy.category]} size={20} /></span>
                <span className="tag">{policy.category}</span>
              </div>
              <h3>{policy.name}</h3>
              <p className="muted">{policy.description}</p>
              <ul className="mini-list">
                {policy.covered.slice(0, 3).map((item) => (
                  <li key={item}><Icon name="tick" size={14} strokeWidth={2.5} /> {item}</li>
                ))}
              </ul>
              <div className="price-row">
                <div>
                  <small className="muted">Cover</small>
                  <strong>{formatCompactCurrency(policy.coverage_amount)}</strong>
                </div>
                <div>
                  <small className="muted">From</small>
                  <strong>{formatCurrency(policy.premium)}<small className="muted">/{durationLabel(policy.duration_months).replace(/^1 /, "")}</small></strong>
                </div>
              </div>
              <label className="compare-check">
                <input
                  type="checkbox"
                  checked={compare.includes(policy.id)}
                  disabled={!compare.includes(policy.id) && compare.length >= MAX_COMPARE}
                  onChange={() => toggleCompare(policy.id)}
                />
                Add to compare
              </label>
              <div className="card-actions">
                <Link className="btn btn-ghost" to={`${base}/${policy.id}`}>Details</Link>
                <button type="button" className="btn btn-primary" onClick={() => buy(policy.id)}>Buy now</button>
              </div>
            </article>
          ))}
        </div>
      )}

      {compare.length > 0 && (
        <div className="compare-bar">
          <span><Icon name="columns" size={18} /> {compare.length} of {MAX_COMPARE} plans selected</span>
          <div>
            <button type="button" className="btn btn-outline-light btn-sm" onClick={() => setCompare([])}>Clear</button>
            <button
              type="button"
              className="btn btn-accent btn-sm"
              disabled={compare.length < 2}
              onClick={() => navigate(`${base}/compare?ids=${compare.join(",")}`)}
            >
              Compare now
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
