from pathlib import Path

from ansible_ai_fabric.runtime import build_runtime
from ansible_ai_fabric.workflows.runner import WorkflowRunner


def test_echo_workflow_writes_file(tmp_path: Path):
    workflow_path = tmp_path / "workflow.yml"
    output_path = tmp_path / "out.txt"
    workflow_path.write_text(
        """
name: demo
provider: echo
steps:
  - id: generate
    uses: ai.generate
    with:
      prompt: "Hello {{ inputs.name }}"
  - id: write
    uses: fs.write
    with:
      path: "{{ inputs.output_path }}"
      content: "{{ steps.generate.output.text }}"
""".strip()
    )

    runtime = build_runtime(project_root=tmp_path)
    runner = WorkflowRunner(runtime)
    result = runner.run_file(
        workflow_path,
        inputs={"name": "Ada", "output_path": str(output_path)},
    )

    assert result["status"] == "succeeded"
    assert output_path.exists()
    assert "Hello Ada" in output_path.read_text(encoding="utf-8")
