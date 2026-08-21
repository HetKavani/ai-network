import React, { useRef, useEffect } from 'react';
import UserMessage from './UserMessage';
import AssistantMessage from './AssistantMessage';
import ProcessingIndicator from './ProcessingIndicator';
import { Sparkles, BookOpen, Code, Cloud, Zap } from 'lucide-react';

export default function ChatContainer({
  messages,
  isProcessing,
  processingStep,
  onSelectPrompt
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isProcessing, processingStep]);

  const samplePrompts = [
    {
      icon: <BookOpen size={16} style={{ color: '#10b981' }} />,
      title: 'Famous Transformer Papers',
      prompt: 'find famous papers on transformers limit 2'
    },
    {
      icon: <Code size={16} style={{ color: '#818cf8' }} />,
      title: 'Debug Python Code',
      prompt: 'debug this Python code:\ndef add(a, b):\n    return a - b'
    },
    {
      icon: <Cloud size={16} style={{ color: '#fbbf24' }} />,
      title: 'Weather Forecast',
      prompt: 'what is the weather forecast in Tokyo?'
    },
    {
      icon: <Zap size={16} style={{ color: '#ec4899' }} />,
      title: 'Algorithm Complexity',
      prompt: 'what is the time complexity of merge sort?'
    }
  ];

  return (
    <div className="chat-container">
      {messages.length === 0 ? (
        <div className="welcome-container">
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
            <Sparkles size={24} style={{ color: 'var(--accent-primary)' }} />
          </div>
          <h1 className="welcome-title">Agent Network Assistant</h1>
          <p className="welcome-subtitle">
            Connected to a dynamic network of specialist A2A AI agents (Research, Coding, Weather).
          </p>

          <div className="prompt-grid">
            {samplePrompts.map((p, idx) => (
              <div key={idx} className="prompt-card" onClick={() => onSelectPrompt(p.prompt)}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  {p.icon}
                  <span className="prompt-card-title">{p.title}</span>
                </div>
                <span className="prompt-card-desc">{p.prompt}</span>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="chat-messages-inner">
          {messages.map((msg, idx) => (
            msg.sender === 'user' ? (
              <UserMessage key={idx} text={msg.text} />
            ) : (
              <AssistantMessage key={idx} message={msg} />
            )
          ))}

          {isProcessing && (
            <div className="message-row assistant">
              <ProcessingIndicator currentStep={processingStep} />
            </div>
          )}

          <div ref={bottomRef} />
        </div>
      )}
    </div>
  );
}
