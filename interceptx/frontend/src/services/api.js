import axios from 'axios';
import storage from '../utils/storage';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8001',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for adding auth token
api.interceptors.request.use(
  (config) => {
    try {
      const token = storage.getItem('token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    } catch (error) {
      console.error('Token retrieval error:', error);
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for handling errors
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      // Unauthorized - clear token and redirect to login
      try {
        storage.removeItem('token');
        storage.removeItem('user');
        storage.removeItem('username');
      } catch (e) {
        console.error('Storage clear error:', e);
      }
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// API endpoints
export const sessionAPI = {
  // Get all sessions
  getAll: () => api.get('/api/v1/sessions'),
  
  // Get session by ID
  getById: (sessionId) => api.get(`/api/v1/sessions/${sessionId}`),
  
  // Create new session
  create: (data) => api.post('/api/v1/sessions', data),
  
  // Update session
  update: (sessionId, data) => api.put(`/api/v1/sessions/${sessionId}`, data),
  
  // Delete session
  delete: (sessionId) => api.delete(`/api/v1/sessions/${sessionId}`),
  
  // Record RTT
  recordRTT: (sessionId, rtt) => 
    api.post(`/api/v1/sessions/${sessionId}/rtt`, { rtt_ms: rtt }),
  
  // Get session stats
  getStats: (sessionId) => api.get(`/api/v1/sessions/${sessionId}/stats`),
};

export const statsAPI = {
  // Get system stats
  getSystemStats: () => api.get('/api/v1/sessions/stats'),
  
  // Get health check
  health: () => api.get('/health'),
};

// KeyBridge Integration API — proxied through InterceptX backend
export const keybridgeAPI = {
  // Health check
  health: () => api.get('/keybridge/health'),

  // Get all KeyBridge sessions registered in InterceptX
  getSessions: () => api.get('/keybridge/sessions'),

  // Get combined InterceptX + KeyBridge view for a session
  getSession: (sessionId) => api.get(`/keybridge/sessions/${sessionId}`),

  // Get aggregated stats from KeyBridge
  getStats: () => api.get('/keybridge/stats'),

  // Get RTT feeder status
  getFeederStatus: () => api.get('/keybridge/feeder/status'),

  // Trigger manual sync from KeyBridge
  triggerSync: () => api.post('/keybridge/sync'),

  // Get sync worker status
  getSyncStatus: () => api.get('/keybridge/sync/status'),

  // Suspend a session in KeyBridge
  suspendSession: (sessionId) => api.post(`/keybridge/sessions/${sessionId}/suspend`),
};

export default api;
