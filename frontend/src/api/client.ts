// Enhanced API client for KeyBridge
import { useAuthStore } from '@/state/authStore';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

interface RequestOptions extends RequestInit {
  requiresAuth?: boolean;
  isFormData?: boolean;
  expectBinary?: boolean;
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { requiresAuth = true, isFormData = false, expectBinary = false, ...fetchOptions } = options;
  
  const headers: HeadersInit = {
    ...fetchOptions.headers,
  };

  if (!isFormData) {
    (headers as Record<string, string>)['Content-Type'] = 'application/json';
  }

  const accessToken = useAuthStore.getState().accessToken;
  if (requiresAuth && accessToken) {
    (headers as Record<string, string>)['Authorization'] = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  // Handle specific error codes
  if (!response.ok) {
    let errorMessage = `API Error: ${response.status}`;
    
    switch (response.status) {
      case 401:
        errorMessage = 'Session expired. Please log in again.';
        useAuthStore.getState().clearAuth();
        break;
      case 403:
        errorMessage = 'You do not have permission to perform this action.';
        break;
      case 404:
        errorMessage = 'Resource not found.';
        break;
      case 410:
        errorMessage = 'This link has expired or already been used.';
        break;
      case 413:
        errorMessage = 'File too large. Maximum size is 50MB.';
        break;
      case 429:
        errorMessage = 'Too many requests. Please try again later.';
        break;
      default:
        try {
          const errorData = await response.json();
          errorMessage = errorData.message || errorData.error || errorMessage;
        } catch {
          // Use default message
        }
    }
    
    throw new ApiError(errorMessage, response.status);
  }

  if (expectBinary) {
    return response.blob() as unknown as T;
  }

  return response.json();
}

// Query key factory for React Query
export const queryKeys = {
  sessions: {
    all: ['sessions'] as const,
    list: () => [...queryKeys.sessions.all, 'list'] as const,
    detail: (id: string) => [...queryKeys.sessions.all, 'detail', id] as const,
    audit: (id: string) => [...queryKeys.sessions.all, 'audit', id] as const,
  },
  agent: {
    status: ['agent', 'status'] as const,
  },
  files: {
    all: ['files'] as const,
    list: () => [...queryKeys.files.all, 'list'] as const,
  },
  alerts: {
    all: ['alerts'] as const,
    list: () => [...queryKeys.alerts.all, 'list'] as const,
  },
};
