import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { heartbeat } from '../services/api'

// Heartbeat interval ID
let heartbeatInterval = null

// Start heartbeat to track online status
const startHeartbeat = () => {
  // Clear any existing interval
  if (heartbeatInterval) {
    clearInterval(heartbeatInterval)
  }
  
  // Send heartbeat every 30 seconds
  heartbeatInterval = setInterval(async () => {
    try {
      await heartbeat()
    } catch (error) {
      console.error('Heartbeat failed:', error)
      // If heartbeat fails due to auth error, user might be logged out
      if (error.response?.status === 401) {
        clearInterval(heartbeatInterval)
        heartbeatInterval = null
      }
    }
  }, 30000) // 30 seconds
}

// Stop heartbeat
const stopHeartbeat = () => {
  if (heartbeatInterval) {
    clearInterval(heartbeatInterval)
    heartbeatInterval = null
  }
}

export const useAuthStore = create(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      
      setAuth: (user, accessToken, refreshToken) => {
        set({ 
          user, 
          accessToken, 
          refreshToken, 
          isAuthenticated: true 
        })
        startHeartbeat()
      },
      
      updateToken: (accessToken) => set({ accessToken }),
      
      logout: () => {
        stopHeartbeat()
        set({ 
          user: null, 
          accessToken: null, 
          refreshToken: null, 
          isAuthenticated: false 
        })
      },
      
      updateUser: (user) => {
        set({ user })
        if (user) {
          startHeartbeat()
        } else {
          stopHeartbeat()
        }
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)
