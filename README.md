# PharmaIQ

PharmaIQ is an AI agent system scaffold using LangChain and LangGraph concepts, with an integration point for the Gemini API.

This repository provides a starter structure for:
- Agents
- Tools
- Graph orchestration
- Data simulation
- MCP servers (FastAPI)

The code is intentionally minimal to get you started. Fill in your project-specific logic and models.

Requirements and notes
- Uses LangChain and LangGraph libraries (placeholders in requirements)
- Gemini API integration is provided as a stub; supply your API keys in `.env`

Quick start

1. Create a virtualenv and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and set keys.

3. Run the MCP server (FastAPI):

```bash
python -m pharmaiq.main --run-server
```

4. Run data simulation example:

```bash
python -m pharmaiq.main --simulate 10
```

Files of interest
- `pharmaiq/main.py` - entrypoint/CLI
- `pharmaiq/agents/agent_base.py` - agent base class
- `pharmaiq/integrations/gemini_client.py` - Gemini API stub
- `pharmaiq/graph_orchestration/graph_manager.py` - graph orchestration stub
- `pharmaiq/mcp_servers/server.py` - FastAPI app

 - `pharmaiq/graphs/graph_manager.py` - graph orchestration stub
 - `pharmaiq/mcp_servers/server.py` - FastAPI app

License: Add your license
