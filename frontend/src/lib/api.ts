// API client wrapper for KeyBridge backend
// Store JWT in memory only (not localStorage) for security

let authToken: string | null = null;

export const setAuthToken = (token: string | null) => {
  authToken = token;
};

export const getAuthToken = () => authToken;

const API_BASE = '/api/v1';

interface ApiOptions extends RequestInit {
  requiresAuth?: boolean;
}

async function apiRequest<T>(endpoint: string, options: ApiOptions = {}): Promise<T> {
  const { requiresAuth = true, ...fetchOptions } = options;
  
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...fetchOptions.headers,
  };

  if (requiresAuth && authToken) {
    (headers as Record<string, string>)['Authorization'] = `Bearer ${authToken}`;
  }

  // Mock API responses for demo
  const mockResponse = getMockResponse(endpoint, fetchOptions.method || 'GET', fetchOptions.body);
  if (mockResponse) {
    return new Promise((resolve) => {
      setTimeout(() => resolve(mockResponse as T), 500 + Math.random() * 500);
    });
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  if (!response.ok) {
    throw new Error(`API Error: ${response.status}`);
  }

  return response.json();
}

// Mock data for demo purposes
function getMockResponse(endpoint: string, method: string, body?: BodyInit | null): unknown {
  const sessionId = crypto.randomUUID();
  const tokenId = crypto.randomUUID();
  
  if (endpoint.includes('/dh/initiate') && method === 'POST') {
    return {
      session_id: sessionId,
      server_pub: 'mock_server_public_key_' + sessionId.slice(0, 8),
      params: { p_bits: 3072, curve: 'FFDHE3072' },
      vrh_tag: generateMockHash(),
      status: 'pending',
      created_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + 3600000).toISOString(),
    };
  }
  
  if (endpoint.includes('/dh/complete') && method === 'POST') {
    return {
      token_id: tokenId,
      status: 'token_created',
      vrh_tag: generateMockHash(),
    };
  }
  
  if (endpoint.includes('/oob/verify') && method === 'POST') {
    return {
      reconstruction_token: 'recon_' + crypto.randomUUID(),
      expires_in: 60,
      status: 'verified',
    };
  }
  
  if (endpoint.includes('/oob/status')) {
    return {
      token_id: tokenId,
      status: ['pending', 'delivered', 'verified'][Math.floor(Math.random() * 3)],
      issued_at: new Date(Date.now() - 300000).toISOString(),
      expiry_at: new Date(Date.now() + 3600000).toISOString(),
      signature_kid: 'key-001',
      signature_algo: 'ES256',
    };
  }
  
  if (endpoint.includes('/sessions') && !endpoint.includes('audit') && !endpoint.includes('export')) {
    return {
      sessions: generateMockSessions(),
    };
  }
  
  if (endpoint.includes('/audit')) {
    return {
      events: generateMockAuditEvents(),
    };
  }
  
  return null;
}

function generateMockHash(): string {
  const chars = '0123456789abcdef';
  return Array.from({ length: 64 }, () => chars[Math.floor(Math.random() * 16)]).join('');
}

function generateMockSessions() {
  return [
    {
      session_id: crypto.randomUUID(),
      initiator_email: 'alice@example.com',
      recipient_email: 'bob@example.com',
      status: 'verified',
      created_at: new Date(Date.now() - 7200000).toISOString(),
      expires_at: new Date(Date.now() + 3600000).toISOString(),
      vrh_tag: generateMockHash(),
      file: { name: 'document.pdf', size: 1024000 },
    },
    {
      session_id: crypto.randomUUID(),
      initiator_email: 'alice@example.com',
      recipient_email: 'charlie@example.com',
      status: 'pending',
      created_at: new Date(Date.now() - 3600000).toISOString(),
      expires_at: new Date(Date.now() + 7200000).toISOString(),
      vrh_tag: generateMockHash(),
    },
    {
      session_id: crypto.randomUUID(),
      initiator_email: 'alice@example.com',
      recipient_email: 'dave@example.com',
      status: 'token_created',
      created_at: new Date(Date.now() - 1800000).toISOString(),
      expires_at: new Date(Date.now() + 5400000).toISOString(),
      vrh_tag: generateMockHash(),
      file: { name: 'secrets.zip', size: 5120000 },
    },
  ];
}

function generateMockAuditEvents() {
  const baseTime = Date.now();
  return [
    { event_type: 'session_created', actor: 'initiator', time: new Date(baseTime - 600000).toISOString(), metadata: { session_id: 'sess_001' } },
    { event_type: 'public_key_received', actor: 'server', time: new Date(baseTime - 590000).toISOString(), metadata: { vrh_tag: generateMockHash().slice(0, 16) } },
    { event_type: 'vrh_verified', actor: 'server', time: new Date(baseTime - 580000).toISOString(), metadata: { status: 'valid' } },
    { event_type: 'token_created', actor: 'server', time: new Date(baseTime - 570000).toISOString(), metadata: { token_id: 'tok_001', signature_kid: 'key-001' } },
    { event_type: 'token_enqueued', actor: 'worker', time: new Date(baseTime - 560000).toISOString(), metadata: { queue: 'email' } },
    { event_type: 'token_sent', actor: 'worker', time: new Date(baseTime - 550000).toISOString(), metadata: { email: 'bob@example.com' } },
    { event_type: 'token_delivered', actor: 'server', time: new Date(baseTime - 300000).toISOString(), metadata: { delivery_status: 'success' } },
    { event_type: 'token_verified', actor: 'responder', time: new Date(baseTime - 120000).toISOString(), metadata: { token_id: 'tok_001' } },
    { event_type: 'file_decrypted', actor: 'server', time: new Date(baseTime - 60000).toISOString(), metadata: { file_id: 'file_001' } },
  ];
}

// API methods
export const api = {
  // Auth
  register: (email: string, password: string) =>
    apiRequest('/auth/register', { method: 'POST', body: JSON.stringify({ email, password }), requiresAuth: false }),
  
  login: (email: string, password: string) =>
    apiRequest<{ token: string }>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }), requiresAuth: false }),
  
  // DH flows
  initiateSession: (recipientEmail: string, ttlSeconds?: number, fileId?: string) =>
    apiRequest('/dh/initiate', { method: 'POST', body: JSON.stringify({ recipient_email: recipientEmail, ttl_seconds: ttlSeconds, file_id: fileId }) }),
  
  completeSession: (sessionId: string, clientPub: string) =>
    apiRequest('/dh/complete', { method: 'POST', body: JSON.stringify({ session_id: sessionId, client_pub: clientPub }) }),
  
  // Token & OOB
  getTokenStatus: (tokenId: string) =>
    apiRequest(`/oob/status?token_id=${tokenId}`),
  
  verifyToken: (tokenBlob: string, recipientEmail: string) =>
    apiRequest('/oob/verify', { method: 'POST', body: JSON.stringify({ token_blob: tokenBlob, recipient_email: recipientEmail }) }),
  
  getVerifyProof: (tokenId: string) =>
    apiRequest(`/oob/verify/proof?token_id=${tokenId}`),
  
  // Sessions & Audit
  getSessions: () =>
    apiRequest<{ sessions: Session[] }>('/sessions'),
  
  getSessionAudit: (sessionId: string) =>
    apiRequest(`/sessions/${sessionId}/audit`),
  
  exportSession: (sessionId: string) =>
    apiRequest(`/sessions/${sessionId}/export`),
  
  // Decrypt
  reconstruct: (sessionId: string, fileId: string, reconstructionToken: string) =>
    apiRequest('/reconstruct', { 
      method: 'POST', 
      body: JSON.stringify({ session_id: sessionId, operation: 'decrypt', file_id: fileId }),
      headers: { Authorization: `Bearer ${reconstructionToken}` }
    }),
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
