from __future__ import annotations

import os
from typing import Any

from ..exceptions import ProviderError
from ..models import GenerateRequest, GenerateResponse
from ..utils import jsonable
from .base import BaseProvider


def _normalize_content(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if item.get("type") in {"text", "output_text", "input_text"}:
                    parts.append(str(item.get("text", "")))
                elif "content" in item:
                    parts.append(str(item["content"]))
            else:
                text = getattr(item, "text", None)
                if text:
                    parts.append(str(text))
                elif hasattr(item, "content"):
                    parts.append(str(item.content))
        return "\n".join(part for part in parts if part)
    return str(content)


class OpenAIProvider(BaseProvider):
    kind = "openai"

    def _build_client(self):
        api_key_env = self.config.get("api_key_env", "OPENAI_API_KEY")
        api_key = self.config.get("api_key", os.getenv(api_key_env) or os.getenv("OPENAI_API_KEY") or "EMPTY")
        base_url = self.config.get("base_url") or os.getenv("OPENAI_BASE_URL")
        timeout = self.config.get("timeout", 120)

        enable_langfuse = str(
            self.config.get("enable_langfuse", os.getenv("AIF_ENABLE_LANGFUSE", "false"))
        ).lower() in {"1", "true", "yes"}
        enable_langsmith = str(
            self.config.get("enable_langsmith", os.getenv("AIF_ENABLE_LANGSMITH", "false"))
        ).lower() in {"1", "true", "yes"}

        try:
            if enable_langfuse:
                from langfuse.openai import OpenAI  # type: ignore
            else:
                from openai import OpenAI  # type: ignore
        except ImportError as exc:
            raise ProviderError(
                "OpenAI provider requires the 'openai' extra. Install with: pip install -e .[openai]"
            ) from exc

        client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

        if enable_langsmith:
            try:
                from langsmith.wrappers import wrap_openai  # type: ignore
            except ImportError as exc:
                raise ProviderError(
                    "LangSmith wrapping requires the 'observability' extra."
                ) from exc
            client = wrap_openai(client)

        return client

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        client = self._build_client()
        model = request.model or self.config.get("model") or "gpt-4.1-mini"

        messages: list[dict[str, str]] = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.extend(
            {"role": message.role, "content": message.content}
            for message in request.messages
        )

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
        }
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature

        try:
            response = client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise ProviderError(f"OpenAI provider request failed: {exc}") from exc

        message = response.choices[0].message
        text = _normalize_content(getattr(message, "content", ""))
        tool_calls = jsonable(getattr(message, "tool_calls", None) or [])
        usage = jsonable(getattr(response, "usage", {}) or {})

        return GenerateResponse(
            text=text,
            raw=jsonable(response),
            usage=usage,
            model=getattr(response, "model", model),
            tool_calls=tool_calls,
        )
