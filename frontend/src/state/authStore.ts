// Zustand auth store for KeyBridge
import { create } from 'zustand';

interface User {
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  last_login_at?: string;
}

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  setAuth: (user: User, accessToken: string, refreshToken?: string) => void;
  clearAuth: () => void;
  updateUser: (user: Partial<User>) => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  isAuthenticated: false,
  
  setAuth: (user, accessToken, refreshToken) => {
    set({
      user,
      accessToken,
      refreshToken: refreshToken || null,
      isAuthenticated: true,
    });
  },
  
  clearAuth: () => {
    set({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
    });
  },
  
  updateUser: (userData) => {
    const current = get().user;
    if (current) {
      set({ user: { ...current, ...userData } });
    }
  },
}));
