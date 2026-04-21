# Architecture

`ansible-ai-fabric` is split into four layers.

## 1. Provider layer

Providers turn prompts/messages into model outputs.

Built-ins:

- `echo`
- `openai`
- `openai_compatible`
- `vercel_ai_gateway`
- `ollama`
- `huggingface`
- `transformers`
- `langchain`

## 2. Tool layer

Tools perform side effects and non-LLM work:

- shell
- HTTP
- Python callables
- file IO
- OAuth token exchange
- nested workflows
- Docker
- Kubernetes
- notebooks
- Composio

## 3. Workflow layer

Workflows are YAML specs with durable state in SQLite.

Features:

- sequential execution
- conditional steps
- looped steps
- retries
- continue-on-error
- resume from stored run id

## 4. Agent layer

The default agent engine is model-agnostic and uses a strict JSON action protocol.
It can call any registered tool.
An optional OpenAI Agents SDK bridge is included for teams that want to plug into the upstream agent runtime.

## Ansible integration

The embedded collection adds:

- `opsmate.ai.ai_generate`
- `opsmate.ai.ai_workflow`
- `opsmate.ai.ai_agent`
- roles for runtime install and workflow execution

## OpenShift / RHEL AI positioning

OpenShift AI and RHEL AI patterns are handled here through:

- containerized runtime deployment
- Kubernetes/OpenShift manifests
- OpenAI-compatible provider endpoints
- notebook execution
- job execution for model or data workloads
