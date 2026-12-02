import { useState } from "react";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { createTicket, getMyTickets } from "../services/notificationService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import FormField from "../components/FormField";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatDateTime } from "../utils/format";

const CATEGORIES = ["Policy", "Payment", "Claim", "Account", "Other"];
const EMPTY = { category: "Policy", subject: "", message: "" };

// Client help desk: raise a question and see the admin's reply
export default function SupportPage() {
  const toast = useToast();
  const { data: tickets, loading, error, reload } = useFetch(getMyTickets);
  const [form, setForm] = useState(EMPTY);
  const [formError, setFormError] = useState("");
  const [sending, setSending] = useState(false);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.subject.trim().length < 5) return setFormError("Subject must be at least 5 characters.");
    if (form.message.trim().length < 10) return setFormError("Please describe your question (at least 10 characters).");
    setFormError("");
    setSending(true);
    try {
      await createTicket(form);
      setForm(EMPTY);
      toast.success("Request sent — our team will reply soon");
      reload();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      <PageHeader title="Help & Support" subtitle="Ask us anything about your policies, payments or claims" />
      <div className="dash-grid">
        <section>
          {loading && <Loader variant="inline" />}
          {error && <Alert>{error}</Alert>}
          {tickets && tickets.length === 0 && (
            <div className="card empty"><Icon name="message" size={36} strokeWidth={1.2} /><p>No support requests yet.</p></div>
          )}
          {tickets?.map((t) => (
            <article key={t.id} className="card ticket">
              <header>
                <div>
                  <span className="tag">{t.category}</span>
                  <h3>{t.subject}</h3>
                  <small className="muted">#{t.id} · {formatDateTime(t.created_at)}</small>
                </div>
                <StatusBadge status={t.status} />
              </header>
              <p>{t.message}</p>
              {t.admin_reply && (
                <div className="reply">
                  <strong><Icon name="message" size={14} /> SecureLife support</strong>
                  <p>{t.admin_reply}</p>
                </div>
              )}
            </article>
          ))}
        </section>

        <form className="card" onSubmit={handleSubmit}>
          <h2><Icon name="plus" size={20} /> New request</h2>
          <Alert>{formError}</Alert>
          <FormField label="Topic" id="category" name="category" as="select" value={form.category} onChange={handleChange}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </FormField>
          <FormField label="Subject" id="subject" name="subject" required value={form.subject} onChange={handleChange} />
          <FormField label="Message" id="message" name="message" as="textarea" rows="5" required value={form.message} onChange={handleChange} />
          <button type="submit" className="btn btn-primary btn-block" disabled={sending}>{sending ? "Sending..." : "Send request"}</button>
          <p className="muted small center"><Icon name="phone" size={13} /> Urgent? Call 1800-000-0000 (demo)</p>
        </form>
      </div>
    </>
  );
}
