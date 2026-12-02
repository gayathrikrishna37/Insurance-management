import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import { getErrorMessage } from "../services/api";
import { landingFor } from "../routes/ProtectedRoute";
import Alert from "../components/Alert";
import FormField from "../components/FormField";
import AuthShell from "./AuthShell";

// One login page for both roles. After login, the user's role decides
// whether they go to the Client module or the Admin module.
export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(form.email, form.password);
      navigate(landingFor(user, location.search), { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (email, password) => setForm({ email, password });

  return (
    <AuthShell>
      <form className="auth-card" onSubmit={handleSubmit}>
        <h1>Welcome back</h1>
        <p className="muted">Sign in to your account to continue</p>
        <Alert>{error}</Alert>
        <FormField label="Email" id="email" name="email" type="email" required value={form.email} onChange={handleChange} />
        <FormField label="Password" id="password" name="password" type="password" required value={form.password} onChange={handleChange} />
        <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </button>
        <p className="center small">
          New customer? <Link to={`/register${location.search}`}>Create an account</Link>
        </p>
        <div className="demo-box small">
          <strong>Demo accounts</strong>
          <button type="button" className="link-btn" onClick={() => fillDemo("client@demo.com", "client123")}>
            Client: client@demo.com / client123
          </button>
          <button type="button" className="link-btn" onClick={() => fillDemo("admin@insurance.com", "admin123")}>
            Admin: admin@insurance.com / admin123
          </button>
        </div>
      </form>
    </AuthShell>
  );
}
