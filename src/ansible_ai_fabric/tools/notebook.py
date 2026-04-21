from __future__ import annotations

from pathlib import Path
from pprint import pformat

from ..exceptions import ToolError
from .base import BaseTool, ToolExecutionContext


class NotebookRunTool(BaseTool):
    name = "notebook.run"
    description = "Execute a Jupyter notebook and write the executed notebook to disk."
    input_schema = {
        "type": "object",
        "properties": {
            "notebook_path": {"type": "string"},
            "output_path": {"type": "string"},
            "cwd": {"type": "string"},
            "timeout": {"type": "integer"},
            "kernel_name": {"type": "string"},
            "parameters": {"type": "object"},
        },
        "required": ["notebook_path"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        try:
            import nbformat  # type: ignore
            from nbclient import NotebookClient  # type: ignore
        except ImportError as exc:
            raise ToolError(
                "notebook.run requires the 'notebooks' extra. Install with: pip install -e .[notebooks]"
            ) from exc

        notebook_path = Path(args["notebook_path"])
        if not notebook_path.is_absolute():
            notebook_path = ctx.project_root / notebook_path
        if not notebook_path.exists():
            raise ToolError(f"Notebook not found: {notebook_path}")

        output_path = Path(args.get("output_path") or notebook_path.with_name(notebook_path.stem + ".executed.ipynb"))
        if not output_path.is_absolute():
            output_path = ctx.project_root / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cwd = Path(args.get("cwd") or notebook_path.parent)
        if not cwd.is_absolute():
            cwd = ctx.project_root / cwd

        timeout = int(args.get("timeout", 600))
        kernel_name = args.get("kernel_name")
        parameters = dict(args.get("parameters") or {})

        try:
            notebook = nbformat.read(notebook_path, as_version=4)
            if parameters:
                assignments = "\n".join(f"{key} = {pformat(value)}" for key, value in parameters.items())
                param_cell = nbformat.v4.new_code_cell(assignments, metadata={"tags": ["parameters", "injected-parameters"]})
                notebook.cells = [param_cell] + list(notebook.cells)
            client = NotebookClient(
                notebook,
                timeout=timeout,
                kernel_name=kernel_name,
                resources={"metadata": {"path": str(cwd)}},
            )
            client.execute()
            nbformat.write(notebook, output_path)
        except Exception as exc:
            raise ToolError(f"notebook.run failed: {exc}") from exc

        return {"notebook_path": str(notebook_path), "output_path": str(output_path)}
