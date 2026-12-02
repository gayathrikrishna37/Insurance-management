import useFetch from "../hooks/useFetch";
import { getActivityLog } from "../services/notificationService";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatDateTime, titleCase } from "../utils/format";

const ROLE = [{ value: "admin", label: "Admin" }, { value: "client", label: "Client" }];
const ENTITY = ["claim", "payment", "purchase", "policy", "user", "ticket"].map((e) => ({ value: e, label: titleCase(e) }));

const columns = [
  { key: "created_at", label: "When", render: (r) => formatDateTime(r.created_at), csv: (r) => r.created_at },
  { key: "actor_name", label: "Who", render: (r) => <><strong>{r.actor_name}</strong> <StatusBadge tone={r.actor_role === "admin" ? "blue" : "gray"} label={r.actor_role} /></> },
  { key: "action_name", label: "Action", render: (r) => titleCase(r.action_name) },
  { key: "entity", label: "Record", render: (r) => `${titleCase(r.entity)}${r.entity_id ? ` #${r.entity_id}` : ""}` },
  { key: "details", label: "Details", render: (r) => r.details || "—" },
];

// Audit trail: every important action, who did it and when
export default function ActivityLogPage() {
  const { data, loading, error } = useFetch(getActivityLog);
  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;
  // DataTable reserves the column key "action" for buttons, so the action name gets its own key
  const rows = data.map((r) => ({ ...r, action_name: r.action }));
  return (
    <>
      <PageHeader title="Activity log" subtitle="Audit trail of client and admin actions (latest 300)" />
      <div className="card">
        <DataTable
          columns={columns}
          rows={rows}
          emptyText="No activity yet."
          searchKeys={[(r) => r.actor_name, (r) => r.action_name, (r) => r.details]}
          filters={[
            { key: "actor_role", label: "Role", options: ROLE },
            { key: "entity", label: "Record", options: ENTITY },
          ]}
          exportName="activity-log"
          pageSize={15}
        />
      </div>
    </>
  );
}
