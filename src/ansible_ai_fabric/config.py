from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class AppSettings(BaseModel):
    default_provider: str = "echo"
    providers: dict[str, dict[str, Any]] = Field(default_factory=dict)
    state_dir: str = ".aifabric/state"
    traces_dir: str = ".aifabric/traces"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    model_config = ConfigDict(extra="allow")


def load_settings(project_root: str | Path | None = None, config_path: str | Path | None = None) -> AppSettings:
    root = Path(project_root or os.getcwd()).resolve()
    path = Path(config_path).resolve() if config_path else root / "aifabric.yaml"
    data: dict[str, Any] = {}
    if path.exists():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            data = loaded
    if os.getenv("AIF_DEFAULT_PROVIDER"):
        data["default_provider"] = os.getenv("AIF_DEFAULT_PROVIDER")
    if os.getenv("AIF_STATE_DIR"):
        data["state_dir"] = os.getenv("AIF_STATE_DIR")
    if os.getenv("AIF_TRACES_DIR"):
        data["traces_dir"] = os.getenv("AIF_TRACES_DIR")
    return AppSettings(**data)
