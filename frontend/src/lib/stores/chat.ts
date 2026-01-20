import { writable } from "svelte/store";
import api from "$api/client";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: any[];
  query_result?: any;
  created_at: string;
}

interface Chat {
  id: string;
  title: string | null;
  document_ids: string[];
  message_count: number;
  created_at: string;
  messages?: Message[];
}

interface ChatState {
  chats: Chat[];
  currentChat: Chat | null;
  loading: boolean;
  sending: boolean;
  error: string | null;
}

function createChatStore() {
  const { subscribe, set, update } = writable<ChatState>({
    chats: [],
    currentChat: null,
    loading: false,
    sending: false,
    error: null,
  });

  return {
    subscribe,

    async loadChats() {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        const chats = await api.listChats();
        update((s) => ({ ...s, chats, loading: false }));
      } catch (error: any) {
        update((s) => ({ ...s, loading: false, error: error.message }));
      }
    },

    async loadChat(chatId: string) {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        const chat = await api.getChat(chatId);
        update((s) => ({ ...s, currentChat: chat as Chat, loading: false }));
      } catch (error: any) {
        update((s) => ({ ...s, loading: false, error: error.message }));
      }
    },

    async createChat(title?: string, documentIds?: string[]) {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        const chat = await api.createChat(title, documentIds);
        update((s) => ({
          ...s,
          chats: [chat as Chat, ...s.chats],
          currentChat: { ...(chat as Chat), messages: [] },
          loading: false,
        }));
        return chat;
      } catch (error: any) {
        update((s) => ({ ...s, loading: false, error: error.message }));
        return null;
      }
    },

    async sendMessage(content: string, documentIds?: string[]) {
      update((s) => ({ ...s, sending: true, error: null }));

      try {
        let currentState: ChatState | null = null;
        const unsubscribe = subscribe((s) => (currentState = s));
        unsubscribe();

        if (!currentState?.currentChat) {
          throw new Error("No active chat");
        }

        const chatId = currentState.currentChat.id;

        // Optimistically add user message
        const userMessage: Message = {
          id: "temp-" + Date.now(),
          role: "user",
          content,
          created_at: new Date().toISOString(),
        };

        update((s) => ({
          ...s,
          currentChat: s.currentChat
            ? {
                ...s.currentChat,
                messages: [...(s.currentChat.messages || []), userMessage],
              }
            : null,
        }));

        // Send and get response
        const response = await api.sendMessage(chatId, content, documentIds);

        update((s) => ({
          ...s,
          currentChat: s.currentChat
            ? {
                ...s.currentChat,
                messages: [
                  ...(s.currentChat.messages || []).filter((m) => m.id !== userMessage.id),
                  { ...userMessage, id: "user-" + Date.now() },
                  response as Message,
                ],
              }
            : null,
          sending: false,
        }));

        return response;
      } catch (error: any) {
        update((s) => ({ ...s, sending: false, error: error.message }));
        return null;
      }
    },

    async deleteChat(chatId: string) {
      try {
        await api.deleteChat(chatId);
        update((s) => ({
          ...s,
          chats: s.chats.filter((c) => c.id !== chatId),
          currentChat: s.currentChat?.id === chatId ? null : s.currentChat,
        }));
        return true;
      } catch (error: any) {
        update((s) => ({ ...s, error: error.message }));
        return false;
      }
    },

    setCurrentChat(chat: Chat | null) {
      update((s) => ({ ...s, currentChat: chat }));
    },

    clearError() {
      update((s) => ({ ...s, error: null }));
    },
  };
}

export const chatStore = createChatStore();
