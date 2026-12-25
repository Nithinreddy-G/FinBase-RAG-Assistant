import type { ChatResponse, DocumentStatus } from '../types';

const API_BASE = import.meta.env.VITE_BACKEND_API_URL || 'http://localhost:8000';

export async function sendChatMessage(
  question: string,
  conversationId: string
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, conversation_id: conversationId }),
  });
  if (!res.ok) throw new Error(`Chat request failed (${res.status})`);
  return res.json();
}

export async function getDocumentStatus(): Promise<DocumentStatus> {
  const res = await fetch(`${API_BASE}/api/documents/status`);
  if (!res.ok) throw new Error(`Status request failed (${res.status})`);
  return res.json();
}

export async function triggerIngestion(): Promise<{ message: string }> {
  const res = await fetch(`${API_BASE}/api/documents/ingest`, { method: 'POST' });
  if (!res.ok) throw new Error(`Ingestion failed (${res.status})`);
  return res.json();
}

export async function resetConversation(conversationId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/chat/${conversationId}`, { method: 'DELETE' });
  if (!res.ok && res.status !== 404) throw new Error(`Reset failed (${res.status})`);
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}
