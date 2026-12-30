import { create } from 'zustand'

// Clear tokens saved by older versions. New tokens live only in this tab.
try {
  globalThis.localStorage?.removeItem('auth-storage')
} catch {
  // Storage may be blocked by the browser.
}

export const useAuthStore = create((set) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  isAuthenticated: false,

  setAuth: (user, accessToken, refreshToken) => {
    set({ user, accessToken, refreshToken, isAuthenticated: true })
  },

  updateTokens: (accessToken, refreshToken) => set({ accessToken, refreshToken }),

  logout: () => {
    set({ user: null, accessToken: null, refreshToken: null, isAuthenticated: false })
  },

  updateUser: (user) => {
    set({ user })
  },
}))
