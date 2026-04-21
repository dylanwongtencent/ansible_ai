from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models import GenerateRequest, GenerateResponse


class BaseProvider(ABC):
    kind = "base"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    @abstractmethod
    def generate(self, request: GenerateRequest) -> GenerateResponse:
        raise NotImplementedError
