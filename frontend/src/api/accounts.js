import api from './client.js'
import { useAuthStore } from '../features/auth/auth-store.js'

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
  requestPasswordReset: (email) => api.post('/auth/password-reset/request', { email }),
  confirmPasswordReset: (data) => api.post('/auth/password-reset/confirm', data),

  /**
   * Logout current user
   * @returns {Promise} Resolved promise
   */
  logout: async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      useAuthStore.getState().logout()
    }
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

}
