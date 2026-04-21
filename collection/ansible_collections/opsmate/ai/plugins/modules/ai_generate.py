#!/usr/bin/python
from __future__ import annotations

import traceback

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.opsmate.ai.plugins.module_utils.bootstrap import add_project_root


DOCUMENTATION = r'''
---
module: ai_generate
short_description: Run a single AI generation request
description:
  - Call a configured provider directly without a full workflow.
options:
  provider:
    type: str
    required: false
    default: echo
  prompt:
    type: str
    required: true
  model:
    type: str
    required: false
  system_prompt:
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
- name: Generate text
  opsmate.ai.ai_generate:
    provider: echo
    prompt: Hello world
'''

RETURN = r'''
text:
  type: str
  returned: always
'''

def main() -> None:
    module = AnsibleModule(
        argument_spec={
            "provider": {"type": "str", "required": False, "default": "echo"},
            "prompt": {"type": "str", "required": True},
            "model": {"type": "str", "required": False, "default": None},
            "system_prompt": {"type": "str", "required": False, "default": None},
            "project_root": {"type": "str", "required": False, "default": "."},
        },
        supports_check_mode=True,
    )

    if module.check_mode:
        module.exit_json(changed=False)

    params = module.params
    add_project_root(params["project_root"])

    try:
        from ansible_ai_fabric.models import GenerateRequest, Message
        from ansible_ai_fabric.runtime import build_runtime

        runtime = build_runtime(project_root=params["project_root"])
        provider = runtime.provider_registry.create(params["provider"])
        result = provider.generate(
            GenerateRequest(
                messages=[Message(role="user", content=params["prompt"])],
                system=params["system_prompt"],
                model=params["model"],
            )
        )
        module.exit_json(changed=False, **result.model_dump())
    except Exception as exc:
        module.fail_json(msg=str(exc), exception=traceback.format_exc())


if __name__ == "__main__":
    main()
