"""Deprecated alias module.

The graph manager implementation has moved to `pharmaiq.graphs.graph_manager`.
This module remains for compatibility and will raise an informative ImportError
to guide users to the new location.
"""

raise ImportError(
    "pharmaiq.graph_orchestration.graph_manager is deprecated; "
    "use pharmaiq.graphs.graph_manager instead"
)
