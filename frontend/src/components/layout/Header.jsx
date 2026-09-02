import React from 'react';
import { 
  Menu, 
  Sun, 
  Moon, 
  Cpu, 
  Download, 
  Trash2, 
  Layers,
  Sparkles
} from 'lucide-react';

export default function Header({ 
  sidebarOpen, 
  setSidebarOpen, 
  theme, 
  onToggleTheme, 
  activeView,
  activeSession,
  onExportChat,
  onClearCurrentChat
}) {
  const titles = {
    chat: activeSession?.title || 'Agent Network Assistant',
    network: 'Agent Network Topology & Status',
    registry: 'Dynamic Agent Registry Management'
  };

  const messageCount = activeSession?.messages?.length || 0;

  return (
    <header className="app-header">
      <div className="header-left">
        <button
          className="btn-icon"
          onClick={() => setSidebarOpen(!sidebarOpen)}
          title="Toggle Sidebar (Ctrl+B)"
        >
          <Menu size={18} />
        </button>

        <div className="header-title-container">
          <div className="header-badge-icon">
            <Cpu size={16} className="header-cpu-icon" />
          </div>
          <span className="header-title">{titles[activeView] || 'Agent Network'}</span>
          
          {activeView === 'chat' && messageCount > 0 && (
            <div className="header-context-pill" title="Conversational memory is active for follow-up questions">
              <Sparkles size={12} className="sparkle-icon" />
              <span>{messageCount} {messageCount === 1 ? 'turn' : 'turns'} in memory</span>
            </div>
          )}
        </div>
      </div>

      <div className="header-actions">
        {activeView === 'chat' && messageCount > 0 && (
          <>
            <button 
              className="btn-header-action" 
              onClick={onExportChat} 
              title="Export Conversation as Markdown"
            >
              <Download size={15} />
              <span>Export</span>
            </button>

            <button 
              className="btn-header-action danger" 
              onClick={onClearCurrentChat} 
              title="Clear Messages in This Chat"
            >
              <Trash2 size={15} />
              <span>Clear</span>
            </button>
          </>
        )}

        <button className="btn-icon" onClick={onToggleTheme} title="Toggle Theme">
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </div>
    </header>
  );
}
