from __future__ import annotations

from ..models import GenerateRequest, GenerateResponse
from .base import BaseProvider


class EchoProvider(BaseProvider):
    kind = "echo"

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        lines: list[str] = []
        if request.system:
            lines.append(f"SYSTEM: {request.system}")
        for message in request.messages:
            lines.append(f"{message.role.upper()}: {message.content}")
        prefix = self.config.get("prefix", "")
        body = "\n".join(lines)
        text = f"{prefix}{body}" if prefix else body
        return GenerateResponse(
            text=text,
            raw={"provider": self.kind, "echo": lines},
            model=self.config.get("model", "echo"),
            usage={},
        )
