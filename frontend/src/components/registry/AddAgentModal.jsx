import React, { useState } from 'react';
import { X, Plus, Loader2 } from 'lucide-react';

export default function AddAgentModal({ isOpen, onClose, onRegister }) {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;

    setLoading(true);
    setError(null);

    try {
      await onRegister(url.trim());
      setUrl('');
      onClose();
    } catch (err) {
      setError(err.message || 'Failed to register agent');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3 style={{ fontSize: 16, fontWeight: 600 }}>Register New Specialist Agent</h3>
          <button aria-label="Close registration" className="btn-icon" onClick={onClose}><X size={16} /></button>
        </div>

        <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
          Enter the base URL of the A2A agent. The Registry will fetch <code>/.well-known/agent-card.json</code> and automatically extract its capabilities.
        </p>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div>
            <label htmlFor="agent-url" style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: 4 }}>
              Agent Base URL
            </label>
            <input
              id="agent-url"
              type="text"
              placeholder="e.g. http://127.0.0.1:8004 or http://weather-agent:8004"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              style={{
                width: '100%',
                padding: '10px 12px',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--bg-input)',
                border: '1px solid var(--border-medium)',
                outline: 'none',
                fontSize: 13
              }}
            />
          </div>

          {error && (
            <div role="alert" style={{ fontSize: 12, color: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', padding: '8px 10px', borderRadius: 'var(--radius-sm)' }}>
              {error}
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 8 }}>
            <button
              type="button"
              className="btn-new-chat"
              style={{ width: 'auto', backgroundColor: 'transparent', color: 'var(--text-secondary)' }}
              onClick={onClose}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="btn-new-chat"
              style={{ width: 'auto' }}
              disabled={loading || !url.trim()}
            >
              {loading ? <Loader2 size={16} className="spin" /> : <Plus size={16} />}
              <span>Register Agent</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
