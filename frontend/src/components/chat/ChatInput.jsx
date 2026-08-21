import React, { useState, useRef } from 'react';
import { ArrowUp } from 'lucide-react';

export default function ChatInput({ onSendMessage, isProcessing }) {
  const [text, setText] = useState('');
  const textareaRef = useRef(null);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleSubmit = () => {
    if (!text.trim() || isProcessing) return;
    onSendMessage(text.trim());
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleTextChange = (e) => {
    setText(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  };

  return (
    <div className="chat-input-wrapper">
      <div className="chat-input-box">
        <textarea
          ref={textareaRef}
          className="chat-textarea"
          rows={1}
          placeholder="Ask the agent network anything..."
          value={text}
          onChange={handleTextChange}
          onKeyDown={handleKeyDown}
          disabled={isProcessing}
        />
        <div className="chat-input-footer">
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
            Press Enter to send, Shift + Enter for new line
          </span>
          <button
            className="btn-send"
            onClick={handleSubmit}
            disabled={!text.trim() || isProcessing}
            title="Send Message"
          >
            <ArrowUp size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
