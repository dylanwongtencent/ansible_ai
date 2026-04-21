from __future__ import annotations

import asyncio
import inspect

from ..exceptions import ToolError
from ..utils import import_string, jsonable
from .base import BaseTool, ToolExecutionContext


class PythonCallTool(BaseTool):
    name = "python.call"
    description = "Call a Python function or callable by import path."
    input_schema = {
        "type": "object",
        "properties": {
            "target": {"type": "string"},
            "kwargs": {"type": "object"},
        },
        "required": ["target"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext):
        target_path = args.get("target")
        if not target_path:
            raise ToolError("python.call requires 'target'.")

        kwargs = dict(args.get("kwargs") or {})
        try:
            target = import_string(target_path)
        except Exception as exc:
            raise ToolError(f"Could not import Python target '{target_path}': {exc}") from exc

        try:
            signature = inspect.signature(target)
        except (TypeError, ValueError):
            signature = None

        if signature:
            if "context" in signature.parameters and "context" not in kwargs:
                kwargs["context"] = ctx.context
            if "runtime" in signature.parameters and "runtime" not in kwargs:
                kwargs["runtime"] = ctx.runtime
            if "tool_context" in signature.parameters and "tool_context" not in kwargs:
                kwargs["tool_context"] = ctx

        try:
            result = target(**kwargs)
            if asyncio.iscoroutine(result):
                result = asyncio.run(result)
        except Exception as exc:
            raise ToolError(f"python.call failed: {exc}") from exc
        return jsonable(result)
