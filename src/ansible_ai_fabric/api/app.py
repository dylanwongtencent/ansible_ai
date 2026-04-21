from __future__ import annotations

import os
from typing import Any

from pydantic import BaseModel, Field

from ..agents.runner import AgentRunner
from ..runtime import build_runtime
from ..workflows.runner import WorkflowRunner


class RunWorkflowRequest(BaseModel):
    workflow_path: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    provider: str | None = None
    resume_run_id: str | None = None


class RunAgentRequest(BaseModel):
    agent_path: str
    goal: str
    context: dict[str, Any] = Field(default_factory=dict)
    provider: str | None = None


def create_app():
    try:
        from fastapi import FastAPI, HTTPException  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "API support requires the 'api' extra. Install with: pip install -e .[api]"
        ) from exc

    runtime = build_runtime(project_root=os.getenv("AIF_PROJECT_ROOT") or os.getcwd())
    app = FastAPI(title="ansible-ai-fabric", version="0.1.0")

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/api/v1/runs")
    def list_runs(limit: int = 50):
        return {"items": runtime.state_store.list_runs(limit=limit)}

    @app.get("/api/v1/runs/{run_id}")
    def get_run(run_id: str):
        result = runtime.state_store.get_run(run_id)
        if not result:
            raise HTTPException(status_code=404, detail="run not found")
        return result

    @app.post("/api/v1/workflows/run")
    def run_workflow(request: RunWorkflowRequest):
        runner = WorkflowRunner(runtime)
        try:
            return runner.run_file(
                request.workflow_path,
                inputs=request.inputs,
                provider_override=request.provider,
                resume_run_id=request.resume_run_id,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v1/agents/run")
    def run_agent(request: RunAgentRequest):
        runner = AgentRunner(runtime)
        try:
            return runner.run_file(
                request.agent_path,
                goal=request.goal,
                context=request.context,
                provider_override=request.provider,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app
