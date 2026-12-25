import React, { useState } from 'react';
import { 
  Plus, 
  MessageSquare, 
  Network, 
  Database, 
  Sun, 
  Moon, 
  Trash2, 
  Edit2, 
  Check, 
  X, 
  Search,
  Sparkles,
  Bot
} from 'lucide-react';

export default function Sidebar({
  isOpen,
  activeView,
  setActiveView,
  activeChatId,
  sessions,
  onSelectChat,
  onNewChat,
  onRenameChat,
  onDeleteChat,
  onClearAllChats,
  onlineAgentCount,
  theme,
  onToggleTheme
}) {
  const [searchQuery, setSearchQuery] = useState('');
  const [editingChatId, setEditingChatId] = useState(null);
  const [editTitleText, setEditTitleText] = useState('');

  const filteredSessions = sessions.filter((session) =>
    (session.title || '').toLowerCase().includes(searchQuery.toLowerCase())
  );

  const startEditing = (e, session) => {
    e.stopPropagation();
    setEditingChatId(session.id);
    setEditTitleText(session.title);
  };

  const saveEditing = (e, sessionId) => {
    e.stopPropagation();
    if (editTitleText.trim()) {
      onRenameChat(sessionId, editTitleText.trim());
    }
    setEditingChatId(null);
  };

  const cancelEditing = (e) => {
    e.stopPropagation();
    setEditingChatId(null);
  };

  const handleDelete = (e, sessionId) => {
    e.stopPropagation();
    onDeleteChat(sessionId);
  };

  return (
    <aside className={`sidebar ${!isOpen ? 'sidebar-collapsed' : ''}`}>
      <div className="sidebar-header">
        <div className="sidebar-brand">
          <div className="brand-icon-wrapper">
            <Sparkles size={18} className="brand-icon" />
          </div>
          <div className="brand-text">
            <span className="brand-title">A2A Network</span>
            <span className="brand-subtitle">Multi-Agent AI</span>
          </div>
        </div>

        <button className="btn-new-chat" onClick={onNewChat} title="Start new conversation (Ctrl+K)">
          <Plus size={16} />
          <span>New Chat</span>
          <kbd className="kbd-shortcut">⌘K</kbd>
        </button>
      </div>

      <div className="sidebar-search-wrapper">
        <div className="sidebar-search-box">
          <Search size={14} className="search-icon" />
          <input
            type="text"
            aria-label="Search conversations"
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="sidebar-search-input"
          />
          {searchQuery && (
            <button aria-label="Clear search" className="search-clear-btn" onClick={() => setSearchQuery('')}>
              <X size={12} />
            </button>
          )}
        </div>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-section-header">
          <span className="sidebar-section-title">Conversations ({filteredSessions.length})</span>
          {sessions.length > 1 && (
            <button 
              className="btn-clear-all" 
              onClick={onClearAllChats}
              title="Clear all conversations"
            >
              Clear
            </button>
          )}
        </div>

        <div className="chat-history-list">
          {filteredSessions.length === 0 ? (
            <div className="no-chats-msg">
              {searchQuery ? 'No matching conversations' : 'No conversations yet'}
            </div>
          ) : (
            filteredSessions.map((session) => {
              const isActive = activeChatId === session.id && activeView === 'chat';
              const isEditing = editingChatId === session.id;
              const msgCount = session.messages?.length || 0;

              return (
                <div
                  key={session.id}
                  className={`chat-history-item ${isActive ? 'active' : ''}`}
                  onClick={() => {
                    setActiveView('chat');
                    onSelectChat(session.id);
                  }}
                  title={session.title}
                >
                  <MessageSquare size={14} className="chat-item-icon" />

                  {isEditing ? (
                    <div className="inline-edit-container" onClick={(e) => e.stopPropagation()}>
                      <input
                        type="text"
                        className="inline-edit-input"
                        aria-label="Conversation title"
                        value={editTitleText}
                        onChange={(e) => setEditTitleText(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') saveEditing(e, session.id);
                          if (e.key === 'Escape') cancelEditing(e);
                        }}
                        autoFocus
                      />
                      <button 
                        className="btn-icon-action save" 
                        onClick={(e) => saveEditing(e, session.id)}
                        title="Save title"
                      >
                        <Check size={12} />
                      </button>
                      <button 
                        className="btn-icon-action cancel" 
                        onClick={cancelEditing}
                        title="Cancel"
                      >
                        <X size={12} />
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="chat-item-info">
                        <span className="chat-item-title">{session.title}</span>
                        {msgCount > 0 && (
                          <span className="chat-item-count">{msgCount} {msgCount === 1 ? 'msg' : 'msgs'}</span>
                        )}
                      </div>

                      <div className="chat-item-actions">
                        <button
                          className="btn-action-icon edit"
                          onClick={(e) => startEditing(e, session)}
                          title="Rename conversation"
                        >
                          <Edit2 size={12} />
                        </button>
                        <button
                          className="btn-action-icon delete"
                          onClick={(e) => handleDelete(e, session.id)}
                          title="Delete conversation"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>

      <div className="sidebar-footer">
        <div className="network-status-badge">
          <span className="status-dot"></span>
          <span className="status-text">{onlineAgentCount} agents online</span>
        </div>

        <button
          className={`nav-link-btn ${activeView === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveView('chat')}
        >
          <Bot size={16} />
          <span>AI Assistant</span>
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
          <span>Dynamic Registry</span>
        </button>

        <button className="nav-link-btn theme-toggle" onClick={onToggleTheme}>
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          <span>{theme === 'dark' ? 'Light Mode' : 'Dark Mode'}</span>
        </button>
      </div>
    </aside>
  );
}
