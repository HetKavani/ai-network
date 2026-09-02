/**
 * API client for sending multi-turn chat requests to the Personal Orchestrator Agent (POST /ask).
 */

const ORCHESTRATOR_URL = '/api/ask'; // Proxied via Vite config to http://127.0.0.1:8001/ask

export async function sendOrchestrationQuery(prompt, history = [], sessionId = null) {
  try {
    // Format history turns into { role: 'user' | 'assistant', content: '...' }
    const formattedHistory = (history || [])
      .map(msg => ({
        role: msg.sender === 'user' ? 'user' : 'assistant',
        content: msg.text || ''
      }))
      .filter(msg => msg.content.trim().length > 0);

    const payload = {
      query: prompt,
      history: formattedHistory,
      session_id: sessionId
    };

    const response = await fetch(ORCHESTRATOR_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errText = await response.text();
      throw new Error(`Orchestrator returned HTTP ${response.status}: ${errText}`);
    }

    return await response.json();
  } catch (error) {
    console.warn('API call failed, fallback error handling:', error);
    throw error;
  }
}
