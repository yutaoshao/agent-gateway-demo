import pytest

from agent_gateway_demo.skills import SkillNotFoundError, create_skill_registry


def test_skill_registry_lists_builtin_skills() -> None:
    registry = create_skill_registry()

    names = {skill["name"] for skill in registry.list_skills()}

    assert {"calculator", "datetime", "text_stats"} <= names


def test_calculator_skill_evaluates_arithmetic_expression() -> None:
    registry = create_skill_registry()

    response = registry.invoke("calculator", {"expression": "2 * (3 + 4)"})

    assert response["result"] == 14


def test_calculator_rejects_function_calls() -> None:
    registry = create_skill_registry()

    with pytest.raises(ValueError, match="unsupported expression"):
        registry.invoke("calculator", {"expression": "__import__('os').system('ls')"})


def test_text_stats_counts_words_and_characters() -> None:
    registry = create_skill_registry()

    response = registry.invoke("text_stats", {"text": "hello gateway"})

    assert response == {"characters": 13, "words": 2}


def test_unknown_skill_raises_explicit_error() -> None:
    registry = create_skill_registry()

    with pytest.raises(SkillNotFoundError):
        registry.invoke("missing", {})
