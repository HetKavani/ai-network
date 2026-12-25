import React, { useState } from 'react';
import { Plus, Trash2, CheckCircle2, AlertCircle, RefreshCw } from 'lucide-react';
import AddAgentModal from './AddAgentModal';

export default function AgentRegistryView({ agents = [], registryStatus, onRegisterAgent, onDeleteAgent, onRefresh }) {
  const [modalOpen, setModalOpen] = useState(false);

  return (
    <div className="view-container">
      <div className="view-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h2 className="view-title">Dynamic Agent Registry</h2>
          <p className="view-desc">
            Centralized registry service for dynamic self-registration, capability discovery, and health checks.
          </p>
        </div>

        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn-icon" onClick={onRefresh} title="Refresh Registry">
            <RefreshCw size={16} />
          </button>
          <button className="btn-new-chat" style={{ width: 'auto' }} onClick={() => setModalOpen(true)}>
            <Plus size={16} />
            <span>Add Agent</span>
          </button>
        </div>
      </div>

      {registryStatus === 'error' && (
        <p role="alert">
          Registry unavailable. {agents.length > 0 && 'Showing the last known agents. '}
          Retrying automatically.
        </p>
      )}

      <div className="registry-table-wrapper">
        <table className="registry-table">
          <thead>
            <tr>
              <th>Agent Name</th>
              <th>Status</th>
              <th>Base URL</th>
              <th>Capabilities</th>
              <th>Last Seen</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {agents.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: 'center', padding: '30px', color: 'var(--text-muted)' }}>
                  {registryStatus === 'loading' ? 'Loading agents…' :
                    registryStatus === 'error' ? 'Agent list unavailable.' : 'No agents currently registered.'}
                </td>
              </tr>
            ) : (
              agents.map((agent) => {
                const isHealthy = agent.status === 'HEALTHY';
                const capabilities = agent.capabilities || [];
                const lastSeenStr = agent.last_seen ? new Date(agent.last_seen).toLocaleTimeString() : 'N/A';

                return (
                  <tr key={agent.id || agent.name}>
                    <td style={{ fontWeight: 600 }}>{agent.name}</td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: isHealthy ? '#10b981' : '#ef4444' }}>
                        {isHealthy ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
                        <span>{agent.status}</span>
                      </div>
                    </td>
                    <td style={{ fontFamily: 'monospace', fontSize: 12 }}>{agent.url}</td>
                    <td>
                      <div className="tag-list">
                        {capabilities.slice(0, 4).map((c, idx) => (
                          <span key={idx} className="tag">
                            {typeof c === 'string' ? c : c.capability}
                          </span>
                        ))}
                        {capabilities.length > 4 && (
                          <span className="tag">+{capabilities.length - 4} more</span>
                        )}
                      </div>
                    </td>
                    <td style={{ color: 'var(--text-muted)' }}>{lastSeenStr}</td>
                    <td>
                      <button
                        className="btn-icon"
                        style={{ color: '#ef4444' }}
                        onClick={() => onDeleteAgent(agent.id)}
                        title="Remove Agent"
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      <AddAgentModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onRegister={onRegisterAgent}
      />
    </div>
  );
}
