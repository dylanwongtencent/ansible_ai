from __future__ import annotations

from pathlib import Path

from ..exceptions import ToolError
from .base import BaseTool, ToolExecutionContext


class WriteFileTool(BaseTool):
    name = "fs.write"
    description = "Write content to a file."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"},
            "mode": {"type": "string"},
            "encoding": {"type": "string"},
        },
        "required": ["path", "content"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        path = args.get("path")
        if not path:
            raise ToolError("fs.write requires 'path'.")
        target = Path(path)
        if not target.is_absolute():
            target = ctx.project_root / target
        target.parent.mkdir(parents=True, exist_ok=True)
        content = args.get("content", "")
        if not isinstance(content, str):
            if isinstance(content, (dict, list)):
                import json
                content = json.dumps(content, indent=2, ensure_ascii=False)
            else:
                content = str(content)
        mode = args.get("mode", "w")
        encoding = args.get("encoding", "utf-8")
        with target.open(mode, encoding=encoding) as handle:
            handle.write(content)
        return {"path": str(target), "bytes": len(content.encode(encoding))}


class ReadFileTool(BaseTool):
    name = "fs.read"
    description = "Read a file as text."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "encoding": {"type": "string"},
        },
        "required": ["path"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        path = args.get("path")
        if not path:
            raise ToolError("fs.read requires 'path'.")
        target = Path(path)
        if not target.is_absolute():
            target = ctx.project_root / target
        if not target.exists():
            raise ToolError(f"File does not exist: {target}")
        encoding = args.get("encoding", "utf-8")
        return {"path": str(target), "content": target.read_text(encoding=encoding)}
