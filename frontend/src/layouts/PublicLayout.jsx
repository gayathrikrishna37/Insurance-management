import { Link, NavLink, Outlet } from "react-router-dom";
import Icon from "../components/Icon";
import useAuth from "../hooks/useAuth";
import useTheme from "../hooks/useTheme";
import { homeFor } from "../routes/ProtectedRoute";

// Frame for public pages (home, plans, compare): top navigation bar + footer
export default function PublicLayout() {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="public">
      <header className="public-nav">
        <Link to="/" className="public-brand">
          <span className="brand-mark"><Icon name="scales" size={20} /></span>
          SecureLife
        </Link>
        <nav className="public-links">
          <NavLink to="/plans">Plans</NavLink>
          <a href="/#claims">Claims</a>
          <a href="/#why">Why us</a>
          <a href="/#faq">FAQ</a>
        </nav>
        <div className="public-actions">
          <button type="button" className="icon-btn" onClick={toggleTheme} aria-label="Toggle dark mode">
            <Icon name={theme === "dark" ? "sun" : "moon"} size={18} />
          </button>
          {user ? (
            <Link className="btn btn-primary btn-sm" to={homeFor(user)}>Go to dashboard</Link>
          ) : (
            <>
              <Link className="btn btn-ghost btn-sm" to="/login">Log in</Link>
              <Link className="btn btn-accent btn-sm" to="/register">Get started</Link>
            </>
          )}
        </div>
      </header>

      <Outlet />

      <footer className="public-footer">
        <div className="footer-grid">
          <div>
            <div className="public-brand light">
              <span className="brand-mark"><Icon name="scales" size={20} /></span>
              SecureLife Insurance
            </div>
            <p>Protection you can trust. Fairness you deserve.</p>
          </div>
          <div>
            <h4>Insurance</h4>
            <Link to="/plans?category=Health">Health</Link>
            <Link to="/plans?category=Life">Life</Link>
            <Link to="/plans?category=Motor">Motor</Link>
            <Link to="/plans?category=Home">Home</Link>
            <Link to="/plans?category=Travel">Travel</Link>
          </div>
          <div>
            <h4>Customers</h4>
            <Link to="/login">My account</Link>
            <Link to="/client/claims">File a claim</Link>
            <Link to="/client/support">Support</Link>
          </div>
          <div>
            <h4>Contact</h4>
            <span><Icon name="phone" size={14} /> 1800-000-0000 (demo)</span>
            <span><Icon name="mail" size={14} /> support@securelife.demo</span>
          </div>
        </div>
        <p className="footer-note">© {new Date().getFullYear()} SecureLife — a demo application. Not a real insurance company.</p>
      </footer>
    </div>
  );
}
