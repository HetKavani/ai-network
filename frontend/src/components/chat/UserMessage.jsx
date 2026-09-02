import React, { useState } from 'react';
import { User, Copy, Check, Edit3 } from 'lucide-react';

export default function UserMessage({ text, timestamp, onEditPrompt }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formattedTime = timestamp ? new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '';

  return (
    <div className="message-row user">
      <div className="user-message-container">
        <div className="user-bubble">
          <div className="user-text">{text}</div>
        </div>

        <div className="user-actions-toolbar">
          {formattedTime && <span className="user-timestamp">{formattedTime}</span>}
          
          <button 
            className={`user-action-btn ${copied ? 'copied' : ''}`}
            onClick={handleCopy}
            title={copied ? "Copied!" : "Copy prompt"}
          >
            {copied ? <Check size={12} /> : <Copy size={12} />}
          </button>

          {onEditPrompt && (
            <button
              className="user-action-btn"
              onClick={() => onEditPrompt(text)}
              title="Edit & resend this prompt"
            >
              <Edit3 size={12} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
