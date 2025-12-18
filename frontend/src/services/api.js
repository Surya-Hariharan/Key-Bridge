import axios from 'axios'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'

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

// Response interceptor to handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true

      try {
        const refreshToken = useAuthStore.getState().refreshToken
        const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        })

        const { access_token } = response.data
        useAuthStore.getState().updateToken(access_token)

        originalRequest.headers.Authorization = `Bearer ${access_token}`
        return api(originalRequest)
      } catch (refreshError) {
        useAuthStore.getState().logout()
        window.location.href = '/login'
        toast.error('Session expired. Please login again.')
        return Promise.reject(refreshError)
      }
    }

    return Promise.reject(error)
  }
)

// Auth API
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  logout: () => {
    useAuthStore.getState().logout()
    return Promise.resolve()
  },
  getProfile: () => api.get('/auth/me'),
  changePassword: (data) => api.post('/auth/change-password', data),
  refresh: (refreshToken) => api.post('/auth/refresh', { refresh_token: refreshToken }),
}

// Session API
export const sessionAPI = {
  create: (data) => api.post('/sessions/create', data),
  getAll: () => api.get('/sessions/my-sessions'),
  getStatus: (sessionId) => api.get(`/sessions/${sessionId}/status`),
  suspend: (sessionId, reason) => api.post(`/sessions/${sessionId}/suspend`, { reason }),
  activate: (sessionId) => api.post(`/sessions/${sessionId}/activate`),
  complete: (sessionId) => api.post(`/sessions/${sessionId}/complete`),
  upload: (sessionId, formData) => api.post(`/sessions/${sessionId}/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  download: (sessionId) => api.get(`/sessions/${sessionId}/download`, {
    responseType: 'blob',
  }),
  access: (sessionId, accessKey) => api.post(`/sessions/${sessionId}/access`, { access_key: accessKey }),
  revokeKey: (sessionId, reason) => api.post(`/sessions/${sessionId}/revoke-key`, { reason }),
  getAudit: (sessionId) => api.get(`/sessions/${sessionId}/audit`),
  getCryptoStatus: (sessionId) => api.get(`/internal/sessions/${sessionId}/crypto-status`),
  validateIntegrity: (sessionId, data) => api.post(`/internal/sessions/${sessionId}/validate-integrity`, data),
}

// Admin API
export const adminAPI = {
  getUsers: () => api.get('/admin/users'),
  getStatistics: () => api.get('/admin/statistics'),
  getSessions: () => api.get('/admin/sessions'),
  getMitmStatistics: () => api.get('/admin/mitm/statistics'),
  ingestMitm: (data) => api.post('/admin/mitm/ingest', data),
  triggerCleanup: (cleanupType) => api.post('/admin/cleanup/trigger', { cleanup_type: cleanupType }),
  updateUser: (userId, data) => api.put(`/admin/users/${userId}`, data),
}

// Health API
export const healthAPI = {
  check: () => api.get('/health'),
  info: () => api.get('/api/info'),
}

export default api
