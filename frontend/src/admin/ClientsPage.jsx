import { Link } from "react-router-dom";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { getClients, setClientStatus } from "../services/userService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatDate } from "../utils/format";

const STATUS_FILTER = {
  key: "is_active",
  label: "Status",
  options: [{ value: "true", label: "Active" }, { value: "false", label: "Disabled" }],
};

export default function ClientsPage() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getClients);

  const toggle = async (client) => {
    try {
      await setClientStatus(client.id, !client.is_active);
      toast.success(`${client.full_name} ${client.is_active ? "deactivated" : "activated"}`);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const columns = [
    { key: "id", label: "ID" },
    { key: "full_name", label: "Name", render: (r) => <Link to={`/admin/clients/${r.id}`}><strong>{r.full_name}</strong></Link> },
    { key: "email", label: "Email" },
    { key: "phone", label: "Phone", render: (r) => r.phone || "—" },
    { key: "created_at", label: "Joined", render: (r) => formatDate(r.created_at) },
    {
      key: "is_active",
      label: "Status",
      render: (r) => <StatusBadge tone={r.is_active ? "green" : "red"} label={r.is_active ? "active" : "disabled"} />,
      csv: (r) => (r.is_active ? "Active" : "Disabled"),
    },
    {
      key: "action",
      label: "",
      render: (r) => (
        <div className="row-actions">
          <Link className="btn btn-ghost btn-sm" to={`/admin/clients/${r.id}`}><Icon name="eye" size={14} /> View</Link>
          <button type="button" className={`btn btn-sm ${r.is_active ? "btn-danger" : "btn-ghost"}`} onClick={() => toggle(r)}>
            {r.is_active ? "Deactivate" : "Activate"}
          </button>
        </div>
      ),
    },
  ];

  return (
    <>
      <PageHeader title="Clients" subtitle="Registered customers" />
      <div className="card">
        <DataTable
          columns={columns}
          rows={data}
          emptyText="No clients found."
          searchKeys={[(r) => r.full_name, (r) => r.email, (r) => r.phone]}
          filters={[STATUS_FILTER]}
          exportName="clients"
        />
      </div>
    </>
  );
}
