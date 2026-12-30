import api from './client.js'

// SESSION API - Session Management & File Transfer
// ============================================
export const transferAPI = {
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
  downloadFile: (sessionId, fileId, grant) => api.get(`/sessions/${sessionId}/download/${fileId}`, {
    headers: { 'X-Download-Grant': grant },
    responseType: 'blob',
  }),

}
