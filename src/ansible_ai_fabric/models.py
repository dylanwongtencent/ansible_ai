from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Message(BaseModel):
    role: str
    content: str


class GenerateRequest(BaseModel):
    messages: list[Message]
    system: str | None = None
    model: str | None = None
    temperature: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GenerateResponse(BaseModel):
    text: str
    raw: Any = None
    usage: dict[str, Any] = Field(default_factory=dict)
    model: str | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class StepSpec(BaseModel):
    id: str
    uses: str
    with_: dict[str, Any] = Field(default_factory=dict, alias="with")
    when: Any = True
    loop: Any = None
    item_as: str = "item"
    provider: str | None = None
    retries: int = 0
    retry_delay: float = 0.0
    continue_on_error: bool = False
    timeout: int | None = None

    model_config = ConfigDict(populate_by_name=True, extra="allow")


class WorkflowSpec(BaseModel):
    name: str
    description: str | None = None
    provider: str = "echo"
    defaults: dict[str, Any] = Field(default_factory=dict)
    env: dict[str, Any] = Field(default_factory=dict)
    steps: list[StepSpec]

    model_config = ConfigDict(extra="allow")


class AgentSpec(BaseModel):
    name: str
    description: str | None = None
    engine: str = "json"
    provider: str = "openai"
    model: str | None = None
    system_prompt: str = (
        "You are an automation operator. Solve the user's task safely and efficiently. "
        "Use tools when needed. Respond ONLY with valid JSON."
    )
    tools: list[str] = Field(default_factory=list)
    max_iterations: int = 8
    temperature: float | None = None
    tool_result_char_limit: int = 8000

    model_config = ConfigDict(extra="allow")
