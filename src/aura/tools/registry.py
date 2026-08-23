"""Authoritative central registry for all validated AURA tools."""

import threading
from typing import Optional, Type
from pydantic import BaseModel, ValidationError
from google.genai import types

from aura.tools.base import BaseTool


class DuplicateToolError(Exception):
    """Raised when attempting to register a tool with an existing name."""

    pass


class ToolRegistry:
    """Thread-safe registry managing tool registrations, lookups, and schema generation."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}
        self._lock = threading.RLock()

    def register(self, tool: BaseTool) -> None:
        """Register a new tool. Raises DuplicateToolError if name is already registered."""
        with self._lock:
            if tool.name in self._tools:
                raise DuplicateToolError(f"Tool with name '{tool.name}' is already registered.")
            self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        """Look up a tool by exact name."""
        with self._lock:
            return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        """Return a list of all currently registered tools."""
        with self._lock:
            return list(self._tools.values())

    def get_function_declarations(self) -> list[types.FunctionDeclaration]:
        """Generate official Gemini FunctionDeclaration list for all registered tools."""
        with self._lock:
            return [tool.to_function_declaration() for tool in self._tools.values()]

    def validate_call(
        self, name: str, raw_args: dict
    ) -> tuple[Optional[BaseTool], Optional[BaseModel], Optional[str]]:
        """Validate an incoming tool call against the registry and Pydantic args model.

        Returns:
            (tool, validated_args, error_message)
            If tool not found: (None, None, "Unknown tool 'name'")
            If validation fails: (tool, None, "Validation error details")
            If valid: (tool, validated_args_instance, None)
        """
        with self._lock:
            tool = self._tools.get(name)

        if tool is None:
            return None, None, f"Tool '{name}' is not registered in AURA."

        try:
            # Handle empty dict or None
            args_input = raw_args or {}
            validated_args = tool.args_model.model_validate(args_input)
            return tool, validated_args, None
        except ValidationError as ve:
            return tool, None, f"Invalid arguments for tool '{name}': {ve.errors()}"
        except Exception as e:
            return tool, None, f"Argument validation error for tool '{name}': {e}"
