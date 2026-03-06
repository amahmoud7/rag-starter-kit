// API Client for RAG Starter Kit Backend

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

interface RequestOptions {
  method?: string;
  body?: unknown;
  headers?: Record<string, string>;
}

class ApiClient {
  private token: string | null = null;

  setToken(token: string | null) {
    this.token = token;
  }

  private async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...options.headers,
    };

    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${API_BASE}${endpoint}`, {
      method: options.method || "GET",
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Unknown error" }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  // Auth
  async login(email: string, password: string) {
    return this.request<{ access_token: string; refresh_token: string }>("/auth/login", {
      method: "POST",
      body: { email, password },
    });
  }

  async register(email: string, password: string, fullName: string, role: string = "user") {
    return this.request("/auth/register", {
      method: "POST",
      body: { email, password, full_name: fullName, role },
    });
  }

  async getCurrentUser() {
    return this.request("/auth/me");
  }

  // Chat
  async createChat(title?: string, documentIds?: string[]) {
    return this.request("/chat", {
      method: "POST",
      body: { title, document_ids: documentIds || [] },
    });
  }

  async listChats() {
    return this.request<any[]>("/chat");
  }

  async getChat(chatId: string) {
    return this.request(`/chat/${chatId}`);
  }

  async sendMessage(chatId: string, content: string, documentIds?: string[]) {
    return this.request(`/chat/${chatId}/message`, {
      method: "POST",
      body: { content, document_ids: documentIds || [] },
    });
  }

  async deleteChat(chatId: string) {
    return this.request(`/chat/${chatId}`, { method: "DELETE" });
  }

  // Documents
  async uploadDocument(file: File, documentType: string, description?: string, tags?: string) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("document_type", documentType);
    if (description) formData.append("description", description);
    if (tags) formData.append("tags", tags);

    const headers: Record<string, string> = {};
    if (this.token) headers["Authorization"] = `Bearer ${this.token}`;

    const response = await fetch(`${API_BASE}/documents/upload`, {
      method: "POST",
      headers,
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(error.detail);
    }

    return response.json();
  }

  async listDocuments(params?: { document_type?: string; status?: string }) {
    const query = params ? "?" + new URLSearchParams(params as any).toString() : "";
    return this.request<any[]>(`/documents${query}`);
  }

  async getDocument(documentId: string) {
    return this.request(`/documents/${documentId}`);
  }

  async deleteDocument(documentId: string) {
    return this.request(`/documents/${documentId}`, { method: "DELETE" });
  }

  async searchDocuments(query: string, topK: number = 10) {
    return this.request("/documents/search", {
      method: "POST",
      body: { query, top_k: topK },
    });
  }

  // Query
  async executeQuery(query: string, documentIds?: string[]) {
    return this.request("/query", {
      method: "POST",
      body: { query, document_ids: documentIds },
    });
  }

  // Collections
  async listCollections(params?: { status?: string; collection_type?: string }) {
    const query = params ? "?" + new URLSearchParams(params as any).toString() : "";
    return this.request<any[]>(`/collections${query}`);
  }

  async getCollection(collectionId: string) {
    return this.request(`/collections/${collectionId}`);
  }

  async createCollection(data: any) {
    return this.request("/collections", { method: "POST", body: data });
  }

  async updateCollection(collectionId: string, data: any) {
    return this.request(`/collections/${collectionId}`, { method: "PUT", body: data });
  }

  // Routines
  async listRoutines() {
    return this.request<any[]>("/routines");
  }

  async createRoutine(data: any) {
    return this.request("/routines", { method: "POST", body: data });
  }

  async runRoutine(routineId: string) {
    return this.request(`/routines/${routineId}/run`, { method: "POST" });
  }

  async getRoutineHistory(routineId: string) {
    return this.request<any[]>(`/routines/${routineId}/history`);
  }

  // Prompts
  async listPrompts(category?: string) {
    const query = category ? `?category=${category}` : "";
    return this.request<any[]>(`/prompts${query}`);
  }

  async createPrompt(data: any) {
    return this.request("/prompts", { method: "POST", body: data });
  }

  async usePrompt(promptId: string) {
    return this.request(`/prompts/${promptId}/use`, { method: "POST" });
  }

  // Library
  async browseLibrary(params?: { page?: number; page_size?: number; search?: string }) {
    const query = params ? "?" + new URLSearchParams(params as any).toString() : "";
    return this.request(`/library${query}`);
  }

  async getLibraryStats() {
    return this.request("/library/stats");
  }
}

export const api = new ApiClient();
export default api;
