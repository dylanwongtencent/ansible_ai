from __future__ import annotations

import copy
import time
import uuid
from pathlib import Path
from typing import Any

import yaml

from ..exceptions import ConfigurationError, WorkflowExecutionError
from ..models import GenerateRequest, GenerateResponse, Message, StepSpec, WorkflowSpec
from ..templating import render_value, truthy
from ..tools.base import ToolExecutionContext
from ..utils import jsonable, utcnow_iso


class WorkflowRunner:
    def __init__(self, runtime) -> None:
        self.runtime = runtime

    def _resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        candidate = self.runtime.project_root / path
        if candidate.exists():
            return candidate
        return path.resolve()

    def load_workflow(self, workflow_path: str | Path) -> tuple[WorkflowSpec, Path]:
        path = self._resolve_path(workflow_path)
        if not path.exists():
            raise ConfigurationError(f"Workflow file not found: {path}")
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        spec = WorkflowSpec.model_validate(data)
        return spec, path

    def run_file(
        self,
        workflow_path: str | Path,
        inputs: dict[str, Any] | None = None,
        provider_override: str | None = None,
        resume_run_id: str | None = None,
    ) -> dict[str, Any]:
        spec, resolved_workflow_path = self.load_workflow(workflow_path)

        if resume_run_id:
            existing = self.runtime.state_store.get_run(resume_run_id)
            if not existing:
                raise WorkflowExecutionError(f"Run id not found: {resume_run_id}")
            run_id = resume_run_id
            context = existing["context"]
            current_step = int(existing.get("current_step", 0))
        else:
            run_id = uuid.uuid4().hex
            current_step = 0
            context = {
                "run_id": run_id,
                "workflow": {
                    "name": spec.name,
                    "description": spec.description,
                    "defaults": spec.defaults,
                },
                "inputs": inputs or {},
                "steps": {},
                "artifacts": [],
            }
            self.runtime.state_store.create_run(
                run_id=run_id,
                workflow_name=spec.name,
                workflow_path=str(resolved_workflow_path),
                context=context,
            )

        default_provider = provider_override or spec.provider or self.runtime.settings.default_provider

        for index in range(current_step, len(spec.steps)):
            step = spec.steps[index]
            started_at = utcnow_iso()
            step_status = "succeeded"
            output: Any = None
            error_message: str | None = None

            try:
                should_run = truthy(render_value(step.when, context))
                if not should_run:
                    output = None
                    step_status = "skipped"
                else:
                    output = self._execute_step_with_retries(
                        spec=spec,
                        step=step,
                        context=context,
                        default_provider=default_provider,
                        run_id=run_id,
                    )
            except Exception as exc:
                step_status = "failed"
                error_message = str(exc)
                if step.continue_on_error:
                    output = {"error": str(exc), "type": exc.__class__.__name__}
                else:
                    context["steps"][step.id] = {
                        "status": step_status,
                        "output": output,
                        "error": error_message,
                    }
                    finished_at = utcnow_iso()
                    self.runtime.state_store.record_step(
                        run_id,
                        step_index=index,
                        step_id=step.id,
                        status=step_status,
                        started_at=started_at,
                        finished_at=finished_at,
                        output=output,
                        error=error_message,
                    )
                    self.runtime.state_store.update_run(
                        run_id,
                        status="failed",
                        current_step=index,
                        context=context,
                        error=error_message,
                        finished=False,
                    )
                    raise WorkflowExecutionError(
                        f"Workflow '{spec.name}' failed at step '{step.id}': {exc}"
                    ) from exc

            context["steps"][step.id] = {
                "status": step_status,
                "output": jsonable(output),
                "error": error_message,
            }

            finished_at = utcnow_iso()
            self.runtime.state_store.record_step(
                run_id,
                step_index=index,
                step_id=step.id,
                status=step_status,
                started_at=started_at,
                finished_at=finished_at,
                output=output,
                error=error_message,
            )
            self.runtime.state_store.update_run(
                run_id,
                status="running",
                current_step=index + 1,
                context=context,
                error=error_message if step_status == "failed" else None,
                finished=False,
            )

        self.runtime.state_store.update_run(
            run_id,
            status="succeeded",
            current_step=len(spec.steps),
            context=context,
            error=None,
            finished=True,
        )
        result = self.runtime.state_store.get_run(run_id)
        assert result is not None
        return result

    def _execute_step_with_retries(
        self,
        *,
        spec: WorkflowSpec,
        step: StepSpec,
        context: dict[str, Any],
        default_provider: str,
        run_id: str,
    ) -> Any:
        attempts = int(step.retries) + 1
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                return self._execute_step(
                    spec=spec,
                    step=step,
                    context=context,
                    default_provider=default_provider,
                    run_id=run_id,
                )
            except Exception as exc:
                last_error = exc
                if attempt >= attempts - 1:
                    break
                if step.retry_delay:
                    time.sleep(float(step.retry_delay))
        assert last_error is not None
        raise last_error

    def _execute_step(
        self,
        *,
        spec: WorkflowSpec,
        step: StepSpec,
        context: dict[str, Any],
        default_provider: str,
        run_id: str,
    ) -> Any:
        if step.loop is not None:
            loop_items = render_value(step.loop, context)
            if loop_items is None:
                return []
            if not isinstance(loop_items, list):
                raise WorkflowExecutionError(f"Step '{step.id}' loop must render to a list.")
            results = []
            for loop_index, item in enumerate(loop_items):
                loop_context = copy.copy(context)
                loop_context["item"] = item
                loop_context[step.item_as] = item
                loop_context["loop"] = {
                    "index": loop_index,
                    "first": loop_index == 0,
                    "last": loop_index == len(loop_items) - 1,
                    "length": len(loop_items),
                }
                results.append(
                    self._execute_single(
                        spec=spec,
                        step=step,
                        context=loop_context,
                        default_provider=default_provider,
                        run_id=run_id,
                    )
                )
            return results
        return self._execute_single(
            spec=spec,
            step=step,
            context=context,
            default_provider=default_provider,
            run_id=run_id,
        )

    def _execute_single(
        self,
        *,
        spec: WorkflowSpec,
        step: StepSpec,
        context: dict[str, Any],
        default_provider: str,
        run_id: str,
    ) -> Any:
        rendered_args = render_value(step.with_, context)
        if step.timeout is not None and "timeout" not in rendered_args:
            rendered_args["timeout"] = step.timeout

        for middleware in self.runtime.middlewares:
            middleware.before_step(run_id, step.id, step.uses, rendered_args)

        try:
            if step.uses == "ai.generate":
                output = self._run_ai_step(
                    rendered_args=rendered_args,
                    default_provider=step.provider or default_provider,
                )
            elif step.uses == "agent.run":
                from ..agents.runner import AgentRunner
                output = AgentRunner(self.runtime, self).run_from_step(
                    rendered_args=rendered_args,
                    default_provider=step.provider or default_provider,
                    base_context=context,
                )
            else:
                tool = self.runtime.tool_registry.get(step.uses)
                tool_context = ToolExecutionContext(
                    runtime=self.runtime,
                    workflow_runner=self,
                    run_id=run_id,
                    step_id=step.id,
                    context=context,
                    project_root=self.runtime.project_root,
                )
                output = tool.run(rendered_args, tool_context)
        except Exception as exc:
            for middleware in self.runtime.middlewares:
                middleware.on_error(run_id, step.id, step.uses, exc)
            raise
        else:
            for middleware in self.runtime.middlewares:
                middleware.after_step(run_id, step.id, step.uses, output)
            return output

    def _run_ai_step(self, *, rendered_args: dict[str, Any], default_provider: str) -> dict[str, Any]:
        provider_name = rendered_args.pop("provider", None) or default_provider
        provider_config = rendered_args.pop("provider_config", None) or {}
        provider = self.runtime.provider_registry.create(provider_name, provider_config)

        system_prompt = rendered_args.get("system_prompt")
        model = rendered_args.get("model")
        temperature = rendered_args.get("temperature")
        metadata = rendered_args.get("metadata") or {}

        messages = self._build_messages(rendered_args)
        response: GenerateResponse = provider.generate(
            GenerateRequest(
                messages=messages,
                system=system_prompt,
                model=model,
                temperature=temperature,
                metadata=metadata,
            )
        )
        payload = {
            "text": response.text,
            "model": response.model,
            "usage": response.usage,
            "tool_calls": response.tool_calls,
        }
        if rendered_args.get("include_raw"):
            payload["raw"] = response.raw
        return payload

    def _build_messages(self, rendered_args: dict[str, Any]) -> list[Message]:
        if "messages" in rendered_args:
            raw_messages = rendered_args["messages"]
            if not isinstance(raw_messages, list):
                raise WorkflowExecutionError("'messages' must be a list.")
            messages: list[Message] = []
            for item in raw_messages:
                if isinstance(item, Message):
                    messages.append(item)
                elif isinstance(item, dict):
                    messages.append(Message(**item))
                else:
                    messages.append(Message(role="user", content=str(item)))
            return messages

        prompt = rendered_args.get("prompt") or rendered_args.get("input")
        if prompt is None:
            raise WorkflowExecutionError("ai.generate requires either 'prompt' or 'messages'.")
        return [Message(role="user", content=str(prompt))]
