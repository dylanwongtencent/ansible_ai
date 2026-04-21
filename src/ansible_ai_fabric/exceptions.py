class AIFabricError(Exception):
    """Base exception for ansible-ai-fabric."""


class ConfigurationError(AIFabricError):
    """Raised when the runtime is misconfigured."""


class ProviderError(AIFabricError):
    """Raised when a provider fails."""


class ToolError(AIFabricError):
    """Raised when a tool fails."""


class WorkflowExecutionError(AIFabricError):
    """Raised when a workflow step fails."""


class AgentExecutionError(AIFabricError):
    """Raised when an agent cannot complete."""
