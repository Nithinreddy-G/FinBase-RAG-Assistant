/**
 * Thin wrapper around the FastAPI backend's chat endpoints.
 */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function postJSON(path, body) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    // non-JSON error response; fall through with data = null
  }

  if (!response.ok) {
    const detail = data?.detail || `Request failed with status ${response.status}`;
    throw new Error(detail);
  }

  return data;
}

export async function sendChatMessage(question, conversationId) {
  return postJSON("/api/chat", { question, conversation_id: conversationId });
}

export async function resetConversation(conversationId) {
  return postJSON("/api/chat/reset", { conversation_id: conversationId });
}
