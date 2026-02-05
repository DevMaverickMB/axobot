/**
 * Widget State Management using Zustand
 */

import { create } from 'zustand';
import type { Message, WidgetConfig, SessionData, Source } from '@/types';

interface WidgetState {
  // UI State
  isOpen: boolean;
  isMinimized: boolean;

  // Config
  config: WidgetConfig | null;

  // Session
  session: SessionData | null;

  // Conversation
  conversationId: string | null;
  messages: Message[];
  isLoading: boolean;
  isTyping: boolean;
  error: string | null;

  // Actions
  setOpen: (isOpen: boolean) => void;
  setMinimized: (isMinimized: boolean) => void;
  setConfig: (config: WidgetConfig) => void;
  setSession: (session: SessionData) => void;
  setConversationId: (id: string) => void;
  addMessage: (message: Message) => void;
  updateLastMessage: (content: string, sources?: Source[]) => void;
  setLoading: (isLoading: boolean) => void;
  setTyping: (isTyping: boolean) => void;
  setError: (error: string | null) => void;
  clearMessages: () => void;
  reset: () => void;
}

const initialState = {
  isOpen: false,
  isMinimized: false,
  config: null,
  session: null,
  conversationId: null,
  messages: [],
  isLoading: false,
  isTyping: false,
  error: null,
};

export const useStore = create<WidgetState>((set) => ({
  ...initialState,

  setOpen: (isOpen) => set({ isOpen }),

  setMinimized: (isMinimized) => set({ isMinimized }),

  setConfig: (config) => set({ config }),

  setSession: (session) => set({ session }),

  setConversationId: (conversationId) => set({ conversationId }),

  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),

  updateLastMessage: (content, sources) =>
    set((state) => {
      const messages = [...state.messages];
      const lastMessage = messages[messages.length - 1];

      if (lastMessage && lastMessage.role === 'assistant') {
        messages[messages.length - 1] = {
          ...lastMessage,
          content: lastMessage.content + content,
          sources: sources || lastMessage.sources,
          isStreaming: !sources, // If sources provided, streaming is done
        };
      }

      return { messages };
    }),

  setLoading: (isLoading) => set({ isLoading }),

  setTyping: (isTyping) => set({ isTyping }),

  setError: (error) => set({ error }),

  clearMessages: () => set({ messages: [], conversationId: null }),

  reset: () => set(initialState),
}));
