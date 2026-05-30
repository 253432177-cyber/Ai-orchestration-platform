# AI Agent Orchestration Platform

A full-stack platform to **create AI agents**, **wire them into multi-agent workflows**, and **interact with them over Telegram** — all running locally with a single setup command.

> Built for the Yuno AI Engineer Hiring Challenge · LangGraph runtime · Groq LLM inference

---

## 🚀 Quick Start

```bash
# Linux / macOS
bash setup.sh
source .venv/bin/activate
cp .env.example .env   # then edit .env → add GROQ_API_KEY
uvicorn backend.main:app --reload          # terminal 1
cd frontend && npm run dev                 # terminal 2
```

```bat
rem Windows
setup.bat                # installs everything
run_backend.bat          # terminal 1
run_frontend.bat         # terminal 2
```

```bash
# Docker (all platforms)
cp .env.example .env   # edit → add GROQ_API_KEY
docker-compose up --build
```

| Service | URL |
|---------|-----|
| Web UI | http://localhost:5173 |
| REST API | http://localhost:8000/docs |
| WebSocket | ws://localhost:8000/ws/logs |

---

## 🔑 Configuration

Edit `.env`:

```env
GROQ_API_KEY=gsk_...                  # required — get free at console.groq.com
TELEGRAM_BOT_TOKEN=                   # optional — @BotFather token
TELEGRAM_AGENT_ID=                    # optional — agent id to connect to Telegram
DATABASE_URL=sqlite:///./data/platform.db
CORS_ORIGINS=http://localhost:5173
LOG_LEVEL=INFO
```

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    React + Vite Frontend (port 5173)                │
│   Agents │ Workflow Builder │ Live Monitor │ Messages               │
└──────────────────────┬──────────────────────────────────────────────┘
                       │  REST (Axios) + WebSocket
┌──────────────────────▼──────────────────────────────────────────────┐
│                    FastAPI Backend (port 8000)                       │
│  ┌──────────┐  ┌───────────┐  ┌──────────┐  ┌────────────────────┐  │
│  │/agents   │  │/workflows │  │/messages │  │/ws/logs (WS)       │  │
│  └────┬─────┘  └─────┬─────┘  └────┬─────┘  └──────────┬─────────┘  │
│       │               │             │                   │            │
│  ┌────▼───────────────▼─────────────▼───────────────────▼────────┐  │
│  │  agent_service │ workflow_service │ channel_service │ broadcast│  │
│  └────┬──────────────────┬───────────────────────────────────────┘  │
│       │                  │                                          │
│  ┌────▼──────┐   ┌────────▼──────┐   ┌──────────────────────────┐  │
│  │ runtime   │   │template_seeder│   │ TelegramChannelService   │  │
│  │ (LangGraph│   └───────────────┘   │ (python-telegram-bot)    │  │
│  │  + Groq)  │                       └──────────────────────────┘  │
│  └────┬──────┘                                                      │
└───────┼─────────────────────────────────────────────────────────────┘
        │
  ┌─────▼──────┐    ┌────────────────────┐
  │  Groq API   │    │ SQLite (WAL mode)  │
  │  (ChatGroq) │    │ data/platform.db   │
  └────────────┘    └────────────────────┘
```

**Layer separation:**
- **UI layer** — React pages, hooks, Axios API client (`frontend/src/`)
- **API layer** — FastAPI routers with Pydantic schemas (`backend/routers/`, `backend/schemas.py`)
- **Service layer** — Business logic, no HTTP concerns (`backend/services/`)
- **Runtime layer** — LangGraph graph builder + Groq invocation (`backend/services/runtime.py`)
- **Persistence layer** — SQLAlchemy models + SQLite (`backend/models/`, `backend/database.py`)

---

## 🤖 Runtime Choice: LangGraph

**Why LangGraph?** It provides a stateful, directed graph abstraction that maps 1:1 to the workflow builder UI. Each workflow is compiled into a `StateGraph` where:
- **Nodes** = agent functions (built from agent DB records)
- **Edges** = conditional or unconditional transitions
- **State** = `WorkflowState` carrying messages, last_agent, output, error

Alternatives considered:
- *CrewAI* — higher-level but less transparent; harder to wire to a custom visual builder
- *AutoGen* — conversational but not graph-based; edges would need to be simulated
- *Custom runtime* — more control but reimplements what LangGraph already solves well

LangGraph lets us `astream_events()` for real-time token/tool streaming over WebSocket with zero extra code.

---

## 📋 Features

### Agent Configuration
- **Name, role, system prompt, model** (Groq: llama3-70b, llama3-8b, mixtral, gemma2, llama-3.1)
- **Tools**: `web_search` (DuckDuckGo), `calculator` (safe AST eval), `summarizer` (LLM-powered), `send_message`
- **Channels**: Telegram (live), Slack (configurable)
- **Memory**: toggle to inject recent conversation history as context
- **Cron schedule**: optional schedule string for future scheduler integration
- **Guardrails**: `forbidden_topics` (block messages), `max_tokens` (cap output size)
- **Inline test panel**: send a test message and see the real agent response

### Visual Workflow Builder
- Drag agents from sidebar onto the canvas
- Connect nodes to create sequential or conditional flows
- Click any edge to set its condition: `always` | `if_error` | `if_output_contains:<keyword>`
- Save, run, and observe live event streaming in the side drawer
- **2 pre-built templates** seeded on first launch:
  - **Research & Summarize** — Researcher → Summarizer
  - **Triage & Respond** — Triage → Expert (if complex) → Formatter

### Live Monitor
- Real-time WebSocket event table (token stream, tool calls, agent messages, workflow status)
- Filterable by event type and content search
- Stats: active runs, total messages, token chars streamed

### Message History
- Persisted conversation view grouped by channel + user
- Telegram conversations appear in the UI automatically

---

## 🧪 Running Tests

```bash
# With venv active
pytest backend/tests/ -v

# Run just unit tests (no network/LLM needed)
pytest backend/tests/test_runtime.py backend/tests/test_messages.py -v
```

Tests cover: agent CRUD, workflow CRUD, message endpoints, runtime guardrails, condition evaluation.

---

## 📁 Project Structure

```
backend/
  main.py              # FastAPI app + lifespan (Telegram start/stop, DB init)
  database.py          # SQLAlchemy engine + SessionLocal
  schemas.py           # Pydantic request/response models + validation
  models/              # SQLAlchemy ORM models (Agent, Workflow, WorkflowRun, Message)
  routers/             # HTTP route handlers (agents, workflows, messages, ws)
  services/
    agent_service.py   # Agent CRUD + validation
    workflow_service.py# Workflow CRUD + async execute_workflow runner
    runtime.py         # LangGraph graph builder, guardrails, memory injection
    channel_service.py # Telegram bot polling + message persistence
    template_seeder.py # Seeds 2 workflows on first startup
    model_migration.py # Migrates decommissioned model ids on startup
  tools/               # LangChain tools: calculator, web_search, summarizer, send_message
  tests/               # pytest test suite

frontend/
  src/
    api/client.ts      # Axios API client + type definitions
    pages/             # AgentsPage, WorkflowPage, MonitorPage, MessagesPage
    components/        # AgentCard (with test panel), AgentForm, NodeAgent
    hooks/useWebSocket.ts  # WebSocket connection + reconnect logic
```

---

## 🔌 Adding a New Messaging Channel

1. Create `backend/services/your_channel_service.py` with a `start()` / `stop()` async pair
2. In `backend/main.py` lifespan, add your service task (see `telegram_task` pattern)
3. Add your channel name to `CHANNELS` in `frontend/src/components/AgentForm.tsx`
4. Done — messages are stored with `channel="your_channel"` and appear in the Messages UI

## 🔧 Adding a New Workflow Template

1. Open `backend/services/template_seeder.py`
2. Create agent rows + a `Workflow` object with `nodes` / `edges`
3. Add to `db.add_all([...])` before `db.commit()`
4. Delete `data/platform.db` (or update the seeder guard) and restart

## 🛠 Adding a New Tool

1. Create `backend/tools/my_tool.py` with a `@tool`-decorated function
2. Import it in `backend/tools/__init__.py` and add to `TOOL_REGISTRY`
3. Add the name to `AVAILABLE_TOOLS` in `backend/schemas.py`
4. It will appear automatically in the agent form's tool selector

---

## 📄 Documentation

Full documentation → **[DOCUMENTATION.md](./DOCUMENTATION.md)**

Includes: complete API reference, data model, Docker guide, extension guides, troubleshooting.
