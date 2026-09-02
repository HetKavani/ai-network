/**
 * Persistent Chat Storage Manager for A2A Agent Network.
 * Handles saving, loading, creating, renaming, and deleting chat sessions in localStorage.
 */

const STORAGE_KEY = 'a2a_agent_chat_sessions_v2';
const ACTIVE_SESSION_KEY = 'a2a_agent_active_session_id';

const DEFAULT_WELCOME_SESSION = {
  id: 'session-default',
  title: 'Welcome & Exploration',
  createdAt: new Date().toISOString(),
  updatedAt: new Date().toISOString(),
  messages: [
    {
      id: 'msg-welcome-1',
      sender: 'assistant',
      text: "👋 **Welcome to the A2A Multi-Agent Network!**\n\nI am your unified AI Assistant connected dynamically to specialist agents:\n- 🧠 **Paper Search Agent** (Port 8000) — Citation ranking & arXiv papers\n- 💻 **Coding Specialist Agent** (Port 8002) — Code generation, debugging, review & Big-O complexity\n- 🌤️ **Weather Specialist Agent** (Port 8004) — Weather forecasts & climate data\n\n✨ **Multi-Turn Context is Enabled**: You can ask follow-up questions like *'What is its time complexity?'* or *'Now convert it to C++'* and the agent network will remember previous context.\n\nTry picking a prompt below or type your question!",
      timestamp: new Date().toISOString(),
      agentMetadata: {
        name: 'orchestrator-agent',
        capability: 'multi-agent-orchestration',
        model: 'Gemini 2.5 Flash',
        status: 'READY',
        url: 'http://127.0.0.1:8001'
      }
    }
  ]
};

export function loadChatSessions() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      const initial = [DEFAULT_WELCOME_SESSION];
      saveChatSessions(initial);
      return initial;
    }
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed) || parsed.length === 0) {
      return [DEFAULT_WELCOME_SESSION];
    }
    return parsed;
  } catch (err) {
    console.error('Failed to load chat sessions from localStorage:', err);
    return [DEFAULT_WELCOME_SESSION];
  }
}

export function saveChatSessions(sessions) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
  } catch (err) {
    console.error('Failed to save chat sessions to localStorage:', err);
  }
}

export function getActiveSessionId(sessions) {
  try {
    const stored = localStorage.getItem(ACTIVE_SESSION_KEY);
    if (stored && sessions.some(s => s.id === stored)) {
      return stored;
    }
    return sessions[0]?.id || 'session-default';
  } catch {
    return sessions[0]?.id || 'session-default';
  }
}

export function setActiveSessionId(id) {
  try {
    localStorage.setItem(ACTIVE_SESSION_KEY, id);
  } catch (err) {
    console.warn('Could not save active session ID:', err);
  }
}

export function createNewSession(initialTitle = 'New Chat') {
  const newId = `session-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`;
  const newSession = {
    id: newId,
    title: initialTitle,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    messages: []
  };
  return newSession;
}

export function exportSessionToMarkdown(session) {
  if (!session) return '';
  let md = `# ${session.title}\n\n*Created: ${new Date(session.createdAt).toLocaleString()}*\n\n---\n\n`;
  (session.messages || []).forEach(msg => {
    const sender = msg.sender === 'user' ? '👤 **User**' : `🤖 **${msg.agentMetadata?.name || 'Assistant'}**`;
    const time = msg.timestamp ? ` *(${new Date(msg.timestamp).toLocaleTimeString()})*` : '';
    md += `### ${sender}${time}\n\n${msg.text}\n\n---\n\n`;
  });
  return md;
}
