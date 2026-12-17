export const TICKET_CATEGORIES = [
  "Hardware",
  "Software",
  "Network",
  "Account and Access",
  "Email",
  "Other",
];

export const TICKET_PRIORITIES = ["Low", "Medium", "High", "Critical"];

export const TICKET_STATUSES = [
  "Open",
  "In Progress",
  "Pending",
  "Resolved",
  "Closed",
];

export const DEPARTMENTS = [
  "Software Engineering",
  "Finance",
  "Human Resources",
  "Sales & Marketing",
  "Operations",
  "Customer Success",
  "Product",
  "Legal & Compliance",
];

export function formatDateTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

export function formatShortDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

export function getInitials(name) {
  if (!name) return "U";
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}
