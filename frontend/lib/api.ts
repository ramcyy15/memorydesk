export type Role = "customer" | "agent";

export type SourceRef = {
  source: string;
  chunk_number: number;
  heading?: string;
  similarity?: number | null;
};

export type Message = {
  id: number;
  conversation_id: number;
  role: Role;
  content: string;
  created_at?: string | null;
  sources?: SourceRef[] | null;
};

export type MemoryKey =
  | "company"
  | "plan"
  | "team_size"
  | "reply_style"
  | "language"
  | "timezone";

export type Memory = {
  id: number;
  customer_id: number;
  category: string;
  key: string;
  value: string;
  statement: string;
  evidence_quote?: string | null;
  confidence?: number | null;
  status: string;
  superseded_by?: number | null;
  created_at?: string | null;
  last_confirmed_at?: string | null;
};

export type Conflict = {
  memory_id: number;
  old_memory_id?: number | null;
  category: string;
  key: string;
  existing_value: string;
  new_value: string;
  statement: string;
  evidence_quote?: string | null;
};

export type Customer = {
  id: number;
  email: string;
  name?: string | null;
  created_at?: string | null;
};

export type Conversation = {
  id: number;
  customer_id: number;
  started_at?: string | null;
  pending_turn_message_id?: number | null;
};

export type Snapshot = {
  customer: Customer;
  conversation: Conversation;
  messages: Message[];
  memories: Memory[];
  pending_memories?: Memory[];
  pending_conflicts: Conflict[];
  notice?: string | null;
};

const API_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function extractDetail(data: unknown): string {
  if (!data || typeof data !== "object" || !("detail" in data)) return "";
  const detail = (data as { detail: unknown }).detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (item && typeof item === "object" && "msg" in item) {
          return String((item as { msg: unknown }).msg);
        }
        return String(item);
      })
      .join(" ");
  }
  return "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 120_000);

  try {
    const response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
      signal: controller.signal,
      cache: "no-store",
    });

    let data: unknown = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      const detail = extractDetail(data);
      let message = detail;
      if (!message) {
        if (response.status === 502) {
          message = "The desk could not reach the AI service. Please try again.";
        } else if (response.status === 429) {
          message = "Too many requests. Wait a moment and try again.";
        } else {
          message = `Request failed (${response.status}).`;
        }
      }
      throw new ApiError(message, response.status);
    }

    return data as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(
        "The request timed out. The free backend may be waking up — try again.",
        0,
      );
    }
    throw new ApiError(
      "Could not reach the MemoryDesk API. Check your connection or API URL.",
      0,
    );
  } finally {
    clearTimeout(timeout);
  }
}

export function createSession(email: string, name?: string): Promise<Snapshot> {
  return request<Snapshot>("/api/sessions", {
    method: "POST",
    body: JSON.stringify({ email, name: name || undefined }),
  });
}

export function getConversation(conversationId: number): Promise<Snapshot> {
  return request<Snapshot>(`/api/conversations/${conversationId}`);
}

export function sendMessage(
  conversationId: number,
  content: string,
): Promise<Snapshot> {
  return request<Snapshot>(`/api/conversations/${conversationId}/messages`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
}

export function resolveConflict(
  memoryId: number,
  conversationId: number,
  accepted: boolean,
): Promise<Snapshot> {
  return request<Snapshot>(`/api/conflicts/${memoryId}/resolve`, {
    method: "POST",
    body: JSON.stringify({ conversation_id: conversationId, accepted }),
  });
}

export function retryAnswer(conversationId: number): Promise<Snapshot> {
  return request<Snapshot>(`/api/conversations/${conversationId}/answer`, {
    method: "POST",
  });
}

export function addMemory(
  conversationId: number,
  key: MemoryKey,
  value: string,
): Promise<Snapshot> {
  return request<Snapshot>(`/api/conversations/${conversationId}/memories`, {
    method: "POST",
    body: JSON.stringify({ key, value }),
  });
}

export function updateMemory(
  conversationId: number,
  memoryId: number,
  value: string,
): Promise<Snapshot> {
  return request<Snapshot>(
    `/api/conversations/${conversationId}/memories/${memoryId}`,
    {
      method: "PATCH",
      body: JSON.stringify({ value }),
    },
  );
}

export function deleteMemory(
  conversationId: number,
  memoryId: number,
): Promise<Snapshot> {
  return request<Snapshot>(
    `/api/conversations/${conversationId}/memories/${memoryId}`,
    {
      method: "DELETE",
    },
  );
}
