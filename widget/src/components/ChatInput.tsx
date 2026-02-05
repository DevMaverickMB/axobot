/**
 * Chat Input Component
 */

import { useState, useRef, useEffect, KeyboardEvent } from 'react';
import { useStore, useWebSocket } from '@/hooks';
import { SendIcon } from './Icons';

export function ChatInput() {
  const [inputValue, setInputValue] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const { config, isLoading } = useStore();
  const { sendMessage, isConnected } = useWebSocket();

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 100)}px`;
    }
  }, [inputValue]);

  const handleSubmit = () => {
    const trimmedValue = inputValue.trim();
    if (!trimmedValue || isLoading || !isConnected) return;

    sendMessage(trimmedValue);
    setInputValue('');

    // Reset textarea height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="axo-input-area">
      <div className="axo-input-wrapper">
        <textarea
          ref={textareaRef}
          className="axo-input"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={config?.placeholder || 'Type your message...'}
          rows={1}
          disabled={!isConnected}
        />
        <button
          className="axo-send-button"
          onClick={handleSubmit}
          disabled={!inputValue.trim() || isLoading || !isConnected}
          title="Send message"
        >
          <SendIcon />
        </button>
      </div>
    </div>
  );
}
