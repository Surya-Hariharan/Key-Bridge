// API client wrapper for KeyBridge backend
// Store JWT in memory only (not localStorage) for security

let authToken: string | null = null;

export const setAuthToken = (token: string | null) => {
  authToken = token;
};

export const getAuthToken = () => authToken;

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

interface ApiOptions extends RequestInit {
  requiresAuth?: boolean;
  isFormData?: boolean;
}

async function apiRequest<T>(endpoint: string, options: ApiOptions = {}): Promise<T> {
  const { requiresAuth = false, isFormData = false, ...fetchOptions } = options;
  
  const headers: HeadersInit = isFormData ? {} : {
    'Content-Type': 'application/json',
  };

  if (fetchOptions.headers) {
    Object.assign(headers, fetchOptions.headers);
  }

  if (requiresAuth && authToken) {
    (headers as Record<string, string>)['Authorization'] = `Bearer ${authToken}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: `HTTP ${response.status}` }));
    throw new Error(errorData.detail || `API Error: ${response.status}`);
  }

  // Handle blob responses (file downloads)
  const contentType = response.headers.get('content-type');
  if (contentType?.includes('application/octet-stream')) {
    return response.blob() as Promise<T>;
  }

  return response.json();
}

// Types
export const api = {
  // Auth
  register: (email: string, password: string) =>
    apiRequest('/auth/register', { 
      method: 'POST', 
      body: JSON.stringify({ email, password }), 
      requiresAuth: false 
    }),
  
  login: (email: string, password: string) =>
    apiRequest<{ token: string }>('/auth/login', { 
      method: 'POST', 
      body: JSON.stringify({ email, password }), 
      requiresAuth: false 
    }),
  
  // DH flows
  initiateSession: async (recipientEmail: string, ttlSeconds?: number, file?: File) => {
    const formData = new FormData();
    formData.append('recipient_email', recipientEmail);
    if (ttlSeconds) {
      formData.append('expiry_seconds', ttlSeconds.toString());
    }
    if (file) {
      formData.append('file', file);
    }
    
    return apiRequest('/dh/initiate', { 
      method: 'POST', 
      body: formData,
      isFormData: true,
      requiresAuth: false
    });
  },
  
  completeSession: (sessionId: string, clientPub: string) =>
    apiRequest('/dh/complete', { 
      method: 'POST', 
      body: JSON.stringify({ session_id: sessionId, client_pub: clientPub }),
      requiresAuth: false
    }),
  
  // OOB Token verification
  verifyOobToken: (linkCode: string) =>
    apiRequest('/oob/verify', { 
      method: 'POST', 
      body: JSON.stringify({ link_code: linkCode }),
      requiresAuth: false
    }),
  
  // File reconstruction
  reconstructFile: async (reconstructionToken: string): Promise<{ blob: Blob; filename: string }> => {
    const response = await fetch(`${API_BASE}/oob/reconstruct`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reconstruction_token: reconstructionToken }),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Download failed' }));
      throw new Error(errorData.detail || `HTTP ${response.status}`);
    }

    const blob = await response.blob();
    
    // Extract filename from Content-Disposition header
    const contentDisposition = response.headers.get('Content-Disposition');
    let filename = 'decrypted_file.bin';
    
    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
      if (filenameMatch && filenameMatch[1]) {
        filename = filenameMatch[1];
      }
    }

    return { blob, filename };
  },
  
  // Sessions & Audit (if auth is implemented)
  getSessions: () =>
    apiRequest<{ sessions: Session[] }>('/sessions', { requiresAuth: true }),
  
  getSessionAudit: (sessionId: string) =>
    apiRequest(`/sessions/${sessionId}/audit`, { requiresAuth: true }),
  
  exportSession: (sessionId: string) =>
    apiRequest(`/sessions/${sessionId}/export`, { requiresAuth: true }),
};

// Types
export interface Session {
  session_id: string;
  initiator_email: string;
  recipient_email: string;
  status: SessionStatus;
  created_at: string;
  expires_at: string;
  vrh_tag: string;
  file?: { name: string; size: number };
}

export type SessionStatus = 'pending' | 'token_created' | 'delivered' | 'verified' | 'used' | 'expired' | 'revoked';

export interface AuditEvent {
  event_type: string;
  actor: 'server' | 'initiator' | 'responder' | 'worker';
  time: string;
  metadata: Record<string, unknown>;
}
