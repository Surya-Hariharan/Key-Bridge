// Sessions API endpoints
import { apiClient } from './client';

export interface CreateSessionData {
  recipient_email: string;
  document_name?: string;
  expires_hours?: number;
  file?: File;
}

export interface Session {
  session_id: string;
  owner_id: string;
  recipient_email: string;
  document_name?: string;
  status: SessionStatus;
  created_at: string;
  expires_at: string;
  last_accessed_at?: string;
  half_inband_hint?: string;
  risk_score?: number;
  document_size?: number;
}

export type SessionStatus = 'active' | 'verified' | 'used' | 'expired' | 'revoked' | 'suspended';

export interface CreateSessionResponse {
  session_id: string;
  half_inband_hint: string;
  oob_sent: boolean;
  expires_at: string;
}

export interface ConfirmOobData {
  half_inband_user_input: string;
  half_oob_user_input: string;
}

export interface ConfirmOobResponse {
  access_granted: boolean;
  download_token?: string;
}

export interface AuditEvent {
  event_type: string;
  actor: 'server' | 'initiator' | 'responder' | 'worker' | 'agent';
  timestamp: string;
  metadata: Record<string, unknown>;
}

export const sessionsApi = {
  list: async (): Promise<Session[]> => {
    return apiClient<Session[]>('/sessions', {
      method: 'GET',
      requiresAuth: true,
    });
  },
  
  get: async (sessionId: string): Promise<Session> => {
    return apiClient<Session>(`/sessions/${sessionId}`, {
      method: 'GET',
      requiresAuth: true,
    });
  },
  
  create: async (data: CreateSessionData): Promise<CreateSessionResponse> => {
    if (data.file) {
      // Create session with file upload
      const formData = new FormData();
      formData.append('recipient_email', data.recipient_email);
      if (data.document_name) formData.append('document_name', data.document_name);
      if (data.expires_hours) formData.append('expires_hours', data.expires_hours.toString());
      formData.append('file', data.file);
      
      return apiClient<CreateSessionResponse>('/sessions/upload', {
        method: 'POST',
        body: formData,
        isFormData: true,
        requiresAuth: true,
      });
    } else {
      // Create session without file
      return apiClient<CreateSessionResponse>('/sessions', {
        method: 'POST',
        body: JSON.stringify({
          recipient_email: data.recipient_email,
          document_name: data.document_name,
          expires_hours: data.expires_hours || 24
        }),
        requiresAuth: true,
      });
    }
  },
  
  confirmOob: async (sessionId: string, data: ConfirmOobData): Promise<ConfirmOobResponse> => {
    return apiClient<ConfirmOobResponse>('/sessions/access', {
      method: 'POST',
      body: JSON.stringify({
        session_id: sessionId,
        half_inband: data.half_inband_user_input,
        half_oob: data.half_oob_user_input
      }),
      requiresAuth: false,
    });
  },
  
  download: async (sessionId: string, data: ConfirmOobData): Promise<Blob> => {
    return apiClient<Blob>('/sessions/download', {
      method: 'POST',
      body: JSON.stringify({
        session_id: sessionId,
        half_inband: data.half_inband_user_input,
        half_oob: data.half_oob_user_input
      }),
      requiresAuth: false,
      expectBinary: true,
    });
  },
  
  rekey: async (sessionId: string): Promise<{ status: string }> => {
    return apiClient<{ status: string }>(`/sessions/${sessionId}/rekey`, {
      method: 'POST',
      requiresAuth: true,
    });
  },
  
  suspend: async (sessionId: string, reason: string): Promise<{ message: string }> => {
    return apiClient<{ message: string }>(`/sessions/${sessionId}/suspend`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
      requiresAuth: true,
    });
  },

  getAudit: async (sessionId: string): Promise<AuditEvent[]> => {
    return apiClient<AuditEvent[]>(`/sessions/${sessionId}/audit`, {
      method: 'GET',
      requiresAuth: true,
    });
  },
  
  export: async (sessionId: string, format: 'json' | 'csv' | 'pdf' | 'zip'): Promise<Blob> => {
    return apiClient<Blob>(`/sessions/${sessionId}/export?format=${format}`, {
      method: 'GET',
      requiresAuth: true,
      expectBinary: true,
    });
  },
};
