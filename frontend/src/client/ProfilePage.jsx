import { useEffect, useState } from "react";
import useAuth from "../hooks/useAuth";
import useFetch from "../hooks/useFetch";
import useToast from "../hooks/useToast";
import { changePassword, getMyProfile, updateMyProfile } from "../services/userService";
import { getErrorMessage } from "../services/api";
import PageHeader from "../components/PageHeader";
import FormField from "../components/FormField";
import Icon from "../components/Icon";
import Loader from "../components/Loader";
import Alert from "../components/Alert";
import { formatDate } from "../utils/format";

const EMPTY_PASSWORDS = { current: "", next: "", confirm: "" };

export default function ProfilePage() {
  const { updateUser } = useAuth();
  const toast = useToast();
  const { data: profile, loading, error } = useFetch(getMyProfile);
  const [form, setForm] = useState({ full_name: "", phone: "", address: "" });
  const [saving, setSaving] = useState(false);
  const [passwords, setPasswords] = useState(EMPTY_PASSWORDS);
  const [pwError, setPwError] = useState("");
  const [pwSaving, setPwSaving] = useState(false);

  // Copy the loaded profile into the form once it arrives
  useEffect(() => {
    if (profile) setForm({ full_name: profile.full_name, phone: profile.phone || "", address: profile.address || "" });
  }, [profile]);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await updateMyProfile({ ...form, phone: form.phone || null, address: form.address || null });
      updateUser(updated);
      toast.success("Profile updated");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handlePassword = async (e) => {
    e.preventDefault();
    if (passwords.next.length < 6) return setPwError("New password must be at least 6 characters.");
    if (passwords.next !== passwords.confirm) return setPwError("New passwords do not match.");
    setPwError("");
    setPwSaving(true);
    try {
      await changePassword(passwords.current, passwords.next);
      setPasswords(EMPTY_PASSWORDS);
      toast.success("Password changed");
    } catch (err) {
      setPwError(getErrorMessage(err));
    } finally {
      setPwSaving(false);
    }
  };

  if (loading) return <Loader />;
  if (error) return <Alert>{error}</Alert>;

  return (
    <>
      <PageHeader title="My Profile" subtitle={`Member since ${formatDate(profile.created_at)}`} />
      <div className="dash-grid">
        <form className="card" onSubmit={handleSubmit}>
          <h2><Icon name="user" size={20} /> Personal details</h2>
          <FormField label="Email (cannot be changed)" id="email" value={profile.email} disabled />
          <FormField label="Full name" id="full_name" name="full_name" required minLength={2} value={form.full_name} onChange={handleChange} />
          <FormField label="Phone" id="phone" name="phone" value={form.phone} onChange={handleChange} />
          <FormField label="Address" id="address" name="address" as="textarea" rows="2" value={form.address} onChange={handleChange} />
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? "Saving..." : "Save changes"}</button>
        </form>

        <form className="card" onSubmit={handlePassword}>
          <h2><Icon name="lock" size={20} /> Change password</h2>
          <Alert>{pwError}</Alert>
          <FormField label="Current password" id="pw-current" type="password" autoComplete="current-password" required
            value={passwords.current} onChange={(e) => setPasswords({ ...passwords, current: e.target.value })} />
          <FormField label="New password" id="pw-new" type="password" autoComplete="new-password" required
            value={passwords.next} onChange={(e) => setPasswords({ ...passwords, next: e.target.value })} />
          <FormField label="Confirm new password" id="pw-confirm" type="password" autoComplete="new-password" required
            value={passwords.confirm} onChange={(e) => setPasswords({ ...passwords, confirm: e.target.value })} />
          <button type="submit" className="btn btn-primary" disabled={pwSaving}>{pwSaving ? "Updating..." : "Update password"}</button>
        </form>
      </div>
    </>
  );
}
