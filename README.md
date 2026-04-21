# ansible-ai-fabric

An open framework for building **Ansible-based AI agents, operators, durable workflows, and orchestration pipelines**.

This project ships as:

- a **Python package** for providers, tools, durable workflow execution, agent loops, and APIs
- an **Ansible collection** for running the same workflows from playbooks and roles
- a set of **examples** for OpenAI, Ollama, Hugging Face/Transformers, LangChain, Composio, Docker, Kubernetes, notebooks, OAuth-backed APIs, OpenShift-style deployments, and OpenAI-compatible gateways

It is designed to be **local-first and vendor-optional**:
the core runtime works offline with the built-in `echo` provider, while external integrations are enabled through optional extras and environment variables.

## What is included

- Durable workflow engine with SQLite-backed run state and resume support
- Provider abstraction for:
  - `echo`
  - `openai`
  - `openai_compatible`
  - `vercel_ai_gateway`
  - `ollama`
  - `huggingface` / `transformers`
  - `langchain`
- Agent runtime with:
  - generic JSON tool loop
  - optional OpenAI Agents SDK engine
- Tool abstraction for:
  - `shell.run`
  - `http.request`
  - `python.call`
  - `fs.write`
  - `fs.read`
  - `oauth.token`
  - `workflow.run`
  - `docker.run`
  - `k8s.apply`
  - `k8s.job`
  - `notebook.run`
  - `composio.execute`
- FastAPI service for remote triggering
- Embedded Ansible collection: `opsmate.ai`
- Example Kubernetes and OpenShift manifests
- Tests for the offline core

## Honest scope

The framework itself is complete and runnable today.
Third-party integrations that depend on cloud credentials, model downloads, a Docker daemon, a Kubernetes cluster, or product-specific infrastructure still require those external systems to be present.

That means:

- the **core runtime, workflows, state store, CLI, API, Ansible modules, and tests work as shipped**
- **OpenAI, Ollama, Hugging Face, LangChain, Composio, Docker, Kubernetes, notebooks, LangSmith, and Langfuse** work when their packages, credentials, and runtimes are installed/configured

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Run the offline demo workflow:

```bash
ansible-ai-fabric workflow run examples/workflows/hello_echo.yml       --input goal="ship an ansible-native AI operator framework"       --input output_path="outputs/hello.md"
```

Run the API:

```bash
pip install -e .[api]
ansible-ai-fabric api --host 0.0.0.0 --port 8000
```

Run with OpenAI:

```bash
export OPENAI_API_KEY=...
pip install -e .[openai]
ansible-ai-fabric workflow run examples/workflows/openai_to_file.yml       --input topic="Ansible-based AI operators for platform teams"
```

Run with Ollama:

```bash
pip install -e .[ollama]
ollama serve
ansible-ai-fabric workflow run examples/workflows/ollama_summarize.yml       --input text="Turn playbooks into durable agentic workflows."
```

## Ansible usage

The embedded collection lives at `collection/ansible_collections/opsmate/ai`.

Use the local collection path:

```bash
export ANSIBLE_COLLECTIONS_PATH=./collection
ansible-playbook -i examples/inventory/localhost.ini examples/playbooks/run_hello.yml
```

Or use the included `ansible.cfg` in the repo root.

## Example integrations

- OpenAI Python SDK and OpenAI-compatible gateways
- OpenAI Agents SDK
- Ollama local models
- Hugging Face / Transformers
- LangChain factory bridge
- Langfuse and LangSmith around OpenAI clients
- Composio tool execution
- OAuth token acquisition for API workflows
- Jupyter notebook execution
- Docker-based AI containers
- Kubernetes/OpenShift jobs and manifests
- RHEL AI / OpenShift AI style deployment patterns through containers and K8s APIs

## Recommended extras

```bash
pip install -e .[api,openai,ollama,langchain,observability,docker,kubernetes,notebooks,composio]
```

## Project layout

```text
src/ansible_ai_fabric/           Python runtime
collection/ansible_collections/  Embedded Ansible collection
examples/                        Sample workflows, agents, playbooks, notebooks
deploy/                          Docker, Kubernetes, and OpenShift manifests
tests/                           Offline unit tests
docs/                            Architecture notes
```

## Build the Ansible collection tarball

```bash
cd collection/ansible_collections/opsmate/ai
ansible-galaxy collection build
```

## License

MIT
# ansible_ai
