const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError("The API is unavailable. Start the FastAPI server and try again.");
  }

  if (!response.ok) {
    const detail = await response.text();
    throw new ApiError(detail || `Request failed (${response.status})`, response.status);
  }
  return response.json() as Promise<T>;
}

export type HealthResponse = { status: string };

export type ChatRequest = {
  message: string;
  conversation_id?: string;
};

export type ChatSource = {
  title: string;
  publisher?: string;
  page?: string | number;
  section?: string;
  url?: string;
};

export type ChatResponse = {
  answer: string;
  conversation_id?: string;
  sources: ChatSource[];
  tool_calls?: Array<{ name: string; status?: string; summary?: string }>;
};

export const api = {
  health: () => request<HealthResponse>("/health"),
  sendMessage: (body: ChatRequest) =>
    request<ChatResponse>("/api/chat", { method: "POST", body: JSON.stringify(body) }),
};
