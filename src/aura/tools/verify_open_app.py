"""Direct developer verification of open_application and close_application via ToolCoordinator."""

import asyncio
import sys
from aura.tools import create_default_tool_registry
from aura.security.permission import PermissionEngine
from aura.security.confirmation import ConfirmationEngine
from aura.tools.coordinator import ToolCoordinator
from aura.tools.audit import InMemoryAuditSink


async def run_open_app_verification() -> bool:
    print("=" * 60)
    print("AURA STAGE 6: DIRECT OPEN_APPLICATION TOOL VERIFICATION")
    print("=" * 60)

    registry = create_default_tool_registry()
    perm_engine = PermissionEngine()
    conf_engine = ConfirmationEngine()
    audit_sink = InMemoryAuditSink()

    coordinator = ToolCoordinator(
        registry=registry,
        permission_engine=perm_engine,
        confirmation_engine=conf_engine,
        audit_sink=audit_sink,
    )

    # 1. Verify Notepad Launch through ToolCoordinator
    print("\n[1] Testing open_application(app_name='Notepad')...")
    res_notepad = await coordinator.execute_call_async(
        call_id="call-notepad-1",
        tool_name="open_application",
        raw_args={"app_name": "Notepad"},
    )
    print(f"    Success: {res_notepad.success}")
    print(f"    Verified: {res_notepad.verified}")
    print(f"    Message: {res_notepad.user_message}")
    print(f"    Payload: {res_notepad.payload}")
    assert res_notepad.success is True, "Expected Notepad launch to succeed"

    # 2. Verify Google Chrome Launch through ToolCoordinator
    print("\n[2] Testing open_application(app_name='Chrome')...")
    res_chrome = await coordinator.execute_call_async(
        call_id="call-chrome-1",
        tool_name="open_application",
        raw_args={"app_name": "Chrome"},
    )
    print(f"    Success: {res_chrome.success}")
    print(f"    Verified: {res_chrome.verified}")
    print(f"    Message: {res_chrome.user_message}")
    print(f"    Payload: {res_chrome.payload}")
    assert res_chrome.success is True, "Expected Chrome launch to succeed"

    # 3. Verify Rejection of Arbitrary Executable Path
    print("\n[3] Testing open_application with arbitrary path 'C:\\Windows\\System32\\cmd.exe' (MUST FAIL)...")
    res_arbitrary = await coordinator.execute_call_async(
        call_id="call-arbitrary-1",
        tool_name="open_application",
        raw_args={"app_name": "C:\\Windows\\System32\\cmd.exe"},
    )
    print(f"    Success: {res_arbitrary.success}")
    print(f"    Error: {res_arbitrary.error_message}")
    assert res_arbitrary.success is False, "Expected arbitrary path to be rejected"

    # 4. Verify Graceful Close of Notepad with Confirmation Approval
    print("\n[4] Testing close_application(app_name='Notepad') with confirmation approval...")
    close_task = asyncio.create_task(
        coordinator.execute_call_async(
            call_id="call-close-1",
            tool_name="close_application",
            raw_args={"app_name": "Notepad"},
        )
    )

    # Wait for pending confirmation to appear
    await asyncio.sleep(0.2)
    assert conf_engine.has_pending, "Expected pending confirmation for close_application"
    pending = conf_engine.current_pending
    print(f"    Confirmation required for: {pending.summary}")

    # User clicks Approve on screen
    conf_engine.resolve(pending.action_id, approved=True)
    res_close = await close_task
    print(f"    Close Success: {res_close.success}")
    print(f"    Close Message: {res_close.user_message}")
    assert res_close.success is True

    print("\n" + "=" * 60)
    print("DIRECT OPEN_APPLICATION TOOL VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 60)
    return True


def main() -> None:
    success = asyncio.run(run_open_app_verification())
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
