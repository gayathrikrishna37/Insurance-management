// Payment Service API calls (backend: /api/payments) — payments are simulated
import api from "./api";

// data = { purchase_id, method, card_last4 | upi_id | bank }
export const makePayment = (data) => api.post("/payments", data).then((r) => r.data);
export const getMyPayments = () => api.get("/payments/my").then((r) => r.data);

// Admin
export const getAllPayments = (userId) =>
  api.get("/payments", { params: userId ? { user_id: userId } : {} }).then((r) => r.data);
export const refundPayment = (id) => api.patch(`/payments/${id}/refund`).then((r) => r.data);
export const getPaymentSummary = () => api.get("/payments/summary").then((r) => r.data);
