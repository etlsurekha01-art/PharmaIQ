"""Base tool interface for PharmaIQ tools."""
from typing import Any, Dict


class ToolBase:
    def __init__(self, name: str):
        self.name = name

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Run the tool with inputs and return outputs. Override in subclasses."""
        raise NotImplementedError("Tool must implement run")
