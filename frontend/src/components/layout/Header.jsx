import React from 'react';
import { Menu, Sun, Moon, Cpu } from 'lucide-react';

export default function Header({ sidebarOpen, setSidebarOpen, theme, onToggleTheme, activeView }) {
  const titles = {
    chat: 'Agent Network Assistant',
    network: 'Agent Network Overview',
    registry: 'Dynamic Agent Registry'
  };

  return (
    <header className="app-header">
      <div className="header-left">
        <button
          className="btn-icon"
          onClick={() => setSidebarOpen(!sidebarOpen)}
          title="Toggle Sidebar"
        >
          <Menu size={18} />
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Cpu size={18} style={{ color: 'var(--accent-primary)' }} />
          <span className="header-title">{titles[activeView] || 'Agent Network'}</span>
        </div>
      </div>

      <div className="header-actions">
        <button className="btn-icon" onClick={onToggleTheme} title="Toggle Theme">
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </div>
    </header>
  );
}
