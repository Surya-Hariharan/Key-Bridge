// WebSocket hook for real-time updates
import { useEffect, useRef, useCallback, useState } from 'react';
import { useAuthStore } from '@/state/authStore';

interface SocketMessage {
  type: 'session_update' | 'agent_alert';
  payload: Record<string, unknown>;
}

interface UseSocketOptions {
  onSessionUpdate?: (data: { session_id: string; status: string; risk_score?: number }) => void;
  onAgentAlert?: (data: { type: string; message: string; session_id?: string; action?: string }) => void;
}

export function useSocket(options: UseSocketOptions = {}) {
  const { accessToken } = useAuthStore();
  const wsRef = useRef<WebSocket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<SocketMessage | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>();

  const connect = useCallback(() => {
    if (!accessToken) return;
    
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws';
    
    try {
      wsRef.current = new WebSocket(`${wsUrl}?token=${accessToken}`);
      
      wsRef.current.onopen = () => {
        setIsConnected(true);
        console.log('WebSocket connected');
      };
      
      wsRef.current.onmessage = (event) => {
        try {
          const message: SocketMessage = JSON.parse(event.data);
          setLastMessage(message);
          
          if (message.type === 'session_update' && options.onSessionUpdate) {
            options.onSessionUpdate(message.payload as { session_id: string; status: string; risk_score?: number });
          }
          
          if (message.type === 'agent_alert' && options.onAgentAlert) {
            options.onAgentAlert(message.payload as { type: string; message: string; session_id?: string; action?: string });
          }
        } catch (err) {
          console.error('Failed to parse WebSocket message:', err);
        }
      };
      
      wsRef.current.onclose = () => {
        setIsConnected(false);
        console.log('WebSocket disconnected, attempting reconnect...');
        
        // Attempt reconnect after 5 seconds
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, 5000);
      };
      
      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
    } catch (err) {
      console.error('Failed to create WebSocket connection:', err);
    }
  }, [accessToken, options]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  const sendMessage = useCallback((message: Record<string, unknown>) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    isConnected,
    lastMessage,
    sendMessage,
    connect,
    disconnect,
  };
}

// Mock socket for demo/development
export function useMockSocket(options: UseSocketOptions = {}) {
  const [isConnected, setIsConnected] = useState(true);
  
  useEffect(() => {
    // Simulate periodic updates for demo
    const interval = setInterval(() => {
      if (Math.random() > 0.8 && options.onAgentAlert) {
        options.onAgentAlert({
          type: 'info',
          message: 'System health check completed',
          action: 'acknowledge',
        });
      }
    }, 30000);
    
    return () => clearInterval(interval);
  }, [options]);
  
  return {
    isConnected,
    lastMessage: null,
    sendMessage: () => {},
    connect: () => setIsConnected(true),
    disconnect: () => setIsConnected(false),
  };
}
