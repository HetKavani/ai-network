import React from 'react';
import { Cpu, CheckCircle2, AlertCircle } from 'lucide-react';

export default function AgentNetworkView({ agents = [] }) {
  return (
    <div className="view-container">
      <div className="view-header">
        <h2 className="view-title">Specialist Agent Network</h2>
        <p className="view-desc">
          Live specialist AI agents connected to the network. The Personal Orchestrator dynamically delegates tasks based on advertised capabilities.
        </p>
      </div>

      <div className="agent-grid">
        {agents.map((agent) => {
          const isHealthy = agent.status === 'HEALTHY';
          const capabilities = agent.capabilities || [];

          return (
            <div key={agent.id || agent.name} className="agent-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Cpu size={20} style={{ color: 'var(--accent-primary)' }} />
                  <span className="agent-card-title">{agent.name}</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: 12, color: isHealthy ? '#10b981' : '#ef4444' }}>
                  {isHealthy ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
                  <span>{agent.status}</span>
                </div>
              </div>

              <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                {agent.description}
              </p>

              <div style={{ marginTop: 'auto', paddingTop: '10px' }}>
                <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', marginBottom: '6px', textTransform: 'uppercase' }}>
                  Capabilities & Skills
                </div>
                <div className="tag-list">
                  {capabilities.map((c, idx) => (
                    <span key={idx} className="tag">
                      {typeof c === 'string' ? c : c.capability}
                    </span>
                  ))}
                </div>
              </div>

              <div style={{ fontSize: 11, color: 'var(--text-muted)', borderTop: '1px solid var(--border-subtle)', paddingTop: '8px', fontFamily: 'monospace' }}>
                {agent.url}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
