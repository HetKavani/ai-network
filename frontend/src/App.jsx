import React, { useState, useEffect } from 'react';
import Sidebar from './components/layout/Sidebar';
import Header from './components/layout/Header';
import ChatContainer from './components/chat/ChatContainer';
import ChatInput from './components/chat/ChatInput';
import AgentNetworkView from './components/agents/AgentNetworkView';
import AgentRegistryView from './components/registry/AgentRegistryView';

import { sendOrchestrationQuery } from './lib/api/chat';
import { fetchRegisteredAgents } from './lib/api/agents';
import { registerNewAgent, deleteRegisteredAgent } from './lib/api/registry';
import { MOCK_AGENTS, SAMPLE_CHATS } from './lib/mockData';

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeView, setActiveView] = useState('chat'); // 'chat' | 'network' | 'registry'
  const [theme, setTheme] = useState('dark');
  
  const [recentChats, setRecentChats] = useState(SAMPLE_CHATS);
  const [activeChatId, setActiveChatId] = useState('chat-1');
  const [messages, setMessages] = useState([]);
  
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStep, setProcessingStep] = useState(0);

  const [agents, setAgents] = useState(MOCK_AGENTS);

  // Fetch registered agents on mount and periodically
  const loadAgents = async () => {
    try {
      const data = await fetchRegisteredAgents();
      if (data && data.length > 0) {
        setAgents(data);
      }
    } catch (err) {
      console.warn('Using mock agents fallback:', err);
    }
  };

  useEffect(() => {
    loadAgents();
    const interval = setInterval(loadAgents, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleToggleTheme = () => {
    const nextTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(nextTheme);
    document.body.className = `${nextTheme}-theme`;
  };

  const handleNewChat = () => {
    setActiveView('chat');
    const newId = `chat-${Date.now()}`;
    const newChat = { id: newId, title: 'New Chat' };
    setRecentChats([newChat, ...recentChats]);
    setActiveChatId(newId);
    setMessages([]);
  };

  const handleSendMessage = async (promptText) => {
    if (!promptText.trim() || isProcessing) return;

    // 1. Add user message
    const userMsg = { sender: 'user', text: promptText };
    setMessages((prev) => [...prev, userMsg]);
    setIsProcessing(true);
    setProcessingStep(1);

    // Update chat title if first message
    if (messages.length === 0) {
      setRecentChats((prev) =>
        prev.map((c) => (c.id === activeChatId ? { ...c, title: promptText.slice(0, 24) + '...' } : c))
      );
    }

    try {
      // Step simulation for visual processing indicator
      setTimeout(() => setProcessingStep(2), 600);
      setTimeout(() => setProcessingStep(3), 1200);
      setTimeout(() => setProcessingStep(4), 1800);

      const res = await sendOrchestrationQuery(promptText);

      // Extract metadata
      const intent = res.parsed_intent || {};
      const agentUrl = res.selected_agent_url || 'http://127.0.0.1:8000';
      const taskState = res.task_state || 'TASK_STATE_COMPLETED';
      const rawArtifact = res.raw_artifact || {};
      const formattedAnswer = res.formatted_answer || 'Response completed.';

      // Determine agent name based on URL or capability
      let agentName = 'paper-search-agent';
      if (agentUrl.includes('8002')) agentName = 'coding-specialist-agent';
      if (agentUrl.includes('8004')) agentName = 'weather-specialist-agent';

      const assistantMsg = {
        sender: 'assistant',
        text: formattedAnswer,
        agentMetadata: {
          name: agentName,
          capability: intent.capability || 'paper-search',
          model: 'Gemini',
          status: taskState,
          url: agentUrl
        },
        rawArtifact: rawArtifact,
        technicalDetails: {
          user_query: promptText,
          parsed_intent: intent,
          selected_agent_url: agentUrl,
          task_state: taskState,
          state_transitions: res.state_transitions || []
        }
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (error) {
      console.error('Orchestration error:', error);
      const errorMsg = {
        sender: 'assistant',
        text: `⚠️ **Orchestration Error**: Could not complete request (${error.message}). Please ensure agent servers are active.`,
        agentMetadata: {
          name: 'orchestrator-agent',
          capability: 'error-handling',
          model: 'Local',
          status: 'FAILED',
          url: 'http://127.0.0.1:8001'
        }
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsProcessing(false);
      setProcessingStep(0);
    }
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
        recentChats={recentChats}
        onSelectChat={(id) => setActiveChatId(id)}
        onNewChat={handleNewChat}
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
        />

        {activeView === 'chat' && (
          <>
            <ChatContainer
              messages={messages}
              isProcessing={isProcessing}
              processingStep={processingStep}
              onSelectPrompt={handleSendMessage}
            />
            <ChatInput onSendMessage={handleSendMessage} isProcessing={isProcessing} />
          </>
        )}

        {activeView === 'network' && (
          <AgentNetworkView agents={agents} />
        )}

        {activeView === 'registry' && (
          <AgentRegistryView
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
