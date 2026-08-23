"""Unit tests for AURA ToolRegistry."""

import pytest
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from aura.tools.registry import ToolRegistry, DuplicateToolError


class DummyArgs(BaseModel):
    query: str = Field(description="Search query")


class DummyTool(BaseTool):
    def __init__(self, name: str = "dummy_tool") -> None:
        super().__init__(
            name=name,
            description="Dummy tool for testing",
            args_model=DummyArgs,
            category=ToolCategory.READ,
            risk_policy=RiskPolicy.DIRECT_SAFE,
        )

    def execute(self, args: DummyArgs, action_id: str) -> ToolResult:
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"Queried: {args.query}",
        )


def test_registry_registration_and_lookup():
    registry = ToolRegistry()
    tool = DummyTool()
    registry.register(tool)

    assert registry.get("dummy_tool") is tool
    assert registry.get("non_existent") is None
    assert len(registry.list_tools()) == 1


def test_duplicate_tool_rejection():
    registry = ToolRegistry()
    registry.register(DummyTool())
    with pytest.raises(DuplicateToolError):
        registry.register(DummyTool())


def test_get_function_declarations():
    registry = ToolRegistry()
    registry.register(DummyTool())
    decls = registry.get_function_declarations()

    assert len(decls) == 1
    assert decls[0].name == "dummy_tool"
    assert decls[0].description == "Dummy tool for testing"
    assert decls[0].parameters is not None


def test_validate_call_success():
    registry = ToolRegistry()
    registry.register(DummyTool())

    tool, args, err = registry.validate_call("dummy_tool", {"query": "hello world"})
    assert tool is not None
    assert isinstance(args, DummyArgs)
    assert args.query == "hello world"
    assert err is None


def test_validate_call_unknown_tool():
    registry = ToolRegistry()
    tool, args, err = registry.validate_call("unknown_tool", {})
    assert tool is None
    assert args is None
    assert "not registered" in err


def test_validate_call_invalid_arguments():
    registry = ToolRegistry()
    registry.register(DummyTool())

    tool, args, err = registry.validate_call("dummy_tool", {"invalid_key": 123})
    assert tool is not None
    assert args is None
    assert "Invalid arguments" in err
