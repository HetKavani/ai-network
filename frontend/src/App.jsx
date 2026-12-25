import React, { useState, useEffect, useCallback } from 'react';
import Sidebar from './components/layout/Sidebar';
import Header from './components/layout/Header';
import ChatContainer from './components/chat/ChatContainer';
import ChatInput from './components/chat/ChatInput';
import AgentNetworkView from './components/agents/AgentNetworkView';
import AgentRegistryView from './components/registry/AgentRegistryView';

import { sendOrchestrationQuery } from './lib/api/chat';
import { fetchRegisteredAgents } from './lib/api/agents';
import { registerNewAgent, deleteRegisteredAgent } from './lib/api/registry';
import { 
  loadChatSessions, 
  saveChatSessions, 
  getActiveSessionId, 
  setActiveSessionId as saveActiveSessionId, 
  createNewSession, 
  exportSessionToMarkdown 
} from './lib/storage';

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeView, setActiveView] = useState('chat'); // 'chat' | 'network' | 'registry'
  const [theme, setTheme] = useState('dark');
  
  // Real persistent chat sessions
  const [sessions, setSessions] = useState(() => loadChatSessions());
  const [activeChatId, setActiveChatId] = useState(() => getActiveSessionId(loadChatSessions()));
  
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStep, setProcessingStep] = useState(0);
  const [prefillText, setPrefillText] = useState('');

  const [agents, setAgents] = useState([]);
  const [registryStatus, setRegistryStatus] = useState('loading');
  const latestRefresh = React.useRef(0);

  // Sync sessions with localStorage
  useEffect(() => {
    saveChatSessions(sessions);
  }, [sessions]);

  // Sync active session ID with localStorage
  useEffect(() => {
    saveActiveSessionId(activeChatId);
  }, [activeChatId]);

  // Active session object
  const activeSession = sessions.find((s) => s.id === activeChatId) || sessions[0] || createNewSession();
  const currentMessages = activeSession?.messages || [];

  // Fetch registered agents on mount and periodically
  const loadAgents = async () => {
    const request = ++latestRefresh.current;
    try {
      const data = await fetchRegisteredAgents();
      if (request !== latestRefresh.current) return;
      setAgents(data);
      setRegistryStatus('ready');
    } catch {
      if (request === latestRefresh.current) setRegistryStatus('error');
    }
  };

  useEffect(() => {
    loadAgents();
    const interval = setInterval(loadAgents, 10000);
    return () => clearInterval(interval);
  }, []);

  // Keyboard shortcuts (Ctrl+K = New Chat, Ctrl+B = Toggle Sidebar)
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        handleNewChat();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        setSidebarOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [sessions]);

  const handleToggleTheme = () => {
    const nextTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(nextTheme);
    document.body.className = `${nextTheme}-theme`;
  };

  const handleNewChat = () => {
    setActiveView('chat');
    const newSession = createNewSession();
    setSessions((prev) => [newSession, ...prev]);
    setActiveChatId(newSession.id);
  };

  const handleSelectChat = (sessionId) => {
    setActiveView('chat');
    setActiveChatId(sessionId);
  };

  const handleRenameChat = (sessionId, newTitle) => {
    setSessions((prev) =>
      prev.map((s) => (s.id === sessionId ? { ...s, title: newTitle, updatedAt: new Date().toISOString() } : s))
    );
  };

  const handleDeleteChat = (sessionId) => {
    setSessions((prev) => {
      const updated = prev.filter((s) => s.id !== sessionId);
      if (updated.length === 0) {
        const fresh = createNewSession();
        setActiveChatId(fresh.id);
        return [fresh];
      }
      if (activeChatId === sessionId) {
        setActiveChatId(updated[0].id);
      }
      return updated;
    });
  };

  const handleClearAllChats = () => {
    if (window.confirm('Are you sure you want to clear all conversations?')) {
      const fresh = createNewSession();
      setSessions([fresh]);
      setActiveChatId(fresh.id);
    }
  };

  const handleClearCurrentChat = () => {
    if (window.confirm('Clear all messages in this conversation?')) {
      setSessions((prev) =>
        prev.map((s) =>
          s.id === activeChatId ? { ...s, messages: [], updatedAt: new Date().toISOString() } : s
        )
      );
    }
  };

  const handleExportChat = () => {
    if (!activeSession) return;
    const mdContent = exportSessionToMarkdown(activeSession);
    const blob = new Blob([mdContent], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${activeSession.title.replace(/[^a-zA-Z0-9_-]/g, '_')}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handleSendMessage = async (promptText) => {
    if (!promptText.trim() || isProcessing) return;

    const userMsg = {
      id: `msg-user-${Date.now()}`,
      sender: 'user',
      text: promptText.trim(),
      timestamp: new Date().toISOString()
    };

    // Calculate updated messages list
    const updatedMessages = [...currentMessages, userMsg];

    // Auto-update title on first user turn
    const isFirstUserMsg = !currentMessages.some((m) => m.sender === 'user');
    let updatedTitle = activeSession.title;
    if (isFirstUserMsg || activeSession.title === 'New Chat') {
      const cleanTitle = promptText.trim().replace(/^([a-z])/i, (m) => m.toUpperCase());
      updatedTitle = cleanTitle.length > 28 ? cleanTitle.slice(0, 28) + '...' : cleanTitle;
    }

    // Update active session in state immediately with user message
    setSessions((prev) =>
      prev.map((s) =>
        s.id === activeChatId
          ? {
              ...s,
              title: updatedTitle,
              updatedAt: new Date().toISOString(),
              messages: updatedMessages
            }
          : s
      )
    );

    setIsProcessing(true);
    setProcessingStep(1);

    try {
      // Step simulation for visual processing indicator
      setTimeout(() => setProcessingStep(2), 500);
      setTimeout(() => setProcessingStep(3), 1100);
      setTimeout(() => setProcessingStep(4), 1700);

      // Send orchestration query with full conversation history
      const res = await sendOrchestrationQuery(promptText, currentMessages, activeChatId);

      // Extract metadata
      const intent = res.parsed_intent || {};
      const agentUrl = res.selected_agent_url || 'http://127.0.0.1:8000';
      const taskState = res.task_state || 'TASK_STATE_COMPLETED';
      const rawArtifact = res.raw_artifact || {};
      const formattedAnswer = res.formatted_answer || 'Response completed.';

      // Determine agent name
      let agentName = 'paper-search-agent';
      if (agentUrl.includes('8002')) agentName = 'coding-specialist-agent';
      if (agentUrl.includes('8004')) agentName = 'weather-specialist-agent';

      const assistantMsg = {
        id: `msg-asst-${Date.now()}`,
        sender: 'assistant',
        text: formattedAnswer,
        timestamp: new Date().toISOString(),
        agentMetadata: {
          name: agentName,
          capability: intent.capability || 'paper-search',
          model: 'Gemini 2.5 Flash',
          status: taskState,
          url: agentUrl
        },
        rawArtifact: rawArtifact,
        technicalDetails: {
          user_query: promptText,
          parsed_intent: intent,
          selected_agent_url: agentUrl,
          task_state: taskState,
          state_transitions: res.state_transitions || [],
          context_turns_used: currentMessages.length
        }
      };

      setSessions((prev) =>
        prev.map((s) =>
          s.id === activeChatId
            ? {
                ...s,
                updatedAt: new Date().toISOString(),
                messages: [...updatedMessages, assistantMsg]
              }
            : s
        )
      );
    } catch (error) {
      console.error('Orchestration error:', error);
      const errorMsg = {
        id: `msg-err-${Date.now()}`,
        sender: 'assistant',
        text: `⚠️ **Orchestration Error**: Could not complete request (${error.message}). Please ensure all agent servers are active.`,
        timestamp: new Date().toISOString(),
        agentMetadata: {
          name: 'orchestrator-agent',
          capability: 'error-handling',
          model: 'Local',
          status: 'FAILED',
          url: 'http://127.0.0.1:8001'
        }
      };

      setSessions((prev) =>
        prev.map((s) =>
          s.id === activeChatId
            ? {
                ...s,
                updatedAt: new Date().toISOString(),
                messages: [...updatedMessages, errorMsg]
              }
            : s
        )
      );
    } finally {
      setIsProcessing(false);
      setProcessingStep(0);
    }
  };

  const handleRegenerate = (messageIndex) => {
    // Find the closest preceding user message
    for (let i = messageIndex - 1; i >= 0; i--) {
      if (currentMessages[i]?.sender === 'user') {
        const userPrompt = currentMessages[i].text;
        // Truncate messages up to this point
        const trimmed = currentMessages.slice(0, i);
        setSessions((prev) =>
          prev.map((s) => (s.id === activeChatId ? { ...s, messages: trimmed } : s))
        );
        handleSendMessage(userPrompt);
        break;
      }
    }
  };

  const handleEditPrompt = (promptText) => {
    setPrefillText(promptText);
  };

  const handleRegisterAgent = async (agentUrl) => {
    await registerNewAgent(agentUrl);
    await loadAgents();
  };

  const handleDeleteAgent = async (agentId) => {
    await deleteRegisteredAgent(agentId);
    await loadAgents();
  };

  const healthyAgentCount = agents.filter((a) => a.status === 'HEALTHY').length;

  return (
    <div className="app-shell">
      <Sidebar
        isOpen={sidebarOpen}
        activeView={activeView}
        setActiveView={setActiveView}
        activeChatId={activeChatId}
        sessions={sessions}
        onSelectChat={handleSelectChat}
        onNewChat={handleNewChat}
        onRenameChat={handleRenameChat}
        onDeleteChat={handleDeleteChat}
        onClearAllChats={handleClearAllChats}
        onlineAgentCount={healthyAgentCount}
        theme={theme}
        onToggleTheme={handleToggleTheme}
      />

      <div className="main-content">
        <Header
          sidebarOpen={sidebarOpen}
          setSidebarOpen={setSidebarOpen}
          theme={theme}
          onToggleTheme={handleToggleTheme}
          activeView={activeView}
          activeSession={activeSession}
          onExportChat={handleExportChat}
          onClearCurrentChat={handleClearCurrentChat}
        />

        {activeView === 'chat' && (
          <>
            <ChatContainer
              messages={currentMessages}
              isProcessing={isProcessing}
              processingStep={processingStep}
              onSelectPrompt={handleSendMessage}
              onRegenerate={handleRegenerate}
              onEditPrompt={handleEditPrompt}
            />
            <ChatInput 
              onSendMessage={handleSendMessage} 
              isProcessing={isProcessing}
              contextTurnsCount={currentMessages.length}
              prefillText={prefillText}
              onClearPrefill={() => setPrefillText('')}
            />
          </>
        )}

        {activeView === 'network' && (
          <AgentNetworkView agents={agents} />
        )}

        {activeView === 'registry' && (
          <AgentRegistryView
            registryStatus={registryStatus}
            agents={agents}
            onRegisterAgent={handleRegisterAgent}
            onDeleteAgent={handleDeleteAgent}
            onRefresh={loadAgents}
          />
        )}
      </div>
    </div>
  );
}
