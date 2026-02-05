/**
 * Main Chat Window Component
 */

import { useEffect, useRef } from 'react';
import { useStore, useWebSocket } from '@/hooks';
import { MessageBubble } from './MessageBubble';
import { ChatInput } from './ChatInput';
import { TypingIndicator } from './TypingIndicator';
import { ChatIcon, CloseIcon } from './Icons';

export function ChatWindow() {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const {
    isOpen,
    config,
    messages,
    isTyping,
    setOpen,
  } = useStore();

  const { isConnected } = useWebSocket();

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  if (!isOpen) {
    return null;
  }

  const primaryColor = config?.primaryColor || '#4F46E5';

  return (
    <div
      className="axo-chat-window axo-scale-in"
      style={{ '--axo-primary-color': primaryColor } as React.CSSProperties}
    >
      {/* Header */}
      <div className="axo-header">
        <div className="axo-header-avatar">
          {config?.avatarUrl ? (
            <img src={config.avatarUrl} alt={config?.botName || 'AI Assistant'} />
          ) : (
            <ChatIcon />
          )}
        </div>
        <div className="axo-header-info">
          <div className="axo-header-title">{config?.botName || 'AI Assistant'}</div>
          <div className="axo-header-status">
            {isConnected ? 'Online' : 'Connecting...'}
          </div>
        </div>
        <button className="axo-header-close" onClick={() => setOpen(false)}>
          <CloseIcon />
        </button>
      </div>

      {/* Messages */}
      <div className="axo-messages">
        {/* Initial greeting */}
        {messages.length === 0 && (
          <div className="axo-message axo-message-assistant axo-fade-in">
            <div className="axo-message-content">
              {config?.greeting || 'Hi! How can I help you today?'}
            </div>
          </div>
        )}

        {/* Message list */}
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}

        {/* Typing indicator */}
        {isTyping && <TypingIndicator />}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <ChatInput />

      {/* Powered by */}
      <div className="axo-powered-by">
        Powered by <a href="https://axobot.ai" target="_blank" rel="noopener noreferrer">AxoBot</a>
      </div>
    </div>
  );
}
