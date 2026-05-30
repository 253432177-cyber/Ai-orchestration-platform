# AI Agent Orchestration Platform — Full Documentation

A full-stack platform for configuring AI agents, building visual multi-agent workflows, executing them on **LangGraph**, integrating **Telegram**, and monitoring runs in real time. LLM inference uses **Groq** (`langchain-groq`).

---

## Table of contents

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Technology stack](#3-technology-stack)
4. [Project structure](#4-project-structure)
5. [Installation & setup](#5-installation--setup)
6. [Configuration](#6-configuration)
7. [Data model](#7-data-model)
8. [REST API reference](#8-rest-api-reference)
9. [WebSocket live logs](#9-websocket-live-logs)
10. [LangGraph runtime](#10-langgraph-runtime)
11. [Built-in tools](#11-built-in-tools)
12. [Telegram channel](#12-telegram-channel)
13. [Frontend application](#13-frontend-application)
14. [Pre-built workflow templates](#14-pre-built-workflow-templates)
15. [Extension guides](#15-extension-guides)
16. [Docker deployment](#16-docker-deployment)
17. [Troubleshooting](#17-troubleshooting)

---

## 1. Overview

### What it does

| Capability | Description |
|------------|-------------|
| **Agent CRUD** | Create agents with name, role, system prompt, Groq model, tools, channels, memory, cron schedule, guardrails |
| **Workflow builder** | Visual graph editor (React Flow) with conditional edges and template loading |
| **Runtime execution** | LangGraph compiles workflow JSON into a stateful graph and runs it asynchronously |
| **Live monitoring** | WebSocket stream of tokens, tool calls, agent messages, workflow status |
| **Messaging** | Telegram bot (optional) + persisted message history and conversation grouping |
| **Templates** | Two seeded workflows on first startup |

### Design principles

- **Separation of layers**: UI → REST/WS API → services → LangGraph runtime → SQLite
- **Async-first**: FastAPI, workflow runs, Telegram, and WebSocket broadcasting
- **Local-first**: Single SQLite file, one-command or batch-file startup
- **Windows-compatible**: Selector event loop policy, cross-platform DB paths, helper `.bat` scripts

---

## 2. Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     Web UI (React + Vite + TS)                    │
│  AgentsPage │ WorkflowPage │ MonitorPage │ MessagesPage            │
└────────────────────────────┬─────────────────────────────────────┘
                             │ HTTP (Axios) + WebSocket
┌────────────────────────────▼─────────────────────────────────────┐
│                    FastAPI Backend (port 8000)                    │
│  ┌─────────────┐ ┌──────────────┐ ┌───────────┐ ┌──────────────┐ │
│  │ /agents     │ │ /workflows   │ │ /messages │ │ /ws/logs     │ │
│  └──────┬──────┘ └──────┬───────┘ └─────┬─────┘ └──────┬───────┘ │
│         │               │               │              │         │
│  ┌──────▼───────────────▼───────────────▼──────────────▼───────┐ │
│  │ agent_service │ workflow_service │ channel_service │ broadcast│ │
│  └──────┬───────────────┬────────────────────┬─────────────────┘ │
│         │               │                    │                   │
│  ┌──────▼──────┐ ┌──────▼──────┐    ┌────────▼────────┐          │
│  │  runtime.py │ │ template_   │    │ TelegramChannel │          │
│  │  (LangGraph)│ │ seeder.py   │    │ Service         │          │
│  └──────┬──────┘ └─────────────┘    └─────────────────┘          │
└─────────┼────────────────────────────────────────────────────────┘
          │
┌─────────▼─────────┐     ┌─────────────────────┐
│  Groq API         │     │  SQLite (WAL mode)   │
│  ChatGroq LLM      │     │  data/platform.db  │
└───────────────────┘     └─────────────────────┘
```

### Request flow: workflow run

1. Client `POST /workflows/{id}/run` with `{ "message": "..." }`
2. API creates `WorkflowRun` (`status=running`) and returns `run_id`
3. `asyncio.create_task(execute_workflow(...))` runs in background
4. `execute_workflow` opens its own DB session, builds LangGraph, streams `astream_events`
5. Events are **broadcast** on `/ws/logs` and **persisted** as `Message` rows
6. Run updated to `completed` or `failed` with `result` JSON

### Why LangGraph?

LangGraph maps 1:1 to the visual workflow builder: each canvas node becomes a graph node, each edge becomes routing logic. It supports **conditional branches** (`if_output_contains`, `if_error`), **terminal nodes** (`__end__`), and **streaming** via `astream_events(version="v2")` for the monitor UI.

### Why FastAPI + React?

- **FastAPI**: native async, OpenAPI at `/docs`, WebSocket support, Pydantic validation
- **React + Vite**: fast HMR, React Flow for graphs, Tailwind for consistent dark UI

---

## 3. Technology stack

| Layer | Technology | Version (pinned) |
|-------|------------|------------------|
| Backend API | FastAPI | 0.111.0 |
| ASGI server | Uvicorn | 0.30.0 |
| ORM / DB | SQLAlchemy + SQLite | 2.0.30 |
| Agent runtime | LangGraph + LangChain | 0.1.19 / 0.2.5 |
| LLM provider | Groq via `langchain-groq` | 0.1.9 |
| Telegram | python-telegram-bot | 21.3 |
| Web search tool | duckduckgo-search | 5.3.1 |
| Frontend | React + TypeScript + Vite | 18.3 / 5.3 |
| Workflow UI | @xyflow/react | 12.x |
| Styling | Tailwind CSS | 3.4 |
| HTTP client | Axios | 1.7 |

---

## 4. Project structure

```
ai-orchestration-platform/
├── backend/
│   ├── main.py                 # FastAPI app, lifespan, CORS, routers
│   ├── database.py             # SQLite engine, SessionLocal, WAL pragma
│   ├── schemas.py              # Pydantic models + ALLOWED_MODELS / AVAILABLE_TOOLS
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── models/
│   │   ├── agent.py            # Agent ORM
│   │   ├── workflow.py         # Workflow, WorkflowRun ORM
│   │   └── message.py          # Message ORM
│   ├── routers/
│   │   ├── agents.py           # /agents CRUD + test
│   │   ├── workflows.py        # /workflows CRUD + run
│   │   ├── messages.py         # /messages + /conversations
│   │   └── ws.py               # /ws/logs + broadcast()
│   ├── services/
│   │   ├── agent_service.py    # Agent business logic + validation
│   │   ├── workflow_service.py # CRUD + execute_workflow()
│   │   ├── runtime.py          # LangGraph build + run_single_agent_graph
│   │   ├── channel_service.py  # TelegramChannelService
│   │   └── template_seeder.py  # Seed templates on empty DB
│   └── tools/
│       ├── __init__.py         # TOOL_REGISTRY, load_tools()
│       ├── web_search.py
│       ├── calculator.py
│       ├── summarizer.py
│       └── send_message.py
├── frontend/
│   ├── src/
│   │   ├── App.tsx             # Router + side nav
│   │   ├── api/client.ts       # Typed Axios APIs
│   │   ├── hooks/useWebSocket.ts
│   │   ├── pages/              # Agents, Workflow, Monitor, Messages
│   │   └── components/         # AgentForm, AgentCard, NodeAgent
│   ├── package.json
│   └── Dockerfile
├── data/                       # SQLite DB (gitignored contents)
├── .env.example
├── .env                        # Local secrets (gitignored)
├── docker-compose.yml
├── setup.bat                   # Windows first-time setup
├── run_backend.bat
├── run_frontend.bat
├── README.md                   # Quick start
└── DOCUMENTATION.md            # This file
```

---

## 5. Installation & setup

### Prerequisites

- **Python 3.11+** — https://python.org/downloads (check “Add Python to PATH”)
- **Node.js LTS** — https://nodejs.org
- **Groq API key** — https://console.groq.com (free tier available)

### Windows (recommended)

```text
1. Double-click setup.bat
2. Edit .env → set GROQ_API_KEY=gsk_...
3. Double-click run_backend.bat   (keep window open)
4. Double-click run_frontend.bat (new window)
5. Open http://localhost:5173
```

### Manual (all platforms)

```bash
cd ai-orchestration-platform

# Backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env   # add GROQ_API_KEY

set PYTHONPATH=.        # Windows CMD
# export PYTHONPATH=.  # macOS/Linux
uvicorn backend.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### Docker

```bash
cp .env.example .env
# Edit GROQ_API_KEY
docker-compose up --build
```

| Service | URL |
|---------|-----|
| UI | http://localhost:5173 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| WebSocket | ws://localhost:8000/ws/logs |

### First startup

On boot, the API:

1. Creates SQLite tables (`Base.metadata.create_all`)
2. Enables WAL journal mode
3. Runs `seed_templates()` if no workflows exist (5 agents + 2 workflows)

To **re-seed** templates: stop backend, delete `data/platform.db`, restart.

---

## 6. Configuration

### Environment variables (`.env`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GROQ_API_KEY` | Yes | — | Groq API key for all LLM calls |
| `TELEGRAM_BOT_TOKEN` | No | — | Telegram BotFather token |
| `TELEGRAM_AGENT_ID` | No | — | Agent UUID to use for Telegram; else first agent with `telegram` in channels |
| `DATABASE_URL` | No | `sqlite:///./data/platform.db` | SQLAlchemy URL (resolved to absolute path on Windows) |
| `CORS_ORIGINS` | No | `http://localhost:5173` | Comma-separated allowed origins |
| `LOG_LEVEL` | No | `INFO` | Python logging level |
| `SUMMARIZER_MODEL` | No | `llama3-8b-8192` | Model for summarizer tool (override in code if decommissioned) |

### Supported Groq models (validation)

Configured in `backend/schemas.py` and `frontend/src/api/client.ts`:

- `openai/gpt-oss-120b` (default)
- `llama3-70b-8192`
- `llama3-8b-8192`
- `mixtral-8x7b-32768`
- `gemma2-9b-it`

> Check [Groq deprecations](https://console.groq.com/docs/deprecations) — older Llama IDs may be decommissioned.

### Windows asyncio

`backend/main.py` sets `WindowsSelectorEventLoopPolicy` before other imports so uvicorn, WebSockets, and background tasks work correctly on Windows.

---

## 7. Data model

### Agent

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID string | Primary key |
| `name` | string | Display name |
| `role` | string | e.g. researcher, triage |
| `system_prompt` | text | Prepended to each node invocation |
| `model` | string | Groq model id |
| `tools` | JSON array | Tool names from registry |
| `channels` | JSON array | e.g. `["telegram"]` |
| `memory_enabled` | bool | Reserved for future memory |
| `schedule_cron` | string? | Cron expression |
| `guardrails` | JSON | `max_tokens`, `forbidden_topics` |
| `created_at`, `updated_at` | datetime | Timestamps |

### Workflow

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `name`, `description` | string | Metadata |
| `nodes` | JSON | `[{ id, agent_id, position? }]` |
| `edges` | JSON | `[{ source, target, condition?, value? }]` |
| `entry_node` | string? | First node id |
| `created_at` | datetime | |

### WorkflowRun

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Run id |
| `workflow_id` | FK | Parent workflow |
| `status` | string | `pending`, `running`, `completed`, `failed` |
| `started_at`, `finished_at` | datetime | |
| `result` | JSON | `{ output, last_agent }` or `{ error }` |

### Message

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | |
| `agent_id` | FK? | Responding agent |
| `workflow_run_id` | FK? | Associated run |
| `role` | string | `user`, `assistant`, `agent`, `system` |
| `content` | text | |
| `channel` | string? | `workflow`, `telegram`, etc. |
| `external_user_id` | string? | Telegram user id for grouping |
| `timestamp` | datetime | |

---

## 8. REST API reference

Base URL: `http://localhost:8000`

Interactive docs: **http://localhost:8000/docs**

### Health & utilities

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | `{ "status": "ok" }` |
| GET | `/tools` | List registered tool names |

### Agents — `/agents`

| Method | Path | Body | Response |
|--------|------|------|----------|
| GET | `/agents` | — | `AgentResponse[]` |
| POST | `/agents` | `AgentCreate` | `AgentResponse` (201) |
| GET | `/agents/{id}` | — | `AgentResponse` |
| PUT | `/agents/{id}` | `AgentUpdate` (partial) | `AgentResponse` |
| DELETE | `/agents/{id}` | — | 204 |
| POST | `/agents/{id}/test` | `{ "message": "..." }` | `{ "response", "agent_id" }` |

**AgentCreate example:**

```json
{
  "name": "Research Bot",
  "role": "researcher",
  "system_prompt": "You search the web and summarize findings.",
  "model": "openai/gpt-oss-120b",
  "tools": ["web_search"],
  "channels": ["telegram"],
  "memory_enabled": false,
  "schedule_cron": null,
  "guardrails": {
    "max_tokens": 4096,
    "forbidden_topics": ["politics", "violence"]
  }
}
```

Validation errors return **400** for unknown `model` or `tools`.

### Workflows — `/workflows`

| Method | Path | Description |
|--------|------|-------------|
| GET | `/workflows` | List all (newest first) |
| POST | `/workflows` | Create workflow |
| GET | `/workflows/{id}` | Get one |
| PUT | `/workflows/{id}` | Update nodes/edges/name |
| DELETE | `/workflows/{id}` | Delete |
| POST | `/workflows/{id}/run` | Start async run → `{ run_id, status }` |
| GET | `/workflows/{id}/runs` | List runs for workflow |
| GET | `/workflows/runs/{run_id}` | Get run status + result |
| GET | `/workflows/runs/{run_id}/messages` | Messages for that run |

**Run request:**

```json
{ "message": "Research the latest news about renewable energy." }
```

**Workflow node/edge JSON (stored in DB):**

```json
{
  "name": "My Pipeline",
  "entry_node": "step1",
  "nodes": [
    { "id": "step1", "agent_id": "<uuid>", "position": { "x": 0, "y": 0 } }
  ],
  "edges": [
    { "source": "step1", "target": "step2", "condition": "always" },
    { "source": "step2", "target": "__end__", "condition": "always" }
  ]
}
```

### Messages — `/messages`

| Method | Path | Query params | Description |
|--------|------|--------------|-------------|
| GET | `/messages` | `agent_id`, `run_id`, `channel`, `limit` (max 500) | Filtered history |
| GET | `/messages/conversations` | — | Grouped by `channel` + `external_user_id` |

---

## 9. WebSocket live logs

**Endpoint:** `ws://localhost:8000/ws/logs`

- Server sends **ping** every 20 seconds (`type: "ping"`)
- All connected clients receive `broadcast()` events from workflow runs, tools, and Telegram

### Event schema

```json
{
  "type": "agent_message | tool_call | token | workflow_status | ping",
  "run_id": "uuid-or-empty",
  "agent": "AgentName",
  "content": "...",
  "timestamp": "2026-05-26T10:00:00+00:00",
  "status": "running | completed | failed",
  "tool": "web_search",
  "input": "..."
}
```

| type | When emitted |
|------|----------------|
| `token` | LLM streaming chunk (`on_chat_model_stream`) |
| `tool_call` | Tool invocation start |
| `agent_message` | Agent node finished; Telegram in/out |
| `workflow_status` | Run started / completed / failed |
| `ping` | Keepalive |

Frontend filters by `run_id` on the Workflow page live drawer.

---

## 10. LangGraph runtime

**Module:** `backend/services/runtime.py`

### Core functions

| Function | Purpose |
|----------|---------|
| `build_agent_node(agent)` | Returns a node callable: guardrails → LLM + tool loop (max 5 iterations) |
| `build_workflow_graph(nodes, edges, agent_map, entry_node)` | Compiles `StateGraph` with conditional routing |
| `run_single_agent_graph(agent, message)` | One-node graph for tests and Telegram |
| `execute_workflow` (in `workflow_service.py`) | Full run with DB + broadcast |

### Workflow state (`WorkflowState`)

```python
{
  "messages": [HumanMessage, AIMessage, ...],
  "last_agent": str,
  "error": str | None,
  "output": str | None,
  "run_id": str
}
```

### Edge conditions

| Condition | Behavior |
|-----------|----------|
| `always` | Always take this edge (lowest priority when multiple edges) |
| `if_error` | Route when `state.error` is set |
| `if_output_contains` | Match `value` / `contains` against last output (case-insensitive) |
| `custom` | Evaluates `edge.expression` with `state` in scope (use carefully) |

Target `__end__` maps to LangGraph `END`.

### Guardrails

- **forbidden_topics**: list or comma-separated in UI; blocks if topic appears in user message
- **max_tokens**: stored in guardrails JSON (UI); extend runtime to enforce if needed

---

## 11. Built-in tools

Registered in `backend/tools/__init__.py` → `TOOL_REGISTRY`.

| Tool | File | Description |
|------|------|-------------|
| `web_search` | `web_search.py` | DuckDuckGo top 5 results (`title\nbody\nurl`) |
| `calculator` | `calculator.py` | Safe AST eval: `+ - * / ** %` |
| `summarizer` | `summarizer.py` | Secondary Groq call → 3–5 bullet points |
| `send_message` | `send_message.py` | In-memory mailbox queue between agents |

Agents bind tools via `llm.bind_tools()`; the node runs a ReAct-style loop until no tool calls remain.

---

## 12. Telegram channel

**Module:** `backend/services/channel_service.py`

### Setup

1. Create bot via [@BotFather](https://t.me/BotFather) → copy token
2. Set `TELEGRAM_BOT_TOKEN` in `.env`
3. Optional: set `TELEGRAM_AGENT_ID` to a specific agent UUID
4. Or add `"telegram"` to an agent’s `channels` in the UI

### Flow

1. User sends text → `_handle`
2. Inbound message saved to DB (`channel=telegram`, `external_user_id`)
3. `run_single_agent_graph(agent, text)` via Groq
4. Outbound message saved + WebSocket broadcast
5. `reply_text` to user

If token is missing, startup logs a warning and skips the bot.

---

## 13. Frontend application

**Base URL:** `http://localhost:8000` (see `frontend/src/api/client.ts`)

### Routes

| Path | Page | Features |
|------|------|----------|
| `/` | AgentsPage | Grid, create/edit modal, delete confirm |
| `/workflows` | WorkflowPage | React Flow canvas, drag agents, edge conditions, templates, run + live log drawer |
| `/monitor` | MonitorPage | Stat cards + live WebSocket table with filters |
| `/messages` | MessagesPage | Conversation list + chat bubbles |

### Key components

- **AgentForm** — all agent fields; tools/channels as toggle pills; guardrails
- **AgentCard** — summary card with edit/delete
- **NodeAgent** — custom React Flow node (name, role, model badge)
- **useWebSocket** — connects to `/ws/logs`, ignores pings

### Styling

- Dark theme: `bg-slate-900`, accents `cyan`
- Fonts: DM Sans (UI), JetBrains Mono (code/logs)

---

## 14. Pre-built workflow templates

Seeded only when the `workflows` table is empty.

### Template 1: Research & Summarize

```
[User Input] → Researcher (web_search) → Summarizer → END
```

| Agent | Model | Tools |
|-------|-------|-------|
| Researcher | openai/gpt-oss-120b | web_search |
| Summarizer | openai/gpt-oss-120b | summarizer |

### Template 2: Triage & Respond

```
[User Input] → Triage
    ├─ (output contains "complex") → Expert (web_search, calculator) → Formatter → END
    └─ (always) → Formatter → END
```

| Agent | Role |
|-------|------|
| Triage | Returns only `simple` or `complex` |
| Expert | Detailed answer with tools |
| Formatter | User-friendly formatted output |

Load templates in the UI via **Workflows → Load template** dropdown.

---

## 15. Extension guides

### Add a new workflow template

1. Edit `backend/services/template_seeder.py`
2. Create `Agent` records with prompts, models, tools
3. Create `Workflow` with `nodes`, `edges`, `entry_node`
4. Delete `data/platform.db` and restart (or insert via API)

### Add a new tool

1. Create `backend/tools/my_tool.py` with `@tool` decorator
2. Register in `backend/tools/__init__.py` → `TOOL_REGISTRY`
3. Add name to `AVAILABLE_TOOLS` in `schemas.py`
4. Restart backend

### Add a new channel (e.g. Slack)

1. Create `backend/services/slack_service.py` with `start()`, `stop()`, handler
2. Handler pattern: save inbound → `run_single_agent_graph` → save outbound → `broadcast` → reply
3. Register in `main.py` lifespan alongside Telegram
4. Add channel to `AgentForm` CHANNELS list in frontend

### Add a new Groq model

1. Add to `ALLOWED_MODELS` in `backend/schemas.py`
2. Add to `MODELS` in `frontend/src/api/client.ts`
3. Verify model id on Groq console

---

## 16. Docker deployment

**docker-compose.yml** runs:

- **backend** — port 8000, volume `./data:/app/data`, `GROQ_API_KEY` from `.env`
- **frontend** — port 5173, `VITE_API_URL=http://localhost:8000`

```bash
docker-compose up --build
```

Backend Dockerfile: `python:3.11-slim`, `uvicorn backend.main:app --host 0.0.0.0 --port 8000`

---

## 17. Troubleshooting

| Issue | Solution |
|-------|----------|
| `'python' is not recognized` | Install Python 3.11+, check PATH, or use `setup.bat` |
| `'npm' is not recognized` | Install Node.js LTS |
| Workflow run 500 / no event loop | Ensure `run_workflow` route is `async` (fixed in codebase) |
| `model_decommissioned` from Groq | Update agent/template models; delete DB and re-seed |
| `pip install` fails on duckduckgo-search 6.x | Project uses `5.3.1` to avoid Rust/MSVC on Windows |
| WebSocket not connecting | Use `WindowsSelectorEventLoopPolicy` (already in `main.py`) |
| Telegram not responding | Set `TELEGRAM_BOT_TOKEN`; assign agent to channel |
| Old templates after model change | Delete `data/platform.db`, restart backend |
| CORS errors | Set `CORS_ORIGINS` to your frontend URL |

### Verify backend

```bash
curl http://localhost:8000/health
curl http://localhost:8000/tools
```

### Verify agent + Groq

```bash
curl -X POST http://localhost:8000/agents/{id}/test \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"Hello\"}"
```

---

## License & demo

This project was built as a hiring-challenge deliverable. Add your demo video link in `README.md` when available.

**Related files:** [README.md](README.md) (quick start) · [API docs](http://localhost:8000/docs) (when server is running)
