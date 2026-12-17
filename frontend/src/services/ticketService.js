import api from "./api";

export async function getEmployeeProfile() {
  const response = await api.get("/api/employees/profile");
  return response.data;
}

export async function getEmployeeDashboard() {
  const response = await api.get("/api/employees/dashboard");
  return response.data;
}

export async function getEmployeeTickets(filters = {}) {
  const params = cleanFilterParams(filters);
  const response = await api.get("/api/employees/tickets", { params });
  return response.data;
}

export async function getTickets(filters = {}) {
  const params = cleanFilterParams(filters);
  const response = await api.get("/api/tickets", { params });
  return response.data;
}

export async function getTicketById(ticketId) {
  const response = await api.get(`/api/tickets/${ticketId}`);
  return response.data;
}

export async function createTicket(payload) {
  const response = await api.post("/api/tickets", payload);
  return response.data;
}

export async function updateTicket(ticketId, payload) {
  const response = await api.patch(`/api/tickets/${ticketId}`, payload);
  return response.data;
}

export async function updateTicketStatus(ticketId, status) {
  const response = await api.patch(`/api/tickets/${ticketId}/status`, {
    status,
  });
  return response.data;
}

export async function assignTicket(ticketId, assigned_admin_id) {
  const response = await api.patch(`/api/tickets/${ticketId}/assign`, {
    assigned_admin_id,
  });
  return response.data;
}

export async function getTicketNotes(ticketId) {
  const response = await api.get(`/api/tickets/${ticketId}/notes`);
  return response.data;
}

export async function addTicketNote(ticketId, payload) {
  const response = await api.post(`/api/tickets/${ticketId}/notes`, payload);
  return response.data;
}

function cleanFilterParams(filters) {
  const params = {};
  if (filters.search && filters.search.trim()) {
    params.search = filters.search.trim();
  }
  if (filters.category) {
    params.category = filters.category;
  }
  if (filters.status) {
    params.status = filters.status;
  }
  if (filters.priority) {
    params.priority = filters.priority;
  }
  return params;
}
