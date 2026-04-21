from __future__ import annotations

from typing import Any

from .exceptions import ConfigurationError
from .utils import deep_merge


class ProviderRegistry:
    def __init__(self, base_configs: dict[str, dict[str, Any]] | None = None) -> None:
        self._providers: dict[str, type] = {}
        self._base_configs = base_configs or {}

    def register(self, name: str, provider_cls: type) -> None:
        self._providers[name] = provider_cls

    def create(self, name: str, config: dict[str, Any] | None = None):
        try:
            provider_cls = self._providers[name]
        except KeyError as exc:
            raise ConfigurationError(f"Unknown provider: {name}") from exc
        merged = deep_merge(self._base_configs.get(name, {}), config or {})
        return provider_cls(merged)

    def names(self) -> list[str]:
        return sorted(self._providers.keys())


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Any] = {}

    def register(self, tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str):
        try:
            return self._tools[name]
        except KeyError as exc:
            raise ConfigurationError(f"Unknown tool: {name}") from exc

    def has(self, name: str) -> bool:
        return name in self._tools

    def names(self) -> list[str]:
        return sorted(self._tools.keys())

    def schemas(self, names: list[str] | None = None) -> list[dict[str, Any]]:
        selected = names or self.names()
        return [self.get(name).schema() for name in selected]
