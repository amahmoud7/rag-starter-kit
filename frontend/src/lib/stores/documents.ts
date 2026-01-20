import { writable } from "svelte/store";
import api from "$api/client";

interface Document {
  id: string;
  name: string;
  document_type: string;
  description: string | null;
  tags: string[];
  file_size: number;
  mime_type: string;
  status: string;
  metadata: any;
  chunk_count: number;
  created_at: string;
}

interface DocumentState {
  documents: Document[];
  loading: boolean;
  uploading: boolean;
  error: string | null;
}

function createDocumentStore() {
  const { subscribe, set, update } = writable<DocumentState>({
    documents: [],
    loading: false,
    uploading: false,
    error: null,
  });

  return {
    subscribe,

    async loadDocuments(params?: { document_type?: string; status?: string }) {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        const documents = await api.listDocuments(params);
        update((s) => ({ ...s, documents, loading: false }));
      } catch (error: any) {
        update((s) => ({ ...s, loading: false, error: error.message }));
      }
    },

    async uploadDocument(file: File, documentType: string, description?: string, tags?: string) {
      update((s) => ({ ...s, uploading: true, error: null }));

      try {
        const document = await api.uploadDocument(file, documentType, description, tags);
        update((s) => ({
          ...s,
          documents: [document as Document, ...s.documents],
          uploading: false,
        }));
        return document;
      } catch (error: any) {
        update((s) => ({ ...s, uploading: false, error: error.message }));
        return null;
      }
    },

    async deleteDocument(documentId: string) {
      try {
        await api.deleteDocument(documentId);
        update((s) => ({
          ...s,
          documents: s.documents.filter((d) => d.id !== documentId),
        }));
        return true;
      } catch (error: any) {
        update((s) => ({ ...s, error: error.message }));
        return false;
      }
    },

    async searchDocuments(query: string) {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        const results = await api.searchDocuments(query);
        return results;
      } catch (error: any) {
        update((s) => ({ ...s, error: error.message }));
        return null;
      } finally {
        update((s) => ({ ...s, loading: false }));
      }
    },

    clearError() {
      update((s) => ({ ...s, error: null }));
    },
  };
}

export const documentStore = createDocumentStore();
