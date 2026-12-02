// Notification Service API calls (backend: /api/notifications)
import api from "./api";

export const getMyNotifications = () => api.get("/notifications/my").then((r) => r.data);
export const getUnreadCount = () => api.get("/notifications/unread-count").then((r) => r.data.count);
export const markRead = (id) => api.patch(`/notifications/${id}/read`).then((r) => r.data);
export const markAllRead = () => api.patch("/notifications/read-all");

// Support tickets
export const createTicket = (data) => api.post("/notifications/tickets", data).then((r) => r.data);
export const getMyTickets = () => api.get("/notifications/tickets/my").then((r) => r.data);
export const getAllTickets = () => api.get("/notifications/tickets").then((r) => r.data);
export const replyTicket = (id, reply, close) =>
  api.patch(`/notifications/tickets/${id}/reply`, { reply, close }).then((r) => r.data);

// Admin activity log
export const getActivityLog = () => api.get("/notifications/activity").then((r) => r.data);
