import axios from 'axios'
import { useAuthStore } from '../features/auth/auth-store.js'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().accessToken
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Concurrent requests share one rotation to avoid reusing a single-use refresh token.
let refreshInFlight
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const auth = useAuthStore.getState()
    if (error.response?.status !== 401 || !original || original._retry || !auth.refreshToken) {
      return Promise.reject(error)
    }

    original._retry = true
    if (original.headers.Authorization && original.headers.Authorization !== 'Bearer ' + auth.accessToken) {
      return api(original)
    }

    refreshInFlight ??= axios.post(API_BASE_URL + '/auth/refresh', {
      refresh_token: auth.refreshToken,
    }).then(({ data }) => {
      if (useAuthStore.getState().refreshToken === auth.refreshToken) {
        auth.updateTokens(data.access_token, data.refresh_token)
      }
    }).finally(() => {
      refreshInFlight = undefined
    })

    try {
      await refreshInFlight
      if (!useAuthStore.getState().accessToken) return Promise.reject(error)
      return api(original)
    } catch (refreshError) {
      if (useAuthStore.getState().refreshToken === auth.refreshToken) auth.logout()
      return Promise.reject(refreshError)
    }
  },
)

export default api
