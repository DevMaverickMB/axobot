/**
 * Message Bubble Component
 */

import { useState } from 'react';
import type { Message } from '@/types';
import { ThumbsUpIcon, ThumbsDownIcon } from './Icons';

interface MessageBubbleProps {
  message: Message;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const [feedback, setFeedback] = useState<'positive' | 'negative' | null>(null);

  const isUser = message.role === 'user';
  const isStreaming = message.isStreaming && message.role === 'assistant';

  // Simple markdown-like rendering
  const renderContent = (content: string) => {
    if (!content) return null;

    // Convert **bold** to <strong>
    let html = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

    // Convert *italic* to <em>
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

    // Convert `code` to <code>
    html = html.replace(/`(.*?)`/g, '<code>$1</code>');

    // Convert [text](url) to links
    html = html.replace(
      /\[([^\]]+)\]\(([^)]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
    );

    // Convert newlines to <br>
    html = html.replace(/\n/g, '<br>');

    return <span dangerouslySetInnerHTML={{ __html: html }} />;
  };

  const handleFeedback = (type: 'positive' | 'negative') => {
    setFeedback(type);
    // TODO: Send feedback to API
    console.log('[AxoBot] Feedback:', type, message.id);
  };

  return (
    <div
      className={`axo-message ${isUser ? 'axo-message-user' : 'axo-message-assistant'} axo-fade-in`}
    >
      <div className="axo-message-content">
        {renderContent(message.content)}
        {isStreaming && <span className="axo-cursor">▋</span>}
      </div>

      {/* Sources */}
      {message.sources && message.sources.length > 0 && (
        <div className="axo-sources">
          <div className="axo-sources-title">Sources</div>
          {message.sources.map((source, idx) => (
            <a
              key={idx}
              href={source.url}
              target="_blank"
              rel="noopener noreferrer"
              className="axo-source-link"
            >
              📄 {source.title}
            </a>
          ))}
        </div>
      )}

      {/* Feedback buttons for assistant messages */}
      {!isUser && !isStreaming && message.content && (
        <div className="axo-feedback">
          <button
            className={`axo-feedback-button ${feedback === 'positive' ? 'axo-active' : ''}`}
            onClick={() => handleFeedback('positive')}
            title="Helpful"
          >
            <ThumbsUpIcon />
          </button>
          <button
            className={`axo-feedback-button ${feedback === 'negative' ? 'axo-active' : ''}`}
            onClick={() => handleFeedback('negative')}
            title="Not helpful"
          >
            <ThumbsDownIcon />
          </button>
        </div>
      )}
    </div>
  );
}
