#!/usr/bin/python
from __future__ import annotations

import traceback

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.opsmate.ai.plugins.module_utils.bootstrap import add_project_root


DOCUMENTATION = r'''
---
module: ai_workflow
short_description: Run an ansible-ai-fabric workflow
description:
  - Execute a workflow file using the ansible-ai-fabric runtime.
options:
  workflow_path:
    type: str
    required: true
  inputs:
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
  state_dir:
    type: str
    required: false
  resume_run_id:
    type: str
    required: false
author:
  - OpenAI
'''

EXAMPLES = r'''
- name: Run hello workflow
  opsmate.ai.ai_workflow:
    workflow_path: examples/workflows/hello_echo.yml
    project_root: "{{ playbook_dir }}/../.."
    inputs:
      goal: ship a platform operator
'''

RETURN = r'''
run_id:
  type: str
  returned: always
status:
  type: str
  returned: always
'''

def main() -> None:
    module = AnsibleModule(
        argument_spec={
            "workflow_path": {"type": "str", "required": True},
            "inputs": {"type": "dict", "required": False, "default": {}},
            "provider": {"type": "str", "required": False, "default": None},
            "project_root": {"type": "str", "required": False, "default": "."},
            "state_dir": {"type": "str", "required": False, "default": None},
            "resume_run_id": {"type": "str", "required": False, "default": None},
        },
        supports_check_mode=True,
    )

    if module.check_mode:
        module.exit_json(changed=False)

    params = module.params
    add_project_root(params["project_root"])

    try:
        from ansible_ai_fabric.runtime import build_runtime
        from ansible_ai_fabric.workflows.runner import WorkflowRunner

        runtime = build_runtime(
            project_root=params["project_root"],
            state_dir=params["state_dir"],
        )
        runner = WorkflowRunner(runtime)
        result = runner.run_file(
            params["workflow_path"],
            inputs=params["inputs"],
            provider_override=params["provider"],
            resume_run_id=params["resume_run_id"],
        )
        module.exit_json(changed=True, **result)
    except Exception as exc:
        module.fail_json(msg=str(exc), exception=traceback.format_exc())


if __name__ == "__main__":
    main()
