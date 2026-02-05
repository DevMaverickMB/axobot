/**
 * Widget Configuration Types
 */

export interface WidgetConfig {
  tenantId: string;
  primaryColor?: string;
  secondaryColor?: string;
  position?: 'bottom-right' | 'bottom-left';
  greeting?: string;
  placeholder?: string;
  botName?: string;
  avatarUrl?: string;
  userHash?: string;
  language?: string;
  zIndex?: number;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: Source[];
  timestamp: Date;
  isStreaming?: boolean;
}

export interface Source {
  title: string;
  url: string;
  snippet?: string;
}

export interface SessionData {
  sessionId: string;
  token: string;
  expiresAt: Date;
}

export interface ConversationState {
  conversationId: string | null;
  messages: Message[];
  isLoading: boolean;
  isTyping: boolean;
  error: string | null;
}

// WebSocket message types
export interface WSClientMessage {
  type: 'user_message' | 'stop_generation' | 'typing_indicator';
  payload: {
    content?: string;
    conversation_id?: string;
    metadata?: {
      page_url?: string;
      referrer?: string;
    };
  };
}

export interface WSServerMessage {
  type: 'token' | 'message_complete' | 'tool_status' | 'error' | 'typing';
  payload: {
    content?: string;
    message_id?: string;
    conversation_id?: string;
    sources?: Source[];
    tool_name?: string;
    status?: string;
    error_code?: string;
    message?: string;
    latency_ms?: number;
  };
}
