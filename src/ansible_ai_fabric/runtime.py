from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .config import AppSettings, load_settings
from .middlewares import JsonlMiddleware
from .providers import register_builtin_providers
from .registry import ProviderRegistry, ToolRegistry
from .state import SQLiteStateStore
from .tools import register_builtin_tools


@dataclass
class Runtime:
    project_root: Path
    settings: AppSettings
    provider_registry: ProviderRegistry
    tool_registry: ToolRegistry
    state_store: SQLiteStateStore
    middlewares: list


def build_runtime(
    project_root: str | Path | None = None,
    config_path: str | Path | None = None,
    state_dir: str | Path | None = None,
) -> Runtime:
    root = Path(project_root or os.getenv("AIF_PROJECT_ROOT") or os.getcwd()).resolve()
    settings = load_settings(root, config_path)

    state_location = Path(state_dir) if state_dir else Path(settings.state_dir)
    if not state_location.is_absolute():
        state_location = root / state_location
    db_path = state_location if state_location.suffix == ".sqlite3" else state_location / "runs.sqlite3"

    trace_location = Path(settings.traces_dir)
    if not trace_location.is_absolute():
        trace_location = root / trace_location
    trace_path = trace_location / "events.jsonl"

    provider_registry = ProviderRegistry(settings.providers)
    register_builtin_providers(provider_registry)

    tool_registry = ToolRegistry()
    register_builtin_tools(tool_registry)

    state_store = SQLiteStateStore(db_path)
    middlewares = [JsonlMiddleware(trace_path)]

    return Runtime(
        project_root=root,
        settings=settings,
        provider_registry=provider_registry,
        tool_registry=tool_registry,
        state_store=state_store,
        middlewares=middlewares,
    )
