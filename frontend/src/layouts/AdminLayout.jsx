import AppLayout from "./AppLayout";

const ADMIN_LINKS = [
  { to: "/admin", label: "Dashboard", icon: "grid", end: true },
  { to: "/admin/clients", label: "Clients", icon: "users" },
  { to: "/admin/policies", label: "Policies", icon: "shield" },
  { to: "/admin/purchases", label: "Purchases", icon: "cart" },
  { to: "/admin/verifications", label: "KYC Verification", icon: "check" },
  { to: "/admin/payments", label: "Payments", icon: "wallet" },
  { to: "/admin/claims", label: "Claims", icon: "gavel" },
  { to: "/admin/support", label: "Support", icon: "message" },
  { to: "/admin/reports", label: "Reports", icon: "chart" },
  { to: "/admin/knowledge", label: "Knowledge Base", icon: "file" },
  { to: "/admin/activity", label: "Activity Log", icon: "list" },
];

export default function AdminLayout() {
  return <AppLayout links={ADMIN_LINKS} areaLabel="Admin" />;
}
