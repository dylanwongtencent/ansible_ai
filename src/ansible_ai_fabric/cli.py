from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

from .agents.runner import AgentRunner
from .models import GenerateRequest, Message
from .runtime import build_runtime
from .utils import parse_cli_value, pretty_json
from .workflows.runner import WorkflowRunner


def _parse_key_values(values: list[str]) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for item in values:
        if "=" not in item:
            raise SystemExit(f"Expected KEY=VALUE, got: {item}")
        key, raw = item.split("=", 1)
        parsed[key] = parse_cli_value(raw)
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ansible-ai-fabric")
    parser.add_argument("--project-root", default=os.getenv("AIF_PROJECT_ROOT") or os.getcwd())
    parser.add_argument("--config", default=None)

    subparsers = parser.add_subparsers(dest="command", required=True)

    workflow_parser = subparsers.add_parser("workflow")
    workflow_sub = workflow_parser.add_subparsers(dest="workflow_command", required=True)

    workflow_run = workflow_sub.add_parser("run")
    workflow_run.add_argument("workflow_path")
    workflow_run.add_argument("--input", action="append", default=[])
    workflow_run.add_argument("--provider", default=None)

    workflow_resume = workflow_sub.add_parser("resume")
    workflow_resume.add_argument("run_id")

    agent_parser = subparsers.add_parser("agent")
    agent_sub = agent_parser.add_subparsers(dest="agent_command", required=True)

    agent_run = agent_sub.add_parser("run")
    agent_run.add_argument("agent_path")
    agent_run.add_argument("--goal", required=True)
    agent_run.add_argument("--context", action="append", default=[])
    agent_run.add_argument("--provider", default=None)

    generate_parser = subparsers.add_parser("generate")
    generate_parser.add_argument("--provider", default="echo")
    generate_parser.add_argument("--prompt", required=True)
    generate_parser.add_argument("--model", default=None)
    generate_parser.add_argument("--system-prompt", default=None)

    api_parser = subparsers.add_parser("api")
    api_parser.add_argument("--host", default="0.0.0.0")
    api_parser.add_argument("--port", type=int, default=8000)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    runtime = build_runtime(project_root=Path(args.project_root), config_path=args.config)

    if args.command == "workflow":
        runner = WorkflowRunner(runtime)
        if args.workflow_command == "run":
            result = runner.run_file(
                args.workflow_path,
                inputs=_parse_key_values(args.input),
                provider_override=args.provider,
            )
            print(pretty_json(result))
            return 0

        if args.workflow_command == "resume":
            run = runtime.state_store.get_run(args.run_id)
            if not run:
                raise SystemExit(f"Run not found: {args.run_id}")
            result = runner.run_file(
                run["workflow_path"],
                inputs=run["context"].get("inputs", {}),
                resume_run_id=args.run_id,
            )
            print(pretty_json(result))
            return 0

    if args.command == "agent":
        runner = AgentRunner(runtime)
        if args.agent_command == "run":
            context = _parse_key_values(args.context)
            result = runner.run_file(
                args.agent_path,
                goal=args.goal,
                context=context,
                provider_override=args.provider,
            )
            print(pretty_json(result))
            return 0

    if args.command == "generate":
        provider = runtime.provider_registry.create(args.provider)
        result = provider.generate(
            GenerateRequest(
                messages=[Message(role="user", content=args.prompt)],
                system=args.system_prompt,
                model=args.model,
            )
        )
        print(pretty_json(result.model_dump()))
        return 0

    if args.command == "api":
        try:
            import uvicorn  # type: ignore
        except ImportError as exc:
            raise SystemExit("API support requires the 'api' extra: pip install -e .[api]") from exc
        uvicorn.run(
            "ansible_ai_fabric.api.app:create_app",
            host=args.host,
            port=args.port,
            factory=True,
        )
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
