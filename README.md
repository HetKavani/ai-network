# A2A Agent Network — AI Chat Dashboard & Dynamic Registry


[![CI](https://github.com/HetKavani/ai-network/actions/workflows/ci.yml/badge.svg)](https://github.com/HetKavani/ai-network/actions/workflows/ci.yml)
[MIT license](LICENSE) · [Security](SECURITY.md) · [Roadmap and use cases](ROADMAP.md) · [Contribute](CONTRIBUTING.md)

## Try it

[Open the interactive routing lab in StackBlitz](https://stackblitz.com/github/HetKavani/ai-network/tree/main/docs?startScript=start)
or [watch the dashboard walkthrough](https://raw.githubusercontent.com/HetKavani/ai-network/main/docs/demo.mp4).
The lab simulates healthy and offline agents entirely in the browser.
To run it locally with Node.js, use `cd docs && npm start` and open http://127.0.0.1:3000.

![Agent network in the local dashboard](docs/network.png)

## Run the full network

From the project root with Python 3.12 and Node.js 22 or later on Linux or macOS, run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
(cd frontend && npm ci)
python run_all.py
```

Open http://127.0.0.1:5173 and check for three healthy agents. Ask “What is the weather in London?” to see an example routed to the weather specialist. Weather values are sample data. Paper lookup needs network access. Model keys are optional and keyless code generation is limited. See [known limitations](ROADMAP.md).

If port 8001 is busy, use `ORCHESTRATOR_PORT=8101 python run_all.py` and set the same variable for `python test_intelligent_routing.py`. For an offline check run `python -m unittest -v test_registry_offline` from the root. Use only trusted agents and inputs in this local development stack.

This repository implements a complete **AI Agent Network** with a **Modern ChatGPT/Claude-style Conversational Dashboard**, a **Dynamic Agent Registry Service** (Port `8003`), and multiple self-registering specialist agents (**Paper Search Agent**, **Coding Specialist Agent**, **Weather Specialist Agent**).

---

## 💻 Modern AI Chat Dashboard (`frontend/`)

The application features a modern conversational UI built with Vite, React, and Lucide Icons. The user interacts with a single unified AI assistant while the underlying **Personal Orchestrator** dynamically discovers and delegates tasks to specialist A2A agents behind the scenes.

```
┌────────────────────────────────────────────────────────────────────────┐
│ 🧠 Paper Search Agent • citation-lookup • Gemini     [Click for Popover] │
├────────────────────────────────────────────────────────────────────────┤
│ Research Paper Results for: transformers                               │
│                                                                        │
│ 1. Attention Is All You Need                                           │
│    Vaswani et al. • 2017 • 120,450 citations • Semantic Scholar        │
│    > AI Summary: Groundbreaking architecture introducing self-attention│
│    [Open Paper]                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 🏛️ System Architecture

```
                                 User Request
                                      │
                                      ▼
                        ┌──────────────────────────┐
                        │   AI Chat Dashboard UI   │
                        │       (Port 5173)        │
                        └─────────────┬────────────┘
                                      │
                        ┌─────────────▼────────────┐
                        │  Personal Orchestrator   │
                        │       (Port 8001)        │
                        └─────────────┬────────────┘
                                      │
                                      ▼ (capability query)
                        ┌──────────────────────────┐
                        │  Dynamic Agent Registry  │
                        │       (Port 8003)        │
                        │   FastAPI + PostgreSQL   │
                        │ Periodic Health Worker   │
                        └─────────────┬────────────┘
                                      │
                      Discovers Healthy Agent URL
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
        ▼                             ▼                             ▼
┌───────────────────┐       ┌───────────────────┐       ┌───────────────────┐
│Paper Search Agent │       │Coding Specialist  │       │Weather Specialist │
│   (Port 8000)     │       │   Agent (8002)    │       │   Agent (8004)    │
├───────────────────┤       ├───────────────────┤       ├───────────────────┤
│Semantic Scholar   │       │Code Executor      │       │Weather Reports &  │
│arXiv XML API      │       │AST Code Analyzer  │       │Forecast Summary   │
│Self-Registers     │       │Self-Registers     │       │Self-Registers     │
└───────────────────┘       └───────────────────┘       └───────────────────┘
```

---

## 🌟 Key Features

1. **ChatGPT/Claude-style Interface**: Clean, full-screen chat experience with multiline input (`Enter` to send, `Shift+Enter` for new line), prompt cards, and auto-scrolling.
2. **Compact Agent Used Badges**: Every response features a subtle indicator (`🧠 paper-search-agent`, `💻 coding-specialist-agent`, `🌤️ weather-specialist-agent`) with clickable popovers displaying Agent Name, Capability, Model (Gemini), Protocol (A2A), and Base URL.
3. **Step-by-Step Processing Indicators**: Shows minimal real-time progress during execution (`○ Intent parsing...`, `○ Registry discovery...`, `✓ Agent selected`, `○ A2A execution...`).
4. **Rich Artifact Rendering**:
   - **Academic Paper Cards**: Title, Authors, Year, Citations, Data Source, AI abstract summary, and link buttons.
   - **Source Code Blocks**: Syntax highlighted code snippets with one-click Copy button.
   - **Expandable Tech Details**: Inspect raw JSON task states and selected agent URLs without cluttering the chat.
5. **Dynamic Agent Registry & Network View**: Secondary tabs for inspecting active online agents and registering new agents by URL (`POST /agents/register`).

---

## 🚀 How to Run

### 1. Start Backend Services:
```bash
# Terminal 1: Dynamic Agent Registry (Port 8003)
python -m uvicorn registry_service.main:app --host 127.0.0.1 --port 8003

# Terminal 2: Paper Search Agent (Port 8000)
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000

# Terminal 3: Coding Specialist Agent (Port 8002)
python -m uvicorn coding_agent.main:app --host 127.0.0.1 --port 8002

# Terminal 4: Weather Specialist Agent (Port 8004)
python -m uvicorn weather_agent.main:app --host 127.0.0.1 --port 8004

# Terminal 5: Personal Orchestrator Agent (Port 8001)
python -m uvicorn orchestrator.main:app --host 127.0.0.1 --port 8001
```

### 2. Launch the AI Chat Dashboard:
```bash
cd frontend
npm install
npm run dev
```
Open [`http://127.0.0.1:5173`](http://127.0.0.1:5173) in your browser.

---

### Option 2: Running with Docker Compose
```bash
docker compose up --build
```
Exposed ports:
- Dashboard UI runs separately. Use the frontend instructions above with the Compose backend.
- Orchestrator: `http://localhost:8001`
- Registry Service: `http://localhost:8003`
- Paper Search Agent: `http://localhost:8000`
- Coding Specialist Agent: `http://localhost:8002`
- Weather Specialist Agent: `http://localhost:8004`

## Data Privacy & Outbound Requests

By default, all services bind to loopback (`127.0.0.1`). Some features send
queries to external services; see [SECURITY.md](SECURITY.md) for deployment
guidance.

| Component | Leaves machine? | Destination / Env Var |
| --- | --- | --- |
| **Paper Search Agent** (`src/search_service.py`) | Yes | Semantic Scholar (`api.semanticscholar.org`) and arXiv (`export.arxiv.org`) |
| **Abstract Summarizer** (`src/llm_summarizer.py`) | Only if key set | Gemini (`GEMINI_API_KEY`), OpenAI (`OPENAI_API_KEY`), or Anthropic (`ANTHROPIC_API_KEY`) |
| **Personal Orchestrator** (`orchestrator/`) | Only if key set | Gemini (`GEMINI_API_KEY`) or OpenAI (`OPENAI_API_KEY`) for intent parsing and chat |
| **Coding Specialist Agent** (`coding_agent/`) | Only if key set | Gemini (`GEMINI_API_KEY`); falls back to local static analysis otherwise |
| **Weather Specialist Agent** (`weather_agent/`) | No | Returns simulated placeholder weather locally (`simulated: true`) |
| **Dynamic Agent Registry** (`registry_service/`) | Registered URLs only | Fetches agent cards and health endpoints for registered specialists |

## Contributing

See the [contributor guide](CONTRIBUTING.md) for local setup, checks and pull requests.
