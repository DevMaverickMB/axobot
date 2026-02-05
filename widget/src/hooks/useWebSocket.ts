/**
 * WebSocket Hook for real-time chat communication
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { useStore } from './useStore';
import type { WSClientMessage, WSServerMessage, Message } from '@/types';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number>();
  const [isConnected, setIsConnected] = useState(false);

  const {
    session,
    conversationId,
    addMessage,
    updateLastMessage,
    setConversationId,
    setTyping,
    setLoading,
    setError,
  } = useStore();

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (!session?.token || wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    const wsUrl = `${API_URL.replace('http', 'ws')}/v1/chat/ws?token=${session.token}`;

    try {
      const ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        console.log('[AxoBot] WebSocket connected');
        setIsConnected(true);
        setError(null);
      };

      ws.onmessage = (event) => {
        try {
          const message: WSServerMessage = JSON.parse(event.data);
          handleMessage(message);
        } catch (e) {
          console.error('[AxoBot] Failed to parse message:', e);
        }
      };

      ws.onerror = (error) => {
        console.error('[AxoBot] WebSocket error:', error);
        setError('Connection error. Please try again.');
      };

      ws.onclose = (event) => {
        console.log('[AxoBot] WebSocket closed:', event.code);
        setIsConnected(false);
        wsRef.current = null;

        // Reconnect with exponential backoff
        if (event.code !== 1000) {
          reconnectTimeoutRef.current = window.setTimeout(() => {
            connect();
          }, 3000);
        }
      };

      wsRef.current = ws;
    } catch (error) {
      console.error('[AxoBot] Failed to connect:', error);
      setError('Failed to connect. Please refresh and try again.');
    }
  }, [session?.token, setError]);

  // Handle incoming messages
  const handleMessage = useCallback(
    (message: WSServerMessage) => {
      switch (message.type) {
        case 'typing':
          setTyping(true);
          setLoading(false);
          break;

        case 'token':
          // Streaming token - append to last message
          if (message.payload.content) {
            updateLastMessage(message.payload.content);
          }
          setTyping(false);
          break;

        case 'message_complete':
          // Message complete - update with sources
          setTyping(false);
          setLoading(false);

          if (message.payload.conversation_id) {
            setConversationId(message.payload.conversation_id);
          }

          if (message.payload.sources) {
            updateLastMessage('', message.payload.sources);
          }
          break;

        case 'tool_status':
          // Tool execution update
          console.log('[AxoBot] Tool status:', message.payload);
          break;

        case 'error':
          setTyping(false);
          setLoading(false);
          setError(message.payload.message || 'An error occurred');
          break;

        default:
          console.log('[AxoBot] Unknown message type:', message.type);
      }
    },
    [updateLastMessage, setConversationId, setTyping, setLoading, setError]
  );

  // Send message
  const sendMessage = useCallback(
    (content: string) => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        setError('Not connected. Please try again.');
        return;
      }

      // Add user message to store immediately
      const userMessage: Message = {
        id: `msg_${Date.now()}`,
        role: 'user',
        content,
        timestamp: new Date(),
      };
      addMessage(userMessage);

      // Add placeholder for assistant response
      const assistantMessage: Message = {
        id: `msg_${Date.now() + 1}`,
        role: 'assistant',
        content: '',
        timestamp: new Date(),
        isStreaming: true,
      };
      addMessage(assistantMessage);

      // Set loading state
      setLoading(true);

      // Send to server
      const wsMessage: WSClientMessage = {
        type: 'user_message',
        payload: {
          content,
          conversation_id: conversationId || undefined,
          metadata: {
            page_url: window.location.href,
            referrer: document.referrer,
          },
        },
      };

      wsRef.current.send(JSON.stringify(wsMessage));
    },
    [conversationId, addMessage, setLoading, setError]
  );

  // Stop generation
  const stopGeneration = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'stop_generation', payload: {} }));
    }
  }, []);

  // Disconnect
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close(1000, 'User disconnected');
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  // Auto-connect when session is available
  useEffect(() => {
    if (session?.token) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [session?.token, connect, disconnect]);

  return {
    isConnected,
    sendMessage,
    stopGeneration,
    connect,
    disconnect,
  };
}
