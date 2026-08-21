/**
 * API client for fetching registered agents from Dynamic Registry (GET /agents).
 */

const REGISTRY_URL = '/api/registry'; // Proxied via Vite config to http://127.0.0.1:8003

export async function fetchRegisteredAgents() {
  try {
    const response = await fetch(`${REGISTRY_URL}/agents`);
    if (!response.ok) {
      throw new Error(`Registry returned HTTP ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    console.warn('Failed to fetch registered agents:', error);
    return [];
  }
}

export async function discoverAgent(capability) {
  try {
    const response = await fetch(`${REGISTRY_URL}/discover?capability=${encodeURIComponent(capability)}`);
    if (!response.ok) return null;
    return await response.json();
  } catch (error) {
    console.warn(`Discovery failed for capability '${capability}':`, error);
    return null;
  }
}
