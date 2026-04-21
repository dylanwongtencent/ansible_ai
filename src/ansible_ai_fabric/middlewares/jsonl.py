from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..utils import ensure_dir, jsonable, utcnow_iso
from .base import BaseMiddleware


class JsonlMiddleware(BaseMiddleware):
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        ensure_dir(self.path.parent)

    def _write(self, payload: dict[str, Any]) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(jsonable(payload), ensure_ascii=False) + "\n")

    def before_step(self, run_id: str, step_id: str, uses: str, args: dict[str, Any]) -> None:
        self._write({
            "ts": utcnow_iso(),
            "event": "before_step",
            "run_id": run_id,
            "step_id": step_id,
            "uses": uses,
            "args": args,
        })

    def after_step(self, run_id: str, step_id: str, uses: str, output: Any) -> None:
        self._write({
            "ts": utcnow_iso(),
            "event": "after_step",
            "run_id": run_id,
            "step_id": step_id,
            "uses": uses,
            "output": output,
        })

    def on_error(self, run_id: str, step_id: str, uses: str, error: Exception) -> None:
        self._write({
            "ts": utcnow_iso(),
            "event": "error",
            "run_id": run_id,
            "step_id": step_id,
            "uses": uses,
            "error": {"type": error.__class__.__name__, "message": str(error)},
        })
