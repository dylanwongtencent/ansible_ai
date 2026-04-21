from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from ..runtime import Runtime
    from ..workflows.runner import WorkflowRunner


@dataclass
class ToolExecutionContext:
    runtime: "Runtime"
    workflow_runner: "WorkflowRunner"
    run_id: str | None
    step_id: str | None
    context: dict[str, Any]
    project_root: Path


class BaseTool(ABC):
    name = "tool"
    description = ""
    input_schema: dict[str, Any] = {}

    def schema(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }

    @abstractmethod
    def run(self, args: dict[str, Any], ctx: ToolExecutionContext) -> Any:
        raise NotImplementedError
