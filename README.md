# MCP + LangChain Learning Project

A hands-on sandbox for connecting **Model Context Protocol (MCP)** servers to a **LangChain** agent. You run two MCP servers (math and weather) over different transports, expose their tools to an LLM, and let the agent decide when to call them.

Use this repo as a reference when you revisit MCP, LangGraph/LangChain agents, or Groq-hosted models.

---

## What You Will Learn

| Topic | Where it lives in this repo |
|--------|-----------------------------|
| Defining MCP tools with FastMCP | `mathserver.py`, `weather.py` |
| **stdio** transport (subprocess MCP server) | `mathserver.py` + `client.py` → `"math"` config |
| **Streamable HTTP** transport (remote MCP server) | `weather.py` + `client.py` → `"weather"` config |
| Wiring multiple MCP servers into one client | `MultiServerMCPClient` in `client.py` |
| LangChain agent with tool calling | `create_agent` + `ChatGroq` in `client.py` |
| Exploring Groq model IDs | `model_search.ipynb` |

---

## Architecture

```mermaid
flowchart LR
    subgraph client["client.py (LangChain agent)"]
        LLM["ChatGroq\n(llama-3.3-70b-versatile)"]
        Agent["create_agent(model, tools)"]
        MCPClient["MultiServerMCPClient"]
    end

    subgraph math["mathserver.py"]
        M1["FastMCP: add, multiply"]
    end

    subgraph weather_srv["weather.py"]
        M2["FastMCP: get_weather"]
    end

    Agent --> LLM
    Agent --> MCPClient
    MCPClient -->|stdio subprocess| M1
    MCPClient -->|HTTP localhost:8000/mcp| M2
```

**Flow in one sentence:** the agent receives a user message, the LLM may choose MCP tools (`add`, `multiply`, `get_weather`), `langchain-mcp-adapters` forwards those calls to the right server, and the final answer is printed from the last message in the response.

---

## Project Layout

```
mcplangchain/
├── client.py          # Main demo: multi-server MCP client + LangChain agent
├── mathserver.py      # MCP server (stdio): add, multiply
├── weather.py         # MCP server (HTTP): get_weather
├── main.py            # Placeholder entry (not used for the MCP demo)
├── model_search.ipynb # Notebook: list Groq models (exploration)
├── pyproject.toml     # uv/pip project metadata and dependencies
├── requirements.txt   # Pip-style dependency list
└── .env               # API keys (gitignored) — create locally
```

---

## Prerequisites

- **Python 3.12+** (see `.python-version`)
- A **[Groq](https://console.groq.com/)** API key
- **[uv](https://docs.astral.sh/uv/)** (recommended) or `pip` + `venv`

---

## Setup

### 1. Clone and enter the project

```bash
cd mcplangchain
```

### 2. Create a virtual environment and install dependencies

**With uv (matches `pyproject.toml` / `uv.lock`):**

```bash
uv sync
```

**With pip:**

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
pip install python-dotenv       # used by client.py for load_dotenv()
```

### 3. Configure environment variables

Create a `.env` file in the project root (already gitignored):

```env
GROQ_API_KEY=your_groq_api_key_here
```

`ChatGroq` reads `GROQ_API_KEY` from the environment after `load_dotenv()` runs in `client.py`.

---

## How to Run

You need **two terminals**: the weather server must be running before the client connects over HTTP. The math server is started automatically as a subprocess by the MCP client.

### Terminal 1 — start the weather MCP server

```bash
uv run python weather.py
# or: python weather.py
```

This serves MCP over **streamable HTTP** (default URL used by the client: `http://localhost:8000/mcp`).

### Terminal 2 — run the LangChain + MCP client

```bash
uv run python client.py
# or: python client.py
```

**Expected behavior:**

1. Math question: *"multiply 8 and 12 and 10?"* → agent should call `multiply` (possibly more than once) via the **stdio** math server.
2. Weather question: *"what is weather in California?"* → agent should call `get_weather` on the **HTTP** weather server.

Sample output shape:

```
Math responce:  <agent answer>
weather_responce:  <agent answer>
```

---

## Code Walkthrough (for review later)

### MCP servers (`mathserver.py`, `weather.py`)

Both use **FastMCP** from the `mcp` package:

- Decorate functions with `@mcp.tool()` so they become MCP tools the model can invoke.
- Docstrings on tools matter — they are part of the tool description sent to the LLM.

| File | Tools | Transport when run |
|------|--------|-------------------|
| `mathserver.py` | `add`, `multiply` | `stdio` — reads/writes JSON-RPC on stdin/stdout |
| `weather.py` | `get_weather` | `streamable-http` — exposes an HTTP MCP endpoint |

```python
# mathserver.py — subprocess-friendly
mcp.run(transport="stdio")

# weather.py — separate process, network access
mcp.run("streamable-http")
```

### MCP + LangChain client (`client.py`)

1. **`MultiServerMCPClient`** — register named servers with different connection settings.
2. **`await client.get_tools()`** — discover all tools from all servers and adapt them for LangChain.
3. **`create_agent(model, tools)`** — build an agent that can call those tools.
4. **`agent.ainvoke(...)`** — send chat-style messages; the model may emit tool calls in the loop.

**Math server config (stdio):** spawns `python mathserver.py` as a child process.

```python
"math": {
    "command": "python",
    "args": ["mathserver.py"],
    "transport": "stdio",
}
```

**Weather server config (HTTP):** connects to an already-running server.

```python
"weather": {
    "url": "http://localhost:8000/mcp",
    "transport": "streamable_http",
}
```

> **Note:** `client.py` imports `mathserver` and `weather` but does not use those modules directly; the real integration is through MCP transports above. Those imports can be removed without changing behavior.

### Notebook (`model_search.ipynb`)

Optional exploration: list available Groq models via the `groq` SDK. Useful when choosing a `ChatGroq(model="...")` name in `client.py`.

---

## Core Concepts Cheat Sheet

### Model Context Protocol (MCP)

- **Purpose:** a standard way for apps (hosts) to give LLMs access to **tools**, **resources**, and **prompts** from external **servers**.
- **Server:** exposes capabilities (here: Python functions as tools).
- **Client / host:** discovers tools and invokes them on behalf of the model.
- **Transport:** how client and server talk — this project uses **stdio** and **streamable HTTP**.

### Why two transports in one project?

| Transport | Pros | Used for |
|-----------|------|----------|
| **stdio** | Simple local dev; no open port; easy subprocess spawn | `mathserver.py` |
| **streamable HTTP** | Server can run separately, scale, or live on another machine | `weather.py` |

Comparing both in one repo helps you recognize the pattern when you read production setups (local tools vs remote services).

### LangChain + `langchain-mcp-adapters`

- **`MultiServerMCPClient`:** one place to configure many MCP backends.
- **`get_tools()`:** bridges MCP tool definitions → LangChain-compatible tools.
- **`create_agent`:** ReAct-style loop — model reasons, calls tools, observes results, answers.

---

## Experiments for Future Learning

Try these in order when you come back to the project:

1. **Add a third tool** on `mathserver.py` (e.g. `divide`) and ask the agent a division question.
2. **Change the weather implementation** to call a real API (Open-Meteo, etc.) instead of the stub string.
3. **Swap models** in `client.py` using IDs from `model_search.ipynb`.
4. **Single combined prompt** — one `ainvoke` that needs both math and weather in one answer.
5. **Error handling** — stop the weather server and observe what the client logs; restart and retry.
6. **LangGraph** — uncomment or try `create_react_agent` from `langgraph.prebuilt` (noted in `client.py`) and compare with `langchain.agents.create_agent`.
7. **New MCP server** — copy `mathserver.py`, register it in `MultiServerMCPClient`, and extend the agent config.

---

## Dependencies (reference)

From `pyproject.toml`:

| Package | Role |
|---------|------|
| `mcp` | FastMCP server, protocol implementation |
| `langchain-mcp-adapters` | `MultiServerMCPClient`, MCP → LangChain tools |
| `langchain` | Agents, message types |
| `langchain-groq` | Groq chat model |
| `langgraph` | Graph-based agents (available for next steps) |

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---------|----------------|-----|
| Connection error to weather | `weather.py` not running | Start Terminal 1 first |
| `GROQ_API_KEY` / auth errors | Missing or invalid `.env` | Set `GROQ_API_KEY` in `.env` |
| Math tools not found | Wrong cwd when running `client.py` | Run from project root so `mathserver.py` resolves |
| Port already in use | Another process on `8000` | Stop other server or change FastMCP HTTP port and update `client.py` URL |
| `ModuleNotFoundError` | venv not activated / deps not installed | `uv sync` or `pip install -r requirements.txt` |

---

## Official Docs & Further Reading

- [Model Context Protocol — specification](https://modelcontextprotocol.io/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [langchain-mcp-adapters](https://github.com/langchain-ai/langchain-mcp-adapters)
- [LangChain agents](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph](https://langchain-ai.github.io/langgraph/)
- [Groq API / models](https://console.groq.com/docs)

---

## Quick Command Reference

```bash
# Install
uv sync

# Run (two terminals)
uv run python weather.py
uv run python client.py
```

---

## License / Notes

Learning project — extend, break, and rebuild. Keep secrets in `.env` only; never commit API keys.
