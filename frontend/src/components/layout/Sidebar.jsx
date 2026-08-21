import React from 'react';
import { Plus, MessageSquare, Network, Database, Sun, Moon, Settings } from 'lucide-react';

export default function Sidebar({
  isOpen,
  activeView,
  setActiveView,
  activeChatId,
  recentChats,
  onSelectChat,
  onNewChat,
  onlineAgentCount,
  theme,
  onToggleTheme
}) {
  return (
    <aside className={`sidebar ${!isOpen ? 'sidebar-collapsed' : ''}`}>
      <div className="sidebar-header">
        <button className="btn-new-chat" onClick={onNewChat}>
          <Plus size={16} />
          <span>New Chat</span>
        </button>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-section-title">Recent Chats</div>
        {recentChats.map((chat) => (
          <div
            key={chat.id}
            className={`chat-history-item ${activeChatId === chat.id && activeView === 'chat' ? 'active' : ''}`}
            onClick={() => {
              setActiveView('chat');
              onSelectChat(chat.id);
            }}
          >
            <MessageSquare size={14} />
            <span>{chat.title}</span>
          </div>
        ))}
      </div>

      <div className="sidebar-footer">
        <div className="network-status-badge">
          <span className="status-dot"></span>
          <span>{onlineAgentCount} agents online</span>
        </div>

        <button
          className={`nav-link-btn ${activeView === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveView('chat')}
        >
          <MessageSquare size={16} />
          <span>Chat</span>
        </button>

        <button
          className={`nav-link-btn ${activeView === 'network' ? 'active' : ''}`}
          onClick={() => setActiveView('network')}
        >
          <Network size={16} />
          <span>Agent Network</span>
        </button>

        <button
          className={`nav-link-btn ${activeView === 'registry' ? 'active' : ''}`}
          onClick={() => setActiveView('registry')}
        >
          <Database size={16} />
          <span>Agent Registry</span>
        </button>

        <button className="nav-link-btn" onClick={onToggleTheme}>
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          <span>{theme === 'dark' ? 'Light Theme' : 'Dark Theme'}</span>
        </button>
      </div>
    </aside>
  );
}
