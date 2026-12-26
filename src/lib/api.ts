import type { ChatResponse, DocumentStatus } from '../types';

const configuredBase = import.meta.env.VITE_BACKEND_API_URL?.trim().replace(/\/$/, '');
const API_BASE = configuredBase || (import.meta.env.DEV ? '' : null);

function apiUrl(path: string): string {
  if (API_BASE === null) {
    throw new Error('Backend URL is not configured for this deployment. Set VITE_BACKEND_API_URL.');
  }
  return `${API_BASE}${path}`;
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(apiUrl(path), init);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === 'string') detail = body.detail;
    } catch {
      // Keep the status-based error when the server returns non-JSON content.
    }
    throw new Error(detail);
  }
  return response;
}

export async function sendChatMessage(question: string, conversationId: string): Promise<ChatResponse> {
  const response = await request('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, conversation_id: conversationId }),
  });
  return response.json();
}

export async function getDocumentStatus(): Promise<DocumentStatus> {
  const response = await request('/api/documents/status');
  return response.json();
}

export async function triggerIngestion(): Promise<{ message: string }> {
  const response = await request('/api/documents/ingest', { method: 'POST' });
  return response.json();
}

export async function resetConversation(conversationId: string): Promise<void> {
  if (!conversationId) return;
  try {
    await request(`/api/chat/${conversationId}`, { method: 'DELETE' });
  } catch (error) {
    if (!(error instanceof Error && error.message.includes('(404)'))) throw error;
  }
}

export async function checkHealth(): Promise<boolean> {
  try {
    const response = await request('/health');
    return response.ok;
  } catch {
    return false;
  }
}
