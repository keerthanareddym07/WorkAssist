import api from "./api";

export async function loginRequest(email, password) {
  const response = await api.post("/api/auth/login", { email, password });
  return response.data;
}

export async function registerRequest({
  full_name,
  email,
  password,
  department,
}) {
  const response = await api.post("/api/auth/register", {
    full_name,
    email,
    password,
    department: department || null,
  });
  return response.data;
}

export async function getMeRequest() {
  const response = await api.get("/api/auth/me");
  return response.data;
}

export async function getHealthRequest() {
  const response = await api.get("/api/health");
  return response.data;
}
