import api from './client.js'

// HEARTBEAT API - Keep session alive and track online status
// ============================================
/**
 * Send heartbeat to update user's last activity timestamp
 * @returns {Promise} Status response
 */
export const heartbeat = () => api.post('/heartbeat')
