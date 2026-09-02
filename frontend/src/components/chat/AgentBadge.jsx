import React, { useState } from 'react';
import { Cpu, Info, CheckCircle2 } from 'lucide-react';

export default function AgentBadge({ agentMetadata }) {
  const [showPopover, setShowPopover] = useState(false);

  if (!agentMetadata) return null;

  const {
    name = 'Specialist Agent',
    capability = 'general-chat',
    model = 'Gemini 2.5 Flash',
    status = 'completed',
    url = 'http://127.0.0.1:8001'
  } = agentMetadata;

  // Icon and Style mapping based on agent name / capability
  let icon = '⚡';
  let badgeClass = 'orchestrator';
  let displayName = 'Personal Orchestrator';

  if (name.includes('code') || capability.includes('code') || capability.includes('algorithm')) {
    icon = '💻';
    badgeClass = 'code';
    displayName = 'Coding Specialist Agent';
  } else if (name.includes('weather') || capability.includes('weather')) {
    icon = '🌤️';
    badgeClass = 'weather';
    displayName = 'Weather Specialist Agent';
  } else if (name.includes('paper') || capability.includes('paper') || capability.includes('citation') || capability.includes('topic-research')) {
    icon = '🧠';
    badgeClass = 'paper';
    displayName = 'Paper Search Specialist';
  } else if (name.includes('orchestrator') || capability === 'general-chat') {
    icon = '⚡';
    badgeClass = 'orchestrator';
    displayName = 'Personal Orchestrator';
  }

  return (
    <div className="agent-badge-wrapper">
      <div
        className={`agent-badge ${badgeClass}`}
        onClick={() => setShowPopover(!showPopover)}
        title="Click to view agent details"
      >
        <span>{icon}</span>
        <span>{displayName}</span>
        <span style={{ opacity: 0.7 }}>•</span>
        <span>{capability}</span>
        <span style={{ opacity: 0.7 }}>•</span>
        <span>{model}</span>
        <Info size={12} style={{ marginLeft: 4, opacity: 0.7 }} />
      </div>

      {showPopover && (
        <div className="agent-popover">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
            <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Agent Architecture Metadata</span>
            <CheckCircle2 size={14} style={{ color: '#10b981' }} />
          </div>
          
          <div className="popover-row">
            <span className="popover-label">Agent Name:</span>
            <span className="popover-value">{name}</span>
          </div>

          <div className="popover-row">
            <span className="popover-label">Capability:</span>
            <span className="popover-value">{capability}</span>
          </div>

          <div className="popover-row">
            <span className="popover-label">LLM Engine:</span>
            <span className="popover-value">{model}</span>
          </div>

          <div className="popover-row">
            <span className="popover-label">Protocol:</span>
            <span className="popover-value">A2A v1.0</span>
          </div>

          <div className="popover-row">
            <span className="popover-label">Task Status:</span>
            <span className="popover-value" style={{ color: '#10b981' }}>{status.toUpperCase()}</span>
          </div>

          <div className="popover-row">
            <span className="popover-label">Base URL:</span>
            <span className="popover-value" style={{ fontSize: 11, fontFamily: 'monospace' }}>{url}</span>
          </div>
        </div>
      )}
    </div>
  );
}
