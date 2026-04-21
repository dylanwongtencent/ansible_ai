from __future__ import annotations

import re
from pathlib import Path


def slugify(text: str) -> dict:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return {"slug": slug}


def write_markdown(title: str, body: str, path: str) -> dict:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    content = f"# {title}\n\n{body}\n"
    target.write_text(content, encoding="utf-8")
    return {"path": str(target), "bytes": len(content.encode("utf-8"))}
