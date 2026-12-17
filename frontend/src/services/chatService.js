import api from "./api";

export async function getMemoryStatus() {
  const response = await api.get("/api/chat/memory/status");
  return response.data;
}

export async function listConversations() {
  const response = await api.get("/api/chat/conversations");
  return response.data;
}

export async function createConversation(title = "New Support Chat") {
  const response = await api.post("/api/chat/conversations", { title });
  return response.data;
}

export async function getConversationDetail(conversationId) {
  const response = await api.get(`/api/chat/conversations/${conversationId}`);
  return response.data;
}

export async function deleteConversation(conversationId) {
  await api.delete(`/api/chat/conversations/${conversationId}`);
}

export async function sendChatMessage(conversationId, content) {
  const response = await api.post(
    `/api/chat/conversations/${conversationId}/messages`,
    { content },
    { timeout: 60000 }
  );
  return response.data;
}

export async function confirmTicketFromChat(conversationId, payload) {
  const response = await api.post(
    `/api/chat/conversations/${conversationId}/confirm-ticket`,
    payload
  );
  return response.data;
}
