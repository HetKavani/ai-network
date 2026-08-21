/**
 * API client for sending chat requests to the Personal Orchestrator Agent (POST /ask).
 */

const ORCHESTRATOR_URL = '/api/ask'; // Proxied via Vite config to http://127.0.0.1:8001/ask

export async function sendOrchestrationQuery(prompt) {
  try {
    const response = await fetch(ORCHESTRATOR_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ query: prompt }),
    });

    if (!response.ok) {
      throw new Error(`Orchestrator returned HTTP ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.warn('API call failed, fallback error handling:', error);
    throw error;
  }
}
