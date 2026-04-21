from __future__ import annotations

import os

from ..exceptions import ToolError
from ..utils import jsonable
from .base import BaseTool, ToolExecutionContext


class ComposioExecuteTool(BaseTool):
    name = "composio.execute"
    description = "Execute a Composio tool or list available tools for a user."
    input_schema = {
        "type": "object",
        "properties": {
            "action": {"type": "string"},
            "user_id": {"type": "string"},
            "tool": {"type": "string"},
            "toolkits": {"type": "array"},
            "arguments": {"type": "object"},
            "api_key": {"type": "string"},
            "api_key_env": {"type": "string"},
        },
        "required": ["user_id"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext):
        try:
            from composio import Composio  # type: ignore
        except ImportError as exc:
            raise ToolError(
                "composio.execute requires the 'composio' extra. Install with: pip install -e .[composio]"
            ) from exc

        api_key_env = args.get("api_key_env", "COMPOSIO_API_KEY")
        api_key = args.get("api_key") or os.getenv(api_key_env)
        sdk = Composio(api_key=api_key) if api_key else Composio()

        action = args.get("action", "execute")
        user_id = args["user_id"]

        try:
            if action == "get_tools":
                result = sdk.tools.get(user_id, toolkits=args.get("toolkits") or [])
            else:
                tool_name = args.get("tool")
                if not tool_name:
                    raise ToolError("composio.execute action=execute requires 'tool'.")
                result = sdk.tools.execute(
                    tool_name,
                    arguments=args.get("arguments") or {},
                    user_id=user_id,
                )
        except Exception as exc:
            raise ToolError(f"composio.execute failed: {exc}") from exc

        return jsonable(result)
