/**
 * API client for agent registration and deregistration in the Dynamic Registry.
 */

const REGISTRY_URL = '/api/registry';

export async function registerNewAgent(agentUrl) {
  const response = await fetch(`${REGISTRY_URL}/agents/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: agentUrl }),
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || `Failed to register agent at ${agentUrl}`);
  }

  return await response.json();
}

export async function deleteRegisteredAgent(agentId) {
  const response = await fetch(`${REGISTRY_URL}/agents/${agentId}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    throw new Error(`Failed to remove agent '${agentId}'`);
  }

  return true;
}
