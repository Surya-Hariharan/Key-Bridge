import api from './api';
import storage from '../utils/storage';

/**
 * Authentication Service
 * Handles user login, logout, and token management with real backend API
 */

/**
 * Login user with username and password
 * @param {string} username
 * @param {string} password  
 * @returns {Promise<{success: boolean, token?: string, error?: string}>}
 */
export const login = async (username, password) => {
  try {
    console.log('🔐 Attempting login with username:', username);
    
    // Create FormData for OAuth2PasswordRequestForm
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);

    console.log('📡 Sending login request to /api/v1/auth/login');
    
    const response = await api.post('/api/v1/auth/login', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    console.log('✅ Login response:', response.status);
    
    const { access_token, token_type } = response.data;

    if (!access_token) {
      throw new Error('No access token received');
    }

    console.log('✅ Access token received, storing...');
    
    // Store token and user info
    storage.setItem('token', access_token);
    storage.setItem('username', username);

    console.log('✅ Login successful!');
    
    return { success: true, token: access_token };
  } catch (error) {
    console.error('❌ Login error:', error);
    console.error('❌ Error response:', error.response?.data);
    console.error('❌ Error status:', error.response?.status);
    
    const errorMessage = error.response?.data?.detail || 'Login failed. Please try again.';
    
    console.error('❌ Error message:', errorMessage);
    
    return { 
      success: false, 
      error: errorMessage
    };
  }
};

/**
 * Register a new user
 * @param {Object} userData - User registration data
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export const register = async (userData) => {
  try {
    await api.post('/api/v1/auth/register', userData);
    return { success: true };
  } catch (error) {
    console.error('Registration error:', error);
    
    const errorMessage = error.response?.data?.detail || 'Registration failed. Please try again.';
    
    return { 
      success: false, 
      error: errorMessage
    };
  }
};

/**
 * Logout current user
 */
export const logout = async () => {
  try {
    const token = storage.getItem('token');
    if (token) {
      // Call logout endpoint to create audit log
      await api.post('/api/v1/auth/logout').catch(() => {
        // Ignore logout API errors
      });
    }
  } catch (error) {
    console.error('Logout error:', error);
  } finally {
    // Clear local storage regardless of API call success
    storage.removeItem('token');
    storage.removeItem('user');
    storage.removeItem('username');
  }
};

/**
 * Check if user is authenticated
 * @returns {boolean}
 */
export const isAuthenticated = () => {
  try {
    return !!storage.getItem('token');
  } catch (error) {
    console.error('Auth check error:', error);
    return false;
  }
};

/**
 * Get stored authentication token
 * @returns {string|null}
 */
export const getToken = () => {
  try {
    return storage.getItem('token');
  } catch (error) {
    console.error('Get token error:', error);
    return null;
  }
};

/**
 * Get current user information
 * @returns {Promise<Object|null>}
 */
export const getCurrentUser = async () => {
  try {
    const response = await api.get('/api/v1/auth/me');
    const user = response.data;
    
    // Store user info
    localStorage.setItem('user', JSON.stringify(user));
    
    return user;
  } catch (error) {
    console.error('Get current user error:', error);
    
    // If unauthorized, clear token
    if (error.response?.status === 401) {
      logout();
    }
    
    return null;
  }
};

/**
 * Change user password
 * @param {string} currentPassword
 * @param {string} newPassword
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export const changePassword = async (currentPassword, newPassword) => {
  try {
    await api.post('/api/v1/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    });
    
    return { success: true };
  } catch (error) {
    console.error('Change password error:', error);
    
    const errorMessage = error.response?.data?.detail || 'Password change failed. Please try again.';
    
    return { 
      success: false, 
      error: errorMessage
    };
  }
};
