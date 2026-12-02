// Purchase Service API calls (backend: /api/purchases)
import api from "./api";

// data = { policy_id, age, members, coverage_amount, nominee_name, nominee_relation }
export const purchasePolicy = (data) => api.post("/purchases", data).then((r) => r.data);
export const getMyPurchases = () => api.get("/purchases/my").then((r) => r.data);
export const renewPurchase = (id) => api.post(`/purchases/${id}/renew`).then((r) => r.data);

// Admin
export const getAllPurchases = (userId) =>
  api.get("/purchases", { params: userId ? { user_id: userId } : {} }).then((r) => r.data);
export const getPurchaseStats = () => api.get("/purchases/stats").then((r) => r.data);
