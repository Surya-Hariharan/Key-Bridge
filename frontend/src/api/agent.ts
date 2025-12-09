// Agent API endpoints
import { apiClient } from './client';

export interface RiskAssessment {
  session_id: string;
  recipient_email: string;
  risk_score: number;
  risk_level: string;
  anomaly_detected: boolean;
  confidence: number;
  recommendations: string[];
  features: Record<string, any>;
}

export interface AgentAction {
  action_id: string;
  session_id: string;
  action_type: 'SUSPEND_SESSION' | 'REKEY_SESSION' | 'NOTIFY_OWNER' | 'BLOCK_ACCESS';
  risk_score: number;
  rationale: string;
  status: 'pending' | 'completed' | 'failed';
  triggered_at: string;
  completed_at?: string;
  error_message?: string;
}

export interface SystemStats {
  active_sessions: number;
  total_users: number;
  recent_agent_actions: number;
  timestamp: string;
}

export const agentApi = {
  getAssessments: async (): Promise<RiskAssessment[]> => {
    return apiClient<RiskAssessment[]>('/agent/assessments', {
      method: 'GET',
      requiresAuth: true,
    });
  },
  
  assessSession: async (sessionId: string): Promise<RiskAssessment> => {
    return apiClient<RiskAssessment>(`/agent/assess/${sessionId}`, {
      method: 'POST',
      requiresAuth: true,
    });
  },
  
  triggerAction: async (data: {
    session_id: string;
    action_type: string;
    risk_score?: number;
    rationale?: string;
  }): Promise<{ action_id: string }> => {
    return apiClient<{ action_id: string }>('/agent/action', {
      method: 'POST',
      body: JSON.stringify(data),
      requiresAuth: true,
    });
  },
  
  getActions: async (sessionId?: string, limit: number = 50): Promise<AgentAction[]> => {
    const params = new URLSearchParams();
    if (sessionId) params.append('session_id', sessionId);
    if (limit) params.append('limit', limit.toString());
    
    const queryString = params.toString();
    const endpoint = `/agent/actions${queryString ? `?${queryString}` : ''}`;
    
    return apiClient<AgentAction[]>(endpoint, {
      method: 'GET',
      requiresAuth: true,
    });
  },

  getStats: async (): Promise<SystemStats> => {
    return apiClient<SystemStats>('/admin/stats', {
      method: 'GET',
      requiresAuth: true,
    });
  },
};
