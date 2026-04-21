from __future__ import annotations

from typing import Any

from ..exceptions import ConfigurationError, ProviderError
from ..models import GenerateRequest, GenerateResponse
from ..utils import import_string, jsonable
from .base import BaseProvider


def _normalize_langchain_output(result: Any) -> str:
    if isinstance(result, str):
        return result
    if hasattr(result, "content"):
        content = result.content
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    text = item.get("text") or item.get("content")
                    if text:
                        parts.append(str(text))
            return "\n".join(parts)
        return str(content)
    if isinstance(result, dict):
        if "text" in result:
            return str(result["text"])
        if "content" in result:
            return str(result["content"])
    return str(result)


class LangChainProvider(BaseProvider):
    kind = "langchain"

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        factory_path = self.config.get("factory")
        if not factory_path:
            raise ConfigurationError(
                "LangChain provider requires 'factory' in provider config, e.g. "
                "examples.langchain_factories:make_openai_chain"
            )

        try:
            factory = import_string(factory_path)
        except Exception as exc:
            raise ConfigurationError(f"Could not import LangChain factory '{factory_path}': {exc}") from exc

        factory_kwargs = self.config.get("factory_kwargs", {})
        try:
            runnable = factory(**factory_kwargs)
        except Exception as exc:
            raise ProviderError(f"Could not create LangChain runnable: {exc}") from exc

        mode = self.config.get("input_mode", "prompt")
        if mode == "messages":
            payload: Any = []
            if request.system:
                payload.append({"role": "system", "content": request.system})
            payload.extend({"role": m.role, "content": m.content} for m in request.messages)
        else:
            parts: list[str] = []
            if request.system:
                parts.append(request.system)
            parts.extend(message.content for message in request.messages)
            payload = "\n\n".join(parts)

        try:
            result = runnable.invoke(payload)
        except Exception as exc:
            raise ProviderError(f"LangChain invoke failed: {exc}") from exc

        return GenerateResponse(
            text=_normalize_langchain_output(result),
            raw=jsonable(result),
            model=request.model or self.config.get("model"),
        )
