from __future__ import annotations

from ..exceptions import AgentExecutionError
from ..utils import jsonable


def run_openai_agents(*, name: str, goal: str, instructions: str, model: str | None = None) -> dict:
    try:
        from agents import Agent, Runner  # type: ignore
    except ImportError as exc:
        raise AgentExecutionError(
            "OpenAI Agents engine requires the openai-agents package. Install with: pip install openai-agents"
        ) from exc

    try:
        agent = Agent(name=name, instructions=instructions, model=model)
        result = Runner.run_sync(agent, goal)
    except Exception as exc:
        raise AgentExecutionError(f"OpenAI Agents engine failed: {exc}") from exc

    final_output = getattr(result, "final_output", result)
    return {
        "text": str(final_output),
        "raw": jsonable(result),
        "engine": "openai_agents",
    }
