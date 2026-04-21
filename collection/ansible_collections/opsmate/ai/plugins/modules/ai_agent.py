#!/usr/bin/python
from __future__ import annotations

import traceback

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.opsmate.ai.plugins.module_utils.bootstrap import add_project_root


DOCUMENTATION = r'''
---
module: ai_agent
short_description: Run an ansible-ai-fabric agent definition
description:
  - Execute an agent YAML file.
options:
  agent_path:
    type: str
    required: true
  goal:
    type: str
    required: true
  context:
    type: dict
    required: false
    default: {}
  provider:
    type: str
    required: false
  project_root:
    type: str
    required: false
    default: "."
author:
  - OpenAI
'''

EXAMPLES = r'''
- name: Run an agent
  opsmate.ai.ai_agent:
    agent_path: examples/agents/openai_json_operator.yml
    goal: Create a markdown file with a release note
    context:
      output_path: outputs/release.md
'''

RETURN = r'''
text:
  type: str
  returned: always
'''

def main() -> None:
    module = AnsibleModule(
        argument_spec={
            "agent_path": {"type": "str", "required": True},
            "goal": {"type": "str", "required": True},
            "context": {"type": "dict", "required": False, "default": {}},
            "provider": {"type": "str", "required": False, "default": None},
            "project_root": {"type": "str", "required": False, "default": "."},
        },
        supports_check_mode=True,
    )

    if module.check_mode:
        module.exit_json(changed=False)

    params = module.params
    add_project_root(params["project_root"])

    try:
        from ansible_ai_fabric.agents.runner import AgentRunner
        from ansible_ai_fabric.runtime import build_runtime
        from ansible_ai_fabric.workflows.runner import WorkflowRunner

        runtime = build_runtime(project_root=params["project_root"])
        result = AgentRunner(runtime, WorkflowRunner(runtime)).run_file(
            params["agent_path"],
            goal=params["goal"],
            context=params["context"],
            provider_override=params["provider"],
        )
        module.exit_json(changed=True, **result)
    except Exception as exc:
        module.fail_json(msg=str(exc), exception=traceback.format_exc())


if __name__ == "__main__":
    main()
