/**
 * Shared Types for AxoBot Platform
 */

// Tenant Types
export interface Tenant {
  id: string;
  name: string;
  email: string;
  websiteUrl?: string;
  plan: string;
  isActive: boolean;
  createdAt: Date;
}

// Widget Config Types
export interface WidgetConfig {
  tenantId: string;
  primaryColor: string;
  secondaryColor: string;
  position: 'bottom-right' | 'bottom-left';
  botName: string;
  avatarUrl?: string;
  greeting: string;
  placeholder: string;
  language: string;
  showSources: boolean;
  collectFeedback: boolean;
}

// Message Types
export interface Message {
  id: string;
  conversationId: string;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  sources?: Source[];
  toolCalls?: ToolCall[];
  tokensUsed?: number;
  latencyMs?: number;
  createdAt: Date;
}

export interface Source {
  title: string;
  url: string;
  snippet?: string;
}

export interface ToolCall {
  toolName: string;
  parameters: Record<string, unknown>;
  result?: unknown;
}

// Conversation Types
export interface Conversation {
  id: string;
  tenantId: string;
  sessionId: string;
  status: 'active' | 'resolved' | 'handed_off' | 'abandoned';
  resolutionType?: 'bot' | 'human' | 'abandoned';
  satisfactionRating?: number;
  pageUrl?: string;
  startedAt: Date;
  endedAt?: Date;
}

// Session Types
export interface Session {
  id: string;
  tenantId: string;
  fingerprint?: string;
  userId?: string;
  email?: string;
  name?: string;
  createdAt: Date;
  lastSeenAt: Date;
}

// Knowledge Types
export interface KnowledgeSource {
  id: string;
  tenantId: string;
  sourceType: 'webpage' | 'pdf' | 'docx' | 'txt' | 'csv' | 'manual';
  url?: string;
  title?: string;
  filename?: string;
  status: 'pending' | 'processing' | 'indexed' | 'failed';
  chunkCount: number;
  createdAt: Date;
  lastIndexedAt?: Date;
}

// Tool Types
export interface Tool {
  id: string;
  tenantId: string;
  name: string;
  description?: string;
  toolType: 'native' | 'webhook' | 'calendly' | 'hubspot' | 'slack';
  parametersSchema: Record<string, unknown>;
  config: Record<string, unknown>;
  confirmationRequired: boolean;
  enabled: boolean;
}

// Analytics Types
export interface AnalyticsMetrics {
  totalConversations: number;
  totalMessages: number;
  avgMessagesPerConversation: number;
  resolutionRate: number;
  avgResponseTimeMs?: number;
  handoffRate: number;
  satisfactionScore?: number;
}

// API Response Types
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
  };
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  hasMore: boolean;
}
