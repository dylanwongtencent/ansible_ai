from pathlib import Path

from ansible_ai_fabric.agents.runner import AgentRunner
from ansible_ai_fabric.models import AgentSpec, GenerateRequest, GenerateResponse
from ansible_ai_fabric.providers.base import BaseProvider
from ansible_ai_fabric.runtime import build_runtime
from ansible_ai_fabric.workflows.runner import WorkflowRunner


class FinalJSONProvider(BaseProvider):
    kind = "fake_json"

    def generate(self, request: GenerateRequest) -> GenerateResponse:
        text = '{"action":"tool","tool_name":"fs.write","tool_input":{"path":"agent_output.txt","content":"done"},"thought":"write file"}'
        if any("Tool result for" in m.content for m in request.messages if m.role == "user"):
            text = '{"action":"final","final":"completed"}'
        return GenerateResponse(text=text, model="fake")


def test_agent_can_use_tool_and_finish(tmp_path: Path):
    runtime = build_runtime(project_root=tmp_path)
    runtime.provider_registry.register("fake_json", FinalJSONProvider)
    runner = AgentRunner(runtime, WorkflowRunner(runtime))

    spec = AgentSpec(
        name="test-agent",
        provider="fake_json",
        tools=["fs.write"],
        max_iterations=2,
    )
    result = runner.run_spec(spec, goal="write a file", context={})
    assert result["text"] == "completed"
    assert (tmp_path / "agent_output.txt").exists()
