from __future__ import annotations

from ..exceptions import ProviderError
from ..models import GenerateRequest, GenerateResponse
from ..utils import jsonable
from .base import BaseProvider


class TransformersProvider(BaseProvider):
    kind = "transformers"

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        try:
            from transformers import pipeline  # type: ignore
        except ImportError as exc:
            raise ProviderError(
                "Transformers provider requires the 'transformers' extra. Install with: pip install -e .[transformers]"
            ) from exc

        model = request.model or self.config.get("model") or "distilgpt2"
        task = self.config.get("task", "text-generation")
        max_new_tokens = int(self.config.get("max_new_tokens", 256))
        generator = pipeline(task, model=model)

        prompt_parts: list[str] = []
        if request.system:
            prompt_parts.append(request.system)
        prompt_parts.extend(message.content for message in request.messages)
        prompt = "\n\n".join(prompt_parts)

        kwargs = {"max_new_tokens": max_new_tokens}
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature

        try:
            response = generator(prompt, **kwargs)
        except Exception as exc:
            raise ProviderError(f"Transformers request failed: {exc}") from exc

        text = ""
        if isinstance(response, list) and response:
            generated = response[0].get("generated_text", "")
            text = generated[len(prompt):].lstrip() if generated.startswith(prompt) else generated
        else:
            text = str(response)

        return GenerateResponse(
            text=text,
            raw=jsonable(response),
            model=model,
        )
