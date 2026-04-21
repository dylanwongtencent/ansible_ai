from __future__ import annotations

import ast
import json
import re
from typing import Any

from jinja2 import Environment, StrictUndefined

from .utils import jsonable


class DotAccessor:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = {key: wrap_context(value) for key, value in data.items()}

    def __getattr__(self, name: str) -> Any:
        try:
            return self._data[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __repr__(self) -> str:
        return repr(self._data)


def wrap_context(value: Any) -> Any:
    if isinstance(value, dict):
        return DotAccessor(value)
    if isinstance(value, list):
        return [wrap_context(item) for item in value]
    return value


_env = Environment(undefined=StrictUndefined, autoescape=False)
_env.filters["tojson"] = lambda value: json.dumps(jsonable(value), ensure_ascii=False)

_PURE_EXPR_RE = re.compile(r"^\s*{{.*}}\s*$", re.DOTALL)


def render_text(template: str, context: dict[str, Any]) -> str:
    wrapped = {key: wrap_context(value) for key, value in context.items()}
    return _env.from_string(template).render(**wrapped)


def render_value(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, str):
        if "{{" in value or "{%" in value:
            rendered = render_text(value, context)
            if _PURE_EXPR_RE.match(value):
                try:
                    return ast.literal_eval(rendered)
                except Exception:
                    return rendered
            return rendered
        return value
    if isinstance(value, list):
        return [render_value(item, context) for item in value]
    if isinstance(value, dict):
        return {key: render_value(item, context) for key, item in value.items()}
    return value


def truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"", "0", "false", "no", "none", "null"}:
            return False
        if lowered in {"1", "true", "yes"}:
            return True
    return bool(value)
