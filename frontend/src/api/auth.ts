// Auth API endpoints
import { apiClient } from './client';

export interface RegisterData {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface LoginData {
  email: string;
  password: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: {
    user_id: string;
    email: string;
    first_name: string;
    last_name: string;
    last_login_at: string;
  };
}

export interface UserResponse {
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  last_login_at?: string;
}

export const authApi = {
  register: async (data: RegisterData): Promise<UserResponse> => {
    return apiClient<UserResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
      requiresAuth: false,
    });
  },
  
  login: async (data: LoginData): Promise<AuthResponse> => {
    return apiClient<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
      requiresAuth: false,
    });
  },
  
  refresh: async (refreshToken: string): Promise<AuthResponse> => {
    return apiClient<AuthResponse>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
      requiresAuth: false,
    });
  },
  
  verifyEmail: async (email: string, verification_code: string): Promise<{ verified: boolean; message: string }> => {
    return apiClient<{ verified: boolean; message: string }>('/auth/verify-email', {
      method: 'POST',
      body: JSON.stringify({ email, verification_code }),
      requiresAuth: false,
    });
  },
  
  me: async (): Promise<UserResponse> => {
    return apiClient<UserResponse>('/auth/me', {
      method: 'GET',
      requiresAuth: true,
    });
  },
  
  changePassword: async (current_password: string, new_password: string): Promise<{ success: boolean; message: string }> => {
    return apiClient<{ success: boolean; message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password }),
      requiresAuth: true,
    });
  },

  resendVerification: async (email: string): Promise<{ sent: boolean; message: string }> => {
    return apiClient<{ sent: boolean; message: string }>('/auth/resend-verification', {
      method: 'POST',
      body: JSON.stringify({ email }),
      requiresAuth: false,
    });
  },
};
