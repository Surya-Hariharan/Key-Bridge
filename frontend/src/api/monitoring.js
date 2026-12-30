import api from './client.js'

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
   * Get aggregated monitoring statistics
   * @returns {Promise} { total, ok, suspicious, compromised }
   */
  getStats: () => api.get('/interceptx/stats'),

}
