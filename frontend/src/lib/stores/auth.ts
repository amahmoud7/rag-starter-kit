import { writable, derived } from "svelte/store";
import { browser } from "$app/environment";
import api from "$api/client";

interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

interface AuthState {
  user: User | null;
  token: string | null;
  loading: boolean;
  error: string | null;
}

const initialState: AuthState = {
  user: null,
  token: browser ? localStorage.getItem("auth_token") : null,
  loading: false,
  error: null,
};

function createAuthStore() {
  const { subscribe, set, update } = writable<AuthState>(initialState);

  // Initialize token in API client
  if (initialState.token) {
    api.setToken(initialState.token);
  }

  return {
    subscribe,

    async login(email: string, password: string) {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        const response = await api.login(email, password);
        const token = response.access_token;

        api.setToken(token);
        if (browser) {
          localStorage.setItem("auth_token", token);
        }

        const user = await api.getCurrentUser();

        update((s) => ({
          ...s,
          user: user as User,
          token,
          loading: false,
        }));

        return true;
      } catch (error: any) {
        update((s) => ({
          ...s,
          loading: false,
          error: error.message || "Login failed",
        }));
        return false;
      }
    },

    async register(email: string, password: string, fullName: string, role: string) {
      update((s) => ({ ...s, loading: true, error: null }));

      try {
        await api.register(email, password, fullName, role);
        return await this.login(email, password);
      } catch (error: any) {
        update((s) => ({
          ...s,
          loading: false,
          error: error.message || "Registration failed",
        }));
        return false;
      }
    },

    async loadUser() {
      const state = { ...initialState };
      if (!state.token) return;

      update((s) => ({ ...s, loading: true }));

      try {
        api.setToken(state.token);
        const user = await api.getCurrentUser();
        update((s) => ({ ...s, user: user as User, loading: false }));
      } catch {
        this.logout();
      }
    },

    logout() {
      api.setToken(null);
      if (browser) {
        localStorage.removeItem("auth_token");
      }
      set({ user: null, token: null, loading: false, error: null });
    },

    clearError() {
      update((s) => ({ ...s, error: null }));
    },
  };
}

export const auth = createAuthStore();
export const isAuthenticated = derived(auth, ($auth) => !!$auth.token);
export const currentUser = derived(auth, ($auth) => $auth.user);
