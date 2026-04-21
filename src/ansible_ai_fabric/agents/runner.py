from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from ..exceptions import AgentExecutionError, ConfigurationError
from ..models import AgentSpec, GenerateRequest, Message
from ..tools.base import ToolExecutionContext
from ..utils import extract_json, pretty_json, truncate_text
from .openai_agents_engine import run_openai_agents


JSON_PROTOCOL = """You must respond with valid JSON only.

Schema:
{
  "action": "tool" | "final",
  "thought": "brief reasoning summary",
  "tool_name": "required when action is tool",
  "tool_input": { "tool args": "..." },
  "final": "required when action is final"
}

Rules:
- Never return markdown.
- Never wrap JSON in backticks.
- Use only tools from the provided list.
- When enough information exists, return action="final".
"""


class AgentRunner:
    def __init__(self, runtime, workflow_runner=None) -> None:
        self.runtime = runtime
        self.workflow_runner = workflow_runner

    def _resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        candidate = self.runtime.project_root / path
        if candidate.exists():
            return candidate
        return path.resolve()

    def load_agent(self, agent_path: str | Path) -> tuple[AgentSpec, Path]:
        path = self._resolve_path(agent_path)
        if not path.exists():
            raise ConfigurationError(f"Agent file not found: {path}")
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return AgentSpec.model_validate(data), path

    def run_file(
        self,
        agent_path: str | Path,
        *,
        goal: str,
        context: dict[str, Any] | None = None,
        provider_override: str | None = None,
    ) -> dict[str, Any]:
        spec, _ = self.load_agent(agent_path)
        return self.run_spec(spec, goal=goal, context=context or {}, provider_override=provider_override)

    def run_from_step(
        self,
        *,
        rendered_args: dict[str, Any],
        default_provider: str,
        base_context: dict[str, Any],
    ) -> dict[str, Any]:
        if "agent_path" in rendered_args:
            return self.run_file(
                rendered_args["agent_path"],
                goal=str(rendered_args["goal"]),
                context=rendered_args.get("context") or {},
                provider_override=rendered_args.get("provider") or default_provider,
            )
        if "agent" not in rendered_args:
            raise AgentExecutionError("agent.run requires either 'agent_path' or inline 'agent'.")
        spec = AgentSpec.model_validate(rendered_args["agent"])
        merged_context = dict(rendered_args.get("context") or {})
        merged_context.setdefault("workflow_context", base_context)
        return self.run_spec(
            spec,
            goal=str(rendered_args["goal"]),
            context=merged_context,
            provider_override=rendered_args.get("provider") or default_provider,
        )

    def run_spec(
        self,
        spec: AgentSpec,
        *,
        goal: str,
        context: dict[str, Any],
        provider_override: str | None = None,
    ) -> dict[str, Any]:
        if spec.engine == "openai_agents":
            return run_openai_agents(
                name=spec.name,
                goal=goal,
                instructions=spec.system_prompt,
                model=spec.model,
            )

        provider_name = provider_override or spec.provider or self.runtime.settings.default_provider
        provider = self.runtime.provider_registry.create(provider_name)

        allowed_tool_names = spec.tools
        tool_schemas = self.runtime.tool_registry.schemas(allowed_tool_names)
        history: list[dict[str, str]] = []

        for iteration in range(spec.max_iterations):
            system_prompt = (
                f"{spec.system_prompt}\n\n"
                f"{JSON_PROTOCOL}\n\n"
                f"Available tools:\n{pretty_json(tool_schemas)}"
            )
            messages = [
                Message(role="system", content=system_prompt),
                Message(
                    role="user",
                    content=(
                        f"Goal:\n{goal}\n\n"
                        f"Context:\n{pretty_json(context)}"
                    ),
                ),
            ]
            for item in history:
                messages.append(Message(role="assistant", content=item["decision"]))
                messages.append(
                    Message(
                        role="user",
                        content=f"Tool result for {item['tool_name']}:\n{item['result']}",
                    )
                )

            response = provider.generate(
                GenerateRequest(
                    messages=messages,
                    model=spec.model,
                    temperature=spec.temperature,
                )
            )

            try:
                decision = extract_json(response.text)
            except Exception:
                return {
                    "text": response.text,
                    "iterations": iteration + 1,
                    "engine": "json",
                    "provider": provider_name,
                }

            if not isinstance(decision, dict):
                raise AgentExecutionError("Agent output JSON must be an object.")

            action = decision.get("action", "final")
            if action == "final":
                return {
                    "text": str(decision.get("final") or response.text),
                    "decision": decision,
                    "iterations": iteration + 1,
                    "engine": "json",
                    "provider": provider_name,
                }

            if action != "tool":
                raise AgentExecutionError(f"Unsupported agent action: {action}")

            tool_name = decision.get("tool_name")
            if not tool_name:
                raise AgentExecutionError("Agent requested tool action without tool_name.")
            if tool_name not in allowed_tool_names:
                raise AgentExecutionError(f"Agent requested unauthorized tool: {tool_name}")

            tool = self.runtime.tool_registry.get(tool_name)
            tool_context = ToolExecutionContext(
                runtime=self.runtime,
                workflow_runner=self.workflow_runner,
                run_id=None,
                step_id=None,
                context=context,
                project_root=self.runtime.project_root,
            )
            tool_input = decision.get("tool_input") or {}
            result = tool.run(tool_input, tool_context)

            history.append(
                {
                    "decision": json.dumps(decision, ensure_ascii=False),
                    "tool_name": tool_name,
                    "result": truncate_text(pretty_json(result), spec.tool_result_char_limit),
                }
            )

        raise AgentExecutionError(
            f"Agent exceeded max_iterations ({spec.max_iterations}) without returning a final answer."
        )
