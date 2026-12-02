// Small pure helper functions used across the app
const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const compact = new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 });

export const formatCurrency = (value) => currency.format(Number(value || 0));

// ₹5L, ₹50L, ₹1Cr style — for charts and tight spaces
export const formatCompactCurrency = (value) => `₹${compact.format(Number(value || 0))}`;

export const formatDate = (value) =>
  value ? new Date(value).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }) : "—";

export const formatDateTime = (value) =>
  value
    ? new Date(value).toLocaleString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })
    : "—";

// "2026-11" -> "Nov"
export const formatMonth = (value) => new Date(`${value}-01T00:00:00`).toLocaleDateString("en-IN", { month: "short" });

export const formatFileSize = (bytes) => (bytes > 1024 * 1024 ? `${(bytes / 1048576).toFixed(1)} MB` : `${Math.ceil(bytes / 1024)} KB`);

export const today = () => new Date().toISOString().slice(0, 10);

// Whole days from today until the given date (negative = in the past)
export const daysUntil = (value) => {
  if (!value) return null;
  const start = new Date(today());
  return Math.round((new Date(value) - start) / 86400000);
};

export const durationLabel = (months) => {
  if (months % 12 === 0) return `${months / 12} year${months === 12 ? "" : "s"}`;
  return `${months} month${months === 1 ? "" : "s"}`;
};

export const titleCase = (value) =>
  String(value || "")
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
