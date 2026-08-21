import React from 'react';
import { Check, Loader2 } from 'lucide-react';

export default function ProcessingIndicator({ currentStep }) {
  const steps = [
    { id: 1, text: 'Understanding request & parsing intent...' },
    { id: 2, text: 'Discovering candidate agent in Dynamic Registry...' },
    { id: 3, text: 'Specialist Agent selected via A2A' },
    { id: 4, text: 'Executing task & generating structured result...' }
  ];

  return (
    <div className="processing-indicator">
      {steps.map((step) => {
        const isDone = currentStep > step.id;
        const isCurrent = currentStep === step.id;

        return (
          <div key={step.id} className="processing-step" style={{ opacity: isCurrent || isDone ? 1 : 0.4 }}>
            {isDone ? (
              <Check size={14} style={{ color: '#10b981' }} />
            ) : isCurrent ? (
              <Loader2 size={14} className="spin" style={{ color: 'var(--accent-primary)', animation: 'spin 1s linear infinite' }} />
            ) : (
              <span className="pulse-dot" style={{ backgroundColor: 'var(--text-muted)' }} />
            )}
            <span>{step.text}</span>
          </div>
        );
      })}
    </div>
  );
}
