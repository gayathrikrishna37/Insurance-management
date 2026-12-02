import { useState } from "react";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { getAllTickets, replyTicket } from "../services/notificationService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatDateTime } from "../utils/format";

const STATUS = ["OPEN", "ANSWERED", "CLOSED"].map((s) => ({ value: s, label: s.toLowerCase() }));
const CATEGORY = ["Policy", "Payment", "Claim", "Account", "Other"].map((c) => ({ value: c, label: c }));

export default function AdminSupport() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getAllTickets);
  const [ticket, setTicket] = useState(null);
  const [reply, setReply] = useState("");
  const [close, setClose] = useState(false);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");

  const open = (t) => {
    setTicket(t);
    setReply(t.admin_reply || "");
    setClose(false);
    setFormError("");
  };

  const send = async () => {
    if (reply.trim().length < 2) return setFormError("Write a reply first.");
    setBusy(true);
    try {
      await replyTicket(ticket.id, reply.trim(), close);
      toast.success(`Reply sent to ${ticket.user_name}`);
      setTicket(null);
      reload();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const columns = [
    { key: "id", label: "#", render: (r) => `#${r.id}` },
    { key: "user_name", label: "Client" },
    { key: "category", label: "Topic" },
    { key: "subject", label: "Subject", render: (r) => <strong>{r.subject}</strong> },
    { key: "created_at", label: "Received", render: (r) => formatDateTime(r.created_at), csv: (r) => r.created_at },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      label: "",
      render: (r) => (
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => open(r)}>{r.status === "CLOSED" ? "View" : "Reply"}</button>
      ),
    },
  ];

  return (
    <>
      <PageHeader title="Support desk" subtitle="Questions from clients" />
      <div className="card">
        <DataTable
          columns={columns}
          rows={data}
          emptyText="No support requests."
          searchKeys={[(r) => r.user_name, (r) => r.subject]}
          filters={[{ key: "status", label: "Status", options: STATUS }, { key: "category", label: "Topic", options: CATEGORY }]}
          exportName="support-tickets"
        />
      </div>

      {ticket && (
        <Modal title={ticket.subject} onClose={() => !busy && setTicket(null)}>
          <p className="muted small">#{ticket.id} · {ticket.user_name} · {ticket.category} · {formatDateTime(ticket.created_at)}</p>
          <p className="description">{ticket.message}</p>
          {ticket.status === "CLOSED" ? (
            <div className="reply"><strong>Your reply</strong><p>{ticket.admin_reply}</p></div>
          ) : (
            <>
              <Alert>{formError}</Alert>
              <FormField label="Reply" id="reply" as="textarea" rows="4" value={reply} onChange={(e) => setReply(e.target.value)} />
              <label className="checkbox">
                <input type="checkbox" checked={close} onChange={(e) => setClose(e.target.checked)} /> Close the ticket after replying
              </label>
              <button type="button" className="btn btn-primary btn-block" disabled={busy} onClick={send}>{busy ? "Sending..." : "Send reply"}</button>
            </>
          )}
        </Modal>
      )}
    </>
  );
}
