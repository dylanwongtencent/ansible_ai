from __future__ import annotations

from .base import BaseTool, ToolExecutionContext


class WorkflowTool(BaseTool):
    name = "workflow.run"
    description = "Run another workflow from inside a workflow or agent."
    input_schema = {
        "type": "object",
        "properties": {
            "workflow_path": {"type": "string"},
            "inputs": {"type": "object"},
            "provider": {"type": "string"},
        },
        "required": ["workflow_path"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        result = ctx.workflow_runner.run_file(
            workflow_path=args["workflow_path"],
            inputs=args.get("inputs") or {},
            provider_override=args.get("provider"),
        )
        return result
