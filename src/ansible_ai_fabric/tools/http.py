from __future__ import annotations

import httpx

from ..exceptions import ToolError
from ..utils import jsonable
from .base import BaseTool, ToolExecutionContext


class HttpRequestTool(BaseTool):
    name = "http.request"
    description = "Make an HTTP request."
    input_schema = {
        "type": "object",
        "properties": {
            "method": {"type": "string"},
            "url": {"type": "string"},
            "headers": {"type": "object"},
            "params": {"type": "object"},
            "json": {"type": ["object", "array", "string", "number", "boolean", "null"]},
            "data": {"type": ["object", "string", "null"]},
            "timeout": {"type": "integer"},
            "raise_for_status": {"type": "boolean"},
        },
        "required": ["url"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        method = str(args.get("method", "GET")).upper()
        url = args.get("url")
        timeout = float(args.get("timeout", 60))
        if not url:
            raise ToolError("http.request requires 'url'.")

        try:
            response = httpx.request(
                method=method,
                url=url,
                headers=args.get("headers"),
                params=args.get("params"),
                json=args.get("json"),
                data=args.get("data"),
                timeout=timeout,
            )
            if args.get("raise_for_status", True):
                response.raise_for_status()
        except Exception as exc:
            raise ToolError(f"http.request failed: {exc}") from exc

        try:
            body = response.json()
        except Exception:
            body = response.text

        return {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "body": jsonable(body),
            "url": str(response.url),
        }
