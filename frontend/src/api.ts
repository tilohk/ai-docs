export type StoredDocument = {
  id: string;
  filename: string;
  size: number;
  uploaded_at: string;
};

export type Source = {
  number: number;
  document_id: string;
  filename: string;
  page: number;
  text: string;
  flagged: boolean;
};

export type Answer = {
  answer: string;
  sources: Source[];
  flagged_question: boolean;
};

export type AuditEvent = {
  timestamp: string;
  event: string;
  client: string;
  details: Record<string, unknown>;
};

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // keep status text
    }
    throw new ApiError(response.status, message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  listDocuments: () => request<StoredDocument[]>("/documents"),

  uploadDocument: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<StoredDocument>("/documents", { method: "POST", body: form });
  },

  ask: (question: string, documentId: string | null) =>
    request<Answer>("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, document_id: documentId }),
    }),

  auditEvents: () => request<AuditEvent[]>("/audit"),
};
