import AppLayout from "./AppLayout";

const CLIENT_LINKS = [
  { to: "/client", label: "Dashboard", icon: "grid", end: true },
  { to: "/client/policies", label: "Browse Plans", icon: "shield" },
  { to: "/client/my-policies", label: "My Policies", icon: "file" },
  { to: "/client/payments", label: "Payments", icon: "wallet" },
  { to: "/client/claims", label: "Claims", icon: "gavel" },
  { to: "/client/policy-help", label: "Policy Help", icon: "scales" },
  { to: "/client/support", label: "Help & Support", icon: "message" },
  { to: "/client/profile", label: "Profile", icon: "user" },
];

export default function ClientLayout() {
  return <AppLayout links={CLIENT_LINKS} areaLabel="Client" />;
}
