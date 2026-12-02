import { useState } from "react";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { createPolicy, getPolicies, updatePolicy } from "../services/policyService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import DataTable from "../components/DataTable";
import StatusBadge from "../components/StatusBadge";
import Modal from "../components/Modal";
import FormField from "../components/FormField";
import Icon, { CATEGORY_ICONS } from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { durationLabel, formatCurrency } from "../utils/format";

const CATEGORIES = ["Health", "Life", "Motor", "Home", "Travel"];
const EMPTY_FORM = {
  name: "", category: "Health", description: "", coverage_amount: "", premium: "", duration_months: 12,
  min_age: 18, max_age: 65, covered: "", exclusions: "", is_active: true,
};
// Lists are edited as "one item per line" in a textarea
const toLines = (list) => (list || []).join("\n");
const fromLines = (text) => text.split("\n").map((s) => s.trim()).filter(Boolean);

export default function ManagePolicies() {
  const toast = useToast();
  const { data, loading, error, reload } = useFetch(getPolicies);
  const [editing, setEditing] = useState(null); // null = closed, {} = new, policy = edit
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const openForm = (policy) => {
    setEditing(policy || {});
    setForm(policy ? { ...policy, covered: toLines(policy.covered), exclusions: toLines(policy.exclusions) } : EMPTY_FORM);
    setFormError("");
  };

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm({ ...form, [name]: type === "checkbox" ? checked : value });
  };

  const toggleVisible = async (policy) => {
    try {
      await updatePolicy(policy.id, { is_active: !policy.is_active });
      toast.success(`${policy.name} is now ${policy.is_active ? "hidden" : "on sale"}`);
      reload();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (Number(form.min_age) > Number(form.max_age)) return setFormError("Minimum age cannot be above maximum age.");
    setSaving(true);
    setFormError("");
    const payload = {
      name: form.name,
      category: form.category,
      description: form.description,
      coverage_amount: Number(form.coverage_amount),
      premium: Number(form.premium),
      duration_months: Number(form.duration_months),
      min_age: Number(form.min_age),
      max_age: Number(form.max_age),
      covered: fromLines(form.covered),
      exclusions: fromLines(form.exclusions),
      is_active: form.is_active,
    };
    try {
      if (editing.id) await updatePolicy(editing.id, payload);
      else await createPolicy(payload);
      toast.success(editing.id ? "Policy updated" : "Policy created");
      setEditing(null);
      reload();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  const columns = [
    { key: "name", label: "Plan", render: (r) => <span className="cell-with-icon"><Icon name={CATEGORY_ICONS[r.category]} size={16} /> <strong>{r.name}</strong></span> },
    { key: "category", label: "Category" },
    { key: "coverage_amount", label: "Cover", render: (r) => formatCurrency(r.coverage_amount) },
    { key: "premium", label: "Base premium", render: (r) => formatCurrency(r.premium) },
    { key: "duration_months", label: "Term", render: (r) => durationLabel(r.duration_months) },
    { key: "min_age", label: "Ages", render: (r) => `${r.min_age}–${r.max_age}`, csv: (r) => `${r.min_age}-${r.max_age}` },
    {
      key: "is_active",
      label: "Status",
      render: (r) => <StatusBadge tone={r.is_active ? "green" : "gray"} label={r.is_active ? "on sale" : "hidden"} />,
      csv: (r) => (r.is_active ? "On sale" : "Hidden"),
    },
    {
      key: "action",
      label: "",
      render: (r) => (
        <div className="row-actions">
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => openForm(r)}>Edit</button>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => toggleVisible(r)}>{r.is_active ? "Hide" : "Publish"}</button>
        </div>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Insurance Plans"
        subtitle="Create, edit, publish or hide plans"
        action={<button type="button" className="btn btn-primary" onClick={() => openForm(null)}><Icon name="plus" size={16} /> Add plan</button>}
      />
      <div className="card">
        <DataTable
          columns={columns}
          rows={data}
          emptyText="No plans yet."
          searchKeys={[(r) => r.name, (r) => r.category]}
          filters={[{ key: "category", label: "Category", options: CATEGORIES.map((c) => ({ value: c, label: c })) }]}
          exportName="plans"
        />
      </div>

      {editing && (
        <Modal title={editing.id ? "Edit plan" : "New plan"} onClose={() => setEditing(null)}>
          <form onSubmit={handleSubmit}>
            <Alert>{formError}</Alert>
            <FormField label="Name" id="name" name="name" required minLength={3} value={form.name} onChange={handleChange} />
            <FormField label="Category" id="category" name="category" as="select" value={form.category} onChange={handleChange}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </FormField>
            <FormField label="Description" id="description" name="description" as="textarea" rows="2" value={form.description} onChange={handleChange} />
            <div className="grid-3">
              <FormField label="Standard cover (₹)" id="coverage_amount" name="coverage_amount" type="number" min="1" required value={form.coverage_amount} onChange={handleChange} />
              <FormField label="Base premium (₹)" id="premium" name="premium" type="number" min="1" required value={form.premium} onChange={handleChange} />
              <FormField label="Term (months)" id="duration_months" name="duration_months" type="number" min="1" max="120" required value={form.duration_months} onChange={handleChange} />
            </div>
            <div className="grid-2">
              <FormField label="Minimum age" id="min_age" name="min_age" type="number" min="0" max="100" required value={form.min_age} onChange={handleChange} />
              <FormField label="Maximum age" id="max_age" name="max_age" type="number" min="0" max="100" required value={form.max_age} onChange={handleChange} />
            </div>
            <FormField label="What's covered (one per line)" id="covered" name="covered" as="textarea" rows="4" value={form.covered} onChange={handleChange} />
            <FormField label="Exclusions (one per line)" id="exclusions" name="exclusions" as="textarea" rows="3" value={form.exclusions} onChange={handleChange} />
            <label className="checkbox">
              <input type="checkbox" name="is_active" checked={form.is_active} onChange={handleChange} /> Available for purchase
            </label>
            <button type="submit" className="btn btn-primary btn-block" disabled={saving}>{saving ? "Saving..." : "Save plan"}</button>
          </form>
        </Modal>
      )}
    </>
  );
}
