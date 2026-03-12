"""Minimal MCP server (FastAPI) for PharmaIQ."""
from typing import Dict
import os

from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="PharmaIQ MCP Server")

    @app.get("/")
    def root() -> Dict[str, str]:
        return {"service": "PharmaIQ MCP Server", "status": "ok"}

    @app.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "healthy"}

    return app


def run_server():
    import uvicorn

    app = create_app()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)


app = create_app()
