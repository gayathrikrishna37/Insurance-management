// User Service API calls (backend: /api/users)
import api from "./api";

export const register = (data) => api.post("/users/register", data).then((r) => r.data);
export const login = (email, password) => api.post("/users/login", { email, password }).then((r) => r.data);
export const getMyProfile = () => api.get("/users/me").then((r) => r.data);
export const updateMyProfile = (data) => api.put("/users/me", data).then((r) => r.data);
export const changePassword = (currentPassword, newPassword) =>
  api.put("/users/me/password", { current_password: currentPassword, new_password: newPassword });

// Admin
export const getClients = () => api.get("/users").then((r) => r.data);
export const getClient = (id) => api.get(`/users/${id}`).then((r) => r.data);
export const setClientStatus = (id, isActive) =>
  api.patch(`/users/${id}/status`, { is_active: isActive }).then((r) => r.data);
export const getUserStats = () => api.get("/users/stats").then((r) => r.data);
