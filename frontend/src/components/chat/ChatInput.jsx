import React, { useState, useRef, useEffect } from 'react';
import { 
  ArrowUp, 
  Sparkles, 
  X, 
  CornerDownRight,
  Code2,
  BookOpen,
  Cloud
} from 'lucide-react';

export default function ChatInput({ 
  onSendMessage, 
  isProcessing, 
  contextTurnsCount = 0,
  prefillText = '',
  onClearPrefill
}) {
  const [text, setText] = useState('');
  const textareaRef = useRef(null);

  useEffect(() => {
    if (prefillText) {
      setText(prefillText);
      if (textareaRef.current) {
        textareaRef.current.focus();
        textareaRef.current.style.height = 'auto';
        textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
      }
      if (onClearPrefill) onClearPrefill();
    }
  }, [prefillText]);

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
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  };

  const followUpSuggestions = [
    { label: 'Time Complexity', prompt: 'what is its time and space complexity?' },
    { label: 'Convert to C++', prompt: 'now convert it to C++' },
    { label: 'Add Unit Tests', prompt: 'write unit tests for this function' },
    { label: 'Tokyo Weather', prompt: 'what is the weather in Tokyo today?' }
  ];

  return (
    <div className="chat-input-wrapper">
      {/* Quick context follow-up chips when conversation has turns */}
      {contextTurnsCount > 0 && !isProcessing && (
        <div className="followup-chips-container">
          <span className="chips-label">
            <Sparkles size={12} className="text-accent" />
            <span>Follow-up ideas:</span>
          </span>
          <div className="chips-scroll">
            {followUpSuggestions.map((item, idx) => (
              <button
                key={idx}
                className="suggestion-chip"
                onClick={() => onSendMessage(item.prompt)}
              >
                <span>{item.label}</span>
                <CornerDownRight size={11} className="chip-arrow" />
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="chat-input-box">
        <textarea
          ref={textareaRef}
          className="chat-textarea"
          aria-label="Message"
          rows={1}
          placeholder={
            contextTurnsCount > 0 
              ? "Ask a follow-up or a new question (context is retained)..." 
              : "Ask anything (Research papers, Code generation/debugging, Weather)..."
          }
          value={text}
          onChange={handleTextChange}
          onKeyDown={handleKeyDown}
          disabled={isProcessing}
        />

        {text && (
          <button 
            className="btn-clear-text"
            onClick={() => {
              setText('');
              if (textareaRef.current) textareaRef.current.style.height = 'auto';
            }}
            title="Clear text"
          >
            <X size={14} />
          </button>
        )}

        <div className="chat-input-footer">
          <div className="input-hints">
            <span className="keyboard-hint">
              <strong>Enter</strong> to send &nbsp;•&nbsp; <strong>Shift + Enter</strong> for new line
            </span>
            {contextTurnsCount > 0 && (
              <span className="context-turn-tag">
                🧠 {contextTurnsCount} turns context
              </span>
            )}
          </div>

          <button
            className={`btn-send ${text.trim() && !isProcessing ? 'ready' : ''}`}
            onClick={handleSubmit}
            disabled={!text.trim() || isProcessing}
            title="Send message"
          >
            <ArrowUp size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
