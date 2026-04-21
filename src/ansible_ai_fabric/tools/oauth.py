from __future__ import annotations

import httpx

from ..exceptions import ToolError
from .base import BaseTool, ToolExecutionContext


class OAuthTokenTool(BaseTool):
    name = "oauth.token"
    description = "Request an OAuth access token using client credentials or a compatible grant."
    input_schema = {
        "type": "object",
        "properties": {
            "token_url": {"type": "string"},
            "client_id": {"type": "string"},
            "client_secret": {"type": "string"},
            "scope": {"type": "string"},
            "audience": {"type": "string"},
            "grant_type": {"type": "string"},
            "use_basic_auth": {"type": "boolean"},
        },
        "required": ["token_url", "client_id", "client_secret"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        token_url = args.get("token_url")
        client_id = args.get("client_id")
        client_secret = args.get("client_secret")
        if not token_url or not client_id or not client_secret:
            raise ToolError("oauth.token requires token_url, client_id, and client_secret.")

        payload = {
            "grant_type": args.get("grant_type", "client_credentials"),
        }
        if args.get("scope"):
            payload["scope"] = args["scope"]
        if args.get("audience"):
            payload["audience"] = args["audience"]

        use_basic_auth = bool(args.get("use_basic_auth", False))
        headers = dict(args.get("headers") or {})
        try:
            if use_basic_auth:
                response = httpx.post(
                    token_url,
                    data=payload,
                    auth=(client_id, client_secret),
                    headers=headers,
                    timeout=float(args.get("timeout", 60)),
                )
            else:
                payload["client_id"] = client_id
                payload["client_secret"] = client_secret
                response = httpx.post(
                    token_url,
                    data=payload,
                    headers=headers,
                    timeout=float(args.get("timeout", 60)),
                )
            response.raise_for_status()
            return response.json()
        except Exception as exc:
            raise ToolError(f"oauth.token failed: {exc}") from exc
