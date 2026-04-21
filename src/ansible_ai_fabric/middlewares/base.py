from __future__ import annotations

from typing import Any


class BaseMiddleware:
    def before_step(self, run_id: str, step_id: str, uses: str, args: dict[str, Any]) -> None:
        return None

    def after_step(self, run_id: str, step_id: str, uses: str, output: Any) -> None:
        return None

    def on_error(self, run_id: str, step_id: str, uses: str, error: Exception) -> None:
        return None
