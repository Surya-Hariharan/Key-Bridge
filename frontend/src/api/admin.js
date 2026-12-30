import api from './client.js'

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
