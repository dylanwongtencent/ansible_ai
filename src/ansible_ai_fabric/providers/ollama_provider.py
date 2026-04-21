from __future__ import annotations

import os

from ..exceptions import ProviderError
from ..models import GenerateRequest, GenerateResponse
from ..utils import jsonable
from .base import BaseProvider


class OllamaProvider(BaseProvider):
    kind = "ollama"

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        try:
            from ollama import Client  # type: ignore
        except ImportError as exc:
            raise ProviderError(
                "Ollama provider requires the 'ollama' extra. Install with: pip install -e .[ollama]"
            ) from exc

        host = self.config.get("host") or os.getenv("OLLAMA_HOST")
        client = Client(host=host) if host else Client()
        model = request.model or self.config.get("model") or "llama3.2"

        messages: list[dict[str, str]] = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.extend(
            {"role": message.role, "content": message.content}
            for message in request.messages
        )

        options = {}
        if request.temperature is not None:
            options["temperature"] = request.temperature

        try:
            response = client.chat(model=model, messages=messages, options=options or None)
        except Exception as exc:
            raise ProviderError(f"Ollama request failed: {exc}") from exc

        text = response.get("message", {}).get("content", "")
        return GenerateResponse(
            text=text,
            raw=jsonable(response),
            usage=jsonable(response.get("usage", {})),
            model=model,
        )
