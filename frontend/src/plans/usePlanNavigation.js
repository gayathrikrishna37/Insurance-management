import { useLocation, useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import useToast from "../hooks/useToast";

// The plan pages are shown in two places: the public website (/plans/...) and inside
// the client portal (/client/policies/...). This hook gives the right links for each.
export default function usePlanNavigation() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const toast = useToast();
  const base = pathname.startsWith("/client") ? "/client/policies" : "/plans";

  // "Buy now": clients go to the purchase wizard; visitors log in first; admins cannot buy
  const buy = (policyId, query = "") => {
    const target = `/client/buy/${policyId}${query}`;
    if (user?.role === "client") navigate(target);
    else if (user?.role === "admin") toast.info("Admins cannot buy policies. Log in as a client to purchase.");
    else navigate(`/login?next=${encodeURIComponent(target)}`);
  };

  return { base, buy };
}
