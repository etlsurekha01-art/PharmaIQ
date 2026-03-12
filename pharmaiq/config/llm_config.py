"""LLM configuration helper for PharmaIQ.

Provides a reusable get_llm() that returns a configured
ChatGoogleGenerativeAI instance from LangChain's Google GenAI integration.

This module reads the API key from the environment. It will check
`GEMINI_API_KEY` first (used elsewhere in this project) and fall back to
`GOOGLE_API_KEY`.
"""
import os
from typing import Optional

try:
    # Expected import as requested by your spec
    from langchain_google_genai import ChatGoogleGenerativeAI
except Exception:  # pragma: no cover - optional dependency
    ChatGoogleGenerativeAI = None  # type: ignore


def get_llm(model: str = "gemini-1.5-pro", temperature: float = 0.0):
    """Return a configured ChatGoogleGenerativeAI LLM.

    The function will ensure a Google-style API key is available in
    the environment before constructing the LLM. It prefers `GEMINI_API_KEY`
    (used elsewhere in this repo) and falls back to `GOOGLE_API_KEY`.

    Args:
        model: model name to use (default: "gemini-1.5-pro").
        temperature: sampling temperature (default: 0.0).

    Returns:
        ChatGoogleGenerativeAI instance.

    Raises:
        ImportError: if the langchain_google_genai package is not installed.
    """
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if api_key:
        # Many Google/GenAI clients read GOOGLE_API_KEY; set it to be safe.
        os.environ.setdefault("GOOGLE_API_KEY", api_key)

    if ChatGoogleGenerativeAI is None:
        raise ImportError(
            "langchain_google_genai is required for get_llm(). "
            "Install it with: pip install langchain-google-genai"
        )

    return ChatGoogleGenerativeAI(model=model, temperature=temperature)
