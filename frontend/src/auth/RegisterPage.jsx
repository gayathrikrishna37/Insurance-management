import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import { getErrorMessage } from "../services/api";
import { register } from "../services/userService";
import { landingFor } from "../routes/ProtectedRoute";
import Alert from "../components/Alert";
import FormField from "../components/FormField";
import AuthShell from "./AuthShell";

// Client self-registration. Admin accounts are never created here.
export default function RegisterPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirm: "", phone: "", address: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.password.length < 6) return setError("Password must be at least 6 characters.");
    if (form.password !== form.confirm) return setError("Passwords do not match.");
    setError("");
    setSubmitting(true);
    try {
      const { confirm, ...data } = form;
      await register({ ...data, phone: data.phone || null, address: data.address || null });
      const user = await login(form.email, form.password);
      navigate(landingFor(user, location.search), { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell>
      <form className="auth-card" onSubmit={handleSubmit}>
        <h1>Create account</h1>
        <p className="muted">Register as a SecureLife customer</p>
        <Alert>{error}</Alert>
        <FormField label="Full name" id="full_name" name="full_name" required value={form.full_name} onChange={handleChange} />
        <FormField label="Email" id="email" name="email" type="email" required value={form.email} onChange={handleChange} />
        <div className="grid-2">
          <FormField label="Password" id="password" name="password" type="password" required value={form.password} onChange={handleChange} />
          <FormField label="Confirm password" id="confirm" name="confirm" type="password" required value={form.confirm} onChange={handleChange} />
        </div>
        <FormField label="Phone (optional)" id="phone" name="phone" value={form.phone} onChange={handleChange} />
        <FormField label="Address (optional)" id="address" name="address" value={form.address} onChange={handleChange} />
        <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? "Creating account..." : "Register"}
        </button>
        <p className="center small">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </form>
    </AuthShell>
  );
}
