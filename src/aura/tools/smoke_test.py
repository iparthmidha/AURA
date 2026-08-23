"""Developer smoke test and diagnostic CLI for AURA Stage 5 Tool Framework."""

import asyncio
import sys
from aura.tools import create_default_tool_registry, ToolRegistry
from aura.security.permission import PermissionEngine
from aura.security.confirmation import ConfirmationEngine
from aura.tools.coordinator import ToolCoordinator
from aura.tools.audit import InMemoryAuditSink
from aura.tools.base import BaseTool, ToolCategory, RiskPolicy, ToolResult
from pydantic import BaseModel, Field


class FlakyArgs(BaseModel):
    should_fail_verification: bool = Field(default=False)


class FlakyTool(BaseTool):
    """Test tool for verifying action verifier failure handling."""

    def __init__(self) -> None:
        super().__init__(
            name="flaky_test_tool",
            description="Tool to simulate verifier failures",
            args_model=FlakyArgs,
            category=ToolCategory.MODIFY,
            risk_policy=RiskPolicy.DIRECT_SAFE,
        )

    def execute(self, args: FlakyArgs, action_id: str) -> ToolResult:
        return ToolResult(
            action_id=action_id,
            tool_name=self.name,
            success=True,
            verified=True,
            user_message="Executed successfully in memory.",
        )

    def verify(self, args: FlakyArgs, result: ToolResult) -> bool:
        if args.should_fail_verification:
            return False
        return True


async def run_smoke_test() -> bool:
    """Run all Stage 5 tool framework validation checks."""
    print("=" * 60)
    print("AURA STAGE 5 TOOL FRAMEWORK SMOKE TEST")
    print("=" * 60)

    # 1. Registry & Tool Generation
    registry = create_default_tool_registry()
    tools = registry.list_tools()
    print(f"\n[1] Registered tools ({len(tools)}): {[t.name for t in tools]}")
    decls = registry.get_function_declarations()
    print(f"    Generated {len(decls)} Gemini FunctionDeclaration(s).")
    assert len(tools) >= 3, "Expected at least 3 default tools registered"

    # 2. Permission Engine & Audit Sink Setup
    perm_engine = PermissionEngine()
    conf_engine = ConfirmationEngine()
    audit_sink = InMemoryAuditSink()
    coordinator = ToolCoordinator(
        registry=registry,
        permission_engine=perm_engine,
        confirmation_engine=conf_engine,
        audit_sink=audit_sink,
    )

    # 3. Direct Safe Execution (get_aura_status)
    print("\n[2] Testing Direct Safe Tool: 'get_aura_status'...")
    res_status = await coordinator.execute_call_async("call_001", "get_aura_status", {})
    print(f"    Result: success={res_status.success}, verified={res_status.verified}")
    print(f"    Message: {res_status.user_message}")
    assert res_status.success and res_status.verified, "Status check failed"

    # 4. Direct Safe Execution (calculate)
    print("\n[3] Testing Direct Safe Tool: 'calculate' (25 * 4)...")
    res_calc = await coordinator.execute_call_async(
        "call_002", "calculate", {"operation": "multiply", "a": 25.0, "b": 4.0}
    )
    print(f"    Result: success={res_calc.success}, verified={res_calc.verified}")
    print(f"    Message: {res_calc.user_message}")
    print(f"    Payload: {res_calc.payload}")
    assert res_calc.success and res_calc.payload.get("result") == 100.0, "Calc multiplication failed"

    # 5. Argument Validation Error (calculate invalid operation)
    print("\n[4] Testing Validation Failure on 'calculate' (invalid operation)...")
    res_invalid = await coordinator.execute_call_async(
        "call_003", "calculate", {"operation": "exponentiate", "a": 2.0, "b": 3.0}
    )
    print(f"    Result: success={res_invalid.success}, error_code={res_invalid.error_code}")
    print(f"    Message: {res_invalid.user_message}")
    assert not res_invalid.success and res_invalid.error_code == "VALIDATION_FAILED"

    # 6. Physical Confirmation Flow: Approval
    print("\n[5] Testing Physical Confirmation Approval: 'confirmation_demo'...")
    demo_task = asyncio.create_task(
        coordinator.execute_call_async(
            "call_004", "confirmation_demo", {"message": "Test Deploy Action"}
        )
    )
    # Wait for pending confirmation to register
    await asyncio.sleep(0.05)
    assert conf_engine.has_pending, "Expected pending confirmation"
    pending = conf_engine.current_pending
    print(f"    Pending Confirmation: ID={pending.action_id}, Summary='{pending.summary}'")
    print("    Simulating physical user click on [Confirm]...")
    conf_engine.resolve(pending.action_id, approved=True)
    res_demo = await demo_task
    print(f"    Result: success={res_demo.success}, verified={res_demo.verified}")
    print(f"    Message: {res_demo.user_message}")
    assert res_demo.success and res_demo.verified

    # 7. Physical Confirmation Flow: Rejection
    print("\n[6] Testing Physical Confirmation Rejection: 'confirmation_demo'...")
    demo_reject_task = asyncio.create_task(
        coordinator.execute_call_async(
            "call_005", "confirmation_demo", {"message": "Dangerous Request"}
        )
    )
    await asyncio.sleep(0.05)
    pending_reject = conf_engine.current_pending
    print(f"    Pending Confirmation: ID={pending_reject.action_id}")
    print("    Simulating physical user click on [Cancel]...")
    conf_engine.resolve(pending_reject.action_id, approved=False)
    res_reject = await demo_reject_task
    print(f"    Result: success={res_reject.success}, error_code={res_reject.error_code}")
    assert not res_reject.success and res_reject.error_code == "CONFIRMATION_REJECTED"

    # 8. Verifier Failure Test
    print("\n[7] Testing Outcome Verifier Failure...")
    registry.register(FlakyTool())
    res_flaky = await coordinator.execute_call_async(
        "call_006", "flaky_test_tool", {"should_fail_verification": True}
    )
    print(f"    Result: success={res_flaky.success}, verified={res_flaky.verified}")
    assert res_flaky.success and not res_flaky.verified, "Verifier failure detection failed"

    # 9. Emergency Stop Test
    print("\n[8] Testing Emergency Stop during pending confirmation...")
    demo_stop_task = asyncio.create_task(
        coordinator.execute_call_async(
            "call_007", "confirmation_demo", {"message": "Action during STOP"}
        )
    )
    await asyncio.sleep(0.05)
    print("    Triggering coordinator.cancel_active('Emergency Stop')...")
    coordinator.cancel_active("Emergency Stop")
    res_stop = await demo_stop_task
    print(f"    Result: success={res_stop.success}, error_code={res_stop.error_code}")
    assert not res_stop.success and res_stop.error_code == "CONFIRMATION_REJECTED"

    # 10. Audit Log Inspection
    events = audit_sink.get_events()
    print(f"\n[9] Audit Log Verified ({len(events)} events recorded):")
    for ev in events:
        print(f"    - [{ev.timestamp}] Tool: {ev.tool_name}, Cat: {ev.category.value}, Success: {ev.execution_success}, Verified: {ev.verified_success}")
    assert len(events) >= 6, "Audit trail incomplete"

    print("\n" + "=" * 60)
    print("STAGE 5 FRAMEWORK SMOKE TEST: ALL TESTS PASSED (100%)")
    print("=" * 60)
    return True


def main() -> None:
    """CLI entrypoint."""
    success = asyncio.run(run_smoke_test())
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
