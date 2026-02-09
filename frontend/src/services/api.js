import axios from 'axios'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,  // Enable cookies for Flask session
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

// ============================================
// AUTH API - Authentication & Authorization
// ============================================
export const authAPI = {
  /**
   * Register a new user
   * @param {Object} data - { email, password, role? }
   * @returns {Promise} User data with OTP verification requirement
   */
  register: (data) => api.post('/auth/register', data),

  /**
   * Verify OTP code
   * @param {Object} data - { email, otp }
   * @returns {Promise} Verification confirmation
   */
  verifyOTP: (data) => api.post('/auth/verify-otp', data),

  /**
   * Resend OTP code
   * @param {Object} data - { email }
   * @returns {Promise} Resend confirmation
   */
  resendOTP: (data) => api.post('/auth/resend-otp', data),

  /**
   * Login user
   * @param {Object} data - { email, password }
   * @returns {Promise} { access_token, refresh_token, token_type, user }
   */
  login: (data) => api.post('/auth/login', data),

  /**
   * Logout current user
   * @returns {Promise} Resolved promise
   */
  logout: () => {
    useAuthStore.getState().logout()
    return Promise.resolve()
  },

  /**
   * Get current user profile
   * @returns {Promise} User profile data
   */
  getProfile: () => api.get('/auth/me'),

  /**
   * Change user password
   * @param {Object} data - { current_password, new_password }
   * @returns {Promise} Success message
   */
  changePassword: (data) => api.post('/auth/change-password', data),

  /**
   * Update user profile
   * @param {Object} data - { name, first_name, last_name }
   * @returns {Promise} Success message
   */
  updateProfile: (data) => api.patch('/auth/profile', data),

  /**
   * Upload profile picture
   * @param {File} file - Profile picture file
   * @returns {Promise} Success message with updated user data
   */
  uploadProfilePicture: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/auth/profile/picture', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  /**
   * Delete profile picture
   * @returns {Promise} Success message
   */
  deleteProfilePicture: () => api.delete('/auth/profile/picture'),

  /**
   * Refresh access token
   * @param {string} refreshToken - Refresh token
   * @returns {Promise} { access_token, token_type }
   */
  refresh: (refreshToken) => api.post('/auth/refresh', { refresh_token: refreshToken }),

  /**
   * Check if an email belongs to an admin user
   * @param {string} email - Email address to check
   * @returns {Promise} { is_admin: boolean, exists: boolean }
   */
  checkIfAdmin: (email) => api.post('/api/users/check-admin', { email }),
}

// ============================================
// SESSION API - Session Management & File Transfer
// ============================================
export const sessionAPI = {
  /**
   * Create a new session (sender only)
   * @param {Object|FormData} data - { receiver_email, expires_hours?, files?, approach?, message? }
   * @returns {Promise} Created session data
   */
  create: (data) => {
    // If FormData, set multipart/form-data header
    const config = data instanceof FormData
      ? { headers: { 'Content-Type': 'multipart/form-data' } }
      : {}
    return api.post('/sessions/create', data, config)
  },

  /**
   * Get all sessions for current user
   * @param {string} role - Filter by role: 'sender', 'receiver', or 'all'
   * @param {string} status - Filter by status: 'PENDING', 'ACTIVE', 'COMPLETED', 'SUSPENDED', 'EXPIRED'
   * @returns {Promise} { sessions: [], total: number }
   */
  getAll: (role = 'all', status = null) => {
    const params = new URLSearchParams()
    if (role) params.append('role', role)
    if (status) params.append('status', status)
    const queryString = params.toString()
    return api.get(`/sessions/my-sessions${queryString ? `?${queryString}` : ''}`)
  },

  /**
   * Get session status
   * @param {string} sessionId - Session UUID
   * @returns {Promise} Session details
   */
  getStatus: (sessionId) => api.get(`/sessions/${sessionId}/status`),

  /**
   * Suspend a session (sender or receiver)
   * @param {string} sessionId - Session UUID
   * @param {string} reason - Suspension reason
   * @returns {Promise} Success message
   */
  suspend: (sessionId, reason) => api.post(`/sessions/${sessionId}/suspend`, { reason }),

  /**
   * Delete a session (sender only)
   * @param {string} sessionId - Session UUID
   * @param {string} reason - Optional deletion reason
   * @returns {Promise} Success message
   */
  deleteSession: (sessionId, reason = null) =>
    api.delete(`/sessions/${sessionId}/delete`, { data: { reason } }),

  /**
   * Bulk delete multiple sessions
   * @param {Array<string>} sessionIds - Array of session UUIDs
   * @param {string} reason - Optional deletion reason
   * @returns {Promise} { summary, results }
   */
  bulkDeleteSessions: (sessionIds, reason = null) =>
    api.post('/sessions/bulk-delete', { session_ids: sessionIds, reason }),

  /**
   * Activate a pending session (receiver only)
   * @param {string} sessionId - Session UUID
   * @returns {Promise} Success message
   */
  activate: (sessionId) => api.post(`/sessions/${sessionId}/activate`),

  /**
   * Mark session as completed
   * @param {string} sessionId - Session UUID
   * @returns {Promise} Success message
   */
  complete: (sessionId) => api.post(`/sessions/${sessionId}/complete`),

  /**
   * Join a session as receiver
   * @param {Object} data - { session_id, client_half_key }
   * @returns {Promise} Session details
   */
  joinSession: (data) => api.post('/sessions/join', data),

  /**
   * Upload encrypted file to session
   * @param {string} sessionId - Session UUID
   * @param {FormData} formData - Form data with file, file_hash, encrypted_key, max_downloads, key_expiry_hours, private_key
   * @returns {Promise} Upload details
   */
  upload: (sessionId, formData) => api.post(`/sessions/${sessionId}/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),

  /**
   * Access encrypted file (provide client key half)
   * @param {string} sessionId - Session UUID
   * @param {string} clientKeyHalf - Client key half (from OOB email)
   * @returns {Promise} Access granted message with file details
   */
  access: (sessionId, clientKeyHalf) => api.post(`/sessions/${sessionId}/access`, { client_key_half: clientKeyHalf }),

  /**
   * Download encrypted file (after access granted)
   * @param {string} sessionId - Session UUID
   * @returns {Promise} File blob
   */
  download: (sessionId) => api.get(`/sessions/${sessionId}/download`, {
    responseType: 'blob',
  }),

  /**
   * Revoke key fragment (sender only)
   * @param {string} sessionId - Session UUID
   * @param {string} reason - Revocation reason
   * @returns {Promise} Success message
   */
  revokeKey: (sessionId, reason) => api.post(`/sessions/${sessionId}/revoke-key`, { reason }),

  /**
   * Get session audit logs (admin only)
   * @param {string} sessionId - Session UUID
   * @returns {Promise} Audit trail
   */
  getAudit: (sessionId) => api.get(`/sessions/${sessionId}/audit`),

  /**
   * Get key share for server approach sessions (INSECURE - for MITM demo)
   * @param {string} sessionId - Session UUID
   * @returns {Promise} { key_share, approach, warning }
   */
  getKeyShare: (sessionId) => api.get(`/sessions/${sessionId}/key-share`),

  /**
   * Get session cryptographic status
   * @param {string} sessionId - Session UUID
   * @returns {Promise} Crypto readiness status
   */
  getCryptoStatus: (sessionId) => api.get(`/internal/sessions/${sessionId}/crypto-status`),

  /**
   * Get all files in a session
   * @param {string} sessionId - Session UUID
   * @returns {Promise} { session_id, files: [], total_files: number }
   */
  getFiles: (sessionId) => api.get(`/sessions/${sessionId}/files`),

  /**
   * Access specific encrypted file (provide client key half)
   * @param {string} sessionId - Session UUID
   * @param {string} fileId - File UUID
   * @param {string} clientKeyHalf - Client key half (from OOB email)
   * @returns {Promise} Access granted message with file details
   */
  accessFile: (sessionId, fileId, clientKeyHalf) => api.post(`/sessions/${sessionId}/access`, {
    file_id: fileId,
    client_key_half: clientKeyHalf
  }),

  /**
   * Download specific encrypted file (after access granted)
   * @param {string} sessionId - Session UUID
   * @param {string} fileId - File UUID
   * @returns {Promise} File blob
   */
  downloadFile: (sessionId, fileId) => api.get(`/sessions/${sessionId}/download/${fileId}`, {
    responseType: 'blob',
  }),

  /**
   * Validate session cryptographic integrity
   * @param {string} sessionId - Session UUID
   * @param {Object} data - { checksum, verification_data }
   * @returns {Promise} Validation result
   */
  validateIntegrity: (sessionId, data) => api.post(`/internal/sessions/${sessionId}/validate-integrity`, data),
}

// ============================================
// DH KEY EXCHANGE API - Diffie-Hellman Key Exchange
// ============================================
export const dhKeyExchangeAPI = {
  /**
   * Initiate DH key exchange (sender only)
   * @param {string} sessionId - Session UUID
   * @param {boolean} sendViaEmail - True = secure (email), False = insecure (direct)
   * @returns {Promise} { public_key, private_key, exchange_method, email_sent?, mitm_risk }
   */
  initiate: (sessionId, sendViaEmail = false) =>
    api.post(`/sessions/${sessionId}/dh/initiate`, { send_via_email: sendViaEmail }),

  /**
   * Complete DH key exchange (receiver only)
   * @param {string} sessionId - Session UUID
   * @param {string} publicKey - Receiver's public key (base64)
   * @returns {Promise} { sender_public_key, exchange_method, success }
   */
  complete: (sessionId, publicKey) =>
    api.post(`/sessions/${sessionId}/dh/complete`, { public_key: publicKey }),

  /**
   * Get DH key exchange security status
   * @param {string} sessionId - Session UUID
   * @returns {Promise} { exchange_method, risk_level, keys_complete, explanation }
   */
  getSecurityStatus: (sessionId) =>
    api.get(`/sessions/${sessionId}/dh/security-status`),
}

// ============================================
// FINGERPRINT VERIFICATION API (NOVELTY MITM DETECTION)
// ============================================
/**
 * Fingerprint-based MITM detection through session-bound fingerprints.
 * 
 * Core Principle:
 *   Verify correctness of DH shared key using a short, session-bound
 *   fingerprint that humans compare via out-of-band channel.
 * 
 * Formula: FP = Truncate(HMAC-SHA256(K, Nonces || Session_ID || Algorithm_ID))
 */
export const fingerprintAPI = {
  /**
   * Initiate fingerprint verification (sender only)
   * @param {string} sessionId - Session UUID
   * @param {string} dhSharedSecretB64 - Base64-encoded DH shared secret
   * @returns {Promise} { nonce_sender, algorithm_id, expires_at }
   */
  initiate: (sessionId, dhSharedSecretB64) =>
    api.post(`/sessions/${sessionId}/fingerprint/initiate`, {
      dh_shared_secret_b64: dhSharedSecretB64
    }),

  /**
   * Generate fingerprint for verification
   * @param {string} sessionId - Session UUID
   * @param {string} dhSharedSecretB64 - Base64-encoded DH shared secret
   * @returns {Promise} { fingerprint, status, instructions }
   */
  generate: (sessionId, dhSharedSecretB64) =>
    api.post(`/sessions/${sessionId}/fingerprint/generate`, {
      dh_shared_secret_b64: dhSharedSecretB64
    }),

  /**
   * Verify fingerprint received from other party via OOB channel
   * @param {string} sessionId - Session UUID
   * @param {string} fingerprint - 6-character fingerprint from other party
   * @returns {Promise} { fingerprint_match, mitm_detected, verification_result }
   */
  verify: (sessionId, fingerprint) =>
    api.post(`/sessions/${sessionId}/fingerprint/verify`, { fingerprint }),

  /**
   * Get fingerprint verification status
   * @param {string} sessionId - Session UUID
   * @returns {Promise} { status, sender_verified, receiver_verified, mitm_detected }
   */
  getStatus: (sessionId) =>
    api.get(`/sessions/${sessionId}/fingerprint/status`),
}

// ============================================
// HEARTBEAT API - Keep session alive and track online status
// ============================================
/**
 * Send heartbeat to update user's last activity timestamp
 * @returns {Promise} Status response
 */
export const heartbeat = () => api.post('/heartbeat')

// ============================================
// ADMIN API - Admin-Only Endpoints
// ============================================
export const adminAPI = {
  /**
   * Get dashboard summary statistics (admin only)
   * @returns {Promise} Dashboard summary
   */
  getDashboardSummary: () => api.get('/admin/dashboard/summary'),

  /**
   * Get all users with statistics (admin only)
   * @param {string} sortBy - Sort criteria: 'files_sent', 'created_at', 'last_login'
   * @param {number} limit - Maximum number of users to return
   * @returns {Promise} { users: [], count: number }
   */
  getUsers: (sortBy = null, limit = null) => {
    const params = new URLSearchParams()
    if (sortBy) params.append('sort_by', sortBy)
    if (limit) params.append('limit', limit)
    const queryString = params.toString()
    return api.get(`/admin/users${queryString ? `?${queryString}` : ''}`)
  },

  /**
   * Get all sessions with filtering (admin only)
   * @param {string} status - Filter by status: 'IN_PROGRESS', 'COMPLETED', 'FAILED'
   * @param {number} limit - Maximum number of sessions to return
   * @returns {Promise} { sessions: [], count: number }
   */
  getSessions: (status = null, limit = null) => {
    const params = new URLSearchParams()
    if (status) params.append('status', status)
    if (limit) params.append('limit', limit)
    const queryString = params.toString()
    return api.get(`/admin/sessions${queryString ? `?${queryString}` : ''}`)
  },

  /**
   * Get security insights including MITM detection (admin only)
   * @returns {Promise} Security insights with trends
   */
  getSecurityInsights: () => api.get('/admin/security/insights'),

  /**
   * Purge all users and sessions (admin only - DANGEROUS)
   * @returns {Promise} Success message
   */
  purgeAllData: () => api.delete('/admin/purge?confirm=DELETE_ALL_DATA'),

  /**
   * Update user (admin only)
   * @param {string} userId - User UUID
   * @param {Object} data - Update data (role, is_active, etc.)
   * @returns {Promise} Updated user data
   */
  updateUser: (userId, data) => api.put(`/admin/users/${userId}`, data),

  /**
   * Delete user and all their data (admin only)
   * @param {string} userId - User ID
   * @returns {Promise} Success message
   */
  deleteUser: (userId) => api.delete(`/admin/users/${userId}`),

  /**
   * Delete a session (admin only - can delete any session)
   * @param {string} sessionId - Session UUID
   * @param {string} reason - Optional deletion reason
   * @returns {Promise} Success message
   */
  deleteSession: (sessionId, reason = null) =>
    api.delete(`/sessions/${sessionId}/delete`, { data: { reason } }),

  /**
   * Get MITM detection statistics (admin only)
   * @returns {Promise} MITM statistics
   */
  getMitmStatistics: () => api.get('/admin/mitm/statistics'),

  /**
   * Ingest MITM detection report (admin only)
   * @param {Object} data - { session_id, failure_reason, metadata }
   * @returns {Promise} Success message
   */
  ingestMitm: (data) => api.post('/admin/mitm/ingest', data),

  /**
   * Trigger cleanup tasks manually (admin only)
   * @param {string} cleanupType - Type of cleanup: 'expired_sessions', 'orphaned_files', 'old_audit_logs'
   * @returns {Promise} Cleanup summary
   */
  triggerCleanup: (cleanupType) => api.post('/admin/cleanup/trigger', { cleanup_type: cleanupType }),

  /**
   * Suspend user account (admin only)
   * @param {string} userId - User UUID
   * @param {string} reason - Suspension reason
   * @returns {Promise} Updated user data
   */
  suspendUser: (userId, reason = null) => api.put(`/admin/users/${userId}`, {
    is_active: false,
    reason
  }),

  /**
   * Activate user account (admin only)
   * @param {string} userId - User UUID
   * @returns {Promise} Updated user data
   */
  activateUser: (userId) => api.put(`/admin/users/${userId}`, {
    is_active: true
  }),

  /**
   * Get user activity logs (admin only)
   * @param {string} userId - User UUID
   * @param {number} limit - Maximum number of logs to return
   * @returns {Promise} { user_id, activity_logs: [], total }
   */
  getUserActivity: (userId, limit = 100) => {
    const params = new URLSearchParams()
    params.append('limit', limit)
    return api.get(`/admin/users/${userId}/activity?${params.toString()}`)
  },

  /**
   * Export session report (admin only)
   * @param {string} format - 'json' or 'csv'
   * @param {number} days - Number of days to include
   * @returns {Promise} Report data or CSV blob
   */
  exportSessionReport: (format = 'json', days = 30) => {
    const params = new URLSearchParams()
    params.append('format', format)
    params.append('days', days)

    if (format === 'csv') {
      return api.get(`/admin/reports/sessions?${params.toString()}`, {
        responseType: 'blob'
      })
    }
    return api.get(`/admin/reports/sessions?${params.toString()}`)
  },

  /**
   * Export user report (admin only)
   * @param {string} format - 'json' or 'csv'
   * @returns {Promise} Report data or CSV blob
   */
  exportUserReport: (format = 'json') => {
    const params = new URLSearchParams()
    params.append('format', format)

    if (format === 'csv') {
      return api.get(`/admin/reports/users?${params.toString()}`, {
        responseType: 'blob'
      })
    }
    return api.get(`/admin/reports/users?${params.toString()}`)
  },
}

// ============================================
// HEALTH API - System Health & Info
// ============================================
export const healthAPI = {
  /**
   * Health check endpoint
   * @returns {Promise} { status, database, service, timestamp }
   */
  check: () => api.get('/health'),

  /**
   * API information
   * @returns {Promise} { name, version, description, framework, database }
   */
  info: () => api.get('/api/info'),
}

// ============================================
// INTERCEPTX API - Session Monitoring
// ============================================
export const interceptxAPI = {
  /**
   * Check InterceptX service health
   * @returns {Promise} { status, message, url }
   */
  health: () => api.get('/interceptx/health'),

  /**
   * Get all monitored sessions from InterceptX
   * @returns {Promise} Array of session monitoring data
   */
  getSessions: () => api.get('/interceptx/sessions'),

  /**
   * Get monitoring details for a specific session
   * @param {string} sessionId - Session UUID
   * @returns {Promise} Session monitoring details with verdict
   */
  getSession: (sessionId) => api.get(`/interceptx/sessions/${sessionId}`),

  /**
   * Record RTT measurement for a session
   * @param {string} sessionId - Session UUID
   * @param {number} rttMs - Round-trip time in milliseconds
   * @returns {Promise} { recorded: boolean }
   */
  recordRTT: (sessionId, rttMs) => api.post(`/interceptx/sessions/${sessionId}/rtt`, { rtt_ms: rttMs }),

  /**
   * Verify fingerprint for a session
   * @param {string} sessionId - Session UUID
   * @param {string} fingerprint - Fingerprint to verify
   * @returns {Promise} { fingerprint_match, verdict }
   */
  verifyFingerprint: (sessionId, fingerprint) =>
    api.post(`/interceptx/sessions/${sessionId}/verify`, { fingerprint }),

  /**
   * Get aggregated monitoring statistics
   * @returns {Promise} { total, ok, suspicious, compromised }
   */
  getStats: () => api.get('/interceptx/stats'),

  /**
   * Get RTT feeder background service status
   * @returns {Promise} { running, active_sessions, session_ids }
   */
  getFeederStatus: () => api.get('/interceptx/feeder/status'),
}

// ============================================
// UTILITY FUNCTIONS
// ============================================

/**
 * Download file from blob
 * @param {Blob} blob - File blob
 * @param {string} filename - Filename for download
 */
export const downloadFile = (blob, filename) => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', filename)
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

/**
 * Handle API errors with toast notifications
 * @param {Error} error - Axios error object
 * @param {string} defaultMessage - Default error message
 */
export const handleApiError = (error, defaultMessage = 'An error occurred') => {
  if (error.response) {
    // Server responded with error
    const message = error.response.data?.error || error.response.data?.message || defaultMessage
    toast.error(message)
    console.error('API Error:', error.response.status, message)
  } else if (error.request) {
    // Request made but no response
    toast.error('No response from server. Please check your connection.')
    console.error('Network Error:', error.request)
  } else {
    // Something else happened
    toast.error(defaultMessage)
    console.error('Error:', error.message)
  }
}

export default api
