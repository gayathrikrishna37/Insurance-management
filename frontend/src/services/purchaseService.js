// Purchase Service API calls (backend: /api/purchases)
import api from "./api";

// data = { policy_id, age, members, coverage_amount, nominee_name, nominee_relation }
export const purchasePolicy = (data) => api.post("/purchases", data).then((r) => r.data);
export const getMyPurchases = () => api.get("/purchases/my").then((r) => r.data);
export const renewPurchase = (id) => api.post(`/purchases/${id}/renew`).then((r) => r.data);

// ---- KYC documents (checked by AI before payment) ----
// What documents a purchase needs + the latest decision (client: own purchases; admin: any)
export const getVerification = (id) => api.get(`/purchases/${id}/verification`).then((r) => r.data);

// files = { id_proof: File, vehicle_rc?: File }. The AI reads them, so this takes ~5-15 seconds.
export const uploadKycDocuments = (id, files) => {
  const form = new FormData();
  Object.entries(files).forEach(([slot, file]) => file && form.append(slot, file));
  return api.post(`/purchases/${id}/documents`, form).then((r) => r.data);
};

// Downloads need the JWT, so we fetch the file as a "blob" and open it in a new tab
export const openKycDocument = async (doc) => {
  const response = await api.get(`/purchases/documents/${doc.id}/download`, { responseType: "blob" });
  const url = URL.createObjectURL(response.data);
  window.open(url, "_blank", "noopener");
  setTimeout(() => URL.revokeObjectURL(url), 60000);
};

// Admin
export const getVerifications = () => api.get("/purchases/verifications").then((r) => r.data);
export const overrideVerification = (id, decision, remarks) =>
  api.patch(`/purchases/${id}/verification`, { decision, remarks: remarks || null }).then((r) => r.data);
export const getAllPurchases = (userId) =>
  api.get("/purchases", { params: userId ? { user_id: userId } : {} }).then((r) => r.data);
export const getPurchaseStats = () => api.get("/purchases/stats").then((r) => r.data);
