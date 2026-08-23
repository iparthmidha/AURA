"""Built-in deterministic arithmetic calculation tool."""

from typing import Literal
from pydantic import BaseModel, Field

from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult


class CalculateArgs(BaseModel):
    """Arguments for arithmetic calculation."""

    operation: Literal["add", "subtract", "multiply", "divide"] = Field(
        description="Arithmetic operation to perform: 'add', 'subtract', 'multiply', or 'divide'"
    )
    a: float = Field(description="First operand number")
    b: float = Field(description="Second operand number")


class CalculateTool(BaseTool):
    """Safe local arithmetic calculation tool using explicit operations without eval/exec."""

    def __init__(self) -> None:
        super().__init__(
            name="calculate",
            description="Perform basic arithmetic calculations (add, subtract, multiply, divide) safely.",
            args_model=CalculateArgs,
            category=ToolCategory.LOCAL_COMPUTE,
            risk_policy=RiskPolicy.DIRECT_SAFE,
            requires_unlocked=False,
        )

    def execute(self, args: CalculateArgs, action_id: str) -> ToolResult:
        """Execute calculation using deterministic Python arithmetic."""
        op = args.operation.lower()
        if op == "add":
            res = args.a + args.b
        elif op == "subtract":
            res = args.a - args.b
        elif op == "multiply":
            res = args.a * args.b
        elif op == "divide":
            if args.b == 0:
                return ToolResult(
                    action_id=action_id,
                    tool_name=self.name,
                    success=False,
                    verified=False,
                    user_message="Division by zero is undefined.",
                    error_code="DIVISION_BY_ZERO",
                    error_message="Cannot divide by zero.",
                )
            res = args.a / args.b
        else:
            return ToolResult(
                action_id=action_id,
                tool_name=self.name,
                success=False,
                verified=False,
                user_message=f"Unsupported operation '{args.operation}'.",
                error_code="INVALID_OPERATION",
                error_message=f"Operation '{args.operation}' is not supported.",
            )

        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message=f"The result of {args.operation} on {args.a} and {args.b} is {res}.",
            payload={"result": res, "operation": op, "a": args.a, "b": args.b},
        )
