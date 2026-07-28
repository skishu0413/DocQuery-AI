import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, Database } from 'lucide-react';

export default function ChatInterface({ messages, onSendMessage, isGenerating, onSelectCitation }) {
  const [input, setInput] = useState('');
  const chatEndRef = useRef(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isGenerating]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isGenerating) return;
    onSendMessage(input.trim());
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const renderMessageText = (text, citations) => {
    if (!citations || citations.length === 0) return text;
    
    // Split by citation brackets like [1] or [2]
    const parts = text.split(/(\[\d+\])/g);
    
    return parts.map((part, index) => {
      const match = part.match(/^\[(\d+)\]$/);
      if (match) {
        const citationId = parseInt(match[1], 10);
        const citation = citations.find(c => c.id === citationId);
        if (citation) {
          return (
            <span 
              key={index} 
              className="citation-link" 
              onClick={() => onSelectCitation(citation)}
              title={`Source: ${citation.source}${citation.page ? `, Page ${citation.page}` : ''}`}
            >
              {citationId}
            </span>
          );
        }
      }
      return part;
    });
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', position: 'relative' }}>
      
      {/* Message List area */}
      <div className="chat-feed">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <Sparkles className="welcome-logo" size={48} />
            <h2 className="welcome-title">Chat with your Documents</h2>
            <p className="welcome-desc">
              Upload PDF or plain text files in the sidebar. Ask questions, extract key details, or search semantically across your workspace. DocQuery-AI will answer with inline references.
            </p>
          </div>
        ) : (
          messages.map((msg, index) => (
            <div key={index} className={`message-row ${msg.role}`}>
              <div className="message-bubble">
                <div style={{ whiteSpace: 'pre-wrap' }}>
                  {msg.role === 'assistant' 
                    ? renderMessageText(msg.content, msg.citations) 
                    : msg.content
                  }
                </div>

                {/* Citations Footer for Assistant responses */}
                {msg.role === 'assistant' && msg.citations && msg.citations.length > 0 && (
                  <div className="response-citations">
                    <div className="citations-title">
                      <Database size={10} /> Sources cited
                    </div>
                    <div className="citation-list">
                      {msg.citations.map((cit, cidx) => (
                        <div 
                          key={cidx} 
                          className="citation-pill"
                          onClick={() => onSelectCitation(cit)}
                          title="Click to view exact source context"
                        >
                          <span className="citation-badge">{cit.id}</span>
                          <span style={{ textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap', maxWidth: '180px' }}>
                            {cit.source} {cit.page ? `(p. ${cit.page})` : ''}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {/* Loading / Generating State indicator */}
        {isGenerating && (
          <div className="message-row assistant">
            <div className="message-bubble" style={{ display: 'flex', alignItems: 'center', padding: '0.75rem 1.25rem' }}>
              <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginRight: '0.5rem', fontFamily: 'var(--font-mono)' }}>
                THINKING
              </span>
              <div className="typing-dots">
                <span className="typing-dot"></span>
                <span className="typing-dot"></span>
                <span className="typing-dot"></span>
              </div>
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      {/* Input panel */}
      <form onSubmit={handleSubmit} className="input-panel">
        <div className="input-container">
          <textarea
            className="chat-input"
            rows="1"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Query your indexed documents..."
            disabled={isGenerating}
          />
          <button 
            type="submit" 
            className={`send-btn ${input.trim() && !isGenerating ? 'active' : ''}`}
            disabled={!input.trim() || isGenerating}
          >
            <Send size={16} />
          </button>
        </div>
      </form>
    </div>
  );
}
