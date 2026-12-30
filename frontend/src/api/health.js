import api from './client.js'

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
