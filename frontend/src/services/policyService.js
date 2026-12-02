// Policy Service API calls (backend: /api/policies)
import api from "./api";

// Public — work without logging in (home page, plan details, quotes)
export const getPublicPolicies = () => api.get("/policies/public").then((r) => r.data);
export const getPublicPolicy = (id) => api.get(`/policies/public/${id}`).then((r) => r.data);
export const getQuote = (id, { age, members = 1, coverageAmount = null }) =>
  api.post(`/policies/${id}/quote`, { age, members, coverage_amount: coverageAmount }).then((r) => r.data);

// Logged in (admins also see hidden policies)
export const getPolicies = () => api.get("/policies").then((r) => r.data);

// Admin
export const createPolicy = (data) => api.post("/policies", data).then((r) => r.data);
export const updatePolicy = (id, data) => api.put(`/policies/${id}`, data).then((r) => r.data);
export const deactivatePolicy = (id) => api.delete(`/policies/${id}`).then((r) => r.data);
