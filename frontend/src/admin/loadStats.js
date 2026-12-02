// Collects summary numbers from four services for the dashboard and reports pages
import { getUserStats } from "../services/userService";
import { getPurchaseStats } from "../services/purchaseService";
import { getPaymentSummary } from "../services/paymentService";
import { getClaimStats } from "../services/claimService";
import { getPolicies } from "../services/policyService";

export default async function loadStats() {
  const [users, purchases, payments, claims, policies] = await Promise.all([
    getUserStats(),
    getPurchaseStats(),
    getPaymentSummary(),
    getClaimStats(),
    getPolicies(),
  ]);
  return { users, purchases, payments, claims, policies };
}
