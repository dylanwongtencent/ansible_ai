from __future__ import annotations

import os
import subprocess
from pathlib import Path

from ..exceptions import ToolError
from .base import BaseTool, ToolExecutionContext


class ShellTool(BaseTool):
    name = "shell.run"
    description = "Run a shell command on the local system."
    input_schema = {
        "type": "object",
        "properties": {
            "cmd": {"type": ["string", "array"]},
            "cwd": {"type": "string"},
            "env": {"type": "object"},
            "timeout": {"type": "integer"},
            "check": {"type": "boolean"},
        },
        "required": ["cmd"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        cmd = args.get("cmd")
        if not cmd:
            raise ToolError("shell.run requires 'cmd'.")

        cwd = Path(args.get("cwd") or ctx.project_root).expanduser()
        env = os.environ.copy()
        env.update({str(k): str(v) for k, v in (args.get("env") or {}).items()})
        timeout = int(args.get("timeout", 300))
        check = bool(args.get("check", True))

        try:
            if isinstance(cmd, list):
                result = subprocess.run(
                    [str(part) for part in cmd],
                    cwd=cwd,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    shell=False,
                )
            else:
                result = subprocess.run(
                    str(cmd),
                    cwd=cwd,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    shell=True,
                )
        except subprocess.TimeoutExpired as exc:
            raise ToolError(f"shell.run timed out after {timeout}s") from exc
        except OSError as exc:
            raise ToolError(f"shell.run failed to start: {exc}") from exc

        payload = {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
            "cwd": str(cwd),
        }
        if check and result.returncode != 0:
            raise ToolError(
                f"shell.run failed with exit code {result.returncode}: {result.stderr or result.stdout}"
            )
        return payload
