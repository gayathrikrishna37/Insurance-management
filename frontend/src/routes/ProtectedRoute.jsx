import { Navigate, Outlet, useLocation } from "react-router-dom";
import useAuth from "../hooks/useAuth";

// Where each role lands after login
export const homeFor = (user) => (user?.role === "admin" ? "/admin" : "/client");

// After login, go back to the page the user wanted (?next=...) — but only if it belongs to
// their own area. This blocks "open redirects" to other websites.
export const landingFor = (user, search) => {
  const next = new URLSearchParams(search).get("next");
  const home = homeFor(user);
  return next && (next === home || next.startsWith(`${home}/`)) ? next : home;
};

// Only lets users with the right role through; others are redirected.
// Visitors who are not logged in go to /login and come back here afterwards (?next=...).
export default function ProtectedRoute({ role }) {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace />;
  if (user.role !== role) return <Navigate to={homeFor(user)} replace />;
  return <Outlet />;
}
