/**
 * Mock data fallbacks for offline demo testing.
 */

export const MOCK_AGENTS = [
  {
    id: "agent-paper-1",
    name: "paper-search-agent",
    description: "A2A specialist agent for academic paper discovery, citation ranking, and AI abstract summarization.",
    url: "http://127.0.0.1:8000",
    status: "HEALTHY",
    capabilities: [
      { capability: "paper-search", description: "Search academic papers" },
      { capability: "citation-lookup", description: "Rank papers by citation count" },
      { capability: "topic-research", description: "Fetch latest arXiv preprints" }
    ],
    last_seen: new Date().toISOString()
  },
  {
    id: "agent-code-2",
    name: "coding-specialist-agent",
    description: "AI specialist for software development, debugging, code review, code generation, and algorithm analysis.",
    url: "http://127.0.0.1:8002",
    status: "HEALTHY",
    capabilities: [
      { capability: "code-generation", description: "Generate code implementations" },
      { capability: "code-debugging", description: "Fix bugs and logic errors" },
      { capability: "algorithm-analysis", description: "Analyze Big-O complexity" }
    ],
    last_seen: new Date().toISOString()
  },
  {
    id: "agent-weather-3",
    name: "weather-specialist-agent",
    description: "AI specialist for weather information, current temperature, forecasts, and climate reports.",
    url: "http://127.0.0.1:8004",
    status: "HEALTHY",
    capabilities: [
      { capability: "weather-information", description: "Fetch weather forecasts" }
    ],
    last_seen: new Date().toISOString()
  }
];

export const SAMPLE_CHATS = [
  { id: 'chat-1', title: 'Researching Transformers' },
  { id: 'chat-2', title: 'Debug Python Binary Search' },
  { id: 'chat-3', title: 'LLM Alignment Papers' },
  { id: 'chat-4', title: 'Weather Forecast in Tokyo' }
];
