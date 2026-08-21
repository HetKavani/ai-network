# Dynamic Multi-Agent A2A Network with Self-Registration Registry

This repository implements a fully dynamic, A2A-protocol-compliant **AI Multi-Agent Network** built in Python with `a2a-sdk` and `FastAPI`.

It features a **Dynamic Agent Registry Service** (Port `8003`) backed by database storage (PostgreSQL / SQLite) and background health monitoring. Specialist agents automatically self-register upon startup. The **Personal Orchestrator** dynamically discovers healthy specialist agents via capability queries (`/discover?capability=...`) without requiring any code modifications when new agents join the network.

---

## 🏛️ Network Architecture

```
                                  User Request
                                       │
                                       ▼
                         ┌──────────────────────────┐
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
┌───────────────────┐        ┌───────────────────┐        ┌───────────────────┐
│Paper Search Agent │        │Coding Specialist  │        │Weather Specialist │
│   (Port 8000)     │        │   Agent (8002)    │        │   Agent (8004)    │
├───────────────────┤        ├───────────────────┤        ├───────────────────┤
│Semantic Scholar   │        │Sandboxed Executor │        │Weather Reports &  │
│arXiv XML API      │        │AST Code Analyzer  │        │Forecast Forecasts │
│Self-Registers     │        │Self-Registers     │        │Self-Registers     │
└───────────────────┘        └───────────────────┘        └───────────────────┘
```

---

## 🔌 Dynamic Registry API Endpoints (Port 8003)

| HTTP Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/agents/register` | Zero-config registration (Body: `{"url": "http://agent:port"}`). Fetches `GET /.well-known/agent-card.json`, extracts skills/capabilities, and saves to DB. |
| `GET` | `/agents` | Lists all registered agents and their current status (`HEALTHY` vs `UNHEALTHY`). |
| `GET` | `/agents/{id}` | Returns detailed metadata and card for a specific agent. |
| `GET` | `/discover?capability=<name>` | Returns healthy candidate agent URLs providing the requested capability. |
| `DELETE` | `/agents/{id}` | Deregisters an agent from the network. |
| `GET` | `/health` | Registry health status endpoint. |

---

## 🚀 How to Run

### Option 1: Running Locally with Uvicorn

1. **Set Environment Variables**:
   Copy `.env.example` to `.env` and insert your Gemini API Key:
   ```bash
   GEMINI_API_KEY=your_google_gemini_api_key
   REGISTRY_URL=http://127.0.0.1:8003
   ```

2. **Start the Dynamic Registry Service**:
   ```bash
   python -m uvicorn registry_service.main:app --host 127.0.0.1 --port 8003
   ```

3. **Start Specialist Agents** (they automatically self-register on startup):
   ```bash
   python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
   python -m uvicorn coding_agent.main:app --host 127.0.0.1 --port 8002
   python -m uvicorn weather_agent.main:app --host 127.0.0.1 --port 8004
   ```

4. **Interact via Personal Orchestrator**:
   - **CLI Mode**:
     ```bash
     python -m orchestrator.main "find recent papers on LLM alignment"
     python -m orchestrator.main "debug this Python code: def add(a,b): return a-b"
     python -m orchestrator.main "what is the weather forecast in Tokyo?"
     ```

---

### Option 2: Running with Docker Compose

To start PostgreSQL, Registry, Paper Search, Coding, Weather, and Orchestrator services:

```bash
docker compose up --build
```

---

## 🧪 Automated Testing

Run the full dynamic registration and zero-code-change discovery test suite:

```bash
python test_dynamic_registry.py
```

Run the end-to-end multi-agent test suite:

```bash
python test_orchestrator.py
```
