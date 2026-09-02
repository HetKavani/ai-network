import React, { useRef, useEffect, useState } from 'react';
import UserMessage from './UserMessage';
import AssistantMessage from './AssistantMessage';
import ProcessingIndicator from './ProcessingIndicator';
import { 
  Sparkles, 
  BookOpen, 
  Code, 
  Cloud, 
  Zap, 
  ArrowDown, 
  CheckCircle2,
  Cpu,
  CornerDownRight
} from 'lucide-react';

export default function ChatContainer({
  messages,
  isProcessing,
  processingStep,
  onSelectPrompt,
  onRegenerate,
  onEditPrompt
}) {
  const scrollRef = useRef(null);
  const bottomRef = useRef(null);
  const [showScrollBottom, setShowScrollBottom] = useState(false);

  // Auto-scroll on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isProcessing, processingStep]);

  // Handle scroll to show/hide scroll-to-bottom button
  const handleScroll = () => {
    if (!scrollRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = scrollRef.current;
    const isUp = scrollHeight - scrollTop - clientHeight > 180;
    setShowScrollBottom(isUp);
  };

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const samplePromptCategories = [
    {
      category: 'Research & Papers',
      icon: <BookOpen size={16} style={{ color: '#10b981' }} />,
      prompts: [
        { title: 'Transformer Foundations', text: 'famous papers on transformers limit 3' },
        { title: 'LLM Alignment Preprints', text: 'find recent papers on LLM alignment' }
      ]
    },
    {
      category: 'Software & Coding',
      icon: <Code size={16} style={{ color: '#818cf8' }} />,
      prompts: [
        { title: 'Binary Search Function', text: 'write a python function to implement binary search' },
        { title: 'Debug Python Bug', text: 'debug this Python code:\ndef add(a, b):\n    return a - b' }
      ]
    },
    {
      category: 'Algorithms & Complexity',
      icon: <Zap size={16} style={{ color: '#ec4899' }} />,
      prompts: [
        { title: 'Merge Sort Big-O', text: 'what is the time and space complexity of merge sort?' },
        { title: 'C++ Code Explanation', text: 'explain this C++ code:\n#include <iostream>\nint main() { std::cout << "Hello"; return 0; }' }
      ]
    },
    {
      category: 'Weather & Forecasts',
      icon: <Cloud size={16} style={{ color: '#fbbf24' }} />,
      prompts: [
        { title: 'Tokyo Weather Forecast', text: 'what is the weather forecast in Tokyo?' },
        { title: 'Paris Climate Report', text: 'weather in Paris today' }
      ]
    }
  ];

  return (
    <div className="chat-container" ref={scrollRef} onScroll={handleScroll}>
      {messages.length === 0 ? (
        <div className="welcome-container">
          <div className="welcome-badge">
            <Sparkles size={14} />
            <span>A2A Agent Mesh Online</span>
          </div>

          <h1 className="welcome-title">What would you like to explore?</h1>
          <p className="welcome-subtitle">
            Ask any research, programming, or weather question. The Personal Orchestrator dynamically delegates tasks to specialist A2A agents with multi-turn memory.
          </p>

          <div className="capabilities-banner">
            <div className="cap-item">
              <span className="cap-dot paper"></span>
              <span><strong>Paper Search Agent</strong> (Port 8000)</span>
            </div>
            <div className="cap-item">
              <span className="cap-dot code"></span>
              <span><strong>Coding Specialist Agent</strong> (Port 8002)</span>
            </div>
            <div className="cap-item">
              <span className="cap-dot weather"></span>
              <span><strong>Weather Agent</strong> (Port 8004)</span>
            </div>
          </div>

          <div className="welcome-prompt-categories">
            {samplePromptCategories.map((cat, idx) => (
              <div key={idx} className="prompt-category-card">
                <div className="category-header">
                  {cat.icon}
                  <span className="category-title">{cat.category}</span>
                </div>
                <div className="category-prompts">
                  {cat.prompts.map((p, pIdx) => (
                    <button
                      key={pIdx}
                      className="prompt-pill-btn"
                      onClick={() => onSelectPrompt(p.text)}
                    >
                      <span className="prompt-pill-title">{p.title}</span>
                      <span className="prompt-pill-text">{p.text}</span>
                      <CornerDownRight size={13} className="prompt-pill-arrow" />
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="chat-messages-inner">
          {messages.map((msg, idx) => (
            msg.sender === 'user' ? (
              <UserMessage 
                key={msg.id || idx} 
                text={msg.text} 
                timestamp={msg.timestamp}
                onEditPrompt={onEditPrompt}
              />
            ) : (
              <AssistantMessage 
                key={msg.id || idx} 
                message={msg} 
                onRegenerate={() => onRegenerate && onRegenerate(idx)}
              />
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

      {showScrollBottom && (
        <button 
          className="btn-scroll-bottom" 
          onClick={scrollToBottom}
          title="Scroll to bottom"
        >
          <ArrowDown size={16} />
        </button>
      )}
    </div>
  );
}
