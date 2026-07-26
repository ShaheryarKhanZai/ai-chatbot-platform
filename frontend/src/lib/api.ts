const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const TOKEN_KEY = "chatbot_platform_access_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

class APIError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = res.statusText;
    try {
      const body = await res.json();
      message = body.error || body.detail || message;
    } catch {
      /* response wasn't JSON */
    }
    throw new APIError(message, res.status);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ---- Auth ----
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
}

export const auth = {
  register: (payload: { org_name: string; email: string; password: string; full_name: string }) =>
    request<TokenResponse>("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/auth/me"),
};

// ---- Knowledge bases ----
export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  document_count: number;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  title: string;
  source_type: string;
  file_type: string;
  status: "pending" | "processing" | "ready" | "failed";
  version: number;
  error_message: string;
  chunk_count: number;
  created_at: string;
}

export const knowledgeBases = {
  list: () => request<KnowledgeBase[]>("/knowledge-bases"),
  create: (payload: { name: string; description: string }) =>
    request<KnowledgeBase>("/knowledge-bases", { method: "POST", body: JSON.stringify(payload) }),
  listDocuments: (kbId: string) =>
    request<{ items: DocumentItem[]; total: number }>(`/knowledge-bases/${kbId}/documents`),
  deleteDocument: (kbId: string, docId: string) =>
    request<void>(`/knowledge-bases/${kbId}/documents/${docId}`, { method: "DELETE" }),
  uploadDocument: async (kbId: string, file: File): Promise<DocumentItem> => {
    const token = getToken();
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${API_URL}/knowledge-bases/${kbId}/documents`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new APIError(body.error || res.statusText, res.status);
    }
    return res.json();
  },
};

// ---- API keys ----
export const apiKeys = {
  list: () => request<{ id: string; name: string; key_prefix: string; kb_id: string; is_active: boolean }[]>(
    "/api-keys"
  ),
  create: (payload: { kb_id: string; name: string; allowed_origins: string[] }) =>
    request<{ id: string; name: string; key: string; key_prefix: string }>("/api-keys", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  revoke: (id: string) => request<void>(`/api-keys/${id}`, { method: "DELETE" }),
};

// ---- Analytics ----
export interface Overview {
  documents: number;
  chunks: number;
  knowledge_bases: number;
  users: number;
  chats: number;
  assistant_messages: number;
  thumbs_up: number;
  thumbs_down: number;
  avg_response_latency_ms: number;
  chats_by_day: { date: string; count: number }[];
}

export const analytics = {
  overview: () => request<Overview>("/analytics/overview"),
  recentChats: () =>
    request<{ id: string; title: string; visitor_id: string; created_at: string }[]>(
      "/analytics/recent-chats"
    ),
};

// ---- Chat (widget-facing, uses X-API-Key instead of JWT) ----
export interface Citation {
  chunk_id: string;
  document_id: string;
  document_title: string;
  snippet: string;
  score: number;
}

export type StreamEvent =
  | { type: "retrieval"; chunk_ids: string[] }
  | { type: "token"; text: string }
  | { type: "done"; citations: Citation[]; full_text: string; retrieved_chunk_ids: string[] }
  | { type: "error"; message: string };

export async function createWidgetChat(apiKey: string, kbId: string, visitorId: string) {
  const res = await fetch(`${API_URL}/chats`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": apiKey },
    body: JSON.stringify({ kb_id: kbId, visitor_id: visitorId }),
  });
  if (!res.ok) throw new APIError(res.statusText, res.status);
  return res.json() as Promise<{ id: string }>;
}

export async function* streamMessage(
  apiKey: string,
  chatId: string,
  content: string
): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${API_URL}/chats/messages/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": apiKey },
    body: JSON.stringify({ chat_id: chatId, content }),
  });
  if (!res.ok || !res.body) throw new APIError(res.statusText, res.status);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      const match = line.match(/^data: (.*)$/m);
      if (match) yield JSON.parse(match[1]) as StreamEvent;
    }
  }
}

export { APIError, API_URL };
