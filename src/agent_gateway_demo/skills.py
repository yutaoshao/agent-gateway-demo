"""Small skill registry used to demonstrate Agent Skills scheduling."""

from __future__ import annotations

import ast
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from operator import add, floordiv, mod, mul, pow, sub, truediv
from typing import Any


class SkillNotFoundError(KeyError):
    """Raised when a skill name is not registered."""


SkillCallable = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    invoke: SkillCallable


class SkillRegistry:
    """In-memory registry for deterministic built-in skills."""

    def __init__(self, skills: list[Skill]) -> None:
        self._skills = {skill.name: skill for skill in skills}

    def list_skills(self) -> list[dict[str, str]]:
        return [
            {"name": skill.name, "description": skill.description}
            for skill in self._skills.values()
        ]

    def invoke(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        skill = self._skills.get(name)
        if skill is None:
            raise SkillNotFoundError(name)
        return skill.invoke(payload)


def create_skill_registry() -> SkillRegistry:
    """Create the demo skill registry."""
    return SkillRegistry(
        [
            Skill(
                name="calculator",
                description="Evaluate a basic arithmetic expression.",
                invoke=calculator_skill,
            ),
            Skill(
                name="datetime",
                description="Return the current UTC timestamp.",
                invoke=datetime_skill,
            ),
            Skill(
                name="text_stats",
                description="Count words and characters in text.",
                invoke=text_stats_skill,
            ),
        ],
    )


def calculator_skill(payload: dict[str, Any]) -> dict[str, Any]:
    expression = payload.get("expression")
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("expression must be a non-empty string")
    return {"result": _evaluate_expression(expression)}


def datetime_skill(payload: dict[str, Any]) -> dict[str, Any]:
    return {"utc": datetime.now(UTC).isoformat()}


def text_stats_skill(payload: dict[str, Any]) -> dict[str, Any]:
    text = payload.get("text")
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return {"characters": len(text), "words": len(text.split())}


def _evaluate_expression(expression: str) -> int | float:
    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("unsupported expression") from exc
    return _eval_node(parsed.body)


def _eval_node(node: ast.AST) -> int | float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return node.value
    if isinstance(node, ast.BinOp):
        operation = _BINARY_OPERATIONS.get(type(node.op))
        if operation is None:
            raise ValueError("unsupported expression")
        return operation(_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval_node(node.operand)
    raise ValueError("unsupported expression")


_BINARY_OPERATIONS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: add,
    ast.Sub: sub,
    ast.Mult: mul,
    ast.Div: truediv,
    ast.FloorDiv: floordiv,
    ast.Mod: mod,
    ast.Pow: pow,
}
