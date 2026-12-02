import { Link } from "react-router-dom";
import Icon from "../components/Icon";

// Split-screen frame for Login and Register: courthouse artwork on the left, form on the right
export default function AuthShell({ children }) {
  return (
    <div className="auth-page">
      <aside className="auth-visual">
        <Link to="/" className="auth-brand">
          <span className="brand-mark">
            <Icon name="scales" size={24} />
          </span>
          SecureLife Insurance
        </Link>
        <div className="auth-quote">
          <h2>Protection you can trust.<br />Fairness you deserve.</h2>
          <p>Transparent policies, honest claims and every decision on record.</p>
          <ul>
            <li><Icon name="shield" size={18} /> Policies backed by clear terms</li>
            <li><Icon name="gavel" size={18} /> Claims reviewed fairly and promptly</li>
            <li><Icon name="landmark" size={18} /> Secure, regulated and accountable</li>
          </ul>
        </div>
      </aside>
      <main className="auth-main">
        <Link to="/" className="text-link back-home"><Icon name="back" size={15} /> Back to website</Link>
        {children}
      </main>
    </div>
  );
}
