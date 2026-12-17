import api from "./api";

export async function getAnalyticsSummary() {
  const response = await api.get("/api/analytics/summary");
  return response.data;
}

export async function getAnalyticsByCategory() {
  const response = await api.get("/api/analytics/by-category");
  return response.data;
}

export async function getAnalyticsByStatus() {
  const response = await api.get("/api/analytics/by-status");
  return response.data;
}

export async function getAnalyticsTrends(days = 7) {
  const response = await api.get("/api/analytics/trends", {
    params: { days },
  });
  return response.data;
}

export async function listEmployees() {
  const response = await api.get("/api/employees");
  return response.data;
}

export async function listSupportAgents() {
  const response = await api.get("/api/employees/admins");
  return response.data;
}
