"""Base agent class for PharmaIQ agents."""
from typing import Any, Dict, Optional

try:
    # LangChain is optional at scaffold time; import if available
    import langchain
except Exception:  # pragma: no cover - import optional
    langchain = None

from pharmaiq.integrations.gemini_client import GeminiClient


class AgentBase:
    def __init__(self, name: str, gemini_client: Optional[GeminiClient] = None):
        self.name = name
        self.gemini = gemini_client or GeminiClient()

    def run(self, prompt: str) -> Dict[str, Any]:
        """Run the agent with a prompt and return a response dict.

        This is a minimal example. Plug-in LangChain chains or custom logic here.
        """
        # In a full implementation, you might build a LangChain chain and run it.
        response = self.gemini.generate(prompt)
        return {"agent": self.name, "prompt": prompt, "response": response}
