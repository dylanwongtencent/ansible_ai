from __future__ import annotations

import os
import sys


def add_project_root(project_root: str | None) -> None:
    if not project_root:
        return
    candidates = [
        project_root,
        os.path.join(project_root, "src"),
    ]
    for candidate in candidates:
        if os.path.isdir(candidate) and candidate not in sys.path:
            sys.path.insert(0, candidate)
