// Claim Service API calls (backend: /api/claims)
import api from "./api";

export const submitClaim = (data) => api.post("/claims", data).then((r) => r.data);
export const getMyClaims = () => api.get("/claims/my").then((r) => r.data);

export const uploadClaimDocuments = (claimId, files) => {
  const form = new FormData();
  files.forEach((file) => form.append("files", file));
  return api.post(`/claims/${claimId}/documents`, form).then((r) => r.data);
};

// Downloads need the JWT, so we fetch the file as a "blob" and open it in a new tab
export const openClaimDocument = async (doc) => {
  const response = await api.get(`/claims/documents/${doc.id}/download`, { responseType: "blob" });
  const url = URL.createObjectURL(response.data);
  window.open(url, "_blank", "noopener");
  setTimeout(() => URL.revokeObjectURL(url), 60000);
};

// Admin
export const getAllClaims = (userId) =>
  api.get("/claims", { params: userId ? { user_id: userId } : {} }).then((r) => r.data);
export const startReview = (id) => api.patch(`/claims/${id}/review`).then((r) => r.data);
export const decideClaim = (id, { status, approvedAmount, remarks }) =>
  api
    .patch(`/claims/${id}/decision`, { status, approved_amount: approvedAmount || null, admin_remarks: remarks || null })
    .then((r) => r.data);
export const settleClaim = (id) => api.patch(`/claims/${id}/settle`).then((r) => r.data);
export const getClaimStats = () => api.get("/claims/stats").then((r) => r.data);
